"""Composition for DLL Edit: gives the panel its service (frontend cannot import backend)."""
from dd_viewer.backend.services.modding.dll_edit import DllEditService
from dd_viewer.frontend.app.dll_edit_panel import DllEditPanel
from dd_viewer.modules import app_context


def create_service():
    """Used by the screen and the local API, so both show the same plan."""
    from dd_viewer.bootstrap import _export_guard
    context = app_context()
    return DllEditService(context.app_root, _export_guard(context.protected_roots, context.app_root))


def create_panel(shell, bridge):
    return DllEditPanel(shell, create_service())
