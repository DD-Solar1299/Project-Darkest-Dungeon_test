"""Home extension service (V3-NAV-017~022): registrations and target checks. Never opens or runs anything."""
import os
from pathlib import Path
import stat
import sys

from dd_viewer.backend.settings.extension_storage import FileExtensionStorage, SessionExtensionStorage
from dd_viewer.backend.settings.ui_layout_storage import read_json
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.extensions import (AddonError, EXTERNAL, GUIDE, INTERNAL, KINDS, LINK, ExtensionSet,
                                                check_url, parse_addon)

# Documents only: the system's default app opens these, so nothing executable is accepted.
GUIDE_SUFFIXES = frozenset({".pdf", ".txt", ".md", ".html", ".htm", ".docx", ".xlsx", ".pptx", ".odt", ".rtf",
                            ".hwp", ".hwpx", ".epub", ".png", ".jpg", ".jpeg"})


def is_url(text):
    return "://" in text


class ExtensionService:
    def __init__(self, storage=None):
        self._storage = storage if storage is not None else SessionExtensionStorage()

    def get(self):
        return self._storage.load()

    def save(self, value):
        if not isinstance(value, ExtensionSet):
            raise TypeError("ExtensionSet required")
        try:
            self._storage.save(value)
        except (OSError, ValueError):
            return Result(ResultStatus.ERROR, errors=(ErrorInfo(ErrorCode.CONFLICT, ErrorCategory.IDENTITY,
                                                                Severity.ERROR, "alpha.extensions.not_saved"),))
        return Result(ResultStatus.OK, value)

    def resolve(self, item, text):
        """(name, target, note): user value first, then the default of the current UI language."""
        if not item.preset:
            return item.name, item.target, item.note
        key = "alpha.extensions.preset." + item.item_id
        return item.name or text(key + ".name"), item.target or text(key + ".url"), (text(key + ".note") if item.note is None else item.note)

    def check(self, kind, target):
        """None when the target may be offered, else a reason key. Local look only, no network."""
        if kind == LINK or (kind == GUIDE and is_url(target)):
            return check_url(target)
        # Network paths are refused before any file access: just looking would contact that server.
        if target.startswith(("\\\\", "//")):
            return "network_path"
        path = Path(target)
        if not path.is_absolute():
            return "bad_path"
        suffix = path.suffix.lower()
        if kind == GUIDE and suffix not in GUIDE_SUFFIXES:
            return "bad_document"
        if kind == EXTERNAL and sys.platform == "win32" and suffix != ".exe":
            return "bad_program"
        if kind == INTERNAL and suffix != ".json":
            return "addon_format"
        try:
            if not stat.S_ISREG(path.stat().st_mode):
                return "missing"
        except (OSError, ValueError):
            return "missing"
        if kind == EXTERNAL and not os.access(path, os.X_OK):
            return "bad_program"
        if kind == INTERNAL:
            try:
                self.addon(target)
            except AddonError as error:
                return error.reason
        return None

    def addon(self, target):
        try:
            return parse_addon(read_json(Path(target)))
        except AddonError:
            raise
        except (OSError, ValueError, RecursionError):
            raise AddonError("addon_format") from None

    def visible(self, text):
        """kind -> ((item, name, target, note), ...) for Home: kind on, item shown, target valid."""
        value = self.get()
        out = {}
        for kind in KINDS:
            if kind not in value.enabled:
                continue
            rows = tuple((i, *self.resolve(i, text)) for i in value.of(kind) if i.shown)
            rows = tuple(r for r in rows if self.check(kind, r[2]) is None)
            if rows:
                out[kind] = rows
        return out


def create(app_root=None):
    return ExtensionService(FileExtensionStorage(app_root) if app_root is not None else None)
