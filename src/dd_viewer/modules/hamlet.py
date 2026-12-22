from dd_viewer.modules import ScreenModule

MODULE = ScreenModule(
    module_id="hamlet",
    routes=("hamlet.list", "hamlet.viewer", "hamlet.build", "hamlet.codex", "hamlet.skin", "hamlet.settings"),
    panel="dd_viewer.frontend.app.hamlet_panel:HamletPanel",
    address_params=frozenset({"kind", "id", "source", "path", "q"}),
    read_scope="hamlet",
    service="dd_viewer.backend.services.hamlet.service:create",
    strings="hamlet.json",
)
