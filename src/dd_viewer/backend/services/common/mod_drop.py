"""Mods dropped on the main page: a mod folder, a folder of mods, a mod's project.xml or a .zip.

A folder is registered where it is and only read. A .zip is unpacked into ``<app data>/user_mods/`` and that
copy is registered; the archive itself is never changed. Nothing is written to a game, mod or Save folder.
"""
from hashlib import sha256
import os
from pathlib import Path, PurePosixPath
import re
import shutil
from uuid import uuid4
import zipfile

from dd_viewer.backend.discovery.sources import GAME_FOLDER, OVERWRITE, SourceCandidate, _game_binaries, game_data_folder, inspect_root, source_note
from dd_viewer.backend.services.common.source import WORKSHOP_FOLDER, workshop_folder
from dd_viewer.shared.models.identity import SourceStatus, SourceType
from dd_viewer.shared.models.mod_manager import ModDropView

FOLDER = "user_mods"
MOD_FILES = ("project.xml", "modfiles.txt")
OTHER_ARCHIVES = (".7z", ".rar", ".tar", ".gz")
MAX_CHILDREN = 1000                  # folders looked at inside one dropped folder
MAX_DEPTH = 3                        # wrapper folders around the mod
MAX_FILES = 50_000
MAX_BYTES = 4 * 1024 ** 3            # unpacked
SPARE_BYTES = 256 * 1024 ** 2        # left free on the disk
CHUNK = 1024 * 1024
_RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.I)
_BAD = re.compile(r'[<>:"|?*\x00-\x1f]')


class DropRefused(ValueError):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _check(cancelled):
    if cancelled():
        raise InterruptedError


def _kind(path, bases):
    """A mod inside the game's own ``mods`` or Steam's Workshop folder keeps that type; anything else is the user's."""
    if path.parent.name == WORKSHOP_FOLDER:
        return SourceType.STEAM_MOD
    if any(path.is_relative_to(base / "mods") for base in bases):
        return SourceType.LOCAL_MOD
    if path.parent.name.casefold() == "mods":
        try:
            if _game_binaries(path.parent.parent):
                return SourceType.LOCAL_MOD
        except (OSError, ValueError):
            pass
    return SourceType.USER_CUSTOM


def _children(path):
    children = sorted((c for c in path.iterdir() if c.is_dir() and not c.is_symlink()), key=lambda c: c.name.casefold())
    if len(children) > MAX_CHILDREN:
        raise DropRefused("too_many")
    return children


def _with_own_mods(pack, cancelled):
    """A pack copied over the game may bring mods of its own in ``mods``; they are listed after it."""
    rows = [pack]
    if OVERWRITE in pack.reasons and (pack.path / "mods").is_dir():
        for child in _children(pack.path / "mods"):
            _check(cancelled)
            candidate = inspect_root(child, SourceType.USER_CUSTOM)
            if candidate.status is SourceStatus.CANDIDATE:
                rows.append(candidate)
    return rows


def _mods(path, bases, cancelled, chosen=SourceType.USER_CUSTOM):
    """The mods at or below a folder as inspected candidates; raises DropRefused when there is none.
    ``chosen`` is the type for a mod whose place does not already say what it is."""
    def kind(p):
        found = _kind(p, bases)
        return chosen if found is SourceType.USER_CUSTOM else found
    reason = "not_mod"
    for _ in range(MAX_DEPTH):
        _check(cancelled)
        own = inspect_root(path, kind(path))
        if own.status is SourceStatus.CANDIDATE:
            return _with_own_mods(own, cancelled)
        if own.status is not SourceStatus.INVALID or own.reasons != ("unrecognized structure",):
            first = own.reasons[0] if own.reasons else ""
            raise DropRefused("game_folder" if first.startswith("game folder") else first
                              if first in ("empty", "missing", "inaccessible") else "unreadable")
        children, found = _children(path), []
        for child in children:
            _check(cancelled)
            candidate = inspect_root(child, kind(child))
            if candidate.status is SourceStatus.CANDIDATE:
                found += _with_own_mods(candidate, cancelled)
            elif any(r.startswith("game folder") for r in candidate.reasons):
                reason = "game_folder"
        if found:
            return found
        if len(children) != 1:
            break
        path = children[0]
    raise DropRefused(reason)


