"""Outbound JSON projection of shared contracts and inbound reference parsing.

Fields declared ``repr=False`` carry absolute paths, raw file contents, tokens
or similar local-only data; they never leave the process. ``Result.data`` is
the one deliberate exception because it is the payload itself.
"""
from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from enum import Enum
from pathlib import PurePath
from typing import Any
from uuid import UUID

from dd_viewer.shared.contracts.query import PageCursor
from dd_viewer.shared.contracts.result import Result
from dd_viewer.shared.models.identity import RecordRef, SourceType

_KEEP = {(Result, "data")}
_DENY = frozenset({"absolute_path", "raw_data", "safe_context"})


def to_json(value: Any, cursor: Callable[[PageCursor], str]) -> Any:
    """Return a JSON-compatible copy; ``cursor`` turns a PageCursor into an opaque id."""
    if value is None or isinstance(value, (bool, int, float, str)) and not isinstance(value, Enum):
        return value
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, PageCursor):
        return cursor(value)
    if isinstance(value, PurePath):
        return None
    if isinstance(value, (bytes, bytearray, memoryview)):
        return {"bytes": len(value)}
    if isinstance(value, Mapping):
        return {str(k): to_json(v, cursor) for k, v in value.items() if str(k) not in _DENY}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [to_json(v, cursor) for v in value]
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        out = {}
        for f in dataclasses.fields(value):
            if f.name in _DENY or (not f.repr and (type(value), f.name) not in _KEEP):
                continue
            out[f.name] = to_json(getattr(value, f.name), cursor)
        return out
    return {"type": type(value).__name__}


def record_ref(value: Any) -> RecordRef:
    if not isinstance(value, Mapping):
        raise TypeError("record_ref object required")
    revision = value.get("record_revision")
    return RecordRef(
        entity_type=value["entity_type"],
        record_id=UUID(value["record_id"]),
        data_id=value["data_id"],
        source=SourceType(value["source"]),
        source_id=UUID(value["source_id"]),
        source_mod_id=value.get("source_mod_id"),
        record_revision=None if revision is None else _int(revision, "record_revision"),
    )


def _int(value: Any, name: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


def file_ref(value: Any):
    """FileRef exactly as returned by the API (absolute paths are never accepted)."""
    from dd_viewer.shared.models.file_ref import FileRef, FileType, ReadStatus
    from dd_viewer.shared.models.identity import Fingerprint
    if not isinstance(value, Mapping) or "absolute_path" in value:
        raise TypeError("file_ref object required")
    fingerprint = value.get("fingerprint")
    if fingerprint is not None:
        if not isinstance(fingerprint, Mapping):
            raise TypeError("fingerprint object required")
        fingerprint = Fingerprint(fingerprint["digest"], fingerprint.get("algorithm", "sha256"))
    source_id = value.get("source_id")
    status = value.get("read_status")
    return FileRef(
        path=value["path"],
        file_type=FileType(value.get("file_type", "other")),
        source=SourceType(value["source"]),
        exists=value.get("exists"),
        source_id=None if source_id is None else UUID(source_id),
        read_status=None if status is None else ReadStatus(status),
        fingerprint=fingerprint,
    )
