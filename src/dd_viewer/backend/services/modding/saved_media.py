"""Finished sounds and videos in a saved copy (Resource Manager > sound and video).

A file replaces the one with the same path. A new bank gets the lists the game needs: one that loads it
and one that says which event plays which of its sounds. An event can also be pointed at another sound.
Files are taken as they are: no cutting, mixing, encoding or bank making (CR-V2-MEDIA-001).
"""
from pathlib import Path
import re
from uuid import uuid4
from dd_viewer.backend.parser.media_files import (bank_version, check_header, event_rows, load_order, read_bank, theora_size,
    write_events, write_load_order)
from dd_viewer.backend.services.modding.saved_books import SavedBookService
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService, own_file_name
from dd_viewer.backend.settings.workspace_save_storage import title_of
from dd_viewer.shared.models.game_media import EVENT, GUID, LOAD_WHEN, MediaCheck, kind_of
from dd_viewer.shared.models.saved_resources import MAX_COPY_BYTES, MAX_FILE_BYTES
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

COMMANDS = {
    "resource.sound.check": {"access": "read", "summary": "Check replacing, adding or connecting a sound or video"},
    "resource.sound.apply": {"access": "approved_write", "summary": "Store a checked sound or video change in the saved copy"},
}
SCREEN = (1920, 1080)                       # size of the game's own videos that were looked at
MOD_BANK = 64                               # FMOD Studio 1.06; every mod bank looked at has it, the game's own have 103
_NAME = re.compile(r"[a-z][a-z0-9_]{1,40}")


