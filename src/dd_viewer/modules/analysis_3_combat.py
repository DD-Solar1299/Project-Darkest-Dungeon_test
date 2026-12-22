"""Analysis & Research > Combat Simulation (SDD-V3-CS-001). The number in the file name sets the menu order."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="analysis_combat",
    routes=(ModuleRoute("analysis.combat", "전투 시뮬레이션", "Combat Simulation"),),
    panel="dd_viewer.frontend.app.analysis_combat_panel:AnalysisCombatPanel",
    address_params=frozenset({"type", "id", "source"}),
    read_scope="analysis_combat",
    service="dd_viewer.backend.services.analysis.combat_simulation:CombatSimulationService",
    strings="analysis_combat.json",
)
