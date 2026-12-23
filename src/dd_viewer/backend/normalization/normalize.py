"""I04: explicit schema subset only; no folder-name record IDs or winner inference."""
from dd_viewer.shared.models.identity import RecordKey
from dd_viewer.backend.normalization.hero_class import class_candidate
from dd_viewer.shared.models.evidence import Evidence, EvidenceType
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.normalized import RecordCandidate, ReferenceClaim, NormalizationReport
from dd_viewer.shared.models.parsed import ParseStatus, JsonObject
from dd_viewer.shared.models.inventory import FileKind


def _single(node, field):
    fields = [f for f in node.fields if f.name == field]
    return fields[0].values[0] if len(fields) == 1 and len(fields[0].values) == 1 else None


def _evidence(result, token):
    return Evidence(result.ref.source_id, result.ref, f"line:{token.line}:col:{token.column}", token.raw,
        EvidenceType.DIRECT_ID, Verification.UNVERIFIED, result.parser_version, fingerprint=result.fingerprint)


def normalize(result):
    from dd_viewer.backend.normalization.catalog_content import CATALOG_FILE_KINDS, normalize_catalog
    if result.kind in CATALOG_FILE_KINDS:
        # Lenient catalog tier: never blocks a source refresh (see catalog_content).
        return normalize_catalog(result)
    if result.status is not ParseStatus.OK:
        # The parser's own reason first, so the user sees why the file was read only in part.
        return NormalizationReport((), (*result.diagnostics[:1], "parse not complete; previous records must be retained"), False)
    if result.kind in (FileKind.TRINKET,FileKind.TRINKET_SET,FileKind.QUIRK_LIBRARY):
        from dd_viewer.backend.normalization.build_modifiers import normalize_modifiers
        return normalize_modifiers(result)
    if result.kind in (FileKind.PARTY_LIBRARY,FileKind.TOWN_EVENT):
        from dd_viewer.backend.normalization.codex_content import normalize_content
        return normalize_content(result)
    if result.kind is FileKind.BUFF:
        return _buffs(result)
    if result.kind is FileKind.UPGRADE:
        return _upgrades(result)
    candidates, errors, notes = [], [], []
    seen = set()
    if result.kind not in (FileKind.HERO_INFO, FileKind.HERO_ART, FileKind.EFFECT):
        return NormalizationReport((), ("record schema not yet supported; parsed source retained",), False)
    for node in result.nodes:
        if result.kind is FileKind.HERO_INFO and node.name in ("combat_skill", "combat_move_skill", "riposte_skill"):
            token, level = _single(node, "id"), _single(node, "level")
            level_fields = [f for f in node.fields if f.name == "level"]
            if token is None or (level is None and (node.name in ("combat_skill", "riposte_skill") or level_fields)):
                errors.append(f"line {node.line}: missing or ambiguous skill id/level")
                continue
            entity = node.name
            context = result.ref.path + ("#level:" + level.value if level is not None else "#no_level")
        elif result.kind is FileKind.HERO_ART and node.name in ("skill", "combat_skill", "combat_move_skill", "riposte_skill"):
            token = _single(node, "id")
            entity = {"combat_move_skill": "move_skill_art", "riposte_skill": "riposte_skill_art"}.get(node.name, "skill_art")
            context = result.ref.path
        elif result.kind in (FileKind.HERO_INFO, FileKind.HERO_ART) and node.name in ("weapon", "armour"):
            token = _single(node, "name")
            entity = node.name if result.kind is FileKind.HERO_INFO else node.name + "_art"
            context = result.ref.path
        elif result.kind is FileKind.HERO_INFO and node.name == "mode":
            token = _single(node, "id")
            entity, context = "hero_mode", result.ref.path
        elif result.kind is FileKind.EFFECT and node.name == "effect":
            token = _single(node, "name")
            entity, context = "effect", result.ref.path
        else:
            # Preserve all other records in ParseResult; no fabricated ID.
            continue
        if token is None or not token.value.strip():
            errors.append(f"line {node.line}: identity missing")
            continue
        key = RecordKey(result.ref.source_id, entity, token.value, context)
        if key in seen:
            # Assumption (not measured in game): inside one file the later definition wins,
            # like later files win over earlier ones. Keep the later one and say so.
            notes.append(f"line {node.line}: duplicate definition context (later definition kept)")
            candidates = [c for c in candidates if c.key != key]
        seen.add(key)
        claims = []
        for f in node.fields:
            target = ("effect" if entity in ("combat_skill", "combat_move_skill", "riposte_skill") and f.name == "effect"
                else "effect" if entity == "combat_skill" and f.name in ("human_effects", "beast_effects")
                else "effect" if entity == "effect" and f.name == "riposte_effect"
                else "buff" if entity == "effect" and f.name == "buff_ids"
                else "upgrade_requirement" if entity in ("weapon", "armour") and f.name == "upgradeRequirementCode"
                else None)
            if target:
                # Empty/whitespace-only direct IDs cannot form ReferenceClaim.
                # Keep their original fields below; never trim a nonblank ID.
                claims.extend(ReferenceClaim(target, v.value, _evidence(result, v)) for v in f.values
                    if v.value.strip())
        # Preserve raw token order and empty fields; no integer coercion of IDs or rank strings.
        raw = tuple((f.name, tuple(v.raw for v in f.values)) for f in node.fields)
        parsed = {"node": node.name, "fields": tuple((f.name, tuple(v.value for v in f.values)) for f in node.fields)}
        candidates.append(RecordCandidate(key, result.ref, raw, parsed, (_evidence(result, token),), tuple(claims)))
    if errors:
        return NormalizationReport((), tuple(errors), False)
    if result.kind is FileKind.HERO_INFO:
        try:
            hero=class_candidate(result)
        except ValueError as exc:
            return NormalizationReport((), (str(exc),), False)
        if hero is not None:
            candidates.append(hero)
    # A resolved duplicate is a note, not a failure: the game itself loads such files.
    return NormalizationReport(tuple(candidates), tuple(notes), True)

