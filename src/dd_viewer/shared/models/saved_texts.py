"""Translated texts of a saved copy (Resource Manager > texts > translation)."""
from dataclasses import dataclass, field
from uuid import UUID

MAX_ENTRY_TEXT = 20000
WARNINGS = ("TOKENS", "OLD_LOC2")


@dataclass(frozen=True, slots=True)
class CopyText:
    """One key the copy defines: every text of it in one language, in file order."""
    language: str
    key: str
    texts: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TextChange:
    """A checked change of one text. ``files`` is exactly what applying it will store."""
    action: str                             # SET or RESET
    language: str
    key: str
    text: str | None
    copy_id: UUID
    token: str | None                       # None: a new saved copy
    path: str
    warnings: tuple[str, ...] = ()
    files: tuple = field(default=(), repr=False)
