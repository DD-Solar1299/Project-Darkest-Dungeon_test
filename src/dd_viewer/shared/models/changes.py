"""Immutable draft changes and redacted preview. No authority or filesystem effects."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.identity import Fingerprint,require_uuid,require_revision
from dd_viewer.shared.models.workspace import WorkspaceFile,WorkspaceRef,_digest

class ChangeOperation(str,Enum):
    ADD="ADD"
    MODIFY="MODIFY"
    REMOVE="REMOVE"
    REPLACE="REPLACE"


@dataclass(frozen=True,slots=True)
class ChangeEntry:
    operation: ChangeOperation
    before: WorkspaceFile|None
    after: WorkspaceFile|None
    span: tuple[int,int]|None=None

    def __post_init__(self):
        if not isinstance(self.operation,ChangeOperation):
            raise TypeError("typed change operation required")
        if any(f is not None and not isinstance(f,WorkspaceFile) for f in (self.before,self.after)):
            raise TypeError("typed copy required")
        a,b=self.before,self.after
        if self.operation is ChangeOperation.ADD:
            if a is not None or b is None or b.origin is not None or self.span is not None:
                raise ValueError("ADD is a new draft-only file; acquisition is separate")
        elif self.operation is ChangeOperation.REMOVE:
            if a is None or b is not None or self.span is not None:
                raise ValueError("REMOVE requires exact prior copy")
        else:
            if a is None or b is None or (a.file_id,a.path,a.origin)!=(b.file_id,b.path,b.origin) or a==b:
                raise ValueError("change must preserve exact copy identity and origin")
            if self.operation is ChangeOperation.REPLACE:
                if self.span is not None:
                    raise ValueError("whole-byte replacement cannot claim span")
            else:
                if type(self.span) is not tuple or len(self.span)!=2 or any(type(v) is not int for v in self.span):
                    raise ValueError("exact raw byte span required")
                start,end=self.span
                suffix=len(a.content)-end
                if not (0<=start<=end<=len(a.content)) or len(b.content)<start+suffix:
                    raise ValueError("invalid raw span")
                if a.content[:start]!=b.content[:start] or (suffix and a.content[end:]!=b.content[-suffix:]):
                    raise ValueError("bytes outside span changed")

    @property
    def file_id(self):
        return (self.before or self.after).file_id

    @property
    def expected_fingerprint(self):
        return self.before.fingerprint if self.before else None

    def canonical(self):
        return [self.operation.value,self.before.canonical() if self.before else None,
            self.after.canonical() if self.after else None,self.span]


@dataclass(frozen=True,slots=True)
class ChangeSet:
    group_id: UUID
    workspace_id: UUID
    base_ref: WorkspaceRef|None
    draft_generation: int
    input_fingerprint: Fingerprint
    entries: tuple[ChangeEntry,...]

    def __post_init__(self):
        require_uuid(self.group_id,"group_id")
        require_uuid(self.workspace_id,"workspace_id")
        require_revision(self.draft_generation,"draft_generation")
        if self.base_ref is not None and (not isinstance(self.base_ref,WorkspaceRef) or self.base_ref.workspace_id!=self.workspace_id):
            raise ValueError("base ref mismatch")
        if not isinstance(self.input_fingerprint,Fingerprint) or type(self.entries) is not tuple or not self.entries or any(not isinstance(e,ChangeEntry) for e in self.entries):
            raise ValueError("exact nonempty change group required")

    def canonical(self):
        return [str(self.group_id),str(self.workspace_id),self.base_ref.revision if self.base_ref else None,
            self.draft_generation,self.input_fingerprint.digest,[e.canonical() for e in self.entries]]

    @property
    def fingerprint(self):
        return _digest(self.canonical())


@dataclass(frozen=True,slots=True)
class ChangeSummary:
    operation: ChangeOperation
    file_id: UUID
    path: str
    before: Fingerprint|None
    after: Fingerprint|None
    before_size: int|None
    after_size: int|None
    span: tuple[int,int]|None


@dataclass(frozen=True,slots=True)
class DraftChangePreview:
    preview_id: UUID
    workspace_id: UUID
    base_ref: WorkspaceRef|None
    generation: int
    input_fingerprint: Fingerprint
    result_fingerprint: Fingerprint
    dependency_fingerprint: Fingerprint
    plan_fingerprint: Fingerprint
    changes: tuple[ChangeSummary,...]
    # A synthetic preview is never a serializer or game validation PASS.
