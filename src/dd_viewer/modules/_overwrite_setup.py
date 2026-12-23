"""Composition for Overwrite Package: gives the panel its service (frontend cannot import backend)."""
from dd_viewer.backend.services.modding.overwrite_package import OverwritePackageService
from dd_viewer.frontend.app.overwrite_panel import OverwritePanel
from dd_viewer.modules import app_context


def create_panel(shell, bridge):
    from dd_viewer.bootstrap import _export_guard
    context = app_context()
    return OverwritePanel(shell, OverwritePackageService(context.workspace_saves(), context.app_root,
                                                         _export_guard(context.protected_roots, context.app_root)))
