"""Ordered raw parse and provenance contracts."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.snapshot import freeze


class ParseStatus(str, Enum):
    OK = "OK"
    PARTIAL = "PARTIAL"
    ERROR = "ERROR"
    UNSUPPORTED = "UNSUPPORTED"
    STALE = "STALE"


@dataclass(frozen=True, slots=True)
class Token:
    raw: str
    value: str
    line: int
    column: int
    quoted: bool = False


@dataclass(frozen=True, slots=True)
class Field:
    name: str
    values: tuple[Token, ...]
    line: int
    column: int


@dataclass(frozen=True, slots=True)
class Node:
    name: str
    fields: tuple[Field, ...]
    line: int


@dataclass(frozen=True, slots=True)
class JsonObject:
    """Ordered pairs distinguish objects from arrays, including duplicate keys."""
    pairs: tuple[tuple[str, Any], ...]

    def __post_init__(self):
        object.__setattr__(self, "pairs", freeze(self.pairs))


@dataclass(frozen=True, slots=True)
class ParseResult:
    ref: FileRef
    kind: FileKind
    fingerprint: Fingerprint | None
    parser_version: str
    status: ParseStatus
    raw: bytes = field(repr=False)
    nodes: tuple[Node, ...] = ()
    structured: Any = field(default=None, repr=False)
    diagnostics: tuple[str, ...] = ()

    def __post_init__(self):
        self.ref.require_exact()
        object.__setattr__(self, "structured", freeze(self.structured))
