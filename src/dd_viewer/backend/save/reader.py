"""Read-only Save folder adapter (SCN-RESUME). Opens only named files through the S01 read boundary.

No writes, no directory scan beyond the given names, no links, size-capped, identity re-checked
around each read. Returns raw bytes for the decoder; interpretation lives in the service.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from dd_viewer.backend.io_readonly import UnsafePath, checked_path, picked_path, read_checked, under


@dataclass(frozen=True, slots=True)
class SaveFileRead:
    name: str
    state: str  # "read" | "missing" | "unreadable"
    data: bytes | None = None
    modified: str | None = None
    reason: str | None = None


def read_profile(folder, names, *, max_bytes):
    """Read the named files of one Save profile folder. Raises ValueError if the folder is unsafe."""
    try:
        root = checked_path(picked_path(folder), directory=True)
    except (OSError, UnsafePath, TypeError) as error:
        raise ValueError("unsafe_folder") from error
    out = []
    for name in names:
        try:
            path = under(root, name)
        except FileNotFoundError:
            out.append(SaveFileRead(name, "missing"))
            continue
        except (OSError, UnsafePath):
            out.append(SaveFileRead(name, "unreadable", reason="unsafe_path"))
            continue
        try:
            modified = datetime.fromtimestamp(path.lstat().st_mtime, timezone.utc).isoformat()
            out.append(SaveFileRead(name, "read", read_checked(root, name, max_bytes=max_bytes), modified))
        except (OSError, UnsafePath, ValueError):
            out.append(SaveFileRead(name, "unreadable", reason="read_failed"))
    return tuple(out)
