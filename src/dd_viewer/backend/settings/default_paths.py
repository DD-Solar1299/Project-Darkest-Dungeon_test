"""Default folders that were registered on their own once. One the user removed afterwards is not registered again.

App data only. An unreadable file counts as empty: the defaults are then simply registered again.
"""
from pathlib import Path

from dd_viewer.backend.settings.ui_layout_storage import _check_root, read_json, write_json_atomic

FILE_NAME = "default_paths.json"
MAX_PATHS = 5000
MAX_BYTES = 8 * 1024 * 1024


class DefaultPathStorage:
    """``root`` None: remembered for this run only."""

    def __init__(self, root=None):
        self.root = _check_root(root) if root is not None else None
        self._paths = self._read() if self.root is not None else frozenset()

    def _read(self):
        try:
            data = read_json(self.root / FILE_NAME, max_bytes=MAX_BYTES)
            return frozenset(p for p in (data or {}).get("registered", ()) if isinstance(p, str))
        except (OSError, ValueError, AttributeError, TypeError):
            return frozenset()

    def load(self):
        return {Path(p) for p in self._paths}

    def add(self, paths):
        new = self._paths | {str(p) for p in paths}
        if new == self._paths:
            return
        self._paths = frozenset(sorted(new)[:MAX_PATHS])
        if self.root is not None:
            write_json_atomic(self.root, self.root / FILE_NAME, {"registered": sorted(self._paths)}, max_bytes=MAX_BYTES)
