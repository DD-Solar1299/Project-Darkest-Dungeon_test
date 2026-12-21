"""Catalog normalization: monsters, dungeons and town buildings (V1 viewer breadth).

These records feed the shared catalog screens. Unlike hero normalization, a damaged
definition here never blocks a source refresh: unreadable rows are skipped and named in
diagnostics, and the report stays complete. Values are kept as written (strings, no unit
conversion); game semantics such as spawn odds are not computed here.

Observed layouts (user install copy, 2026-12-21):
  monsters/<species>/<species>_A/<species>_A.info.darkest  (display/enemy_type/stats/skill/...)
  monsters/<species>/<species>_A/<species>_A.art.darkest   (skill .anim/.fx)
  dungeons/<d>/<d>.dungeon.json, <d>[.<n>].mash.darkest, <d>.props.darkest
  campaign/town/buildings/<b>/<b>.building.json
"""
from dd_viewer.shared.models.identity import RecordKey
from dd_viewer.shared.models.evidence import Evidence, EvidenceType
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.normalized import RecordCandidate, ReferenceClaim, NormalizationReport
from dd_viewer.shared.models.parsed import ParseStatus, JsonObject
from dd_viewer.shared.models.inventory import FileKind

CATALOG_FILE_KINDS = frozenset((FileKind.MONSTER_INFO, FileKind.MONSTER_ART, FileKind.DUNGEON,
    FileKind.DUNGEON_MASH, FileKind.DUNGEON_PROPS, FileKind.TOWN_BUILDING))

_SUFFIX = {FileKind.MONSTER_INFO: ".info.darkest", FileKind.MONSTER_ART: ".art.darkest",
    FileKind.DUNGEON: ".dungeon.json", FileKind.DUNGEON_MASH: ".mash.darkest",
    FileKind.DUNGEON_PROPS: ".props.darkest", FileKind.TOWN_BUILDING: ".building.json"}
MONSTER_SKILL_KEYS = ("type", "atk", "dmg", "crit", "launch", "target", "move", "is_crit_valid", "self_target_valid")
STAT_ORDER = ("hp", "def", "prot", "spd", "stun_resist", "poison_resist", "bleed_resist", "debuff_resist", "move_resist")
_GROUP_NODES_MASH = ("hall", "room", "boss", "named")
_UPGRADE_KEYS = ("upgrade_tree_id",)


def _plain(value):
    """JsonObject → dict (last duplicate wins for lookup), arrays → tuples; scalars as parsed."""
    if isinstance(value, JsonObject):
        return {k: _plain(v) for k, v in value.pairs}
    if isinstance(value, tuple):
        return tuple(_plain(v) for v in value)
    return value


def _project(value):
    if isinstance(value, JsonObject):
        return {"object_pairs": tuple((k, _project(v)) for k, v in value.pairs)}
    if isinstance(value, tuple):
        return tuple(_project(v) for v in value)
    return value


def _stem(path, kind):
    name = path.rsplit("/", 1)[-1]
    suffix = _SUFFIX[kind]
    if not name.casefold().endswith(suffix):
        return None
    return name[:-len(suffix)] or None


def _evidence(result, span, raw):
    return Evidence(result.ref.source_id, result.ref, span, raw, EvidenceType.DIRECT_ID,
        Verification.UNVERIFIED, result.parser_version, fingerprint=result.fingerprint)


def _fields(node):
    return {f.name: tuple(v.value for v in f.values) for f in node.fields}


def _all_fields(node):
    return tuple((f.name, tuple(v.value for v in f.values)) for f in node.fields)


def _species(path):
    parts = path.split("/")
    folded = [p.casefold() for p in parts]
    if "monsters" in folded:
        i = len(folded) - 1 - folded[::-1].index("monsters")
        if i + 1 < len(parts) - 1:
            return parts[i + 1]
    return None


