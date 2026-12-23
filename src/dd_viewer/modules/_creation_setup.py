"""Composition for System & Overhaul Creation: gives the panel its service (frontend cannot import backend)."""
from dd_viewer.backend.services.creation.service import CreationService
from dd_viewer.frontend.app.creation_panel import CreationPanel
from dd_viewer.modules import app_context


def create_panel(shell, bridge):
    from dd_viewer.bootstrap import _export_guard
    context = app_context()
    return CreationPanel(shell, bridge, CreationService(saves=context.workspace_saves(), app_root=context.app_root,
                                                        protected=_export_guard(context.protected_roots, context.app_root)))
