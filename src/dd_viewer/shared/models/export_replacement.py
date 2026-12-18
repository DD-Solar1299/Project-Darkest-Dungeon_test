"""HS20-04/05 common Export replacement and backup review, no effects.

Observations and ApprovalRef are not trusted I09 inventory, receipt or token
validation. No physical scanning, backup creation, publication or deletion.
"""
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.contracts.context import ApprovalRef, RequestContext
from dd_viewer.shared.models.export import ExportDestinationCandidate, ExportReview, require_export_review
from dd_viewer.shared.models.file_ref import _relative_path
from dd_viewer.shared.models.identity import Fingerprint, require_uuid, require_revision
from dd_viewer.shared.models.workspace import _digest


@dataclass(frozen=True, slots=True)
class OutputFileStamp:
    path: str
    fingerprint: Fingerprint | None
    byte_count: int | None

    def __post_init__(self):
        if not _relative_path(self.path):
            raise ValueError("canonical output-relative path required")
        self.path.encode("utf-8", errors="strict")
        if self.fingerprint is not None and not isinstance(self.fingerprint, Fingerprint):
            raise TypeError("typed file fingerprint required")
        if self.byte_count is not None:
            require_revision(self.byte_count, "byte_count")


def _files(rows):
    if type(rows) is not tuple or any(not isinstance(r, OutputFileStamp) for r in rows):
        raise TypeError("immutable output observations required")
    seen = set()
    dirs = {}
    for r in rows:
        key = r.path.casefold()
        if key in seen or key in dirs:
            raise ValueError("duplicate output path or file-directory overlap")
        parts = r.path.split("/")
        for i in range(1, len(parts)):
            parent = "/".join(parts[:i])
            folded = parent.casefold()
            if folded in seen or (folded in dirs and dirs[folded] != parent):
                raise ValueError("file-directory or directory case collision")
            dirs[folded] = parent
        seen.add(key)
    return tuple(sorted(rows, key=lambda r: r.path))


def _manifest(rows):
    return [[r.path, None if r.fingerprint is None else r.fingerprint.digest, r.byte_count] for r in rows]


@dataclass(frozen=True, slots=True)
class PriorOutputObservation:
    observation_id: UUID
    destination: ExportDestinationCandidate
    state: str  # UNKNOWN / OBSERVED_ABSENT / OBSERVED_UNMANAGED / OBSERVED_MANAGED
    files: tuple[OutputFileStamp, ...] = ()
    output_id: UUID | None = None
    workspace_id: UUID | None = None

    def __post_init__(self):
        require_uuid(self.observation_id, "observation_id")
        if not isinstance(self.destination, ExportDestinationCandidate):
            raise TypeError("typed destination required")
        if self.state not in ("UNKNOWN", "OBSERVED_ABSENT", "OBSERVED_UNMANAGED", "OBSERVED_MANAGED"):
            raise ValueError("unknown observation state")
        object.__setattr__(self, "files", _files(self.files))
        if self.state == "OBSERVED_MANAGED":
            require_uuid(self.output_id, "observed output_id")
            require_uuid(self.workspace_id, "observed workspace_id")
        elif self.output_id is not None or self.workspace_id is not None:
            raise ValueError("no managed identity without a managed observation")
        if self.state in ("UNKNOWN", "OBSERVED_ABSENT") and self.files:
            raise ValueError("unknown/absent observation cannot assert file inventory")

    @property
    def fingerprint(self):
        return _digest(["PRIOR_OUTPUT_OBSERVATION_V1", str(self.observation_id),
            self.destination.fingerprint.digest, self.state,
            str(self.output_id) if self.output_id else None,
            str(self.workspace_id) if self.workspace_id else None, _manifest(self.files)])


@dataclass(frozen=True, slots=True)
class ReplacementReview:
    export_review: ExportReview
    prior: PriorOutputObservation
    context: RequestContext
    status: str
    blockers: tuple[str, ...]
    fingerprint: Fingerprint

    @property
    def replacement_allowed(self):
        return False


