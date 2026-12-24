"""Mod manager checks (REQ-MOD-001 MOD-001/002/005, SDD-V2-MM-001 conflict check). Read only.

Reads registered folders through an injected read-only file view: no index, no game launch, no
writes. Input is the ordered list of enabled mods (top first). Load rule observed in the game (GR-LAB F/G/H): the
definition read last wins, i.e. higher mod > lower mod > DLC > original; trinket rarities are
the exception (first read stays). Findings are grouped per rule and mods so that one overhaul
does not produce thousands of rows. Commands ``mods.list`` and ``mods.check`` (read).
"""
from collections import Counter, defaultdict
import csv
import io
import json
import re
import xml.etree.ElementTree as ET

from dd_viewer.backend.discovery.mod_files import MAX_PROGRAM_BYTES, ModFileReader
from dd_viewer.backend.services.modding.dll_check import HELPER_DLL, GameProgram, outdated
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.mod_manager import MAX_PLACES, MOD_SOURCE_TYPES, ModCheckReport, ModFinding, ModInfo, ModList
from dd_viewer.shared.models.mod_rules import RULE_BY_ID, SHARED_LISTS
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {"mods.list": {"access": "read", "summary": "Registered mods with their project.xml data"},
            "mods.check": {"access": "read", "summary": "Conflict and rule check of an ordered mod list"}}

GAME_FOLDERS = frozenset(("heroes", "monsters", "effects", "shared", "campaign", "dungeons", "localization",
    "trinkets", "raid", "audio", "fx", "panels", "colours", "upgrades", "inventory", "scripts", "curios", "loot",
    "maps", "modes", "props", "overlays", "fe_flow", "activity_log", "loading_screen", "cursors", "scrolls", "dlc",
    "video", "fonts", "raid_results", "game_over", "shaders"))
DATA = (".darkest", ".json")
_META = re.compile(r"(^|/)(project\.xml|preview_icon\.png|modfiles\.txt)$|\.(txt|pdf|url|lnk|md|bat)$|(^|/)missing_[^/]*$")
_LIST_NAME = re.compile(r"(trait_library|quirk_library|camping_skills|rules|buffs|plot_quests|town_events.*|building)\.json$")
_ACTOR = re.compile(r"\.(info|art)\.darkest$|override")
_ENGINE_MERGED = re.compile(r"(^|/)scripts/[^/]*raid_settings\.json$")
_ACTOR_INFO = re.compile(r"(?:^|/)(heroes|monsters)/(?:[^/]+/)*([^/]+)\.info\.darkest$")
_EFFECT = re.compile(r"^\s*effect:(.*)$", re.M)
_ID_LISTS = (("buffs", "buff"), ("quirks", "quirk"), ("entries", "trinket"), ("events", "town_event"),
             ("trees", "upgrade_tree"), ("skills", "camping_skill"))
_ID_FILE = re.compile(r"(\.buffs|quirk_library|entries\.trinkets|town_events.*\.events|\.upgrades|camping_skills)\.json$|\.effects\.darkest$")
_ABOVE = re.compile(r"place it above:\s*(.+?)\.?\s*$", re.I | re.S)
_SAME_NAME = re.compile(r"(.+) \((\d+)\)")
_LOADER = "winmm.dll"
_PROGRAMS = ("_windows/win64/", "_windowsnosteam/win64/")
QUEST_TABLE = "number_of_quests_per_town_visit_table"
QUEST_TABLE_SIZE = 8


def _text(raw):
    return raw.decode("utf-8-sig", "replace") if raw else ""


def _json(raw):
    """(value, readable). Trailing commas occur in shipped mods and are tolerated."""
    text = _text(raw)
    for candidate in (text, re.sub(r",(\s*[}\]])", r"\1", text)):
        try:
            return json.loads(candidate), True
        except (ValueError, RecursionError):
            continue
    return None, False


