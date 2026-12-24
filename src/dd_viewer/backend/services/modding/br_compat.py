"""Making a mod that Black Reliquary can use too: the check while it is made, and the supplement mod.

``check`` reads the mod as it is right now (a screen's preview, a saved copy or a folder) and says what
Black Reliquary does not have, what to use instead and which of the three ways fits. The answer comes from
the conversion itself (br_convert.build), so the notice and the converted copy never disagree. Effects,
buffs and loot tables are looked up as well, but only reported when Darkest Dungeon 1 has them.

``supplement_plan`` / ``supplement_write`` make a mod that adds only entries Black Reliquary lacks, read from
the user's own Darkest Dungeon 1 and with everything they need. IDs Black Reliquary has are never written.
NOT CONFIRMED IN THE GAME: that the entries are there in time when this mod is read first.
Rules and assumptions: docs/architecture/BR-COMPAT-20261224.md.
"""
import csv
from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import shutil
from uuid import UUID, uuid4
from xml.sax.saxutils import quoteattr

from dd_viewer.backend.localization.loc2 import SUFFIX, Loc2Error, compile_string_table, table_entries
from dd_viewer.backend.services.modding import br_convert as bc
from dd_viewer.backend.services.modding import mod_builder as mb
from dd_viewer.backend.services.modding import mod_check as mc
from dd_viewer.backend.services.modding import mod_merge as mm
from dd_viewer.backend.services.modding.overwrite_package import OverwriteRefused
from dd_viewer.backend.settings.ui_layout_storage import _check_root
from dd_viewer.backend.settings.workspace_export import _write
from dd_viewer.shared.models.br_convert import REPLACEMENTS
from dd_viewer.shared.models.curio import loot_table_ids, split_library
from dd_viewer.shared.models.dlc_package import OFFICIAL_NUMBERS
from dd_viewer.shared.models.identity import SourceType

SETTING = "br_compat.json"
TITLE, TEST_TITLE, PROBE_TITLE = "DD1 Supplement (testing)", "DD1 Supplement test", "DD1 Supplement test - caller"
PREFIX = "ddsupp"
# What the supplement can add; trinkets are only listed because they hang on hero classes, sets and rarities.
MAKES = ("quirk", "disease", "curio_type", "curio", "monster")
LISTED = (*MAKES, "trinket")
NAMED = ("effect", "buff", "loot_table")           # looked up by the check on top of br_convert.KINDS
_DLC = re.compile(r"^dlc/[^/]+/(?:features/[^/]+/)?", re.I)
# Where the game's own data lives. An install also holds tools (ddmodloader), files of one game mode
# (modes/bloodmoon) and add-on DLC folders; none of that is the original game's normal campaign.
_DATA = frozenset(("campaign", "curios", "dungeons", "effects", "heroes", "inventory", "loot", "monsters", "raid", "shared", "trinkets"))
_BRAINS = r"\.monster_brains\.json$"
_TEXTS = {"monster": ("str_monstername_",), "quirk": ("str_quirk_",), "disease": ("str_quirk_",),
          "curio": ("str_curio_",), "curio_type": ("str_curio_",)}
# Fields of a monster's info file that name another monster by its ID, or by its folder (observed in both games).
_MONSTER_IDS = (".monster_class_id", ".monster_class_ids", ".random_monster_class_ids", ".captor_full_monster_class", ".captor_empty_monster_class")
_MONSTER_FOLDERS = (".base_class", ".always_guard_actor_base_class_ids", ".performing_monster_captor_base_class",
                    ".damage_heal_base_class_ids", ".target_base_class_id", ".monster_class")
_OUTCOMES = {"Quirk": "quirk", "Disease": "disease", "Effect": "effect", "Loot": "loot_table"}

GUIDE = """{title}
========================================
시험 중인 기능입니다. 게임에서 확인된 적이 없습니다.

검은 성물에 없는 다키스트 던전 1의 항목 {count}개를 내 게임에서 꺼내 담은 모드입니다.
검은 성물에 이미 있는 항목은 들어 있지 않습니다.

넣는 방법
1. 이 안의 모드 폴더({folders})를 검은 성물(Black Reliquary) 설치 폴더의 mods 폴더에 복사하세요.
2. 게임의 모드 목록에서 {main}을(를) 맨 아래에 두세요. 아래에 있는 모드가 먼저 읽힙니다.
3. 쓰던 캠페인 말고 새 저장 칸에서 확인하세요.
{test}
게임 원본의 데이터와 그림이 들어 있으니 공유하거나 올리지 마세요. 필요한 사람은 각자 자기 게임에서 만들어야 합니다.

Experimental, never confirmed in the game. Copy the mod folder(s) into the mods folder of Black Reliquary and keep
{main} at the BOTTOM of the mod list. Do not share: it holds original game data.
"""
TEST_GUIDE = """
시험 순서
가. {probe}만 켜고 게임을 시작합니다. 없는 항목을 부르므로 오류 창이 나와야 정상입니다.
나. {probe}와 {main}을 함께 켜고, {main}을 맨 아래에 둡니다. 오류 창이 없어지면 성공입니다.
다. 마을까지 들어간 뒤 두 모드를 모두 끕니다.
"""


