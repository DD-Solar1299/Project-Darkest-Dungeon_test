"""Tools > System & Overhaul Creation (requirement 4): plan a large mod, make its systems, combine the parts."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="creation",
    routes=(ModuleRoute("tools.creation", "시스템·오버홀 제작", "System & Overhaul Creation"),),
    panel="dd_viewer.modules._creation_setup:create_panel",
    address_params=frozenset({"view", "plan", "recipe"}),
    read_scope="creation",
    service="dd_viewer.backend.services.creation.service:create",
    strings="creation.json",
)
