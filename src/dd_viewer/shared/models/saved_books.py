"""Resource Manager > saved copy > book: files the user collected, shown as pictures.

A book is a saved Workspace copy, so everything put in it is a copy that can be edited, undone and
exported as a mod. The original game and mod files stay as they are.
"""
from dataclasses import dataclass, field
from uuid import UUID
from dd_viewer.shared.models.hero_images import HeroImage
from dd_viewer.shared.models.saved_resources import SavedFileRow

MAX_TITLE = 80
BOOK_ACTIONS = ("NEW", "ADD", "RECOLOUR", "REMOVE", "RENAME")
# Shown to the user before the change; none of them blocks it.
BOOK_WARNINGS = ("EXISTS", "NOT_ADDED", "OWN_PATH", "NOT_RECOLOURED", "ATLAS_USES", "REPLACED", "OTHER_SIZE", "SHARED_POSE")


@dataclass(frozen=True, slots=True)
class BookPage:
    row: SavedFileRow
    image: HeroImage | None = field(default=None, repr=False)      # PNG files only


@dataclass(frozen=True, slots=True)
class BookView:
    copy_id: UUID
    token: str
    title: str
    pages: tuple[BookPage, ...]


@dataclass(frozen=True, slots=True)
class BookChange:
    """A checked change of a book. ``files`` is exactly what applying it will store."""
    action: str
    copy_id: UUID
    token: str | None                       # None: a new book
    title: str
    count: int = 0
    warnings: tuple[tuple[str, tuple[str, ...]], ...] = ()      # (BOOK_WARNINGS value, names)
    files: tuple = field(default=(), repr=False)
