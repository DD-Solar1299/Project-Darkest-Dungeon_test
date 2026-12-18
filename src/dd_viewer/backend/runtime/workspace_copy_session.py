"""Worker-owned A13/I08 copy orchestration for registered RO text inputs.

Uses published inventory and the existing read-only scope boundary. No OS
write, archive attestation, registration or export. Drafts are separate from
committed registry; no arbitrary file paths accepted from UI.
"""
from dataclasses import replace
from threading import get_ident
from uuid import uuid4
from time import monotonic
from dd_viewer.shared.contracts.workspace_copy import (CopyIntent, CopyOperation as Op, CopySourceRow,
    DraftFileRow, DraftProjectRow, CopyResultRow, CopyProjectsView)
from dd_viewer.shared.models.identity import SourceStatus
from dd_viewer.shared.models.inventory import HashStatus
from dd_viewer.shared.models.parsed import ParseStatus
from dd_viewer.shared.models.workspace import WorkspaceOrigin
from dd_viewer.shared.models.acquisition import (CopyMode, CopyStatus, CopyRequest, CopyGroup, CopyItem,
    SelectedInput, ObservedInput)
from dd_viewer.backend.workspace.draft import new_draft
from dd_viewer.backend.workspace.acquisition import plan_copy, stage_copy, project_staged
from dd_viewer.backend.workspace.serializer import TEXT, MAX_BYTES
from dd_viewer.shared.contracts.workspace_project import ProjectIntent,ProjectOperation,ProjectTarget
from dd_viewer.backend.runtime.workspace_project_session import ProjectEditor

MAX_ROWS = 250
MAX_DRAFTS = 16
MAX_DRAFT_BYTES = 64*1024*1024
PLAN_TTL = 120

