"""Synthetic acquisition/copy planning DTOs. Receipts here are not durable effects."""
from dataclasses import dataclass,field
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.identity import Fingerprint,SourceRef,SourceType,SourceStatus,require_uuid,require_revision
from dd_viewer.shared.models.file_ref import _relative_path
from dd_viewer.shared.models.workspace import WorkspaceOrigin,WorkspaceRef,_digest

class CopyMode(str,Enum):
    REGISTERED="REGISTERED"
    EXTERNAL="EXTERNAL"

class CopyStatus(str,Enum):
    READY="READY"
    SKIPPED="SKIPPED"
    CONFLICT="CONFLICT"
    ERROR="ERROR"
    BLOCKED="BLOCKED"
    STAGED="STAGED"
    CANCELLED="CANCELLED"

class ConflictKind(str,Enum):
    PATH="PATH"
    CASE="CASE"
    PREFIX="PREFIX"
    IDENTITY="IDENTITY"


@dataclass(frozen=True,slots=True)
class SelectedInput:
    """Opaque selected input and relative path from a trusted adapter.
    External selections are not registered SourceRefs or actual OS proof.
    """
    input_id: UUID
    relative_path: str
    fingerprint: Fingerprint
    size: int
    origin: WorkspaceOrigin|None=None

    def __post_init__(self):
        require_uuid(self.input_id,"input_id")
        if not _relative_path(self.relative_path):
            raise ValueError("canonical input path required")
        require_revision(self.size,"input size")
        if not isinstance(self.fingerprint,Fingerprint):
            raise TypeError("typed fingerprint required")
        if self.origin is not None and (not isinstance(self.origin,WorkspaceOrigin) or
            self.origin.source_ref.status is not SourceStatus.VALID or self.origin.file_ref.path!=self.relative_path or
            self.origin.file_ref.fingerprint!=self.fingerprint):
            raise ValueError("exact valid registered origin required")

    def canonical(self):
        return [str(self.input_id),self.relative_path,self.fingerprint.digest,self.size,
            self.origin.canonical() if self.origin else None]


@dataclass(frozen=True,slots=True)
class CopyItem:
    selected: SelectedInput
    destination: str
    copy_id: UUID
    def __post_init__(self):
        if not isinstance(self.selected,SelectedInput) or not _relative_path(self.destination):
            raise ValueError("typed input and canonical destination required")
        require_uuid(self.copy_id,"copy_id")
        if self.copy_id==self.selected.input_id:
            raise ValueError("copy ID must be independent")
        if self.selected.origin is not None:
            origin=self.selected.origin
            if self.copy_id in (origin.source_ref.source_id,origin.source_ref.root_ref) or (
                origin.record_ref is not None and self.copy_id==origin.record_ref.record_id):
                raise ValueError("copy ID must be independent")

    def canonical(self):
        return [self.selected.canonical(),self.destination,str(self.copy_id)]


@dataclass(frozen=True,slots=True)
class CopyGroup:
    """All supplied members form one atomic set. No inferred asset closure."""
    group_id: UUID
    items: tuple[CopyItem,...]
    def __post_init__(self):
        require_uuid(self.group_id,"group_id")
        if type(self.items) is not tuple or not self.items or any(not isinstance(i,CopyItem) for i in self.items):
            raise ValueError("nonempty exact group required")


@dataclass(frozen=True,slots=True)
class CopyRequest:
    operation_id: UUID
    workspace_id: UUID
    base_ref: WorkspaceRef|None
    generation: int
    draft_fingerprint: Fingerprint
    mode: CopyMode
    groups: tuple[CopyGroup,...]
    def __post_init__(self):
        require_uuid(self.operation_id,"operation_id")
        require_uuid(self.workspace_id,"workspace_id")
        require_revision(self.generation,"generation")
        if self.base_ref is not None and (not isinstance(self.base_ref,WorkspaceRef) or self.base_ref.workspace_id!=self.workspace_id):
            raise ValueError("base reference mismatch")
        if not isinstance(self.draft_fingerprint,Fingerprint) or not isinstance(self.mode,CopyMode):
            raise TypeError("typed request required")
        if type(self.groups) is not tuple or not self.groups or any(not isinstance(g,CopyGroup) for g in self.groups):
            raise ValueError("nonempty group list required")
        if len({g.group_id for g in self.groups})!=len(self.groups):
            raise ValueError("duplicate group ID")
        items=tuple(i for g in self.groups for i in g.items)
        if len({i.selected.input_id for i in items})!=len(items) or len({i.copy_id for i in items})!=len(items):
            raise ValueError("duplicate input or copy identity")
        if any((i.selected.origin is None)!=(self.mode is CopyMode.EXTERNAL) for i in items):
            raise ValueError("external and registered selection modes must not mix")

    @property
    def fingerprint(self):
        return _digest([str(self.operation_id),str(self.workspace_id),self.base_ref.revision if self.base_ref else None,
            self.generation,self.draft_fingerprint.digest,self.mode.value,
            [[str(g.group_id),[i.canonical() for i in g.items]] for g in self.groups]])


@dataclass(frozen=True,slots=True)
class CopyDecision:
    group_id: UUID
    item: CopyItem
    status: CopyStatus
    reason: str
    conflict: ConflictKind|None=None


@dataclass(frozen=True,slots=True)
class CopyPlan:
    request: CopyRequest
    decisions: tuple[CopyDecision,...]
    @property
    def fingerprint(self):
        return _digest([self.request.fingerprint.digest,
            [[str(d.group_id),d.item.canonical(),d.status.value,d.reason,d.conflict.value if d.conflict else None] for d in self.decisions]])


@dataclass(frozen=True,slots=True)
class ObservedInput:
    selected: SelectedInput
    content: bytes=field(repr=False)
    def __post_init__(self):
        if not isinstance(self.selected,SelectedInput) or type(self.content) is not bytes:
            raise TypeError("typed observed immutable input required")


@dataclass(frozen=True,slots=True)
class ArchiveReceipt:
    """Synthetic proof projection only; trusted adapter must attest publication/registration.
    No actual acquisition/registration is implemented here.
    """
    operation_id: UUID
    plan_fingerprint: Fingerprint
    input: SelectedInput
    archived_origin: WorkspaceOrigin
    def __post_init__(self):
        require_uuid(self.operation_id,"operation_id")
        if not isinstance(self.plan_fingerprint,Fingerprint) or not isinstance(self.input,SelectedInput) or self.input.origin is not None:
            raise ValueError("external acquisition evidence required")
        if not isinstance(self.archived_origin,WorkspaceOrigin):
            raise TypeError("typed archive origin required")
        s,f=self.archived_origin.source_ref,self.archived_origin.file_ref
        if s.source_type is not SourceType.USER_CUSTOM or s.status is not SourceStatus.VALID or f.fingerprint!=self.input.fingerprint:
            raise ValueError("registered read-only archive evidence required")
        if s.source_id==self.input.input_id or s.root_ref==self.input.input_id:
            raise ValueError("archive identity independent of external selection")


@dataclass(frozen=True,slots=True)
class StagedItem:
    group_id: UUID
    item: CopyItem
    status: CopyStatus
    reason: str
    archive: ArchiveReceipt|None=None


@dataclass(frozen=True,slots=True)
class StagingReport:
    plan_fingerprint: Fingerprint
    items: tuple[StagedItem,...]
    staged_fingerprint: Fingerprint
    cancelled: bool
