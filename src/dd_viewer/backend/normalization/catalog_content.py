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
  curios/curio_type_library.csv (spreadsheet export: one block per curio), curios/curio_props.csv
"""
from dd_viewer.shared.models.identity import RecordKey
from dd_viewer.shared.models.evidence import Evidence, EvidenceType
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.normalized import RecordCandidate, ReferenceClaim, NormalizationReport
from dd_viewer.shared.models.parsed import ParseStatus, JsonObject
from dd_viewer.shared.models.inventory import FileKind

CATALOG_FILE_KINDS = frozenset((FileKind.MONSTER_INFO, FileKind.MONSTER_ART, FileKind.DUNGEON,
    FileKind.DUNGEON_MASH, FileKind.DUNGEON_PROPS, FileKind.TOWN_BUILDING, FileKind.CURIO_LIBRARY, FileKind.CURIO_PROPS))

_SUFFIX = {FileKind.MONSTER_INFO: ".info.darkest", FileKind.MONSTER_ART: ".art.darkest",
    FileKind.DUNGEON: ".dungeon.json", FileKind.DUNGEON_MASH: ".mash.darkest",
    FileKind.DUNGEON_PROPS: ".props.darkest", FileKind.TOWN_BUILDING: ".building.json",
    FileKind.CURIO_LIBRARY: "curio_type_library.csv", FileKind.CURIO_PROPS: "curio_props.csv"}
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
    if data_id is None and result.kind in (FileKind.CURIO_LIBRARY, FileKind.CURIO_PROPS):
        data_id = ""   # one file holds many curios; identity comes from each row
    if data_id is None:
        return NormalizationReport((), ("catalog file name has no identity; skipped",), True)
    try:
        handler = {FileKind.MONSTER_INFO: _monster, FileKind.MONSTER_ART: _monster_art,
            FileKind.DUNGEON: _dungeon, FileKind.DUNGEON_MASH: _mash, FileKind.DUNGEON_PROPS: _props,
            FileKind.TOWN_BUILDING: _building, FileKind.CURIO_LIBRARY: _curio_library,
            FileKind.CURIO_PROPS: _curio_props}[result.kind]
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


def _dungeon_folder(path, data_id):
    """(dungeon id, file label). The folder below dungeons/ owns the file: DLC and mods add prefixed
    files (dungeons/warrens/cc.warrens.conditional.5.mash.darkest), so the name alone is not the id."""
    parts = path.split("/")
    folded = [p.casefold() for p in parts[:-1]]
    at = len(folded) - 1 - folded[::-1].index("dungeons") if "dungeons" in folded else -1
    folder = parts[at + 1] if 0 <= at < len(parts) - 2 else None
    if folder is None:
        dungeon, _, variant = data_id.partition(".")
        return dungeon, variant
    labels = data_id.split(".")
    if folder in labels:
        labels.remove(folder)
    return folder, ".".join(labels)


def _mash(result, data_id):
    # crypts.mash.darkest → dungeon "crypts"; crypts.3.mash.darkest → variant "3";
    # crypts.conditional.1.mash.darkest → variant "conditional.1". Variants are file labels only.
    dungeon, variant = _dungeon_folder(result.ref.path, data_id)
    groups, diagnostics = _groups(result)
    claims = []
    for group in groups:
        for t in dict.fromkeys(group["types"]):
            claims.append(ReferenceClaim("monster", t, _evidence(result, f"line:{group['line']}", t)))
    parsed = {"dungeon": dungeon, "variant": variant or None, "groups": tuple(groups)}
    return [_candidate(result, "dungeon_mash", dungeon, tuple((g["slot"], g["chance"], g["types"]) for g in groups),
        parsed, claims)], diagnostics


def _props(result, data_id):
    dungeon = _dungeon_folder(result.ref.path, data_id)[0]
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
    # The building is named by its folder (campaign/town/buildings/<b>/...): a mod may add
    # com.nomad_wagon.building.json beside nomad_wagon.building.json for the same building.
    parts = result.ref.path.split("/")
    if len(parts) >= 3 and parts[-3].casefold() == "buildings" and parts[-2]:
        data_id = parts[-2]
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


# -- curios ---------------------------------------------------------------
# curio_type_library.csv is a spreadsheet export. Observed block layout (column numbers from 0):
#   row  ,<n>,<Title>,,<Good|Mixed|Bad|...>          block start (col 1 = number, col 2 = title)
#   row  ,,ID STRING / REGION FOUND / FULL CURIO? / TAGS   label in col 2, value(s) in col 2 below
#   rows col 4 = result type (Nothing, Loot, Quirk, Effect, Purge, Scouting, Teleport, Disease),
#        col 5 weight, col 6 chance, then (result, weight, chance) x3 in cols 7-15,
#        col 16 tracker id, col 17 text, col 18 notes
#   row  ,,Item Interactions  then col 4 item id, col 5 result type, results cols 7-15, col 16 tracker.
_CURIO_LABELS = {"ID STRING": "id", "REGION FOUND": "region", "FULL CURIO?": "full_curio", "TAGS": "tags"}
_CURIO_RESULT_TYPES = frozenset(("Nothing", "Loot", "Quirk", "Effect", "Purge", "Scouting", "Teleport", "Disease",
    "Summon", "Buff", "Debuff", "Stress", "Heal", "Item"))


def _cell(row, i):
    return row[i].strip() if i < len(row) else ""


def _results(row):
    out = []
    for start in (7, 10, 13):
        name = _cell(row, start)
        if name and name not in ("N/A",):
            out.append({"result": name, "weight": _cell(row, start + 1), "chance": _cell(row, start + 2)})
    return tuple(out)


def _curio_blocks(rows):
    """Blocks start at the title row. Its number can be missing (Crimson Court key chests), so the
    "ID STRING" row right below also marks a start."""
    blocks, current = [], None
    for number, row in enumerate(rows, 1):
        first, title = _cell(row, 1), _cell(row, 2)
        below = _cell(rows[number], 2) if number < len(rows) else ""
        if title and (first.isdigit() or below == "ID STRING"):
            current = {"number": first, "title": title, "alignment": _cell(row, 4), "start": number,
                "id": None, "region": [], "full_curio": None, "tags": [], "results": [], "items": [], "rows": []}
            blocks.append(current)
            label, mode = None, "results"
            continue
        if current is None:
            continue
        current["rows"].append(row)
        if title in _CURIO_LABELS:
            label = _CURIO_LABELS[title]
        elif title == "Item Interactions":
            label, mode = None, "items"
            continue
        elif title and label:
            if label == "id" and current["id"] is None:
                current["id"] = title
            elif label == "full_curio" and current["full_curio"] is None:
                current["full_curio"] = title
            elif label == "region":
                current[label].append(title)
            elif label == "tags":
                # The curio table writes tags in two cells (e.g. "Treasure", "All").
                current[label].extend(t for t in (title, _cell(row, 3)) if t)
        elif not title and label in ("region", "tags"):
            label = None
        kind = _cell(row, 4)
        if mode == "results" and kind in _CURIO_RESULT_TYPES and (_cell(row, 5) or _cell(row, 6)):
            current["results"].append({"type": kind, "weight": _cell(row, 5), "chance": _cell(row, 6),
                "outcomes": _results(row), "tracker": _cell(row, 16), "line": number})
        elif mode == "items" and kind and _cell(row, 5):
            current["items"].append({"item": kind, "type": _cell(row, 5), "outcomes": _results(row),
                "tracker": _cell(row, 16), "line": number})
    return blocks


def _curio_library(result, _data_id):
    rows = result.structured
    if not isinstance(rows, tuple):
        raise ValueError("curio library must be rows")
    candidates, diagnostics, seen = [], [], set()
    for block in _curio_blocks(rows):
        cid = block["id"]
        if not cid:
            diagnostics.append(f"line {block['start']}: curio block without ID STRING; skipped")
            continue
        if cid in seen:
            diagnostics.append(f"line {block['start']}: duplicate curio id {cid}; first kept")
            continue
        seen.add(cid)
        parsed = {"title": block["title"], "number": block["number"], "alignment": block["alignment"],
            "region": tuple(block["region"]), "full_curio": block["full_curio"], "tags": tuple(block["tags"]),
            "results": tuple(block["results"]), "items": tuple(block["items"])}
        claims = [ReferenceClaim("item", i["item"], _evidence(result, f"line:{i['line']}", i["item"]))
            for i in block["items"]]
        candidates.append(_candidate(result, "curio", cid, tuple(block["rows"]), parsed, claims, span=f"line:{block['start']}"))
    return candidates, diagnostics


def _curio_props(result, _data_id):
    rows = result.structured
    if not isinstance(rows, tuple):
        raise ValueError("curio props must be rows")
    candidates, diagnostics, seen = [], [], set()
    for number, row in enumerate(rows, 1):
        prop = _cell(row, 0)
        if not prop or number == 1 and prop.casefold().startswith("curio prop"):
            continue
        if prop in seen:
            diagnostics.append(f"line {number}: duplicate curio prop {prop}; first kept")
            continue
        seen.add(prop)
        parsed = {"prop": prop, "sprite": _cell(row, 1), "curio_type": _cell(row, 2), "ui_string": _cell(row, 3),
            "audio": _cell(row, 4)}
        claims = [ReferenceClaim("curio", parsed["curio_type"], _evidence(result, f"line:{number}", parsed["curio_type"]))] \
            if parsed["curio_type"] else []
        candidates.append(_candidate(result, "curio_prop", prop, row, parsed, claims, span=f"line:{number}"))
    return candidates, diagnostics
