"""Dungeon screens: viewer, build, codex, skin and settings (the list stays in the shared catalog)."""
from dd_viewer.modules import ScreenModule

MODULE = ScreenModule(
    module_id="dungeon",
    routes=("dungeon.viewer", "dungeon.build", "dungeon.codex", "dungeon.skin", "dungeon.settings"),
    panel="dd_viewer.frontend.app.dungeon_panel:DungeonPanel",
    address_params=frozenset({"id", "source"}),
    read_scope="dungeon",
    service="dd_viewer.backend.services.common.dungeon:create",
    strings="dungeon.json",
    catalog_sections="dd_viewer.backend.services.common.dungeon:catalog_sections",
)
