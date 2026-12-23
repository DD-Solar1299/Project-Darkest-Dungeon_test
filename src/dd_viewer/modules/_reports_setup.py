"""Composition for Reports: gives the panel its save-report service (frontend cannot import backend)."""
from dd_viewer.backend.services.analysis.play_report import PlayReportService
from dd_viewer.frontend.app.analysis_reports_panel import AnalysisReportsPanel
from dd_viewer.modules import app_context


def create_panel(shell, bridge):
    return AnalysisReportsPanel(shell, bridge, PlayReportService(app_context().app_root))
