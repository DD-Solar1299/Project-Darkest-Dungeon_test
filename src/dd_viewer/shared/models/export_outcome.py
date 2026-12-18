"""HS20-09–11: read-only outcome report and separate restore review.

No actual receipt, game validation, output, restore, token authentication or
physical location proof. All reported events describe supplied observations.
"""
from dataclasses import dataclass, field
import json
from dd_viewer.shared.contracts.context import ApprovalRef, RequestContext
from dd_viewer.shared.models.export_replacement import PriorOutputObservation, review_backup
from dd_viewer.shared.models.export_publication import (
    _exact, review_temporary_output, review_publication_failure,
)
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.workspace import _digest


@dataclass(frozen=True, slots=True)
class ExportOutcomeReview:
    proposal_fingerprint: Fingerprint
    review_status: str
    selected_file_count: int
    temporary_observed_count: int | None
    failure_code: str | None
    blockers: tuple[str, ...]
    log_preview: bytes = field(repr=False)

    @property
    def actual_file_count(self):
        return None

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

    @property
    def success(self):
        return False

    @property
    def actual_log_created(self):
        return False


def build_export_outcome_review(proposal, *, current_review, current_prior, context,
        temporary=None, expected_temporary_fingerprint=None, backup=None,
        expected_backup_fingerprint=None, approval=None, failure=None,
        observed_output=None, expected_observed_fingerprint=None):
    _exact(proposal, current_review, current_prior, context)
    temp = review_temporary_output(proposal, temporary, current_review=current_review,
        current_prior=current_prior, context=context,
        expected_temporary_fingerprint=expected_temporary_fingerprint, backup=backup,
        expected_backup_fingerprint=expected_backup_fingerprint, approval=approval)
    recovery = None
    if failure is not None:
        recovery = review_publication_failure(proposal, failure, current_review=current_review,
            current_prior=current_prior, context=context, observed_output=observed_output,
            expected_observed_fingerprint=expected_observed_fingerprint, backup=backup,
            expected_backup_fingerprint=expected_backup_fingerprint)
    elif observed_output is not None or expected_observed_fingerprint is not None:
        raise ValueError("post-failure observation requires failure context")
    blockers = tuple(dict.fromkeys((*temp.blockers, *(recovery.blockers if recovery else ()),
        "ACTUAL_EXPORT_RECEIPT_UNAVAILABLE", "ACTUAL_GAME_TEST_UNAVAILABLE")))
    status = recovery.status if recovery else temp.status
    count = len(current_review.files)
    observed_count = len(temporary.files) if temporary is not None else None
    events = [{"kind":"EXPORT_REVIEW", "proposal":proposal.fingerprint.digest,
        "operation_id":str(context.operation_id), "workspace_id":str(current_review.request.committed_ref.workspace_id),
        "workspace_revision":current_review.request.committed_ref.revision,
        "selected_file_count":count, "temporary_observed_count":observed_count,
        "actual_file_count":None, "status":status}]
    for row in current_review.files:
        events.append({"kind":"SELECTED_FILE", "path":row.path,
            "sha256":row.fingerprint.digest, "bytes":row.byte_count, "execution":"NOT_RUN"})
    if temp.difference is not None:
        events.append({"kind":"TEMPORARY_COMPARISON", "status":temp.status,
            "missing":temp.difference.missing, "unexpected":temp.difference.unexpected,
            "mismatched":temp.difference.mismatched, "unknown":temp.difference.unknown})
    if recovery is not None:
        events.append({"kind":"SUPPLIED_FAILURE", "phase":failure.phase, "code":failure.code,
            "status":recovery.status, "preserve_backup_required":True,
            "backup_location_candidate":None if recovery.backup_location is None else {
                "root_ref":str(recovery.backup_location.root_ref),
                "revision":recovery.backup_location.revision, "folder":recovery.backup_location.folder}})
    events.extend({"kind":"BLOCKER", "code":code} for code in blockers)
    events.append({"kind":"EXECUTION", "output":"NOT_RUN", "game_recognition":"NOT_RUN",
        "activation":"NOT_RUN", "actual_application":"NOT_RUN", "success":False})
    raw = ("\n".join(json.dumps(e,ensure_ascii=False,sort_keys=True,separators=(",",":"))
        for e in events)+"\n").encode("utf-8")
    return ExportOutcomeReview(proposal.fingerprint,status,count,observed_count,
        failure.code if failure else None,blockers,raw)


@dataclass(frozen=True, slots=True)
class RestoreReview:
    proposal_fingerprint: Fingerprint
    backup_fingerprint: Fingerprint
    target_fingerprint: Fingerprint
    context: RequestContext
    overwrite_scope: str | None
    status: str
    blockers: tuple[str, ...]
    fingerprint: Fingerprint

    @property
    def restore_allowed(self):
        return False