class Draft:
    """Files that exist only in memory, seen like a mod folder (ModFiles)."""

    def __init__(self, files, folder="draft"):
        self.id, self.folder, self.problems, self.scope = uuid4(), folder, {}, None
        self.rows = {p.lower(): (p, r) for p, r in files.items()}
        self.files = {low: (p, len(r), 0) for low, (p, r) in self.rows.items()}

    def path(self, low):
        return self.files[low][0]

    def raw(self, low, *_):
        return self.rows[low][1]

    def digest(self, low):
        return sha256(self.rows[low][1]).hexdigest()


# ------------------------------------------------------------------ what a game has

def _lines(text):
    """(record name, {".field": [values]}, the record's text). A repeated field adds to the first."""
    for line in mc._joined(text).splitlines():
        found = re.match(r"\s*(\w+)\s*:(.*)", line)
        if not found:
            continue
        fields, current = {}, None
        for token in re.findall(r'"[^"]*"|//.*|[^\s"]+', found[2]):
            if token.startswith("//"):
                break
            if re.fullmatch(r"\.[A-Za-z_]\w*", token):
                current = fields.setdefault(token, [])
            elif current is not None and token.strip('"'):
                current.append(token.strip('"'))
        yield found[1], fields, line.strip()


def _ids(node, key=None):
    """(list name, row) of every object with an ID in a JSON file."""
    if isinstance(node, dict):
        for name, child in node.items():
            yield from _ids(child, name)
    elif isinstance(node, list):
        for child in node:
            if isinstance(child, dict) and isinstance(child.get("id"), str):
                yield key, child
            else:
                yield from _ids(child, key)


def _original(low):
    """Data of the original game or an official DLC, by its path in the install."""
    if low.startswith("dlc/") and low.split("/")[1].split("_")[0] not in OFFICIAL_NUMBERS:
        return False
    return _DLC.sub("", low).split("/")[0] in _DATA


class Index:
    """{kind: {lower id: (id, path, data)}} of one game or mod. A later file wins; DLC is read after the base game."""

    def __init__(self, view, only=None):
        self.view = view
        self.all = {k: {} for k in (*LISTED, *NAMED, "brain")}
        self.prologue = self.props_header = self._folders = None
        for low in sorted(view.files, key=lambda p: (p.startswith("dlc/"), p)):
            if only is None or only(low):
                self._read(low)

    def _put(self, kind, name, path, data):
        self.all[kind][name.casefold()] = (name, path, data)

    def _read(self, low):
        view = self.view
        monster = re.search(bc.MONSTER, low)
        if monster:
            self._put("monster", view.path(low).rsplit("/", 1)[-1][:-len(".info.darkest")], low, None)
        elif re.search(bc.PROPS, low):
            rows = _csv(view.raw(low))
            self.props_header = self.props_header or tuple(rows[:1])
            for row in rows[1:]:
                if len(row) > 2 and row[0].strip():
                    self._put("curio", row[0].strip(), low, row)
        elif re.search(bc.TYPES_CSV, low):
            prologue, blocks = split_library(_csv(view.raw(low)))
            self.prologue = self.prologue or tuple(prologue)
            for block in blocks:
                for name in _block_ids(block):
                    self._put("curio_type", name, low, block)
        elif re.search(bc.QUIRKS, low):
            for row in self._list(low, "quirks"):
                self._put("disease" if row.get("is_disease") is True else "quirk", row["id"], low, row)
        elif re.search(bc.TRINKETS, low):
            for row in self._list(low, "entries"):
                self._put("trinket", row["id"], low, None)
        elif low.endswith(".buffs.json"):
            for row in self._list(low, "buffs"):
                self._put("buff", row["id"], low, row)
        elif re.search(bc.LOOT, low):
            for row in self._list(low, "loot_tables"):        # one ID has a row per difficulty and dungeon
                have = self.all["loot_table"].get(row["id"].casefold())
                rows = have[2] if have and have[1] == low else []
                self._put("loot_table", row["id"], low, [*rows, row])
        elif low.endswith(".effects.darkest"):
            for head, fields, text in _lines(mc._text(view.raw(low))):
                for name in fields.get(".name", ())[:1] if head == "effect" else ():
                    self._put("effect", name, low, (text, fields))
        elif re.search(_BRAINS, low):
            for key, row in _ids(bc._json(view.raw(low) or b"")):
                self._put("brain", row["id"], low, (key, row))

    def _list(self, low, name):
        return [r for r in mc._rows(bc._json(self.view.raw(low) or b""), name) if isinstance(r.get("id"), str) and r["id"]]

    def folder(self, name):
        """The monsters kept in one monsters/<folder>."""
        if self._folders is None:
            self._folders = {}
            for monster, low, _ in self.all["monster"].values():
                parts = _DLC.sub("", low).split("/")
                if parts[0] == "monsters" and len(parts) > 3:
                    self._folders.setdefault(parts[1], []).append(monster)
        return self._folders.get(name.casefold(), [])

    def get(self, kind, name):
        low = name.casefold()
        if kind in ("quirk", "disease"):                       # a table may call one by the other's name
            return self.all["quirk"].get(low) or self.all["disease"].get(low)
        return self.all[kind].get(low)

    def kind(self, kind, name):
        """Where an ID really is: a "Quirk" result can name a disease."""
        return "disease" if kind == "quirk" and name.casefold() not in self.all["quirk"] else \
            "quirk" if kind == "disease" and name.casefold() not in self.all["disease"] else kind

    def references(self, kind, name):
        """(kind, id) that one entry points to."""
        name, low, data = self.get(kind, name)
        if kind in ("quirk", "disease"):
            yield from (("buff", b) for b in data.get("buffs") or () if isinstance(b, str))
        elif kind == "curio":
            if data[2].strip() and data[2].strip().casefold() not in mc.BUILT_IN_CURIO_TYPES:
                yield "curio_type", data[2].strip()
        elif kind == "curio_type":
            yield from block_references(data)
        elif kind == "effect":
            for key, to in ((".buff_ids", "buff"), (".disease", "disease"), (".summon_monsters", "monster"), (".riposte_effect", "effect")):
                yield from ((to, t) for t in data[1].get(key, ()))
        elif kind == "loot_table":
            yield from loot_references(data)
        elif kind == "monster":
            yield from info_references(mc._text(self.view.raw(low)))
            for folder in info_folders(mc._text(self.view.raw(low))):
                # The one of the same difficulty (miller_B -> its B companion), or all of them.
                have = self.folder(folder)
                yield "folder", (folder, tuple(m for m in have if m[-2:].casefold() == name[-2:].casefold()) or tuple(have))


