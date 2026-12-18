"""STEP 8 — WorkspaceService (separated from HeroService).

Flow:
  Hero Viewer Drop → import_files → conflict policy → Index refresh → UI

Phase 1 conflict: default skip + notify; overwrite only with explicit UI confirm.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from uuid import UUID


@dataclass
class ImportResult:
    source_path: str
    dest_path: str | None
    status: str  # e.g. "copied" | "skipped" | "error"
    message: str
    record_id: UUID | None = None


class WorkspaceService:
    def import_files(self, paths: list[str | Path], target: str | Path) -> list[ImportResult]:
        """
        [TODO] Copy into workspace only. Never write into base_game / steam_mod originals.
        Apply skip-by-default conflict policy.
        """
        raise NotImplementedError("Workspace import not yet implemented")
