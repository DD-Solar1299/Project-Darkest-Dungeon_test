"""Home extension service (V3-NAV-017~022): registrations and target checks. Never opens or runs anything."""
import json
import os
from pathlib import Path
import stat
import sys

from dd_viewer.backend.settings.extension_storage import FileExtensionStorage, SessionExtensionStorage
from dd_viewer.backend.settings.ui_layout_storage import read_json
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.extensions import (AddonError, EXTERNAL, GUIDE, INTERNAL, KINDS, LINK, ExtensionSet,
                                                check_url, look_addon, parse_addon, request_addon)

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
        if kind == EXTERNAL and sys.platform == "darwin" and suffix == ".app" and path.is_dir():
            return None              # a macOS program is a folder; the system opens it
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
            addon = parse_addon(read_json(Path(target)))
            self._check_commands(addon.requests)
            return addon
        except AddonError:
            raise
        except (OSError, ValueError, RecursionError):
            raise AddonError("addon_format") from None

    @staticmethod
    def _check_commands(requests):
        """Only commands that the local API offers, so a request never names something that does not exist."""
        if any(r.commands for r in requests):
            from dd_viewer.api.methods import METHODS
            if not all(c in METHODS for r in requests for c in r.commands):
                raise AddonError("addon_command")

    @staticmethod
    def request_text(request, answers, words):
        """What the user copies to the AI: the filled request, the tools to use and who saves."""
        from dd_viewer.api.mcp_adapter import tool_name
        tools = ", ".join(map(tool_name, request.commands))
        parts = [request.filled(answers), words("alpha.extensions.request.tools") + " " + tools if tools else "",
                 words("alpha.extensions.request.rule")]
        return "\n\n".join(p for p in parts if p)

    @staticmethod
    def needs_extended(request):
        """Whether a command works only with extended access (Settings > CFG-09)."""
        from dd_viewer.api.methods import METHODS
        return any(METHODS[c].tier == 2 for c in request.commands if c in METHODS)

    def visible(self, text):
        """kind -> ((item, name, target, note), ...) for Home: kind on, item shown, target valid."""
        value = self.get()
        out = {}
        for kind in KINDS:
            if kind not in value.enabled:
                continue
            rows = tuple((i, *self.resolve(i, text)) for i in value.of(kind) if i.shown)
            rows = tuple(r for r in rows if self.check(kind, r[2]) is None and not self._look_only(kind, r[2]))
            if rows:
                out[kind] = rows
        return out


    def _look_only(self, kind, target):
        """An add-on that only changes the look has nothing to press on Home."""
        if kind != INTERNAL:
            return False
        addon = self.addon(target)
        return addon.look is not None and not addon.buttons and not addon.requests

    def looks(self, value=None):
        """((item_id, AddonLook), ...) of the add-ons that are on, shown and valid, in list order."""
        value = self.get() if value is None else value
        out = []
        for item in value.of(INTERNAL) if INTERNAL in value.enabled else ():
            if item.shown and self.check(INTERNAL, item.target) is None:
                look = self.addon(item.target).look
                if look is not None:
                    out.append((item.item_id, look))
        return tuple(out)

    def save_look(self, folder, name, look):
        """{"path", "refused"}: a new add-on file with a look made in the program."""
        return self._save_addon(folder, name, "look_", lambda addon_id: look_addon(addon_id, name, look))

    def save_request(self, folder, name, request):
        """{"path", "refused"}: a new add-on file with an AI request made in the program."""
        return self._save_addon(folder, name, "ask_", lambda addon_id: request_addon(addon_id, name, request))

    def _save_addon(self, folder, name, prefix, made):
        from uuid import uuid4
        from dd_viewer.backend.settings.new_file import refused_folder, write_new
        from dd_viewer.bootstrap import _export_guard
        from dd_viewer.modules import app_context
        context = app_context()
        data = made(prefix + uuid4().hex[:12])
        self._check_commands(parse_addon(data).requests)
        refused = refused_folder(folder, guard=_export_guard(context.protected_roots, context.app_root))
        if refused:
            return {"path": None, "refused": refused}
        text = json.dumps(data, ensure_ascii=False, indent=1)
        return {"path": str(write_new(folder, name, ".json", text.encode("utf-8"))), "refused": None}


def create(app_root=None):
    return ExtensionService(FileExtensionStorage(app_root) if app_root is not None else None)
