"""Tools > Mod Builder > Overwrite Package (data.overwrite_export): changes made outside the game's ``mods`` folder.

Some packs ask the user to copy files over the game installation. ``plan`` compares such a pack with
the registered original game and says what it would change; ``write`` makes one of two results in a
new folder:

* ``overwrite`` - only the files that differ, the originals they replace, the list of files that did
  not exist before and a guide. The user copies the files; nothing here writes to the game.
* ``mod`` - the same files as an ordinary mod, which can be switched off again.

``status`` compares an earlier result with the game: applied, back to the original, or in between.
Rules and assumptions: docs/architecture/OVERWRITE-PACKAGE-20261223.md.
"""
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
from uuid import UUID, uuid4

from dd_viewer.backend.discovery.sources import WHOLE_GAME
from dd_viewer.backend.services.modding import mod_builder as mb
from dd_viewer.backend.services.modding import mod_merge as mm
from dd_viewer.backend.settings.ui_layout_storage import _check_root
from dd_viewer.backend.settings.workspace_export import _write, refuse_reason
from dd_viewer.shared.models.dlc_package import suggest_name
from dd_viewer.shared.models.overwrite_package import KINDS, MOD, OVERWRITE, ROUTE

FOLDER = "exports"
FILES, BACKUP = "1_overwrite", "2_restore"
NEW_LIST, GUIDE_NAME, MANIFEST = "3_new_files.txt", "README_덮어쓰기.txt", "manifest.json"
MAX_FILES = 20_000
MAX_DEPTH = 3
# Never handed on: a DLL mod has its own loader and rules, and a pack's tools are not game content.
PROGRAMS = (".exe", ".dll", ".bat", ".cmd", ".com", ".ps1", ".vbs", ".js", ".msi", ".scr", ".sys", ".lnk", ".reg")
LEFTOVERS = (".7z", ".zip", ".rar", ".bak", ".original", ".psd", ".tmp", ".url")
# Read before the mods are known, so a mod may not reach them (static analysis, not confirmed in a game).
EARLY = ("fe_flow/", "fonts/", "cursors/", "shared/resource_manager")
_DLC = re.compile(r"dlc/[0-9]+_[^/]+/(?:features/[^/]+/)?(?=.)", re.I)

GUIDE = """DD Viewer 덮어쓰기 묶음 / Overwrite Package
==========================================

이름: {title}
바뀌는 원본 파일: {changed}개    새로 생기는 파일: {new}개

이 묶음은 게임 설치 폴더의 파일을 바꿉니다. 게임 안에서 끌 수 없습니다.

넣기 전에
- 게임을 끄고, 가능하면 게임 폴더 전체를 다른 곳에 복사해 그 사본에서 먼저 확인하세요.
- 2_restore 폴더는 이 묶음을 만들 때 게임에 있던 파일입니다. 지우지 말고 보관하세요.

넣는 방법
1. 1_overwrite 폴더 안의 내용을 게임 설치 폴더에 복사하고, 같은 파일은 덮어씁니다.
2. 같은 파일을 가진 모드나 DLC가 켜져 있으면 그쪽 파일이 쓰입니다.

되돌리는 방법
1. 2_restore 폴더 안의 내용을 게임 설치 폴더에 복사해 덮어씁니다.
2. 3_new_files.txt에 적힌 파일을 게임 폴더에서 지웁니다. 게임을 다시 설치하거나 Steam에서
   파일 검사를 해도 이 파일들은 남을 수 있습니다.
3. 프로그램의 덮어쓰기 묶음 화면에서 '적용 상태 확인'을 누르면 남은 파일을 볼 수 있습니다.

주의
- 게임 업데이트나 Steam의 파일 검사는 바꾼 파일을 원본으로 되돌립니다.
- 2_restore에는 게임 원본이 들어 있으므로 이 폴더를 다른 사람에게 주지 마세요. 다른 사람이 만든
  파일도 원작자 허락 없이 배포하지 마세요.

Copy the content of 1_overwrite into the game folder. To undo it, copy the content of 2_restore back
and delete the files listed in 3_new_files.txt. The program never writes to the game folder. Do not
share 2_restore: it holds original game files.
"""


