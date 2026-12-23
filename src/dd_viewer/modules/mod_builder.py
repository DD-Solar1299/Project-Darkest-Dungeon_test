"""Tools > Mod Builder: pick what to make (merge mods, system & overhaul, DLC, overwrite package)."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="modbuild",
    routes=("tools.mod_builder", ModuleRoute("tools.mod_merge", "모드 합치기", "Merge Mods")),
    moved=(("tools.mod_merge", "dd1://tools.mod_builder?make=merge"),),
    panel="dd_viewer.frontend.app.mod_making_panel:create",
    address_params=frozenset({"make", "mods", "view", "plan", "recipe"}),
    strings="mod_builder.json",
)
