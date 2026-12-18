"""Path / Resource resolver.

[TODO] Resolve skin folders, portrait, anim/fx skel+atlas+texture from real tree.
Never create paths for files that do not exist.
"""

from __future__ import annotations

from pathlib import Path

from dd_viewer.shared.models.file_ref import FileRef, FileType
from dd_viewer.shared.models.data_record import SourceType
from .source_discovery import DiscoveredHero


class PathResolver:
    def resolve_skin_folders(self, hero: DiscoveredHero) -> list[Path]:
        """Return existing {hero_id}_A|B|C|D directories only."""
        raise NotImplementedError

    def resolve_portrait(self, hero: DiscoveredHero, skin_id: str) -> FileRef | None:
        """{hero_id}_portrait_roster.png under skin folder if exists."""
        raise NotImplementedError

    def resolve_spine_set(
        self,
        hero: DiscoveredHero,
        action_key: str | None = None,
        skin_id: str | None = None,
    ) -> dict[str, FileRef]:
        """Return only existing skel/atlas/texture (+ fx variants)."""
        raise NotImplementedError