def info_references(text):
    for head, fields, _ in _lines(text):
        for key, values in fields.items():
            if key.endswith(("effect", "effects")):
                yield from (("effect", t) for t in values)
            elif key in _MONSTER_IDS:
                yield from (("monster", t) for t in values)
        if head == "loot":
            yield from (("loot_table", t) for t in fields.get(".code", ()))
        elif head == "monster_brain":
            yield from (("brain", t) for t in fields.get(".id", ()))


def info_folders(text):
    return {value for _, fields, _ in _lines(text) for key in _MONSTER_FOLDERS for value in fields.get(key, ())}


def loot_references(rows):
    for row in rows:
        for entry in row.get("entries") or ():
            data = entry.get("data") if isinstance(entry, dict) else None
            if isinstance(data, dict) and isinstance(data.get("table_id"), str):
                yield "loot_table", data["table_id"]


def _csv(raw):
    text = bc._decode(raw or b"")[0]
    try:
        return list(csv.reader(io.StringIO(text, newline=""), delimiter=";" if ";" in text.split("\n")[0] else ","))
    except csv.Error:
        return []


def _cell(row, n):
    return row[n].strip() if len(row) > n else ""


def _block_ids(block):
    return [_cell(row, 2) for above, row in zip(block, block[1:]) if _cell(above, 2) == "ID STRING" and _cell(row, 2)]


def block_references(block):
    for row in block:
        kind = _OUTCOMES.get(_cell(row, 4)) or _OUTCOMES.get(_cell(row, 5))
        for n in (7, 10, 13):
            name = _cell(row, n)
            if kind and name and name.casefold() not in ("n/a", *bc.WORDS.get(kind, ()), *bc.WORDS["quirk"]):
                yield from ((kind, t) for t in (loot_table_ids(name) if kind == "loot_table" else (name,)))


# ------------------------------------------------------------------ the check while making a mod

def _draft_names(view):
    """(kind, id, path) of the effects, buffs and loot tables a mod's own data points to."""
    own = Index(view)
    for kind in ("quirk", "disease", "curio_type", "effect", "loot_table", "monster"):
        for name, low, _ in own.all[kind].values():
            for to, target in own.references(kind, name):
                if to in NAMED and own.get(to, target) is None:
                    yield to, target, view.path(low)


