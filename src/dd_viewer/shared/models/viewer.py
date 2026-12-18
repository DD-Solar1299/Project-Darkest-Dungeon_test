"""Read-only common Viewer projections; raw and derived values kept separate."""
from dataclasses import dataclass
from dd_viewer.shared.contracts.result import RecordSnapshot
from dd_viewer.shared.contracts.query import Page
from dd_viewer.shared.models.related import RelatedItem
from dd_viewer.shared.models.localization import LocalizedValue
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.parsed import ParseStatus


@dataclass(frozen=True,slots=True)
class RawPreview:
    file_ref: FileRef
    parse_status: ParseStatus | None
    parser_version: str | None
    text: str | None
    byte_count: int | None
    truncated: bool


@dataclass(frozen=True,slots=True)
class ViewerDetail:
    record: RecordSnapshot
    raw_files: tuple[RawPreview,...]
    localization: LocalizedValue
    related: Page[RelatedItem]
