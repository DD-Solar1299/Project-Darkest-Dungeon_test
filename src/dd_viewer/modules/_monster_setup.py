"""Composition for the monster screens: gives the panel its mod-making service (frontend cannot import backend)."""
from pathlib import Path

import dd_viewer
from dd_viewer.backend.services.modding.monster_template import MonsterTemplateService
from dd_viewer.frontend.app.monster_panel import MonsterPanel
from dd_viewer.modules import app_context


def create_panel(shell, bridge):
    context = app_context()
    own = [Path(dd_viewer.__file__).absolute().parent, *context.protected_roots]
    if context.app_root:
        own.append(Path(context.app_root))
    return MonsterPanel(shell, bridge, MonsterTemplateService(own))
