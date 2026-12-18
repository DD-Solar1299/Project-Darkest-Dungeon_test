"""Pure diagnostic envelopes. Redaction and exception translation belong to A19/I12."""
from dataclasses import dataclass, field
from enum import Enum
from collections.abc import Mapping
from typing import Any
from uuid import UUID

from dd_viewer.shared.models.identity import SourceRef, RecordRef, RevisionContext, require_text, require_uuid
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.snapshot import freeze


class ErrorCategory(str, Enum):
    SOURCE = "SOURCE"
    IO = "IO"
    PARSE = "PARSE"
    IDENTITY = "IDENTITY"
    RELATION = "RELATION"
    LOC = "LOC"
    RESOURCE = "RESOURCE"
    VALIDATION = "VALIDATION"
    WORKSPACE = "WORKSPACE"
    EXPORT = "EXPORT"
    AUTH = "AUTH"
    TASK = "TASK"
    INTERNAL = "INTERNAL"


class ErrorCode(str, Enum):
    NOT_FOUND = "NOT_FOUND"
    AMBIGUOUS = "AMBIGUOUS"
    INVALID_INPUT = "INVALID_INPUT"
    INVALID_PATH = "INVALID_PATH"
    ACCESS_DENIED = "ACCESS_DENIED"
    UNSUPPORTED = "UNSUPPORTED"
    PARSE_ERROR = "PARSE_ERROR"
    RESOURCE_MISSING = "RESOURCE_MISSING"
    STALE_REVISION = "STALE_REVISION"
    CONFLICT = "CONFLICT"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    IO_ERROR = "IO_ERROR"
    CANCELLED = "CANCELLED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class Severity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


@dataclass(frozen=True, slots=True)
class ErrorInfo:
    code: ErrorCode
    category: ErrorCategory
    severity: Severity
    message_key: str
    safe_context: Mapping[str, Any] = field(default_factory=dict, repr=False)
    source_ref: SourceRef | None = None
    file_ref: FileRef | None = None
    record_ref: RecordRef | None = None
    revision: RevisionContext | None = None
    operation_id: UUID | None = None
    retryable: bool = False
    cause_ref: UUID | None = None

    def __post_init__(self):
        for name, cls in (("code", ErrorCode), ("category", ErrorCategory), ("severity", Severity)):
            if not isinstance(getattr(self, name), cls):
                raise TypeError(f"typed {name} required")
        require_text(self.message_key, "message_key")
        if not isinstance(self.safe_context, Mapping):
            raise TypeError("safe_context requires a mapping")
        object.__setattr__(self, "safe_context", freeze(self.safe_context))
        for name, cls in (("source_ref", SourceRef), ("file_ref", FileRef), ("record_ref", RecordRef), ("revision", RevisionContext)):
            if getattr(self, name) is not None and not isinstance(getattr(self, name), cls):
                raise TypeError(f"typed {name} required")
        if self.file_ref is not None:
            self.file_ref.require_exact()
        for name in ("operation_id", "cause_ref"):
            if getattr(self, name) is not None:
                require_uuid(getattr(self, name), name)
        if type(self.retryable) is not bool:
            raise TypeError("retryable must be boolean")
