"""V2 hero template service: plan, check and write a new-hero mod file bundle.

Three operations, each JSON-friendly so the same functions back the wizard screen,
the IPC API and the MCP adapter (see ``COMMANDS``):

* ``plan``  - build the file bundle for a new hero id. Text files are generated
  either from a base hero the caller read (recommended: real game structure, ids
  renamed) or from a built-in starter skeleton (format candidate, not verified in
  game). Art and sound are listed as paths the author must supply.
* ``check`` - compare any hero mod folder listing against the 17-item checklist and
  report missing required parts, risky shared-file overwrites, id collisions,
  unmatched skill ids and copies identical to the original.
* ``write`` - write a plan into a new, empty folder outside every protected source.
  It never overwrites, never writes into game/mod/save folders and skips files whose
  bytes equal the original they came from.

The service never reads game files itself; callers pass the text they read through
the read-only data layer. This keeps originals read-only (AGENTS.md safety rules).
"""
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
from xml.sax.saxutils import escape

from dd_viewer.backend.localization.loc2 import compile_string_table
from dd_viewer.backend.parser.formats import parse_darkest, parse_json, parse_xml
from dd_viewer.shared.models.hero_template import (
    ANIMS, BASE_HERO_IDS, CATALOG, COMPONENTS, DEATHS_DOOR, DEFAULT_KEYS, GAME_MODES, HERO_ID,
    KNOWN_MOD_HERO_IDS, REQUIRED_KEYS, SHARED_OVERWRITE_PATHS, SKILL_LEVELS,
    SKILL_SLOTS, SKILL_WORDS, WEAPON_LEVELS, ComponentKind,
)

CHECKLIST_NAME = "HERO_TEMPLATE_CHECKLIST.md"
CHECK_ID = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")


@dataclass(frozen=True, slots=True)
class Finding:
    level: str  # error | warning | info
    code: str
    message: str
    path: str = ""

    def as_dict(self):
        return {"level": self.level, "code": self.code, "message": self.message, "path": self.path}


@dataclass(frozen=True, slots=True)
class PlannedFile:
    path: str
    component: str
    origin: str  # skeleton | base:<id> | resource | guide
    content: str | None = field(default=None, repr=False)

    def as_dict(self, with_content=False):
        row = {"path": self.path, "component": self.component, "origin": self.origin,
               "writes": self.content is not None}
        if with_content:
            row["content"] = self.content
        return row


@dataclass(frozen=True, slots=True)
class HeroPlan:
    hero_id: str
    mod_title: str
    components: tuple[str, ...]
    files: tuple[PlannedFile, ...]
    findings: tuple[Finding, ...]

    @property
    def ok(self):
        return not any(f.level == "error" for f in self.findings)

    def as_dict(self, with_content=False):
        return {"hero_id": self.hero_id, "mod_title": self.mod_title, "ok": self.ok,
                "components": list(self.components),
                "files": [f.as_dict(with_content) for f in self.files],
                "findings": [f.as_dict() for f in self.findings]}


# ---------------------------------------------------------------- id checks

def check_hero_id(hero_id, *, extra_known=()):
    if not isinstance(hero_id, str) or not HERO_ID.fullmatch(hero_id):
        return (Finding("error", "invalid_id",
                        "영웅 id는 영문 소문자로 시작하고 소문자·숫자·밑줄만 2~32자로 쓴다."),)
    if hero_id in BASE_HERO_IDS:
        return (Finding("error", "base_id",
                        f"'{hero_id}'는 원본 게임·공식 DLC 영웅 id다. 새 영웅은 다른 id를 써야 한다."),)
    if hero_id in KNOWN_MOD_HERO_IDS or hero_id in set(extra_known):
        return (Finding("warning", "known_mod_id",
                        f"'{hero_id}'는 이미 다른 영웅 모드가 쓰는 id다. 함께 켜면 나중에 읽힌 쪽이 이긴다."),)
    return ()


# ---------------------------------------------------------------- skeleton

def _skill_id(h, n):
    return f"{h}_{SKILL_WORDS[n]}"


def _skeleton_info(h):
    lines = ["resistances: .stun 40% .poison 30% .bleed 30% .disease 30% .move 40% .debuff 30% .death_blow 67% .trap 10%"]
    for lv in range(WEAPON_LEVELS):
        code = f" .upgradeRequirementCode {lv - 1}" if lv else ""
        lines.append(f'weapon: .name "{h}_weapon_{lv}" .atk {lv * 5}% .dmg {6 + lv} {12 + 2 * lv} .crit {2 + lv}% .spd {1 + lv // 2}{code}')
    for lv in range(WEAPON_LEVELS):
        code = f" .upgradeRequirementCode {lv - 1}" if lv else ""
        lines.append(f'armour: .name "{h}_armour_{lv}" .def {5 * (lv + 1)}% .prot 0 .hp {30 + 6 * lv} .spd 0{code}')
    for n in range(SKILL_SLOTS):
        ranged = n >= 4
        for lv in range(SKILL_LEVELS):
            lines.append(
                f'combat_skill: .id "{_skill_id(h, n)}" .level {lv} .type "{"ranged" if ranged else "melee"}" '
                f'.atk {85 + 5 * lv}% .dmg 0% .crit {lv}% .launch {"4321" if ranged else "21"} '
                f'.target {"1234" if ranged else "12"} .is_crit_valid True')
    lines += [
        'combat_move_skill: .id "move" .level 0 .type "move" .move 1 1 .launch 4321',
        "deaths_door: " + DEATHS_DOOR,
        "controlled: .target_rank 2",
        f"id_index: .index {id_index(h)}",
        "skill_selection: .can_select_combat_skills true .number_of_selected_combat_skills_max 4",
        "generation: .is_generation_enabled true .number_of_positive_quirks_min 1 .number_of_positive_quirks_max 2 "
        ".number_of_negative_quirks_min 0 .number_of_negative_quirks_max 1 .number_of_class_specific_camping_skills 2 "
        ".number_of_shared_camping_skills 1 .number_of_random_combat_skills 4 .number_of_cards_in_deck 2 .card_chance 1",
    ]
    return "\n".join(lines) + "\n"