class WorkspaceCopySession:
    def __init__(self, index, store, read, *, editor_factory=None, serializer=None, clock=monotonic):
        self._index, self._store, self._read, self._clock = index, store, read, clock
        self._owner = get_ident()
        self._drafts = {}
        self._editors = {}
        self._active_project=None
        self._editor_factory,self._serializer=editor_factory,serializer
        self._targets=()
        self._rows = {}
        self._list_revision = None
        self._truncated = False
        self._pending = None
        self._targets=()
        self._result = ()
        self._outcome = "NOT_RUN"

    def _guard(self):
        if get_ident()!=self._owner:
            raise PermissionError("copy owner thread required")

    def _view(self):
        drafts = tuple(DraftProjectRow(d.workspace_id,d.generation,d.dirty,
            tuple(DraftFileRow(f.path,f.origin.source_ref,f.origin.file_ref.path,f.fingerprint,f.file_id) for f in d.files),d.workspace_id in self._editors)
            for d in self._drafts.values())
        registered = tuple(r.pointer.ref for r in self._store.registry())
        return CopyProjectsView(self._index.revision,tuple(v[0] for v in self._rows.values()),drafts,
            registered,self._truncated,self._pending[0].request.operation_id if self._pending else None,
            self._result,self._outcome,targets=self._targets)

    def _list(self, scopes):
        self._pending = None
        self._targets=()
        self._result = ()
        self._outcome = "NOT_RUN"
        self._rows = {}
        self._truncated = False
        self._list_revision = self._index.revision
        for scope in scopes:
            if scope.root_identity is None:
                continue
            for entry in self._index.list_inventory(scope.ref.source_id):
                if (entry.kind not in TEXT or entry.hash_status is not HashStatus.VERIFIED or
                    entry.ref.fingerprint is None or entry.size_bytes>MAX_BYTES):
                    continue
                if len(self._rows)>=MAX_ROWS:
                    self._truncated = True
                    return
                key = uuid4()
                row = CopySourceRow(key,scope.ref,entry.ref.path,entry.ref.fingerprint,entry.size_bytes)
                self._rows[key] = (row,entry)

    def _source(self, row, entry, scopes, revalidate):
        matches = [s for s in scopes if s.ref==row.source and s.root_identity is not None]
        if len(matches)!=1 or self._index.revision!=self._list_revision:
            raise ValueError("source or index selection stale")
        scope = matches[0]
        snapshot = self._index.file_snapshot(entry.ref)
        if (snapshot is None or snapshot.stale or snapshot.entry!=entry or
            snapshot.source_revision!=scope.ref.source_revision or snapshot.index_revision!=self._list_revision or
            snapshot.parsed is None or snapshot.parsed.status is not ParseStatus.OK or
            snapshot.parsed.fingerprint!=entry.ref.fingerprint):
            raise ValueError("indexed text snapshot not verified")
        observation, valid = revalidate(scope.ref.source_id)
        if not valid or observation.root_identity!=scope.root_identity:
            raise ValueError("registered source no longer available")
        # A01 keeps registration as CANDIDATE. VALID here is the exact observed
        # source binding for this copy, not a mutation or OS safety certificate.
        origin = WorkspaceOrigin(replace(scope.ref,status=SourceStatus.VALID),entry.ref)
        return scope,origin

    def _preview(self, intent, scopes, revalidate):
        if self._pending is not None:
            raise ValueError("cancel or refresh prior preview first")
        if self._list_revision!=self._index.revision:
            raise ValueError("refresh copy list")
        if intent.target_id is None:
            if len(self._drafts)>=MAX_DRAFTS:
                raise ValueError("volatile draft count limit")
            draft = new_draft(uuid4())
        else:
            editor=self._editors.get(intent.target_id)
            if editor is not None and editor.service.status().preview is not None:
                raise ValueError('cancel edit preview before additional copy')
            draft = self._drafts.get(intent.target_id)
            if draft is None or draft.generation!=intent.target_generation:
                raise ValueError("stale target")
        groups=[]
        selected={}
        for key in intent.selections:
            if key not in self._rows:
                raise ValueError("unknown source selection")
            row,entry=self._rows[key]
            scope,origin=self._source(row,entry,scopes,revalidate)
            item=SelectedInput(key,row.path,row.fingerprint,row.size,origin)
            groups.append(CopyGroup(uuid4(),(CopyItem(item,row.path,uuid4()),)))
            selected[key]=(row,entry)
        request=CopyRequest(uuid4(),draft.workspace_id,draft.base_ref,draft.generation,draft.fingerprint,CopyMode.REGISTERED,tuple(groups))
        plan=plan_copy(draft,request)
        projected_size=sum(len(f.content) for d in self._drafts.values() for f in d.files)+sum(
            d.item.selected.size for d in plan.decisions if d.status is CopyStatus.READY)
        if projected_size>MAX_DRAFT_BYTES:
            raise ValueError("volatile copy storage budget")
        self._targets=()
        self._pending=(plan,draft,selected,self._clock()+PLAN_TTL,intent.target_id)
        self._result=tuple(CopyResultRow(d.item.destination,d.item.selected.origin.source_ref.source_id,d.status.value,d.reason) for d in plan.decisions)
        self._outcome="PREVIEW"

    def _apply(self, intent, scopes, revalidate, cancelled):
        pending=self._pending
        if pending is None or pending[0].request.operation_id!=intent.plan_id:
            raise PermissionError("exact pending copy plan required")
        self._pending=None
        plan,draft,selected,expires,target=pending
        if not intent.confirmed or self._clock()>=expires or self._index.revision!=self._list_revision:
            raise PermissionError("stale or unapproved copy plan")
        if target is not None and self._drafts.get(target)!=draft:
            raise PermissionError("target changed")
        if target is None and len(self._drafts)>=MAX_DRAFTS:
            raise ValueError("volatile draft count limit")
        def observe(item):
            row,entry=selected[item.input_id]
            scope,origin=self._source(row,entry,scopes,revalidate)
            if origin!=item.origin:
                raise ValueError("source identity changed")
            # Existing S01 read boundary; stage_copy checks exact size/hash.
            raw=self._read(scope,entry.ref,max_bytes=MAX_BYTES)
            return ObservedInput(item,raw)
        stage=stage_copy(draft,plan,observe=observe,cancelled=cancelled)
        self._result=tuple(CopyResultRow(d.item.destination,d.item.selected.origin.source_ref.source_id,d.status.value,d.reason)
            for d in stage.report.items)
        if stage.report.cancelled:
            self._outcome="CANCELLED"
            return
        if not stage.files:
            self._outcome="NO_COPY"
            return
        candidate=project_staged(draft,stage)
        if self._index.revision!=self._list_revision or cancelled():
            self._outcome="CANCELLED_OR_STALE"
            return
        editor=self._editors.get(candidate.workspace_id)
        if editor is not None:
            candidate=editor.service.append_staged(stage)
        self._drafts[candidate.workspace_id]=candidate
        targets=[]
        for f in stage.files:
            try:
                rows,_=self._serializer.editable_tokens(candidate.workspace_id,f) if self._serializer is not None else ((),False)
                supported=bool(rows)
            except (ValueError,TypeError,UnicodeError,RecursionError):
                supported=False
            targets.append(ProjectTarget(candidate.workspace_id,candidate.generation,f.file_id,f.path,supported,
                "workspace_lexical_editor" if supported else "no_supported_lexical_token"))
        self._targets=tuple(targets)
        self._outcome="STAGED" if all(d.status is CopyStatus.STAGED for d in stage.report.items) else "PARTIAL"

    def execute(self,intent,*,scopes,revalidate,cancelled):
        self._guard()
        if isinstance(intent,ProjectIntent):
            if self._pending is not None:
                raise ValueError("cancel copy preview before opening editor")
            draft=self._drafts.get(intent.workspace_id)
            if draft is None or draft.generation!=intent.generation or self._editor_factory is None:
                raise ValueError("unknown or stale project")
            if not any(f.file_id==intent.file_id for f in draft.files):
                raise ValueError("unknown project file")
            previous=self._active_project
            switching=previous is not None and previous!=draft.workspace_id
            if switching:
                prior=self._drafts[previous]
                if (intent.operation is not ProjectOperation.OPEN or not intent.confirmed or
                    intent.discard_from!=(previous,prior.generation) or prior.base_ref is not None or
                    self._editors[previous].service.status().preview is not None):
                    raise PermissionError("exact discard approval required; cancel pending preview first")
            elif intent.discard_from is not None:
                raise PermissionError("unexpected discard approval")
            editor=self._editors.get(draft.workspace_id)
            created=editor is None
            if editor is None:
                if intent.operation is not ProjectOperation.OPEN:
                    raise ValueError("open exact project first")
                editor=ProjectEditor(draft,self._editor_factory,self._read)
                self._editors[draft.workspace_id]=editor
            try:
                headroom=MAX_DRAFT_BYTES-sum(len(f.content) for d in self._drafts.values() for f in d.files)
                view=editor.execute(intent,scopes=scopes,revalidate=revalidate,available_growth=headroom)
            except Exception:
                if created:
                    editor.close()
                    self._editors.pop(draft.workspace_id,None)
                else:
                    self._drafts[draft.workspace_id]=editor.service.draft_snapshot()
                raise
            self._drafts[draft.workspace_id]=editor.service.draft_snapshot()
            if switching:
                self._editors.pop(previous).close()
                del self._drafts[previous]
                view=replace(view,discarded_workspace=previous)
            self._active_project=draft.workspace_id
            self._targets=()
            return view
        if not isinstance(intent,CopyIntent):
            raise TypeError("typed local copy intent required")
        op=intent.operation
        if op is Op.LIST:
            self._list(scopes)
        elif op is Op.PREVIEW:
            self._preview(intent,scopes,revalidate)
        elif op is Op.APPLY:
            self._apply(intent,scopes,revalidate,cancelled)
        elif op is Op.CANCEL:
            if self._pending is None or self._pending[0].request.operation_id!=intent.plan_id:
                raise PermissionError("exact pending plan required")
            self._pending=None
            self._result=()
            self._outcome="CANCELLED"
        elif op is Op.IMPORT_STATUS:
            self._pending=None
            self._result=()
            self._outcome="IMPORT_BLOCKED"
        return self._view()

    def close(self):
        self._guard()
        self._pending=None
        for editor in self._editors.values():
            editor.close()
        self._editors.clear()
        self._active_project=None
        self._drafts.clear()
        self._rows.clear()
