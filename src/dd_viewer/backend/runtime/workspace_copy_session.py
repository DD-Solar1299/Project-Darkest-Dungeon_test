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
from dd_viewer.shared.models.identity import SourceStatus,SourceType
from dd_viewer.shared.models.inventory import HashStatus,FileKind
from dd_viewer.shared.models.parsed import ParseStatus
from dd_viewer.shared.models.workspace import WorkspaceOrigin
from dd_viewer.shared.models.acquisition import (CopyMode, CopyStatus, CopyRequest, CopyGroup, CopyItem,
    SelectedInput, ObservedInput)
from dd_viewer.backend.workspace.draft import new_draft
from dd_viewer.backend.workspace.acquisition import plan_copy, stage_copy, project_staged
from dd_viewer.backend.workspace.serializer import TEXT, MAX_BYTES, copyable
from dd_viewer.shared.contracts.workspace_project import ProjectIntent,ProjectOperation,ProjectTarget
from dd_viewer.backend.runtime.workspace_project_session import ProjectEditor
from dd_viewer.backend.runtime.skin_plan_session import SkinPlanDraftSession
from dd_viewer.shared.contracts.workspace_store import StoreIntent, StoreOperation as StoreOp, SavedProjectRow, ExportReceipt
from dd_viewer.backend.settings.workspace_export import export_project
from dd_viewer.backend.settings.workspace_save_storage import SessionWorkspaceSaveStorage, SavedProject, now as saved_now, title_of
from dd_viewer.backend.settings.work_history import note_export

MAX_ROWS = 250
MAX_DRAFTS = 16
MAX_DRAFT_BYTES = 64*1024*1024
PLAN_TTL = 120