def review_restore(proposal, backup, target, *, current_review, current_prior, context,
        restore_context, expected_backup_fingerprint, expected_target_fingerprint):
    """Separate restoration request bound to backup and fresh target observation."""
    _exact(proposal, current_review, current_prior, context)
    if proposal.status != "REPLACEMENT_REVIEW_REQUIRED":
        raise ValueError("related managed prior output required")
    ref = current_review.request.committed_ref
    if (not isinstance(restore_context, RequestContext) or restore_context.capability != "export.restore"
            or restore_context.scope != str(ref.workspace_id)
            or restore_context.caller != context.caller or restore_context.session_id != context.session_id
            or restore_context.operation_id in (context.operation_id,current_review.preview_context.operation_id)):
        raise ValueError("separate exact restore request required")
    if backup is None:
        raise ValueError("explicit backup observation required")
    verified = review_backup(proposal, backup, current_review=current_review,
        current_prior=current_prior, context=context, expected_backup_fingerprint=expected_backup_fingerprint)
    if (not isinstance(target, PriorOutputObservation) or not isinstance(expected_target_fingerprint,Fingerprint)
            or target.fingerprint != expected_target_fingerprint or target.destination != current_prior.destination
            or target.observation_id == current_prior.observation_id):
        raise ValueError("fresh exact target observation required")
    blockers = list(verified.blockers)
    blockers.extend(("RESTORE_EXPLICIT_APPROVAL_REQUIRED","RESTORE_APPROVAL_AUTHORITY_UNAVAILABLE",
        "RESTORE_TARGET_PHYSICAL_IDENTITY_UNVERIFIED","RESTORE_PRE_EFFECT_RECHECK_REQUIRED",
        "RESTORE_EXECUTION_UNAVAILABLE","PRESERVE_BACKUP_NO_CLEANUP"))
    scope = None
    if target.state == "OBSERVED_ABSENT":
        scope = "OBSERVED_ABSENT_TARGET"
    elif (target.state == "OBSERVED_MANAGED" and target.workspace_id == ref.workspace_id
          and target.output_id == current_prior.output_id and bool(target.files)
          and all(f.fingerprint is not None and f.byte_count is not None for f in target.files)):
        scope = "EXACT_OBSERVED_TARGET"
    else:
        blockers.append("RESTORE_TARGET_UNKNOWN_OR_UNRELATED")
    if verified.status != "OBSERVATIONS_MATCH_ONLY":
        blockers.append("RESTORE_BACKUP_OBSERVATION_MISMATCH")
    status = ("RESTORE_CONFIRMATION_REQUIRED" if scope is not None
        and verified.status == "OBSERVATIONS_MATCH_ONLY" else "RESTORE_REVIEW_BLOCKED")
    fingerprint = _digest(["RESTORE_REVIEW_V1", proposal.fingerprint.digest,backup.fingerprint.digest,
        target.fingerprint.digest,restore_context.caller,restore_context.capability,restore_context.scope,
        str(restore_context.operation_id),str(restore_context.session_id) if restore_context.session_id else None,
        scope,status,list(dict.fromkeys(blockers))])
    return RestoreReview(proposal.fingerprint,backup.fingerprint,target.fingerprint,restore_context,
        scope,status,tuple(dict.fromkeys(blockers)),fingerprint)


def inspect_restore_approval(restore, proposal, backup, target, *, current_review, current_prior,
        context, restore_context, expected_backup_fingerprint, expected_target_fingerprint, approval=None):
    if not isinstance(restore, RestoreReview) or review_restore(proposal,backup,target,
        current_review=current_review,current_prior=current_prior,context=context,restore_context=restore_context,
        expected_backup_fingerprint=expected_backup_fingerprint,expected_target_fingerprint=expected_target_fingerprint)!=restore:
        raise ValueError("restore context or observations changed")
    if restore.status != "RESTORE_CONFIRMATION_REQUIRED":
        return "NOT_ELIGIBLE"
    if approval is None:
        return "APPROVAL_REQUIRED"
    if not isinstance(approval, ApprovalRef):
        raise TypeError("typed opaque approval reference required")
    ref = current_review.request.committed_ref
    matches = (approval.purpose=="export.restore" and approval.operation_id==restore_context.operation_id
        and approval.target_id==backup.backup_id and approval.expected_revision==ref.revision
        and approval.plan_fingerprint==restore.fingerprint and approval.request_context==restore_context
        and approval.destination_fingerprint==target.destination.fingerprint
        and approval.overwrite_scope==restore.overwrite_scope)
    return "BINDING_MATCH_TOKEN_UNVERIFIED" if matches else "APPROVAL_BINDING_MISMATCH"
