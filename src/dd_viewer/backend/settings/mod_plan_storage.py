"""Mod plan persistence: app data ``mod_plans.json`` only, never the game, mods or a Save."""
import json
from dd_viewer.shared.models.mod_manager import ModPlans
from dd_viewer.backend.settings.ui_layout_storage import _check_root, write_json_atomic

FILE_NAME = "mod_plans.json"
MAX_BYTES = 4 * 1024 * 1024


class SessionModPlanStorage:
    persistent = False

    def __init__(self, initial=None):
        self._plans = initial if isinstance(initial, ModPlans) else ModPlans()

    def load(self):
        return self._plans

    def save(self, plans):
        if not isinstance(plans, ModPlans):
            raise TypeError("ModPlans required")
        self._plans = plans


class FileModPlanStorage(SessionModPlanStorage):
    persistent = True

    def __init__(self, root):
        self.root = _check_root(root)
        self.path = self.root / FILE_NAME
        self.load_failed = False
        initial = ModPlans()
        try:
            if self.path.exists():
                if self.path.is_symlink() or self.path.stat().st_size > MAX_BYTES:
                    raise ValueError("app json file")
                initial = ModPlans.from_json(json.loads(self.path.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError, KeyError):
            self.load_failed = True
        super().__init__(initial)

    def save(self, plans):
        if not isinstance(plans, ModPlans):
            raise TypeError("ModPlans required")
        write_json_atomic(self.root, self.path, plans.to_json(), max_bytes=MAX_BYTES)
        self._plans = plans
