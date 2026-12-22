"""Composition for Make DLC: gives the panel its service (frontend cannot import backend)."""
from dd_viewer.backend.services.modding.dlc_package import ICON_SIZE, DlcPackageService
from dd_viewer.frontend.app.dlc_panel import DlcPanel, scaled_png
from dd_viewer.modules import app_context


def create_panel(shell, bridge):
    from dd_viewer.bootstrap import _export_guard
    context = app_context()
    return DlcPanel(shell, DlcPackageService(context.workspace_saves(), context.app_root,
        _export_guard(context.protected_roots, context.app_root), lambda raw: scaled_png(raw, ICON_SIZE)))
