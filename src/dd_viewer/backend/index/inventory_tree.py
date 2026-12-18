"""Internal I05 inventory hierarchy projection; not a public UI/Service DTO."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID

from dd_viewer.shared.models.identity import SourceRef
from dd_viewer.shared.models.inventory import FileEntry


class InventoryTreeStatus(str, Enum):
    CURRENT = "CURRENT"
    UNAVAILABLE = "UNAVAILABLE"
    STALE = "STALE"
    NOT_INDEXED = "NOT_INDEXED"


@dataclass(frozen=True, slots=True)
class InventoryChild:
    name: str
    relative_path: str
    is_directory: bool
    entry: FileEntry | None  # folder prefixes are not FileRefs


@dataclass(frozen=True, slots=True)
class InventoryTreeCursor:
    instance_id: UUID
    source: SourceRef
    index_revision: int
    directory: str
    after_name: str


@dataclass(frozen=True, slots=True)
class InventoryTreePage:
    source: SourceRef
    index_revision: int
    directory: str
    status: InventoryTreeStatus
    children: tuple[InventoryChild, ...] = ()
    next_cursor: InventoryTreeCursor | None = None
