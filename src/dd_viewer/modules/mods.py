"""Mod manager screen (docs/architecture/MOD-MANAGER-20261222.md)."""
from dd_viewer.modules import ScreenModule

MODULE = ScreenModule(
    module_id="mods",
    routes=("tools.mod_manager",),
    panel="dd_viewer.frontend.app.mod_manager_panel:ModManagerPanel",
    read_scope="mods",
    service="dd_viewer.backend.services.modding.mod_check:create",
    strings="mods.json",
)
