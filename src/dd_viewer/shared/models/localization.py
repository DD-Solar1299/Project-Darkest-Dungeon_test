"""Pure localization snapshot contracts; no game key inference or I/O."""
from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.identity import Fingerprint

class LocalizationStatus(str, Enum):
    OK = "OK"
    ERROR = "ERROR"
    UNSUPPORTED = "UNSUPPORTED"
    STALE = "STALE"
    MISSING = "MISSING"
    AMBIGUOUS = "AMBIGUOUS"
    UNKNOWN = "UNKNOWN"
    FALLBACK_ID = "FALLBACK_ID"


@dataclass(frozen=True, slots=True)
class LocalizationEntry:
    file_ref: FileRef
    language_raw: str
    language: str
    key: str
    occurrence: int
    text: str
    span: str
    fingerprint: Fingerprint


@dataclass(frozen=True, slots=True)
class LocalizationReport:
    file_ref: FileRef
    status: LocalizationStatus
    entries: tuple[LocalizationEntry, ...] = ()
    raw: bytes = field(default=b"", repr=False)
    diagnostics: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class LocalizedValue:
    status: LocalizationStatus
    entries: tuple[LocalizationEntry, ...] = ()
    language: str | None = None
    fallback_step: int | None = None
    display_id: str | None = None



@dataclass(frozen=True, slots=True)
class LocalizationSnapshot:
    source_id: UUID
    index_revision: int
    reports: tuple[LocalizationReport, ...]
    coverage_complete: bool
    stale: bool


@dataclass(frozen=True, slots=True)
class LocalizationSearch:
    entries: tuple[LocalizationEntry, ...]
    index_revision: int
    coverage_complete: bool
    truncated: bool
