"""How each saved mod was made and when it was exported: ``<app data>/work_history.json``.

The saved copy itself does not say whether it was exported or merged, so the screens that do it leave
a note here. The note is extra information: failing to write it never fails the save or the export.
"""
from datetime import datetime, timezone
from threading import Lock
from uuid import UUID

from dd_viewer.backend.settings.ui_layout_storage import read_json, write_json_atomic
from dd_viewer.shared.models.home_overview import CREATED, MERGED

FILE_NAME = "work_history.json"
MAX_WORKS = 300          # oldest notes are dropped first; the app keeps far fewer saved copies
_LOCK = Lock()           # the reading worker and the builder threads both write


def _root(saves):
    folder = getattr(saves, "folder", None)
    return folder.parent if folder is not None else None


def _time(value):
    return value if isinstance(value, str) and datetime.fromisoformat(value).tzinfo is not None else None


def read(saves):
    """{workspace id: {"kind", "first_export", "last_export"}}; {} when there is no readable file."""
    root = _root(saves)
    if root is None:
        return {}
    try:
        data = read_json(root / FILE_NAME)
        if data is None or data.get("schema_version") != 1:
            return {}
        return {UUID(key): {"kind": row.get("kind") if row.get("kind") in (MERGED, CREATED) else None,
                            "first_export": _time(row.get("first_export")), "last_export": _time(row.get("last_export"))}
                for key, row in data["works"].items()}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


def _note(saves, workspace_id, change):
    root = _root(saves)
    if root is None:
        return False
    with _LOCK:
        works = read(saves)
        row = works.pop(workspace_id, {"kind": None, "first_export": None, "last_export": None})
        works[workspace_id] = change(row)
        rows = [{"id": str(key), **value} for key, value in works.items()][-MAX_WORKS:]
        try:
            write_json_atomic(root, root / FILE_NAME, {"schema_version": 1, "works": {r.pop("id"): r for r in rows}})
        except (OSError, ValueError):
            return False
    return True


def note_kind(saves, workspace_id, kind):
    return _note(saves, workspace_id, lambda row: {**row, "kind": kind})


def note_export(saves, workspace_id):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return _note(saves, workspace_id, lambda row: {**row, "first_export": row["first_export"] or now, "last_export": now})
