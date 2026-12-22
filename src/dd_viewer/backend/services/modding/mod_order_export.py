"""Write a mod plan as files the game and the official mod manager read (MOD-005 output).

Nothing is applied here. Both files go into a new folder below a folder the user picked; game,
Steam, mod and Save folders are refused. Formats, checked against DD1 Mod Manager 0.9.22:

- ``launch_options.json``: read by the game itself through ``-mod_profile <file>``. The official
  manager writes the same file for every launch and never imports one.
- ``mod_manager_profile.json``: a profile (version 3) for the manager's own profile import.

Both lists are top first, like ``applied_ugcs_1_0`` in a Save.
"""
from datetime import datetime
import json
from pathlib import Path
import re
from uuid import UUID, uuid5

from dd_viewer.backend.settings.workspace_export import refuse_reason
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.mod_manager import ModOrderExport, OrderRow

LAUNCH_FILE = "launch_options.json"
PROFILE_FILE = "mod_manager_profile.json"
GUIDE_FILE = "README.txt"
STEAM, LOCAL = "Steam", "mod_local_source"
# Identity rules of the official manager; its import refuses a local mod with any other id.
_STEAM_IDS = UUID("da27297e-bfa8-401a-b65e-6009a0935c3a")
_LOCAL_IDS = UUID("4b72e757-155d-4fab-959a-0a6ee5bd0c16")
_NAME_LIMIT = 64


def plan(entries, mods):
    """(rows, skipped) for the enabled entries, top first. ``skipped``: (label, reason)."""
    by_id = {m.source_id: m for m in mods}
    rows, skipped, seen = [], [], set()
    for entry in entries:
        if not entry.enabled:
            continue
        mod = by_id.get(entry.source_id)
        if mod is None or not mod.ready:
            skipped.append((entry.label, "missing"))
            continue
        if mod.source_type is SourceType.STEAM_MOD:
            number = next((v for v in (mod.folder, mod.published_id) if v and re.fullmatch(r"[1-9][0-9]*", v)), None)
            if number is None:
                skipped.append((entry.label, "no_number"))
                continue
            row = OrderRow(number, STEAM, entry.label)
        elif not mod.game_name:
            skipped.append((entry.label, "no_title"))
            continue
        else:
            row = OrderRow(mod.game_name, LOCAL, entry.label)
        if (row.source, row.name) in seen:
            # The game finds a local mod by its title only, so a second one cannot be named.
            skipped.append((entry.label, "same_title"))
            continue
        seen.add((row.source, row.name))
        rows.append(row)
    return tuple(rows), tuple(skipped)


def launch_options(rows):
    return {"version": 1, "mods": [{"name": r.name, "source": r.source} for r in rows]}


def manager_profile(name, rows):
    mods = []
    for r in rows:
        if r.source == STEAM:
            mods.append({"mod_guid": str(uuid5(_STEAM_IDS, r.name)), "provider_id": "steam", "external_id": r.name,
                "name": r.label, "version": "", "enabled": True})
        else:
            mods.append({"mod_guid": str(uuid5(_LOCAL_IDS, "saved-local-title:" + r.name)), "provider_id": "",
                "external_id": "", "name": r.name, "version": "", "enabled": True, "saved_local_title": r.name})
    # The manager uses the name as a file name.
    name = re.sub(r'[:/\\?*"|%<>\x00-\x1f]', "_", name).strip()[:_NAME_LIMIT].strip()
    return {"version": 3, "name": name if name not in ("", ".", "..") else "DD1", "mods": mods, "groups": []}


def _json(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def write(folder, name, rows, skipped, *, guide, protected=(), now=None):
    """Write the files into a new sub-folder. → (ModOrderExport, None) or (None, reason)."""
    if not rows:
        return None, "nothing_on"
    reason = refuse_reason(folder, protected)
    if reason:
        return None, reason
    target = Path(folder) / f"mod_order_{(now or datetime.now()):%Y%m%d_%H%M%S}"
    result = ModOrderExport(str(target), str(target / LAUNCH_FILE), str(target / PROFILE_FILE), rows, skipped)
    made = []
    try:
        files = ((LAUNCH_FILE, _json(launch_options(rows))), (PROFILE_FILE, _json(manager_profile(name, rows))),
            (GUIDE_FILE, guide(result).replace("\n", "\r\n").encode("utf-8-sig")))
        target.mkdir()
        made.append(target)
        for file_name, data in files:
            with open(target / file_name, "xb") as handle:
                made.append(target / file_name)
                handle.write(data)
    except OSError:
        for path in reversed(made):                  # only what this call created
            try:
                path.rmdir() if path == target else path.unlink()
            except OSError:
                pass
        return None, "not_written"
    return result, None
