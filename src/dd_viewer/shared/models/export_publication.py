"""HS20-06–08: review candidate temporary output and failure observations.

No I09 effect, receipt, recovery action, actual success or backup deletion.
Inputs are supplied observations, not trusted current OS state.
"""
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.identity import Fingerprint, require_uuid
from dd_viewer.shared.models.export import ExportDestinationCandidate
from dd_viewer.shared.models.export_replacement import (
    OutputFileStamp, PriorOutputObservation, ReplacementReview,
    _files, _manifest, review_replacement, inspect_replacement_approval, inspect_new_output_approval, review_backup,
)
from dd_viewer.shared.models.workspace import _digest


@dataclass(frozen=True, slots=True)
class InventoryDifference:
    missing: tuple[str, ...]
    unexpected: tuple[str, ...]
    mismatched: tuple[str, ...]
    unknown: tuple[str, ...]

    @property
    def matches(self):
        return not (self.missing or self.unexpected or self.mismatched or self.unknown)


def compare_inventory(expected, observed):
    before = {r.path:r for r in _files(expected)}
    after = {r.path:r for r in _files(observed)}
    shared = before.keys() & after.keys()
    unknown = tuple(sorted(p for p in shared if None in (
        before[p].fingerprint, before[p].byte_count, after[p].fingerprint, after[p].byte_count)))
    mismatched = tuple(sorted(p for p in shared if (
        before[p].fingerprint is not None and after[p].fingerprint is not None
        and before[p].fingerprint != after[p].fingerprint) or (
        before[p].byte_count is not None and after[p].byte_count is not None
        and before[p].byte_count != after[p].byte_count)))
    return InventoryDifference(tuple(sorted(before.keys()-after.keys())),
        tuple(sorted(after.keys()-before.keys())), mismatched, unknown)


def _same_folder(a, b):
    return a.root_ref == b.root_ref and a.folder.casefold() == b.folder.casefold()


def _exact(proposal, current_review, current_prior, context):
    if not isinstance(proposal, ReplacementReview) or review_replacement(
            current_review, current_prior, context) != proposal:
        raise ValueError("stale or mismatched replacement review")


@dataclass(frozen=True, slots=True)
class TemporaryOutputObservation:
    temporary_id: UUID
    location: ExportDestinationCandidate
    proposal_fingerprint: Fingerprint
    files: tuple[OutputFileStamp, ...]

    def __post_init__(self):
        require_uuid(self.temporary_id, "temporary_id")
        if not isinstance(self.location, ExportDestinationCandidate) or not isinstance(self.proposal_fingerprint, Fingerprint):
            raise TypeError("typed temporary location and proposal fingerprint required")
        object.__setattr__(self, "files", _files(self.files))

    @property
    def fingerprint(self):
        return _digest(["TEMPORARY_OUTPUT_OBSERVATION_V1", str(self.temporary_id),
            self.location.fingerprint.digest, self.proposal_fingerprint.digest, _manifest(self.files)])


@dataclass(frozen=True, slots=True)
class TemporaryOutputReview:
    proposal_fingerprint: Fingerprint
    temporary_fingerprint: Fingerprint | None
    backup_fingerprint: Fingerprint | None
    difference: InventoryDifference | None
    approval_status: str
    status: str
    blockers: tuple[str, ...]

    @property
    def publish_allowed(self):
        return False

    @property
    def output_status(self):
        return "NOT_RUN"


