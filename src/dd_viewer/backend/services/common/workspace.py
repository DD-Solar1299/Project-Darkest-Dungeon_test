"""A13 isolated coordinator. I08 memory effects only; A01 remains blocked.

One owning thread, explicit trusted local adapters, no startup activation.
No raw caller report, approval token exposure, filesystem, DB or Export.
"""
from contextlib import contextmanager
from threading import get_ident
from uuid import uuid4
from dd_viewer.backend.workspace.edit_session import DraftEditSession
from dd_viewer.backend.workspace.acquisition import project_staged
from dd_viewer.shared.models.changes import ChangeEntry, ChangeOperation, ChangeSet
from dd_viewer.shared.models.serialization import TokenEdit
from dd_viewer.shared.models.workspace import WorkspaceRef, WorkspaceSnapshot, _digest
from dd_viewer.shared.models.validation import ValidationContext, ValidationScope
from dd_viewer.shared.models.workspace_status import WorkspaceStatus
from dd_viewer.shared.models.recovery import AutosavePolicy
from dd_viewer.shared.contracts.context import RequestContext

MAX_REPLAY = 256
MAX_REPLAY_BYTES = 32 * 1024 * 1024

class IsolatedWorkspaceService:
    def __init__(self, draft, *, store, serializer, validator, index_revision,
                 ruleset_version, session_id, authorize, confirm_edit,
                 confirm_commit, authorize_autosave, observe_original=None):
        self._owner = get_ident()
        self._busy = False
        self._closed = False
        self._store, self._serializer, self._validator = store, serializer, validator
        self._index_revision, self._ruleset = index_revision, ruleset_version
        self._session_id, self._authorize = session_id, authorize
        self._confirm_commit, self._authorize_autosave = confirm_commit, authorize_autosave
        self._observe_original = observe_original
        self._session = DraftEditSession(draft, session_id=session_id, authorize=authorize,
            confirm=confirm_edit, observe_dependencies=self._dependency)
        self._pending = None
        self._grant = None
        self._edits = ()
        self._redo = ()
        self._report = None
        self._report_binding = None
        self._receipt = None

    @contextmanager
    def _guard(self):
        if get_ident() != self._owner or self._busy or self._closed:
            raise PermissionError("isolated workspace session unavailable")
        self._busy = True
        try:
            yield
        finally:
            self._busy = False

    def _dependency(self, draft):
        p = self._store.current(draft.workspace_id)
        return _digest([self._index_revision(), self._ruleset,
                        None if p is None else p.manifest_fingerprint.digest])

    def _binding(self):
        d = self._session.draft
        return (d.fingerprint, self._dependency(d))

    def _clear_pending(self):
        self._pending = self._grant = None

    def _check_request(self, context, capability):
        d = self._session.draft
        if (not isinstance(context, RequestContext) or context.session_id != self._session_id
            or context.scope != str(d.workspace_id) or context.capability != capability
            or self._authorize(context) is not True):
            raise PermissionError("trusted exact local context required")

    def preview_token(self, edit, context):
        with self._guard():
            self._check_request(context, "workspace.apply")
            if not isinstance(edit, TokenEdit):
                raise TypeError("exact lexical edit required")
            d = self._session.draft
            if len(self._edits) >= MAX_REPLAY or sum(len(e.replacement) for e in self._edits) + len(edit.replacement) > MAX_REPLAY_BYTES:
                raise ValueError("isolated replay budget exceeded")
            f = next((f for f in d.files if f.file_id == edit.file_id), None)
            if f is None:
                raise LookupError("unknown draft copy")
            after = self._serializer.apply_token(d.workspace_id, f, edit)
            changes = ChangeSet(uuid4(), d.workspace_id, d.base_ref, d.generation, d.fingerprint,
                (ChangeEntry(ChangeOperation.MODIFY, f, after, (edit.start, edit.end)),))
            preview = self._session.preview(changes, context)
            self._grant = None
            self._pending = (preview, context, edit)
            return preview

    def approve(self, preview_id, context):
        with self._guard():
            p = self._pending
            if p is None or p[0].preview_id != preview_id or p[1] != context:
                raise PermissionError("unknown preview")
            try:
                self._grant = self._session.approve(p[0], context)
            except Exception:
                self._clear_pending()
                raise
            # Opaque ApprovalRef stays in the trusted coordinator.
            return None

    def apply(self, preview_id, context):
        with self._guard():
            p = self._pending
            if p is None or p[0].preview_id != preview_id or p[1] != context or self._grant is None:
                raise PermissionError("exact approved preview required")
            try:
                self._session.apply(self._grant, context)
                self._edits += (p[2],)
                self._redo = ()
            finally:
                self._clear_pending()

    def undo(self, context, *, expected_generation, max_growth=None):
        with self._guard():
            if not self._edits:
                raise ValueError("no replayable edit")
            self._session.undo(context, expected_generation=expected_generation, max_growth=max_growth)
            self._redo += (self._edits[-1],)
            self._edits = self._edits[:-1]
            self._clear_pending()

    def redo(self, context, *, expected_generation, max_growth=None):
        with self._guard():
            if not self._redo:
                raise ValueError("no replayable redo")
            self._session.redo(context, expected_generation=expected_generation, max_growth=max_growth)
            self._edits += (self._redo[-1],)
            self._redo = self._redo[:-1]
            self._clear_pending()

    def _validate(self, snapshot, context):
        report = self._validator.validate(snapshot, context, edits=self._edits,
                                          observe_original=self._observe_original)
        # Defense in depth: this composition must never accept a physical save.
        if report.save_allowed:
            raise RuntimeError("isolated A01 gate unexpectedly cleared")
        self._report = report
        return report

    def validate(self):
        with self._guard():
            d = self._session.draft
            binding = self._binding()
            parent = d.base_ref.revision if d.base_ref is not None else None
            snapshot = WorkspaceSnapshot(WorkspaceRef(d.workspace_id, 0 if parent is None else parent + 1),
                                         parent, uuid4(), d.files)
            context = ValidationContext(d.workspace_id, d.base_ref, d.generation, snapshot.fingerprint,
                                        self._index_revision(), self._ruleset, ValidationScope.INTEGRATION)
            report = self._validate(snapshot, context)
            self._report_binding = binding
            return report

    def attempt_commit(self, context):
        """Explicit synthetic attempt; exact staging callback revalidates. No save."""
        with self._guard():
            self._check_request(context, "workspace.commit")
            d = self._session.draft
            binding = self._binding()
            self._clear_pending()
            self._report_binding = None
            self._report = None
            self._receipt = self._store.commit(d, context, index_revision=self._index_revision(),
                ruleset_version=self._ruleset, authorize=self._authorize, confirm=self._confirm_commit,
                validate=self._validate, observe_context=lambda:(self._index_revision(),self._ruleset),
                refresh=lambda _:False)
            if self._report is not None:
                self._report_binding = binding
            return self._receipt

    def autosave_tick(self, *, now, created_at, policy=AutosavePolicy()):
        """Trusted manual tick; volatile recovery descriptor only."""
        with self._guard():
            return self._store.autosave_tick(self._session.draft, policy, now=now,
                created_at=created_at, authorize=self._authorize_autosave).status

    def preview_restore(self, *, backup_ref=None, recovery_id=None):
        """Return redacted preview summary, never apply or expose raw files."""
        with self._guard():
            p = self._store.preview_restore(self._session.draft, backup_ref=backup_ref, recovery_id=recovery_id)
            return (p.expected_current, p.expected_draft, p.source_fingerprint, p.stale_base)

    def status(self):
        with self._guard():
            d = self._session.draft
            recovery = d.workspace_id in self._store.recovery_required()
            try:
                binding = self._binding()
            except (RuntimeError, LookupError, ValueError, PermissionError):
                binding = None
            p = self._pending[0] if self._pending else None
            approval = "NONE"
            if p is not None:
                approval = ("STALE" if binding is None or p.input_fingerprint != d.fingerprint
                            or p.dependency_fingerprint != binding[1] else
                            "ISSUED_RECHECK_REQUIRED" if self._grant is not None else "PENDING")
            return WorkspaceStatus(d.workspace_id, d.base_ref, d.generation, d.dirty, d.fingerprint,
                p, approval, self._report, self._report is not None and
                (binding is None or self._report_binding != binding),
                self._receipt.state if self._receipt else None,
                recovery or d.workspace_id in self._store.recovery_required(),
                len(self._store.recovery_drafts(d.workspace_id)), len(self._store.backup_refs(d.workspace_id)),
                self._session.can_undo, self._session.can_redo)

    def append_staged(self, stage):
        """Trusted local worker supplies actual approved, observed I08 staging.
        No caller DTO or physical publication; prior lexical history is retained.
        """
        with self._guard():
            if self._pending is not None:
                raise ValueError("cancel edit preview before acquisition")
            draft=self._session.draft
            candidate=project_staged(draft,stage)
            if candidate==draft:
                raise ValueError("nothing acquired")
            self._session.append_acquired(candidate)
            self._clear_pending()
            return candidate

    def draft_snapshot(self):
        """Trusted worker-only immutable snapshot of this in-memory draft."""
        with self._guard():
            return self._session.draft

    def editable_tokens(self, file_id):
        with self._guard():
            d=self._session.draft
            f=next((f for f in d.files if f.file_id==file_id),None)
            if f is None:
                raise LookupError("unknown draft copy")
            return self._serializer.editable_tokens(d.workspace_id,f)

    def _draft_copy(self, file_id):
        d=self._session.draft
        f=next((f for f in d.files if f.file_id==file_id),None)
        if f is None:
            raise LookupError("unknown draft copy")
        return d,f

    def is_editable_token(self, file_id, start, end, raw):
        """Uncapped exact span check used before a preview (the UI list is bounded)."""
        with self._guard():
            d,f=self._draft_copy(file_id)
            return self._serializer.is_editable_token(d.workspace_id,f,start,end,raw)

    def localization_token(self, file_id, language, key, occurrence=0):
        """Editable span of one string-table entry in this draft copy, or None."""
        with self._guard():
            d,f=self._draft_copy(file_id)
            return self._serializer.localization_token(d.workspace_id,f,language,key,occurrence)

    def draft_file(self, file_id):
        """Exact immutable copy for a trusted local adapter; not a public DTO."""
        with self._guard():
            f = next((f for f in self._session.draft.files if f.file_id == file_id), None)
            if f is None:
                raise LookupError("unknown draft copy")
            return f

    def cancel_preview(self):
        with self._guard():
            self._session.cancel_preview()
            self._clear_pending()

    def close(self):
        with self._guard():
            self._session.close()
            self._clear_pending()
            self._edits = self._redo = ()
            self._report = self._report_binding = self._receipt = None
            self._closed = True
