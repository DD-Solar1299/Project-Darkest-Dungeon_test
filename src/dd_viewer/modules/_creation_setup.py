"""Composition for System & Overhaul Creation: gives the panel its service (frontend cannot import backend)."""
from dd_viewer.backend.services.creation.service import CreationService
from dd_viewer.backend.settings.creation_plan_storage import CreationPlanStorage
from dd_viewer.frontend.app.creation_panel import CreationPanel
from dd_viewer.modules import app_context


def create_panel(shell, bridge):
    context = app_context()
    return CreationPanel(shell, bridge, CreationService(CreationPlanStorage(context.app_root), context.workspace_saves()))
