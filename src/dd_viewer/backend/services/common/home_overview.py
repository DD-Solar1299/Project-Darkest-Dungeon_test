"""Main page: the user's own mods, read from the saved copies in the app data folder. Read only.

A saved copy can be large, so its short summary is kept until the file changes. Call it off the UI thread.
"""
from datetime import datetime, timezone
import re

from dd_viewer.backend.settings.work_history import read
from dd_viewer.backend.settings.workspace_save_storage import title_of
from dd_viewer.shared.models.home_overview import CREATED, EDITED, WorkItem, WorkOverview

_EXPORT = re.compile(r"(\d{8}-\d{6})_([0-9a-f]{8})")


class HomeOverviewService:
    def __init__(self, saves):
        self.saves = saves
        self._known = {}         # file name -> (stamp, summary)

    def _summaries(self):
        folder = getattr(self.saves, "folder", None)
        if folder is None:       # memory only: nothing to keep between calls
            return [self._summary(p) for p in self.saves.list()], 0
        found, bad, known = [], 0, {}
        for path in sorted(folder.glob("*.json")) if folder.is_dir() else ():
            try:
                info = path.stat()
                stamp = (info.st_mtime_ns, info.st_size)
                old = self._known.get(path.name)
                known[path.name] = old if old is not None and old[0] == stamp else (stamp, self._summary(self.saves._read(path)))
                found.append(known[path.name][1])
            except (OSError, ValueError, TypeError, KeyError):
                bad += 1
        self._known = known
        return found, bad

    @staticmethod
    def _summary(project):
        return project.workspace_id, title_of(project), any(f.origin for f in project.files), project.saved_at

    def _old_exports(self):
        """Exports made before the history file existed: the folder name holds the time and the start of the id."""
        folder = getattr(self.saves, "folder", None)
        found = {}
        exports = folder.parent / "exports" if folder is not None else None
        if exports is None or not exports.is_dir():
            return found
        for child in exports.iterdir():
            match = _EXPORT.fullmatch(child.name)
            if match is None:
                continue
            try:
                when = datetime.strptime(match[1], "%Y%m%d-%H%M%S").replace(tzinfo=timezone.utc).isoformat(timespec="seconds")
            except ValueError:
                continue
            found[match[2]] = max(when, found.get(match[2], ""))
        return found

    def works(self):
        summaries, bad = self._summaries()
        history = read(self.saves)
        try:
            old = self._old_exports()
        except OSError:
            old = {}
        items = []
        for key, title, copied, saved_at in summaries:
            row = history.get(key, {})
            kind = row.get("kind") or (EDITED if copied else CREATED)
            items.append(WorkItem(key, title, kind, saved_at, row.get("last_export") or old.get(str(key)[:8])))
        return WorkOverview(tuple(sorted(items, key=lambda i: i.saved_at, reverse=True)), bad)


def create(app_root):
    from dd_viewer.bootstrap import _workspace_saves
    return HomeOverviewService(_workspace_saves(app_root))
