"""Read-only inventory and coverage contracts, independent of the scanner."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.file_ref import FileRef


class FileKind(str, Enum):
    HERO_INFO = "HERO_INFO"
    HERO_ART = "HERO_ART"
    EFFECT = "EFFECT"
    DARKEST = "DARKEST"
    BUFF = "BUFF"
    UPGRADE = "UPGRADE"
    TRINKET = "TRINKET"
    TRINKET_SET = "TRINKET_SET"
    QUIRK_LIBRARY = "QUIRK_LIBRARY"
    PARTY_LIBRARY = "PARTY_LIBRARY"
    TOWN_EVENT = "TOWN_EVENT"
    MONSTER_INFO = "MONSTER_INFO"
    MONSTER_ART = "MONSTER_ART"
    DUNGEON = "DUNGEON"
    DUNGEON_MASH = "DUNGEON_MASH"
    DUNGEON_PROPS = "DUNGEON_PROPS"
    TOWN_BUILDING = "TOWN_BUILDING"
    CURIO_LIBRARY = "CURIO_LIBRARY"
    CURIO_PROPS = "CURIO_PROPS"
    JSON = "JSON"
    MOD_METADATA = "MOD_METADATA"
    XML = "XML"
    LOCALIZATION = "LOCALIZATION"
    RESOURCE = "RESOURCE"
    MANIFEST = "MANIFEST"
    OTHER = "OTHER"


class ScanMode(str, Enum):
    FULL = "FULL"
    INCREMENTAL = "INCREMENTAL"
    VERIFY = "VERIFY"


class HashStatus(str, Enum):
    VERIFIED = "VERIFIED"
    METADATA_ONLY = "METADATA_ONLY"
    UNKNOWN = "UNKNOWN"


class ScanStatus(str, Enum):
    SUCCEEDED = "SUCCEEDED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class DeltaKind(str, Enum):
    ADDED = "ADDED"
    MODIFIED = "MODIFIED"
    UNCHANGED = "UNCHANGED"
    REMOVED = "REMOVED"
    UNKNOWN = "UNKNOWN"
    RECLASSIFIED = "RECLASSIFIED"


@dataclass(frozen=True, slots=True)
class FileEntry:
    ref: FileRef
    kind: FileKind
    context: tuple[str, ...]
    size_bytes: int
    mtime_ns: int
    file_identity: tuple[int, int]
    hash_status: HashStatus
    classifier_version: str


@dataclass(frozen=True, slots=True)
class FileDelta:
    path: str
    kind: DeltaKind


@dataclass(frozen=True, slots=True)
class ScanReport:
    scan_id: UUID
    source_id: UUID
    expected_source_revision: int
    generation: int
    entries: tuple[FileEntry, ...]
    delta: tuple[FileDelta, ...]
    complete: bool
    diagnostics: tuple[str, ...]
    status: ScanStatus
