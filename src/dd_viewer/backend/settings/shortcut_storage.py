"""Shortcut list and pins in one small app-data file (same atomic JSON as the UI layout)."""
import os

from dd_viewer.backend.settings.ui_layout_storage import _check_root, read_json, write_json_atomic
from dd_viewer.shared.models.shortcuts import ShortcutSet

FILE_NAME = "shortcuts.json"
UNREADABLE_NAME = "shortcuts.unreadable.json"


class FileShortcutStorage:
    def __init__(self, root):
        self.root = _check_root(root)
        self.path = self.root / FILE_NAME
        self.load_failed = False
        self._value = ShortcutSet()
        try:
            data = read_json(self.path)
            if data is not None:
                self._value = ShortcutSet.from_json(data)
        except (OSError, ValueError, TypeError, KeyError):
            self.load_failed = True

    def load(self):
        return self._value

    def save(self, value):
        if not isinstance(value, ShortcutSet):
            raise TypeError("ShortcutSet required")
        if self.load_failed and self.path.exists():
            # Keep the unreadable file: it may hold shortcuts the user wants back.
            os.replace(self.path, self.root / UNREADABLE_NAME)
        write_json_atomic(self.root, self.path, value.to_json())
        self.load_failed = False
        self._value = value
