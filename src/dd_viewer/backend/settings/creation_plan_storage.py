"""Saved creation plans, AI requests and own tools: app data ``creation/<kind>/<id>/<revision>.json`` only.

Each save adds a revision; an earlier one is never changed or removed, so an older state can be
opened again. A file that cannot be read is reported and left as it is.
"""
from datetime import datetime, timezone
import json
import re

from dd_viewer.backend.services.creation.plans import PlanError, normal
from dd_viewer.backend.settings.ui_layout_storage import _check_root, write_json_atomic

MAX_BYTES = 16 * 1024 * 1024
_FILE = re.compile(r"(\d{6})\.json")


class PlanChanged(ValueError):
    """Someone saved a newer revision of the same plan in the meantime."""


class CreationPlanStorage:
    """``app_root`` None keeps the records in memory for this session. ``check`` returns a record with
    every field checked, or raises PlanError."""

    def __init__(self, app_root=None, folder="plans", check=normal):
        self.check = check
        self.root = None if app_root is None else _check_root(app_root) / "creation" / folder
        self.memory = {}

    @property
    def persistent(self):
        return self.root is not None

    def _revisions(self, plan_id):
        if self.root is None:
            return sorted(self.memory.get(plan_id, {}))
        folder = self.root / plan_id
        if not folder.is_dir() or folder.is_symlink():
            return []
        return sorted(int(m[1]) for p in folder.iterdir() if (m := _FILE.fullmatch(p.name)))

    def revisions(self, plan_id):
        """Newest first."""
        return tuple(reversed(self._revisions(str(plan_id))))

    def get(self, plan_id, revision=None):
        """The plan, or None when it is missing or unreadable."""
        plan_id = str(plan_id)
        found = self._revisions(plan_id)
        revision = revision if revision is not None else found[-1] if found else None
        if revision not in found:
            return None
        if self.root is None:
            return self.check(json.loads(self.memory[plan_id][revision]))
        path = self.root / plan_id / f"{revision:06d}.json"
        try:
            if path.is_symlink() or path.stat().st_size > MAX_BYTES:
                return None
            plan = self.check(json.loads(path.read_text(encoding="utf-8")))
            return plan if plan["id"] == plan_id and plan["revision"] == revision else None
        except (OSError, ValueError, RecursionError):
            return None

    def list(self):
        """(plans newest first, IDs whose latest revision cannot be read)."""
        ids = list(self.memory) if self.root is None else \
            [p.name for p in self.root.iterdir() if p.is_dir() and not p.is_symlink()] if self.root.is_dir() else []
        plans = {i: self.get(i) for i in ids if self._revisions(i)}
        return (tuple(sorted((p for p in plans.values() if p), key=lambda p: p["saved_at"], reverse=True)),
                tuple(sorted(i for i, p in plans.items() if p is None)))

    def save(self, plan):
        """Adds the next revision and returns the saved plan. The plan must build on the latest one."""
        plan = self.check(plan)
        found = self._revisions(plan["id"])
        latest = found[-1] if found else 0
        if plan["revision"] != latest:
            raise PlanChanged(str(latest))
        if latest >= 999_999:
            raise PlanError("revisions")
        saved = {**plan, "revision": latest + 1, "saved_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds")}
        if self.root is None:
            self.memory.setdefault(plan["id"], {})[latest + 1] = json.dumps(saved, ensure_ascii=False)
        else:
            folder = _check_root(self.root / plan["id"])
            write_json_atomic(folder, folder / f"{latest + 1:06d}.json", saved, max_bytes=MAX_BYTES)
        return saved
