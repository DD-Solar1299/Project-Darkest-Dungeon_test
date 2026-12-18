"""Trusted local worker adapter for a single explicit synthetic sample.

No original data, import, commit, external paths, physical effects or MCP.
Approval confirmation binds the server-held preview/context; no token leaves
the worker. All calls run on the same owning thread as the index.
"""
import json
from uuid import uuid4
from dd_viewer.shared.contracts.workspace_session import WorkspaceOperation as Op, WorkspaceIntent, WorkspaceView
from dd_viewer.shared.contracts.context import RequestContext
from dd_viewer.shared.models.workspace import WorkspaceFile
from dd_viewer.shared.models.serialization import TokenEdit
from dd_viewer.backend.workspace.draft import new_draft

PREFIX = b'{"name":'
SUFFIX = b'}'

class LocalWorkspaceSession:
    def __init__(self, factory):
        self._factory = factory
        self._service = None
        self._file_id = self._uid = self._sid = None
        self._active = self._confirming = self._pending = None

    def _authorize(self, context):
        return context == self._active and context.session_id == self._sid and context.scope == str(self._uid) and context.capability == "workspace.apply"

    def _confirm(self, preview, context):
        return self._authorize(context) and self._confirming == (preview, context)

    def _context(self):
        return RequestContext("local-workspace-sample", "workspace.apply", str(self._uid), uuid4(), self._sid)

    def _start(self):
        if self._service is not None:
            raise ValueError("sample already exists")
        self._uid, self._sid, self._file_id = uuid4(), uuid4(), uuid4()
        file = WorkspaceFile(self._file_id, "sample.json", PREFIX + b'"original"' + SUFFIX)
        self._service = self._factory(new_draft(self._uid, (file,)), session_id=self._sid,
            authorize=self._authorize, confirm_edit=self._confirm, confirm_commit=lambda *_:False,
            authorize_autosave=lambda _:False)

    def _file_value(self):
        file = self._service.draft_file(self._file_id)
        raw = file.content
        if not raw.startswith(PREFIX) or not raw.endswith(SUFFIX):
            raise ValueError("sample shape changed")
        value = json.loads(raw[len(PREFIX):-len(SUFFIX)])
        if type(value) is not str:
            raise ValueError("sample string required")
        return file, value

    def _view(self):
        if self._service is None:
            return WorkspaceView()
        state = self._service.status()
        _, value = self._file_value()
        proposed = self._pending[2] if self._pending and state.preview == self._pending[0] else None
        return WorkspaceView(state, value, proposed)

    def execute(self, intent):
        if not isinstance(intent, WorkspaceIntent):
            raise TypeError("typed intent required")
        op = intent.operation
        if op is Op.STATUS:
            return self._view()
        if op is Op.START:
            self._start()
            return self._view()
        if self._service is None:
            raise ValueError("no sample")
        service = self._service
        state = service.status()
        if intent.generation != state.generation:
            raise ValueError("stale draft")
        if op is Op.VALIDATE:
            service.validate()
        elif op is Op.PREVIEW:
            file, _ = self._file_value()
            replacement = json.dumps(intent.value, ensure_ascii=True).encode("ascii")
            edit = TokenEdit(file.file_id, file.fingerprint, len(PREFIX), len(file.content)-len(SUFFIX), replacement)
            context = self._context()
            self._active = context
            try:
                p = service.preview_token(edit, context)
                self._pending = (p, context, intent.value)
            finally:
                self._active = None
        elif op in (Op.APPLY, Op.CANCEL):
            pending = self._pending
            if pending is None or state.preview != pending[0] or intent.preview_id != pending[0].preview_id:
                raise PermissionError("exact current preview required")
            self._pending = None
            if op is Op.CANCEL:
                service.cancel_preview()
            else:
                if not intent.confirmed or state.approval != "PENDING":
                    service.cancel_preview()
                    raise PermissionError("preview no longer eligible")
                self._active = pending[1]
                self._confirming = (pending[0], pending[1])
                try:
                    service.approve(intent.preview_id, pending[1])
                    service.apply(intent.preview_id, pending[1])
                finally:
                    self._active = self._confirming = None
                    service.cancel_preview()
        elif op in (Op.UNDO, Op.REDO):
            self._active = self._context()
            try:
                method = service.undo if op is Op.UNDO else service.redo
                method(self._active, expected_generation=intent.generation)
                self._pending = None
            finally:
                self._active = None
        else:
            raise ValueError("unsupported sample operation")
        return self._view()

    def close(self):
        if self._service is not None:
            self._service.close()
        self._service = self._pending = self._active = self._confirming = None
