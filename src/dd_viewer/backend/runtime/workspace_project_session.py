"""A13 project adapter; only approved exact lexical changes in volatile copies."""
from dataclasses import replace
from uuid import uuid4
from dd_viewer.shared.contracts.workspace_project import (ProjectOperation as Op,ProjectEditView,ProjectTarget,EditToken)
from dd_viewer.shared.contracts.context import RequestContext
from dd_viewer.shared.models.serialization import TokenEdit
from dd_viewer.shared.models.identity import SourceStatus
from dd_viewer.backend.workspace import serializer as _serializer

class ProjectEditor:
    def __init__(self,draft,factory,read):
        self._uid,self._sid=draft.workspace_id,uuid4()
        self._active=self._confirming=self._pending=None
        self._scopes=()
        self._revalidate=None
        self._read=read
        self.service=factory(draft,session_id=self._sid,authorize=self._authorize,
            confirm_edit=self._confirm,confirm_commit=lambda *_:False,authorize_autosave=lambda _:False,
            observe_original=self._observe_original)

    def _authorize(self,c):
        return c==self._active and c.session_id==self._sid and c.scope==str(self._uid) and c.capability=="workspace.apply"

    def _confirm(self,p,c):
        return self._authorize(c) and self._confirming==(p,c)

    def _context(self):
        return RequestContext("local-workspace-project","workspace.apply",str(self._uid),uuid4(),self._sid)

    def _observe_original(self,origin):
        scopes=[s for s in self._scopes if replace(s.ref,status=SourceStatus.VALID)==origin.source_ref]
        if len(scopes)!=1 or self._revalidate is None:
            return None
        scope=scopes[0]
        obs,valid=self._revalidate(scope.ref.source_id)
        if not valid or obs.root_identity!=scope.root_identity:
            return None
        return self._read(scope,origin.file_ref,max_bytes=_serializer.MAX_BYTES)

    def _view(self,file_id,locate=None):
        d=self.service.draft_snapshot()
        f=self.service.draft_file(file_id)
        rows,truncated=self.service.editable_tokens(file_id)
        tokens=tuple(EditToken(*row) for row in rows)
        if locate is not None:
            # String-table entry asked by key: put its exact span first even past the list bound.
            found=self.service.localization_token(file_id,*locate)
            if found is not None:
                tokens=(EditToken(*found),)+tuple(t for t in tokens if (t.start,t.end)!=found[:2])
        state=self.service.status()
        proposed=self._pending[3] if self._pending and self._pending[2]==file_id and state.preview==self._pending[0] else None
        target=ProjectTarget(d.workspace_id,d.generation,file_id,f.path,bool(tokens),
            "workspace_lexical_editor" if tokens else "no_supported_lexical_token")
        return ProjectEditView(target,state,f.fingerprint,tokens,truncated,proposed)

    def execute(self,intent,*,scopes,revalidate,available_growth):
        self._scopes,self._revalidate=scopes,revalidate
        try:
            return self._execute(intent,available_growth)
        finally:
            self._scopes,self._revalidate=(),None

    def _execute(self,intent,available_growth):
        d=self.service.draft_snapshot()
        if d.workspace_id!=intent.workspace_id or d.generation!=intent.generation:
            raise ValueError("stale project generation")
        f=self.service.draft_file(intent.file_id)
        op=intent.operation
        if op is Op.OPEN:
            if self._pending is not None and self._pending[2]!=f.file_id:
                raise ValueError('cancel pending change in its original file first')
            return self._view(f.file_id,intent.locate)
        if op is Op.VALIDATE:
            self.service.validate()
        elif op is Op.PREVIEW:
            if self._pending is not None:
                raise ValueError("cancel existing preview")
            if intent.fingerprint!=f.fingerprint or not self.service.is_editable_token(f.file_id,intent.token.start,intent.token.end,intent.token.raw):
                raise ValueError("stale or unsupported token")
            raw=intent.replacement.encode("utf-8")
            growth=len(raw)-(intent.token.end-intent.token.start)
            if growth>available_growth:
                raise ValueError("volatile project budget")
            context=self._context()
            self._active=context
            try:
                preview=self.service.preview_token(TokenEdit(f.file_id,f.fingerprint,intent.token.start,intent.token.end,raw),context)
                self._pending=(preview,context,f.file_id,(intent.token.raw,intent.replacement),growth)
            finally:
                self._active=None
        elif op in (Op.APPLY,Op.CANCEL):
            p=self._pending
            if p is None or p[0].preview_id!=intent.preview_id or p[2]!=f.file_id:
                raise PermissionError("exact project preview required")
            self._pending=None
            if op is Op.CANCEL:
                self.service.cancel_preview()
            else:
                try:
                    if not intent.confirmed or p[4]>available_growth or self.service.status().approval!="PENDING":
                        raise PermissionError("stale or unapproved project change")
                    self._active=p[1]
                    self._confirming=(p[0],p[1])
                    self.service.approve(intent.preview_id,p[1])
                    self.service.apply(intent.preview_id,p[1])
                finally:
                    self._active=self._confirming=None
                    self.service.cancel_preview()
        elif op in (Op.UNDO,Op.REDO):
            if self._pending is not None:
                raise ValueError("cancel preview first")
            self._active=self._context()
            try:
                method=self.service.undo if op is Op.UNDO else self.service.redo
                method(self._active,expected_generation=d.generation,max_growth=available_growth)
            finally:
                self._active=None
        else:
            raise ValueError("unsupported project operation")
        return self._view(f.file_id)

    def close(self):
        self.service.close()
        self._pending=None
