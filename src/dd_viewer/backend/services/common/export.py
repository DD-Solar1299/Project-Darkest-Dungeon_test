"""A17 isolated preview foundation, using I08 committed read and A14.

No I09 implementation or effect method. Not wired to bootstrap/UI/MCP.
Trusted local composition only; caller cannot supply a validation report.
"""
from threading import get_ident
from dd_viewer.shared.contracts.context import RequestContext
from dd_viewer.shared.models.export import ExportReviewRequest, ExportFileObservation, build_export_review
from dd_viewer.shared.models.validation import ValidationContext, ValidationScope, ValidationReport
from dd_viewer.shared.models.workspace import WorkspaceSnapshot
from dd_viewer.shared.models.identity import require_text


class IsolatedExportReviewService:
    def __init__(self, *, store, validator, ruleset_version, authorize):
        require_text(ruleset_version, "ruleset_version")
        self._owner = get_ident()
        self._busy = False
        self._store, self._validator = store, validator
        self._ruleset, self._authorize = ruleset_version, authorize

    def preview(self, request, context):
        if get_ident() != self._owner or self._busy:
            raise PermissionError("isolated export review unavailable")
        if not isinstance(request, ExportReviewRequest):
            raise TypeError("typed export review request required")
        ref = request.committed_ref
        self._busy = True
        lease = None
        try:
            if (not isinstance(context, RequestContext) or context.scope != str(ref.workspace_id)
                    or context.capability != "export.preview" or self._authorize(context) is not True):
                raise PermissionError("trusted exact review context required")
            current = self._store.current(ref.workspace_id)
            if current is None or current.ref != ref or current.manifest_fingerprint != request.snapshot_fingerprint:
                raise ValueError("current committed snapshot required")
            lease = self._store.acquire_reader(ref.workspace_id, ref=ref)
            snapshot = self._store.read(lease)
            if (not isinstance(snapshot, WorkspaceSnapshot) or snapshot.ref != ref
                    or snapshot.fingerprint != request.snapshot_fingerprint):
                raise ValueError("committed snapshot binding mismatch")
            selected = set(request.file_ids)
            files = tuple(ExportFileObservation(f.file_id, f.path, f.fingerprint, len(f.content))
                for f in snapshot.files if f.file_id in selected)
            if len(files) != len(selected):
                raise ValueError("selection not present in committed revision")
            vc = ValidationContext(ref.workspace_id, ref, None, snapshot.fingerprint,
                request.index_revision, self._ruleset, ValidationScope.FINAL)
            report = self._validator.validate(snapshot, vc)
            if not isinstance(report, ValidationReport) or report.context != vc:
                raise ValueError("exact final validation report required")
            if self._store.current(ref.workspace_id) != current:
                raise ValueError("committed pointer changed during review")
            return build_export_review(request, files, report, context)
        finally:
            try:
                if lease is not None:
                    self._store.release_reader(lease)
            finally:
                self._busy = False