def check(view, br, original, br_index, dd1_index, choices=None):
    """What Black Reliquary would miss in this mod. ``dd1_index`` may be None."""
    plan = bc.build(view, br, original, choices=choices)
    found = {f["code"]: f for f in plan.findings}
    rows = [{**r, "supplement": bool(dd1_index and r["kind"] in MAKES and dd1_index.get(r["kind"], r["id"]))}
            for _, r in sorted(plan.replaced.items())]
    more = {}
    for kind, name, path in _draft_names(view):
        if dd1_index and br_index.get(kind, name) is None and dd1_index.get(kind, name):
            files = more.setdefault((kind, name), [])
            if path not in files:
                files.append(path)
    rows += [{"kind": k, "id": n, "to": None, "by": "unchecked", "files": files, "supplement": False}
             for (k, n), files in sorted(more.items())]
    kept = [p for p, why in plan.removed if why == "reliquary_kept"]
    report = {"references": rows, "overlap": sorted({*plan.merged, *kept}),
              "programs": found["programs_left_out"]["paths"] if "programs_left_out" in found else [],
              "art": next((found[c]["paths"] for c in ("art_missing_can_borrow", "art_missing") if c in found), [])}
    if dd1_index is not None:                      # a new monster's pictures are the author's to supply
        report["art"] = [dd1_index.get("monster", v)[0] for v in report["art"] if dd1_index.get("monster", v)]
    return {**report, "fits": not any(report.values()), "dd1": dd1_index is not None}


# ------------------------------------------------------------------ the supplement mod

@dataclass
class Supplement:
    title: str
    picks: list
    copy: bc.Copy
    probe: dict = field(default_factory=dict)       # path -> bytes of the test's second mod
    made: list = field(default_factory=list)        # (kind, id, needed only by others)
    findings: list = field(default_factory=list)

    def add(self, level, code, paths=(), count=None):
        self.findings.append({"level": level, "code": code, "count": len(paths) if count is None else count, "paths": list(paths)})

    @property
    def ok(self):
        return bool(self.made) and not any(f["level"] == "error" for f in self.findings)

    @property
    def digest(self):
        h = sha256(self.title.encode())
        for low in sorted(self.copy.files):
            path, size, stamp = self.copy.files[low]
            raw = self.copy.content.get(low)
            h.update(f"\0{path}\0{size}\0{stamp}\0{sha256(raw).hexdigest() if raw is not None else ''}".encode())
        for path, raw in sorted(self.probe.items()):
            h.update(f"\0{path}\0{sha256(raw).hexdigest()}".encode())
        return h.hexdigest()

    def as_dict(self):
        return {"ok": self.ok, "title": self.title, "digest": self.digest, "picks": self.picks,
                "made": [{"kind": k, "id": n, "needed": needed} for k, n, needed in self.made],
                "files": sorted(p for p, _, _ in self.copy.files.values()), "probe": sorted(self.probe),
                "size": sum(s for _, s, _ in self.copy.files.values()), "findings": self.findings}


def missing(br_index, dd1_index):
    """Entries of Darkest Dungeon 1 that Black Reliquary does not have."""
    return [{"kind": kind, "id": name, "path": dd1_index.view.path(low), "makes": kind in MAKES}
            for kind in LISTED for _, (name, low, _) in sorted(dd1_index.all[kind].items()) if br_index.get(kind, name) is None]


def trial_picks(br_index, dd1_index):
    """A small set: the IDs the game is known to stop at, and the missing monster with the fewest needs."""
    rows = [(key.split(" ")[0], key.split(" ")[1]) for key in REPLACEMENTS]
    picks = [(k, n) for k, n in rows if dd1_index.get(k, n) and br_index.get(k, n) is None]
    view, families = dd1_index.view, {}
    for low, (_, size, _) in view.files.items():
        parts = _DLC.sub("", low).split("/")
        if parts[0] == "monsters" and len(parts) > 2:
            total, drawn = families.get(parts[1], (0, False))
            families[parts[1]] = total + size, drawn or low.endswith(".skel")
    small = []
    for name, low, _ in dd1_index.all["monster"].values():
        parts = _DLC.sub("", low).split("/")
        family = families.get(parts[1], (0, False)) if parts[0] == "monsters" and len(parts) > 2 else (0, False)
        if family[1] and br_index.get("monster", name) is None:
            small.append((len(set(_closure(br_index, dd1_index, [("monster", name)])[0])), family[0], name))
    return picks + [("monster", n) for _, _, n in sorted(small)[:1]]


def _closure(br_index, dd1_index, picks):
    """(entries to add in order, references that neither game defines)."""
    queue, done, broken, theirs = list(picks), {}, set(), set()
    while queue:
        kind, name = queue.pop(0)
        if kind == "folder":                       # a link to a family; without any of it the game has nothing to link to
            queue.extend(("monster", m) for m in name[1] if not br_index.folder(name[0]))
            continue
        if br_index.get(kind, name) is not None:
            if kind == "effect" and name.casefold() not in theirs:
                # Black Reliquary kept some effects whose disease it removed ("Rabies"); its own data never uses them.
                theirs.add(name.casefold())
                queue.extend((k, n) for k, n in br_index.references(kind, name) if br_index.get(k, n) or dd1_index.get(k, n))
            continue
        found = dd1_index.get(kind, name)
        if found is None:
            broken.add((kind, name))
            continue
        kind = dd1_index.kind(kind, name)
        if (kind, found[0]) not in done:
            done[kind, found[0]] = None
            queue.extend(dd1_index.references(kind, found[0]))
    return list(done), sorted(broken)


