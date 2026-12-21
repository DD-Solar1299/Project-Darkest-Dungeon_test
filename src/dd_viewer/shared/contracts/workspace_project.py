"""Local project-specific token editing DTOs; no filesystem or approval grant."""
from dataclasses import dataclass,field
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.identity import Fingerprint,require_uuid,require_revision
from dd_viewer.shared.models.workspace_status import WorkspaceStatus

class ProjectOperation(str,Enum):
    OPEN="OPEN"
    PREVIEW="PREVIEW"
    APPLY="APPLY"
    CANCEL="CANCEL"
    UNDO="UNDO"
    REDO="REDO"
    VALIDATE="VALIDATE"

@dataclass(frozen=True,slots=True)
class ProjectTarget:
    workspace_id: UUID
    generation: int
    file_id: UUID
    path: str
    supported: bool
    reason: str

@dataclass(frozen=True,slots=True)
class EditToken:
    start: int
    end: int
    raw: str=field(repr=False)

@dataclass(frozen=True,slots=True)
class ProjectIntent:
    operation: ProjectOperation
    workspace_id: UUID
    generation: int
    file_id: UUID
    token: EditToken|None=None
    fingerprint: Fingerprint|None=None
    replacement: str|None=field(default=None,repr=False)
    preview_id: UUID|None=None
    confirmed: bool=False
    discard_from: tuple[UUID,int]|None=None
    locate: tuple[str,str,int]|None=None     # OPEN only: (language, key, occurrence) of a string-table entry

    def __post_init__(self):
        if not isinstance(self.operation,ProjectOperation) or type(self.confirmed) is not bool:
            raise ValueError("typed local project intent required")
        require_uuid(self.workspace_id,"workspace")
        require_uuid(self.file_id,"file")
        require_revision(self.generation,"generation")
        if self.operation is ProjectOperation.PREVIEW:
            if not isinstance(self.token,EditToken) or not isinstance(self.fingerprint,Fingerprint) or type(self.replacement) is not str or not self.replacement or len(self.replacement)>256:
                raise ValueError("bounded exact token required")
            self.replacement.encode("utf-8",errors="strict")
        elif any(x is not None for x in (self.token,self.fingerprint,self.replacement)):
            raise ValueError("unexpected edit payload")
        if self.operation in (ProjectOperation.APPLY,ProjectOperation.CANCEL):
            require_uuid(self.preview_id,"preview")
        elif self.preview_id is not None:
            raise ValueError("unexpected preview")
        if self.discard_from is not None:
            if self.operation is not ProjectOperation.OPEN or type(self.discard_from) is not tuple or len(self.discard_from)!=2:
                raise ValueError("discard is only valid for exact project switch")
            require_uuid(self.discard_from[0],"discard workspace")
            require_revision(self.discard_from[1],"discard generation")
            if self.discard_from[0]==self.workspace_id:
                raise ValueError("cannot discard the target")
        if self.locate is not None:
            if (self.operation is not ProjectOperation.OPEN or type(self.locate) is not tuple or len(self.locate)!=3
                or any(type(v) is not str or not v.strip() or len(v)>256 for v in self.locate[:2])
                or type(self.locate[2]) is not int or not 0<=self.locate[2]<10000):
                raise ValueError("exact localization entry required")
        if self.confirmed != (self.operation is ProjectOperation.APPLY or self.discard_from is not None):
            raise ValueError("explicit approval required")

@dataclass(frozen=True,slots=True)
class ProjectEditView:
    target: ProjectTarget
    state: WorkspaceStatus
    fingerprint: Fingerprint
    tokens: tuple[EditToken,...]
    truncated: bool
    proposed: tuple[str,str]|None=None
    discarded_workspace: UUID|None=None
