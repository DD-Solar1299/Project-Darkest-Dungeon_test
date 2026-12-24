"""Tools > Black Reliquary conversion (tools.br_convert): a copy of a Darkest Dungeon 1 mod for Black Reliquary.

Black Reliquary is a separate game on the same engine. ``plan`` reads a mod, the Black Reliquary folder
and, when there is one, the Darkest Dungeon 1 folder and works out a corrected copy; ``write`` makes that
copy in a new folder. No AI and no guessing at run time: the same input and choices give the same result.

1. A file both games' content uses: Black Reliquary's own file stays and only what the mod changed
   compared with Darkest Dungeon 1 is added (three-way merge). What cannot be merged stays Black Reliquary's.
2. References to monsters, curios, quirks, diseases and trinkets that do not exist there are replaced
   (the user's choice, the table, a like-named entry) or taken out, with the quests that lose their goal.
3. The finished copy is checked again with the mod manager's own rule (L09).

The original mod and both game folders are only read. Why a copy and not a patch, and all assumptions:
docs/architecture/BR-CONVERT-20261223.md.
"""
from collections import Counter
import csv
from dataclasses import dataclass, field
from datetime import datetime, timezone
import difflib
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import shutil
from uuid import uuid4
from xml.sax.saxutils import escape

from dd_viewer.backend.discovery.mod_files import ModFileReader
from dd_viewer.backend.services.modding import mod_builder as mb
from dd_viewer.backend.services.modding import mod_check as mc
from dd_viewer.backend.services.modding import mod_merge as mm
from dd_viewer.backend.services.modding.overwrite_package import LEFTOVERS, PROGRAMS, OverwriteRefused, Tree
from dd_viewer.backend.settings.ui_layout_storage import _check_root
from dd_viewer.backend.settings.workspace_export import _write, refuse_reason
from dd_viewer.shared.models.br_convert import KINDS, REMOVE, REPLACEMENTS, ROUTE
from dd_viewer.shared.models.dlc_package import suggest_name
from dd_viewer.shared.models.identity import SourceRef, SourceStatus, SourceType
from dd_viewer.shared.models.mod_rules import SHARED_LISTS
from dd_viewer.shared.models.source_scope import SourceScope

FOLDER, CHOICES, MANIFEST, GUIDE_NAME = "exports", "br_choices.json", "manifest.json", "README_검은성물.txt"
BR_NAME, DD1_NAME = "Black Reliquary", "DarkestDungeon"
SPRITE = (".atlas", ".png", ".skel")
WORDS = {"quirk": ("positive", "negative"), "disease": ("random",)}        # the game's own "any of these"
MAX_CHOICES = 2_000

GUIDE = """{title}
{line}

원래 모드: {source}

넣는 방법
1. 이 안의 '{name}' 폴더를 검은 성물(Black Reliquary) 설치 폴더의 mods 폴더에 복사하세요.
2. 게임 안 모드 목록에서 원래 모드는 끄고 "(BR)"이 붙은 이 모드만 켜세요.
3. 쓰던 캠페인 말고 새 캠페인에서 먼저 확인하세요.

원래 모드가 업데이트되면 프로그램에서 다시 변환하세요. 고른 대체 항목은 기억해 둡니다.
무엇을 바꾸고 뺐는지는 manifest.json에 있습니다.
다른 사람이 만든 모드와 게임 원본 파일이 들어 있으니 공유하거나 올리지 마세요.

Copy the folder '{name}' into the mods folder of Black Reliquary, turn the original mod off and this one on.
Convert again after the original mod is updated. Do not share this copy: it holds other people's work.
"""


def is_reliquary_folder(folder):
    return all((Path(folder) / "heroes" / h / f"{h}.info.darkest").is_file() for h in ("dredge", "judicator"))


def find_games(paths):
    """{"br": folder, "dd1": folder}: which registered game is which, and the other one next to it in Steam."""
    out = {"br": None, "dd1": None}
    looked = []
    for path in map(Path, paths):
        looked += [path, *path.parents]
        for level in path.parents:
            if level.name.lower() == "steamapps":
                looked += [level / "common" / BR_NAME, level / "common" / DD1_NAME]
            elif level.name.lower() == "common":
                looked += [level / BR_NAME, level / DD1_NAME]
    for folder in dict.fromkeys(looked):
        if mb.is_game_folder(folder):
            key = "br" if is_reliquary_folder(folder) else "dd1"
            out[key] = out[key] or str(folder)
    return out


# ------------------------------------------------------------------ small readers

def _decode(raw):
    """(text, how to encode it again). Old tables are not always UTF-8."""
    try:
        return raw.decode("utf-8-sig"), "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
    except UnicodeDecodeError:
        return raw.decode("latin-1"), "latin-1"


def _json(raw):
    try:
        return mm.load_json(mb._text(raw))[0]
    except (ValueError, RecursionError):
        return mc._json(raw)[0]


