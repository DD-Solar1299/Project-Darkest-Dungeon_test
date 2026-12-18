"""Volatile recovery projections; no storage format or permission grant."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.workspace import WorkspaceDraft,WorkspaceRef,_digest
from dd_viewer.shared.models.identity import Fingerprint,require_uuid

@dataclass(frozen=True,slots=True)
class AutosavePolicy:
    minutes: int|None=5
    def __post_init__(self):
        if self.minutes is not None and (type(self.minutes) is not int or self.minutes not in (1,3,5,10,15)):
            raise ValueError("unsupported autosave interval")

@dataclass(frozen=True,slots=True)
class BackupPolicy:
    enabled: bool=True
    count: int=10
    def __post_init__(self):
        if type(self.enabled) is not bool or type(self.count) is not int or self.count not in (5,10,20):
            raise ValueError("unsupported backup policy")

class AutosaveStatus(str,Enum):
    OFF="OFF"
    CLEAN="CLEAN"
    NOT_DUE="NOT_DUE"
    BUSY="BUSY"
    UNCHANGED="UNCHANGED"
    CAPTURED="CAPTURED"
    FAILED="FAILED"
    STALE="STALE"

@dataclass(frozen=True,slots=True)
class RecoveryDraft:
    recovery_id: UUID
    draft: WorkspaceDraft
    created_at: datetime
    fingerprint: Fingerprint
    def __post_init__(self):
        require_uuid(self.recovery_id,"recovery_id")
        if not isinstance(self.draft,WorkspaceDraft) or not self.draft.dirty:
            raise ValueError("dirty draft required")
        if not isinstance(self.created_at,datetime) or self.created_at.utcoffset() is None:
            raise ValueError("timezone-aware creation time required")
        if self.fingerprint!=self.compute():
            raise ValueError("recovery digest mismatch")
    def compute(self):
        return _digest([str(self.recovery_id),self.draft.fingerprint.digest,self.created_at.isoformat()])

@dataclass(frozen=True,slots=True)
class AutosaveResult:
    status: AutosaveStatus
    recovery: RecoveryDraft|None=None

@dataclass(frozen=True,slots=True)
class RestorePreview:
    workspace_id: UUID
    expected_current: WorkspaceRef
    expected_draft: Fingerprint
    source_fingerprint: Fingerprint
    result: WorkspaceDraft
    stale_base: bool
