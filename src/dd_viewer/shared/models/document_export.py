"""Document Export (SDD-DOC-004, EXP-CUR/HERO/MON/DUN/HAM/CDX-001): the one document shape every format is made from.

A document is a list of entries (a hero, a trinket, one part of a report). Text here is ready to
print: the screen turns text keys into words before a file is made.
"""
from dataclasses import dataclass, field
from enum import Enum

ROUTE = "tools.document_export"
SCOPE_LIST = "document.list"
SCOPE_BUILD = "document.build"
HERO = "hero"                       # category id beside the shared-catalog ones
TOWN_KINDS = ("town", "district", "event")     # town records the shared catalog does not list
CHOICES = (HERO, *TOWN_KINDS)
MAX_ENTRIES = 1000                  # entries of one document
MAX_IMAGE_TOTAL = 64 * 1024 * 1024  # bytes of pictures in one document


class DocumentType(str, Enum):
    GUIDE = "guide"                 # what a player reads: picture, description, values
    DETAIL = "detail"               # adds ids, sources and file paths
    COMPARE = "compare"             # only what differs from the original game
    CHECK = "check"                 # names and pictures that are missing


class DocumentFormat(str, Enum):
    PPTX = "pptx"
    XLSX = "xlsx"
    DOCX = "docx"
    TXT = "txt"


@dataclass(frozen=True, slots=True)
class DocSection:
    title: str
    rows: tuple                     # (label, value) pairs, or one tuple per line when columns are given
    columns: tuple = ()
    note: str = ""
    page: int = 0                   # template page this belongs to; 0 = no page template
    grid: tuple = ()                # (columns, rows): the same rows as a real table, where the format can draw one
    icons: tuple = field(default=(), repr=False)    # PNG or None beside each row


@dataclass(frozen=True, slots=True)
class DocEntry:
    name: str
    meta: str = ""                  # one line under the name
    description: str = ""
    sections: tuple = ()
    image: bytes | None = field(default=None, repr=False)      # PNG


@dataclass(frozen=True, slots=True)
class Document:
    title: str
    notes: tuple = ()
    entries: tuple = ()


@dataclass(frozen=True, slots=True)
class DocumentItem:
    source_id: str
    data_id: str
    name: str
    source_label: str


@dataclass(frozen=True, slots=True)
class DocumentList:
    category_id: str
    items: tuple
    total: int


@dataclass(frozen=True, slots=True)
class BuiltEntry:
    """One record as read; section titles and notes are still text keys."""
    name: str
    name_status: str
    data_id: str
    source_label: str
    description: str
    sections: tuple                 # DocSection
    files: tuple = ()
    image: bytes | None = field(default=None, repr=False)
    image_status: str = ""          # "" = this category has no picture path
    source_id: str = ""


@dataclass(frozen=True, slots=True)
class DocumentData:
    category_id: str
    document_type: DocumentType
    entries: tuple
    sources: tuple                  # (label, source id) of every source read
    index_revision: int
    skipped: int = 0                # chosen records with nothing to show in this document type
    images_left_out: int = 0        # pictures over MAX_IMAGE_TOTAL
