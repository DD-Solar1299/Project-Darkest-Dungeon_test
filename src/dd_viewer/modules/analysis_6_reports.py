"""Analysis & Research > Reports (SDD-V2-RPT-001, CR-V3-NAV-001). The number in the file name sets the menu order."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="analysis_reports",
    routes=(ModuleRoute("analysis.reports", "리포트", "Reports"),),
    panel="dd_viewer.frontend.app.analysis_reports_panel:AnalysisReportsPanel",
    read_scope="analysis_reports",
    service="dd_viewer.backend.services.analysis.reports:ReportService",
    strings="analysis_reports.json",
)