def _family(index, monster):
    return _DLC.sub("", index.get("monster", monster)[1]).split("/")[1]


def _xml(tables):
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<root>"]
    for language, rows in tables.items():
        lines.append(f"  <language id={quoteattr(language)}>")
        lines += [f'    <entry id={quoteattr(k)}><![CDATA[{v.replace("]]>", "]] >")}]]></entry>' for k, v in rows.items()]
        lines.append("  </language>")
    return "\n".join((*lines, "</root>", "")).encode()


def _texts(view, made):
    """Names and descriptions of the added entries, in every language the game has."""
    wanted = {}
    for kind, name in made:
        for head in _TEXTS.get(kind, ()):
            wanted.setdefault(head, set()).add(name.casefold())
    tables = {}
    for low in sorted(view.files, key=lambda p: (p.startswith("dlc/"), p)) if wanted else ():
        if not re.search(r"(^|/)localization/[^/]+$", low) or not low.endswith(SUFFIX.casefold()):
            continue
        try:
            found = table_entries(view.raw(low) or b"")
        except Loc2Error:
            continue
        for language, rows in found.items():
            for key, text in rows:
                small = key.casefold()
                for head, names in wanted.items():
                    # str_quirk_name_<id>, str_curio_title_<id>, str_curio_content_<id>_<result>
                    if small.startswith(head):
                        rest = small[len(head):]
                        parts = rest.split("_")
                        if rest in names or any("_".join(parts[a:b]) in names for a in (0, 1) for b in range(a + 1, len(parts) + 1)):
                            tables.setdefault(language, {})[key] = text
    return tables


def _table(rows):
    out = io.StringIO()
    csv.writer(out, lineterminator="\r\n").writerows(rows)
    return out.getvalue().encode()