def _rows(value, name):
    """List of objects under a top-level name; anything else is empty."""
    rows = value.get(name) if isinstance(value, dict) else None
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def _strings(value):
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def _joined(text):
    """A .darkest record may continue on following lines that start with .field."""
    return re.sub(r"\r?\n[ \t]*(?=\.[A-Za-z_])", " ", text)


def _records(text):
    """.darkest record names used to compare two editions of one list file."""
    out = set()
    for line in _joined(text).splitlines():
        line = line.split("//")[0].strip()
        head = re.match(r"([A-Za-z_]\w*):", line)
        if head:
            name = re.search(r'\.(?:id|name)\s+"?([^"\s]+)', line)
            if name:
                out.add(head.group(1) + " " + name.group(1))
    return out


def _list_ids(value):
    out = set()
    if isinstance(value, dict):
        for name, rows in value.items():
            for row in _rows(value, name) if isinstance(rows, list) else ():
                if isinstance(row.get("id"), str):
                    out.add(name + " " + row["id"])
    return out


def project_fields(raw):
    """project.xml values as written; unreadable or repeated fields stay unknown."""
    text = _text(raw)
    if not text or re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", text, re.I):
        return {}
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return {}
    out = {}
    for tag in ("Title", "Language", "PublishedFileId", "VersionMajor", "VersionMinor", "ItemDescription"):
        found = [e.text.strip() for e in root if e.tag == tag and e.text and e.text.strip()]
        if len(found) == 1:
            out[tag] = found[0]
            if tag == "Title":
                out["GameName"] = next(e.text for e in root if e.tag == tag and e.text and e.text.strip())
    tags = [e for e in root if e.tag == "Tags"]
    if len(tags) == 1:
        values = [t.text.strip() for t in tags[0] if t.text and t.text.strip()]
        out["Tags"] = tuple(dict.fromkeys(values or [v.strip() for v in (tags[0].text or "").split(",") if v.strip()]))
    return out


def _fields(mod):
    return project_fields(mod.raw("project.xml")) if "project.xml" in mod.files else {}


def patch_targets(fields):
    """Names a merge patch says it must stay above, or None when the mod is not a merge patch.
    The merge tool ends its description with "Place it ABOVE: a, b."; the title is the user's choice."""
    match = _ABOVE.search(fields.get("ItemDescription", ""))
    return tuple(n.strip() for n in match.group(1).split(",") if n.strip()) if match else None


def _definitions(path, value):
    """{(kind, id): comparable definition} of one JSON list file."""
    out = {}
    for name, kind in _ID_LISTS:
        for row in _rows(value, name):
            if isinstance(row.get("id"), str) and row["id"]:
                # Adding a new hero to a shared camping skill is the official technique, not a change.
                body = {k: v for k, v in row.items() if not (kind == "camping_skill" and k == "hero_classes")}
                out[(kind, row["id"])] = json.dumps(body, sort_keys=True)
    return out


def _effects(text):
    """(name, body) of every effect record, comments removed."""
    for match in _EFFECT.finditer(_joined(text)):
        body = " ".join(match.group(1).split("//")[0].split())
        name = re.search(r'\.name\s*"([^"]+)"', body)
        yield (name.group(1) if name else None), body


def is_black_reliquary(files):
    """Its two own core heroes are there and the Darkest Dungeon 1 quirk list is not."""
    return (all(f"heroes/{h}/{h}.info.darkest" in files for h in ("dredge", "judicator"))
            and "shared/quirk/quirk_library.json" not in files)


def _curio_rows(raw):
    """Cells of a curio table. Both separators occur in shipped mods; short rows are filled up."""
    text = _text(raw)
    rows = csv.reader(io.StringIO(text), delimiter=";" if ";" in text.split("\n")[0] else ",")
    try:
        return [[c.strip() for c in row] + [""] * 14 for row in rows]
    except csv.Error:
        return []


