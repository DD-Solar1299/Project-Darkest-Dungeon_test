"""Read-only file reference. Never invent paths that do not exist."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from uuid import UUID

from dd_viewer.shared.models.identity import SourceType, Fingerprint, require_uuid


class FileType(str, Enum):
    INFO_DARKEST = "info_darkest"
    ART_DARKEST = "art_darkest"
    SKEL = "skel"
    ATLAS = "atlas"
    TEXTURE_PNG = "texture_png"
    PORTRAIT = "portrait"
    ABILITY_ICON = "ability_icon"
    FX_SKEL = "fx_skel"
    FX_ATLAS = "fx_atlas"
    FX_TEXTURE = "fx_texture"
    OTHER = "other"


class ReadStatus(str, Enum):
    UNKNOWN = "UNKNOWN"
    PRESENT = "PRESENT"
    MISSING = "MISSING"
    INACCESSIBLE = "INACCESSIBLE"
    UNSUPPORTED = "UNSUPPORTED"
    ERROR = "ERROR"


def _relative_path(path: str) -> bool:
    # Canonical slash-separated source-relative syntax only. This is NOT
    # filesystem identity, reparse-point, hardlink or race validation.
    if not isinstance(path, str) or not path or "\\" in path or ":" in path:
        return False
    for part in path.split("/"):
        if not part or part in (".", "..") or part.endswith((" ", ".")):
            return False
        if any(ord(c) < 32 or c in '<>"|?*' for c in part):
            return False
        stem = part.split(".")[0].upper()
        if stem in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} or stem in {
            prefix + digit for prefix in ("COM", "LPT") for digit in "123456789¹²³"
        }:
            return False
    return True


@dataclass(frozen=True, slots=True)
class FileRef:
    path: str
    absolute_path: str | None = field(default=None, repr=False)
    file_type: FileType = FileType.OTHER
    source: SourceType = SourceType.BASE_GAME
    exists: bool | None = None
    source_id: UUID | None = None  # legacy unbound candidates only
    read_status: ReadStatus | None = None
    fingerprint: Fingerprint | None = None

    def __post_init__(self):
        if not isinstance(self.path, str) or not self.path.strip():
            raise ValueError("file path required")
        if self.absolute_path is not None and not isinstance(self.absolute_path, str):
            raise TypeError("absolute_path must be text")
        if not isinstance(self.file_type, FileType) or not isinstance(self.source, SourceType):
            raise ValueError("typed file_type and source required")
        if self.exists is not None and type(self.exists) is not bool:
            raise ValueError("exists is true, false or unknown")
        if self.read_status is None:
            status = ReadStatus.PRESENT if self.exists is True else ReadStatus.MISSING if self.exists is False else ReadStatus.UNKNOWN
            object.__setattr__(self, "read_status", status)
        elif not isinstance(self.read_status, ReadStatus):
            raise ValueError("typed read_status required")
        if self.read_status is ReadStatus.PRESENT and self.exists is not True:
            raise ValueError("PRESENT requires known existence")
        if self.read_status is ReadStatus.MISSING and self.exists is not False:
            raise ValueError("MISSING requires confirmed absence")
        if self.read_status is ReadStatus.UNKNOWN and self.exists is not None:
            raise ValueError("UNKNOWN cannot assert existence")
        if self.read_status in (ReadStatus.INACCESSIBLE, ReadStatus.ERROR, ReadStatus.UNSUPPORTED) and self.exists is False:
            raise ValueError("read failure or unsupported is not confirmed absence")
        if self.fingerprint is not None and not isinstance(self.fingerprint, Fingerprint):
            raise TypeError("typed fingerprint required")
        if self.source_id is not None:
            self.require_exact()

    def require_exact(self) -> None:
        require_uuid(self.source_id, "source_id")
        if not _relative_path(self.path):
            raise ValueError("canonical source-relative file path required")
