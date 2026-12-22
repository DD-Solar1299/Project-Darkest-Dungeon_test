"""Final resource edits on a saved Workspace copy (CR-V2-RES-001 N04, S02/S03/S05).

Between Mod Builder and Export Mod: look at the files of a saved copy, replace, add or remove
one, and undo. Every change is checked first (``check``) and applied from that exact check
(``apply``). The only write target is the app's own saved-copy storage, which Export Mod reads;
original game, mod and Save files are never written, and the file the user picks is only read.

A change is refused when the copy changed since it was read. A new file must pass the check that
Export Mod runs, and an image, atlas or skeleton must also have a readable header.
"""
from hashlib import sha256
from pathlib import Path
import re
from uuid import UUID, uuid4
from xml.sax.saxutils import unescape
from dd_viewer.backend.localization.loc2 import Loc2Error, compile_string_table
from dd_viewer.backend.resources.image_edit import ImageToolMissing, edit_png
from dd_viewer.backend.resources.metadata import atlas_pages, png_size, spine_header_version
from dd_viewer.backend.settings.workspace_export import file_problem
from dd_viewer.backend.settings.workspace_save_storage import SavedProject, now
from dd_viewer.backend.workspace.serializer import is_string_table
from dd_viewer.shared.models.hero_images import HeroImage, MAX_DIMENSION, MAX_IMAGE_BYTES, MAX_PIXELS
from dd_viewer.shared.models.resource_browser import group_of
from dd_viewer.shared.models.saved_resources import (MAX_COPY_BYTES, MAX_FILE_BYTES, ChangeCheck, SavedCopyView,
    SavedFileContent, SavedFileRow)
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

COMMANDS = {
    "resource.copy.open": {"access": "read", "summary": "Files of one saved Workspace copy"},
    "resource.copy.check": {"access": "read", "summary": "Check a replace, add or remove before applying it"},
    "resource.copy.edit_image": {"access": "read", "summary": "Result of cropping, resizing or recolouring one PNG"},
    "resource.copy.apply": {"access": "approved_write", "summary": "Store a checked change in the saved copy"},
    "resource.copy.undo": {"access": "approved_write", "summary": "Take back the last change of this session"},
}
_TITLE = re.compile(r"<Title>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</Title>", re.S | re.I)
MAX_UNDO = 10


class Refused(ValueError):
    """``reason`` is one of shared.models.saved_resources.REFUSALS."""

    def __init__(self, reason, detail=""):
        super().__init__(reason)
        self.reason, self.detail = reason, detail


def _serializer():
    from dd_viewer.backend.discovery.scanner import classify
    from dd_viewer.backend.parser.formats import parse_bytes
    from dd_viewer.backend.workspace.serializer import LexicalSerializer
    return LexicalSerializer(classify=classify, parse=parse_bytes)


def _suffix(path):
    return Path(path).suffix.casefold()


def _row(path, content):
    size = None
    if _suffix(path) == ".png":
        try:
            size = png_size(content)
        except ValueError:
            pass
    return SavedFileRow(path, group_of(path), len(content), size)


def _token(project):
    h = sha256(f"{project.workspace_id}:{project.generation}".encode())
    for f in project.files:
        h.update(f.path.encode() + b"\0" + f.fingerprint.digest.encode())
    return h.hexdigest()


def _title(project):
    for f in project.files:
        if f.path.casefold() == "project.xml":
            found = _TITLE.search(f.content.decode("utf-8-sig", errors="replace"))
            if found and found[1].strip():
                return unescape(found[1].strip())
    return ""


