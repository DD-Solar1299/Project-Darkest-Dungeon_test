"""HeroData and related structures for Phase 1.

Shape follows Notion 05.07 STEP 3 minimum data.
default_skin_id is decided by Service, not Frontend.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from dd_viewer.shared.models.data_record import DataRecord, SourceType
from dd_viewer.shared.models.file_ref import FileRef


@dataclass
class SkinInfo:
    skin_id: str  # e.g. "crusader_A"
    is_default: bool = False
    portrait_path: str | None = None  # {hero}_portrait_roster.png under skin folder
    texture_paths: list[str] = field(default_factory=list)
    folder_path: str | None = None


@dataclass
class CombatSkillEntry:
    skill_id: str
    levels: list[dict[str, Any]] = field(default_factory=list)  # from info.darkest when present
    icon_key: str | None = None  # from art.darkest, direct only
    anim_key: str | None = None  # from art.darkest, direct only
    fx_key: str | None = None  # from art.darkest, direct only


@dataclass
class ActionEntry:
    action_key: str  # string from art or discovered animation name; no heuristic rename
    animation_name: str | None = None  # if skel meta provides it


@dataclass
class HeroData(DataRecord):
    """Normalized Hero payload returned by HeroService."""

    default_skin_id: str | None = None
    portraits: list[FileRef] = field(default_factory=list)
    skins: list[SkinInfo] = field(default_factory=list)
    combat_skills: list[CombatSkillEntry] = field(default_factory=list)
    actions: list[ActionEntry] = field(default_factory=list)
    weapons: list[dict[str, Any]] = field(default_factory=list)
    armours: list[dict[str, Any]] = field(default_factory=list)
    art_resources: dict[str, Any] = field(default_factory=dict)
    related_files: list[FileRef] = field(default_factory=list)

    # raw_data / user_changes inherited from DataRecord