class WorkspaceCopySession:
    def __init__(self, index, store, read, *, editor_factory=None, serializer=None, clock=monotonic, saves=None, export_root=None, export_forbidden=lambda:()):
        self._index, self._store, self._read, self._clock = index, store, read, clock
        self._saves = saves if saves is not None else SessionWorkspaceSaveStorage()
        self._export_root, self._export_forbidden = export_root, export_forbidden
        self._owner = get_ident()
        self._drafts = {}
        self._editors = {}
        self._skin_plans=SkinPlanDraftSession(self._drafts,self._editors,revision=lambda:self._index.revision,
            clock=self._clock,max_drafts=MAX_DRAFTS,max_bytes=MAX_DRAFT_BYTES,ttl=PLAN_TTL)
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
        self._hero_ref=None
        self._hero_scope=None
        self._hero_info=None
        self._last_hero_plan_id=None
        self._scope_notes=()
        self._scope_blocked=False

    def _guard(self):
        if get_ident()!=self._owner:
            raise PermissionError("copy owner thread required")

    def _view(self):
        drafts = tuple(DraftProjectRow(d.workspace_id,d.generation,d.dirty,
            tuple(DraftFileRow(f.path,f.origin.source_ref if f.origin else None,f.origin.file_ref.path if f.origin else None,f.fingerprint,f.file_id) for f in d.files),d.workspace_id in self._editors)
            for d in self._drafts.values())
        registered = tuple(r.pointer.ref for r in self._store.registry())
        return CopyProjectsView(self._index.revision,tuple(v[0] for v in self._rows.values()),drafts,
            registered,self._truncated,self._pending[0].request.operation_id if self._pending else None,
            self._result,self._outcome,targets=self._targets,hero_ref=self._hero_ref,hero_scope=self._hero_scope,
            scope_notes=self._scope_notes,scope_blocked=self._scope_blocked,
            preview_target_id=self._pending[0].request.workspace_id if self._pending else None,
            preview_target_generation=self._pending[0].request.generation if self._pending else None,
            **self._saved_rows())

    def _saved_rows(self):
        saved=self._saves.list()
        rows=tuple(SavedProjectRow(p.workspace_id,p.generation,p.saved_at,tuple(f.path for f in p.files),
            sum(len(f.content) for f in p.files),p.workspace_id in self._drafts,title_of(p)) for p in saved)
        return dict(saved=rows,saves_persistent=self._saves.persistent,save_load_errors=getattr(self._saves,"load_errors",0))

    def _list(self, scopes):
        self._hero_ref=self._hero_scope=self._hero_info=None
        self._last_hero_plan_id=None
        self._scope_notes=()
        self._scope_blocked=False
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
                if (not copyable(entry.kind,entry.ref.path) or entry.hash_status is not HashStatus.VERIFIED or
                    entry.ref.fingerprint is None or entry.size_bytes>MAX_BYTES):
                    continue
                if len(self._rows)>=MAX_ROWS:
                    self._truncated = True
                    return
                key = uuid4()
                row = CopySourceRow(key,scope.ref,entry.ref.path,entry.ref.fingerprint,entry.size_bytes)
                self._rows[key] = (row,entry)

    def _hero_list(self,intent,scopes,revalidate):
        if self._pending is not None:
            raise ValueError("cancel existing copy preview first")
        ref=intent.hero_ref
        if self._index.revision!=intent.expected_index_revision:
            raise ValueError("stale hero index revision")
        matches=[s for s in scopes if s.ref.source_id==ref.source_id and s.ref.source_type is ref.source and s.root_identity is not None]
        state,record=self._index.exact_record_state(ref)
        if len(matches)!=1 or state!="EXACT" or record is None or record.metadata["stale"] or len(record.related_files)!=1:
            raise ValueError("exact hero source or record unavailable")
        scope=matches[0]
        info=record.related_files[0]
        self._hero_ref,self._hero_scope,self._hero_info=ref,intent.hero_scope,info
        self._last_hero_plan_id=None
        self._list_revision=self._index.revision
        self._rows={}
        self._targets=()
        self._result=()
        self._outcome="SCOPE"
        self._truncated=False
        self._scope_blocked=False
        notes=[]
        inventory=self._index.list_inventory(ref.source_id)
        if intent.hero_scope=="WHOLE_MOD":
            if ref.source is SourceType.BASE_GAME:
                raise PermissionError("whole base game copy prohibited")
            entries=inventory
            notes.append("WHOLE_MOD = registered source inventory only; not an external archive")
            if scope.exclusions:
                notes.append("source exclusions present; whole-mod completeness unverified")
                self._scope_blocked=True
        elif intent.hero_scope=="SELECTED_FILE":
            _,allowed,_=self._index.hero_definition_inventory(info)
            if intent.hero_file not in allowed:
                raise ValueError("selected file outside hero context")
            entries=tuple(e for e in inventory if e.ref==intent.hero_file)
            if len(entries)!=1:raise ValueError("selected file snapshot unavailable")
            notes.append("SELECTED_FILE: exact registered context file only; no dependencies inferred")
        else:
            art_path=info.path[:-len(".info.darkest")]+".art.darkest"
            entries=tuple(e for e in inventory if e.ref==info or (e.ref.path==art_path and e.kind is FileKind.HERO_ART))
            if not any(e.ref.path==art_path for e in entries):
                notes.append("MISSING/UNKNOWN: exact sibling art definition")
            notes.append("UNKNOWN dependency closure: effects, upgrades, localization, textures, atlas/skel and other shared files are NOT inferred or copied")
            notes.append("RELATED is the confirmed definition subset, not a playable complete hero package")
        if intent.hero_scope!='SELECTED_FILE' and not any(e.ref==info for e in entries):
            raise ValueError("class info snapshot unavailable")
        if len(entries)>16:
            notes.append(f"BLOCKED: {len(entries)} files exceed current 16-file staging limit")
            self._scope_blocked=True
        for entry in entries[:250]:
            if (not copyable(entry.kind,entry.ref.path) or entry.hash_status is not HashStatus.VERIFIED or
                entry.ref.fingerprint is None or entry.size_bytes>MAX_BYTES):
                notes.append("UNSUPPORTED: "+entry.ref.path)
                self._scope_blocked=True
                continue
            key=uuid4()
            row=CopySourceRow(key,scope.ref,entry.ref.path,entry.ref.fingerprint,entry.size_bytes)
            try:
                self._source(row,entry,scopes,revalidate)
            except (ValueError,OSError,PermissionError):
                notes.append("UNVERIFIED: "+entry.ref.path)
                self._scope_blocked=True
                continue
            self._rows[key]=(row,entry)
        if len(entries)>250:
            self._truncated=True
            notes.append("additional inventory rows omitted from blocked scope display")
        if not self._rows:
            self._scope_blocked=True
        self._scope_notes=tuple(notes)

    def _source(self, row, entry, scopes, revalidate):
        matches = [s for s in scopes if s.ref==row.source and s.root_identity is not None]
        if len(matches)!=1 or self._index.revision!=self._list_revision:
            raise ValueError("source or index selection stale")
        scope = matches[0]
        snapshot = self._index.file_snapshot(entry.ref)
        if entry.kind is FileKind.LOCALIZATION:
            # String tables are read by the localization reader, not the generic parser.
            from dd_viewer.shared.models.localization import LocalizationStatus
            loc = self._index.localization_snapshot(scope.ref.source_id)
            reports = [r for r in loc.reports if r.file_ref.path==entry.ref.path]
            parsed_ok = (not loc.stale and loc.index_revision==self._list_revision and len(reports)==1
                and reports[0].status is LocalizationStatus.OK and reports[0].file_ref==entry.ref)
        else:
            parsed_ok = (snapshot is not None and snapshot.parsed is not None and snapshot.parsed.status is ParseStatus.OK
                and snapshot.parsed.fingerprint==entry.ref.fingerprint)
        if (snapshot is None or snapshot.stale or snapshot.entry!=entry or
            snapshot.source_revision!=scope.ref.source_revision or snapshot.index_revision!=self._list_revision or
            not parsed_ok):
            raise ValueError("indexed text snapshot not verified")
        observation, valid = revalidate(scope.ref.source_id)
        if not valid or observation.root_identity!=scope.root_identity:
            raise ValueError("registered source no longer available")
        # A01 keeps registration as CANDIDATE. VALID here is the exact observed
        # source binding for this copy, not a mutation or OS safety certificate.
        origin = WorkspaceOrigin(replace(scope.ref,status=SourceStatus.VALID),entry.ref,self._hero_ref if entry.ref==self._hero_info else None)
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
        if self._hero_ref is not None and (self._scope_blocked or set(intent.selections)!=set(self._rows)):
            raise PermissionError('exact unblocked hero scope selection required')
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
        if self._hero_ref is not None:
            # Known definition pair / supported whole source is a single
            # atomic group; never publish an incomplete approved group.
            groups=[CopyGroup(uuid4(),tuple(item for group in groups for item in group.items))]
        request=CopyRequest(uuid4(),draft.workspace_id,draft.base_ref,draft.generation,draft.fingerprint,CopyMode.REGISTERED,tuple(groups))
        plan=plan_copy(draft,request)
        projected_size=sum(len(f.content) for d in self._drafts.values() for f in d.files)+sum(
            d.item.selected.size for d in plan.decisions if d.status is CopyStatus.READY)
        if projected_size>MAX_DRAFT_BYTES:
            raise ValueError("volatile copy storage budget")
        self._targets=()
        self._pending=(plan,draft,selected,self._clock()+PLAN_TTL,intent.target_id)
        if self._hero_ref is not None:
            self._last_hero_plan_id=plan.request.operation_id
        self._result=tuple(CopyResultRow(d.item.destination,d.item.selected.origin.source_ref.source_id,d.status.value,d.reason) for d in plan.decisions)
        self._outcome="PREVIEW"

    def _apply(self, intent, scopes, revalidate, cancelled):
        pending=self._pending
        if pending is None or pending[0].request.operation_id!=intent.plan_id:
            raise PermissionError("exact pending copy plan required")
        self._pending=None
        self._outcome='APPLY_REJECTED'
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
            self._result=tuple(replace(row,status="CANCELLED",reason="not published") if row.status=="STAGED" else row for row in self._result)
            self._outcome="CANCELLED"
            return
        if not stage.files:
            self._outcome="NO_COPY"
            return
        candidate=project_staged(draft,stage)
        if self._index.revision!=self._list_revision or cancelled():
            self._result=tuple(replace(row,status="CANCELLED",reason="not published") if row.status=="STAGED" else row for row in self._result)
            self._outcome="CANCELLED_OR_STALE"
            return
        editor=self._editors.get(candidate.workspace_id)
        if editor is not None:
            candidate=editor.service.append_staged(stage)
        self._drafts[candidate.workspace_id]=candidate
        self._targets=self._project_targets(candidate,stage.files)
        self._outcome="STAGED" if all(d.status is CopyStatus.STAGED for d in stage.report.items) else "PARTIAL"

    def _project_targets(self,draft,files):
        targets=[]
        for f in files:
            try:
                rows,_=self._serializer.editable_tokens(draft.workspace_id,f) if self._serializer is not None else ((),False)
                supported=bool(rows)
            except (ValueError,TypeError,UnicodeError,RecursionError):
                supported=False
            targets.append(ProjectTarget(draft.workspace_id,draft.generation,f.file_id,f.path,supported,
                "workspace_lexical_editor" if supported else "no_supported_lexical_token"))
        return tuple(targets)

    def _saved_projects(self,intent):
        """App-data save/reopen of copies. Never touches a registered source."""
        op=intent.operation
        if op is StoreOp.LIST:
            return replace(self._view(),outcome="SAVES_LISTED")
        if op is StoreOp.SAVE:
            draft=self._drafts.get(intent.workspace_id)
            if draft is None or draft.generation!=intent.generation:
                raise ValueError("unknown or stale project")
            if not draft.files or any(f.origin is None for f in draft.files):
                raise ValueError("only copies with exact origins can be saved")
            self._saves.save(SavedProject(draft.workspace_id,draft.generation,saved_now(),draft.files))
            return replace(self._view(),outcome="SAVED")
        if op is StoreOp.EXPORT:
            project=self._saves.get(intent.workspace_id)
            if project is None:
                raise ValueError("save the copy before exporting")
            if (self._export_root is None and intent.destination is None) or self._serializer is None:
                raise PermissionError("no app data folder for export")
            out=export_project(self._export_root,project,inspect=self._serializer.inspect,forbidden=self._export_forbidden(),
                destination=intent.destination)
            receipt=ExportReceipt(project.workspace_id,out.folder,out.files,out.blocked,out.string_tables,
                out.loc2_skipped)
            if out.folder:
                note_export(self._saves,project.workspace_id)
            return replace(self._view(),outcome="EXPORTED" if out.folder else "EXPORT_BLOCKED",export=receipt)
        if op is StoreOp.DELETE:
            if intent.workspace_id in self._drafts and self._saves.get(intent.workspace_id) is None:
                raise ValueError("no saved workspace")
            self._saves.delete(intent.workspace_id)
            return replace(self._view(),outcome="DELETED")
        # RESTORE: publish the saved bytes as a new volatile draft with the same identity.
        if self._pending is not None:
            raise ValueError("cancel copy preview first")
        if intent.workspace_id in self._drafts:
            raise ValueError("saved project is already open")
        if len(self._drafts)>=MAX_DRAFTS:
            raise ValueError("volatile draft count limit")
        project=self._saves.get(intent.workspace_id)
        if project is None:
            raise ValueError("no saved workspace")
        used=sum(len(f.content) for d in self._drafts.values() for f in d.files)
        if used+sum(len(f.content) for f in project.files)>MAX_DRAFT_BYTES:
            raise ValueError("volatile copy storage budget")
        draft=new_draft(project.workspace_id,project.files)
        self._drafts[draft.workspace_id]=draft
        self._targets=self._project_targets(draft,draft.files)
        return replace(self._view(),outcome="RESTORED")

    def execute_skin_plan(self,intent,*,scan,cancelled):
        self._guard()
        if self._pending is not None:
            raise ValueError("cancel copy preview first")
        result=self._skin_plans.execute(intent,scan=scan,cancelled=cancelled)
        if result.status=="VOLATILE_DRAFT_UPDATED":
            self._targets=() # previous copy/editor target generation is obsolete
        return result

    def execute(self,intent,*,scopes,revalidate,cancelled):
        self._guard()
        # A blocked external-import status query is not a copy/edit action.
        # Preserve existing copy and skin previews, selections and results.
        if isinstance(intent,CopyIntent) and intent.operation is Op.IMPORT_STATUS:
            return replace(self._view(),outcome="IMPORT_BLOCKED")
        if isinstance(intent,StoreIntent):
            return self._saved_projects(intent)
        self._skin_plans.cancel()
        if isinstance(intent,ProjectIntent):
            if self._pending is not None:
                raise ValueError("cancel copy preview before opening editor")
            draft=self._drafts.get(intent.workspace_id)
            if draft is None or draft.generation!=intent.generation or self._editor_factory is None:
                raise ValueError("unknown or stale project")
            if not any(f.file_id==intent.file_id and f.origin is not None for f in draft.files):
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
            if intent.hero_ref is not None:
                self._hero_list(intent,scopes,revalidate)
            else:
                self._list(scopes)
        elif op is Op.PREVIEW:
            self._preview(intent,scopes,revalidate)
        elif op is Op.APPLY:
            self._apply(intent,scopes,revalidate,cancelled)
        elif op is Op.CANCEL:
            if self._pending is None:
                if self._hero_ref is None or intent.plan_id!=self._last_hero_plan_id:
                    raise PermissionError("exact pending plan required")
                # Exact consumed hero plan: recovery is read-only and never
                # repeats a copy or destroys a successfully published draft.
                if self._outcome=="APPLY_REJECTED":
                    self._result=tuple(replace(row,status="ERROR",reason="approval rejected or publication unverified") if row.status in ("READY","STAGED") else row for row in self._result)
                return self._view()
            if self._pending[0].request.operation_id!=intent.plan_id:
                raise PermissionError("exact pending plan required")
            self._pending=None
            self._result=()
            self._outcome="CANCELLED"
        return self._view()

    def close(self):
        self._guard()
        self._skin_plans.cancel()
        self._pending=None
        for editor in self._editors.values():
            editor.close()
        self._editors.clear()
        self._active_project=None
        self._drafts.clear()
        self._rows.clear()
