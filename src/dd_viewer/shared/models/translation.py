"""Translation tool (REQ-LOC-001, V1 tools.translation): side-by-side string table projections.

One row is one occurrence of a localization key in one source, with the text in the source
(reference) language and in the target language as committed in the index. Rows are read-only
here; editing goes through Workspace Copy (separate step). Statuses describe what the files
show, not whether a translation is good.
"""
from dataclasses import dataclass, field
from uuid import UUID

# Row status, most severe first. "MULTI" = the key repeats (dialogue groups); occurrences are
# paired by order, which the files cannot prove.
STATUSES = ("MISSING", "EXTRA", "TOKENS", "EMPTY", "SAME", "MULTI", "OK")
UNTRANSLATED = frozenset(("MISSING", "EMPTY", "SAME"))
MAX_ROWS = 1000
MAX_TEXT = 128


@dataclass(frozen=True, slots=True)
class TranslationLink:
    """Button to the screen that uses this key. ``address`` is an internal dd1:// address."""
    label: str
    address: str


@dataclass(frozen=True, slots=True)
class TranslationRow:
    source_id: UUID
    source_label: str
    key: str
    occurrence: int                  # 0-based order of this key in the source language
    count: int                       # occurrences in the source language (target may differ)
    source_text: str
    target_text: str
    status: str
    file_path: str
    link: TranslationLink | None = None


@dataclass(frozen=True, slots=True)
class TranslationPage:
    source_language: str
    target_language: str
    rows: tuple[TranslationRow, ...]
    total: int                       # rows matching the filters
    counts: tuple[tuple[str, int], ...]   # status -> rows in scope (before status/text filters)
    keys_total: int
    offset: int
    index_revision: int
    languages: tuple[str, ...] = field(default=())   # languages observed in the scope
    truncated: bool = False

    @property
    def translated(self):
        counts = dict(self.counts)
        rows = sum(n for s, n in counts.items() if s != "EXTRA")
        return rows - sum(counts.get(s, 0) for s in UNTRANSLATED), rows
