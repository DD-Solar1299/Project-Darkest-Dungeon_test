"""Save / reopen Workspace copies in the application's own data folder.

This never writes a game, mod or Save folder: the only target is the app data directory
(``<app data>/workspaces``). Saving stores the copy's bytes and their exact origin; opening a
saved copy publishes it again as a volatile draft that the existing editor can open.
Every operation answers with the ordinary ``CopyProjectsView`` (its ``saved`` rows).
"""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.identity import require_uuid, require_revision


class StoreOperation(str, Enum):
    LIST = "LIST"
    SAVE = "SAVE"
    RESTORE = "RESTORE"
    DELETE = "DELETE"
    EXPORT = "EXPORT"


@dataclass(frozen=True, slots=True)
class StoreIntent:
    operation: StoreOperation
    workspace_id: UUID | None = None
    generation: int | None = None
    confirmed: bool = False
    destination: str | None = None  # EXPORT only: an existing folder the user picked

    def __post_init__(self):
        if not isinstance(self.operation, StoreOperation) or type(self.confirmed) is not bool:
            raise ValueError("typed workspace store intent required")
        if self.destination is not None and (self.operation is not StoreOperation.EXPORT
                or not isinstance(self.destination, str) or not 0 < len(self.destination) <= 1024):
            raise ValueError("destination is for export only")
        if self.operation is StoreOperation.LIST:
            if self.workspace_id is not None or self.generation is not None or self.confirmed:
                raise ValueError("list takes no target")
            return
        require_uuid(self.workspace_id, "workspace")
        if self.operation is StoreOperation.SAVE:
            require_revision(self.generation, "generation")
        elif self.generation is not None:
            raise ValueError("unexpected generation")
        # Saving overwrites the previous save of the same copy; deleting removes it;
        # exporting writes a new folder under <app data>/exports.
        if self.confirmed != (self.operation in (StoreOperation.SAVE, StoreOperation.DELETE, StoreOperation.EXPORT)):
            raise ValueError("explicit save/delete/export approval required")


@dataclass(frozen=True, slots=True)
class SavedProjectRow:
    workspace_id: UUID
    generation: int
    saved_at: str
    paths: tuple[str, ...]
    size: int
    opened: bool = False
    title: str = ""             # mod name in its project.xml


@dataclass(frozen=True, slots=True)
class ExportReceipt:
    """Result of Tools > Export for one saved copy. folder is None when the check blocked it."""
    workspace_id: UUID
    folder: str | None
    files: tuple[str, ...]
    blocked: tuple[tuple[str, str], ...]
    string_tables: int
    loc2_skipped: tuple[tuple[str, str], ...] = ()     # string tables without .loc2, with the reason
