from dd_viewer.modules import ScreenModule, ModuleRoute

# Resource Manager (CR-V2-RES-001): resource browser, and last edits on a saved copy before export.
MODULE = ScreenModule(
    module_id="resource",
    routes=(ModuleRoute("tools.resource_manager", "자원 관리자", "Resource Manager"),),
    # R003 N02: the translation tool is a part of the Resource Manager, not a menu of its own.
    moved=(("tools.translation", "dd1://tools.resource_manager?area=text"),),
    panel="dd_viewer.frontend.app.resource_panel:create",
    address_params=frozenset({"path", "source", "q", "group", "category", "copy", "area"}),
    read_scope="resource",
    service="dd_viewer.backend.services.common.resource_browser:ResourceBrowserService",
    strings="resource.json",
)
