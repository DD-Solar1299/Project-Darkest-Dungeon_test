"""UI layout persistence (SCN-HOME / SCN-QUICK). App data only, never a source or Save.

Session storage keeps the layout in memory. File storage writes one small JSON file inside the
dedicated application directory with an atomic replace; an unreadable or invalid file falls back
to defaults and is left untouched until the next successful save.
"""
import json
import os
from pathlib import Path
import stat
import tempfile

from dd_viewer.shared.models.ui_layout import UiLayout

MAX_BYTES = 64 * 1024
FILE_NAME = "ui_layout.json"


class SessionUiLayoutStorage:
    persistent = False

    def __init__(self, initial=None):
        self._layout = initial if isinstance(initial, UiLayout) else UiLayout()

    def load(self):
        return self._layout

    def save(self, layout):
        if not isinstance(layout, UiLayout):
            raise TypeError("UiLayout required")
        self._layout = layout


class FileUiLayoutStorage(SessionUiLayoutStorage):
    persistent = True

    def __init__(self, root):
        self.root = Path(root).absolute()
        for part in (self.root, *self.root.parents):
            if part.exists():
                st = part.lstat()
                if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
                    raise OSError("Application settings path must not contain links")
        self.path = self.root / FILE_NAME
        self.load_failed = False
        super().__init__(self._read())

    def _read(self):
        try:
            if not self.path.exists():
                return UiLayout()
            if self.path.is_symlink() or self.path.stat().st_size > MAX_BYTES:
                raise ValueError("ui layout file")
            return UiLayout.from_json(json.loads(self.path.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError, KeyError):
            self.load_failed = True
            return UiLayout()

    def save(self, layout):
        if not isinstance(layout, UiLayout):
            raise TypeError("UiLayout required")
        data = json.dumps(layout.to_json(), ensure_ascii=False, sort_keys=True).encode("utf-8")
        if len(data) > MAX_BYTES:
            raise ValueError("ui layout too large")
        self.root.mkdir(parents=True, exist_ok=True)
        fd, temp = tempfile.mkstemp(prefix=".ui_layout.", suffix=".tmp", dir=self.root)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, self.path)
        except BaseException:
            try:
                os.unlink(temp)
            except OSError:
                pass
            raise
        self._layout = layout