def look(service, path, chosen, *, cancelled=lambda: False):
    """What the picked folder holds for the type chosen on the source screen, as inspected candidates.

    The person may pick the thing itself, the folder around it or the folder all mods are in; for mods also the
    game folder. Folders are only read. Without a usable candidate the single one returned says why.
    """
    path = game_data_folder(path)
    own = inspect_root(path, chosen)
    if chosen is SourceType.BASE_GAME:
        if own.status is SourceStatus.INVALID and own.reasons == ("missing game structure",):
            games = [c for c in (inspect_root(p, chosen) for p in map(game_data_folder, _children(path)))
                     if c.status is SourceStatus.CANDIDATE and _game_binaries(c.path)]
            if games:
                return games
        return [own]
    scopes = service.list_scopes()
    bases = tuple(s.root for s in scopes if s.ref.source_type is SourceType.BASE_GAME)
    container = path.name == WORKSHOP_FOLDER or path.name.casefold() == "mods"
    if own.reasons == (GAME_FOLDER,):
        folder = {SourceType.LOCAL_MOD: path / "mods", SourceType.STEAM_MOD: workshop_folder(path)}.get(chosen)
        if folder is None or not folder.is_dir():
            return [own]
        path, container = folder, True
    elif own.status is SourceStatus.EMPTY and not container:
        return [own]
    try:
        return _mods(path, bases, cancelled, chosen)
    except DropRefused as refused:
        if container:
            return [SourceCandidate(path, chosen, SourceStatus.INVALID, reasons=("no mods in folder",), folder_name=path.name)]
        if refused.reason == "too_many":
            return [SourceCandidate(path, chosen, SourceStatus.INVALID, reasons=("too many folders",), folder_name=path.name)]
        return [own]


def default_candidates(service, *, cancelled=lambda: False):
    """What the default folders hold, as inspected candidates: a game only when none of its kind is registered
    and still there, and every mod directly in the two mod folders. A pack that is copied over the game is not a
    default; it is registered as a user mod by hand."""
    rows, games = [], []
    for scope in service.list_scopes():
        if scope.ref.source_type is SourceType.BASE_GAME and scope.root.is_dir():
            games.append(source_note(scope.root, SourceType.BASE_GAME))
    for kind, folder in service.find_defaults():
        _check(cancelled)
        if kind is SourceType.BASE_GAME:
            candidate = inspect_root(folder, kind)
            note = source_note(candidate.path, kind)
            if candidate.status is SourceStatus.CANDIDATE and note not in games:
                rows.append(candidate)
                games.append(note)
            continue
        try:
            children = _children(folder)
        except (DropRefused, OSError):
            continue
        for child in children:
            _check(cancelled)
            candidate = inspect_root(child, kind)
            if candidate.status is SourceStatus.CANDIDATE:
                rows.append(candidate)
    return rows


def _entry_name(info):
    """Old zip programs store names in the PC's own code page and Python reads them as cp437."""
    name = info.filename
    if not info.flag_bits & 0x800 and not name.isascii():
        raw = name.encode("cp437", errors="replace")
        for encoding in ("utf-8", "cp949"):
            try:
                return raw.decode(encoding)
            except UnicodeDecodeError:
                continue
    return name


