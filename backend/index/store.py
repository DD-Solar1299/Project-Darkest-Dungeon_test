"""Index / Relation store.

[TODO] SQLite schema for DataRecord + Relation (evidence fields required).
Phase 1: only persist relations with confidence 1.0 and direct evidence.
"""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

from dd_viewer.shared.models.hero import HeroData
from dd_viewer.shared.models.relation import Relation


class IndexStore:
    def __init__(self, db_path: Path | str = ":memory:") -> None:
        self.db_path = Path(db_path) if db_path != ":memory:" else db_path
        # [TODO] open connection + create tables

    def upsert_hero(self, hero: HeroData) -> None:
        raise NotImplementedError

    def get_hero(self, record_id: UUID) -> HeroData | None:
        raise NotImplementedError

    def list_heroes(self) -> list[HeroData]:
        raise NotImplementedError

    def add_relation(self, relation: Relation) -> None:
        relation.validate_phase1()
        raise NotImplementedError
