"""STEP 2 — darkest parser for info.darkest and art.darkest.

Rules (Notion 05.03):
- art.darkest anim/fx keys used as-is (Direct mapping)
- No skill↔file inference by name similarity
- Preserve raw_data
- On parse failure → signal PARSE_ERROR; partial success may set exists=False

[TODO] Implement token/block parse based on real crusader (or other) samples.
[NEEDED] Sample .info.darkest / .art.darkest contents from installed game.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DarkestParseResult:
    hero_id: str | None = None
    combat_skills: list[dict[str, Any]] = field(default_factory=list)
    art_map: dict[str, Any] = field(default_factory=dict)  # skill_id -> icon/anim/fx
    stats: dict[str, Any] = field(default_factory=dict)
    weapons: list[dict[str, Any]] = field(default_factory=list)
    armours: list[dict[str, Any]] = field(default_factory=list)
    raw_data: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


class DarkestParser:
    def parse_info(self, text: str) -> DarkestParseResult:
        """Parse {hero}.info.darkest."""
        raise NotImplementedError("info.darkest parser not yet implemented")

    def parse_art(self, text: str) -> DarkestParseResult:
        """Parse {hero}.art.darkest — Direct skill→icon/anim/fx only."""
        raise NotImplementedError("art.darkest parser not yet implemented")

    def merge(self, info: DarkestParseResult, art: DarkestParseResult) -> DarkestParseResult:
        """Combine info levels with art keys by skill id (direct join only)."""
        raise NotImplementedError
