"""DataRecord core model.

Principles (project memory):
- RecordID = internal UUID
- DataID = game ID (e.g. hero folder name)
- Always preserve RawData
- SourceID link, LocalizationRefs, RelatedRefs
- UserChanges kept separate from original
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID, uuid4


from dd_viewer.shared.models.identity import SourceType


@dataclass
class DataRecord:
    """Mutable normalization candidate. Not an immutable published snapshot.

    Legacy default UUID is provisional; I05 must assign persistent identity.
    """

    record_id: UUID = field(default_factory=uuid4)
    data_id: str = ""  # game ID, e.g. "crusader"
    source: SourceType = SourceType.BASE_GAME
    source_root: str | None = None
    localization: dict[str, str] = field(default_factory=dict)  # resolved display strings when available
    related_refs: list[str] = field(default_factory=list)  # FileRef paths or record ids
    raw_data: dict[str, Any] = field(default_factory=dict)
    user_changes: dict[str, Any] = field(default_factory=dict)

    # DATA-001 fields; draft identity must not be treated as a persisted RecordRef.
    data_type: str = ""
    source_id: UUID | None = None
    source_mod_id: str | None = None
    source_path: str | None = None
    revision: int | None = None
    parsed_data: dict[str, Any] = field(default_factory=dict)
    related_files: list[Any] = field(default_factory=list)
    relations: list[Any] = field(default_factory=list)
    evidence: list[Any] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    support_status: str = "UNKNOWN"

    def is_modified(self) -> bool:
        return bool(self.user_changes)
