"""Composition for the monster screens: gives the panel its mod-making service (frontend cannot import backend)."""
import os
from pathlib import Path
import sys

import dd_viewer
from dd_viewer.backend.services.modding.monster_template import MonsterTemplateService
from dd_viewer.frontend.app.monster_panel import MonsterPanel


def create_panel(shell, bridge):
    protected = [Path(dd_viewer.__file__).absolute().parent, Path(sys.prefix).absolute()]
    local = os.environ.get("LOCALAPPDATA")
    if local and Path(local).is_absolute():
        protected.append(Path(local) / "DDViewer")
    if getattr(shell, "app_data_root", None):
        protected.append(Path(shell.app_data_root))
    return MonsterPanel(shell, bridge, MonsterTemplateService(protected))
