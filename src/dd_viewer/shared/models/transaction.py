"""Synthetic transaction projections, not durable storage or effect authority."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.workspace import WorkspaceRef


class JournalState(str,Enum):
    PREPARING="PREPARING"
    PREPARED="PREPARED"
    PROMOTED="PROMOTED"
    COMMITTED="COMMITTED"
    INDEX_PENDING="INDEX_PENDING"
    COMPLETED="COMPLETED"
    ABORTED="ABORTED"
    RECOVERY_REQUIRED="RECOVERY_REQUIRED"


@dataclass(frozen=True,slots=True)
class CurrentPointer:
    ref: WorkspaceRef
    transaction_id: UUID
    manifest_fingerprint: Fingerprint


@dataclass(frozen=True,slots=True)
class CommitPlan:
    operation_id: UUID
    transaction_id: UUID
    workspace_id: UUID
    previous: CurrentPointer|None
    generation: int
    draft_fingerprint: Fingerprint
    proposed: CurrentPointer
    index_revision: int
    ruleset_version: str


@dataclass(frozen=True,slots=True)
class JournalEntry:
    plan: CommitPlan
    state: JournalState
    validation_report_id: UUID|None=None
    reason: str|None=None


@dataclass(frozen=True,slots=True)
class CommitReceipt:
    plan: CommitPlan
    state: JournalState
    committed: CurrentPointer|None
    reason: str|None=None

    @property
    def saved(self):
        return self.committed is not None and self.state in (
            JournalState.COMMITTED,JournalState.INDEX_PENDING,JournalState.COMPLETED)


@dataclass(frozen=True,slots=True)
class RegistryEntry:
    pointer: CurrentPointer
    state: JournalState


@dataclass(frozen=True,slots=True)
class ReaderLease:
    lease_id: UUID
    pointer: CurrentPointer