def _dict_rows(value, name):
    return mc._rows(value, name)


def _lookup(names):
    return {n.casefold(): n for n in names}


class Copy:
    """The converted mod while it is being made; also the file view the L09 check reads."""

    def __init__(self, mod):
        self.id, self.folder, self.problems, self.mod = mod.id, mod.folder, {}, mod
        self.files = dict(mod.files)               # lower path -> (path, size, time)
        self.content = {}                          # lower path -> new bytes
        self.extra = {}                            # lower path -> Path taken from Darkest Dungeon 1

    def path(self, low):
        return self.files[low][0]

    def raw(self, low, *_):
        if low in self.content:
            return self.content[low]
        return b"" if low in self.extra else self.mod.raw(low)

    def digest(self, low):
        return sha256(self.content[low]).hexdigest() if low in self.content else self.mod.digest(low)

    def put(self, low, raw):
        self.content[low] = raw
        self.files[low] = (self.files[low][0], len(raw), 0)

    def drop(self, low):
        self.files.pop(low), self.content.pop(low, None)

    def find(self, pattern):
        rx = re.compile(pattern)
        return [low for low in sorted(self.files) if rx.search(low)]


MONSTER = r"(?:^|/)monsters/(?:[^/]+/)*([^/]+)\.info\.darkest$"
PROPS, TYPES_CSV, QUIRKS = r"curio_props\.csv$", r"curio_type_library\.csv$", r"quirk_library\.json$"
TRINKETS, LOOT, QUESTS = r"entries\.trinkets\.json$", r"(^|[./])loot\.json$", r"quest\.types\.json$"
PLOTS, GENERATION, MASH = r"quest\.plot_quests\.json$", r"quest\.generation\.json$", r"mash\.darkest$"


class Known:
    """IDs that exist once the copy is in Black Reliquary: {kind: {lower id: id}}."""

    def __init__(self, br, copy):
        self.br, self.all, self.disease = {k: {} for k in KINDS}, {}, {}
        for view, where in ((br, self.br), (copy, {k: {} for k in KINDS})):
            for low in view.files:
                hit = re.search(MONSTER, low)
                if hit:
                    where["monster"].setdefault(hit[1], view.path(low).rsplit("/", 1)[-1][:-len(".info.darkest")])
                elif re.search(PROPS, low):
                    where["curio"].update(_lookup(r[0] for r in mc._curio_rows(view.raw(low))[1:] if r[0]))
                elif re.search(TYPES_CSV, low):
                    rows = mc._curio_rows(view.raw(low))
                    where["curio_type"].update(_lookup(r[2] for a, r in zip(rows, rows[1:]) if a[2] == "ID STRING" and r[2]))
                elif re.search(QUIRKS, low):
                    for q in _dict_rows(_json(view.raw(low) or b""), "quirks"):
                        if isinstance(q.get("id"), str):
                            kind = "disease" if q.get("is_disease") is True else "quirk"
                            where[kind][q["id"].casefold()] = q["id"]
                elif re.search(TRINKETS, low):
                    where["trinket"].update(_lookup(e["id"] for e in _dict_rows(_json(view.raw(low) or b""), "entries")
                                                    if isinstance(e.get("id"), str)))
            if view is br:                         # what the game itself points to is fine there
                for low in view.files:
                    if re.search(QUESTS, low) or re.search(LOOT, low):
                        for kind, name in mc._game_references(_json(view.raw(low) or b"")):
                            where[kind].setdefault(name.casefold(), name)
            for kind in KINDS:
                self.all.setdefault(kind, {}).update(where[kind])

    def has(self, kind, name):
        low = name.casefold()
        # A curio table does not say which list an ID is from; a quirk row may give a disease.
        return low in self.all[kind] or kind == "curio_type" and low in mc.BUILT_IN_CURIO_TYPES or kind in ("quirk", "disease") and (
            low in WORDS[kind] or low in self.all["quirk"] or low in self.all["disease"])

    def like(self, kind, name):
        """A Black Reliquary entry with the same name and a suffix (rabies -> rabies_h), or a near spelling."""
        have, low = self.br[kind], name.casefold()
        if kind in ("quirk", "disease"):
            same = sorted(k for k in have if k.startswith(low + "_") and "_tended" not in k)
            return have[same[0]] if same else None
        if kind == "curio_type":
            near = difflib.get_close_matches(low, sorted(have), 1, 0.8)
            return have[near[0]] if near else None
        return None


# ------------------------------------------------------------------ plan