class SavedMediaService:
    def __init__(self, resources: SavedResourceService):
        self._resources = resources

    def _file(self, copy_id, path):
        found = next((f for f in self._resources.load(copy_id).files if f.path.casefold() == path.casefold()), None)
        if found is None:
            raise Refused("file_missing", path)
        return found.content

    def content(self, copy_id, path):
        return self._file(copy_id, path)

    def bank(self, copy_id, path):
        try:
            return read_bank(self._file(copy_id, path))
        except ValueError as error:
            raise Refused("unreadable", path) from error

    def events(self, copy_id):
        """{event: (GUID, file)} of the copy's own lists; the later file wins."""
        out = {}
        for f in self._resources.load(copy_id).files:
            if f.path.casefold().endswith(".guid_overrides.json"):
                try:
                    out.update({e: (g, f.path) for e, g in event_rows(f.content)})
                except ValueError:
                    continue
        return out

    # -- checks ---------------------------------------------------------
    def check_replace(self, copy_id, token, path, picked, *, version=None, title=""):
        """``version``: bank format of the registered file, to warn about another FMOD version."""
        if kind_of(path) is None:
            raise ValueError("sound or video path required")
        project, files = self._start(copy_id, token, title)
        content = self._read(path, picked)
        old = next((f for f in files if f.path.casefold() == path.casefold()), None)
        if old is not None and old.content == content:
            raise Refused("same_content", path)
        warnings = self._warnings(path, content, version)
        return self._change("REPLACE", project, path, self._with(files, {path: content}), len(content), (path,), warnings)

    def check_bank(self, copy_id, token, name, when, picked, events=(), *, version=None, title=""):
        """A new bank. ``events``: ((event, GUID), ...) of the sounds in it that the game or the mod calls."""
        name = name.strip().casefold()
        if not _NAME.fullmatch(name):
            raise Refused("bad_bank_name", name)
        if when not in LOAD_WHEN:
            raise ValueError("unknown load moment")
        project, files = self._start(copy_id, token, title)
        bank, stem = f"audio/secondary_banks/{name}.bank", f"audio/{name}.{when}"
        if any(f.path.casefold() == bank for f in files):
            raise Refused("file_exists", bank)
        content = self._read(bank, picked)
        new = {bank: content, stem + ".load_order.json": write_load_order((f"secondary_banks/{name}.bank",))}
        if events:
            new[stem + ".guid_overrides.json"] = write_events(self._events(events))
        warnings = self._warnings(bank, content, version) + (() if events else (("NO_EVENTS", ""),))
        return self._change("ADD_BANK", project, bank, self._with(files, new), len(content), tuple(new), warnings)

    def check_event(self, copy_id, token, event, guid, when, *, title=""):
        """The event plays the sound with this GUID. It is changed where the copy has it, else added to its own list."""
        (event, guid), = self._events(((event, guid),))
        if when not in LOAD_WHEN:
            raise ValueError("unknown load moment")
        project, files = self._start(copy_id, token, title)
        lists = {}
        for f in files:
            if f.path.casefold().endswith(".guid_overrides.json"):
                try:
                    lists[f.path] = event_rows(f.content)
                except ValueError:
                    continue
        path = next((p for p, rows in reversed(lists.items()) if any(e == event for e, _ in rows)), None)
        if path is None:
            path = f"audio/{own_file_name(title_of(project) if project else title)}_sound.{when}.guid_overrides.json"
        rows = dict(lists.get(path, ()))
        if rows.get(event) == guid:
            raise Refused("same_content", event)
        rows[event] = guid
        return self._change("EVENT", project, event, self._with(files, {path: write_events(rows.items())}), 0, (path,),
            (("GUID_UNKNOWN", guid),))

    def check_reset(self, copy_id, token, path):
        """Take a file of the copy out again. A bank goes with the lists made for it."""
        project, files = self._start(copy_id, token, "")
        gone = {f.path for f in files if f.path.casefold() == path.casefold()}
        if not gone:
            raise Refused("file_missing", path)
        if path.casefold().endswith(".bank"):
            name = path.casefold().rpartition("/")[2]
            for f in files:
                if f.path.casefold().endswith(".load_order.json"):
                    try:
                        only = [b.casefold().rpartition("/")[2] for b in load_order(f.content)] == [name]
                    except ValueError:
                        continue
                    if only:
                        partner = f.path[:-len("load_order.json")].casefold() + "guid_overrides.json"
                        gone |= {f.path, *(g.path for g in files if g.path.casefold() == partner)}
        return self._without(project, path, files, gone)

    def check_event_reset(self, copy_id, token, event):
        project, files = self._start(copy_id, token, "")
        found = self.events(copy_id).get(event)
        if found is None:
            raise Refused("file_missing", event)
        path = found[1]
        rows = [r for r in event_rows(next(f.content for f in files if f.path == path)) if r[0] != event]
        if not rows:
            return self._without(project, event, files, {path})
        return self._change("RESET", project, event, self._with(files, {path: write_events(rows)}), 0, (path,))

    def apply(self, change):
        """approved_write: store exactly what the check returned. Returns the SavedCopyView."""
        if change.token is None:
            return self._resources.create(change.copy_id, change.files)
        return self._resources.store_files(change.copy_id, change.token, change.files)

    # -- parts ----------------------------------------------------------
    @staticmethod
    def _events(rows):
        out = {}
        for event, guid in rows:
            event, guid = event.strip(), guid.strip()
            guid = guid if guid.startswith("{") else "{" + guid + "}"
            if not EVENT.fullmatch(event) or not GUID.fullmatch(guid):
                raise Refused("bad_event", f"{event} {guid}")
            out[event] = guid
        return tuple(out.items())

    @staticmethod
    def _read(path, picked):
        picked = Path(picked)
        try:
            if picked.suffix.casefold() != "." + path.casefold().rpartition(".")[2]:
                raise Refused("other_type", picked.name)
            if picked.stat().st_size > MAX_FILE_BYTES:
                raise Refused("too_large", picked.name)
            content = picked.read_bytes()
            check_header(path, content)
        except OSError as error:
            raise Refused("unreadable", picked.name) from error
        except ValueError as error:
            raise Refused("bad_media", picked.name) from error
        return content

    @staticmethod
    def _warnings(path, content, version):
        out = []
        if path.casefold().endswith(".ogv") and theora_size(content) != SCREEN:
            out.append(("VIDEO_SIZE", "{}×{}".format(*theora_size(content))))
        mine = bank_version(content) if kind_of(path) == "BANK" else None
        if mine == MOD_BANK:
            pass
        elif version is not None and mine is not None and mine != version:
            out.append(("BANK_VERSION", f"{version} → {mine}"))
        elif version is None and kind_of(path) == "BANK":
            out.append(("BANK_NOT_COMPARED", str(mine or "?")))
        return (*out, ("RIGHTS", ""))

    @staticmethod
    def _with(files, new):
        left = {p.casefold(): (p, c) for p, c in new.items()}
        out = []
        for f in files:
            found = left.pop(f.path.casefold(), None)
            out.append(WorkspaceFile(f.file_id, f.path, found[1], f.origin) if found else f)
        return out + [WorkspaceFile(uuid4(), p, c) for p, c in left.values()]

    def _without(self, project, name, files, gone):
        out = [f for f in files if f.path not in gone]
        if not out:
            raise Refused("last_file")
        return self._change("RESET", project, name, out, 0, tuple(sorted(gone)))

    def _start(self, copy_id, token, title):
        if copy_id is None:
            return None, SavedBookService(self._resources).check_new(title).files
        project = self._resources.load(copy_id)
        if self._resources.token_of(project) != token:
            raise Refused("changed")
        return project, project.files

    def _change(self, action, project, path, files, size, paths, warnings=()):
        if sum(len(f.content) for f in files) > MAX_COPY_BYTES:
            raise Refused("too_large", path)
        try:
            files = validated_files(files)
        except ValueError as error:
            raise Refused("bad_path", path) from error
        return MediaCheck(action, path, project.workspace_id if project else uuid4(),
            self._resources.token_of(project) if project else None, size, paths, warnings, files)
