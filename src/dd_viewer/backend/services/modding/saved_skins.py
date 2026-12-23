"""Hero skins and image sets of a saved Workspace copy (CR-V2-RES-001 R004, HS-06/07/17).

Add a skin from a folder, copy it to a free slot (with other colours if wanted), change or swap
slots, recolour a whole set, and remove a skin. One operation is one change with one undo. It is
checked first and stored from that check through SavedResourceService, which owns the write.

The picked folder is only read. Which letters the game accepts beyond the ones its own heroes use
is not verified, so those slots are allowed with a note. Shared animation files are never written.
"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
from uuid import uuid4
from xml.sax.saxutils import escape
from dd_viewer.backend.resources.image_edit import ImageToolMissing, edit_png
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.shared.models.image_edit import ImageEdit
from dd_viewer.shared.models.saved_resources import MAX_COPY_BYTES, MAX_FILE_BYTES
from dd_viewer.shared.models.saved_skins import (ORIGINAL_SLOTS, SLOTS, SkinChange, SkinFolder, SkinSet, SkinsView)
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

COMMANDS = {
    "resource.skin.list": {"access": "read", "summary": "Hero skins and image sets of a saved copy"},
    "resource.skin.check": {"access": "read", "summary": "Check adding, copying, moving, recolouring or removing a skin"},
    "resource.skin.apply": {"access": "approved_write", "summary": "Store a checked skin change in the saved copy"},
}
SKIN_TYPES = (".png", ".atlas", ".skel")
MAX_SKIN_FILES = 2000
WORKERS = 4
MOD_DEPTH = 6                              # <mod>/dlc/<dlc>/heroes/<hero>/<skin>
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-]{0,63}")
_SKIN_NAME = re.compile(r"(?P<hero>.+)_(?P<slot>[A-Za-z])")
_SKIN_PATH = re.compile(r"(?P<folder>(?:.+/)?heroes/(?P<hero>[^/]+)/(?P=hero)_(?P<slot>[A-Za-z]))/.+", re.I)
_SET_PATHS = (
    ("MONSTER", re.compile(r"(?P<folder>(?:.+/)?monsters/(?P<owner>[^/]+))/.+", re.I)),
    ("CURIO", re.compile(r"(?P<folder>(?:.+/)?props/[^/]+/curios/(?P<owner>[^/]+))/.+", re.I)),
    ("DUNGEON", re.compile(r"(?P<folder>(?:.+/)?dungeons/(?P<owner>[^/]+))/.+", re.I)),
    ("TOWN", re.compile(r"(?P<folder>(?:.+/)?campaign/town/(?:buildings/)?(?P<owner>[^/]+))/.+", re.I)),
)


def _set_of(path):
    """(kind, folder, owner, slot) of a file, or None when it belongs to no set."""
    found = _SKIN_PATH.fullmatch(path)
    if found:
        return "HERO", found["folder"], found["hero"], found["slot"]
    for kind, pattern in _SET_PATHS:
        found = pattern.fullmatch(path)
        if found:
            return kind, found["folder"], found["owner"], None
    return None


def _is_png(path):
    return path.casefold().endswith(".png")


def _project_xml(title):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<project>\n'
        "    <PreviewIconFile>preview_icon.png</PreviewIconFile>\n"
        f"    <Title>{escape(title)}</Title>\n    <Language>english</Language>\n"
        "    <UpdateDetails></UpdateDetails>\n    <Visibility>private</Visibility>\n"
        "    <UploadMode>dont_submit</UploadMode>\n    <VersionMajor>0</VersionMajor>\n"
        "    <VersionMinor>1</VersionMinor>\n    <TargetBuild>0</TargetBuild>\n    <Tags></Tags>\n"
        "    <ItemDescription></ItemDescription>\n</project>\n").encode()


class SavedSkinService:
    def __init__(self, resources: SavedResourceService):
        self._resources = resources

    # -- read ---------------------------------------------------------
    def list(self, copy_id):
        project = self._resources.load(copy_id)
        groups = {}
        for f in project.files:
            found = _set_of(f.path)
            if found:
                kind, folder, owner, slot = found
                groups.setdefault(folder.casefold(), ((kind, folder, owner, slot), []))[1].append(f)
        names = {key: {f.path[len(key) + 1:].casefold() for f in files} for key, (_, files) in groups.items()}
        out = []
        for key, ((kind, folder, owner, slot), files) in groups.items():
            images = [f for f in files if _is_png(f.path)]
            if not images:
                continue
            missing = ()
            if kind == "HERO":
                parent = key.rpartition("/")[0]
                others = [n for k, n in names.items() if k != key and groups[k][0][0] == "HERO" and k.rpartition("/")[0] == parent]
                missing = tuple(sorted(set().union(*others) - names[key]))
            picture, image = self._picture(owner, images)
            out.append(SkinSet(kind, folder, owner, slot, len(files), len(images), sum(len(f.content) for f in files),
                picture, image, missing))
        order = {k: i for i, k in enumerate(("HERO", "MONSTER", "CURIO", "DUNGEON", "TOWN"))}
        out.sort(key=lambda s: (order[s.kind], s.owner.casefold(), (s.slot or "").upper(), s.folder.casefold()))
        return SkinsView(project.workspace_id, self._resources.token_of(project), tuple(out))

    def _picture(self, owner, images):
        """(path, preview): the roster portrait of a hero skin, else the largest file that can be shown."""
        portrait = f"/{owner}_portrait_roster.png".casefold()
        order = sorted(images, key=lambda f: (not f.path.casefold().endswith(portrait), -len(f.content), f.path))
        shown = ((f.path, self._resources.image_of(f.path, f.content)) for f in order)
        return next(((p, i) for p, i in shown if i is not None and i.status == "PNG_READY"), (order[0].path, None))

    @staticmethod
    def inspect_folder(folder):
        """Hero and slot from the folder name, and how many usable files it holds. Only names are read."""
        root = Path(folder)
        paths, _ = _skin_files(root)
        found = _SKIN_NAME.fullmatch(root.name)
        hero = found["hero"] if found and _ID.fullmatch(found["hero"]) else None
        return SkinFolder(str(root), hero, found["slot"].upper() if hero else None, len(paths),
            sum(size for _, size in paths))

    # -- check --------------------------------------------------------
    def check_add(self, copy_id, token, folder, hero, slot, title=""):
        """Skin files of ``folder`` as ``<hero>_<slot>``. ``copy_id`` None starts a new saved copy."""
        if not _ID.fullmatch(hero or ""):
            raise Refused("bad_hero", hero or "")
        root = Path(folder)
        paths, left_out = _skin_files(root)
        if not any(_is_png(p.name) for p, _ in paths):
            raise Refused("no_images", root.name)
        if copy_id is None:
            project, files = None, (WorkspaceFile(uuid4(), "project.xml", _project_xml(title.strip() or f"{hero} skin")),)
        else:
            project = self._project(copy_id, token)
            files = project.files
        home = self._hero_folder(files, hero)
        target = self._free_target(files, home, slot)
        if sum(size for _, size in paths) + sum(len(f.content) for f in files) > MAX_COPY_BYTES:
            raise Refused("too_large", root.name)
        added = []
        for path, _ in paths:
            relative = path.relative_to(root).as_posix()
            try:
                content = path.read_bytes()
            except OSError as error:
                raise Refused("unreadable", relative) from error
            if len(content) > MAX_FILE_BYTES:
                raise Refused("too_large", relative)
            added.append(self._new_file(f"{target}/{relative}", content))
            self._resources.check_format(added[-1].path, content, relative)
        warnings = self._slot_notes(slot)
        names = {f.path[len(target) + 1:].casefold() for f in added}
        others = [f.path[len(home) + 1:].split("/", 1)[1].casefold() for f in files
            if (s := _set_of(f.path)) and s[0] == "HERO" and s[1].casefold().rpartition("/")[0] == home.casefold()]
        missing = sorted(set(others) - names)
        if missing:
            warnings.append(("MISSING_FILES", tuple(missing)))
        shared = _own_animation(root)
        if shared:
            warnings.append(("OWN_ANIMATION", shared))
        if left_out:
            warnings.append(("LEFT_OUT", left_out))
        return self._change("ADD", project, target, target, len(added), warnings, (*files, *added))

    def check_copy(self, copy_id, token, folder, slot, edit=None):
        """The same skin in a free slot, recoloured when ``edit`` is given."""
        project = self._project(copy_id, token)
        home, hero, _ = self._skin(project, folder)
        target = self._free_target(project.files, home, slot)
        source = self._inside(project, folder)
        contents, kept = self._recoloured(source, edit)
        added = [self._new_file(target + f.path[len(folder):], contents.get(f.path, f.content)) for f in source]
        warnings = self._slot_notes(slot) + ([("NOT_RECOLOURED", kept)] if kept else [])
        return self._change("COPY", project, folder, target, len(added), warnings, (*project.files, *added))

    def check_move(self, copy_id, token, folder, slot):
        """Another slot for this skin. A skin already there takes the slot this one leaves."""
        project = self._project(copy_id, token)
        home, hero, old = self._skin(project, folder)
        target = self._target(home, slot)
        if target.casefold() == folder.casefold():
            raise Refused("same_slot", slot)
        there = next((s for f in project.files if (s := _set_of(f.path)) and s[1].casefold() == target.casefold()), None)
        names = {folder: target}
        if there:
            names[there[1]] = folder
        files, count, moved = [], 0, {f.path for name in names for f in self._inside(project, name)}
        for f in project.files:
            new = next((new + f.path[len(name):] for name, new in names.items() if f.path.startswith(name + "/")), None)
            count += new is not None
            files.append(f if new is None else WorkspaceFile(f.file_id, new, f.content, f.origin))
        warnings = self._slot_notes(slot)
        named = self._named(project, names, moved)
        if named:
            warnings.append(("SLOT_NAMED", named))
        return self._change("SWAP" if there else "MOVE", project, folder, target, count, warnings, files)

    def check_recolour(self, copy_id, token, folder, edit):
        project = self._project(copy_id, token)
        if not any((s := _set_of(f.path)) and s[1] == folder for f in project.files):
            raise Refused("file_missing", folder)
        source = [f for f in self._inside(project, folder)
            if (s := _set_of(f.path)) is not None and s[1] == folder]
        contents, kept = self._recoloured(source, edit)
        if not contents:
            raise Refused("same_content", folder)
        files = [WorkspaceFile(f.file_id, f.path, contents[f.path], f.origin) if f.path in contents else f
            for f in project.files]
        return self._change("RECOLOUR", project, folder, None, len(contents),
            [("NOT_RECOLOURED", kept)] if kept else [], files)

    def check_remove(self, copy_id, token, folder):
        project = self._project(copy_id, token)
        self._skin(project, folder)
        gone = {f.path for f in self._inside(project, folder)}
        files = [f for f in project.files if f.path not in gone]
        if not files:
            raise Refused("last_file")
        named = self._named(project, {folder: None}, gone)
        return self._change("REMOVE", project, folder, None, len(gone), [("SLOT_NAMED", named)] if named else [], files)

    def apply(self, change):
        """approved_write: store exactly what the check returned. Returns the SavedCopyView."""
        if change.token is None:
            return self._resources.create(change.copy_id, change.files)
        return self._resources.store_files(change.copy_id, change.token, change.files)

    # -- parts --------------------------------------------------------
    def _project(self, copy_id, token):
        project = self._resources.load(copy_id)
        if self._resources.token_of(project) != token:
            raise Refused("changed")
        return project

    @staticmethod
    def _skin(project, folder):
        """(hero folder, hero id, slot) of a hero skin in the copy."""
        found = next((s for f in project.files if (s := _set_of(f.path)) and s[1] == folder), None)
        if found is None:
            raise Refused("file_missing", folder)
        if found[0] != "HERO":
            raise Refused("not_a_skin", folder)
        return folder.rpartition("/")[0], found[2], found[3]

    @staticmethod
    def _inside(project, folder):
        return [f for f in project.files if f.path.startswith(folder + "/")]

    @staticmethod
    def _hero_folder(files, hero):
        """Where the copy already keeps this hero (it may be under a DLC folder), else heroes/<id>."""
        pattern = re.compile(r"((?:.+/)?heroes/" + re.escape(hero) + r")/.+", re.I)
        found = sorted({m[1] for f in files if (m := pattern.fullmatch(f.path))})
        return found[0] if len(found) == 1 else f"heroes/{hero}"

    @staticmethod
    def _target(home, slot):
        if slot not in SLOTS:
            raise Refused("bad_slot", str(slot))
        return f"{home}/{home.rsplit('/', 1)[-1]}_{slot}"

    def _free_target(self, files, home, slot):
        target = self._target(home, slot)
        if any(f.path.casefold().startswith(target.casefold() + "/") for f in files):
            raise Refused("slot_taken", slot)
        return target

    @staticmethod
    def _slot_notes(slot):
        return [("ORIGINAL_SLOT" if slot in ORIGINAL_SLOTS else "SLOT_UNVERIFIED", (slot,))]

    @staticmethod
    def _named(project, names, skip):
        """Files outside the skin, or named inside it, that spell out the old folder name."""
        words = [n.rsplit("/", 1)[-1].casefold() for n in names]
        out = []
        for f in project.files:
            name = f.path.rsplit("/", 1)[-1].casefold()
            text = f.content.lower() if f.path not in skip and not _is_png(f.path) else b""
            if any((f.path in skip and w in name) or w.encode() in text for w in words):
                out.append(f.path)
        return tuple(out)

    @staticmethod
    def _new_file(path, content):
        try:
            return WorkspaceFile(uuid4(), path, content)
        except ValueError as error:
            raise Refused("bad_path", path) from error

    @staticmethod
    def _recoloured(files, edit):
        """({path: new bytes}, images left as they were). Crop and size never apply to a whole skin."""
        if edit is None:
            return {}, ()
        if edit.crop is not None or edit.size is not None:
            raise ValueError("only colours can be changed for a whole skin")
        if edit == ImageEdit():
            return {}, ()
        images = [f for f in files if _is_png(f.path)]

        def one(f):
            try:
                return edit_png(f.content, edit)
            except ImageToolMissing as error:
                raise Refused("no_image_tool") from error
            except ValueError:
                return None                        # too large or 16-bit: kept and named in the warning

        with ThreadPoolExecutor(WORKERS) as pool:
            results = list(pool.map(one, images))
        return ({f.path: raw for f, raw in zip(images, results) if raw is not None},
            tuple(f.path for f, raw in zip(images, results) if raw is None))

    def _change(self, action, project, folder, target, count, warnings, files):
        try:
            files = validated_files(files)
        except ValueError as error:
            raise Refused("bad_path", target or folder) from error
        if sum(len(f.content) for f in files) > MAX_COPY_BYTES:
            raise Refused("too_large", target or folder)
        return SkinChange(action, project.workspace_id if project else uuid4(),
            self._resources.token_of(project) if project else None, folder, target, count, tuple(warnings), files)


def _skin_files(root):
    """([(path, size)], names left out) under the picked folder. Links are not followed."""
    if not root.is_dir() or root.is_symlink():
        raise Refused("file_missing", root.name)
    found, left_out = [], []

    def failed(error):
        raise Refused("unreadable", root.name) from error

    for folder, folders, names in os.walk(root, onerror=failed):
        folders[:] = [n for n in folders if not _is_link(Path(folder, n))]
        for name in names:
            path = Path(folder, name)
            relative = path.relative_to(root).as_posix()
            if _is_link(path) or path.suffix.casefold() not in SKIN_TYPES:
                left_out.append(relative)
                continue
            try:
                found.append((path, path.stat().st_size))
            except OSError as error:
                raise Refused("unreadable", relative) from error
            if len(found) > MAX_SKIN_FILES:
                raise Refused("too_large", root.name)
    return sorted(found), tuple(sorted(left_out))


def _is_link(path):
    return path.is_symlink() or path.is_junction()


def _own_animation(root):
    """Skeletons the skin's mod gives the hero as a whole, <hero>/anim/*.skel; effects do not count.

    Only a folder below a project.xml is a mod. The game's own folders hold these files for every hero.
    """
    try:
        if not any((folder / "project.xml").is_file() for folder in root.parents[1:MOD_DEPTH]):
            return ()
        return tuple(sorted(f"{p.parent.name}/{p.name}" for p in root.parent.glob("*/*.skel")
            if p.parent != root and p.parent.name.casefold() != "fx"))
    except OSError:
        return ()