@dataclass
class BrPlan:
    source: str
    title: str
    copy: Copy
    merged: list = field(default_factory=list)      # files joined with Black Reliquary's own
    replaced: dict = field(default_factory=dict)    # "kind id" -> row
    removed: list = field(default_factory=list)     # files left out: (path, why)
    findings: list = field(default_factory=list)
    options: dict = field(default_factory=dict)
    source_digest: str = ""

    def add(self, level, code, paths=(), count=None):
        self.findings.append({"level": level, "code": code, "count": len(paths) if count is None else count,
                              "paths": list(paths)})

    @property
    def ok(self):
        return not any(f["level"] == "error" for f in self.findings)

    @property
    def digest(self):
        h = sha256(f"{self.title}\0{self.source_digest}".encode())
        for low in sorted(self.copy.files):
            path, size, stamp = self.copy.files[low]
            raw = self.copy.content.get(low)
            h.update(f"\0{path}\0{size}\0{stamp}\0{sha256(raw).hexdigest() if raw is not None else ''}".encode())
        return h.hexdigest()

    def as_dict(self):
        return {"ok": self.ok, "source": self.source, "title": self.title, "digest": self.digest,
                "files": len(self.copy.files), "size": sum(s for _, s, _ in self.copy.files.values()),
                "changed": sorted(self.copy.path(low) for low in self.copy.content), "merged": sorted(self.merged),
                "left_out": [{"path": p, "why": w} for p, w in sorted(self.removed)],
                "references": [self.replaced[k] for k in sorted(self.replaced)], "options": self.options,
                "findings": self.findings}


def _open(reader, folder, kind):
    path = Path(folder or "")
    if not path.is_absolute() or not path.is_dir():
        raise OverwriteRefused("folder_missing", str(folder or ""))
    try:
        view = reader.open(SourceScope(SourceRef(uuid4(), kind, uuid4(), 0, SourceStatus.VALID), path))
    except ValueError as error:
        raise OverwriteRefused("folder_missing", str(folder)) from error
    if view is None:
        raise OverwriteRefused("unreadable", str(folder))
    return view


def open_mod(reader, folder):
    if folder and mb.is_game_folder(folder):
        raise OverwriteRefused("game_folder", str(folder))
    view = _open(reader, folder, SourceType.LOCAL_MOD)
    if not any(p.split("/")[0] in mb.CONTENT_FOLDERS for p in view.files if "/" in p):
        raise OverwriteRefused("not_a_mod", str(folder))
    return view


def _keep_out(plan):
    """Things a copy for another game must not carry: DLLs are made for one exact Darkest.exe."""
    programs = []
    for low in list(plan.copy.files):
        path = plan.copy.path(low)
        if low.endswith(PROGRAMS):
            programs.append(path)
        elif not (low.endswith(LEFTOVERS) or low == "modfiles.txt" or low == "manifest.json"):
            continue
        plan.copy.drop(low)
    if programs:
        plan.add("warning", "programs_left_out", sorted(programs))


def _same_text(path, a, b):
    if path.lower().endswith(".json"):
        return _json(a) == _json(b)
    return [x.split() for x in _decode(a)[0].splitlines() if x.strip()] == [x.split() for x in _decode(b)[0].splitlines() if x.strip()]


def _overlaps(plan, br, original):
    """Files Black Reliquary has too. Its own version is what the rest of that game is built on."""
    copy, merge = plan.copy, mm.Merge(keep_base=False)
    same, kept, unmerged = [], [], []
    for low in [p for p in copy.files if p in br.files and "/" in p and not mm.is_engine_merged(p)]:
        path, mine = br.path(low), copy.digest(low)
        if mine == br.digest(low):
            same.append(path)
            copy.drop(low)
            continue
        olds = [raw for _, raw in original.copies(low)]
        digests = [sha256(raw).hexdigest() for raw in olds]
        if mine in digests:                        # nothing of the mod in it, only the other game's file
            same.append(path)
            copy.drop(low)
        elif br.digest(low) in digests:            # Black Reliquary left this file as it was: safe to replace
            continue
        elif not mm.mergeable(low):
            kept.append(path)
        elif original.root is None:
            unmerged.append(path)
            copy.drop(low)
        else:
            theirs, ours = br.raw(low), copy.raw(low)
            # An empty file has nothing to add, and read as a changed one it would delete everything.
            text = mb._merge_text(merge, path, olds[-1] if olds else None, [(BR_NAME, theirs), (plan.source, ours)]) \
                if theirs and ours else None
            if text is None:
                kept.append(path)
                copy.drop(low)
            elif _same_text(path, text.encode(), theirs):
                same.append(path)
                copy.drop(low)
            else:
                copy.put(low, text.encode())
                plan.merged.append(path)
    # A sprite is three files that belong together; half of each game's would not fit.
    stems = {p.lower().rsplit(".", 1)[0] for p in kept if p.lower().endswith(SPRITE)}
    kept += [copy.path(low) for low in copy.files if low.endswith(SPRITE) and low.rsplit(".", 1)[0] in stems and low not in br.files]
    for path in kept:
        if path.lower() in copy.files:
            copy.drop(path.lower())
    plan.removed += [(p, "same") for p in same] + [(p, "reliquary_kept") for p in (*kept, *unmerged)]
    if same:
        plan.add("info", "same_left_out", sorted(same))
    if kept:
        plan.add("warning", "reliquary_kept", sorted(kept))
    if unmerged:
        plan.add("warning", "needs_dd1", sorted(unmerged))
    if merge.conflicts:
        plan.add("info", "reliquary_value_kept", sorted({f"{c['file']} · {c['place']}" if c["place"] else c["file"] for c in merge.conflicts}))


