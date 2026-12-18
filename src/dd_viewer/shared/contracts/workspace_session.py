"""Local worker intents for the explicitly created volatile sample only."""
from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.identity import require_revision, require_uuid
from dd_viewer.shared.models.workspace_status import WorkspaceStatus

class WorkspaceOperation(str, Enum):
    STATUS = "STATUS"
    START = "START"
    PREVIEW = "PREVIEW"
    APPLY = "APPLY"
    CANCEL = "CANCEL"
    UNDO = "UNDO"
    REDO = "REDO"
    VALIDATE = "VALIDATE"

@dataclass(frozen=True, slots=True)
class WorkspaceIntent:
    operation: WorkspaceOperation
    generation: int | None = None
    preview_id: UUID | None = None
    value: str | None = field(default=None, repr=False)
    confirmed: bool = False

    def __post_init__(self):
        if not isinstance(self.operation, WorkspaceOperation) or type(self.confirmed) is not bool:
            raise ValueError("typed local workspace intent required")
        op = self.operation
        if op in (WorkspaceOperation.STATUS, WorkspaceOperation.START):
            if self.generation is not None:
                raise ValueError("unexpected generation")
        else:
            require_revision(self.generation, "draft generation")
        if op in (WorkspaceOperation.APPLY, WorkspaceOperation.CANCEL):
            require_uuid(self.preview_id, "preview_id")
        elif self.preview_id is not None:
            raise ValueError("unexpected preview")
        if op is WorkspaceOperation.PREVIEW:
            if type(self.value) is not str or not self.value or len(self.value)>256:
                raise ValueError("sample value length must be 1–256")
            self.value.encode("utf-8", errors="strict")
        elif self.value is not None:
            raise ValueError("unexpected value")
        if self.confirmed != (op is WorkspaceOperation.APPLY):
            raise ValueError("explicit local apply confirmation required")

@dataclass(frozen=True, slots=True)
class WorkspaceView:
    state: WorkspaceStatus | None = None
    value: str | None = None
    proposed: str | None = None
    # Only a synthetic, fixed-schema sample; never a registered project.
    sample_only: bool = True
