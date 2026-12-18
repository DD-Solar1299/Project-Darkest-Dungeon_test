"""I04 explicit same-source/same-stem selected hero file-pair projection."""
from dd_viewer.shared.models.hero_projection import HeroFileProjection, HeroComponent, HeroFieldObservation
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.parsed import ParseStatus
from dd_viewer.backend.normalization.hero_skill import project_skills

KINDS = frozenset(("weapon", "armour", "combat_skill", "combat_move_skill", "riposte_skill"))


RESISTANCES = ("stun", "poison", "bleed", "disease", "move", "debuff", "death_blow", "trap")
EQUIPMENT_FIELDS = {"weapon": (("atk", 1), ("dmg", 2), ("crit", 1), ("spd", 1), ("upgradeRequirementCode", 1)),
    "armour": (("def", 1), ("prot", 1), ("hp", 1), ("spd", 1), ("upgradeRequirementCode", 1))}


def observe_fields(nodes, schema):
    observations = []
    for name, arity in schema:
        matches = tuple(field for node in nodes for field in node.fields if field.name == name)
        if len(nodes) > 1 or len(matches) > 1:
            status = "AMBIGUOUS"
        elif not matches:
            status = "MISSING"
        elif not matches[0].values:
            status = "EMPTY"
        elif len(matches[0].values) != arity:
            status = "INVALID_ARITY"
        else:
            status = "PRESENT"
        observations.append(HeroFieldObservation(name, matches, status))
    return tuple(observations)


def _group(nodes):
    groups = {}
    for node in nodes:
        kind = "combat_skill" if node.name == "skill" else node.name
        if kind not in KINDS:
            continue
        name = "name" if kind in ("weapon", "armour") else "id"
        values = [f.values for f in node.fields if f.name == name]
        if len(values) != 1 or len(values[0]) != 1 or not values[0][0].value.strip():
            raise ValueError("ambiguous component identity")
        groups.setdefault((kind, values[0][0].value), []).append(node)
    return groups


def project_hero_files(info, art=None):
    if info.kind is not FileKind.HERO_INFO or info.status is not ParseStatus.OK or not info.ref.path.endswith(".info.darkest"):
        raise ValueError("complete info parse required")
    if art is not None and (art.kind is not FileKind.HERO_ART or art.status is not ParseStatus.OK
        or art.ref.source_id != info.ref.source_id or art.ref.source != info.ref.source
        or art.ref.path != info.ref.path[:-len(".info.darkest")] + ".art.darkest"):
        raise ValueError("explicit same-source/context file pair required")
    left, right = _group(info.nodes), _group(art.nodes if art else ())
    components, diagnostics = [], []
    for kind, data_id in dict.fromkeys((*left, *right)):
        i, a = tuple(left.get((kind, data_id), ())), tuple(right.get((kind, data_id), ()))
        levels = [tuple(t.value for f in node.fields if f.name == "level" for t in f.values) for node in i]
        ambiguous_info = (len(i) > 1 and (kind in ("weapon", "armour") or any(len(level) != 1 for level in levels) or len(set(levels)) != len(levels)))
        status = ("AMBIGUOUS_INFO" if ambiguous_info else "EXACT_COMPONENT" if i and len(a) == 1 else
            "AMBIGUOUS_ART" if len(a) > 1 else "MISSING_ART" if i else "MISSING_INFO")
        if status != "EXACT_COMPONENT":
            diagnostics.append(status + ":" + kind + ":" + data_id)
        components.append(HeroComponent(kind, data_id, i, a, status,
            observe_fields(i, EQUIPMENT_FIELDS[kind]) if kind in EQUIPMENT_FIELDS else ()))
    if art is None:
        diagnostics.append("art not selected")
    return HeroFileProjection(info.ref, art.ref if art else None, tuple(components),
        info.nodes, art.nodes if art else (), not diagnostics, tuple(diagnostics),
        observe_fields(tuple(n for n in info.nodes if n.name == "resistances"), tuple((name, 1) for name in RESISTANCES)))
