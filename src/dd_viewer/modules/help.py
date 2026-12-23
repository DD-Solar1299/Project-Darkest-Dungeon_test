"""Help: the user guide, version history, update check and problem report (docs/release/)."""
from dd_viewer.modules import ModuleGroup, ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="help",
    groups=(ModuleGroup("help", "도움말", "Help", icon="book", after="tools"),),
    routes=(ModuleRoute("help.guide", "사용 설명서", "User Guide"),
            ModuleRoute("help.version", "버전과 업데이트", "Version & Updates")),
    panel="dd_viewer.frontend.app.help_panel:HelpPanel",
    strings="help.json",
)
