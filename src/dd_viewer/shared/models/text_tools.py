"""Resource Manager > texts: problems with texts and the XML that fixes them."""
from dataclasses import dataclass, field
from uuid import UUID

SCAN_SCOPE = "texttools.scan"
MAKE_SCOPE = "texttools.make"
# LOC2_ONLY    compiled texts that no XML of the mod has: nothing to edit yet
# BROKEN_XML   a table that cannot be read
# NOT_BUILT    texts in the XML that the mod's .loc2 files do not have
# MISSING      texts of the reference language without one in the target language, in any source
# NO_TEXT      monsters, heroes, items ... of the mod's data files without a text in both languages
PROBLEMS = ("LOC2_ONLY", "BROKEN_XML", "NOT_BUILT", "MISSING", "NO_TEXT")
MAX_SAMPLE = 5
MAX_LINES = 20000


@dataclass(frozen=True, slots=True)
class TextProblem:
    kind: str
    source_id: UUID
    path: str                               # the XML file, or the one that would be made; "" for ids
    count: int                              # texts; 0 when unknown
    sample: tuple[str, ...] = ()            # some ids
    languages: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class TextScan:
    problems: tuple[TextProblem, ...]
    reference: str
    target: str
    sources: int                            # mods that were checked
    unreadable: tuple[str, ...]             # .loc2 files with an unknown form
    index_revision: int
    base_game: bool = True                  # False: texts the game itself has may be reported as missing


@dataclass(frozen=True, slots=True)
class TextLine:
    """Every text of one id in one language, as it goes into the XML."""
    key: str
    texts: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class MadeTexts:
    """What fixes one problem: whole files, or lines of ``language``. Nothing is stored yet."""
    problem: TextProblem
    language: str
    files: tuple[tuple[str, bytes], ...] = field(default=(), repr=False)
    lines: tuple[TextLine, ...] = field(default=(), repr=False)
    notes: tuple[tuple[str, int], ...] = ()             # (code, count), e.g. ("UNKNOWN_ID", 3)
    fixes: tuple[tuple[str, int, str], ...] = ()        # repairs of a broken table: (code, line, id)
    preview: str = field(default="", repr=False)        # the XML as text, cut to a readable size
