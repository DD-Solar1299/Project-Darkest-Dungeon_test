"""Data Files > Overwrite Package: what a pack changes outside the mods folder, and a safe result of it."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="overwrite",
    routes=(ModuleRoute("data.overwrite_export", "덮어쓰기 묶음", "Overwrite Package"),),
    panel="dd_viewer.modules._overwrite_setup:create_panel",
    strings="overwrite.json",
)
