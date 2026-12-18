"""Scope, pagination and exact/ambiguous resolution; no index implementation."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Generic, TypeVar
from uuid import UUID

from dd_viewer.shared.models.identity import RecordRef, Fingerprint, require_revision, require_text, require_uuid
from dd_viewer.shared.models.snapshot import freeze

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class PageCursor:
    token: str = field(repr=False)
    index_revision: int
    query_fingerprint: Fingerprint

    def __post_init__(self):
        require_text(self.token, "cursor")
        require_revision(self.index_revision, "index_revision")
        if not isinstance(self.query_fingerprint, Fingerprint):
            raise TypeError("typed query fingerprint required")

    def matches(self, index_revision: int, query_fingerprint: Fingerprint) -> bool:
        return self.index_revision == index_revision and self.query_fingerprint == query_fingerprint


@dataclass(frozen=True, slots=True)
class PageRequest:
    limit: int
    cursor: PageCursor | None = None

    def __post_init__(self):
        if type(self.limit) is not int or self.limit < 1:
            raise ValueError("positive page limit required")
        if self.cursor is not None and not isinstance(self.cursor, PageCursor):
            raise TypeError("typed cursor required")


@dataclass(frozen=True, slots=True)
class Query:
    scope: str
    language: str
    source_filter: tuple[UUID, ...] | None = None
    text: str | None = None
    filters: Mapping[str, Any] = field(default_factory=dict)
    sort: tuple[str, ...] = ()
    page_request: PageRequest | None = None

    def __post_init__(self):
        require_text(self.scope, "scope")
        require_text(self.language, "language")
        if self.source_filter is not None:
            if not isinstance(self.source_filter, (list, tuple)):
                raise TypeError("source_filter must be a sequence or None")
            values = tuple(self.source_filter)
            for source_id in values:
                require_uuid(source_id, "source_filter")
            if len(set(values)) != len(values):
                raise ValueError("duplicate source IDs")
            object.__setattr__(self, "source_filter", values)
        if self.text is not None and not isinstance(self.text, str):
            raise TypeError("text must be a string or None")
        if not isinstance(self.filters, Mapping):
            raise TypeError("filters must be a mapping")
        object.__setattr__(self, "filters", freeze(self.filters))
        if not isinstance(self.sort, (tuple, list)):
            raise TypeError("sort must be a sequence")
        sort = tuple(self.sort)
        for key in sort:
            require_text(key, "sort key")
        object.__setattr__(self, "sort", sort)
        if self.page_request is not None and not isinstance(self.page_request, PageRequest):
            raise TypeError("typed page_request required")


@dataclass(frozen=True, slots=True)
class Page(Generic[T]):
    items: tuple[T, ...]
    index_revision: int
    total: int | None = None
    next_cursor: PageCursor | None = None

    def __post_init__(self):
        require_revision(self.index_revision, "index_revision")
        if not isinstance(self.items, (tuple, list)):
            raise TypeError("items must be a sequence")
        object.__setattr__(self, "items", freeze(self.items))
        if self.total is not None:
            require_revision(self.total, "total")
            if self.total < len(self.items):
                raise ValueError("total cannot be smaller than returned items")
        if self.next_cursor is not None:
            if not isinstance(self.next_cursor, PageCursor):
                raise TypeError("typed cursor required")
            if self.next_cursor.index_revision != self.index_revision:
                raise ValueError("stale cursor revision")


class ResolutionKind(str, Enum):
    EXACT = "EXACT"
    AMBIGUOUS = "AMBIGUOUS"
    MISSING = "MISSING"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True, slots=True)
class Resolution:
    kind: ResolutionKind
    candidates: tuple[RecordRef, ...] = ()

    def __post_init__(self):
        if not isinstance(self.kind, ResolutionKind):
            raise TypeError("typed resolution kind required")
        if not isinstance(self.candidates, (tuple, list)):
            raise TypeError("candidates must be a sequence")
        candidates = tuple(self.candidates)
        if any(not isinstance(ref, RecordRef) for ref in candidates):
            raise TypeError("exact RecordRefs required")
        if len({ref.record_id for ref in candidates}) != len(candidates):
            raise ValueError("duplicate record identity")
        if self.kind is ResolutionKind.EXACT and len(candidates) != 1:
            raise ValueError("EXACT requires one candidate")
        if self.kind is ResolutionKind.AMBIGUOUS and len(candidates) < 2:
            raise ValueError("AMBIGUOUS requires multiple candidates")
        if self.kind is ResolutionKind.MISSING and candidates:
            raise ValueError("MISSING cannot contain candidates")
        object.__setattr__(self, "candidates", candidates)

    @property
    def exact_ref(self) -> RecordRef | None:
        return self.candidates[0] if self.kind is ResolutionKind.EXACT else None
