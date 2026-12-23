"""Reports over the loaded data (SDD-V2-RPT-001, placed by CR-V3-NAV-001): counts and comparisons only.

A report gathers, compares and draws. Turning it into a document file is Document Export's job.
"""
from dataclasses import dataclass
from enum import Enum

ROUTE = "analysis.reports"
SCOPE_SOURCES = "analysis_reports.sources"
SCOPE_BUILD = "analysis_reports.build"
MAX_ROWS = 300


class ReportKind(str, Enum):
    STATUS = "status"
    COMPARE = "compare"
    RELATIONS = "relations"
    CHECKS = "checks"
    PLAY = "play"
    CHALLENGE = "challenge"


SAVE_KINDS = (ReportKind.PLAY, ReportKind.CHALLENGE)    # read save folders, not the loaded game data
PLANNED = ("guide", "detail")                           # made on another screen


@dataclass(frozen=True, slots=True)
class Word:
    """A text key; the screen turns it into words. Plain ``str`` cells are shown as they are."""
    key: str


@dataclass(frozen=True, slots=True)
class Size:
    value: int                      # bytes


@dataclass(frozen=True, slots=True)
class Name:
    """A column title that is a name from the data, not a text key."""
    text: str


@dataclass(frozen=True, slots=True)
class Change:
    value: int
    difference: int                 # from the first save


@dataclass(frozen=True, slots=True)
class ReportRow:
    cells: tuple                    # Word, Size, Change, int or str, one per column
    address: str | None = None      # another screen that shows this row


@dataclass(frozen=True, slots=True)
class ReportSection:
    name: str
    columns: tuple
    rows: tuple
    total: int                      # rows before MAX_ROWS was applied
    bar: int | None = None          # column drawn as a bar


@dataclass(frozen=True, slots=True)
class ReportSource:
    source_id: str
    label: str
    ready: bool


@dataclass(frozen=True, slots=True)
class ReportSources:
    sources: tuple


@dataclass(frozen=True, slots=True)
class Report:
    kind: ReportKind
    sections: tuple
    sources: tuple                  # labels of what was read
    index_revision: int | None      # None: not made from the loaded data
    made_at: str                    # UTC, ISO 8601
    incomplete_sources: tuple = ()
    base_missing: bool = False
