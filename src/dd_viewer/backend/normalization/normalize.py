"""I04: explicit schema subset only; no folder-name record IDs or winner inference."""
from dd_viewer.shared.models.identity import RecordKey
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
    if result.status is not ParseStatus.OK:
        return NormalizationReport((), ("parse not complete; previous records must be retained",), False)
    if result.kind is FileKind.BUFF:
        return _buffs(result)
    candidates, errors = [], []
    seen = set()
    if result.kind not in (FileKind.HERO_INFO, FileKind.HERO_ART, FileKind.EFFECT):
        return NormalizationReport((), ("record schema not yet supported; parsed source retained",), False)
    for node in result.nodes:
        if result.kind is FileKind.HERO_INFO and node.name == "combat_skill":
            token, level = _single(node, "id"), _single(node, "level")
            if token is None or level is None:
                errors.append(f"line {node.line}: missing or ambiguous skill id/level")
                continue
            entity, context = "combat_skill", result.ref.path + "#level:" + level.value
        elif result.kind is FileKind.HERO_ART and node.name == "skill":
            token = _single(node, "id")
            entity, context = "skill_art", result.ref.path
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
            errors.append(f"line {node.line}: duplicate definition context")
            continue
        seen.add(key)
        claims = []
        for f in node.fields:
            target = "effect" if entity == "combat_skill" and f.name == "effect" else "buff" if entity == "effect" and f.name == "buff_ids" else None
            if target:
                claims.extend(ReferenceClaim(target, v.value, _evidence(result, v)) for v in f.values if v.value)
        # Preserve raw token order and empty fields; no integer coercion of IDs or rank strings.
        raw = tuple((f.name, tuple(v.raw for v in f.values)) for f in node.fields)
        parsed = {"node": node.name, "fields": tuple((f.name, tuple(v.value for v in f.values)) for f in node.fields)}
        candidates.append(RecordCandidate(key, result.ref, raw, parsed, (_evidence(result, token),), tuple(claims)))
    if errors:
        return NormalizationReport((), tuple(errors), False)
    return NormalizationReport(tuple(candidates), (), True)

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
    out, seen = [], set()
    for i, buff in enumerate(buffs):
        data_id = _object_value(buff, "id")
        if not isinstance(data_id, str) or not data_id.strip() or data_id in seen:
            return NormalizationReport((), ("missing or ambiguous buff identity",), False)
        seen.add(data_id)
        key = RecordKey(result.ref.source_id, "buff", data_id, result.ref.path)
        evidence = Evidence(result.ref.source_id, result.ref, f"buffs[{i}].id", data_id,
            EvidenceType.DIRECT_ID, Verification.UNVERIFIED, result.parser_version, fingerprint=result.fingerprint)
        raw = _json_projection(buff)
        out.append(RecordCandidate(key, result.ref, raw, {"buff": raw}, (evidence,)))
    return NormalizationReport(tuple(out), (), True)
