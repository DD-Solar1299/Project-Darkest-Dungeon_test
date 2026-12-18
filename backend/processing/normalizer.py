"""STEP 3 — DataNormalizer.

Builds HeroData from discovery + parse results.
Service (not Frontend) decides default_skin_id.
"""

from __future__ import annotations

from backend.discovery.source_discovery import DiscoveredHero
from dd_viewer.shared.models.hero import HeroData
from backend.parser.darkest_parser import DarkestParseResult


class DataNormalizer:
    def normalize_hero(
        self,
        discovered: DiscoveredHero,
        parse_result: DarkestParseResult,
        default_skin_id: str | None = None,
    ) -> HeroData:
        """
        [TODO]
        - Assign record_id
        - Map skins from real folders; set is_default only for default_skin_id
        - Portraits from skin folders
        - combat_skills / actions from parse (direct keys only)
        - related_files from discovery candidates where exists=True
        - Preserve raw_data
        """
        raise NotImplementedError("HeroData normalization not yet implemented")

    def choose_default_skin_id(self, skin_ids: list[str]) -> str | None:
        """
        [TODO][NEEDED] Confirm rule from tech notes (e.g. prefer _A, or first existing).
        Must not be guessed by Frontend.
        """
        if not skin_ids:
            return None
        # Placeholder only — do not treat as final rule until 05.06/12 confirmed
        for preferred in ("_A", "_B", "_C", "_D"):
            for s in skin_ids:
                if s.endswith(preferred):
                    return s
        return skin_ids[0]