def supplement(br, original, br_index, dd1_index, picks, *, test=False):
    """Supplement of the picked entries and what they need. Reads only."""
    dd1 = dd1_index.view
    asked = [(k, n) for k, n in picks if k in MAKES]
    made, broken = _closure(br_index, dd1_index, asked)
    title = TEST_TITLE if test else TITLE
    plan = Supplement(title, [f"{k} {n}" for k, n in asked], bc.Copy(Draft({}, "DD1_Supplement")))
    copy, asked_low = plan.copy, {(k, n.casefold()) for k, n in asked}
    plan.made = [(k, n, (k, n.casefold()) not in asked_low) for k, n in made]
    rows = {}
    for kind, name in made:
        rows.setdefault(kind, []).append(dd1_index.get(kind, name) if kind != "brain" else dd1_index.all["brain"][name.casefold()])

    def put(path, raw):
        copy.files[path.lower()] = (path, 0, 0)
        copy.put(path.lower(), raw)
    names = {n.casefold() for k, n in made}

    def usable(name):
        return isinstance(name, str) and (name.casefold() in names or br_index.get("quirk", name) is not None)
    quirks = []
    for _, _, row in rows.get("quirk", []) + rows.get("disease", []):
        row = dict(row)
        if "random_chance" in row:                 # there to be named, not to be rolled for every hero
            row["random_chance"] = 0
        if isinstance(row.get("incompatible_quirks"), list):
            row["incompatible_quirks"] = [q for q in row["incompatible_quirks"] if usable(q)]
        quirks.append(row)
    if quirks:
        put(f"shared/quirk/{PREFIX}.quirk_library.json", mm.dump_json({"quirks": quirks}).encode())
        plan.add("info", "not_random", [q["id"] for q in quirks])
    if "buff" in rows:
        put(f"shared/buffs/{PREFIX}.buffs.json", mm.dump_json({"buffs": [r for _, _, r in rows["buff"]]}).encode())
    if "effect" in rows:
        put(f"effects/{PREFIX}.effects.darkest", ("\r\n".join(text for _, _, (text, _) in rows["effect"]) + "\r\n").encode())
    if "loot_table" in rows:
        dropped = []

        def trinket(kind, name, _path):
            if br_index.get(kind, name) is not None:
                return name
            dropped.append(name)
        tables = {"loot_tables": [t for _, _, many in rows["loot_table"] for t in many]}
        put(f"loot/{PREFIX}.loot.json", bc._fix_loot(json.dumps(tables).encode(), "", trinket, None))
        if dropped:
            plan.add("info", "trinkets_dropped", sorted(set(dropped)))
    if "curio_type" in rows:
        blocks = {id(b): b for _, _, b in rows["curio_type"]}
        put(f"curios/{PREFIX}_curio_type_library.csv", _table([*(dd1_index.prologue or ()), *(r for b in blocks.values() for r in b)]))
    if "curio" in rows:
        put(f"curios/{PREFIX}_curio_props.csv", _table([*(dd1_index.props_header or ()), *(r for _, _, r in rows["curio"])]))
        _curio_art(plan, br, dd1, [r for _, _, r in rows["curio"]])
    if "brain" in rows:
        lists, folder = {}, "raid/ai"
        for _, low, (key, row) in rows["brain"]:
            lists.setdefault(key or "monster_brains", []).append(row)
            folder = _DLC.sub("", dd1.path(low)).rpartition("/")[0]
        put(f"{folder}/{PREFIX}.monster_brains.json", mm.dump_json(lists).encode())
    for _, low, _ in rows.get("monster", ()):
        put(_DLC.sub("", dd1.path(low)), dd1.raw(low) or b"")
    if "monster" in rows:
        art = bc.BrPlan("", "", copy)
        bc._monster_art(art, br, original, True)
        for found in art.findings:                 # corpses have no pictures of their own in the original either
            lost = [v for v in found["paths"] if any(low.endswith(".skel") and f"monsters/{_family(dd1_index, v)}/" in low for low in dd1.files)]
            if found["code"] == "art_missing" and lost:
                plan.add("warning", "art_missing", lost)
    tables = _texts(dd1, made)
    if tables:
        raw, path = _xml(tables), f"localization/{PREFIX}{SUFFIX}"
        put(path, raw)
        try:
            for name, compiled in compile_string_table(path, raw):
                put(name, compiled)
        except Loc2Error as error:
            plan.add("warning", "loc2_failed", [str(error)])
    if broken:
        plan.add("info", "original_lacks", [f"{k} {n}" for k, n in broken])
    if not made:
        plan.add("error", "nothing_to_add")
        return plan
    clash = [copy.path(low) for low in copy.files if low in br.files]
    if clash:                                      # must not happen: it would change Black Reliquary
        plan.add("error", "would_replace", clash)
    put("project.xml", mb._project_xml(title, "whole", [], "Entries of your own Darkest Dungeon 1 that Black Reliquary lacks. "
                                       "Experimental. Keep at the BOTTOM of the mod list. Do not share. Made with DD Viewer."))
    if test:
        plan.probe, silent = _probe(br_index, dd1_index, asked)
        if not plan.probe:
            plan.add("warning", "no_probe")
        elif silent:
            plan.add("info", "not_called", silent)
    views = [copy, *([Draft(plan.probe, "probe")] if plan.probe else [])]
    run = mc._Run(views, br, lambda: False, {})
    run.wrong_game()
    left = sorted(f"{path} · {detail}" for found in run._found.values() for path, detail in found)
    if left:
        plan.add("warning", "still_missing", left)
    return plan


def _curio_art(plan, br, dd1, rows):
    wanted = {_cell(r, 1).casefold() for r in rows} - {""}
    have = {m[1] for low in (*br.files, *dd1.files) if (m := re.search(r"(?:^|/)props/[^/]+/curios/([^/]+)/", low))}
    for low, (path, size, stamp) in dd1.files.items():
        found = re.search(r"(?:^|/)props/[^/]+/curios/([^/]+)/", low)
        to = _DLC.sub("", path)
        if found and found[1] in wanted and to.lower() not in br.files:
            plan.copy.files[to.lower()] = (to, size, stamp)
            plan.copy.extra[to.lower()] = Path(dd1.scope.root) / path
    if wanted - have:
        plan.add("warning", "curio_art_missing", sorted(wanted - have))


def _probe(br_index, dd1_index, picks):
    """(files of a second, tiny mod that only names the missing IDs, picks it cannot name).

    It shows whether the supplement answers. A monster is not called: the game starts with encounters
    that name monsters it lacks, so an error would prove nothing."""
    files, props, blocks, silent = {}, [], [], []
    # Curios of Black Reliquary, copied: only the names and the called ID are new.
    prop = next((row for _, _, row in br_index.all["curio"].values()), None)
    for at, (kind, name) in enumerate(picks):
        block = _calling(br_index, f"ddprobe_{at}", kind, name) if kind in ("quirk", "disease") else None
        if kind == "curio_type":
            props.append([f"ddprobe_{at}", prop[1] if prop else f"ddprobe_{at}", name, *(prop[3:] if prop else ())])
        elif block:
            blocks += block
        else:
            silent.append(f"{kind} {name}")
    header = br_index.props_header or dd1_index.props_header
    if props and header:
        files["curios/ddprobe_curio_props.csv"] = _table([*header, *props])
    if blocks:
        files["curios/ddprobe_curio_type_library.csv"] = _table([*(br_index.prologue or ()), *blocks])
    if files:
        files["project.xml"] = mb._project_xml(PROBE_TITLE, "whole", [], "Names entries Black Reliquary lacks, to test the supplement. Made with DD Viewer.")
    return files, silent


