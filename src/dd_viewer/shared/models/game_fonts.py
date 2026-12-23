"""Fonts of the game (fonts/fonts.darkest and its BMFont files) per game language."""
from dataclasses import dataclass, field
from uuid import UUID

FONTS_SCOPE = "resource.fonts"
SAMPLE_SCOPE = "resource.font_sample"
DEFINITIONS = "fonts/fonts.darkest"
MAX_SAMPLE = 200
MAX_MISSING = 400                       # letters listed per font


@dataclass(frozen=True, slots=True)
class MissingLetter:
    letter: str
    texts: int                          # texts of the language that use it
    key: str                            # one of those texts


@dataclass(frozen=True, slots=True)
class FontRow:
    """One BMFont file a font uses in the asked language."""
    font: str                           # id in fonts.darkest, e.g. "dwarven_axe_large"
    role: str                           # BASE, ADDED (added to the base font) or REPLACED (instead of it)
    path: str
    source_id: UUID | None = None       # None: the file was not found
    face: str = ""
    size: int = 0
    line_height: int = 0
    letters: int = 0
    pages: tuple[str, ...] = ()
    lost_pages: tuple[str, ...] = ()    # pages named by the file but not found
    places: tuple[str, ...] = ()        # font_ref ids that use the font
    problem: str | None = None          # FILE_MISSING or UNREADABLE
    needed: str = field(default="", repr=False)   # its letters that texts of the language use


@dataclass(frozen=True, slots=True)
class FontPage:
    language: str
    rows: tuple[FontRow, ...]
    missing: tuple[tuple[str, tuple[MissingLetter, ...], int], ...]   # (font, letters, total)
    texts: int                          # texts of the language that were looked at
    index_revision: int


@dataclass(frozen=True, slots=True)
class FontSample:
    paths: tuple[str, ...]
    text: str
    png: bytes = field(repr=False)
    missing: str = ""                   # letters of the text the file does not have


@dataclass(frozen=True, slots=True)
class FontCheck:
    """A checked change of one font file. ``files`` is exactly what applying it will store."""
    action: str                         # REPLACE or RESET
    path: str
    copy_id: UUID
    token: str | None                   # None: a new saved copy
    face: str = ""
    letters: int = 0
    lost: str = ""                      # letters the texts need, shown by the old file and not by the new one
    filled: int = 0                     # letters missing so far that the new one has
    warnings: tuple[str, ...] = ()
    files: tuple = field(default=(), repr=False)
