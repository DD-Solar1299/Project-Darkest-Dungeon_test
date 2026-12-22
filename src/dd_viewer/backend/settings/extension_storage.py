"""Home extension registrations in one small app-data file (same atomic JSON as the UI layout)."""
import os

from dd_viewer.backend.settings.ui_layout_storage import _check_root, read_json, write_json_atomic
from dd_viewer.shared.models.extensions import ExtensionSet

FILE_NAME = "extensions.json"


class SessionExtensionStorage:
    def __init__(self):
        self._value = ExtensionSet()

    def load(self):
        return self._value

    def save(self, value):
        self._value = value


class FileExtensionStorage(SessionExtensionStorage):
    def __init__(self, root):
        super().__init__()
        self.root = _check_root(root)
        self.path = self.root / FILE_NAME
        self.load_failed = False
        try:
            data = read_json(self.path)
            if data is not None:
                self._value = ExtensionSet.from_json(data)
        except (OSError, ValueError, TypeError, KeyError):
            self.load_failed = True

    def save(self, value):
        if self.load_failed and self.path.exists():
            # Keep the unreadable file: it may hold registrations the user wants back.
            os.replace(self.path, self.root / "extensions.unreadable.json")
        write_json_atomic(self.root, self.path, value.to_json())
        self.load_failed = False
        self._value = value
