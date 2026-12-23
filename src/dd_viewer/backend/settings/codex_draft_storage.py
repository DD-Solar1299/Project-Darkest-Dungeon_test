"""Saved Codex Settings work: app data ``codex_drafts.json`` only, never the game, mods or a Save.

One file holds every saved set. A file that cannot be read is kept under another name before the
next save, so nothing the user wrote is lost by saving again.
"""
from dataclasses import replace
from datetime import datetime, timezone
import json
import os
from dd_viewer.backend.settings.ui_layout_storage import _check_root, write_json_atomic
from dd_viewer.shared.models.codex_draft import DraftProject

FILE_NAME = "codex_drafts.json"
SCHEMA = 1
MAX_BYTES = 32 * 1024 * 1024
MAX_PROJECTS, MAX_NAME = 200, 80


class CodexDraftStorage:
    """``app_root`` None keeps the sets in memory for this session."""

    def __init__(self, app_root=None):
        self.root = None if app_root is None else _check_root(app_root)
        self.path = None if self.root is None else self.root / FILE_NAME
        self.load_failed = False
        self._projects = self._read()

    @property
    def persistent(self):
        return self.root is not None

    def _read(self):
        try:
            if self.path is None or not self.path.exists():
                return {}
            if self.path.is_symlink() or self.path.stat().st_size > MAX_BYTES:
                raise ValueError("app json file")
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data["schema"] != SCHEMA:
                raise ValueError("saved schema")
            return {p.name: p for p in map(DraftProject.from_json, data["projects"])}
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            self.load_failed = True
            return {}

    def list(self):
        """Newest first."""
        return tuple(sorted(self._projects.values(), key=lambda p: p.saved_at, reverse=True))

    def save(self, project):
        """Same name = that set is replaced."""
        name = " ".join(project.name.split())
        if not name or len(name) > MAX_NAME:
            raise ValueError("name")
        if name not in self._projects and len(self._projects) >= MAX_PROJECTS:
            raise ValueError("limit")
        saved = replace(project, name=name, saved_at=datetime.now(timezone.utc).isoformat(timespec="milliseconds"))
        self._write({**self._projects, name: saved})
        return saved

    def delete(self, name):
        self._write({k: v for k, v in self._projects.items() if k != name})

    def _write(self, projects):
        if self.path is not None:
            if self.load_failed and self.path.exists():
                os.replace(self.path, self.path.with_name(f"codex_drafts.unreadable-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%f}.json"))
            write_json_atomic(self.root, self.path, {"schema": SCHEMA, "projects": [p.to_json() for p in projects.values()]}, max_bytes=MAX_BYTES)
            self.load_failed = False
        self._projects = projects
