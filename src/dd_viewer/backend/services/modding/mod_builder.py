"""Mod Builder (Tools > Mod Builder): combine several mods into one new mod.

Inputs are mod folders (read only) and saved Workspace copies. ``plan`` reads them, merges the
overlapping files and reports every conflict; ``save`` repeats the plan and stores the result as
a saved Workspace copy, which Data Files > Export Mod checks and writes out. Nothing here writes
to a game, mod or Save folder.

Two kinds of result:

* ``patch`` - only the overlapping files. The original mods stay installed and the patch goes
  above them in the in-game mod list.
* ``whole`` - every picked file of every mod in one self-contained mod.

Whether a set of mods *may* be combined (load order, missing references and so on) is the Mod
Manager's check; this module only reports what its own merge had to decide.
"""
from collections import Counter
from dataclasses import dataclass, field
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
from uuid import UUID, uuid4
from xml.sax.saxutils import escape

from dd_viewer.backend.discovery.scanner import classify
from dd_viewer.backend.discovery.sources import LINUX_PROGRAMS
from dd_viewer.backend.parser.formats import parse_bytes
from dd_viewer.backend.services.modding import mod_merge as mm
from dd_viewer.backend.settings.workspace_export import file_problem
from dd_viewer.backend.settings.workspace_save_storage import SavedProject, now
from dd_viewer.backend.settings.work_history import note_kind
from dd_viewer.backend.workspace.serializer import LexicalSerializer, is_string_table
from dd_viewer.shared.models.home_overview import CREATED, MERGED
from dd_viewer.shared.models.mod_builder import EXPORT_ROUTE, MAX_MODS, MODES, NUMERIC, ROUTE
from dd_viewer.shared.models.mod_rules import SHARED_LISTS
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

MAX_TEXT = 8 * 1024 * 1024
MAX_FILES = 20_000
MAX_CONTENT = 64 * 1024 * 1024  # a saved copy is one file of at most 96 MB after encoding
README = "MERGE_README.txt"
# Files that describe the source package itself and never belong in the combined mod.
PACKAGE_FILES = frozenset(("project.xml", "modfiles.txt", "preview_icon.png", "manifest.json", "desktop.ini",
                           "thumbs.db", ".ds_store", "steam_appid.txt", README.lower()))
CONTENT_FOLDERS = frozenset(("activity_log", "audio", "campaign", "colours", "curios", "cursors", "dlc", "dungeons",
                             "effects", "fe_flow", "fonts", "fx", "game_over", "heroes", "inventory", "loading_screen",
                             "localization", "loot", "maps", "modes", "monsters", "overlays", "panels", "props", "raid",
                             "raid_results", "scripts", "scrolls", "shaders", "shared", "trinkets", "upgrades", "video"))
_PATCH = b"Place it ABOVE:"  # written by _project_xml; the mod check knows a merge patch by it too
_TITLE = re.compile(r"<Title>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</Title>", re.S | re.I)

# Additive files the game reads by suffix: the same id in two files keeps the last one read.
OFFICIAL_DLC = frozenset(("580100", "702540", "735730", "1117860", "4964110"))
# Camping skills are left out: a repeated skill id there adds hero classes (official DLC does it).
# Trinket rarities are left out: the game keeps the first one.
ID_TABLES = ((".buffs.json", "buffs"), (".entries.trinkets.json", "entries"), ("quirk_library.json", "quirks"),
             (".upgrades.json", "trees"))


