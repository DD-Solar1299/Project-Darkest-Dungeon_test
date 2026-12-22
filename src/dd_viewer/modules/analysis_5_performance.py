"""Analysis & Research > Performance (SDD-V3-PERF-001). The number in the file name sets the menu order."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="analysis_performance",
    routes=(ModuleRoute("analysis.performance", "성능 분석 및 최적화", "Performance Analysis & Optimisation"),),
    panel="dd_viewer.frontend.app.analysis_performance_panel:AnalysisPerformancePanel",
    read_scope="analysis_performance",
    service="dd_viewer.backend.services.analysis.performance_analysis:PerformanceAnalysisService",
    strings="analysis_performance.json",
)
