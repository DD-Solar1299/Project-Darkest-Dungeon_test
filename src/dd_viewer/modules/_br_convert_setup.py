"""Composition for the Black Reliquary conversion: gives the panel its service (frontend cannot import backend)."""
from dd_viewer.backend.services.modding.br_convert import BrConvertService
from dd_viewer.frontend.app.br_convert_panel import BrConvertPanel
from dd_viewer.modules import app_context


def create_service():
    """Used by the screen and the local API, so both show the same plan."""
    from dd_viewer.bootstrap import _export_guard
    context = app_context()
    return BrConvertService(context.app_root, _export_guard(context.protected_roots, context.app_root))


def create_panel(shell, bridge):
    return BrConvertPanel(shell, create_service())
