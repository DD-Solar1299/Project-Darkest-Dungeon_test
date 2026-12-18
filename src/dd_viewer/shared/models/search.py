"""Search hits preserve record identity or a separate exact translation occurrence."""
from dataclasses import dataclass
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.localization import LocalizationEntry


@dataclass(frozen=True, slots=True)
class SearchMatch:
    field: str
    text: str
    raw: str
    span: str
    highlight_spans: tuple[tuple[int, int], ...]


@dataclass(frozen=True, slots=True)
class SearchHit:
    record_ref: RecordRef | None
    translation_entry: LocalizationEntry | None
    file_ref: FileRef
    display_name: str
    matches: tuple[SearchMatch, ...]
    language: str | None
    stale: bool
    # Record label is DataID fallback until exact localization binding is established.
    fallback: bool
    route_capability: str = "UNKNOWN"
    matches_truncated: bool = False

    def __post_init__(self):
        self.file_ref.require_exact()
        if (self.record_ref is None) == (self.translation_entry is None):
            raise ValueError("exact record or translation occurrence required")
        if self.record_ref is not None and self.record_ref.source_id != self.file_ref.source_id:
            raise ValueError("search source mismatch")
        if self.translation_entry is not None and self.translation_entry.file_ref != self.file_ref:
            raise ValueError("search entry mismatch")
