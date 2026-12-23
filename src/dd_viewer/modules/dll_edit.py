"""Tools > DLL Edit: look into a DLL mod, change texts and values in a copy, reuse a list of changes."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="dlledit",
    routes=(ModuleRoute("tools.dll_edit", "DLL 수정", "DLL Edit"),),
    panel="dd_viewer.modules._dll_edit_setup:create_panel",
    address_params=frozenset({"mod"}),
    strings="dll_edit.json",
)