def review_temporary_output(proposal, temporary, *, current_review, current_prior, context,
                            expected_temporary_fingerprint, backup=None,
                            expected_backup_fingerprint=None, approval=None):
    """Check unchanged selected files only, not a verified final PackagePlan."""
    _exact(proposal, current_review, current_prior, context)
    blockers = list(proposal.blockers)
    blockers.extend(("TEMPORARY_OUTPUT_EXECUTION_UNAVAILABLE", "FINAL_PACKAGE_MEMBERSHIP_UNVERIFIED",
                     "TEMPORARY_METADATA_VALIDATION_UNAVAILABLE", "TEMPORARY_PHYSICAL_BOUNDARY_UNVERIFIED",
                     "PRE_PUBLICATION_RECHECK_REQUIRED", "ATOMIC_PUBLICATION_UNVERIFIED"))
    approval_inspector = (inspect_new_output_approval if proposal.status == "NEW_OUTPUT_CANDIDATE_ONLY"
                          else inspect_replacement_approval)
    approval_status = approval_inspector(proposal, current_review=current_review,
        current_prior=current_prior, context=context, approval=approval)
    if proposal.status == "NEW_OUTPUT_CANDIDATE_ONLY" and approval_status != "BINDING_MATCH_TOKEN_UNVERIFIED":
        blockers.append("NEW_OUTPUT_APPROVAL_BINDING_MISSING")
    backup_review = None
    if proposal.status == "REPLACEMENT_REVIEW_REQUIRED":
        backup_review = review_backup(proposal, backup, current_review=current_review,
            current_prior=current_prior, context=context, expected_backup_fingerprint=expected_backup_fingerprint)
        blockers.extend(backup_review.blockers)
        if backup_review.status != "OBSERVATIONS_MATCH_ONLY":
            blockers.append("PRE_PUBLICATION_BACKUP_REVIEW_BLOCKED")
        if approval_status != "BINDING_MATCH_TOKEN_UNVERIFIED":
            blockers.append("PRE_PUBLICATION_APPROVAL_BINDING_MISSING")
    elif backup is not None or expected_backup_fingerprint is not None:
        raise ValueError("backup does not bind to a related managed prior output")
    if temporary is None:
        if expected_temporary_fingerprint is not None:
            raise ValueError("temporary observation missing")
        blockers.append("TEMPORARY_OBSERVATION_UNAVAILABLE")
        return TemporaryOutputReview(proposal.fingerprint, None,
            backup_review.backup_fingerprint if backup_review else None, None, approval_status,
            "UNAVAILABLE", tuple(dict.fromkeys(blockers)))
    if not isinstance(temporary, TemporaryOutputObservation) or not isinstance(expected_temporary_fingerprint, Fingerprint):
        raise TypeError("exact temporary observation and fingerprint required")
    if temporary.fingerprint != expected_temporary_fingerprint or temporary.proposal_fingerprint != proposal.fingerprint:
        raise ValueError("temporary observation or proposal changed")
    if _same_folder(temporary.location, current_prior.destination) or temporary.temporary_id == current_prior.output_id:
        raise ValueError("temporary output cannot alias destination")
    if backup is not None and (_same_folder(temporary.location, backup.location) or temporary.temporary_id == backup.backup_id):
        raise ValueError("temporary output cannot alias backup")
    expected = tuple(OutputFileStamp(f.path, f.fingerprint, f.byte_count) for f in current_review.files)
    diff = compare_inventory(expected, temporary.files)
    if diff.missing: blockers.append("TEMPORARY_SELECTED_FILES_MISSING")
    if diff.unexpected: blockers.append("TEMPORARY_FILES_OUTSIDE_SELECTION")
    if diff.mismatched: blockers.append("TEMPORARY_SELECTED_FILES_MISMATCH")
    if diff.unknown: blockers.append("TEMPORARY_FILE_EVIDENCE_INCOMPLETE")
    eligible = ((proposal.status == "NEW_OUTPUT_CANDIDATE_ONLY"
                 and approval_status == "BINDING_MATCH_TOKEN_UNVERIFIED") or
        (proposal.status == "REPLACEMENT_REVIEW_REQUIRED"
         and approval_status == "BINDING_MATCH_TOKEN_UNVERIFIED"
         and backup_review.status == "OBSERVATIONS_MATCH_ONLY"))
    status = "SELECTED_FILE_OBSERVATIONS_MATCH_ONLY" if expected and diff.matches and eligible else "TEMPORARY_REVIEW_BLOCKED"
    return TemporaryOutputReview(proposal.fingerprint, temporary.fingerprint,
        backup_review.backup_fingerprint if backup_review else None, diff, approval_status,
        status, tuple(dict.fromkeys(blockers)))


@dataclass(frozen=True, slots=True)
class PublicationFailureObservation:
    failure_id: UUID
    proposal_fingerprint: Fingerprint
    phase: str
    code: str

    def __post_init__(self):
        require_uuid(self.failure_id, "failure_id")
        if not isinstance(self.proposal_fingerprint, Fingerprint):
            raise TypeError("typed proposal fingerprint required")
        if self.phase not in ("BACKUP_FAILED", "TEMP_WRITE_FAILED", "TEMP_VALIDATION_FAILED",
                              "PUBLICATION_FAILED", "RECOVERY_FAILED"):
            raise ValueError("unknown failure phase")
        if self.code not in ("DISK_FULL", "PERMISSION_DENIED", "VALIDATION_FAILED",
                            "IO_ERROR", "CONTEXT_CHANGED", "OUTCOME_UNKNOWN", "CANCELLED"):
            raise ValueError("unknown failure code")