class OverwriteRefused(ValueError):
    def __init__(self, reason, detail=""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason, self.detail = reason, detail


class Tree:
    """File lookup below one folder: ignores letter case, never follows links, lists a folder once."""

    def __init__(self, root):
        self.root, self.known = Path(root), {}

    def names(self, folder):
        if folder not in self.known:
            rows = {}
            try:
                with os.scandir(folder) as entries:
                    for e in entries:
                        info = e.stat(follow_symlinks=False)
                        if not (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400):
                            rows[e.name.lower()] = (e.name, e.is_dir(follow_symlinks=False))
            except OSError:
                pass
            self.known[folder] = rows
        return self.known[folder]

    def find(self, path):
        here, parts = self.root, path.lower().split("/")
        for i, part in enumerate(parts):
            name, is_folder = self.names(here).get(part, (None, False))
            if name is None or is_folder is (i == len(parts) - 1):
                return None
            here = here / name
        return here

    def folders(self, folder):
        found = self.root
        for part in filter(None, folder.split("/")):
            name, is_folder = self.names(found).get(part.lower(), (None, False))
            if not is_folder:
                return []
            found = found / name
        return [found / name for name, is_folder in self.names(found).values() if is_folder]


@dataclass
class Entry:
    path: str            # as it is written into the result
    size: int
    sha256: str
    reader: object
    original: Path | None = None
    original_sha256: str | None = None
    original_size: int = 0


@dataclass
class OverwritePlan:
    kind: str
    title: str
    source: str
    files: dict = field(default_factory=dict)      # lower path -> Entry; only files that change something
    same: int = 0
    findings: list = field(default_factory=list)

    @property
    def ok(self):
        return not any(f["level"] == "error" for f in self.findings)

    def add(self, level, code, paths=(), count=None):
        self.findings.append({"level": level, "code": code, "count": len(paths) if count is None else count,
                              "paths": list(paths)})

    @property
    def digest(self):
        h = sha256(f"{self.kind}\0{self.title}".encode())
        for low in sorted(self.files):
            e = self.files[low]
            h.update(f"\0{e.path}\0{e.sha256}\0{e.original_sha256}".encode())
        return h.hexdigest()

    def as_dict(self):
        rows = [self.files[low] for low in sorted(self.files)]
        areas = {}
        for e in rows:
            row = areas.setdefault(mb.feature_of(e.path).split(":")[0], [0, 0])
            row[e.original is None] += 1
        return {"ok": self.ok, "kind": self.kind, "title": self.title, "source": self.source, "digest": self.digest,
                "findings": self.findings, "same": self.same, "size": sum(e.size for e in rows),
                "changed": sum(e.original is not None for e in rows), "new": sum(e.original is None for e in rows),
                "areas": [{"area": a, "changed": c, "new": n} for a, (c, n) in sorted(areas.items(), key=lambda r: -sum(r[1]))],
                "files": [{"path": e.path, "size": e.size, "state": "changed" if e.original else "new"} for e in rows]}


def file_digest(path):
    with open(path, "rb") as stream:
        h = sha256()
        while block := stream.read(1024 * 1024):
            h.update(block)
    return h.hexdigest()


# ------------------------------------------------------------------ input

@dataclass
class Package:
    title: str
    files: dict = field(default_factory=dict)      # lower path -> (path, size, digest(), reader())
    programs: list = field(default_factory=list)
    leftovers: list = field(default_factory=list)
    unknown: list = field(default_factory=list)
    mods: list = field(default_factory=list)       # mod folders the pack also holds
    is_mod: bool = False

    def take(self, path, size, digest, reader):
        low = path.lower()
        if low.endswith(PROGRAMS):
            self.programs.append(path)
        elif mb._skip(path) or low.endswith(LEFTOVERS):
            self.leftovers.append(path)
        elif low.split("/")[0] not in mb.CONTENT_FOLDERS or "/" not in low:
            self.unknown.append(path)
        else:
            self.files.setdefault(low, (path, size, digest, reader))


def package_root(picked):
    """The folder laid out like the game: ``picked`` itself or the only such folder a few levels below."""
    level = [Path(picked)]
    for _ in range(MAX_DEPTH):
        found = [p for p in level if {n for n, (_, d) in Tree(p).names(p).items() if d} & mb.CONTENT_FOLDERS]
        if found:
            if len(found) > 1:
                raise OverwriteRefused("several_packages", ", ".join(p.name for p in found[:5]))
            return found[0]
        if any("_windows" in Tree(p).names(p) for p in level):
            raise OverwriteRefused("programs_only", str(picked))
        level = [c for p in level for c in Tree(p).folders("") if c.name.lower() != "mods"]
    raise OverwriteRefused("not_a_package", str(picked))


def _whole_game(folder):
    """A pack may bring a game program or a changed crusader too; only the game itself has nearly every folder."""
    held = {n for n, (_, is_folder) in Tree(folder).names(Path(folder)).items() if is_folder} & mb.CONTENT_FOLDERS
    return mb.is_game_folder(folder) and len(held) >= WHOLE_GAME


def open_package(picked):
    picked = Path(picked)
    if not picked.is_absolute() or not picked.is_dir():
        raise OverwriteRefused("folder_missing", str(picked))
    if _whole_game(picked):
        raise OverwriteRefused("game_folder", str(picked))
    root = package_root(picked)
    if _whole_game(root):
        raise OverwriteRefused("game_folder", str(root))
    pack = Package(root.name, is_mod=(root / "project.xml").is_file(), mods=Tree(root).folders("mods"))
    count = 0
    for folder, names, files in os.walk(root, followlinks=False):
        here = Path(folder)
        names[:] = sorted(n for n in names if not mb._is_link(here / n) and not n.startswith(".")
                          and not (here == root and n.lower() == "mods"))
        for name in sorted(files):
            path = here / name
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                continue
            count += 1
            if count > MAX_FILES:
                raise OverwriteRefused("too_many_files", str(root))
            pack.take(path.relative_to(root).as_posix(), info.st_size, lambda path=path: file_digest(path), path.read_bytes)
    return pack


def open_saved(project):
    pack = Package(mb.open_saved(project).title, is_mod=True)
    for f in project.files:
        pack.take(f.path, len(f.content), lambda raw=f.content: sha256(raw).hexdigest(), lambda raw=f.content: raw)
    return pack


# ------------------------------------------------------------------ checks

def _monsters(root):
    """Lower-case ids of the monsters defined below ``root``/monsters."""
    return {name[:-len(".info.darkest")].lower() for _, _, files in os.walk(Path(root) / "monsters")
            for name in files if name.lower().endswith(".info.darkest")}


def _summoned(raw):
    try:
        text = mb._text(raw)
    except ValueError:
        return set()
    return {t.strip('"') for kind, line in mm.darkest_lines(text) if kind for t in mm._mash_types(line)} - {""}


def _check_monsters(plan, pack, game, mods):
    """Enemy groups that name a monster the game does not have: only a mod can supply it."""
    wanted = {}
    for low, e in plan.files.items():
        if not mm.is_mash(low):
            continue
        before = _summoned(e.original.read_bytes()) if e.original else set()
        for monster in _summoned(e.reader()) - before:
            wanted.setdefault(monster.lower(), (monster, []))[1].append(e.path)
    if not wanted:
        return
    have = _monsters(game)
    for dlc in Tree(game).folders("dlc"):
        have |= _monsters(dlc)
        for feature in Tree(dlc).folders("features"):
            have |= _monsters(feature)
    have |= {low.rsplit("/", 1)[-1][:-len(".info.darkest")] for low in pack.files
             if "monsters/" in low and low.endswith(".info.darkest")}
    wanted = {k: v for k, v in wanted.items() if k not in have}
    supply = {}
    for mod in mods if wanted else ():
        for monster in _monsters(mod) & wanted.keys():
            supply.setdefault(monster, Path(mod).name)
    needs = Counter(supply.values())
    if needs:
        plan.add("warning", "monsters_from_mod", [f"{name} ({n})" for name, n in needs.most_common()], sum(needs.values()))
    missing = sorted(f"{name} ← {sorted(files)[0]}" for key, (name, files) in wanted.items() if key not in supply)
    if missing:
        plan.add("warning", "monsters_missing", missing)


def _reads(raw):
    try:
        mm.load_json(mb._text(raw))
    except ValueError:
        return False
    return True


def _check_syntax(plan):
    """A replaced original that this reader refuses as well says nothing about the new file."""
    broken = [e.path for low, e in plan.files.items() if low.endswith(".json") and not _reads(e.reader())
              and (e.original is None or _reads(e.original.read_bytes()))]
    if broken:
        plan.add("warning", "broken_json", sorted(broken))


def _check_hidden(plan, pack, game, mods):
    """The game reads original -> DLC -> mods, so a later copy of the same path is the one in effect."""
    plain = [e.path for e in plan.files.values() if not e.path.lower().startswith("dlc/")]
    installed = [(d.name, t) for d in Tree(game).folders("dlc") for t in (d, *Tree(d).folders("features"))]
    trees = [(name, Tree(root)) for name, root in installed]
    hidden = sorted({f"{p} ← {name}" for name, tree in trees for p in plain if tree.find(p)})
    if hidden and plan.kind == OVERWRITE:
        plan.add("info", "hidden_by_dlc", hidden)
    inside = [(p.name, Tree(p)) for p in pack.mods]
    twice, differs = [], []
    for low, e in sorted(plan.files.items()):
        for name, tree in inside:
            found = tree.find(e.path)
            if found:
                equal = found.stat().st_size == e.size and file_digest(found) == e.sha256
                (twice if equal else differs).append(f"{e.path} ← {name}")
                break
    if twice:
        plan.add("info", "already_in_pack_mod", twice)
    if differs:
        plan.add("warning", "other_in_pack_mod", differs)
    hidden = sorted({f"{e.path} ← {Path(m).name}" for m in mods for tree in [Tree(m)]
                     for e in plan.files.values() if tree.find(e.path)})
    if hidden:
        plan.add("info", "hidden_by_mod", hidden)


def _as_mod(plan):
    """DLC files go to the path they have inside the DLC, which is how a mod changes them."""
    moved, clash, files = [], [], {}
    for low, e in sorted(plan.files.items()):  # dlc/ sorts among the others; it wins below either way
        inner = _DLC.sub("", e.path, count=1)
        if inner == e.path:
            old = files.get(low)
            if old is None:
                files[low] = e
            elif old.sha256 != e.sha256:
                clash.append(e.path)
            continue
        moved.append(e.path)
        old = files.get(inner.lower())
        if old is not None and old.sha256 != e.sha256:
            clash.append(inner)
        e.path = inner
        files[inner.lower()] = e
    plan.files = files
    if moved:
        plan.add("info", "dlc_paths_moved", moved)
    if clash:
        plan.add("warning", "dlc_paths_clash", sorted(set(clash)))


def build(pack, game, *, kind=OVERWRITE, title="", mods=()):
    """OverwritePlan of ``pack`` against the game folder. Reads only."""
    if kind not in KINDS:
        raise OverwriteRefused("bad_kind", str(kind))
    plan = OverwritePlan(kind, title.strip() or pack.title, pack.title)
    tree = Tree(game)
    for low, (path, size, digest, reader) in pack.files.items():
        original, here = tree.find(path), digest()
        before = file_digest(original) if original else None
        if before == here:
            plan.same += 1
            continue
        plan.files[low] = Entry(path, size, here, reader, original, before, original.stat().st_size if original else 0)
    if not plan.files:
        plan.add("error", "already_the_same" if plan.same else "empty_package")
    if pack.programs:
        plan.add("warning", "programs_left_out", sorted(pack.programs))
    if pack.unknown:
        plan.add("info", "unknown_left_out", sorted(pack.unknown))
    if pack.leftovers:
        plan.add("info", "leftovers_left_out", sorted(pack.leftovers))
    if plan.same:
        plan.add("info", "same_left_out", count=plan.same)
    if pack.mods:
        plan.add("info", "pack_mods_left_out", [p.name for p in pack.mods])
    empty = sorted(e.path for e in plan.files.values() if e.size == 0)
    if empty:
        plan.add("warning", "empty_files", empty)
    _check_syntax(plan)
    _check_monsters(plan, pack, game, mods)
    _check_hidden(plan, pack, game, mods)
    early = sorted(e.path for low, e in plan.files.items() if low.startswith(EARLY))
    if kind == MOD:
        if early:
            plan.add("warning", "mod_may_not_reach", early)
        _as_mod(plan)
    elif plan.files:
        if pack.is_mod:
            plan.add("info", "already_a_mod")
        elif not early:
            plan.add("info", "mod_would_do")
        else:
            plan.add("info", "mod_would_do_for_rest", early, len(plan.files) - len(early))
        plan.add("warning", "changes_the_game")
    return plan


# ------------------------------------------------------------------ service

def result_folder(destination, app_root, forbidden=(), source=None):
    """The folder a result goes into: the picked one, or the program's exports folder. Never inside a
    ``forbidden`` folder or the ``source`` folder; a picked folder may not hold a forbidden one either."""
    if destination:
        here = Path(destination)
        reason = refuse_reason(here, forbidden)
        if reason is None and any(mb.is_game_folder(p) for p in (here, *here.parents)):
            reason = "game_folder"
        if reason:
            raise OverwriteRefused(reason, str(here))
        if not here.is_dir():
            raise OverwriteRefused("folder_missing", str(here))
        here = here.resolve()
    elif app_root is None:
        raise OverwriteRefused("no_app_data")
    else:
        here = (_check_root(Path(app_root)) / FOLDER).resolve()
    for other in (*([source] if source else []), *forbidden):
        if here.is_relative_to(Path(other).resolve()):
            raise OverwriteRefused("source_or_program_folder", str(here))
    return here


class OverwritePackageService:
    """Commands with JSON-able arguments."""

    def __init__(self, saves=None, app_root=None, forbidden=()):
        self.saves, self.app_root, self.forbidden = saves, app_root, tuple(forbidden)

    def saved_copies(self):
        return mb.ModBuilderService(self.saves).saved_copies()

    def _open(self, source):
        if source.get("kind") != "saved":
            return open_package(source.get("path") or "")
        try:
            project = self.saves.get(UUID(source.get("id") or "")) if self.saves is not None else None
        except ValueError:
            project = None
        if project is None:
            raise OverwriteRefused("saved_missing")
        return open_saved(project)

    @staticmethod
    def _game(game):
        if not game:
            raise OverwriteRefused("no_game")
        if not mb.is_game_folder(game):
            raise OverwriteRefused("not_the_game", str(game))
        return Path(game)

    def _build(self, source, game, options):
        game = self._game(game)
        mods = options.pop("mods", ())
        own = Path(source["path"]).resolve() if source.get("kind") == "folder" and source.get("path") else None
        if own is not None and own == game.resolve():
            raise OverwriteRefused("game_folder", str(own))
        return build(self._open(source), game, mods=[m for m in mods if own is None or Path(m).resolve() != own], **options)

    def plan(self, source, *, game=None, **options):
        try:
            return {"refused": None, "plan": self._build(source, game, dict(options)).as_dict()}
        except (OverwriteRefused, mb.BuildRefused) as error:
            return {"refused": error.reason, "detail": error.detail, "plan": None}
        except OSError as error:
            return {"refused": "unreadable", "detail": error.strerror or str(error), "plan": None}

    def write(self, source, digest, *, game=None, accepted=False, destination=None, forbidden=(), clock=None, **options):
        """approved_write: only the previewed plan, into a new folder, complete or not at all."""
        try:
            if accepted is not True:
                raise OverwriteRefused("not_confirmed")
            plan = self._build(source, game, dict(options))
            if not plan.ok:
                raise OverwriteRefused("has_errors")
            if plan.digest != digest:
                raise OverwriteRefused("changed_since_preview")
            base = result_folder(destination, self.app_root, (*self.forbidden, *forbidden, game),
                                 source["path"] if source.get("kind") == "folder" else None)
            stamp = (clock or (lambda: datetime.now(timezone.utc)))()
            name = suggest_name(plan.title) if suggest_name(plan.title) != "my_dlc" else "package"
            final = base / f"{stamp:%Y%m%d-%H%M%S}_{plan.kind}_{name}"
            if final.exists():
                raise OverwriteRefused("already_exists", str(final))
            base.mkdir(parents=True, exist_ok=True)
            need = sum(e.size + (e.original_size if plan.kind == OVERWRITE else 0) for e in plan.files.values())
            if shutil.disk_usage(base).free < need:
                raise OverwriteRefused("no_space", f"{need / 1048576:.0f} MB")
            _fill(base, final, plan, name, stamp)
        except (OverwriteRefused, mb.BuildRefused) as error:
            return {"refused": error.reason, "detail": error.detail, "folder": None}
        except OSError as error:
            return {"refused": "io", "detail": error.strerror or str(error), "folder": None}
        return {"refused": None, "folder": str(final), "kind": plan.kind, "files": len(plan.files)}

    def status(self, folder, *, game=None):
        """Compare an earlier overwrite result with the game as it is now."""
        try:
            tree = Tree(self._game(game))
            rows = _manifest_rows(Path(folder))
        except OverwriteRefused as error:
            return {"refused": error.reason, "detail": error.detail}
        out = {"applied": [], "original": [], "other": []}
        for path, new, old in rows:
            found = tree.find(path)
            now = file_digest(found) if found else None
            out["applied" if now == new else "original" if now == old else "other"].append(path)
        out["left_new"] = [path for path, _, old in rows if old is None and tree.find(path)]
        state = "applied" if len(out["applied"]) == len(rows) else "original" if len(out["original"]) == len(rows) else "mixed"
        return {"refused": None, "state": state, "total": len(rows), **out}


def _manifest_rows(folder):
    """[(path, sha256, original sha256 or None)] of a result made here."""
    try:
        value = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
        if value["kind"] != OVERWRITE or not value["files"]:
            raise ValueError("kind")
        rows = [(r["path"], r["sha256"], r["original_sha256"]) for r in value["files"]]
        if any(not isinstance(p, str) or ".." in p.split("/") for p, _, _ in rows):
            raise ValueError("path")
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise OverwriteRefused("not_a_result", str(folder)) from error
    return rows


def _checked(raw, digest, path):
    if sha256(raw).hexdigest() != digest:
        raise OverwriteRefused("changed_since_preview", path)
    return raw


def _fill(base, final, plan, name, stamp):
    temp = base / f".tmp-{uuid4().hex}"
    temp.mkdir()
    try:
        top, rows = FILES if plan.kind == OVERWRITE else name, []
        for _, e in sorted(plan.files.items()):
            _write(temp, f"{top}/{e.path}", _checked(e.reader(), e.sha256, e.path))
            if plan.kind == OVERWRITE and e.original:
                _write(temp, f"{BACKUP}/{e.path}", _checked(e.original.read_bytes(), e.original_sha256, e.path))
            rows.append({"path": e.path, "size": e.size, "sha256": e.sha256, "original_sha256": e.original_sha256})
        if plan.kind == OVERWRITE:
            new = [r["path"] for r in rows if r["original_sha256"] is None]
            _write(temp, NEW_LIST, ("\r\n".join(new) + "\r\n" if new else "").encode("utf-8-sig"))
            _write(temp, GUIDE_NAME, GUIDE.format(title=plan.title, changed=len(rows) - len(new), new=len(new)).encode("utf-8-sig"))
        else:
            about = f"Made with DD Viewer from files meant to overwrite the game: {plan.source}."
            _write(temp, f"{top}/project.xml", mb._project_xml(plan.title, "whole", [plan.source], about))
        manifest = {"schema": 1, "kind": plan.kind, "title": plan.title, "source": plan.source,
                    "exported_at": stamp.isoformat(timespec="seconds"), "findings": plan.findings, "files": rows}
        _write(temp, MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=2).encode())
        os.replace(temp, final)
    except BaseException:
        shutil.rmtree(temp, ignore_errors=True)
        raise


def _command(name):
    return lambda service, **kw: getattr(service, name)(**kw)


COMMANDS = {
    "mod.overwrite.plan": {"handler": _command("plan"), "access": "read"},
    "mod.overwrite.status": {"handler": _command("status"), "access": "read"},
    "mod.overwrite.write": {"handler": _command("write"), "access": "approved_write"},
}
ADDRESS = f"dd1://{ROUTE}"