class SavedResourceService:
    def __init__(self, saves):
        self._saves = saves
        self._inspect = _serializer().inspect
        self._undo = {}                    # copy id -> [(token after the change, files before it)]

    # -- read ---------------------------------------------------------
    def load(self, copy_id):
        if self._saves is None or not self._saves.persistent:
            raise Refused("no_app_data")
        try:
            project = self._saves.get(copy_id if isinstance(copy_id, UUID) else UUID(str(copy_id)))
        except (OSError, ValueError, TypeError, KeyError) as error:
            raise Refused("copy_missing") from error
        if project is None:
            raise Refused("copy_missing")
        return project

    def _view(self, project):
        token = _token(project)
        history = self._undo.get(project.workspace_id)
        return SavedCopyView(project.workspace_id, _title(project), project.saved_at, token,
            tuple(_row(f.path, f.content) for f in project.files), bool(history) and history[-1][0] == token)

    def open(self, copy_id):
        return self._view(self.load(copy_id))

    @staticmethod
    def _file(project, path):
        found = next((f for f in project.files if f.path.casefold() == path.casefold()), None)
        if found is None:
            raise Refused("file_missing", path)
        return found

    @staticmethod
    def _used_by(project, path):
        """Atlases in the copy that name this image: beside it, or in the folder tree above a palette folder."""
        name = path.rsplit("/", 1)[-1].casefold()
        out = []
        for f in project.files:
            if _suffix(f.path) != ".atlas" or _suffix(path) != ".png":
                continue
            folder = f.path.casefold().rpartition("/")[0]
            parent = folder.rpartition("/")[0]
            image_folder = path.casefold().rpartition("/")[0]
            if image_folder != folder and not (parent and image_folder.startswith(parent + "/")):
                continue
            try:
                if any(p.name.casefold() == name for p in atlas_pages(f.content)):
                    out.append(f.path)
            except (ValueError, UnicodeError):
                continue
        return tuple(out)

    @staticmethod
    def _old_loc2(project, path, content):
        """Compiled files already in the copy under the names Export Mod would build from this table.

        Export keeps those files and does not build new ones, so the new texts would not reach the game.
        """
        if not is_string_table(path):
            return ()
        try:
            built = {name.casefold() for name, _ in compile_string_table(path, content)}
        except Loc2Error:
            return ()                      # Export lists the reason in its manifest
        return tuple(f.path for f in project.files if f.path.casefold() in built)

    def file(self, copy_id, path):
        project = self.load(copy_id)
        f = self._file(project, path)
        row = _row(f.path, f.content)
        return SavedFileContent(row, self._used_by(project, f.path), self.image_of_row(row, f.content))

    @staticmethod
    def image_of_row(row, content):
        if not row.dimensions:
            return None
        w, h = row.dimensions
        fits = len(content) <= MAX_IMAGE_BYTES and max(w, h) <= MAX_DIMENSION and w * h <= MAX_PIXELS
        return HeroImage("RESOURCE", "PNG_READY" if fits else "LIMIT", None, row.dimensions, content if fits else None)

    def image_of(self, path, content):
        return self.image_of_row(_row(path, content), content)

    @staticmethod
    def token_of(project):
        return _token(project)

    def edit_image(self, copy_id, token, path, edit):
        """(change to approve, preview) for an ImageEdit of one PNG in the copy. Nothing is stored."""
        project = self.load(copy_id)
        if _token(project) != token:
            raise Refused("changed")
        old = self._file(project, path)
        if _suffix(old.path) != ".png":
            raise Refused("other_type", old.path)
        try:
            content = edit_png(old.content, edit)
        except ImageToolMissing as error:
            raise Refused("no_image_tool") from error
        except ValueError as error:
            raise Refused("bad_edit", str(error)) from error
        if len(content) > MAX_FILE_BYTES:
            raise Refused("too_large", old.path)
        self.check_format(old.path, content, old.path)
        change = self._replacement(project, token, old, content)
        return change, self.image_of_row(change.after, content)

    # -- change -------------------------------------------------------
    def _checked_content(self, project, path, source):
        source = Path(source)
        try:
            if not source.is_file():
                raise Refused("file_missing", str(source))
            if source.stat().st_size > MAX_FILE_BYTES:
                raise Refused("too_large", source.name)
            content = source.read_bytes()
        except OSError as error:
            raise Refused("unreadable", source.name) from error
        if len(content) > MAX_FILE_BYTES:
            raise Refused("too_large", source.name)
        if _suffix(path) != _suffix(source.name):
            raise Refused("other_type", source.name)
        self.check_format(path, content, source.name)
        return content

    def check_format(self, path, content, shown):
        try:
            if not content:
                raise ValueError("empty file")
            if _suffix(path) == ".png":
                png_size(content)
            elif _suffix(path) == ".atlas":
                atlas_pages(content)
            elif _suffix(path) == ".skel":
                spine_header_version(content)
            # Same verdict as Export Mod, so a change accepted here is not blocked there.
            if file_problem(self._inspect, uuid4(), WorkspaceFile(uuid4(), path, content))[0] is not None:
                raise ValueError("export check")
        except (ValueError, TypeError, RecursionError) as error:
            raise Refused("unreadable", shown) from error

    def check(self, action, copy_id, token, path, source=None):
        """Check one change. ``source`` is the file the user picked for REPLACE and ADD."""
        project = self.load(copy_id)
        if _token(project) != token:
            raise Refused("changed")
        if action == "ADD":
            path = path.strip().replace("\\", "/")
            if any(f.path.casefold() == path.casefold() for f in project.files):
                raise Refused("file_exists", path)
            self._files(project, "ADD", path, b"")          # refuses a path the copy cannot hold
            content = self._checked_content(project, path, source)
            self._files(project, "ADD", path, content)
            old_loc2 = self._old_loc2(project, path, content)
            return ChangeCheck("ADD", project.workspace_id, token, path, None, _row(path, content),
                ("OLD_LOC2",) if old_loc2 else (), content=content, old_loc2=old_loc2)
        old = self._file(project, path)
        if action == "REMOVE":
            if len(project.files) == 1:
                raise Refused("last_file")
            used_by = self._used_by(project, old.path)
            return ChangeCheck("REMOVE", project.workspace_id, token, old.path, _row(old.path, old.content), None,
                ("ATLAS_USES",) if used_by else (), used_by)
        if action != "REPLACE":
            raise ValueError("unknown change")
        content = self._checked_content(project, old.path, source)
        if content == old.content:
            raise Refused("same_content", old.path)
        return self._replacement(project, token, old, content)

    def _replacement(self, project, token, old, content):
        before, used_by = _row(old.path, old.content), self._used_by(project, old.path)
        after = _row(old.path, content)
        # An atlas gives positions in pixels, so it only matters there when the size changes.
        warnings = (["SIZE_DIFFERS"] + (["ATLAS_USES"] if used_by else [])) if after.dimensions != before.dimensions else []
        old_loc2 = self._old_loc2(project, old.path, content)
        warnings += ["OLD_LOC2"] if old_loc2 else []
        self._files(project, "REPLACE", old.path, content)
        return ChangeCheck("REPLACE", project.workspace_id, token, old.path, before, after, tuple(warnings), used_by,
            content, old_loc2)

    @staticmethod
    def _files(project, action, path, content):
        """New file tuple. A replaced file keeps its identity and origin, so Export marks it changed."""
        if action == "ADD":
            try:
                files = validated_files((*project.files, WorkspaceFile(uuid4(), path, content)))
            except ValueError as error:
                raise Refused("bad_path", path) from error
        elif action == "REMOVE":
            files = tuple(f for f in project.files if f.path != path)
        else:
            files = tuple(WorkspaceFile(f.file_id, f.path, content, f.origin) if f.path == path else f for f in project.files)
        if sum(len(f.content) for f in files) > MAX_COPY_BYTES:
            raise Refused("too_large", path)
        return files

    def _store(self, project, files):
        new = SavedProject(project.workspace_id, project.generation + 1, now(), files)
        self._save(new)
        return new

    def _save(self, project):
        try:
            self._saves.save(project)
        except (OSError, ValueError) as error:
            raise Refused("not_saved", str(error)) from error

    def apply(self, change):
        """approved_write: store exactly what ``check`` returned."""
        project = self.load(change.copy_id)
        if _token(project) != change.token:
            raise Refused("changed")
        return self._replace_files(project, self._files(project, change.action, change.path, change.content))

    def store_files(self, copy_id, token, files):
        """approved_write: a checked change of several files at once (saved_skins), undone as one step."""
        project = self.load(copy_id)
        if _token(project) != token:
            raise Refused("changed")
        return self._replace_files(project, files)

    def create(self, copy_id, files):
        """approved_write: a new saved copy that starts with these files."""
        if self._saves is None or not self._saves.persistent:
            raise Refused("no_app_data")
        new = SavedProject(copy_id, 0, now(), files)
        self._save(new)
        return self._view(new)

    def _replace_files(self, project, files):
        token = _token(project)
        new = self._store(project, files)
        history = self._undo.setdefault(project.workspace_id, [])
        if history and history[-1][0] != token:
            history.clear()                # saved elsewhere in between: older steps no longer apply
        history.append((_token(new), project.files))
        del history[:-MAX_UNDO]
        return self._view(new)

    def undo(self, copy_id, token):
        """approved_write: restore the files from before the last change made here."""
        project = self.load(copy_id)
        history = self._undo.get(project.workspace_id)
        if _token(project) != token:
            raise Refused("changed")
        if not history or history[-1][0] != token:
            raise Refused("nothing_to_undo")
        new = self._store(project, history[-1][1])
        history.pop()
        if history:
            # The restored files equal the state after the previous step, under a new generation.
            history[-1] = (_token(new), history[-1][1])
        return self._view(new)