@dataclass(frozen=True, slots=True)
class FailureRecoveryReview:
    failure: PublicationFailureObservation
    prior_fingerprint: Fingerprint
    observed_output_fingerprint: Fingerprint | None
    difference: InventoryDifference | None
    backup_fingerprint: Fingerprint | None
    backup_location: ExportDestinationCandidate | None
    status: str
    blockers: tuple[str, ...]

    @property
    def preserve_backup_required(self):
        return True

    @property
    def cleanup_allowed(self):
        return False

    @property
    def restored(self):
        return False

    @property
    def output_status(self):
        return "NOT_RUN"

    @property
    def recovery_allowed(self):
        return False


def review_publication_failure(proposal, failure, *, current_review, current_prior, context,
                               observed_output=None, expected_observed_fingerprint=None,
                               backup=None, expected_backup_fingerprint=None):
    """Review a supplied failure scenario, never claim actual recovery.

    The original prior observation is the baseline, not a new current state.
    Even pre-publication failures need a new observation before preservation can
    be assessed. Preserve any backup on failure; no purge/cleanup is permitted.
    """
    _exact(proposal, current_review, current_prior, context)
    if not isinstance(failure, PublicationFailureObservation) or failure.proposal_fingerprint != proposal.fingerprint:
        raise ValueError("failure observation must bind to exact proposal")
    blockers = list(proposal.blockers)
    blockers.extend(("FAILURE_OBSERVATION_NOT_EXECUTION_RECEIPT", "RECOVERY_PHYSICAL_STATE_UNVERIFIED",
                     "RECOVERY_EXPLICIT_APPROVAL_REQUIRED", "RECOVERY_EXECUTION_UNAVAILABLE",
                     "PRESERVE_BACKUP_NO_CLEANUP"))
    backup_review = None
    if proposal.status == "REPLACEMENT_REVIEW_REQUIRED":
        backup_review = review_backup(proposal, backup, current_review=current_review,
            current_prior=current_prior, context=context, expected_backup_fingerprint=expected_backup_fingerprint)
        blockers.extend(backup_review.blockers)
        if backup_review.status != "OBSERVATIONS_MATCH_ONLY":
            blockers.append("RECOVERY_BACKUP_UNVERIFIED")
    elif backup is not None or expected_backup_fingerprint is not None:
        raise ValueError("unrelated backup observation")
    diff = None
    matches = False
    if observed_output is None:
        if expected_observed_fingerprint is not None:
            raise ValueError("post-failure output observation missing")
        blockers.append("POST_FAILURE_OUTPUT_UNOBSERVED")
    else:
        if not isinstance(observed_output, PriorOutputObservation) or not isinstance(expected_observed_fingerprint, Fingerprint):
            raise TypeError("exact post-failure observation and fingerprint required")
        if (observed_output.fingerprint != expected_observed_fingerprint
                or observed_output.destination != current_prior.destination
                or observed_output.observation_id == current_prior.observation_id):
            raise ValueError("stale or unrelated post-failure output observation")
        if proposal.status == "REPLACEMENT_REVIEW_REQUIRED":
            diff = compare_inventory(current_prior.files, observed_output.files)
            matches = (observed_output.state == "OBSERVED_MANAGED"
                and observed_output.output_id == current_prior.output_id
                and observed_output.workspace_id == current_prior.workspace_id
                and bool(current_prior.files) and diff.matches)
        elif proposal.status == "NEW_OUTPUT_CANDIDATE_ONLY":
            matches = observed_output.state == "OBSERVED_ABSENT"
    if failure.phase == "RECOVERY_FAILED":
        status = "RECOVERY_FAILURE_REVIEW"
        blockers.append("RECOVERY_FAILURE_REPORTED")
    elif matches:
        status = "PRIOR_STATE_OBSERVATIONS_MATCH_ONLY"
    else:
        status = "RECOVERY_REQUIRED_OR_STATE_UNKNOWN"
        blockers.append("PRIOR_STATE_NOT_ESTABLISHED")
    if backup is None:
        blockers.append("BACKUP_LOCATION_UNAVAILABLE")
    return FailureRecoveryReview(failure, current_prior.fingerprint,
        observed_output.fingerprint if observed_output else None, diff,
        backup_review.backup_fingerprint if backup_review else None,
        backup.location if backup is not None else None, status, tuple(dict.fromkeys(blockers)))
