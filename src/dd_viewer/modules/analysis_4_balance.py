"""Analysis & Research > Balance Analysis (SDD-V3-BA-001). The number in the file name sets the menu order."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="analysis_balance",
    routes=(ModuleRoute("analysis.balance", "밸런스 분석", "Balance Analysis"),),
    panel="dd_viewer.frontend.app.analysis_balance_panel:AnalysisBalancePanel",
    address_params=frozenset({"type", "id", "source"}),
    read_scope="analysis_balance",
    service="dd_viewer.backend.services.analysis.balance_analysis:BalanceAnalysisService",
    strings="analysis_balance.json",
)
