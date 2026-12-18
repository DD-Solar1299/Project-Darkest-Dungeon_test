"""STEP 1 — File Discovery.

[TODO] Implement real discovery against game/mod roots.
[REF] DDTools installation.game_root / registry_locations patterns.
[NEEDED] Confirmed install path on the machine running tests.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from dd_viewer.shared.models.data_record import SourceType
from dd_viewer.shared.models.file_ref import FileRef, FileType


@dataclass
class DiscoveredHero:
    hero_id: str  # folder name under heroes/
    source: SourceType
    source_root: Path
    hero_root: Path
    candidates: list[FileRef] = field(default_factory=list)


class SourceDiscovery:
    """Discover SourceType roots and Hero candidates. Read-only."""

    def __init__(self) -> None:
        self._roots: dict[SourceType, list[Path]] = {st: [] for st in SourceType}

    def register_root(self, source: SourceType, path: Path) -> None:
        """Register a known root. Does not invent paths."""
        if source is SourceType.SAVE:
            raise ValueError("Save is a separate unimplemented read-only scope")
        p = Path(path)
        if not p.exists():
            # [RULE] do not register missing roots as if they exist
            return
        self._roots[source].append(p.resolve())

    def discover_heroes(self, source: SourceType | None = None) -> list[DiscoveredHero]:
        """
        Scan registered roots for heroes/{hero_id}/.

        Expected layout (Notion 05.02):
          {root}/heroes/{hero_id}/
            {hero_id}.info.darkest
            {hero_id}.art.darkest
            anim/
            {hero_id}_A|B|C|D/
            fx/
            ...
        """
        # [TODO] implement directory walk; only mark exists=True when Path.is_file()
        raise NotImplementedError("STEP 1 File Discovery not yet implemented")

    def find_game_root(self, hint: str | Path | None = None) -> Path | None:
        """
        [TODO] Port / adapt DDTools installation.game_root:
        requires heroes/, effects/, shared/ dirs and Darkest.exe (or platform binary).
        """
        raise NotImplementedError("game root detection not yet implemented")