def normalize_catalog(result):
    if result.kind not in CATALOG_FILE_KINDS:
        raise ValueError("not a catalog file kind")
    if result.status not in (ParseStatus.OK, ParseStatus.PARTIAL):
        return NormalizationReport((), ("catalog file not parsed; skipped",), True)
    data_id = _stem(result.ref.path, result.kind)
    if data_id is None:
        return NormalizationReport((), ("catalog file name has no identity; skipped",), True)
    try:
        handler = {FileKind.MONSTER_INFO: _monster, FileKind.MONSTER_ART: _monster_art,
            FileKind.DUNGEON: _dungeon, FileKind.DUNGEON_MASH: _mash, FileKind.DUNGEON_PROPS: _props,
            FileKind.TOWN_BUILDING: _building}[result.kind]
        candidates, diagnostics = handler(result, data_id)
    except (TypeError, ValueError) as exc:
        return NormalizationReport((), ("catalog definition skipped: " + str(exc),), True)
    return NormalizationReport(tuple(candidates), tuple(diagnostics), True)


def _candidate(result, entity, data_id, raw, parsed, claims=(), span="file"):
    key = RecordKey(result.ref.source_id, entity, data_id, result.ref.path)
    return RecordCandidate(key, result.ref, raw, parsed, (_evidence(result, span, data_id),), tuple(claims))


def _monster(result, data_id):
    diagnostics, skills, claims = [], [], []
    parsed = {"species": _species(result.ref.path), "size": None, "enemy_types": (), "stats": {},
        "skills": (), "brain": None, "death_class": None, "loot": (), "nodes": ()}
    seen_skills = set()
    nodes = []
    for node in result.nodes:
        values = _fields(node)
        nodes.append((node.name, _all_fields(node)))
        if node.name == "display":
            parsed["size"] = (values.get("size") or (None,))[0]
        elif node.name == "enemy_type":
            parsed["enemy_types"] = parsed["enemy_types"] + tuple(values.get("id", ()))
        elif node.name == "stats":
            parsed["stats"] = {k: v[0] if len(v) == 1 else " ".join(v) for k, v in values.items()}
        elif node.name == "skill":
            ids = values.get("id", ())
            if len(ids) != 1 or not ids[0].strip():
                diagnostics.append(f"line {node.line}: monster skill without single id skipped")
                continue
            if ids[0] in seen_skills:
                diagnostics.append(f"line {node.line}: duplicate monster skill {ids[0]!r} kept once")
                continue
            seen_skills.add(ids[0])
            skill = {"id": ids[0], "effects": tuple(v for v in values.get("effect", ()) if v.strip())}
            for key in MONSTER_SKILL_KEYS:
                if key in values:
                    skill[key] = " ".join(values[key])
            skills.append(skill)
            for field in node.fields:
                if field.name == "effect":
                    claims.extend(ReferenceClaim("effect", v.value, _evidence(result, f"line:{v.line}:col:{v.column}", v.raw))
                        for v in field.values if v.value.strip())
        elif node.name == "monster_brain":
            parsed["brain"] = (values.get("id") or (None,))[0]
        elif node.name == "death_class":
            parsed["death_class"] = (values.get("monster_class_id") or (None,))[0]
        elif node.name == "loot":
            parsed["loot"] = parsed["loot"] + (" ".join(values.get("code", ())) + " x" + " ".join(values.get("count", ())),)
    parsed["skills"] = tuple(skills)
    parsed["nodes"] = tuple(nodes)
    if parsed["death_class"]:
        claims.append(ReferenceClaim("monster", parsed["death_class"], _evidence(result, "death_class", parsed["death_class"])))
    raw = tuple(nodes)
    return [_candidate(result, "monster", data_id, raw, parsed, claims)], diagnostics


def _monster_art(result, data_id):
    skills, nodes = [], []
    for node in result.nodes:
        values = _fields(node)
        nodes.append((node.name, _all_fields(node)))
        if node.name == "skill" and len(values.get("id", ())) == 1:
            skills.append({"id": values["id"][0], **{k: " ".join(values[k]) for k in ("anim", "fx", "targchestfx") if k in values}})
    parsed = {"species": _species(result.ref.path), "skills": tuple(skills), "nodes": tuple(nodes)}
    return [_candidate(result, "monster_art", data_id, tuple(nodes), parsed)], []


