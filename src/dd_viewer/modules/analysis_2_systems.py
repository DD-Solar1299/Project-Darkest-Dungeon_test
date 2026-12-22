"""Analysis & Research > Game System Explorer (SDD-V3-GSE-001)."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="analysis_systems",
    routes=(ModuleRoute("analysis.systems", "게임 시스템 탐색기", "Game System Explorer"),),
    panel="dd_viewer.frontend.app.analysis_systems_panel:AnalysisSystemsPanel",
    address_params=frozenset({"system", "type", "id", "source"}),
    read_scope="analysis_systems",
    service="dd_viewer.backend.services.analysis.system_explorer:SystemExplorerService",
    strings="analysis_systems.json",
)
