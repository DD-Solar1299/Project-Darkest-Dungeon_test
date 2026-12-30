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


def _check_root(root):
    root = Path(root).absolute()
    for part in (root, *root.parents):
        if part.exists():
            st = part.lstat()
            if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
                raise OSError("Application settings path must not contain links")
    return root


def read_json(path, *, max_bytes=None):
    """Small app-owned JSON file, or None when absent. Raises on anything unexpected."""
    if not path.exists():
        return None
    if path.is_symlink() or path.stat().st_size > (max_bytes or MAX_BYTES):
        raise ValueError("app json file")
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_atomic(root, path, value, *, max_bytes=MAX_BYTES):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
    if len(data) > max_bytes:
        raise ValueError("app json too large")
    root.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix="." + path.stem + ".", suffix=".tmp", dir=root)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    except BaseException:
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise


class FileUiLayoutStorage(SessionUiLayoutStorage):
    persistent = True

    def __init__(self, root):
        self.root = _check_root(root)
        self.path = self.root / FILE_NAME
        self.load_failed = False
        super().__init__(self._read())

    def _read(self):
        try:
            data = read_json(self.path)
            return UiLayout() if data is None else UiLayout.from_json(data)
        except (OSError, ValueError, TypeError, KeyError):
            self.load_failed = True
            return UiLayout()

    def save(self, layout):
        if not isinstance(layout, UiLayout):
            raise TypeError("UiLayout required")
        write_json_atomic(self.root, self.path, layout.to_json())
        self._layout = layout