class BuildRefused(ValueError):
    def __init__(self, reason, detail=""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason, self.detail = reason, detail


# ------------------------------------------------------------------ inputs

def feature_of(path):
    """Which feature a file belongs to, from its folder only."""
    parts = path.lower().split("/")
    if parts[0] == "dlc" and len(parts) > 2:
        parts = parts[2:]
    name, head = parts[-1], parts[0]
    if head in ("heroes", "monsters", "dungeons") and len(parts) > 2:
        return {"heroes": "hero", "monsters": "monster", "dungeons": "dungeon"}[head] + ":" + parts[1]
    if head == "upgrades" and "heroes" in parts[:-1]:
        return "hero:" + name.split(".")[0]
    if parts[:3] == ["campaign", "town", "buildings"] and len(parts) > 4:
        return "building:" + parts[3]
    if head == "curios":
        return "curio"
    if "trinket" in path.lower():
        return "trinket"
    if parts[:2] in (["shared", "quirk"], ["shared", "trait"], ["shared", "disease"]):
        return "quirk"
    if head == "effects" or parts[:2] == ["shared", "buffs"]:
        return "effect"
    if parts[:2] == ["raid", "camping"]:
        return "camping"
    if parts[:2] == ["campaign", "town_events"]:
        return "event"
    if parts[:2] == ["campaign", "quest"]:
        return "quest"
    return {"localization": "localization", "audio": "audio", "video": "audio", "fx": "fx", "colours": "colour",
            "scripts": "rule", "shared": "rule", "panels": "interface", "overlays": "interface", "fonts": "interface",
            "cursors": "interface", "loading_screen": "interface", "fe_flow": "interface"}.get(head, "other")


@dataclass
class ModFiles:
    """One input: relative path (as written) -> how to read it."""
    name: str
    files: dict = field(default_factory=dict)  # lower path -> (path, size, reader)
    title: str = ""
    patch: bool = False  # a merge patch made for other mods; it holds their content already

    def read(self, low):
        return self.files[low][2]()


def _skip(path):
    low = path.lower()
    return "/" not in low and (low in PACKAGE_FILES or low.startswith("readme") or low.endswith((".md", ".log")))


def _walk(root):
    """(relative path, Path, size) of regular files; links are never followed."""
    count = 0
    for folder, names, files in os.walk(root, followlinks=False):
        names[:] = sorted(n for n in names if not _is_link(Path(folder) / n) and not n.startswith("."))
        for name in sorted(files):
            path = Path(folder) / name
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                continue
            count += 1
            if count > MAX_FILES:
                raise BuildRefused("too_many_files", str(root))
            yield path.relative_to(root).as_posix(), path, info.st_size


def _is_link(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def is_game_folder(folder):
    folder = Path(folder)
    return any((folder / x).is_file() for x in ("Darkest.exe", "_windows/Darkest.exe", "_windows/win64/Darkest.exe",
                                                "_windows/win32/Darkest.exe", *LINUX_PROGRAMS)) or \
        (folder / "heroes" / "crusader" / "crusader.info.darkest").is_file() and (folder / "shared").is_dir() and \
        not (folder / "project.xml").is_file()


def open_folder(path, name=None):
    root = Path(path)
    if not root.is_absolute() or not root.is_dir():
        raise BuildRefused("folder_missing", str(path))
    if is_game_folder(root):
        raise BuildRefused("game_folder", str(path))
    children = {p.name.lower() for p in root.iterdir()}
    if "project.xml" not in children and not children & CONTENT_FOLDERS:
        # A folder that holds several mods, or something else: never guessed.
        raise BuildRefused("not_a_mod", str(path))
    title, patch = "", False
    if "project.xml" in children:
        text = next(p for p in root.iterdir() if p.name.lower() == "project.xml").read_bytes()[:MAX_TEXT]
        found = _TITLE.search(text.decode("utf-8-sig", errors="replace"))
        title = found[1].strip() if found else ""
        patch = _PATCH in text
    mod = ModFiles(name or title or root.name, title=title or root.name, patch=patch)
    for rel, file, size in _walk(root):
        if not _skip(rel):
            mod.files.setdefault(rel.lower(), (rel, size, file.read_bytes))
    return mod


def open_saved(project, name=None):
    paths = [f.path for f in project.files]
    title = next((m[1].strip() for f in project.files if f.path.lower() == "project.xml"
                  for m in [_TITLE.search(f.content.decode("utf-8-sig", errors="replace"))] if m), "")
    mod = ModFiles(name or title or ", ".join(paths[:2]), title=title)
    for f in project.files:
        if not _skip(f.path):
            mod.files[f.path.lower()] = (f.path, len(f.content), lambda raw=f.content: raw)
    return mod


class Original:
    """The unmodified game folder, read only, one file at a time and ignoring letter case.

    A mod changes a DLC file by shipping it at the path it has inside the DLC (campaign/quest/...,
    not dlc/580100_crimson_court/features/crimson_court/campaign/quest/...), so the official DLC
    folders are searched as well. The game reads them after the base game: their copy is the one in
    effect. With several DLC copies the last folder name is assumed to win.
    """

    def __init__(self, root):
        self.root = Path(root) if root else None
        if self.root is not None and not is_game_folder(self.root):
            raise BuildRefused("not_the_game", str(root))
        self._names = {}
        self._roots = [self.root, *self._dlc_roots()] if self.root is not None else []

    def _dlc_roots(self):
        folder = self.root / "dlc"
        out = []
        for dlc in sorted(folder.iterdir(), key=lambda p: p.name) if folder.is_dir() else ():
            if dlc.name.split("_")[0] in OFFICIAL_DLC and dlc.is_dir():
                out.append(dlc)
                parts = dlc / "features"
                out += sorted((p for p in parts.iterdir() if p.is_dir()), key=lambda p: p.name) if parts.is_dir() else []
        return out

    def _find(self, root, low):
        here, real = root, []
        for part in low.split("/"):
            if here not in self._names:
                self._names[here] = {p.name.lower(): p.name for p in here.iterdir()} if here.is_dir() else {}
            name = self._names[here].get(part)
            if name is None:
                return None
            here = here / name
            real.append(name)
        return ("/".join(real), here) if here.is_file() else None

    def copies(self, low):
        """[(path as the game writes it, bytes)] of the base game and every DLC, the one in effect last."""
        # raid_settings.json is joined key by key, so a DLC copy does not replace the base game's.
        roots = self._roots[:1] if mm.is_engine_merged(low) else self._roots
        found = [hit for root in roots if (hit := self._find(root, low))]
        return [(real, file.read_bytes()) for real, file in found]

    def read(self, low):
        """(path as the game writes it, bytes) or (None, None)."""
        have = self.copies(low)
        return have[-1] if have else (None, None)


# ------------------------------------------------------------------ plan

@dataclass
class Plan:
    mode: str
    title: str
    mods: tuple
    files: dict  # path -> bytes
    rows: list
    merge: mm.Merge
    aligned: list
    blocked: list
    original: bool

    @property
    def digest(self):
        h = sha256()
        for path in sorted(self.files):
            h.update(path.encode() + b"\0" + sha256(self.files[path]).digest())
        return h.hexdigest()

    def as_dict(self):
        size = sum(len(x) for x in self.files.values())
        return {"mode": self.mode, "title": self.title, "mods": list(self.mods), "digest": self.digest,
                "original_used": self.original, "files": self.rows, "size": size, "too_large": size > MAX_CONTENT,
                "conflicts": self.merge.conflicts, "restored": self.merge.restored, "joined": self.merge.joined,
                "notes": self.merge.notes, "aligned": self.aligned,
                "blocked": [{"file": p, "reason": r} for p, r in self.blocked]}


def _text(raw):
    if len(raw) > MAX_TEXT:
        raise ValueError("text file too large")
    return raw.decode("utf-8-sig")


def _merge_text(merge, path, base, versions):
    """Merged text of one file, or None when some version cannot be read as its format."""
    try:
        texts = [(n, _text(raw)) for n, raw in versions]
        original = mm.MISSING if base is None else _text(base)
        if mm.is_mash(path):
            return merge.mash(path, original, texts)
        if path.lower().endswith(".darkest"):
            return merge.darkest(path, original, texts)
        if mm.is_table(path):
            return merge.table(path, original if base is None else mm.load_table(original),
                               [(n, mm.load_table(t)) for n, t in texts])
        loaded = []
        for n, t in texts:
            value, notes = mm.load_json(t)
            loaded.append((n, value))
            for code in notes:
                merge.note(path, code, mod=n)
        parsed = original if base is None else mm.load_json(original)[0]
        if mm.is_engine_merged(path) and all(isinstance(v, dict) and all(
                isinstance(t, list) and all(isinstance(r, dict) and "key" in r for r in t) for t in v.values())
                for v in [*(v for _, v in loaded), *([parsed] if base is not None else [])]):
            return mm.dump_json(merge.engine_json(path, parsed, loaded))
        return merge.json(path, parsed, loaded)
    except (ValueError, SyntaxError, RecursionError, AttributeError, TypeError, KeyError):  # ParseError is a SyntaxError
        return None


def _try_merge(merge, path, base, versions):
    marks = [len(x) for x in (merge.conflicts, merge.restored, merge.joined, merge.notes)]
    text = _merge_text(merge, path, base, versions)
    if text is None:
        for rows, n in zip((merge.conflicts, merge.restored, merge.joined, merge.notes), marks):
            del rows[n:]
        merge.note(path, "unreadable")
        return None
    return text.encode("utf-8")


def _with_missing_entries(merge, path, base, version):
    """One mod's shared list plus the original entries it lacks (it was made from an old edition), or None.

    Whole entries only: a field the mod left out of an entry may be left out on purpose."""
    name, raw = version
    lost = []
    try:
        if path.lower().endswith(".darkest"):
            def records(text):
                return {(k, i): line for k, line in mm.darkest_lines(text) if k and (i := mm.record_id(line))}
            text, have = _text(raw), records(_text(raw))
            more = {key: line for key, line in records(_text(base)).items() if key not in have}
            lost = [i for _, i in more]
            out = text.rstrip("\n") + "\n" + "\n".join(more.values()) + "\n"
        else:
            value, original = mm.load_json(_text(raw))[0], mm.load_json(_text(base))[0]
            for table, rows in original.items():
                mine = value.get(table)
                if not all(isinstance(t, list) and t and all(isinstance(r, dict) and "id" in r for r in t) for t in (rows, mine)):
                    continue
                ids = {r["id"] for r in mine}
                more = [r for r in rows if r["id"] not in ids]
                mine += more
                lost += [f"{table}[{r['id']}]" for r in more]
            out = mm.dump_json(value)
    except (ValueError, RecursionError, AttributeError, TypeError):
        merge.note(path, "unreadable")
        return None
    merge.restored += [{"file": path, "place": place, "mods": [name]} for place in lost]
    return out.encode() if lost else None


def build(mods, *, original=None, mode="patch", title="", keep_base=True, numeric="priority", choices=None,
          excluded=None):
    """mods: [ModFiles] highest priority first; excluded: {mod name: [feature keys]}."""
    if mode not in MODES or numeric not in NUMERIC:
        raise BuildRefused("unknown_option")
    original = original or Original(None)
    # One mod alone: the patch only brings back what its copy of a shared list lacks.
    alone = mode == "patch" and len(mods) == 1
    if not mods or len(mods) > MAX_MODS or (alone and original.root is None):
        raise BuildRefused("mod_count", str(len(mods)))
    names = [m.name for m in mods]
    if len(set(names)) != len(names):
        raise BuildRefused("same_name")
    merge = mm.Merge(keep_base=keep_base, numeric=numeric, choices=choices)
    excluded = {k: frozenset(v) for k, v in (excluded or {}).items()}
    owners = {}
    for mod in mods:
        off = excluded.get(mod.name, frozenset())
        for low, (path, _, _) in mod.files.items():
            if feature_of(path) not in off:
                owners.setdefault(low, []).append(mod)
    files, rows, sizes = {}, [], 0
    for low in sorted(owners):
        have = owners[low]
        if mode == "patch" and len(have) < 2 and not (alone and low in SHARED_LISTS):
            continue
        copies = original.copies(low)
        real, base = copies[-1] if copies else (None, None)
        path = real or have[0].files[low][0]
        versions = [(m.name, m.read(low)) for m in have]
        contents = {raw for _, raw in versions}
        how = "copied"
        if alone:
            out, how = _with_missing_entries(merge, path, base, versions[0]) if keep_base and base is not None else None, "merged"
            if out is None:
                continue
        elif len(contents) == 1:
            if mode == "patch":
                continue
            out = versions[0][1]
        elif mode == "patch" and mm.is_engine_merged(low):
            merge.note(path, "engine_merged", mods=[n for n, _ in versions])
            continue
        else:
            out, how = (_try_merge(merge, path, base, versions) if mm.mergeable(low) else None), "merged"
            if out is None:
                changed = [(n, raw) for n, raw in versions if raw != base] or versions
                how = "picked"
                out = changed[0][1] if len({raw for _, raw in changed}) == 1 else \
                    merge.whole(path, changed, mm.MISSING if base is None else base)
        if copies and all(raw == out for _, raw in copies):
            merge.note(path, "same_as_original")
            if mode == "whole":
                continue
        if mode == "patch" and out == versions[0][1]:
            continue  # the game already uses this version
        files[path] = out
        rows.append({"path": path, "how": how, "mods": [n for n, _ in versions], "original": base is not None,
                     "feature": feature_of(path)})
        sizes += len(out)
    _drop_old_loc2(files, rows, merge)
    aligned = _align(mods, owners, files, original)
    ident = uuid4()
    blocked = []
    inspect = LexicalSerializer(classify=classify, parse=parse_bytes).inspect
    for path in list(files):
        problem = file_problem(inspect, ident, WorkspaceFile(uuid4(), path, files[path]))[0]
        if problem is not None and len(files[path]) <= MAX_TEXT:
            try:
                fixed = mm.repair(path, files[path].decode("utf-8-sig"))
            except UnicodeError:
                fixed = None
            if fixed is not None and file_problem(inspect, ident, WorkspaceFile(uuid4(), path, fixed[0].encode()))[0] is None:
                files[path], problem = fixed[0].encode(), None
                merge.note(path, "syntax_repaired")
                for line in fixed[1]:
                    merge.note(path, "line_repaired", line=line)
        if problem is not None:
            blocked.append((path, problem))
    by_path = {r["path"]: r for r in rows}
    for path in files:
        by_path[path]["size"] = len(files[path])
    title = " ".join((title or "").split()) or " + ".join(names)[:80]
    if files:
        files["project.xml"] = _project_xml(title, mode, names)
        files[README] = _readme(title, mode, names, merge, aligned, original.root is not None)
    return Plan(mode, title, tuple(names), files, rows, merge, aligned, blocked, original.root is not None)


def _drop_old_loc2(files, rows, merge):
    """Export builds <name>_<language>.loc2 from every string table but never replaces a file that is
    there, so a merged table would ship with one mod's old .loc2 and the game would read that one."""
    for table in [r["path"] for r in rows if r["how"] == "merged" and is_string_table(r["path"])]:
        stem = re.escape(table[:-len(".string_table.xml")])
        for path in [p for p in files if re.fullmatch(stem + r"_[a-z]+\.loc2", p, re.I)]:
            del files[path]
            rows[:] = [r for r in rows if r["path"] != path]
            merge.note(path, "loc2_rebuilt")


# ------------------------------------------------------------------ same id in differently named files

def _id_table(low):
    if low.endswith(".effects.darkest"):
        return "effect"
    return next((key for suffix, key in ID_TABLES if low.endswith(suffix)), None)


def _definitions(table, raw):
    """{id: definition} the file ends up defining; {} when unreadable."""
    try:
        text = _text(raw)
        if table == "effect":
            out = {}
            for kind, line in mm.darkest_lines(text):
                name = (mm.fields_of(line) or {}).get(".name") if kind == "effect" else None
                if name:
                    out[name[0].strip('"')] = line
            return out
        value = mm.load_json(text)[0]
        rows = value.get(table) if isinstance(value, dict) else None
        return {r["id"]: r for r in rows if isinstance(r, dict) and isinstance(r.get("id"), str)} \
            if isinstance(rows, list) else {}
    except (ValueError, RecursionError):
        return {}


def _replace_definitions(table, raw, wanted):
    text = _text(raw)
    if table == "effect":
        out = []
        for kind, line in mm.darkest_lines(text):
            name = (mm.fields_of(line) or {}).get(".name") if kind == "effect" else None
            out.append(wanted.get(name[0].strip('"'), line) if name else line)
        return ("\n".join(out) + "\n").encode()
    value = mm.load_json(text)[0]
    value[table] = [wanted.get(r.get("id"), r) if isinstance(r, dict) else r for r in value[table]]
    return mm.dump_json(value).encode()


def _same_definition(table, a, b):
    return " ".join(a.split()) == " ".join(b.split()) if table == "effect" else mm.same(a, b)


def _align(mods, owners, files, original):
    """Keep the in-game winner when the same id is defined in differently named files.

    Between mods the higher mod wins, but inside one mod the later file name wins, so putting
    mods together (or lifting a file into a patch above the others) could flip the winner. Every
    definition of such an id in the result is set to the one that wins today.
    """
    out_paths = {path.lower(): path for path in files}
    by_table = {}
    for low in owners:
        table = _id_table(low)
        if table:
            by_table.setdefault(table, []).append(low)
    aligned = []
    for table, lows in by_table.items():
        if len(lows) < 2 or not any(low in out_paths for low in lows):
            continue
        winners, places = {}, {}
        for low in lows:
            base = _definitions(table, original.read(low)[1] or b"")
            for mod in owners[low]:
                rank = len(mods) - mods.index(mod)
                for ident, value in _definitions(table, mod.read(low)).items():
                    # An entry the mod only copied from the original does not outrank a real change.
                    own = -1 if ident in base and _same_definition(table, base[ident], value) else rank
                    places.setdefault(ident, set()).add(low)
                    if ident not in winners or (own, low) > winners[ident][:2]:
                        winners[ident] = (own, low, mod.name, value)
        results = {low: _definitions(table, files[out_paths[low]]) for low in lows if low in out_paths}
        wanted = {}
        for ident, (_, low, name, value) in winners.items():
            if len(places[ident]) > 1:
                wanted[ident] = (results.get(low, {}).get(ident, value), name, low)
        for low, have in results.items():
            change = {i: v for i, (v, _, _) in wanted.items() if i in have and not _same_definition(table, have[i], v)}
            if change:
                path = out_paths[low]
                files[path] = _replace_definitions(table, files[path], change)
                aligned += [{"file": path, "id": i, "mod": wanted[i][1], "from": wanted[i][2]} for i in change]
    return aligned


# ------------------------------------------------------------------ package files

def _project_xml(title, mode, names, about=None):
    listed = ", ".join(names)
    about = about or (f"Merge patch made with DD Viewer. Place it ABOVE: {listed}." if mode == "patch" else
             f"Combined mod made with DD Viewer from: {listed}. Turn the original mods off.")
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<project>\n    <Title>{escape(title)}</Title>\n'
            f"    <Language>english</Language>\n    <ItemDescription>{escape(about)}</ItemDescription>\n"
            "    <Visibility>private</Visibility>\n    <UploadMode>dont_submit</UploadMode>\n"
            "    <VersionMajor>1</VersionMajor>\n    <VersionMinor>0</VersionMinor>\n"
            "    <TargetBuild>0</TargetBuild>\n    <Tags/>\n</project>\n").encode()


def _readme(title, mode, names, merge, aligned, original):
    order = "\n".join(f"  {i}. {n}" for i, n in enumerate(names, 1))
    if mode == "patch":
        ko = "이 패치를 게임 안 모드 목록에서 아래 모드들보다 위에 두세요. 원래 모드도 모두 켜 두어야 합니다."
        en = "Put this patch above the mods below in the in-game mod list. Keep the original mods on."
    else:
        ko = "아래 모드들을 하나로 합친 모드입니다. 원래 모드는 끄고 이 모드만 켜세요."
        en = "This mod combines the mods below. Turn the original mods off."
    lines = [title, "=" * 40, ko, en, "", "합친 모드 (위가 우선) / Mods, highest priority first", order, "",
             f"충돌 / Conflicts decided: {len(merge.conflicts)}",
             f"되살린 원본 항목 / Original entries kept: {len(merge.restored)}",
             f"같은 ID 정리 / Repeated ids aligned: {len(aligned)}",
             "원본 게임과 비교함 / Compared with the original game: " + ("예 / yes" if original else "아니요 / no"), ""]
    for c in merge.conflicts:
        lines.append(f"- {c['file']} {c['place']} -> {c['picked']}".replace("  ", " "))
    lines += ["", "다른 사람의 모드 내용이 들어 있으면 제작자의 허락 없이 배포하지 마세요.",
              "Do not redistribute content from other people's mods without their permission.", ""]
    return "\n".join(lines).encode()


# ------------------------------------------------------------------ commands

def _checked_choices(choices):
    out = {}
    for ident, choice in (choices or {}).items():
        if not isinstance(ident, str) or not isinstance(choice, dict) or len(choice) != 1:
            raise BuildRefused("bad_choice", str(ident))
        value = choice.get("value")
        if isinstance(value, str) and any(c in value for c in "\r\n\0"):
            raise BuildRefused("bad_choice", ident)
        out[ident] = choice
    return out


class ModBuilderService:
    """Mod Builder commands with JSON-able arguments. One implementation for the screen, API and MCP.

    ``saves`` is the saved Workspace copy storage that Export reads; without it the result
    cannot be handed over and ``save`` is refused.
    """

    def __init__(self, saves=None):
        self.saves = saves

    def saved_copies(self):
        rows = []
        for p in self.saves.list() if self.saves is not None else ():
            rows.append({"id": str(p.workspace_id), "title": open_saved(p).name, "saved_at": p.saved_at,
                         "files": len(p.files)})
        return rows

    def copy_state(self, copy_id, digests=None):
        """The saved result as it is now, and what changed since ``digests`` ({path: sha256}).

        Another screen (Resource Manager) may have edited the copy in between."""
        try:
            project = self.saves.get(UUID(copy_id)) if self.saves is not None else None
        except ValueError:
            project = None
        if project is None:
            return None
        now_there = {f.path: f.fingerprint.digest for f in project.files}
        before = digests if digests is not None else now_there
        return {"id": copy_id, "files": len(now_there), "digests": now_there,
                "changed": sorted(p for p, d in now_there.items() if p in before and before[p] != d),
                "added": sorted(now_there.keys() - before.keys()), "removed": sorted(before.keys() - now_there.keys())}

    def _open(self, source):
        name = source.get("name") or None
        if source.get("kind") == "folder":
            return open_folder(source.get("path") or "", name)
        if source.get("kind") == "saved" and self.saves is not None:
            try:
                project = self.saves.get(UUID(source.get("id") or ""))
            except ValueError as error:
                raise BuildRefused("saved_missing", str(source.get("id"))) from error
            if project is not None:
                return open_saved(project, name)
        raise BuildRefused("saved_missing", str(source.get("id")))

    def inspect(self, source):
        """Title and features of one input, for the feature list."""
        mod = self._open(source)
        if not mod.files:
            raise BuildRefused("empty_mod", mod.name)
        count = Counter(feature_of(path) for path, _, _ in mod.files.values())
        return {"name": mod.name, "patch": mod.patch, "files": len(mod.files), "size": sum(s for _, s, _ in mod.files.values()),
                "features": [{"key": k, "files": n} for k, n in sorted(count.items())]}

    def inspect_all(self, sources):
        """The mods of a list, highest first: [{source, info, refused, detail}]. One bad mod does not stop the rest."""
        rows = []
        for source in sources:
            try:
                rows.append({"source": source, "info": self.inspect(source), "refused": None, "detail": ""})
            except (BuildRefused, OSError) as error:
                rows.append({"source": source, "info": None, "refused": getattr(error, "reason", "unreadable"),
                             "detail": str(source.get("path") or source.get("id") or "")})
        return rows

    def _build(self, mods, game=None, mode="patch", title="", keep_base=True, numeric="priority", choices=None,
               excluded=None):
        return build([self._open(m) for m in mods], original=Original(game or None), mode=mode, title=title,
                     keep_base=keep_base, numeric=numeric, choices=_checked_choices(choices), excluded=excluded)

    def plan(self, mods, **options):
        try:
            return {"plan": self._build(mods, **options).as_dict(), "refused": None}
        except BuildRefused as error:
            return {"plan": None, "refused": error.reason, "detail": error.detail}

    def save(self, mods, digest, **options):
        """approved_write into the app's own saved copies. ``digest`` is the previewed plan's."""
        try:
            if self.saves is None or not self.saves.persistent:
                raise BuildRefused("no_app_data")
            made = self._build(mods, **options)
            if made.digest != digest:
                raise BuildRefused("changed_since_preview")
            if not made.files:
                raise BuildRefused("nothing_to_save")
            if made.blocked:
                raise BuildRefused("blocked_files", made.blocked[0][0])
            if sum(len(x) for x in made.files.values()) > MAX_CONTENT:
                raise BuildRefused("too_large")
            try:
                files = validated_files([WorkspaceFile(uuid4(), p, raw) for p, raw in made.files.items()])
                project = SavedProject(uuid4(), 0, now(), files)
                self.saves.save(project)
                note_kind(self.saves, project.workspace_id, MERGED if len(mods) > 1 else CREATED)
            except ValueError as error:
                raise BuildRefused("not_saved", str(error)) from error
            return {"workspace_id": str(project.workspace_id), "files": len(files), "title": made.title,
                    "next": f"dd1://{EXPORT_ROUTE}", "refused": None}
        except BuildRefused as error:
            return {"workspace_id": None, "refused": error.reason, "detail": error.detail}


def _command(name):
    return lambda service, **kw: getattr(service, name)(**kw)


# Names for the shared address/command layer. ``save`` runs only after approval in the app.
COMMANDS = {
    "mod.builder.saved_copies": {"handler": _command("saved_copies"), "access": "read"},
    "mod.builder.inspect": {"handler": _command("inspect"), "access": "read"},
    "mod.builder.inspect_all": {"handler": _command("inspect_all"), "access": "read"},
    "mod.builder.copy_state": {"handler": _command("copy_state"), "access": "read"},
    "mod.builder.plan": {"handler": _command("plan"), "access": "read"},
    "mod.builder.save": {"handler": _command("save"), "access": "approved_write"},
}
ADDRESS = f"dd1://{ROUTE}"