class Resolver:
    """Decides once per missing ID and remembers where it was used."""

    def __init__(self, plan, known, choices, polarity):
        self.plan, self.known, self.choices, self.polarity = plan, known, choices, polarity

    def __call__(self, kind, name, path):
        """The ID to write: ``name`` itself when it exists, another one, or None to take it out."""
        if not name or self.known.has(kind, name):
            return name
        key = f"{kind} {name}"
        row = self.plan.replaced.get(key)
        if row is None:
            to, how = self._decide(kind, name, key)
            row = self.plan.replaced[key] = {"kind": kind, "id": name, "to": to, "by": how, "files": []}
        if path not in row["files"]:
            row["files"].append(path)
        return row["to"]

    def _decide(self, kind, name, key):
        choice = self.choices.get(key)
        if choice == REMOVE and kind not in WORDS:
            return None, "user"
        if choice and self.known.has(kind, choice):
            return choice, "user"
        table = REPLACEMENTS.get(key)
        if table and self.known.has(kind, table) and choice != REMOVE:
            return table, "table"
        near = self.known.like(kind, name) if choice != REMOVE else None
        if near:
            return near, "similar"
        if kind == "quirk":
            return "positive" if self.polarity.get(name.casefold()) else "negative", "any"
        if kind == "disease":
            return "random", "any"
        return None, "removed"


def _fix_props(raw, path, resolve, lost):
    text, code = _decode(raw)
    rows, write = _table(text)
    out = rows[:1]
    for row in rows[1:]:
        if len(row) > 2 and row[2].strip():
            to = resolve("curio_type", row[2].strip(), path)
            if to is None:
                lost["curio_rows"].append(f"{path} · {row[0]}")
                continue
            if to != row[2].strip():
                row[2] = to
        out.append(row)
    return write(out).encode(code)


def _table(text):
    """(rows, writer) that keeps the separator and line ends of a curio table."""
    mark = ";" if ";" in text.split("\n")[0] else ","
    end = "\r\n" if "\r\n" in text else "\n"

    def write(rows):
        out = io.StringIO()
        csv.writer(out, delimiter=mark, lineterminator=end).writerows(rows)
        return out.getvalue()
    return list(csv.reader(io.StringIO(text, newline=""), delimiter=mark)), write


def _fix_library(raw, path, resolve, _lost):
    text, code = _decode(raw)
    rows, write = _table(text)
    for row in rows:
        what = {c.strip() for c in row[4:6]}
        kind = "quirk" if "Quirk" in what else "disease" if "Disease" in what else None
        for n in (7, 10, 13):
            if kind and len(row) > n and row[n].strip() and row[n].strip().casefold() != "n/a":
                to = resolve(kind, row[n].strip(), path)
                if to != row[n].strip():
                    row[n] = to
    return write(rows).encode(code)


def _fix_loot(raw, path, resolve, _lost):
    value = _json(raw)

    def walk(node):
        if isinstance(node, dict):
            for key, child in node.items():
                node[key] = walk(child)
        elif isinstance(node, list):
            out = []
            for child in node:
                data = child.get("data") if isinstance(child, dict) else None
                if isinstance(data, dict) and data.get("type") == "trinket" and isinstance(data.get("id"), str):
                    to = resolve("trinket", data["id"], path)
                    if to is None:
                        continue
                    data["id"] = to
                out.append(walk(child))
            if node and not out:                   # an empty loot table is not a thing the game's files have
                out = [{"type": "nothing", "chances": 1, "data": {}}]
            return out
        return node
    return mm.dump_json(walk(value)).encode()


def _fix_mash(raw, path, resolve, lost):
    """A group that calls a monster the game does not have cannot appear, so the whole line goes."""
    text, code = _decode(raw)
    out = []
    for line in text.splitlines(keepends=True):
        names = sorted(t.strip('"') for t in mm._mash_types(line)) if ".types" in line.split("//")[0] else ()
        for name in filter(None, names):
            to = resolve("monster", name, path)
            if to is None:
                lost["mash"][path] += 1
                break
            if to != name:
                line = re.sub(rf'(?<![\w"]){re.escape(name)}(?!\w)|"{re.escape(name)}"', to, line)
        else:
            out.append(line)
    return "".join(out).encode(code)


def _stem(goal_id):
    return goal_id.rsplit("_", 1)[0]