def _dungeon(result, data_id):
    value = result.structured
    if not isinstance(value, JsonObject):
        raise ValueError("dungeon definition must be an object")
    plain = _plain(value)
    parsed = {"definition": _project(value), "fields": tuple((k, _scalar(v)) for k, v in value.pairs)}
    return [_candidate(result, "dungeon", data_id, _project(value), parsed)], []


def _scalar(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return "…"


def _groups(result, allowed=None):
    groups, diagnostics = [], []
    for node in result.nodes:
        if allowed is not None and node.name not in allowed:
            continue
        values = _fields(node)
        types = tuple(v for v in values.get("types", ()) if v.strip())
        if not types:
            diagnostics.append(f"line {node.line}: group without types skipped")
            continue
        groups.append({"slot": node.name, "chance": " ".join(values.get("chance", ())), "types": types,
            "line": node.line})
    return groups, diagnostics


def _mash(result, data_id):
    # crypts.mash.darkest → dungeon "crypts"; crypts.3.mash.darkest → variant "3";
    # crypts.conditional.1.mash.darkest → variant "conditional.1". Variants are file labels only.
    dungeon, _, variant = data_id.partition(".")
    groups, diagnostics = _groups(result)
    claims = []
    for group in groups:
        for t in dict.fromkeys(group["types"]):
            claims.append(ReferenceClaim("monster", t, _evidence(result, f"line:{group['line']}", t)))
    parsed = {"dungeon": dungeon, "variant": variant or None, "groups": tuple(groups)}
    return [_candidate(result, "dungeon_mash", dungeon, tuple((g["slot"], g["chance"], g["types"]) for g in groups),
        parsed, claims)], diagnostics


def _props(result, data_id):
    dungeon = data_id.partition(".")[0]
    groups, diagnostics = _groups(result)
    claims = []
    for group in groups:
        for t in dict.fromkeys(group["types"]):
            claims.append(ReferenceClaim("curio", t, _evidence(result, f"line:{group['line']}", t)))
    parsed = {"dungeon": dungeon, "groups": tuple(groups)}
    return [_candidate(result, "dungeon_props", dungeon, tuple((g["slot"], g["chance"], g["types"]) for g in groups),
        parsed, claims)], diagnostics


def _walk_upgrade_trees(value, out):
    if isinstance(value, dict):
        for k, v in value.items():
            if k in _UPGRADE_KEYS and isinstance(v, str) and v.strip():
                out.setdefault(v, None)
            else:
                _walk_upgrade_trees(v, out)
    elif isinstance(value, tuple):
        for v in value:
            _walk_upgrade_trees(v, out)


def _building(result, data_id):
    value = result.structured
    if not isinstance(value, JsonObject):
        raise ValueError("building definition must be an object")
    plain = _plain(value)
    requirements = plain.get("requirements") if isinstance(plain.get("requirements"), dict) else {}
    data = plain.get("data") if isinstance(plain.get("data"), dict) else {}
    activities = data.get("activities") if isinstance(data.get("activities"), tuple) else ()
    activity_ids = tuple(a.get("id") for a in activities if isinstance(a, dict) and isinstance(a.get("id"), str))
    trees = {}
    _walk_upgrade_trees(plain, trees)
    upgrade_groups = tuple(k for k, v in data.items() if k.endswith("_upgrades") and isinstance(v, tuple))
    parsed = {"requirements": tuple((k, _scalar(v)) for k, v in requirements.items()),
        "activities": activity_ids, "upgrade_trees": tuple(trees), "upgrade_groups": upgrade_groups,
        "data_keys": tuple(data), "definition": _project(value)}
    claims = [ReferenceClaim("upgrade_tree", t, _evidence(result, "upgrade_tree_id", t)) for t in trees]
    return [_candidate(result, "town_building", data_id, _project(value), parsed, claims)], []