def _entries(archive):
    """[(info, relative path)] of the files, or DropRefused when a name could leave the folder or clash."""
    rows, seen, total = [], set(), 0
    for info in archive.infolist():
        name = _entry_name(info).replace("\\", "/")
        if name.endswith("/"):
            continue
        path = PurePosixPath(name)
        mode = info.external_attr >> 16
        if (path.is_absolute() or not path.parts or len(name) > 400 or info.flag_bits & 0x1 or (mode & 0o170000) == 0o120000
                or any(p in ("..", ".") or _RESERVED.fullmatch(p) or _BAD.search(p) or p != p.rstrip(" .") for p in path.parts)):
            raise DropRefused("archive_locked" if info.flag_bits & 0x1 else "archive_unsafe")
        if path.parts[0] == "__MACOSX":
            continue
        key = str(path).casefold()
        if key in seen:
            raise DropRefused("archive_unsafe")
        seen.add(key)
        total += info.file_size
        rows.append((info, path))
        if len(rows) > MAX_FILES or total > MAX_BYTES:
            raise DropRefused("archive_large")
    if not rows:
        raise DropRefused("empty")
    return rows, total


def _unpack(source, inbox, cancelled):
    """Folder holding the unpacked archive. The same archive is unpacked once. (folder, made just now)"""
    digest = sha256()
    with open(source, "rb") as handle:
        while chunk := handle.read(CHUNK):
            _check(cancelled)
            digest.update(chunk)
    stem = _BAD.sub("_", source.stem).strip(" .")[:60] or "mod"
    target = inbox / f"{stem}_{digest.hexdigest()[:8]}"
    if target.is_dir():
        return target, False
    with zipfile.ZipFile(source) as archive:
        rows, total = _entries(archive)
        inbox.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(inbox).free < total + SPARE_BYTES:
            raise DropRefused("no_space")
        temp = inbox / f".tmp-{uuid4().hex}"
        try:
            for info, path in rows:
                out = temp.joinpath(*path.parts)
                out.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as reader, open(out, "xb") as writer:
                    while chunk := reader.read(CHUNK):
                        _check(cancelled)
                        writer.write(chunk)
            os.replace(temp, target)
        except BaseException:
            shutil.rmtree(temp, ignore_errors=True)
            raise
    return target, True


def add_mods(service, path, *, cancelled=lambda: False):
    """approved_write (registration, and the app's own ``user_mods``): register what one dropped path holds."""
    path = Path(path)
    name, archive, unpacked = path.name, None, None
    try:
        if not path.is_absolute() or ".." in path.parts or path == path.parent:
            raise DropRefused("not_mod")
        is_file = path.is_file()
        if not is_file and not path.is_dir():
            raise DropRefused("missing")
        folder = path
        if is_file and path.name.casefold() in MOD_FILES:
            folder, name = path.parent, path.parent.name
        elif is_file:
            suffix = path.suffix.casefold()
            if suffix != ".zip":
                raise DropRefused("archive_type" if suffix in OTHER_ARCHIVES else "not_mod")
            if service.managed_root is None:
                raise DropRefused("no_app_data")
            folder, made = _unpack(path, service.managed_root, cancelled)
            archive, unpacked = folder, folder if made else None
        elif service.is_protected(folder):
            raise DropRefused("protected")
        scopes = service.list_scopes()
        bases = tuple(s.root for s in scopes if s.ref.source_type is SourceType.BASE_GAME)
        candidates = _mods(folder, bases, cancelled)
    except (DropRefused, zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError, ValueError) as error:
        if unpacked is not None:
            shutil.rmtree(unpacked, ignore_errors=True)
        if isinstance(error, InterruptedError):
            raise
        reason = getattr(error, "reason", None) if isinstance(error, DropRefused) else None
        return ModDropView(rejected=((name, reason or "unreadable"),))
    registered = {s.root for s in scopes}
    added, known, rejected = [], [], []
    for candidate in candidates:
        shown = candidate.project_title or (path.stem if candidate.path == archive else candidate.path.name)
        if candidate.path in registered:
            known.append(shown)
            continue
        try:
            scope, _refresh = service.apply_selected(candidate, confirmed=True)
        except ValueError as error:
            rejected.append((shown, "protected" if "protected" in str(error) else "overlap"))
            continue
        added.append((scope.ref, shown))
    if unpacked is not None and not added:
        shutil.rmtree(unpacked, ignore_errors=True)
    return ModDropView(tuple(added), tuple(known), tuple(rejected))