def _fix_quests(value, path, resolve, quest_curios, goals_elsewhere, lost):
    """Goals without a target go; a quest type that offered one gets a goal of the same family."""
    goals, gone = [], set()
    for goal in value.get("goals", ()) if isinstance(value.get("goals"), list) else ():
        data = goal.get("data") if isinstance(goal, dict) else None
        alive = True
        if isinstance(data, dict):
            names = data.get("monster_class_ids")
            if isinstance(names, list) and names:
                data["monster_class_ids"] = [t for n in names if isinstance(n, str) for t in [resolve("monster", n, path)] if t]
                alive = bool(data["monster_class_ids"])
            if quest_curios and isinstance(data.get("curio_name"), str) and data["curio_name"]:
                to = resolve("curio", data["curio_name"], path)
                alive = alive and to is not None
                data["curio_name"] = to or data["curio_name"]
        if alive:
            goals.append(goal)
        elif isinstance(goal.get("id"), str):
            gone.add(goal["id"])
    if not gone:
        return set()
    value["goals"] = goals
    here = [g["id"] for g in goals if isinstance(g, dict) and isinstance(g.get("id"), str)]
    gone -= {*here, *goals_elsewhere}
    lost["goals"] += [f"{path} · {g}" for g in sorted(gone)]
    if isinstance(value.get("town_progression_goal_ids"), list):
        value["town_progression_goal_ids"] = [g for g in value["town_progression_goal_ids"] if g not in gone]
    types, dead = [], set()
    for kind in mc._rows(value, "types"):
        lists = mc._rows(kind, "goal_lists")
        for entry in list(lists):
            offers, out = entry.get("goals") if isinstance(entry.get("goals"), list) else [], []
            for offer in offers:
                left = [g for g in offer if g not in gone] if isinstance(offer, list) else offer
                if offer and not left:
                    family = [g for g in here if _stem(g) in {_stem(x) for x in offer}]
                    left = family[:1]
                    if not left:
                        continue
                if left == offer or left not in out and left not in offers:
                    out.append(left)
            entry["goals"] = out
            if offers and not out:
                lists.remove(entry)
                dead.add((entry.get("dungeon"), kind.get("id")))
        if "goal_lists" in kind:
            kind["goal_lists"] = lists
        if lists or not dead or "goal_lists" not in kind:
            types.append(kind)
    if "types" in value:
        value["types"] = types
    return dead


def _fix_plots(value, path, goals, lost):
    """Story quests whose goal is in neither game list go; the next one in the chain follows the one before."""
    before = {}
    rows = []
    for quest in mc._rows(value, "plot_quests"):
        body = quest.get("quest") if isinstance(quest.get("quest"), dict) else {}
        ids = body.get("goal_ids")
        if isinstance(ids, list) and any(g not in goals for g in ids):
            body["goal_ids"] = [g for g in ids if g in goals]
            if not body["goal_ids"]:
                before[quest.get("id")] = quest.get("plot_quest_dependency") or ""
                lost["plots"].append(f"{path} · {quest.get('id')}")
                continue
        rows.append(quest)
    if before:
        value["plot_quests"] = rows
    return before


def _relink(value, before):
    """Point everything that waited for a removed story quest to the one before it."""
    def earlier(name):
        seen = set()
        while name in before and name not in seen:
            seen.add(name)
            name = before[name]
        return name
    changed = False
    if isinstance(value, dict):
        for key, child in value.items():
            if key in ("plot_quest_dependency", "required_plot_quest", "access_if_plot_finished") and child in before:
                value[key], changed = earlier(child), True
            else:
                changed |= _relink(child, before)
    elif isinstance(value, list):
        for child in value:
            changed |= _relink(child, before)
    return changed


def _drop_generated(value, dead, dungeon=None):
    """Random quests of a type that has no goal left in that dungeon."""
    changed = False
    if isinstance(value, dict):
        dungeon = value.get("dungeon", dungeon)
        for key, child in value.items():
            if key == "generated_quest_table" and isinstance(child, list):
                for n, row in enumerate(child):
                    left = [e for e in row if not (isinstance(e, dict) and (dungeon, e.get("type")) in dead)] if isinstance(row, list) else row
                    if left != row:
                        child[n], changed = left, True
            else:
                changed |= _drop_generated(child, dead, dungeon)
    elif isinstance(value, list):
        for child in value:
            changed |= _drop_generated(child, dead, dungeon)
    return changed


