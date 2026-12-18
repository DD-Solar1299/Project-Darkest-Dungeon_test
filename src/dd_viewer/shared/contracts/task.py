"""Pure operation state and stale-result comparison. No scheduler or cancellation effect."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID

from dd_viewer.shared.models.identity import RevisionContext, require_revision, require_text, require_uuid


class TaskState(str, Enum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    CANCEL_REQUESTED = "CANCEL_REQUESTED"
    SUCCEEDED = "SUCCEEDED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

    @property
    def terminal(self) -> bool:
        return self in (self.SUCCEEDED, self.PARTIAL, self.FAILED, self.CANCELLED)


@dataclass(frozen=True, slots=True)
class TaskRef:
    operation_id: UUID
    state: TaskState
    generation: int
    revision_context: RevisionContext

    def __post_init__(self):
        require_uuid(self.operation_id, "operation_id")
        require_revision(self.generation, "generation")
        if not isinstance(self.state, TaskState) or not isinstance(self.revision_context, RevisionContext):
            raise TypeError("typed state and revision context required")


@dataclass(frozen=True, slots=True)
class TaskEvent:
    task: TaskRef
    sequence: int
    message_key: str
    progress: float | None = None
    result_ref: UUID | None = None

    def __post_init__(self):
        if not isinstance(self.task, TaskRef):
            raise TypeError("typed task required")
        require_revision(self.sequence, "sequence")
        require_text(self.message_key, "message_key")
        if self.progress is not None and (type(self.progress) not in (float, int) or not 0 <= self.progress <= 1):
            raise ValueError("progress must be in [0, 1] or unknown")
        if self.result_ref is not None:
            require_uuid(self.result_ref, "result_ref")


def is_current(incoming: TaskRef, expected: TaskRef) -> bool:
    """Callers separately confirm scope and publication permission."""
    return (
        incoming.operation_id == expected.operation_id
        and incoming.generation == expected.generation
        and incoming.revision_context == expected.revision_context
    )


def accept_transition(previous:TaskState,next_state:TaskState)->bool:
    """Task lifecycle, including cancel arriving before queued RUNNING delivery."""
    if not isinstance(previous,TaskState) or not isinstance(next_state,TaskState) or previous.terminal:
        return False
    if previous is TaskState.QUEUED:
        return next_state in (TaskState.RUNNING,TaskState.CANCEL_REQUESTED) or next_state.terminal
    if previous is TaskState.RUNNING:
        return next_state is TaskState.CANCEL_REQUESTED or next_state.terminal
    return previous is TaskState.CANCEL_REQUESTED and next_state.terminal
