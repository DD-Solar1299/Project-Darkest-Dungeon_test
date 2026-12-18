"""Safe app-local diagnostic projections; never expose command payloads."""
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.errors import Severity,ErrorCode,ErrorCategory
from dd_viewer.shared.contracts.task import TaskRef
from dd_viewer.shared.contracts.read_session import ReadOperation


@dataclass(frozen=True,slots=True)
class DiagnosticLog:
    log_id: UUID
    timestamp: str
    severity: Severity
    message_key: str
    operation: ReadOperation | None
    operation_id: UUID | None
    source_id: UUID | None
    code: ErrorCode | None = None
    category: ErrorCategory | None = None
    issue_id: UUID | None = None


@dataclass(frozen=True,slots=True)
class DiagnosticIssue:
    issue_id: UUID
    code: ErrorCode
    category: ErrorCategory
    severity: Severity
    message_key: str
    operation: ReadOperation | None
    source_id: UUID | None
    source_revision: int | None
    first_at: str
    last_at: str
    occurrences: int
    last_operation_id: UUID | None
    resolved_at: str | None = None


@dataclass(frozen=True,slots=True)
class TaskSummary:
    task: TaskRef
    operation: ReadOperation
    source_id: UUID | None
    sequence: int
    progress: float | None
    updated_at: str


@dataclass(frozen=True,slots=True)
class DiagnosticSnapshot:
    logs: tuple[DiagnosticLog,...]
    issues: tuple[DiagnosticIssue,...]
    tasks: tuple[TaskSummary,...]
    issue_count: int | None
    log_truncated: bool = False