def _fix(plan, br, original, choices):
    copy = plan.copy
    polarity = _dd1_quirks(original)
    known = Known(br, copy)
    resolve = Resolver(plan, known, choices, polarity)
    lost = {"curio_rows": [], "goals": [], "plots": [], "mash": Counter()}
    unreadable = []

    def repair(low, call):
        """Change the file only when the repaired data differs, so untouched files stay byte for byte."""
        raw = copy.raw(low)
        if not raw:
            return
        try:
            out = call(raw)
        except (ValueError, TypeError, AttributeError, KeyError, csv.Error, RecursionError):
            unreadable.append(copy.path(low))
            return
        if out is not None and not _same_data(low, raw, out):
            copy.put(low, out)
    for pattern, fixer in ((PROPS, _fix_props), (TYPES_CSV, _fix_library), (LOOT, _fix_loot), (MASH, _fix_mash)):
        for low in copy.find(pattern):
            repair(low, lambda raw, low=low, fixer=fixer: fixer(raw, copy.path(low), resolve, lost))

    def goal_ids(view, lows):
        return {g["id"] for low in lows for g in mc._rows(_json(view.raw(low) or b""), "goals") if isinstance(g.get("id"), str)}
    game_goals = goal_ids(br, [low for low in br.files if re.search(QUESTS, low) and low not in copy.files])
    dead = set()
    for low in copy.find(QUESTS):
        def quests(raw, low=low):
            value = _json(raw)
            dead.update(_fix_quests(value, copy.path(low), resolve, low in br.files, game_goals, lost))
            return mm.dump_json(value).encode()
        repair(low, quests)
    before, goals = {}, game_goals | goal_ids(copy, copy.find(QUESTS))
    for low in copy.find(PLOTS):
        def plots(raw, low=low):
            value = _json(raw)
            before.update(_fix_plots(value, copy.path(low), goals, lost))
            return mm.dump_json(value).encode()
        repair(low, plots)
    for low in copy.find(r"(^|/)campaign/.*\.json$") if before or dead else ():
        def links(raw):
            value = _json(raw)
            return mm.dump_json(value).encode() if _relink(value, before) | _drop_generated(value, dead) else None
        repair(low, links)
    for code, rows in (("goals_removed", lost["goals"]), ("plots_removed", lost["plots"]), ("curio_rows_removed", lost["curio_rows"])):
        if rows:
            plan.add("warning", code, rows)
    if lost["mash"]:
        plan.add("warning", "groups_removed", [f"{p} ({n})" for p, n in sorted(lost["mash"].items())], sum(lost["mash"].values()))
    if unreadable:
        plan.add("warning", "unreadable_data", sorted(unreadable))
    for kind in {r["kind"] for r in plan.replaced.values()}:
        plan.options[kind] = sorted(known.br[kind].values(), key=str.casefold)


def _same_data(low, a, b):
    if low.endswith(".json"):
        return _json(a) == _json(b)
    if low.endswith(".csv"):
        return _table(_decode(a)[0])[0] == _table(_decode(b)[0])[0]
    return a == b


def _dd1_quirks(original):
    """{lower id: is it a good one} of Darkest Dungeon 1, for "any quirk of that sort"."""
    raw = original.read("shared/quirk/quirk_library.json")[1] if original.root is not None else None
    return {q["id"].casefold(): q.get("is_positive") is True for q in mc._rows(_json(raw), "quirks")
            if isinstance(q.get("id"), str)} if raw else {}


def _monster_art(plan, br, original, borrow):
    """Monsters the mod only changes: their pictures are in Darkest Dungeon 1 and not in Black Reliquary."""
    copy = plan.copy
    variants = {}
    for low in copy.files:
        parts = low.split("/")
        if len(parts) == 4 and parts[0] == "monsters" and parts[3] == parts[2] + ".info.darkest" and low not in br.files:
            variants.setdefault(parts[1], set()).add(parts[2])

    def undrawn():
        """{family: its variants without a sprite}: a family needs a .skel and each variant its .art.darkest."""
        have = {p for view in (copy, br) for p in view.files if p.startswith("monsters/")}
        drawn = {p.split("/")[1] for p in have if p.endswith(".skel")}
        rows = {fam: {v for v in names if fam not in drawn or f"monsters/{fam}/{v}/{v}.art.darkest" not in have} for fam, names in variants.items()}
        return {fam: names for fam, names in rows.items() if names}
    short = undrawn()
    if not short:
        return
    taken = set()
    for root in original._roots if borrow else ():
        for folder in Tree(root).folders("monsters"):
            fam = folder.name.lower()
            if fam not in short:
                continue
            rows = list(mb._walk(folder))
            # Other members of the family are not needed; shared folders (anim, fx) are.
            others = {rel.lower().split("/")[0] for rel, _, _ in rows if rel.lower().endswith(".info.darkest")} - variants[fam]
            for rel, file, size in rows:
                low = f"monsters/{fam}/{rel.lower()}"
                if rel.lower().split("/")[0] in others or low.endswith(".info.darkest") or low in br.files or low in copy.mod.files:
                    continue
                copy.files[low] = (f"monsters/{folder.name}/{rel}", size, file.stat().st_mtime_ns)
                copy.extra[low] = file
                taken.add(fam)
    left = undrawn() if taken else short
    done = sorted(v for fam in short for v in short[fam] - left.get(fam, set()))
    still = sorted(v for names in left.values() for v in names)
    if done:
        plan.add("warning", "art_borrowed", done)
    if still:
        plan.add("warning", "art_missing" if borrow or original.root is None else "art_missing_can_borrow", still)


