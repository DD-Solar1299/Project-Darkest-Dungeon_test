"""Analysis & Research (requirement 3). Routes follow CR-V3-NAV-001; only finished screens are listed."""
from dd_viewer.modules import ModuleGroup, ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="analysis",
    groups=(ModuleGroup("analysis", "분석 및 연구", "Analysis & Research", icon="book", after="codex"),),
    routes=(ModuleRoute("analysis.relations", "데이터 관계 탐색기", "Data Relation Explorer"),),
    panel="dd_viewer.frontend.app.analysis_relations_panel:AnalysisRelationsPanel",
    address_params=frozenset({"type", "id", "source", "q"}),
    read_scope="analysis",
    service="dd_viewer.backend.services.analysis.relation_explorer:RelationExplorerService",
    strings="analysis.json",
)