# The original's own curio_props.csv names these for quest curios; no curio_type_library defines them.
BUILT_IN_CURIO_TYPES = frozenset(("quest_gather", "quest_activate_with"))


def _curio_types(rows):
    """IDs of a curio_type_library: the row under each "ID STRING" heading."""
    return {row[2].casefold() for above, row in zip(rows, rows[1:]) if above[2] == "ID STRING" and row[2]}


def _curio_quirks(rows):
    """Quirks a curio can give, by itself (type in column 5) or for an item (column 6)."""
    return {row[n] for row in rows if "Quirk" in (row[4], row[5]) for n in (7, 10, 13)
            if row[n] and row[n].casefold() not in ("positive", "negative", "n/a")}


def _game_references(value):
    """(kind, id) of the monsters, curios and trinkets a quest type or loot file points to."""
    if isinstance(value, list):
        for child in value:
            yield from _game_references(child)
    elif isinstance(value, dict):
        for name in _strings(value.get("monster_class_ids")):
            yield "monster", name
        if isinstance(value.get("curio_name"), str) and value["curio_name"]:
            yield "curio", value["curio_name"]
        if value.get("type") == "trinket" and isinstance(value.get("id"), str) and value["id"]:
            yield "trinket", value["id"]
        for child in value.values():
            yield from _game_references(child)


def create(store):
    """Screen-module factory. The index store is not used: a mod it refuses must still be explained."""
    return ModCheckService(ModFileReader())


def _problem(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.VALIDATION, Severity.ERROR, key),))


class ModCheckService:
    """``reader`` opens a registered scope as a read-only file view (backend.discovery.mod_files)."""

    def __init__(self, reader):
        self._reader = reader
        self._dlls = {}                              # (DLL digest, game digest) -> reason or None

    def read(self, query, *, allowed_sources, scopes, cancelled=lambda: False):
        """``mods.list``: every mod. ``mods.check``: ``source_filter`` = enabled mods, top first."""
        base = next((s for s in scopes if s.ref.source_type is SourceType.BASE_GAME), None)
        mods = {s.ref.source_id: s for s in scopes if s.ref.source_type in MOD_SOURCE_TYPES}
        if query.scope == "mods.list" and query.source_filter is None:
            return self.list(tuple(mods.values()), base=base, cancelled=cancelled)
        if query.scope != "mods.check" or query.source_filter is None:
            return _problem(ErrorCode.INVALID_INPUT, "session.invalid_command")
        if any(i not in mods for i in query.source_filter):
            return _problem(ErrorCode.NOT_FOUND, "alpha.mods.not_registered")
        return self.check(tuple(mods[i] for i in query.source_filter), base=base, cancelled=cancelled)

    # -- list ----------------------------------------------------------
    def list(self, scopes, *, base=None, cancelled=lambda: False):
        out = []
        for scope in scopes:
            try:
                mod = self._reader.open(scope, cancelled=cancelled)
            except InterruptedError:
                return Result(ResultStatus.CANCELLED)
            kind, folder = scope.ref.source_type, scope.root.name
            out.append(self._info(mod, kind) if mod is not None else ModInfo(scope.ref.source_id, kind, folder))
        return Result(ResultStatus.OK, ModList(tuple(out), base is not None,
            tuple(str(s.root) for s in (*scopes, *((base,) if base is not None else ())))), verification=Verification.UNVERIFIED)

    @staticmethod
    def _info(mod, source_type):
        fields = _fields(mod)
        version = ".".join(fields[k] for k in ("VersionMajor", "VersionMinor") if k in fields) or None
        contents = Counter()
        for path in mod.files:
            if path.split("/")[0] not in GAME_FOLDERS:
                continue                             # the game does not read it
            actor = _ACTOR_INFO.search(path)
            if actor:
                contents["hero" if actor.group(1) == "heroes" else "monster"] += 1
            elif path.endswith(".dungeon.json"):
                contents["dungeon"] += 1
            elif path.startswith("localization/") and path.endswith((".xml", ".loc2", ".loc")):
                contents["text"] += 1
            elif path.endswith(".png") and not _META.search(path):
                contents["image"] += 1
        return ModInfo(mod.id, source_type, mod.folder, fields.get("Title"), version, fields.get("Language"),
            fields.get("Tags", ()), fields.get("PublishedFileId"), True, len(mod.files),
            sum(p.endswith(DATA) for p in mod.files),
            tuple((k, contents[k]) for k in ("hero", "monster", "dungeon", "text", "image") if contents[k]),
            fields.get("GameName"))

    # -- check ---------------------------------------------------------
    def check(self, scopes, *, base=None, cancelled=lambda: False):
        """``scopes``: enabled mods, top first (top wins). ``base``: the original game, if registered."""
        try:
            original = self._reader.open(base, cancelled=cancelled) if base is not None else None
            mods, skipped = [], []
            for scope in scopes:
                mod = self._reader.open(scope, cancelled=cancelled)
                mods.append(mod) if mod is not None else skipped.append(scope)
            run = _Run(mods, original, cancelled, self._dlls)
            for step in (run.structure, run.dlls, run.wrong_game, run.syntax, run.editions, run.paths, run.technique, run.same_ids,
                         run.references, run.effects, run.patches):
                step()
        except InterruptedError:
            return Result(ResultStatus.CANCELLED)
        findings = run.findings()
        counts = Counter(RULE_BY_ID[f.rule_id].severity for f in findings)
        names = tuple((s.ref.source_id, (run.fields.get(s.ref.source_id) or {}).get("Title") or s.root.name) for s in scopes)
        report = ModCheckReport(tuple(m.id for m in mods), names, findings, tuple(sorted(counts.items(), reverse=True)),
            tuple(s.ref.source_id for s in skipped), tuple((m.id, len(m.problems)) for m in mods if m.problems),
            original is not None)
        return Result(ResultStatus.OK, report, verification=Verification.UNVERIFIED)