def review_replacement(review, prior, context):
    if not isinstance(review, ExportReview) or not isinstance(prior, PriorOutputObservation):
        raise TypeError("typed export review and prior output observation required")
    require_export_review(review)
    ref = review.request.committed_ref
    preview_context = review.preview_context
    if (not isinstance(context, RequestContext) or context.capability not in ("export.replace","export.create")
            or context.scope != str(ref.workspace_id)
            or context.caller != preview_context.caller or context.session_id != preview_context.session_id
            or context.operation_id == preview_context.operation_id):
        raise ValueError("separate exact output context required")
    if context.capability == "export.create" and prior.state != "OBSERVED_ABSENT":
        raise ValueError("new output request requires observed absence")
    if prior.destination != review.request.destination:
        raise ValueError("prior destination does not match review")
    blockers = list(review.blockers)
    blockers.extend(("PRIOR_OUTPUT_AUTHORITY_UNVERIFIED", "PRIOR_OUTPUT_COMPLETENESS_UNVERIFIED",
        "REPLACEMENT_APPROVAL_AUTHORITY_UNAVAILABLE", "BACKUP_EXECUTION_UNAVAILABLE"))
    if prior.state == "OBSERVED_MANAGED" and prior.workspace_id == ref.workspace_id and context.capability == "export.replace":
        status = "REPLACEMENT_REVIEW_REQUIRED"
        blockers.append("VERIFIED_BACKUP_REQUIRED")
        if not prior.files or any(r.fingerprint is None or r.byte_count is None for r in prior.files):
            blockers.append("PRIOR_FILE_EVIDENCE_INCOMPLETE")
    elif prior.state == "OBSERVED_ABSENT":
        status = "NEW_OUTPUT_CANDIDATE_ONLY"
        blockers.append("NEW_OUTPUT_EXPLICIT_APPROVAL_REQUIRED")
    else:
        status = "REPLACEMENT_BLOCKED"
        blockers.append("PRIOR_OUTPUT_UNKNOWN_OR_UNRELATED")
    fingerprint = _digest(["REPLACEMENT_REVIEW_V1", review.review_fingerprint.digest,
        prior.fingerprint.digest, context.caller, context.capability, context.scope,
        str(context.operation_id), str(context.session_id) if context.session_id else None,
        status, list(dict.fromkeys(blockers))])
    return ReplacementReview(review, prior, context, status, tuple(dict.fromkeys(blockers)), fingerprint)


def inspect_replacement_approval(proposal, *, current_review, current_prior, context, approval=None):
    """Exact field binding only; opaque token authenticity/replay not checked."""
    if not isinstance(proposal, ReplacementReview) or review_replacement(
            current_review, current_prior, context) != proposal:
        raise ValueError("replacement context or observation changed")
    if proposal.status != "REPLACEMENT_REVIEW_REQUIRED":
        return "NOT_ELIGIBLE"
    if approval is None:
        return "APPROVAL_REQUIRED"
    if not isinstance(approval, ApprovalRef):
        raise TypeError("typed opaque approval reference required")
    ref = current_review.request.committed_ref
    expected = (approval.purpose == "export.replace" and approval.operation_id == context.operation_id
        and approval.target_id == current_prior.output_id and approval.expected_revision == ref.revision
        and approval.plan_fingerprint == proposal.fingerprint and approval.request_context == context
        and approval.destination_fingerprint == current_prior.destination.fingerprint
        and approval.overwrite_scope == "EXACT_PRIOR_OUTPUT")
    return "BINDING_MATCH_TOKEN_UNVERIFIED" if expected else "APPROVAL_BINDING_MISMATCH"


def inspect_new_output_approval(proposal, *, current_review, current_prior, context, approval=None):
    if not isinstance(proposal, ReplacementReview) or review_replacement(
            current_review, current_prior, context) != proposal:
        raise ValueError("new output context or observation changed")
    if proposal.status != "NEW_OUTPUT_CANDIDATE_ONLY" or context.capability != "export.create":
        return "NOT_ELIGIBLE"
    if approval is None:
        return "APPROVAL_REQUIRED"
    if not isinstance(approval, ApprovalRef):
        raise TypeError("typed opaque approval reference required")
    ref = current_review.request.committed_ref
    expected = (approval.purpose == "export.create" and approval.operation_id == context.operation_id
        and approval.target_id == ref.workspace_id and approval.expected_revision == ref.revision
        and approval.plan_fingerprint == proposal.fingerprint and approval.request_context == context
        and approval.destination_fingerprint == current_prior.destination.fingerprint
        and approval.overwrite_scope == "OBSERVED_ABSENT_TARGET")
    return "BINDING_MATCH_TOKEN_UNVERIFIED" if expected else "APPROVAL_BINDING_MISMATCH"


