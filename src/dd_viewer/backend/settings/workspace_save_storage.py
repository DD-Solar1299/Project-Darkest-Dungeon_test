"""Workspace copy persistence in the application data folder only (never game/mod/Save folders).

One JSON file per copy: ``<root>/workspaces/<workspace_id>.json``. It holds the copied bytes,
their exact origin and SHA-256 digests. Writes go to a temporary file in the same folder and are
moved into place with an atomic replace, so a crash leaves either the old or the new save.
A file that fails any check is reported and skipped, never repaired or deleted implicitly.
"""
import base64
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from time import sleep
from uuid import UUID
from xml.sax.saxutils import unescape

from dd_viewer.backend.settings.ui_layout_storage import _check_root
from dd_viewer.backend.workspace.durable_metadata import _origin, _read_origin
from dd_viewer.shared.models.workspace import WorkspaceFile

SCHEMA = 1
FOLDER = "workspaces"
MAX_FILE_BYTES = 96 * 1024 * 1024
MAX_SAVES = 64
REPLACE_TRIES = 20
REPLACE_WAIT = .05


class SavedProject:
    __slots__ = ("workspace_id", "generation", "saved_at", "files")

    def __init__(self, workspace_id, generation, saved_at, files):
        self.workspace_id, self.generation, self.saved_at, self.files = workspace_id, generation, saved_at, tuple(files)


_TITLE = re.compile(r"(<Title>\s*)(<!\[CDATA\[)?(.*?)(\]\]>)?(\s*</Title>)", re.S | re.I)


def title_of(project):
    """Mod name written in the copy's project.xml, or ""."""
    for f in project.files:
        if f.path.casefold() == "project.xml":
            found = _TITLE.search(f.content.decode("utf-8-sig", errors="replace"))
            if found:
                return found[3].strip() if found[2] else unescape(found[3].strip())
    return ""


def encode(project):
    files = [[str(f.file_id), f.path, base64.b64encode(f.content).decode("ascii"),
              _origin(f.origin), f.fingerprint.digest] for f in project.files]
    body = {"schema": SCHEMA, "workspace_id": str(project.workspace_id), "generation": project.generation,
            "saved_at": project.saved_at, "files": files}
    digest = sha256(json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return json.dumps({**body, "sha256": digest}, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def decode(raw):
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("unsupported workspace save schema")
    digest = data.pop("sha256", None)
    if digest != sha256(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest():
        raise ValueError("workspace save digest mismatch")
    files = []
    for file_id, path, content, origin, fingerprint in data["files"]:
        f = WorkspaceFile(UUID(file_id), path, base64.b64decode(content, validate=True), _read_origin(origin))
        if f.fingerprint.digest != fingerprint:
            raise ValueError("workspace file digest mismatch")
        files.append(f)
    generation = data["generation"]
    if type(generation) is not int or generation < 0 or not isinstance(data["saved_at"], str):
        raise ValueError("workspace save header")
    return SavedProject(UUID(data["workspace_id"]), generation, data["saved_at"], files)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _patient(action, *busy):
    """Windows refuses to replace a file that is being read, and to read one that is being replaced.
    Both pass quickly, so wait up to a second."""
    for left in reversed(range(REPLACE_TRIES)):
        try:
            return action()
        except busy:
            if not left:
                raise
            sleep(REPLACE_WAIT)


def _replace(temp, path):
    """Atomic replace."""
    return _patient(lambda: os.replace(temp, path), PermissionError)


class SessionWorkspaceSaveStorage:
    """In-memory fallback when no app data folder is available (tests, failed root)."""
    persistent = False

    def __init__(self):
        self._items = {}
        self.load_errors = 0

    def list(self):
        return tuple(sorted(self._items.values(), key=lambda p: p.saved_at, reverse=True))

    def get(self, workspace_id):
        return self._items.get(workspace_id)

    def save(self, project):
        if project.workspace_id not in self._items and len(self._items) >= MAX_SAVES:
            raise ValueError("saved workspace limit")
        decode(encode(project))  # same checks as the file storage
        self._items[project.workspace_id] = project

    def delete(self, workspace_id):
        if self._items.pop(workspace_id, None) is None:
            raise ValueError("no saved workspace")


class FileWorkspaceSaveStorage(SessionWorkspaceSaveStorage):
    persistent = True

    def __init__(self, root):
        super().__init__()
        self.folder = _check_root(Path(root)) / FOLDER

    def _path(self, workspace_id):
        if not isinstance(workspace_id, UUID):
            raise TypeError("workspace id required")
        return self.folder / f"{workspace_id}.json"

    @staticmethod
    def _raw(path):
        info = path.lstat()             # not is_file(): it answers False while the file is being replaced
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_FILE_BYTES:
            raise ValueError("workspace save file")
        return path.read_bytes()

    def _read(self, path):
        project = decode(_patient(lambda: self._raw(path), PermissionError, FileNotFoundError))
        if path.name != f"{project.workspace_id}.json":
            raise ValueError("workspace save name")
        return project

    def list(self):
        self.load_errors = 0
        found = []
        if not self.folder.is_dir():
            return ()
        for path in sorted(self.folder.glob("*.json")):
            try:
                found.append(self._read(path))
            except (OSError, ValueError, TypeError, KeyError, UnicodeError):
                self.load_errors += 1
        return tuple(sorted(found, key=lambda p: p.saved_at, reverse=True))

    def get(self, workspace_id):
        path = self._path(workspace_id)
        return self._read(path) if path.exists() else None

    def save(self, project):
        path = self._path(project.workspace_id)
        if not path.exists() and len(list(self.folder.glob("*.json")) if self.folder.is_dir() else ()) >= MAX_SAVES:
            raise ValueError("saved workspace limit")
        raw = encode(project)
        if len(raw) > MAX_FILE_BYTES:
            raise ValueError("workspace save too large")
        decode(raw)
        self.folder.mkdir(parents=True, exist_ok=True)
        fd, temp = tempfile.mkstemp(prefix=".ws.", suffix=".tmp", dir=self.folder)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
            _replace(temp, path)
        except BaseException:
            try:
                os.unlink(temp)
            except OSError:
                pass
            raise

    def delete(self, workspace_id):
        path = self._path(workspace_id)
        if not path.is_file() or path.is_symlink():
            raise ValueError("no saved workspace")
        path.unlink()