def _retitle(plan):
    low = "project.xml"
    raw = plan.copy.raw(low) if low in plan.copy.files else None
    if not raw or not mb._TITLE.search(_decode(raw)[0]):
        plan.copy.files[low] = ("project.xml", 0, 0)
        plan.copy.put(low, mb._project_xml(plan.title, "whole", [plan.source], f"Copy of {plan.source} for Black Reliquary, made with DD Viewer."))
        return
    text, code = _decode(raw)
    text = mb._TITLE.sub(lambda _: f"<Title>{escape(plan.title)}</Title>", text, count=1)
    # Without this the copy would count as the Workshop original.
    text = re.sub(r"[ \t]*<PublishedFileId>.*?</PublishedFileId>\s*?(?:\r?\n)?", "", text, flags=re.S | re.I)
    plan.copy.put(low, text.encode(code))


def build(mod, br, original, *, title="", choices=None, borrow_art=False):
    """BrPlan of ``mod`` (file view) for ``br`` (file view). ``original``: Darkest Dungeon 1. Reads only."""
    if not mc.is_black_reliquary(br.files):
        raise OverwriteRefused("not_reliquary", br.folder)
    fields = mc._fields(mod)
    source = fields.get("Title") or mod.folder
    plan = BrPlan(source, " ".join((title or "").split())[:80] or f"{source} (BR)", Copy(mod))
    h = sha256()
    for low in sorted(mod.files):
        h.update(f"{low}\0{mod.files[low][1]}\0{mod.files[low][2]}\0".encode())
    plan.source_digest = h.hexdigest()
    _keep_out(plan)
    _overlaps(plan, br, original)
    whole = sorted(plan.copy.path(p) for p in SHARED_LISTS if p in plan.copy.files and p not in br.files)
    if whole:
        plan.add("info", "whole_dd1_lists", whole)
    _fix(plan, br, original, choices or {})
    _monster_art(plan, br, original, borrow_art)
    _retitle(plan)
    if not any("/" in low for low in plan.copy.files):
        plan.add("error", "nothing_left")
    run = mc._Run([plan.copy], br, lambda: False, {})
    run.wrong_game()
    left = sorted(f"{path} · {detail}" for rows in run._found.values() for path, detail in rows)
    if left:
        plan.add("warning", "still_missing", left)
    return plan


# ------------------------------------------------------------------ service