def id_index(h):
    """Stable high id_index candidate (observed mods use 4000+ to stay clear of originals)."""
    return 4000 + int(hashlib.sha256(h.encode()).hexdigest(), 16) % 5000


def _skeleton_art(h):
    lines = ["commonfx: .deathfx death_medium"]
    lines += [f'weapon: .name "{h}_weapon_{lv}" .icon "eqp_weapon_{lv}.png"' for lv in range(WEAPON_LEVELS)]
    lines += [f'armour: .name "{h}_armour_{lv}" .icon "eqp_armour_{lv}.png"' for lv in range(WEAPON_LEVELS)]
    for n in range(SKILL_SLOTS):
        lines.append(f'combat_skill: .id "{_skill_id(h, n)}" .icon "{SKILL_WORDS[n]}" .anim "sk{n + 1}" .targfx "fx_sk{n + 1}"')
    lines.append('combat_move_skill: .id "move" .icon "move" .anim "combat"')
    return "\n".join(lines) + "\n"


def _requirement(code, gold, prereqs=(), resolve=0):
    return {"code": str(code), "currency_cost": [{"type": "gold", "amount": gold}],
            "prerequisite_requirements": [{"tree_id": t, "requirement_code": c} for t, c in prereqs],
            "prerequisite_resolve_level": resolve}


def _skeleton_upgrades(h, scale=1.0):
    # Shape follows observed hero mods: instanced trees, chained codes "0".."3",
    # blacksmith/guild building letters a..d. Costs are placeholders.
    letters = "abcd"
    trees = []
    for part in ("weapon", "armour"):
        tid = f"{h}.{part}"
        reqs = [_requirement(i, int((750 + 1000 * i) * scale),
                             ([(tid, str(i - 1))] if i else []) + [(f"blacksmith.{part}", letters[i])], i + 1)
                for i in range(WEAPON_LEVELS - 1)]
        trees.append({"id": tid, "is_instanced": True, "tags": [part, "first_level_not_upgrade"], "requirements": reqs})
    for n in range(SKILL_SLOTS):
        tid = f"{h}.{_skill_id(h, n)}"
        reqs = [_requirement(0, int(1000 * scale))]
        reqs += [_requirement(i, int((250 + 500 * (i - 1)) * scale),
                              [(tid, str(i - 1)), ("guild.skill_levels", letters[i - 1])], i)
                 for i in range(1, SKILL_LEVELS)]
        trees.append({"id": tid, "is_instanced": True, "tags": ["combat_skill"], "requirements": reqs})
    return json.dumps({"trees": trees}, ensure_ascii=False, indent=2) + "\n"


def _skeleton_camping(h):
    skills = []
    for n in range(4):
        skills.append({"id": f"{h}_camp_{SKILL_WORDS[n]}", "level": 0, "cost": 3, "use_limit": 1,
                       "hero_classes": [h],
                       "effects": [{"selection": "self", "requirements": [], "chance": {"code": "", "amount": 1},
                                    "type": "stress_heal_amount", "sub_type": "", "amount": 10}],
                       "upgrade_requirements": [_requirement(0, 1750)]})
    return json.dumps({"configuration": {"class_specific_number_of_classes_threshold": 4}, "skills": skills},
                      ensure_ascii=False, indent=2) + "\n"


# Key names observed in the game's heroes.string_table.xml (crusader): hero_class_name_<h>,
# combat_skill_name_<h>_<skill> (move too), camping_skill_name_<skill id>, <h>_weapon_<n>,
# <h>_armour_<n>, upgrade_tree_name_<tree id>.
def _loc_keys(h, display_name, skill_ids, camping_ids, tree_ids):
    keys = [(f"hero_class_name_{h}", display_name)]
    keys += [(f"combat_skill_name_{h}_{sid}", f"{display_name} {sid}") for sid in skill_ids]
    keys += [(f"camping_skill_name_{cid}", f"{display_name} {cid}") for cid in camping_ids]
    keys += [(f"{h}_weapon_{lv}", f"{display_name} weapon {lv}") for lv in range(WEAPON_LEVELS)]
    keys += [(f"{h}_armour_{lv}", f"{display_name} armour {lv}") for lv in range(WEAPON_LEVELS)]
    keys += [(f"upgrade_tree_name_{t}", f"{display_name} {t.split('.', 1)[-1]}") for t in tree_ids]
    return keys