def _object_value(obj, name):
    if not isinstance(obj, JsonObject):
        return None
    values = [value for key, value in obj.pairs if key == name]
    return values[0] if len(values) == 1 else None


def _json_projection(value):
    if isinstance(value, JsonObject):
        return {"object_pairs": tuple((k, _json_projection(v)) for k, v in value.pairs)}
    if isinstance(value, tuple):
        return tuple(_json_projection(v) for v in value)
    return value


def _buffs(result):
    buffs = _object_value(result.structured, "buffs")
    if not isinstance(buffs, tuple):
        return NormalizationReport((), ("missing or ambiguous buffs array",), False)
    out, seen, errors, notes = [], {}, [], []
    for i, buff in enumerate(buffs):
        data_id = _object_value(buff, "id")
        if not isinstance(data_id, str) or not data_id.strip():
            errors.append(f"missing or ambiguous buff identity at buffs[{i}].id")
            continue
        if data_id in seen:
            # Same assumption as .darkest files: the later definition in the file wins.
            notes.append(f"duplicate buff identity {data_id!r}: buffs[{seen[data_id]}].id and buffs[{i}].id (later kept)")
            out = [c for c in out if c.key.data_id != data_id]
        seen[data_id] = i
        key = RecordKey(result.ref.source_id, "buff", data_id, result.ref.path)
        evidence = Evidence(result.ref.source_id, result.ref, f"buffs[{i}].id", data_id,
            EvidenceType.DIRECT_ID, Verification.UNVERIFIED, result.parser_version, fingerprint=result.fingerprint)
        raw = _json_projection(buff)
        out.append(RecordCandidate(key, result.ref, raw, {"buff": raw}, (evidence,)))
    if errors:
        return NormalizationReport((), tuple(errors), False)
    return NormalizationReport(tuple(out), tuple(notes), True)


def _upgrades(result):
    trees = _object_value(result.structured, "trees")
    if not isinstance(trees, tuple):
        return NormalizationReport((), ("missing or ambiguous trees array",), False)
    out, seen = [], set()
    def add(entity, data_id, context, value, span):
        if not isinstance(data_id, str) or not data_id.strip():
            raise ValueError("missing or ambiguous upgrade identity")
        key = RecordKey(result.ref.source_id, entity, data_id, context)
        if key in seen:
            raise ValueError("duplicate upgrade identity")
        seen.add(key)
        evidence = Evidence(result.ref.source_id, result.ref, span, data_id, EvidenceType.DIRECT_ID,
            Verification.UNVERIFIED, result.parser_version, fingerprint=result.fingerprint)
        raw = _json_projection(value)
        out.append(RecordCandidate(key, result.ref, raw, {"definition": raw}, (evidence,)))
    try:
        for i, tree in enumerate(trees):
            tree_id = _object_value(tree, "id")
            add("upgrade_tree", tree_id, result.ref.path, tree, f"trees[{i}].id")
            requirements = _object_value(tree, "requirements")
            if not isinstance(requirements, tuple):
                raise ValueError("missing or ambiguous requirements array")
            for j, item in enumerate(requirements):
                add("upgrade_requirement", _object_value(item, "code"),
                    result.ref.path + "#tree:" + tree_id, item, f"trees[{i}].requirements[{j}].code")
    except ValueError as exc:
        return NormalizationReport((), (str(exc),), False)
    return NormalizationReport(tuple(out), (), True)