def _calling(br_index, curio, kind, name):
    """A curio block that gives one quirk or disease. Black Reliquary's own leave the quirk line empty, so it is filled in."""
    line = "Disease" if kind == "disease" else "Quirk"
    for _, _, model in br_index.all["curio_type"].values():
        row = next((n for n, r in enumerate(model) if _cell(r, 4) == line), None)
        if row is None or len(_block_ids(model)) != 1:
            continue
        block = [list(r) for r in model]
        next(r for above, r in zip(model, block[1:]) if _cell(above, 2) == "ID STRING")[2] = curio
        wide = max(len(r) for r in model)
        block[row] = (block[row][:5] + ["1", "100%", name, "1", "100%"] + [""] * wide)[:max(wide, 10)]
        return block
    return None


# ------------------------------------------------------------------ service

class BrCompatService(bc.BrConvertService):
    """The same folders, choices and output rules as the conversion."""

    def __init__(self, app_root=None, forbidden=(), saves=None):
        super().__init__(app_root, forbidden)
        self.saves, self._indexes = saves, {}

    # -- the setting "should also work in Black Reliquary"
    def enabled(self):
        if self.app_root is None:
            return getattr(self, "_on", False)
        try:
            return json.loads((Path(self.app_root) / SETTING).read_text(encoding="utf-8"))["on"] is True
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def set_enabled(self, on):
        self._on = on is True
        if self.app_root is None:
            return
        root = _check_root(Path(self.app_root))
        root.mkdir(parents=True, exist_ok=True)
        temp = root / f".{SETTING}.{uuid4().hex}"
        try:
            temp.write_text(json.dumps({"schema": 1, "on": self._on}), encoding="utf-8")
            os.replace(temp, root / SETTING)
        finally:
            temp.unlink(missing_ok=True)

    # -- reading
    def _games(self, br, dd1, need_dd1=False):
        if not br:
            raise OverwriteRefused("no_reliquary")
        if dd1 and (not mb.is_game_folder(dd1) or bc.is_reliquary_folder(dd1)):
            raise OverwriteRefused("not_dd1", str(dd1))
        if need_dd1 and not dd1:
            raise OverwriteRefused("no_dd1")
        game = bc._open(self.reader, br, SourceType.BASE_GAME)
        if not mc.is_black_reliquary(game.files):
            raise OverwriteRefused("not_reliquary", str(br))
        first = bc._open(self.reader, dd1, SourceType.BASE_GAME) if dd1 else None
        return game, first, self._index("br", game), self._index("dd1", first) if first else None

    def _index(self, key, view):
        """Reading every data file takes seconds; the answer is kept until a file of the game changes."""
        h = sha256()
        for low, (_, size, stamp) in sorted(view.files.items()):
            h.update(f"{low}\0{size}\0{stamp}\0".encode())
        have = self._indexes.get(key)
        if have is None or have[0] != h.digest():
            have = self._indexes[key] = (h.digest(), Index(view, _original if key == "dd1" else None))
        return have[1]

    def _content(self, content):
        if not isinstance(content, dict):
            raise OverwriteRefused("unreadable", "content")
        if "folder" in content:
            return bc.open_mod(self.reader, content["folder"])
        if "saved" in content:
            try:
                project = self.saves.get(UUID(str(content["saved"]))) if self.saves is not None else None
            except ValueError:
                project = None
            if project is None:
                raise OverwriteRefused("saved_missing")
            return Draft({f.path: f.content for f in project.files})
        files = content.get("files")
        if not isinstance(files, dict) or not all(isinstance(p, str) and isinstance(r, str | bytes) for p, r in files.items()):
            raise OverwriteRefused("unreadable", "content")
        return Draft({p: r.encode() if isinstance(r, str) else r for p, r in files.items()})

    def check(self, content, *, br=None, dd1=None):
        """``content``: {"files": {path: text or bytes}}, {"saved": copy id} or {"folder": path}."""
        try:
            view = self._content(content)
            game, _, have, first = self._games(br, dd1)
            return {"refused": None, "report": check(view, game, mb.Original(dd1 or None), have, first, self.choices())}
        except (OverwriteRefused, mb.BuildRefused) as error:
            return {"refused": error.reason, "detail": error.detail, "report": None}
        except OSError as error:
            return {"refused": "unreadable", "detail": error.strerror or str(error), "report": None}

    # -- the supplement mod
    def missing(self, *, br=None, dd1=None):
        try:
            _, _, have, first = self._games(br, dd1, True)
            return {"refused": None, "rows": missing(have, first), "test": [f"{k} {n}" for k, n in trial_picks(have, first)]}
        except (OverwriteRefused, mb.BuildRefused) as error:
            return {"refused": error.reason, "detail": error.detail, "rows": [], "test": []}
        except OSError as error:
            return {"refused": "unreadable", "detail": error.strerror or str(error), "rows": [], "test": []}

    def _supplement(self, picks, br, dd1, test):
        pairs = []
        for pick in picks:
            kind, _, name = str(pick).partition(" ")
            if kind not in MAKES or not name:
                raise OverwriteRefused("bad_choice", str(pick))
            pairs.append((kind, name))
        game, _, have, first = self._games(br, dd1, True)
        return supplement(game, mb.Original(dd1), have, first, pairs, test=test is True)

    def supplement_plan(self, picks, *, br=None, dd1=None, test=False):
        """``picks``: "kind id" rows of ``missing``. ``test`` adds the second mod that calls them."""
        try:
            return {"refused": None, "plan": self._supplement(picks, br, dd1, test).as_dict()}
        except (OverwriteRefused, mb.BuildRefused) as error:
            return {"refused": error.reason, "detail": error.detail, "plan": None}
        except OSError as error:
            return {"refused": "unreadable", "detail": error.strerror or str(error), "plan": None}

    def supplement_write(self, picks, digest, *, br=None, dd1=None, test=False, accepted=False, destination=None, forbidden=(), clock=None):
        """approved_write: only the previewed plan, into a new folder, complete or not at all."""
        try:
            if accepted is not True:
                raise OverwriteRefused("not_confirmed")
            plan = self._supplement(picks, br, dd1, test)
            if not plan.ok:
                raise OverwriteRefused("has_errors")
            if plan.digest != digest:
                raise OverwriteRefused("changed_since_preview")
            base = self._base(destination, (br, dd1, *forbidden, *self.forbidden))
            stamp = (clock or (lambda: datetime.now(timezone.utc)))()
            final = base / f"{stamp:%Y%m%d-%H%M%S}_br_supplement"
            if final.exists():
                raise OverwriteRefused("already_exists", str(final))
            base.mkdir(parents=True, exist_ok=True)
            need = sum(size for _, size, _ in plan.copy.files.values())
            if shutil.disk_usage(base).free < need:
                raise OverwriteRefused("no_space", f"{need / 1048576:.0f} MB")
            names = _fill(base, final, plan, stamp)
        except (OverwriteRefused, mb.BuildRefused) as error:
            return {"refused": error.reason, "detail": error.detail, "folder": None}
        except OSError as error:
            return {"refused": "io", "detail": error.strerror or str(error), "folder": None}
        return {"refused": None, "folder": str(final), "names": names, "files": len(plan.copy.files)}