def _loc_xml(languages):
    out = ['<?xml version="1.0" encoding="UTF-8"?>', "<root>"]
    for lang, rows in languages:
        out.append(f'  <language id="{lang}">')
        for key, text in rows:
            out.append(f'    <entry id="{escape(key)}"><![CDATA[{text.replace("]]>", "]]]]><![CDATA[>")}]]></entry>')
        out.append("  </language>")
    out.append("</root>")
    return "\n".join(out) + "\n"


def _skeleton_loc(h, display_name, skill_ids=None, camping_ids=None, tree_ids=None):
    skill_ids = skill_ids or [_skill_id(h, n) for n in range(SKILL_SLOTS)] + ["move"]
    camping_ids = camping_ids or [f"{h}_camp_{SKILL_WORDS[n]}" for n in range(4)]
    keys = _loc_keys(h, display_name, skill_ids, camping_ids, tree_ids or ())
    return _loc_xml([("english", keys), ("koreana", keys)])


def _derive_loc(table_xml, base_id, hero_id, display_name, own_camping_ids):
    """Copy the base hero's own strings (every language) with the id renamed; the class name
    becomes ``display_name``. Returns None when the table has none of them."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(table_xml.encode("utf-8") if isinstance(table_xml, str) else table_xml)
    word = re.compile(rf"(?<![A-Za-z0-9]){re.escape(base_id)}(?![A-Za-z0-9])")
    camp = {f"camping_skill_name_{s}": f"camping_skill_name_{hero_id}_{s}" for s in own_camping_ids}
    languages = []
    for lang in root.findall("language"):
        rows = []
        for e in lang.findall("entry"):
            key = e.get("id") or ""
            if "+" in key:  # per-class barks live in dialogue tables, not copied here
                continue
            new = camp.get(key) or (word.sub(hero_id, key) if word.search(key) else None)
            if new is None:
                continue
            rows.append((new, display_name if new == f"hero_class_name_{hero_id}" else (e.text or "")))
        if rows:
            languages.append((lang.get("id"), rows))
    return _loc_xml(languages) if languages else None


def _skeleton_json(h, component):
    if component == "buffs":
        data = {"buffs": [{"id": f"{h}_example_buff", "stat_type": "combat_stat_add", "stat_sub_type": "attack_rating",
                           "amount": 0.05, "remove_if_not_active": False, "rule_type": "always",
                           "is_false_rule": False, "rule_data": {"float": 0, "string": ""}}]}
    elif component == "traits":
        data = {"traits": []}
    elif component == "trinkets":
        data = {"entries": [{"id": f"{h}_example_trinket", "buffs": [f"{h}_example_buff"], "hero_class_requirements": [h],
                             "rarity": "common", "price": 1000, "limit": 1, "origin_dungeon": ""}]}
    elif component == "party_name":
        data = {"party_names": [{"id": f"party_name_{h}_1", "required_hero_class": h}]}
    else:
        raise KeyError(component)
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def _skeleton_effects(h):
    return f'effect: .name "{h}_example_stun" .target "target" .curio_result_type "negative" .chance 100% .stun 1 .on_hit true .on_miss false\n'


def _project_xml(title, h):
    return ("<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<project>\n"
            "    <PreviewIconFile>preview_icon.png</PreviewIconFile>\n"
            f"    <Title>{escape(title)}</Title>\n    <Language>english</Language>\n"
            "    <UpdateDetails></UpdateDetails>\n    <Visibility>private</Visibility>\n"
            "    <UploadMode>dont_submit</UploadMode>\n"
            "    <VersionMajor>0</VersionMajor>\n    <VersionMinor>1</VersionMinor>\n    <TargetBuild>0</TargetBuild>\n"
            "    <Tags>\n        <Tags>class</Tags>\n        <Tags>hero</Tags>\n    </Tags>\n"
            f"    <ItemDescription>New hero class: {escape(h)}</ItemDescription>\n</project>\n")


# ---------------------------------------------------------------- base hero

_BASE_PATHS = {
    "info": "heroes/{b}/{b}.info.darkest",
    "art": "heroes/{b}/{b}.art.darkest",
    "upgrades": "upgrades/heroes/{b}.upgrades.json",
}


# Blood Moon costs of base heroes ship inside the Crimson Court DLC folder (observed in the
# installed game); a copy at modes/bloodmoon/ is used first when present.
_MODE_DLC = {"bloodmoon": "dlc/580100_crimson_court/features/crimson_court/"}


def _mode_base_paths(mode):
    rel = f"modes/{mode}/upgrades/heroes/{{b}}.upgrades.json"
    return (rel,) + ((_MODE_DLC[mode] + rel,) if mode in _MODE_DLC else ())


BASE_LOC = "localization/heroes.string_table.xml"


def base_hero_paths(base_id):
    """Original-game relative paths a caller should read to derive from ``base_id``."""
    paths = [p.replace("{b}", base_id) for p in _BASE_PATHS.values()]
    for m in GAME_MODES:
        paths += [t.replace("{b}", base_id) for t in _mode_base_paths(m)]
    paths.append("raid/camping/default.camping_skills.json")
    paths.append(BASE_LOC)
    return tuple(paths)


def _rename(text, base_id, hero_id):
    # Rename whole-word occurrences and '<base>_' / '<base>.' prefixes; never touch
    # substrings of other identifiers (e.g. 'crusader' inside 'fcrusader').
    return re.sub(rf"(?<![A-Za-z0-9]){re.escape(base_id)}(?![A-Za-z0-9])", hero_id, text)


def _derive_camping(text, base_id, hero_id):
    """Copy the base hero's camping skills for the new hero.

    Skills only the base hero uses get a new '<hero>_' id. Shared skills keep their id
    with ``hero_classes: [hero]`` - the official Fire's Edge (duelist) pattern for giving
    a new class the shared skills without replacing default.camping_skills.json.
    """
    data = json.loads(text)
    out = []
    for s in data.get("skills", []):
        classes = s.get("hero_classes") or []
        if base_id not in classes:
            continue
        s = dict(s)
        if classes == [base_id]:
            s["id"] = f"{hero_id}_{s['id']}"
        s["hero_classes"] = [hero_id]
        out.append(s)
    config = data.get("configuration", {"class_specific_number_of_classes_threshold": 4})
    return json.dumps({"configuration": config, "skills": out}, ensure_ascii=False, indent=2) + "\n", len(out)


CAMP_ICON = "raid/camping/skill_icons/camp_skill_{}.png"


def base_own_camping_ids(camping_text, base_id):
    """Camping skill ids only ``base_id`` uses (they get a '<hero>_' id when derived)."""
    return [s["id"] for s in json.loads(camping_text).get("skills", []) if (s.get("hero_classes") or []) == [base_id]]


def borrow_map(base_id, hero_id, base_paths, own_camping_ids=()):
    """Map a base hero's art files to the new hero (temporary art for testing).

    ``base_paths`` are original-game relative paths under ``heroes/<base>/``. File and
    folder names are renamed (crusader_A -> <hero>_A, crusader.sprite.x -> <hero>.sprite.x);
    .atlas text is rewritten too because its first line names the png. The result is for
    the author's own local test only: original art must not be redistributed.
    """
    out = []
    prefix = f"heroes/{base_id}/"
    for src in sorted(base_paths):
        if not src.lower().startswith(prefix) or src.lower().endswith((".darkest",)):
            continue
        dst = f"heroes/{hero_id}/" + _rename(src[len(prefix):], base_id, hero_id)
        out.append((src, dst, src.lower().endswith(".atlas")))
    have = set(base_paths)
    for sid in own_camping_ids:  # camping icon file name = camp_skill_<skill id>.png
        src = CAMP_ICON.format(sid)
        if src in have:
            out.append((src, CAMP_ICON.format(f"{hero_id}_{sid}"), False))
    return out


def _anim_paths(h, art_text):
    """Anim files the art file actually asks for (base-derived art names its own anims)."""
    names = [a for a in ANIMS if not re.fullmatch(r"sk\d", a)]
    for m in re.finditer(r'\.anim\s+"?([A-Za-z0-9_]+)', art_text):
        if m.group(1) not in names:
            names.append(m.group(1))
    return tuple(f"heroes/{h}/anim/{h}.sprite.{a}.{ext}" for a in names for ext in ("skel", "atlas")) \
        + tuple(f"heroes/{h}/{h}_A/anim/{h}.sprite.{a}.png" for a in names)


def _fx_paths(h, art_text):
    """Hero fx files named by the art file (.fx/.targfx/.targheadfx; chest fx such as
    blood_splatter are shared game effects)."""
    names = []
    for m in re.finditer(r'\.(?:fx|targfx|targheadfx)\s+"?([A-Za-z0-9_]+)', art_text):
        if m.group(1) not in names:
            names.append(m.group(1))
    return tuple(f"heroes/{h}/fx/{h}.sprite.{n}.{ext}" for n in names for ext in ("skel", "atlas", "png"))


# ---------------------------------------------------------------- plan

def plan(hero_id, *, mod_title=None, display_name=None, components=None, base_id=None, base_texts=None,
         extra_known_ids=()):
    findings = list(check_hero_id(hero_id, extra_known=extra_known_ids))
    keys = tuple(DEFAULT_KEYS if components is None else components)
    unknown = [k for k in keys if k not in COMPONENTS]
    if unknown:
        findings.append(Finding("error", "unknown_component", "알 수 없는 구성 요소: " + ", ".join(unknown)))
    keys = tuple(c.key for c in CATALOG if c.key in keys)  # catalog order
    for k in REQUIRED_KEYS:
        if k not in keys:
            findings.append(Finding("warning", "required_skipped",
                                    f"필수 후보 '{COMPONENTS[k].name}'을 뺐다. 영웅 모드 {int(COMPONENTS[k].coverage * 100)}%가 넣는 항목이다."))
    if any(f.level == "error" for f in findings):
        return HeroPlan(hero_id if isinstance(hero_id, str) else "", mod_title or "", keys, (), tuple(findings))
    h = hero_id
    title = mod_title or f"New Hero - {h}"
    name = display_name or h.replace("_", " ").title()
    base_texts = dict(base_texts or {})
    if base_id is not None:
        if base_id not in BASE_HERO_IDS:
            findings.append(Finding("error", "unknown_base", f"기준 영웅 '{base_id}'는 원본·DLC 영웅 id가 아니다."))
            return HeroPlan(h, title, keys, (), tuple(findings))
        missing = [p for p in base_hero_paths(base_id)[:3] if p not in base_texts]
        if missing:
            findings.append(Finding("warning", "base_incomplete",
                                    "기준 영웅 파일을 못 받아 기본 틀로 대신 만든다: " + ", ".join(missing)))
    files = [PlannedFile("project.xml", "project", "skeleton", _project_xml(title, h))]

    def from_base(key, path_tpl):
        src = path_tpl.replace("{b}", base_id) if base_id else None
        if src and src in base_texts:
            text = _rename(base_texts[src], base_id, h)
            if "audio" not in keys:  # no own sound bank: keep the base hero's sound events
                text = re.sub(rf"(/char/[A-Za-z_]+/){re.escape(h)}(?![A-Za-z0-9])", rf"\g<1>{base_id}", text)
            if key == "info":  # two heroes must not share the base hero's index
                text = re.sub(r"(?m)^(id_index:\s*\.index\s+)-?\d+", rf"\g<1>{id_index(h)}", text)
            return text, f"base:{base_id}"
        return None, None

    for key in keys:
        comp = COMPONENTS[key]
        if comp.kind is not ComponentKind.TEXT:
            origin = "resource" if comp.kind is ComponentKind.RESOURCE else "guide"
            paths = comp.output_paths(h)
            art = next((f.content for f in files if f.component == "art"), None)
            if key == "anim" and art:
                paths = _anim_paths(h, art)
            elif key == "fx" and art:
                paths = _fx_paths(h, art) or paths
            files += [PlannedFile(p, key, origin) for p in paths]
            continue
        path = comp.output_paths(h)
        if key in ("info", "art", "upgrades"):
            text, origin = from_base(key, _BASE_PATHS[key])
            if text is None:
                text = {"info": _skeleton_info, "art": _skeleton_art, "upgrades": _skeleton_upgrades}[key](h)
                origin = "skeleton"
            files.append(PlannedFile(path[0], key, origin, text))
        elif key == "mode_upgrades":
            for m, p in zip(GAME_MODES, path):
                src = next((t.replace("{b}", base_id) for t in _mode_base_paths(m)
                            if t.replace("{b}", base_id) in base_texts), None) if base_id else None
                if src:
                    files.append(PlannedFile(p, key, f"base:{base_id}", _rename(base_texts[src], base_id, h)))
                else:
                    scale = {"radiant": 0.5, "bloodmoon": 1.0, "new_game_plus": 1.5}[m]
                    files.append(PlannedFile(p, key, "skeleton", _skeleton_upgrades(h, scale)))
        elif key == "camping":
            src = "raid/camping/default.camping_skills.json"
            text, origin = None, "skeleton"
            if base_id and src in base_texts:
                text, count = _derive_camping(base_texts[src], base_id, h)
                origin = f"base:{base_id}"
                if not count:
                    text, origin = None, "skeleton"
            files.append(PlannedFile(path[0], key, origin, text or _skeleton_camping(h)))
        elif key == "loc":
            info = next((f.content for f in files if f.component == "info"), None)
            camp = next((f.content for f in files if f.component == "camping"), None)
            ups = next((f.content for f in files if f.component == "upgrades"), None)
            skill_ids = sorted(_darkest_ids(info, "combat_skill")[0]) + ["move"] if info else None
            camp_ids = [x["id"] for x in json.loads(camp)["skills"] if x["hero_classes"] == [h] and x["id"].startswith(h)] if camp else None
            tree_ids = [t["id"] for t in json.loads(ups).get("trees", [])] if ups else None
            text, origin = None, "skeleton"
            if base_id and BASE_LOC in base_texts:
                own = [c[len(h) + 1:] for c in camp_ids or ()]
                text = _derive_loc(base_texts[BASE_LOC], base_id, h, name, own)
                origin = f"base:{base_id}" if text else origin
            files.append(PlannedFile(path[0], key, origin, text or _skeleton_loc(h, name, skill_ids, camp_ids, tree_ids)))
        elif key == "effects":
            files.append(PlannedFile(path[0], key, "skeleton", _skeleton_effects(h)))
        else:
            files.append(PlannedFile(path[0], key, "skeleton", _skeleton_json(h, key)))
    camp = next((f.content for f in files if f.component == "camping" and f.content), None)
    if camp:  # name the real camping icon files instead of the placeholder
        ids = [x["id"] for x in json.loads(camp)["skills"] if x["id"].startswith(h + "_")]
        placeholder = [f for f in files if f.origin == "resource" and "<" in f.path and "skill_icons" in f.path]
        for f in placeholder:
            i = files.index(f)
            files[i:i + 1] = [PlannedFile(CAMP_ICON.format(x), f.component, "resource") for x in ids]
    if any(f.origin == "skeleton" and f.component in ("info", "art", "upgrades", "mode_upgrades") for f in files):
        findings.append(Finding("info", "skeleton_unverified",
                                "기본 틀(info·art·업그레이드)은 실제 영웅 모드 구조를 따라 만든 형식 후보이며 게임 실행으로 확인하지 않았다. id_index는 4000 이상 임시 번호다. "
                                "기준 영웅을 고르면 원본 구조를 복사해 id만 바꾼다."))
    draft = HeroPlan(h, title, keys, tuple(files), tuple(findings))
    files.append(PlannedFile(CHECKLIST_NAME, "checklist", "skeleton", render_checklist(draft)))
    return HeroPlan(h, title, keys, tuple(files), tuple(findings))


def render_checklist(hero_plan):
    h = hero_plan.hero_id
    out = [f"# 영웅 제작 체크리스트: {h}", "",
           "이 파일은 게임이 읽지 않는 안내문이다. 배포 전에 지워도 된다.", "",
           "| 구성 요소 | 필수 후보 | 영웅 모드 비율 | 이 묶음 | 파일 |", "|---|---|---|---|---|"]
    by_comp = {}
    for f in hero_plan.files:
        by_comp.setdefault(f.component, []).append(f)
    for comp in CATALOG:
        rows = by_comp.get(comp.key, [])
        if not rows:
            state = "뺌"
        elif comp.kind is ComponentKind.TEXT:
            state = "시작 파일 생성(" + ", ".join(sorted({r.origin for r in rows})) + ")"
        elif comp.kind is ComponentKind.RESOURCE:
            state = "직접 준비(경로만)"
        else:
            state = "필요할 때 작성(안내만)"
        paths = "<br>".join(r.path for r in rows) or "-"
        out.append(f"| {comp.name} | {'예' if comp.required else ''} | {int(comp.coverage * 100)}% | {state} | {paths} |")
    out += ["", "## 항목 설명", ""]
    for comp in CATALOG:
        out.append(f"- **{comp.name}** ({comp.rule}): {comp.purpose}" + (f" 주의: {comp.caution}" if comp.caution else ""))
    out += ["", "## 출력 규칙", "",
            "- 새 항목은 새 ID 폴더(heroes/<id>/)나 접미사 추가형 파일(<id>.<접미사>)로만 만든다.",
            "- 원본 공용 목록 파일(" + ", ".join(SHARED_OVERWRITE_PATHS) + ")은 만들지 않는다. 꼭 바꿔야 하면 병합 패치를 쓴다.",
            "- 원본과 바이트가 같은 사본은 출력에서 뺀다."]
    if hero_plan.findings:
        out += ["", "## 알림", ""] + [f"- [{f.level}] {f.message}" for f in hero_plan.findings]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- check

def _join_continuations(text):
    """Join lines that start with '.field' onto the previous record.

    Hero mods split long records over several lines (e.g. a deaths_door line followed by
    a '.enter_effects ...' line) and still load in game; the strict viewer parser treats
    them as separate unsupported lines. Comment lines in between are dropped.
    """
    out = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(".") and out:
            out[-1] = out[-1].rstrip() + " " + stripped
        elif stripped.startswith("//") and out:
            continue
        else:
            out.append(line)
    return "\n".join(out)


def _syntax_findings(errors, path):
    found = []
    for e in errors[:5]:
        code = "attached_field" if ("ambiguous attached" in e or "unsupported field/token" in e) else "syntax_warning"
        msg = ("띄어쓰기가 빠져 값과 필드가 붙어 있다(예: \"...\".field). 게임은 읽을 수도 있지만 오타 후보다: " + e
               if code == "attached_field" else "엄격한 문법 검사에서 읽지 못한 줄: " + e)
        found.append(Finding("warning", code, msg, path))
    return found


def _darkest_ids(text, header):
    nodes, errors = parse_darkest(_join_continuations(text))
    ids = set()
    for node in nodes:
        if node.name == header:
            for fld in node.fields:
                if fld.name == "id" and fld.values:
                    ids.add(fld.values[0].value)
    return ids, errors


def check(hero_id, files, *, original_hashes=None, original_camping_ids=None, extra_known_ids=()):
    """Check a hero mod folder.

    ``files`` maps mod-relative paths (``/`` separated) to text content, or ``None``
    for files whose content is not needed (art, sound). ``original_hashes`` maps
    original-game relative paths to sha256 hex of the original bytes.
    """
    # In a check the mod's own id is expected to be "known"; keep it as a reminder only.
    # Existing mods use mixed-case ids (e.g. "Scourge"); the game reads them, so only
    # the plan step enforces the lowercase rule.
    findings = []
    if isinstance(hero_id, str) and CHECK_ID.fullmatch(hero_id):
        for f in check_hero_id(hero_id.lower(), extra_known=extra_known_ids):
            findings.append(Finding("info", f.code, f.message) if f.code in ("known_mod_id", "invalid_id") else f)
        if hero_id != hero_id.lower():
            findings.append(Finding("info", "mixed_case_id", f"영웅 id '{hero_id}'에 대문자가 있다. 새로 만들 때는 소문자 id를 권장한다."))
    else:
        findings.append(Finding("error", "invalid_id", "영웅 id 형식이 아니다."))
    if any(f.level == "error" and f.code == "invalid_id" for f in findings):
        return {"hero_id": hero_id, "components": [], "findings": [f.as_dict() for f in findings], "exclude": []}
    norm = {p.replace("\\", "/").lstrip("/"): v for p, v in files.items()}
    hid = hero_id.lower()
    lower = {p.lower(): p for p in norm}
    rows = []
    for comp in CATALOG:
        rx = comp.detector(hid)
        hits = sorted(p for p in norm if rx.search(p))
        rows.append({"key": comp.key, "name": comp.name, "required": comp.required,
                     "coverage": comp.coverage, "present": bool(hits), "files": hits})
        if comp.required and not hits:
            findings.append(Finding("warning", "missing_required",
                                    f"필수 후보 '{comp.name}'이 없다(영웅 모드 {int(comp.coverage * 100)}%가 넣음).",
                                    comp.output_paths(hero_id)[0]))
    present = {r["key"] for r in rows if r["present"]}
    if "info" in present and not present & {"art", "anim", "icons"}:
        findings.append(Finding("info", "info_only_patch",
                                "info만 있고 art·애니메이션·아이콘이 없다. 새 영웅이 아니라 다른 영웅 모드를 고치는 패치일 수 있다(그 모드가 먼저 있어야 함)."))
    for path in norm:
        low = path.lower()
        if hid in low.rsplit("/", 1)[-1] and low.startswith("shared/trait/") and not low.endswith("trait_library.json"):
            findings.append(Finding("warning", "unread_name",
                                    "게임 파일 탐색 규칙(.*trait_library.json)에 맞지 않는 이름이라 읽히지 않을 수 있다.", path))
    if "upgrades" in present and "mode_upgrades" not in present:
        findings.append(Finding("info", "mode_upgrades_missing",
                                "게임 모드별 업그레이드(광휘·피의 달·NG+)가 없다. 공식 DLC 영웅은 모두 갖췄다."))
    for shared in SHARED_OVERWRITE_PATHS:
        if shared in lower:
            findings.append(Finding("warning", "shared_overwrite",
                                    "원본 공용 목록을 통째로 덮어쓴다. 같은 파일을 가진 모든 모드와 충돌하고 원본 새 항목이 빠질 수 있다. "
                                    "접미사 추가형 파일로 옮기거나 병합 패치를 쓴다.", lower[shared]))
    info_p = f"heroes/{hid}/{hid}.info.darkest"
    art_p = f"heroes/{hid}/{hid}.art.darkest"
    info_ids = art_ids = None
    info_real, art_real = lower.get(info_p.lower()), lower.get(art_p.lower())
    if info_real and isinstance(norm[info_real], str):
        info_ids, errs = _darkest_ids(norm[info_real], "combat_skill")
        findings += _syntax_findings(errs, info_real)
    if art_real and isinstance(norm[art_real], str):
        art_ids, errs = _darkest_ids(norm[art_real], "combat_skill")
        findings += _syntax_findings(errs, art_real)
    if info_ids is not None and art_ids is not None:
        for sid in sorted(info_ids - art_ids):
            findings.append(Finding("warning", "skill_without_art", f"info의 스킬 '{sid}'이 art.darkest에 없다.", art_p))
        for sid in sorted(art_ids - info_ids):
            findings.append(Finding("info", "art_without_skill", f"art.darkest의 스킬 '{sid}'이 info에 없다.", art_p))
    for path, text in sorted(norm.items()):
        if not isinstance(text, str):
            continue
        low = path.lower()
        # Only this hero's files: its id folder or files named after it.
        if not (low.startswith(f"heroes/{hid}/") or hid in low.rsplit("/", 1)[-1]):
            continue
        try:
            if low.endswith(".json"):
                data = parse_json(text)
                if low.startswith("upgrades/heroes/") or "/upgrades/heroes/" in low:
                    for pair in _tree_ids(data):
                        if not pair.lower().startswith(hid + "."):
                            findings.append(Finding("warning", "foreign_tree_id",
                                                    f"업그레이드 트리 '{pair}'가 '{hero_id}.'로 시작하지 않는다.", path))
            elif low.endswith(".xml"):
                parse_xml(text)
            elif low.endswith(".darkest") and path not in (info_real, art_real):
                _, errs = parse_darkest(_join_continuations(text), effect_name_boundary=low.endswith(".effects.darkest"))
                findings += _syntax_findings(errs, path)
        except SyntaxError as exc:  # XML ParseError
            findings.append(Finding("warning", "xml_syntax", f"XML 문법 오류(번역 빌드가 실패할 수 있음): {exc}", path))
        except ValueError as exc:  # JSON
            findings.append(Finding("error", "parse_error", f"JSON을 읽지 못함(게임이 이 파일을 못 읽을 수 있음): {exc}", path))
    for path, text in sorted(norm.items()):
        if isinstance(text, str) and path.lower().startswith("raid/camping/") and path.lower().endswith(".camping_skills.json") \
                and not path.lower().endswith("default.camping_skills.json"):
            try:
                skills = dict(parse_json(text).pairs).get("skills", ())
            except (ValueError, AttributeError):
                continue
            ids = [dict(s.pairs).get("id") for s in skills if hasattr(s, "pairs")]
            known = set(original_camping_ids or ())
            for sid in ids:
                if not isinstance(sid, str):
                    continue
                if sid in known:
                    findings.append(Finding("info", "camping_shared_skill",
                                            f"공용 캠핑 스킬 '{sid}'를 이 영웅에게도 준다(공식 Fire's Edge duelist와 같은 방식).", path))
                elif not known and not sid.lower().startswith(hid):
                    findings.append(Finding("info", "camping_id_unprefixed",
                                            f"캠핑 스킬 '{sid}'가 영웅 id로 시작하지 않는다. 공용 스킬을 주는 것인지, 다른 모드와 겹칠 새 id인지 확인한다.", path))
    exclude = []
    for path, text in sorted(norm.items()):
        want = (original_hashes or {}).get(path) or (original_hashes or {}).get(path.lower())
        if want and isinstance(text, (str, bytes)):
            raw = text.encode("utf-8") if isinstance(text, str) else text
            if hashlib.sha256(raw).hexdigest() == want:
                exclude.append(path)
                findings.append(Finding("warning", "identical_copy",
                                        "원본과 같은 사본이다. 다른 모드의 변경을 되돌릴 수 있어 출력에서 뺀다.", path))
    return {"hero_id": hero_id, "components": rows, "findings": [f.as_dict() for f in findings], "exclude": exclude}


def _tree_ids(data):
    pairs = dict(data.pairs) if hasattr(data, "pairs") else {}
    for tree in pairs.get("trees", ()) or ():
        tp = dict(tree.pairs) if hasattr(tree, "pairs") else {}
        if isinstance(tp.get("id"), str):
            yield tp["id"]


# ---------------------------------------------------------------- write

class WriteRefused(ValueError):
    def __init__(self, reason, detail=""):
        super().__init__(reason if not detail else f"{reason}: {detail}")
        self.reason = reason


def _inside(child, parent):
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def write(hero_plan, destination, *, protected_roots=(), original_hashes=None, borrowed=(), read_base=None,
          base_id=None):
    """Write ``hero_plan`` text files under ``destination/<hero_id>_mod`` style folder.

    ``destination`` must be a new or empty directory outside every protected root
    (game install, mod folders, Workshop, save). Resource paths are not created.
    Returns the written and skipped relative paths.
    """
    if not hero_plan.ok:
        raise WriteRefused("plan_has_errors")
    dest = Path(destination).resolve()
    for root in protected_roots:
        r = Path(root).resolve()
        if _inside(dest, r) or _inside(r, dest):
            raise WriteRefused("protected_overlap", str(r))
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise WriteRefused("destination_not_empty", str(dest))
    planned = []
    for f in hero_plan.files:
        if f.content is None:
            continue
        rel = Path(f.path)
        if rel.is_absolute() or ".." in rel.parts:
            raise WriteRefused("unsafe_path", f.path)
        planned.append(f)
    written, skipped = [], []
    dest.mkdir(parents=True, exist_ok=True)
    for f in planned:
        raw = f.content.encode("utf-8")
        want = (original_hashes or {}).get(f.path)
        if want and hashlib.sha256(raw).hexdigest() == want:
            skipped.append(f.path)
            continue
        target = (dest / f.path).resolve()
        if not _inside(target, dest):
            raise WriteRefused("unsafe_path", f.path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "xb") as fh:  # never overwrite
            fh.write(raw)
        written.append(f.path)
        if f.path.lower().endswith(".string_table.xml"):
            # The game reads compiled <name>_<language>.loc2, not the XML.
            for loc_path, loc_raw in compile_string_table(f.path, raw):
                loc_target = (dest / loc_path).resolve()
                if not _inside(loc_target, dest):
                    raise WriteRefused("unsafe_path", loc_path)
                with open(loc_target, "xb") as fh:
                    fh.write(loc_raw)
                written.append(loc_path)
    borrowed_out = []
    for src, dst, is_atlas in borrowed:
        rel = Path(dst)
        if rel.is_absolute() or ".." in rel.parts:
            raise WriteRefused("unsafe_path", dst)
        raw = read_base(src)
        if is_atlas:
            raw = _rename(raw.decode("utf-8"), base_id, hero_plan.hero_id).encode("utf-8")
        target = (dest / dst).resolve()
        if not _inside(target, dest):
            raise WriteRefused("unsafe_path", dst)
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "xb") as fh:
            fh.write(raw)
        borrowed_out.append(dst)
    have = set(written) | set(borrowed_out)
    return {"destination": str(dest), "written": written, "skipped_identical": skipped,
            "borrowed_art": borrowed_out,
            "resources_to_supply": [f.path for f in hero_plan.files if f.origin == "resource" and f.path not in have
                                    and not (f.path.endswith("/") and any(x.startswith(f.path) for x in have))]}


# ---------------------------------------------------------------- commands

def catalog():
    return {"components": [{"key": c.key, "name": c.name, "group": c.group.value, "kind": c.kind.value,
                            "required": c.required, "coverage": c.coverage, "purpose": c.purpose,
                            "outputs": list(c.outputs), "rule": c.rule, "caution": c.caution} for c in CATALOG],
            "default": list(DEFAULT_KEYS), "base_heroes": sorted(BASE_HERO_IDS),
            "source": "modding techniques 2026-12-21, 83 new heroes in 161 mods"}


# Command names and handlers live in hero_template_io.COMMANDS (folder-based, JSON-able).
ADDRESS = "dd1://hero.settings?new=hero"  # REQ-HERO-SETTING-001 SET-02
