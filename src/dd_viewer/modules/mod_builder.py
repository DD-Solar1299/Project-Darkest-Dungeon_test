"""Tools > Mod Builder: combine mods and hand the result to Data Files > Export Mod."""
from dd_viewer.modules import ScreenModule

MODULE = ScreenModule(
    module_id="modbuild",
    routes=("tools.mod_builder",),
    panel="dd_viewer.frontend.app.mod_builder_panel:create",
    address_params=frozenset({"mods"}),
    strings="mod_builder.json",
)
