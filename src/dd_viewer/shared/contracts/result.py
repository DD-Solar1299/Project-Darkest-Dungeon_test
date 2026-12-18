"""Result status, verification and immutable record projection."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Generic, TypeVar
from uuid import UUID

from dd_viewer.shared.errors import ErrorInfo
from dd_viewer.shared.models.evidence import Evidence
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, require_uuid
from dd_viewer.shared.models.snapshot import Verification, freeze

T = TypeVar("T")


class ResultStatus(str, Enum):
    OK = "OK"
    PARTIAL = "PARTIAL"
    ERROR = "ERROR"
    CANCELLED = "CANCELLED"


@dataclass(frozen=True, slots=True)
class Result(Generic[T]):
    status: ResultStatus
    data: T | None = field(default=None, repr=False)
    warnings: tuple[ErrorInfo, ...] = ()
    errors: tuple[ErrorInfo, ...] = ()
    evidence: tuple[Evidence, ...] = ()
    verification: Verification = Verification.UNKNOWN
    revision: RevisionContext | None = None
    operation_id: UUID | None = None

    def __post_init__(self):
        if not isinstance(self.status, ResultStatus) or not isinstance(self.verification, Verification):
            raise TypeError("typed status and verification required")
        for name, cls in (("warnings", ErrorInfo), ("errors", ErrorInfo), ("evidence", Evidence)):
            values = getattr(self, name)
            if not isinstance(values, (list, tuple)) or any(not isinstance(v, cls) for v in values):
                raise TypeError(f"typed {name} sequence required")
            object.__setattr__(self, name, freeze(values))
        if self.status is ResultStatus.OK and self.errors:
            raise ValueError("OK cannot hide errors")
        if self.status is ResultStatus.ERROR and (self.data is not None or not self.errors):
            raise ValueError("ERROR requires diagnostics and no data")
        if self.status is ResultStatus.PARTIAL and not (self.errors or self.warnings):
            raise ValueError("PARTIAL requires diagnostics")
        if self.revision is not None and not isinstance(self.revision, RevisionContext):
            raise TypeError("typed revision required")
        if self.operation_id is not None:
            require_uuid(self.operation_id, "operation_id")
        object.__setattr__(self, "data", freeze(self.data))


@dataclass(frozen=True, slots=True)
class RecordSnapshot:
    """Read projection, not a second identity store or a publishing operation.

    The normalizer/index will construct it only from verified persistent identity.
    Mutable legacy DataRecord/HeroData candidates are not service results.
    """
    ref: RecordRef
    raw_data: Mapping[str, Any] = field(default_factory=dict, repr=False)
    parsed_data: Mapping[str, Any] = field(default_factory=dict)
    user_changes: Mapping[str, Any] = field(default_factory=dict)
    localization: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    related_files: tuple[FileRef, ...] = ()
    evidence: tuple[Evidence, ...] = ()
    relations: tuple[Any, ...] = ()  # relation projection; actual evidence policy in T02-08

    def __post_init__(self):
        if not isinstance(self.ref, RecordRef):
            raise TypeError("exact RecordRef required")
        for name in ("raw_data", "parsed_data", "user_changes", "localization", "metadata"):
            value = getattr(self, name)
            if not isinstance(value, Mapping):
                raise TypeError(f"{name} must be a mapping")
            object.__setattr__(self, name, freeze(value))
        if not isinstance(self.relations, (tuple, list)):
            raise TypeError("relations must be a sequence")
        object.__setattr__(self, "relations", freeze(self.relations))
        for name, cls in (("related_files", FileRef), ("evidence", Evidence)):
            value = getattr(self, name)
            if not isinstance(value, (tuple, list)) or any(not isinstance(v, cls) for v in value):
                raise TypeError(f"typed {name} required")
            if name == "related_files":
                for ref in value:
                    ref.require_exact()
            object.__setattr__(self, name, freeze(value))
