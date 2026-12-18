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
from enum import Enum
from typing import Any
from uuid import UUID, uuid4


class SourceType(str, Enum):
    BASE_GAME = "base_game"
    LOCAL_MOD = "local_mod"
    STEAM_MOD = "steam_mod"
    USER_CUSTOM = "user_custom"
    WORKSPACE = "workspace"


@dataclass
class DataRecord:
    """Minimal shared record envelope."""

    record_id: UUID = field(default_factory=uuid4)
    data_id: str = ""  # game ID, e.g. "crusader"
    source: SourceType = SourceType.BASE_GAME
    source_root: str | None = None
    localization: dict[str, str] = field(default_factory=dict)  # resolved display strings when available
    related_refs: list[str] = field(default_factory=list)  # FileRef paths or record ids
    raw_data: dict[str, Any] = field(default_factory=dict)
    user_changes: dict[str, Any] = field(default_factory=dict)

    def is_modified(self) -> bool:
        return bool(self.user_changes)