def _fill(base, final, plan, stamp):
    main, probe = "DD1_Supplement_Test" if plan.probe else "DD1_Supplement", "DD1_Supplement_Caller"
    names, temp = [main, *([probe] if plan.probe else [])], base / f".tmp-{uuid4().hex}"
    temp.mkdir()
    try:
        for low, (path, size, _) in sorted(plan.copy.files.items()):
            if low in plan.copy.content:
                _write(temp, f"{main}/{path}", plan.copy.content[low])
                continue
            out = temp / main / path               # comes from a folder listing, never from text
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(plan.copy.extra[low], out, follow_symlinks=False)
            if out.stat().st_size != size:
                raise OverwriteRefused("changed_since_preview", path)
        for path, raw in plan.probe.items():
            _write(temp, f"{probe}/{path}", raw)
        guide = GUIDE.format(title=plan.title, count=sum(not needed for _, _, needed in plan.made), folders=", ".join(names), main=main,
                             test=TEST_GUIDE.format(main=main, probe=probe) if plan.probe else "")
        _write(temp, bc.GUIDE_NAME, guide.replace("\n", "\r\n").encode("utf-8-sig"))
        _write(temp, bc.MANIFEST, json.dumps({"schema": 1, "kind": "br_supplement", "confirmed_in_game": False,
                                              "exported_at": stamp.isoformat(timespec="seconds"), **plan.as_dict()}, ensure_ascii=False, indent=2).encode())
        os.replace(temp, final)
    except BaseException:
        shutil.rmtree(temp, ignore_errors=True)
        raise
    return names


def _command(name):
    return lambda service, **kw: getattr(service, name)(**kw)


COMMANDS = {
    "mod.br.check": {"handler": _command("check"), "access": "read"},
    "mod.br.missing": {"handler": _command("missing"), "access": "read"},
    "mod.br.supplement_plan": {"handler": _command("supplement_plan"), "access": "read"},
    "mod.br.supplement_write": {"handler": _command("supplement_write"), "access": "approved_write"},
}
