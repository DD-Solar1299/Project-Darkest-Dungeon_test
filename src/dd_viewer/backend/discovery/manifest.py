"""Manifest comparison from explicitly supplied, decoded declarations.
No guessed modfiles syntax or game package acceptance.
"""
from dataclasses import dataclass
from enum import Enum
from dd_viewer.shared.models.file_ref import _relative_path


class ManifestStatus(str, Enum):
    MATCH_SIZE = "MATCH_SIZE"
    SIZE_MISMATCH = "SIZE_MISMATCH"
    MISSING_ON_DISK = "MISSING_ON_DISK"
    UNLISTED_ON_DISK = "UNLISTED_ON_DISK"
    INVALID_ENTRY = "INVALID_ENTRY"
    DUPLICATE_ENTRY = "DUPLICATE_ENTRY"
    UNVERIFIED = "UNVERIFIED"


@dataclass(frozen=True, slots=True)
class ManifestObservation:
    path: str
    declared_bytes: int | None
    observed_bytes: int | None
    status: ManifestStatus


def compare_manifest(declarations, entries, *, coverage_complete: bool):
    rows = tuple(declarations)
    counts = {}
    for path, size in rows:
        if _relative_path(path):
            key = path.casefold()
            counts[key] = counts.get(key, 0) + 1
    entries = tuple(entries)
    inventory = {entry.ref.path: entry.size_bytes for entry in entries}
    folded = {}
    for p in inventory:
        folded.setdefault(p.casefold(), []).append(p)
    if len(inventory) != len(entries):
        coverage_complete = False
    out, listed = [], set()
    for path, size in rows:
        valid_path = _relative_path(path)
        observed = inventory.get(path) if valid_path else None
        if not _relative_path(path) or type(size) is not int or size < 0:
            status = ManifestStatus.INVALID_ENTRY
        elif counts[path.casefold()] > 1:
            status = ManifestStatus.DUPLICATE_ENTRY
        elif len(folded.get(path.casefold(), ())) > 1:
            status = ManifestStatus.UNVERIFIED
        elif observed is None:
            # Case variants are candidates, not a verified exact-path match.
            status = ManifestStatus.MISSING_ON_DISK if coverage_complete and path.casefold() not in folded else ManifestStatus.UNVERIFIED
        else:
            status = ManifestStatus.MATCH_SIZE if size == observed else ManifestStatus.SIZE_MISMATCH
        if _relative_path(path):
            listed.add(path)
        out.append(ManifestObservation(path, size, observed, status))
    out.extend(ManifestObservation(p, None, n, ManifestStatus.UNLISTED_ON_DISK) for p, n in sorted(inventory.items()) if p not in listed)
    return tuple(out)