class BrConvertService:
    """Commands with JSON-able arguments."""

    def __init__(self, app_root=None, forbidden=()):
        self.app_root, self.forbidden, self.reader = app_root, tuple(forbidden), ModFileReader()

    @staticmethod
    def games(paths=()):
        return find_games(paths)

    # -- the user's choices survive an update of the mod and serve other mods as well
    def choices(self):
        if self.app_root is None:
            return {}
        try:
            value = json.loads((Path(self.app_root) / CHOICES).read_text(encoding="utf-8"))["choices"]
            return {k: v for k, v in value.items() if isinstance(v, str)}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return {}

    def _with(self, choices):
        """The remembered choices and these on top; None forgets one."""
        return {k: v for k, v in {**self.choices(), **(choices or {})}.items() if v is not None}

    def _remember(self, choices):
        kept = self._with(choices)
        if self.app_root is None or kept == self.choices():
            return
        root = _check_root(Path(self.app_root))
        root.mkdir(parents=True, exist_ok=True)
        temp = root / f".{CHOICES}.{uuid4().hex}"
        try:
            temp.write_text(json.dumps({"schema": 1, "choices": dict(sorted(kept.items())[:MAX_CHOICES])}, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(temp, root / CHOICES)
        finally:
            temp.unlink(missing_ok=True)

    def _build(self, source, br, dd1, title, choices, borrow_art):
        for key, value in (choices or {}).items():
            if not isinstance(key, str) or not isinstance(value, str | None) or key.split(" ")[0] not in KINDS:
                raise OverwriteRefused("bad_choice", str(key))
        if not br:
            raise OverwriteRefused("no_reliquary")
        if dd1 and (not mb.is_game_folder(dd1) or is_reliquary_folder(dd1)):
            raise OverwriteRefused("not_dd1", str(dd1))
        mod = open_mod(self.reader, source)
        game = _open(self.reader, br, SourceType.BASE_GAME)
        return build(mod, game, mb.Original(dd1 or None), title=title, choices=self._with(choices), borrow_art=borrow_art is True)

    def plan(self, source, *, br=None, dd1=None, title="", choices=None, borrow_art=False):
        try:
            plan = self._build(source, br, dd1, title, choices, borrow_art)
            return {"refused": None, "plan": {**plan.as_dict(), "before": self._before(source, plan)}}
        except (OverwriteRefused, mb.BuildRefused) as error:
            return {"refused": error.reason, "detail": error.detail, "plan": None}
        except OSError as error:
            return {"refused": "unreadable", "detail": error.strerror or str(error), "plan": None}

    def _before(self, source, plan):
        """The last copy made from this mod in the program's folder, and whether the mod changed since."""
        folder = Path(self.app_root) / FOLDER if self.app_root is not None else None
        for made in sorted(folder.glob("*_br_*"), reverse=True) if folder is not None and folder.is_dir() else ():
            try:
                value = json.loads((made / MANIFEST).read_text(encoding="utf-8"))
                if value["kind"] == "br" and value["source_folder"] == str(Path(source)):
                    return {"folder": str(made), "made_at": value["exported_at"], "mod_changed": value["source_digest"] != plan.source_digest}
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return None

    def write(self, source, digest, *, br=None, dd1=None, title="", choices=None, borrow_art=False, accepted=False,
              destination=None, forbidden=(), clock=None):
        """approved_write: only the previewed plan, into a new folder, complete or not at all."""
        try:
            if accepted is not True:
                raise OverwriteRefused("not_confirmed")
            plan = self._build(source, br, dd1, title, choices, borrow_art)
            if not plan.ok:
                raise OverwriteRefused("has_errors")
            if plan.digest != digest:
                raise OverwriteRefused("changed_since_preview")
            base = self._base(destination, (source, br, *([dd1] if dd1 else []), *forbidden, *self.forbidden))
            stamp = (clock or (lambda: datetime.now(timezone.utc)))()
            name = suggest_name(plan.source)
            name = ("mod" if name == "my_dlc" else name) + "_BR"
            final = base / f"{stamp:%Y%m%d-%H%M%S}_br_{name}"
            if final.exists():
                raise OverwriteRefused("already_exists", str(final))
            base.mkdir(parents=True, exist_ok=True)
            need = sum(size for _, size, _ in plan.copy.files.values())
            if shutil.disk_usage(base).free < need:
                raise OverwriteRefused("no_space", f"{need / 1048576:.0f} MB")
            _fill(base, final, plan, name, stamp, str(Path(source)))
            self._remember(choices or {})
        except (OverwriteRefused, mb.BuildRefused) as error:
            return {"refused": error.reason, "detail": error.detail, "folder": None}
        except OSError as error:
            return {"refused": "io", "detail": error.strerror or str(error), "folder": None}
        return {"refused": None, "folder": str(final), "name": name, "files": len(plan.copy.files)}

    def _base(self, destination, forbidden):
        if destination:
            here = Path(destination)
            reason = refuse_reason(here, forbidden)
            if reason:
                raise OverwriteRefused(reason, str(here))
            if not here.is_dir():
                raise OverwriteRefused("folder_missing", str(here))
            return here.resolve()
        if self.app_root is None:
            raise OverwriteRefused("no_app_data")
        here = (_check_root(Path(self.app_root)) / FOLDER).resolve()
        if any(here.is_relative_to(Path(other).resolve()) for other in forbidden):
            raise OverwriteRefused("source_or_program_folder", str(here))
        return here


def _fill(base, final, plan, name, stamp, source):
    temp, copy = base / f".tmp-{uuid4().hex}", plan.copy
    temp.mkdir()
    try:
        for low, (path, size, _) in sorted(copy.files.items()):
            if low in copy.content:
                _write(temp, f"{name}/{path}", copy.content[low])
                continue
            out = temp / name / path               # both come from a folder listing, never from text
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(copy.extra.get(low) or copy.mod.scope.root / path, out, follow_symlinks=False)
            if out.stat().st_size != size:
                raise OverwriteRefused("changed_since_preview", path)
        _write(temp, GUIDE_NAME, GUIDE.format(title=plan.title, line="=" * 40, source=plan.source, name=name).replace("\n", "\r\n").encode("utf-8-sig"))
        report = {k: v for k, v in plan.as_dict().items() if k != "options"}
        manifest = {"schema": 1, "kind": "br", "source_folder": source, "source_digest": plan.source_digest,
                    "exported_at": stamp.isoformat(timespec="seconds"), **report,
                    "changed_sha256": {copy.path(low): sha256(raw).hexdigest() for low, raw in sorted(copy.content.items())}}
        _write(temp, MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=2).encode())
        os.replace(temp, final)
    except BaseException:
        shutil.rmtree(temp, ignore_errors=True)
        raise


def _command(name):
    return lambda service, **kw: getattr(service, name)(**kw)


COMMANDS = {
    "mod.br.games": {"handler": _command("games"), "access": "read"},
    "mod.br.plan": {"handler": _command("plan"), "access": "read"},
    "mod.br.write": {"handler": _command("write"), "access": "approved_write"},
}
ADDRESS = f"dd1://{ROUTE}"
