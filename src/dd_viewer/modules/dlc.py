"""Tools > Mod Builder > Make DLC: a finished mod as a folder for the game's ``dlc`` folder."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="dlc",
    routes=(ModuleRoute("data.dlc_export", "DLC 만들기", "Make DLC"),),
    moved=(("data.dlc_export", "dd1://tools.mod_builder?make=dlc"),),
    panel="dd_viewer.modules._dlc_setup:create_panel",
    strings="dlc.json",
)
