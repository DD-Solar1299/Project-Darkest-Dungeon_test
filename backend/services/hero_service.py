"""STEP 4 — HeroService.

Minimum API surface from Notion 05.07 / BE-HERO-001.
Does NOT own Workspace Import (see WorkspaceService).
"""

from __future__ import annotations

from uuid import UUID

from dd_viewer.shared.models.data_record import SourceType
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero import HeroData, CombatSkillEntry, ActionEntry, SkinInfo
from dd_viewer.shared.models.spine import SpineResourceSet


class HeroService:
    """
    [TODO] Wire Discovery → Parser → Normalizer → Index.
    All methods must return only data backed by existing files / direct parse.
    """

    def get_hero_list(self, source_filter: SourceType | None = None) -> list[HeroData]:
        raise NotImplementedError

    def get_hero(self, record_id: UUID) -> HeroData | None:
        raise NotImplementedError

    def get_hero_by_data_id(self, data_id: str, source: SourceType | None = None) -> HeroData | None:
        raise NotImplementedError

    def get_hero_portraits(self, record_id: UUID) -> list[FileRef]:
        raise NotImplementedError

    def get_hero_skins(self, record_id: UUID) -> list[SkinInfo]:
        raise NotImplementedError

    def get_hero_combat_skills(self, record_id: UUID) -> list[CombatSkillEntry]:
        raise NotImplementedError

    def get_hero_actions(self, record_id: UUID) -> list[ActionEntry]:
        raise NotImplementedError

    def get_hero_art_resources(self, record_id: UUID) -> dict:
        raise NotImplementedError

    def get_related_files(self, record_id: UUID) -> list[FileRef]:
        """STEP 7 — read-only FileRef list."""
        raise NotImplementedError

    def get_spine_resources(
        self,
        record_id: UUID,
        action_key: str,
        skin_id: str | None = None,
    ) -> SpineResourceSet:
        """STEP 5 — paths + meta only."""
        raise NotImplementedError
