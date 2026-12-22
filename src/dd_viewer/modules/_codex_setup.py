"""Composition for Codex Settings: gives the panel its mod-making service (frontend cannot import backend)."""
from pathlib import Path
import dd_viewer
from dd_viewer.backend.services.modding.codex_template import CodexTemplateService
from dd_viewer.backend.settings.codex_draft_storage import CodexDraftStorage
from dd_viewer.frontend.app.codex_settings_panel import CodexSettingsPanel
from dd_viewer.modules import app_context


def create_panel(shell, bridge):
    context = app_context()
    own = [Path(dd_viewer.__file__).absolute().parent, *context.protected_roots]
    if context.app_root:
        own.append(Path(context.app_root))
    return CodexSettingsPanel(shell, bridge, CodexTemplateService(own), CodexDraftStorage(context.app_root))
