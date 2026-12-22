from dd_viewer.modules import ScreenModule, ModuleRoute

# Resource Manager (CR-V2-RES-001): resource browser, and last edits on a saved copy before export.
MODULE = ScreenModule(
    module_id="resource",
    routes=(ModuleRoute("tools.resource_manager", "자원 관리자", "Resource Manager"),),
    panel="dd_viewer.frontend.app.resource_panel:create",
    address_params=frozenset({"path", "source", "q", "group", "copy"}),
    read_scope="resource",
    service="dd_viewer.backend.services.common.resource_browser:ResourceBrowserService",
    strings="resource.json",
)
