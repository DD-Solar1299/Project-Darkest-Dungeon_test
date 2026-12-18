"""PLAN09 / HS20 read-only Custom Mod export review contracts.

Selection and destination observations are not a frozen PackagePlan or
approval. No physical path, package bytes, filesystem or output authority.
"""
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.identity import Fingerprint, require_uuid, require_revision
from dd_viewer.shared.models.workspace import WorkspaceRef, _digest
from dd_viewer.shared.models.file_ref import _relative_path
from dd_viewer.shared.models.validation import ValidationReport, ValidationContext, ValidationScope, RuleObservation
from dd_viewer.shared.contracts.context import RequestContext


@dataclass(frozen=True, slots=True)
class ExportDestinationCandidate:
    root_ref: UUID
    revision: int
    folder: str

    def __post_init__(self):
        require_uuid(self.root_ref, "destination root_ref")
        require_revision(self.revision, "destination revision")
        if not _relative_path(self.folder) or "/" in self.folder:
            raise ValueError("single canonical destination folder required")
        self.folder.encode("utf-8", errors="strict")

    @property
    def fingerprint(self):
        return _digest(["EXPORT_DESTINATION_CANDIDATE_V1", str(self.root_ref), self.revision, self.folder])


@dataclass(frozen=True, slots=True)
class ExportReviewRequest:
    committed_ref: WorkspaceRef
    snapshot_fingerprint: Fingerprint
    index_revision: int
    file_ids: tuple[UUID, ...]
    destination: ExportDestinationCandidate

    def __post_init__(self):
        if not isinstance(self.committed_ref, WorkspaceRef) or not isinstance(self.snapshot_fingerprint, Fingerprint):
            raise TypeError("exact committed reference and fingerprint required")
        require_revision(self.index_revision, "index_revision")
        if type(self.file_ids) is not tuple or not self.file_ids:
            raise ValueError("explicit nonempty immutable selection required")
        for uid in self.file_ids:
            require_uuid(uid, "copy file_id")
        if len(set(self.file_ids)) != len(self.file_ids):
            raise ValueError("duplicate copy identity")
        if not isinstance(self.destination, ExportDestinationCandidate):
            raise TypeError("typed destination candidate required")


@dataclass(frozen=True, slots=True)
class ExportFileObservation:
    file_id: UUID
    path: str
    fingerprint: Fingerprint
    byte_count: int

    def __post_init__(self):
        require_uuid(self.file_id, "copy file_id")
        if not _relative_path(self.path):
            raise ValueError("canonical selected file path required")
        if not isinstance(self.fingerprint, Fingerprint):
            raise TypeError("typed selected file fingerprint required")
        require_revision(self.byte_count, "byte_count")


@dataclass(frozen=True, slots=True)
class ExportReview:
    request: ExportReviewRequest
    files: tuple[ExportFileObservation, ...]
    validation: ValidationReport
    blockers: tuple[str, ...]
    review_fingerprint: Fingerprint
    preview_context: RequestContext

    @property
    def export_allowed(self):
        return False

    @property
    def output_status(self):
        return "NOT_RUN"

    @property
    def game_recognition(self):
        return "NOT_RUN"

    @property
    def activation(self):
        return "NOT_RUN"

    @property
    def actual_application(self):
        return "NOT_RUN"


# Review projection integrity only. These are not signatures or trusted receipts.
def build_export_review(request, files, report, context):
    if not isinstance(request, ExportReviewRequest) or not isinstance(report, ValidationReport):
        raise TypeError("typed export request and report required")
    ref = request.committed_ref
    if (not isinstance(context, RequestContext) or context.capability != "export.preview"
            or context.scope != str(ref.workspace_id)):
        raise ValueError("exact preview context required")
    if (type(files) is not tuple or any(not isinstance(f, ExportFileObservation) for f in files)
            or len(files) != len(request.file_ids)
            or {f.file_id for f in files} != set(request.file_ids)):
        raise ValueError("exact selected file observations required")
    if len({f.path.casefold() for f in files}) != len(files):
        raise ValueError("duplicate selected file paths")
    vc = report.context
    if (not isinstance(vc, ValidationContext) or vc.workspace_id != ref.workspace_id
            or vc.committed_ref != ref or vc.draft_generation is not None
            or vc.scope is not ValidationScope.FINAL or vc.input_fingerprint != request.snapshot_fingerprint
            or vc.index_revision != request.index_revision):
        raise ValueError("exact final validation context required")
    require_uuid(report.report_id, "validation report_id")
    if (type(report.results) is not tuple or any(not isinstance(r, RuleObservation) for r in report.results)
            or any(type(rows) is not tuple or any(type(s) is not str for s in rows)
                   for rows in (report.save_blockers, report.export_blockers))):
        raise TypeError("immutable validation results required")
    blockers = tuple(dict.fromkeys((*report.save_blockers, *report.export_blockers,
        "PACKAGE_SCOPE_CLOSURE_UNVERIFIED", "NATIVE_METADATA_UNVERIFIED",
        "DESTINATION_PHYSICAL_IDENTITY_UNVERIFIED", "DESTINATION_APPROVAL_REQUIRED",
        "DIRTY_DRAFT_DISPOSITION_UNVERIFIED", "PRIOR_OUTPUT_INVENTORY_UNAVAILABLE",
        "A01_PHYSICAL_EXPORT_GATE", "I09_EXECUTION_UNAVAILABLE")))
    fingerprint = _digest(["EXPORT_REVIEW_V2", str(ref.workspace_id), ref.revision,
        request.snapshot_fingerprint.digest, request.index_revision, vc.ruleset_version,
        request.destination.fingerprint.digest,
        [str(uid) for uid in request.file_ids],
        [[str(f.file_id), f.path, f.fingerprint.digest, f.byte_count] for f in files],
        str(report.report_id),
        [[r.spec.rule_id,r.spec.version,r.spec.target,r.spec.scope.value,r.spec.mandatory,
          r.spec.policy.value,r.verification.value,r.severity.value,
          [e.digest for e in r.evidence],r.reason] for r in report.results],
        list(report.save_blockers),list(report.export_blockers),list(blockers),
        context.caller,context.capability,context.scope,str(context.operation_id),
        str(context.session_id) if context.session_id else None])
    return ExportReview(request, files, report, blockers, fingerprint, context)


def require_export_review(review):
    if not isinstance(review, ExportReview) or build_export_review(
            review.request, review.files, review.validation, review.preview_context) != review:
        raise ValueError("export review projection changed")