class _Run:
    """One check over one ordered list."""

    def __init__(self, mods, base, cancelled, dlls):
        self.mods, self.base, self.cancelled, self.dll_results = mods, base, cancelled, dlls
        self.rank = {m.id: n for n, m in enumerate(mods)}
        self.base_files = {p: v for p, v in base.files.items() if not p.startswith(("mods/", "_windows", "dlc/dlc/"))} if base is not None else {}
        self.fields = {m.id: _fields(m) for m in mods}
        self._found = {}
        self._cache = {}
        # Which mod's file the game uses for each path.
        self.owner = {}
        for mod in self.mods:
            for path in mod.files:
                self.owner.setdefault(path, mod)
        self.targets = self._patch_targets()

    def _patch_targets(self):
        """{patch id: ((name, target mod or None), ...)} for every merge patch in the list."""
        known = {}
        for mod in self.mods:
            for name in (self.fields[mod.id].get("Title"), mod.folder, self.fields[mod.id].get("PublishedFileId")):
                if name and mod not in known.setdefault(name.casefold(), []):
                    known[name.casefold()].append(mod)
        out = {}
        for mod in self.mods:
            names = patch_targets(self.fields[mod.id])
            if names is None:
                continue
            rows = []
            for name in names:
                found, number = known.get(name.casefold()), 1
                if found is None and (same := _SAME_NAME.fullmatch(name)):
                    # The merge tool writes "Name (2)" for the second mod with the same title.
                    found, number = known.get(same[1].casefold()), int(same[2])
                rows.append((name, found[number - 1] if found and 1 <= number <= len(found) else None))
            out[mod.id] = tuple(rows)
        return out

    def _unmerged(self, top, others):
        """``others`` without the mods that ``top`` was made to merge: replacing those is its purpose."""
        merged = {t.id for _, t in self.targets.get(top.id, ()) if t is not None}
        return tuple(i for i in others if i not in merged)

    def add(self, rule, mod, path, detail="", others=()):
        key = (rule, mod.id, tuple(others))
        row = (mod.path(path) if path in mod.files else path, detail)
        rows = self._found.setdefault(key, {})
        rows[row] = None

    def findings(self):
        out = [ModFinding(rule, mod, others, tuple(rows)[:MAX_PLACES], len(rows))
               for (rule, mod, others), rows in self._found.items()]
        order = {rule: n for n, rule in enumerate(RULE_BY_ID)}
        return tuple(sorted(out, key=lambda f: (-RULE_BY_ID[f.rule_id].severity, order[f.rule_id], self.rank[f.mod_id])))

    def raw(self, mod, path, *limit):
        if self.cancelled():
            raise InterruptedError("cancelled")
        return mod.raw(path, *limit)

    def json(self, mod, path):
        key = (mod.id, path)
        if key not in self._cache:
            raw = self.raw(mod, path)
            self._cache[key] = _json(raw) if raw else (None, True)      # unreadable or empty is not a syntax error
        return self._cache[key]

    # -- L: install and structure
    def structure(self):
        for mod in self.mods:
            if not any(p.split("/")[0] in GAME_FOLDERS for p in mod.files if "/" in p):
                inner = sorted({p.split("/")[0] for p in mod.files if p.count("/") >= 2 and p.split("/")[1] in GAME_FOLDERS})
                self.add("L01", mod, inner[0] + "/" if inner else "/")
            if "project.xml" not in mod.files:
                self.add("L02", mod, "project.xml")
            for path in mod.files:
                if path.startswith("dlc/"):
                    self.add("L03", mod, path)
                elif path.endswith(".dll") and not HELPER_DLL.search(path):
                    self.add("L04", mod, path)
                if re.search(r"trait_library\.[^/]+\.json$", path) and not path.endswith("trait_library.json"):
                    self.add("L06", mod, path)

    def dlls(self):
        """DLL mods against the 64-bit game program next to the DLL loader, or the first one there is."""
        found = [(m, p) for m in self.mods for p in m.files if p.endswith(".dll") and not HELPER_DLL.search(p)]
        folders = [f for f in _PROGRAMS if self.base is not None and f + "darkest.exe" in self.base.files]
        if not found or not folders:
            return
        folder = next((f for f in folders if f + _LOADER in self.base.files), folders[0])
        sha256, game = self.base.digest(folder + "darkest.exe"), None
        for mod, path in found:
            key = (mod.digest(path), sha256)
            if key not in self.dll_results:
                game = game or GameProgram.read(self.raw(self.base, folder + "darkest.exe", MAX_PROGRAM_BYTES), sha256)
                if game is None:
                    return                           # not readable, or not a 64-bit program
                self.dll_results[key] = outdated(self.raw(mod, path, MAX_PROGRAM_BYTES), game)
            if self.dll_results[key]:
                self.add("L08", mod, path, self.dll_results[key])

    def wrong_game(self):
        """Black Reliquary is a separate game with its own mods folder. A Darkest Dungeon 1 mod shows
        there by naming monsters, curios, quirks or trinkets that neither the game nor an enabled mod has."""
        if not is_black_reliquary(self.base_files):
            return
        known = {"monster": {_ACTOR_INFO.search(p).group(2) for _, p in self._used_files(r"(^|/)monsters/.*\.info\.darkest$")},
                 "curio": set(), "curio_type": set(), "quirk": set(), "trinket": set()}
        named = []                                   # (mod, path, kind, id) that a mod's curio tables point to
        for mod, path in self._used_files(r"curio_props\.csv$"):
            rows = _curio_rows(self.raw(mod, path))[1:]
            known["curio"].update(row[0].casefold() for row in rows)
            named.extend((mod, path, "curio_type", row[2]) for row in rows
                         if row[2] and row[2].casefold() not in BUILT_IN_CURIO_TYPES)
        for mod, path in self._used_files(r"curio_type_library\.csv$"):
            rows = _curio_rows(self.raw(mod, path))
            known["curio_type"].update(_curio_types(rows))
            named.extend((mod, path, "quirk", name) for name in sorted(_curio_quirks(rows)))
        for mod, path in self._used_files(r"quirk_library\.json$"):
            known["quirk"].update(q["id"].casefold() for q in _rows(self.json(mod, path)[0], "quirks") if isinstance(q.get("id"), str))
        for mod, path, kind, name in named:
            if mod is self.base:
                known[kind].add(name.casefold())
            elif name.casefold() not in known[kind]:
                self.add("L09", mod, path, f"{kind} {name}")
        for mod, path in self._used_files(r"entries\.trinkets\.json$"):
            known["trinket"].update(e["id"].casefold() for e in _rows(self.json(mod, path)[0], "entries") if isinstance(e.get("id"), str))
        points = re.compile(r"(quest\.types|(^|[./])loot)\.json$")
        for path in filter(points.search, self.base_files):
            for kind, name in _game_references(self.json(self.base, path)[0]):
                known[kind].add(name.casefold())      # what the game itself points to is fine there
        for mod, path in self._used_files(points.pattern):
            if mod is self.base:
                continue
            for kind, name in sorted(set(_game_references(self.json(mod, path)[0]))):
                # Quest curios need no curio_props row, so a mod's own quest file proves nothing;
                # a replaced list of the game that names unknown curios does.
                if name.casefold() not in known[kind] and (kind != "curio" or path in self.base_files):
                    self.add("L09", mod, path, f"{kind} {name}")

    def syntax(self):
        for mod in self.mods:
            for path in mod.files:
                if path.endswith(".darkest"):
                    text = _text(self.raw(mod, path))
                    if text.lstrip().startswith(("{", "[")):
                        # `"name".field` without a space is not reported: the original's own files have it.
                        self.add("L07", mod, path, "JSON")
                elif path.endswith(".json"):
                    if not self.json(mod, path)[1]:
                        self.add("L07", mod, path, "JSON")
                elif path.endswith(".string_table.xml"):
                    raw = (self.raw(mod, path) or b"").removeprefix(b"\xef\xbb\xbf")
                    if not raw or re.search(rb"<!\s*(?:DOCTYPE|ENTITY)\b", raw, re.I):
                        continue
                    try:
                        ET.fromstring(raw.lstrip())
                    except (ET.ParseError, ValueError, LookupError) as error:
                        self.add("L07", mod, path, f"XML: {error}")

    def editions(self):
        """Same mod twice: at least 80% of the smaller mod's data files are identical."""
        sets = {m.id: {(p, m.digest(p)) for p in m.files if p.endswith(DATA)} for m in self.mods}
        for i, a in enumerate(self.mods):
            for b in self.mods[i + 1:]:
                small, same = min(len(sets[a.id]), len(sets[b.id])), len(sets[a.id] & sets[b.id])
                if small >= 5 and same >= 0.8 * small:
                    self.add("L05", a, "/", f"{same}/{small}", (b.id,))

    # -- C: the same path in several mods
    def paths(self):
        owners = defaultdict(list)
        for mod in self.mods:
            for path in mod.files:
                if not _META.search(path):
                    owners[path].append(mod)
        for path, mods in owners.items():
            if len(mods) < 2:
                continue
            top, others = mods[0], tuple(m.id for m in mods[1:])
            digest = top.digest(path)
            changed = tuple(m.id for m in mods[1:] if m.digest(path) != digest)
            if not changed:
                self.add("C09", top, path, "", others)
                continue
            changed = self._unmerged(top, changed)
            if not changed:
                continue
            if path in self.base_files and digest == self.base.digest(path):
                self.add("C06", top, path, "", changed)
                continue
            actor = _ACTOR_INFO.search(path)
            if _ENGINE_MERGED.search(path):
                rule = "T25"
            elif path in SHARED_LISTS or _LIST_NAME.search(path):
                rule = "C01"
            elif actor and self.base is not None and path not in self.base_files:
                rule = "C07"
            elif _ACTOR.search(path):
                rule = "C02"
            elif path.endswith(".mash.darkest"):
                rule = "C03"
            elif path.endswith(DATA):
                rule = "C04"
            else:
                rule = "C08"
            self.add(rule, top, path, "", changed)

    # -- T: one mod against the original
    def technique(self):
        base_heroes = {p.split("/")[1] for p in self.base_files if p.startswith("heroes/") and p.count("/") >= 2}
        for mod in self.mods:
            for path in mod.files:
                if path in self.base_files and path.endswith(DATA):
                    if mod.digest(path) == self.base.digest(path):
                        self.add("T02", mod, path)
                    elif path in SHARED_LISTS:
                        if mod.id not in self.targets:
                            self.add("T07C" if path.startswith("colours/") else "T07", mod, path)
                        self._missing_original(mod, path)
                if path.endswith("number.quest.generation.json"):
                    self._quest_table(mod, path)
            if self.base is not None:
                for hero in {p.split("/")[1] for p in mod.files if p.startswith("heroes/") and p.count("/") >= 2} - base_heroes:
                    if f"heroes/{hero}/{hero}.info.darkest" not in mod.files:
                        self.add("T04R", mod, f"heroes/{hero}/")

    def _missing_original(self, mod, path):
        if path.endswith(".json"):
            (old, ok_old), (new, ok_new) = self.json(self.base, path), self.json(mod, path)
            missing = _list_ids(old) - _list_ids(new) if ok_old and ok_new else ()
        else:
            missing = _records(_text(self.raw(self.base, path))) - _records(_text(self.raw(mod, path)))
        for name in sorted(missing):
            self.add("P03", mod, path, name)

    def _quest_table(self, mod, path):
        def tables(value):
            if isinstance(value, dict):
                for key, child in value.items():
                    if key == QUEST_TABLE and isinstance(child, list):
                        yield child
                    else:
                        yield from tables(child)
            elif isinstance(value, list):
                for child in value:
                    yield from tables(child)
        for table in tables(self.json(mod, path)[0]):
            if len(table) != QUEST_TABLE_SIZE:
                self.add("R08", mod, path, f"{len(table)} ≠ {QUEST_TABLE_SIZE}")

    # -- same ID in different files
    def _ids(self, mod, paths):
        """{(kind, id): (path, definition)} from the files the game would use; the last file name wins."""
        out = {}
        for path in sorted(paths):
            if path.endswith(".darkest"):
                rows = {("effect", name): body for name, body in _effects(_text(self.raw(mod, path))) if name}
            else:
                rows = _definitions(path, self.json(mod, path)[0])
            for key, definition in rows.items():
                out[key] = (path, definition)
        return out

    def same_ids(self):
        used = defaultdict(list)                     # (kind, id) -> [(mod, path, definition)], top first
        for mod in self.mods:
            for key, (path, definition) in self._ids(mod, (p for p in mod.files if _ID_FILE.search(p) and self.owner[p] is mod)).items():
                used[key].append((mod, path, definition))
        original = self._ids(self.base, (p for p in self.base_files if _ID_FILE.search(p) and p not in self.owner)) if self.base else {}
        for (kind, data_id), rows in used.items():
            top, path, definition = rows[0]
            others = tuple(m.id for m, _, d in rows[1:] if d != definition)
            others = self._unmerged(top, others)
            if others:
                self.add("C05", top, path, f"{kind} {data_id}", others)
            if (kind, data_id) in original and original[(kind, data_id)][1] != definition:
                self.add("T06", top, path, f"{kind} {data_id}")

    # -- R: references across every enabled mod and the original
    def _used_files(self, pattern):
        """Files the game would read, lowest first: original, then the bottom mod up to the top."""
        rx = re.compile(pattern)
        for path in self.base_files:
            if rx.search(path) and path not in self.owner:
                yield self.base, path
        for mod in reversed(self.mods):
            for path in sorted(mod.files):
                if rx.search(path) and self.owner[path] is mod:
                    yield mod, path

    def references(self):
        # Trinket sets and rarities do not need the original to be meaningful, missing IDs do.
        counts, sets = Counter(), {}
        for mod, path in self._used_files(r"trinkets\.json$"):
            value = self.json(mod, path)[0]
            for entry in _rows(value, "entries"):
                if isinstance(entry.get("set_id"), str) and entry["set_id"]:
                    counts[entry["set_id"]] += 1
            for row in _rows(value, "sets"):
                if isinstance(row.get("id"), str):
                    sets[row["id"]] = (mod, path)
        for set_id, (mod, path) in sets.items():
            if mod is not self.base and counts[set_id] < 2:
                self.add("R02", mod, path, f"{set_id} ({counts[set_id]})")
        first = {}
        for mod, path in self._used_files(r"rarities\.trinkets\.json$"):
            for row in _rows(self.json(mod, path)[0], "rarities"):
                if not isinstance(row.get("id"), str):
                    continue
                if row["id"] not in first:
                    first[row["id"]] = (mod, row)
                elif mod is not self.base and first[row["id"]][1] != row and first[row["id"]][0] is not mod:
                    keeper = first[row["id"]][0]
                    self.add("O01", mod, path, row["id"], () if keeper is self.base else (keeper.id,))
        if self.base is None:
            return
        events = set()
        for mod, path in self._used_files(r"town_events.*\.events\.json$"):
            events.update(e["id"] for e in _rows(self.json(mod, path)[0], "events") if isinstance(e.get("id"), str))
        for mod, path in self._used_files(r"quest_type_event_guarantees\.json$"):
            if mod is self.base:
                continue
            for row in _rows(self.json(mod, path)[0], "quest_type_event_guarantees"):
                if isinstance(row.get("event_id"), str) and row["event_id"] and row["event_id"] not in events:
                    self.add("R01", mod, path, row["event_id"])
        quirks, excluded = set(), []
        for mod, path in self._used_files(r"quirk_library\.json$"):
            for quirk in _rows(self.json(mod, path)[0], "quirks"):
                if isinstance(quirk.get("id"), str):
                    quirks.add(quirk["id"])
                    excluded.extend((mod, path, quirk["id"], x) for x in _strings(quirk.get("incompatible_quirks")))
        pairs = {(a, b) for _, _, a, b in excluded}
        for mod, path, quirk, other in excluded:
            if mod is self.base:
                continue
            if other not in quirks:
                self.add("R03", mod, path, f"{quirk} → {other}")
            elif (other, quirk) not in pairs:
                self.add("R04", mod, path, f"{quirk} → {other}")

    # -- E: effect definitions
    def effects(self):
        for mod in self.mods:
            for path in mod.files:
                if not (path.endswith(".effects.darkest") or (path.startswith("effects/") and path.endswith(".darkest"))):
                    continue
                if self.owner[path] is not mod or (path in self.base_files and mod.digest(path) == self.base.digest(path)):
                    continue
                for name, body in _effects(_text(self.raw(mod, path))):
                    name = name or "?"
                    if re.search(r"\.stress\s+-?\d", body) and not re.search(r"\.queue\s+true", body, re.I):
                        self.add("E02", mod, path, name)
                    if not re.search(r"\.on_(?:hit|miss)\s", body):
                        self.add("E03", mod, path, name)

    # -- P: merge patches
    def patches(self):
        for mod in self.mods:
            for name, target in self.targets.get(mod.id, ()):
                if target is None:
                    self.add("P02", mod, "project.xml", name)
                elif self.rank[target.id] < self.rank[mod.id]:
                    self.add("P01", mod, "project.xml", name, (target.id,))