@dataclass(frozen=True, slots=True)
class BackupObservation:
    backup_id: UUID
    location: ExportDestinationCandidate
    prior_fingerprint: Fingerprint
    files: tuple[OutputFileStamp, ...]

    def __post_init__(self):
        require_uuid(self.backup_id, "backup_id")
        if not isinstance(self.location, ExportDestinationCandidate) or not isinstance(self.prior_fingerprint, Fingerprint):
            raise TypeError("typed backup location and prior fingerprint required")
        object.__setattr__(self, "files", _files(self.files))

    @property
    def fingerprint(self):
        return _digest(["BACKUP_OBSERVATION_V1", str(self.backup_id),
            self.location.fingerprint.digest, self.prior_fingerprint.digest, _manifest(self.files)])


@dataclass(frozen=True, slots=True)
class BackupReview:
    proposal_fingerprint: Fingerprint
    backup_fingerprint: Fingerprint | None
    missing: tuple[str, ...]
    unexpected: tuple[str, ...]
    mismatched: tuple[str, ...]
    unknown: tuple[str, ...]
    blockers: tuple[str, ...]
    status: str

    @property
    def replacement_allowed(self):
        return False

    @property
    def backup_created(self):
        return False


def review_backup(proposal, backup, *, current_review, current_prior, context,
                  expected_backup_fingerprint):
    """Compare supplied observations; never attest that a backup was made."""
    if not isinstance(proposal, ReplacementReview) or review_replacement(
            current_review, current_prior, context) != proposal:
        raise ValueError("replacement context or prior observation changed")
    if proposal.status != "REPLACEMENT_REVIEW_REQUIRED":
        raise ValueError("exact related managed output required")
    blockers = list(proposal.blockers)
    blockers.extend(("BACKUP_PHYSICAL_BOUNDARY_UNVERIFIED", "BACKUP_DURABILITY_UNVERIFIED",
                     "BACKUP_INVENTORY_COMPLETENESS_UNVERIFIED", "BACKUP_EXECUTION_RECEIPT_UNAVAILABLE"))
    if backup is None:
        if expected_backup_fingerprint is not None:
            raise ValueError("backup observation missing")
        blockers.append("BACKUP_OBSERVATION_UNAVAILABLE")
        return BackupReview(proposal.fingerprint, None, (), (), (), (),
            tuple(dict.fromkeys(blockers)), "UNAVAILABLE")
    if not isinstance(backup, BackupObservation) or not isinstance(expected_backup_fingerprint, Fingerprint):
        raise TypeError("exact backup observation and fingerprint required")
    if backup.fingerprint != expected_backup_fingerprint or backup.prior_fingerprint != current_prior.fingerprint:
        raise ValueError("backup observation or prior binding changed")
    # Reject identical/alias logical folder. Distinct roots are not physical proof.
    if (backup.location.root_ref == current_prior.destination.root_ref
            and backup.location.folder.casefold() == current_prior.destination.folder.casefold()):
        raise ValueError("backup cannot be the output itself")
    if backup.backup_id == current_prior.output_id:
        raise ValueError("backup identity must be independent")
    before = {r.path: r for r in current_prior.files}
    after = {r.path: r for r in backup.files}
    missing = tuple(sorted(before.keys() - after.keys()))
    unexpected = tuple(sorted(after.keys() - before.keys()))
    shared = before.keys() & after.keys()
    unknown = tuple(sorted(p for p in shared if None in (
        before[p].fingerprint, before[p].byte_count, after[p].fingerprint, after[p].byte_count)))
    mismatched = tuple(sorted(p for p in shared if (
        before[p].fingerprint is not None and after[p].fingerprint is not None
        and before[p].fingerprint != after[p].fingerprint) or (
        before[p].byte_count is not None and after[p].byte_count is not None
        and before[p].byte_count != after[p].byte_count)))
    if missing: blockers.append("BACKUP_FILES_MISSING")
    if unexpected: blockers.append("BACKUP_FILES_UNEXPECTED")
    if mismatched: blockers.append("BACKUP_FILES_MISMATCH")
    if unknown or not before: blockers.append("BACKUP_FILE_EVIDENCE_INCOMPLETE")
    status = ("OBSERVATIONS_MATCH_ONLY" if before and not (missing or unexpected or mismatched or unknown)
              else "BACKUP_REVIEW_BLOCKED")
    return BackupReview(proposal.fingerprint, backup.fingerprint, missing, unexpected,
        mismatched, unknown, tuple(dict.fromkeys(blockers)), status)
