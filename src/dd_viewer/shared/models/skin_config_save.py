"""HS-18-12 pure reconciliation with existing Workspace transaction DTOs.

The trusted A13/I08 owner must supply verified snapshots/receipts. These
comparisons are not a durable commit, recovery engine, registry writer or
proof of physical safety. No automatic retry or replacement of last good.
"""
from dataclasses import dataclass,replace
from dd_viewer.shared.models.identity import require_uuid
from dd_viewer.shared.models.workspace import WorkspaceDraft,WorkspaceSnapshot,WorkspaceRef,files_fingerprint
from dd_viewer.shared.models.transaction import CurrentPointer,CommitReceipt,CommitPlan,JournalState
from dd_viewer.shared.models.skin_config import SkinConfig,prepare_config_file,read_committed_config,config_dirty

def pointer_of(snapshot):
    if not isinstance(snapshot,WorkspaceSnapshot):raise ValueError("typed snapshot required")
    return CurrentPointer(snapshot.ref,snapshot.transaction_id,snapshot.fingerprint)

@dataclass(frozen=True,slots=True)
class ConfigSaveProposal:
    before: WorkspaceDraft
    frozen: WorkspaceDraft
    config: SkinConfig
    previous: WorkspaceSnapshot|None
    file_id: object
    operation_id: object
    expected_existing: object=None

def prepare_config_save(draft,config,file_id,operation_id,*,previous=None,expected_existing=None):
    require_uuid(operation_id,"operation_id")
    proposed=prepare_config_file(draft,config,file_id,expected_existing=expected_existing)
    if draft.base_ref is None:
        if previous is not None:raise ValueError("unexpected previous snapshot")
    elif (not isinstance(previous,WorkspaceSnapshot) or previous.ref!=draft.base_ref or
        files_fingerprint(previous.files)!=draft.base_fingerprint):
        raise ValueError("exact last committed snapshot required")
    files=tuple(f for f in draft.files if f.path!=proposed.path)+(proposed,)
    frozen=replace(draft,files=files,generation=draft.generation+1)
    return ConfigSaveProposal(draft,frozen,config,previous,file_id,operation_id,expected_existing)

@dataclass(frozen=True,slots=True)
class ConfigSaveReview:
    proposal: ConfigSaveProposal
    status: str
    previous_config: SkinConfig|None
    committed_config: SkinConfig|None
    dirty: bool
    previous_projection_verified: bool
    commit_projection_verified: bool=False
    retry_blocked: bool=True
    # Registry updates belong to A13's real confirmed explicit commit.
    @property
    def registry_write_allowed(self):return False
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def inspect_config_save(proposal,current,receipt,*,observed_pointer=None,observed_snapshot=None):
    if not isinstance(proposal,ConfigSaveProposal) or prepare_config_save(proposal.before,proposal.config,proposal.file_id,proposal.operation_id,
        previous=proposal.previous,expected_existing=proposal.expected_existing)!=proposal:
        raise ValueError("exact save proposal required")
    if (not isinstance(current,SkinConfig) or (current.workspace_id,current.plan_id,current.base_revision)!=
        (proposal.config.workspace_id,proposal.config.plan_id,proposal.config.base_revision) or
        current.draft_generation<proposal.config.draft_generation or
        (current.draft_generation==proposal.config.draft_generation and current!=proposal.config)):
        raise ValueError("current configuration lineage mismatch")
    prev=proposal.previous
    old=pointer_of(prev) if prev else None
    previous_config=read_committed_config(prev,proposal.config.plan_id).config if prev else None
    def result(status,*,committed=None,verified=False,old_verified=False,dirty=True):
        return ConfigSaveReview(proposal,status,previous_config,committed,dirty,old_verified,verified)
    if receipt is None:
        return result("SAVE_OUTCOME_UNKNOWN")
    if not isinstance(receipt,CommitReceipt) or not isinstance(receipt.plan,CommitPlan):
        raise ValueError("typed receipt required")
    plan=receipt.plan
    frozen=proposal.frozen
    if (plan.operation_id!=proposal.operation_id or plan.workspace_id!=frozen.workspace_id or plan.previous!=old or
        plan.generation!=frozen.generation or plan.draft_fingerprint!=frozen.fingerprint):
        raise ValueError("receipt does not match frozen save")
    rev=0 if old is None else old.ref.revision+1
    expected=WorkspaceSnapshot(WorkspaceRef(frozen.workspace_id,rev),old.ref.revision if old else None,plan.transaction_id,frozen.files)
    if plan.proposed!=pointer_of(expected):raise ValueError("proposed manifest mismatch")
    # Evidence must be paired: an alleged pointer alone is not proof.
    if observed_pointer is not None and not isinstance(observed_pointer,CurrentPointer):
        raise ValueError("typed observed pointer required")
    if observed_snapshot is not None and (not isinstance(observed_snapshot,WorkspaceSnapshot) or pointer_of(observed_snapshot)!=observed_pointer):
        raise ValueError("observed snapshot and pointer mismatch")
    if receipt.state is JournalState.ABORTED:
        if receipt.committed is not None:raise ValueError("inconsistent aborted receipt")
        # No prior revision: absence of a pointer is not proof of durable
        # absence, so report the narrower synthetic observation.
        if observed_pointer==old and observed_snapshot==prev:
            return result("PRECOMMIT_ABORTED_PREVIOUS_PROJECTION_UNCHANGED",old_verified=prev is not None)
        return result("RECOVERY_REQUIRED")
    if receipt.state is JournalState.RECOVERY_REQUIRED:
        if receipt.committed is not None:raise ValueError("unconfirmed receipt cannot claim commit")
        return result("RECOVERY_REQUIRED")
    if receipt.state not in (JournalState.COMMITTED,JournalState.COMPLETED,JournalState.INDEX_PENDING) or receipt.committed!=plan.proposed:
        return result("SAVE_OUTCOME_UNKNOWN")
    if observed_pointer!=plan.proposed or observed_snapshot!=expected:
        return result("RECOVERY_REQUIRED")
    saved=read_committed_config(observed_snapshot,proposal.config.plan_id).config
    if saved!=proposal.config:raise ValueError("committed configuration mismatch")
    # A successful frozen commit cannot clear edits made after the freeze.
    dirty=current.draft_generation>proposal.config.draft_generation or config_dirty(current,saved)
    return result("COMMIT_PROJECTION_INDEX_PENDING" if receipt.state is JournalState.INDEX_PENDING else "COMMIT_PROJECTION_CONFIRMED",
        committed=saved,verified=True,dirty=dirty)
