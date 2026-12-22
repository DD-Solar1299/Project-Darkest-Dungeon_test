"""Monster screens: viewer, build, codex, skin and settings. The list stays on the shared catalog."""
from dd_viewer.modules import ScreenModule

MODULE = ScreenModule(
    module_id="monster",
    routes=("monster.viewer", "monster.build", "monster.codex", "monster.skin", "monster.settings"),
    panel="dd_viewer.modules._monster_setup:create_panel",
    address_params=frozenset({"id", "source", "q", "species", "dungeon", "enemy_type", "boss", "group"}),
    read_scope="monster",
    service="dd_viewer.backend.services.common.monster:MonsterService",
    strings="monster.json",
    catalog_sections="dd_viewer.backend.services.common.monster:catalog_sections",
)
