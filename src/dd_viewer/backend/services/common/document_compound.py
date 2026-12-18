"""I10 single-record compound display candidate, not an issuer or wire DTO.

Explicit I04 parsed shapes only. No traversal of arbitrary user paths, no
engine calculations, cross-record joins, localization lookup or publication.
"""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from math import isfinite

from dd_viewer.backend.services.common.document_dataset import (
    FieldSpec, FieldStatus, FieldValue, ValueForm, project_selected,
)
from dd_viewer.backend.services.common.document_display import (
    DisplayField, DisplayPlan, DisplayBatchPlan, display_records, MAX_FIELDS, MAX_TEXT, MAX_RECORDS,
)


@dataclass(frozen=True, slots=True)
class Occurrence:
    group: str
    label: str
    ordinal: int
    value: str | int | float | bool | None
    status: FieldStatus


# Exact I04 hero_class.py labels, source paths, arity and units.
_STATS = (
    ("Max HP", "armour.hp", "최대 체력", 1, "integer"),
    ("DMG", "weapon.dmg", "피해량", 2, "integer"),
    ("Protection", "armour.prot", "방어력", 1, "percent"),
    ("DODGE", "armour.def", "회피", 1, "percent"),
    ("SPD weapon", "weapon.spd", "무기 속도", 1, "integer"),
    ("SPD armour", "armour.spd", "방어구 속도", 1, "integer"),
    ("ACC weapon modifier", "weapon.atk", "무기 명중 보정", 1, "percent"),
    ("CRIT", "weapon.crit", "치명타", 1, "percent"),
    ("Virtue Chance", "shared/rules.json", "기상 확률", 0, "percent"),
    ("Stun", "resistances.stun", "기절 저항", 1, "percent"),
    ("Debuff", "resistances.debuff", "약화 저항", 1, "percent"),
    ("Move", "resistances.move", "이동 저항", 1, "percent"),
    ("Blight", "resistances.poison", "중독 저항", 1, "percent"),
    ("Disease", "resistances.disease", "질병 저항", 1, "percent"),
    ("Bleed", "resistances.bleed", "출혈 저항", 1, "percent"),
    ("Deathblow", "resistances.death_blow", "죽음의 일격 저항", 1, "percent"),
    ("Trap", "resistances.trap", "함정 저항", 1, "percent"),
)
_SKILLS = ("combat_skill", "combat_move_skill", "riposte_skill")
_MODIFIERS = ("trinket", "trinket_set", "quirk", "disease")
_CONTEXT = (("level", "단계"), ("launch", "사용 위치"), ("target", "대상 위치"),
            ("valid_modes", "사용 가능 상태"))
_SKILL_VALUES = (("atk", "명중 원문"), ("dmg", "피해 원문"), ("crit", "치명타 원문"),
                 ("heal", "회복 원문"), ("move", "이동 원문"))
_SKILL_EFFECTS = (("effect", "효과 ID"), ("human_effects", "인간 형태 효과 ID"),
                  ("beast_effects", "괴수 형태 효과 ID"))
_EFFECT_CONTEXT = (("target", "대상"), ("chance", "확률 원문"),
                   ("duration", "지속 원문"))
_BUFF = (("stat_type", "능력치 종류"), ("stat_sub_type", "세부 종류"),
         ("amount", "수치 원문"), ("duration", "지속 원문"),
         ("duration_type", "지속 유형"), ("rule_type", "규칙 유형"),
         ("is_false_rule", "규칙 반전"))
_MISSING = object()


# GR/MOD-SPEC observed fields, projected through existing I04 definitions.
_TOWN_GROUPS = {
    "town_event": ("event", "requirements", "actions"),
    "upgrade_tree": ("tree", "requirements"),
    "upgrade_requirement": ("costs", "prerequisites"),
}
_EVENT = (
    ("base_chance", "기본 chance 원문"),
    ("per_not_rolled_additional_chance", "미발동 추가 chance 원문"),
    ("cooldown", "재발동 대기 원문"),
    ("tone", "이벤트 유형 원문"),
    ("priority", "우선순위 원문"),
    ("is_unique", "고유 여부"),
    ("complete_condition", "완료 조건 원문"),
)
_EVENT_REQ = (
    ("minimum_week", "최소 주차"),
    ("dead_heroes", "사망 영웅 수 원문"),
    ("trinket_storage_count", "장신구 보관 수 원문"),
)
_LEVEL_COUNT = (("level", "레벨"), ("count", "수량"))
_PREREQ = (("tree_id", "강화 트리 ID"), ("requirement_code", "요구사항 코드"))
_COST = (("type", "자원 유형"), ("amount", "비용 원문"))
_ACTION = (("type", "행동 유형"), ("string_data", "문자열 원문"),
           ("number_data", "수치 원문"))


def _definition(value):
    if not isinstance(value, Mapping):
        raise ValueError("normalized object required")
    pairs = _pairs(value.get("object_pairs"))
    if len({k for k, _ in pairs}) != len(pairs):
        raise ValueError("ambiguous normalized object key")
    return dict(pairs)


def _append_occurrences(out, items):
    if len(out) + len(items) > MAX_FIELDS:
        raise ValueError("compound occurrence limit")
    out.extend(items)


def _emit_values(out, obj, group, fields):
    _append_occurrences(out, tuple(_occ(group, label, 1, obj.get(key, _MISSING))
                                   for key, label in fields))


def _object_rows(out, value, group, label):
    if type(value) is not tuple:
        _append_occurrences(out, (_occ(group, label, 1,
            value if value is _MISSING or value is None else ()),))
        return ()
    if not value:
        _append_occurrences(out, (_occ(group, label, 1, "[기록된 빈 목록]"),))
        return ()
    if len(value) > MAX_FIELDS:
        raise ValueError("compound occurrence limit")
    return enumerate(value, 1)


def _emit_rows(out, value, group, label, fields):
    for i, row in _object_rows(out, value, group, label):
        _emit_values(out, _definition(row), f"{group} · {label} {i}", fields)


def _upgrade_requirement(out, obj, group, selected):
    if "costs" in selected:
        _emit_rows(out, obj.get("currency_cost", _MISSING), group, "비용", _COST)
    if "prerequisites" in selected:
        _emit_values(out, obj, group, (("prerequisite_resolve_level", "선행 영웅 레벨 원문"),))
        _emit_rows(out, obj.get("prerequisite_requirements", _MISSING),
                   group, "선행 조건", _PREREQ)


def _town_projection(record, selected):
    entity = record.ref.entity_type
    obj = _definition(record.parsed_data.get("definition"))
    id_key = "code" if entity == "upgrade_requirement" else "id"
    if obj.get(id_key) != record.ref.data_id:
        raise ValueError("normalized town or upgrade identity mismatch")
    out = []
    if entity == "town_event":
        # Keep declared event and eligibility context with actions.
        if "actions" in selected:
            selected = tuple(dict.fromkeys(("event", "requirements", *selected)))
        for key in selected:
            if key == "event":
                _emit_values(out, obj, "마을 이벤트 원문", _EVENT)
            elif key == "requirements":
                value = obj.get("requirements", _MISSING)
                if not isinstance(value, Mapping):
                    _append_occurrences(out, (_occ("발동 조건", "요구사항", 1,
                        value if value is _MISSING or value is None else ()),))
                    continue
                req = _definition(value)
                _emit_values(out, req, "발동 조건", _EVENT_REQ)
                _emit_rows(out, req.get("hero_level_counts", _MISSING),
                           "발동 조건", "영웅 레벨 조건", _LEVEL_COUNT)
                _emit_rows(out, req.get("upgrades_purchased", _MISSING),
                           "발동 조건", "강화 조건", _PREREQ)
            elif key == "actions":
                _emit_rows(out, obj.get("data", _MISSING), "이벤트 행동", "행동", _ACTION)
    elif entity == "upgrade_tree":
        if "requirements" in selected and "tree" not in selected:
            selected = ("tree", *selected)
        for key in selected:
            if key == "tree":
                _emit_values(out, obj, "강화 트리 원문", (("is_instanced", "인스턴스 여부 원문"),))
                _append_occurrences(out, _tokens("강화 트리 원문", "분류 태그", obj.get("tags", _MISSING)))
            elif key == "requirements":
                for i, row in _object_rows(out, obj.get("requirements", _MISSING),
                                           "강화 트리", "요구사항"):
                    req = _definition(row)
                    group = f"강화 요구사항 {i}"
                    _emit_values(out, req, group, (("code", "요구사항 코드"),))
                    _upgrade_requirement(out, req, group, ("costs", "prerequisites"))
    else:
        if "costs" in selected and "prerequisites" not in selected:
            selected = (*selected, "prerequisites")
        _upgrade_requirement(out, obj, "강화 요구사항", selected)
    return tuple(out)


def available_groups(entity):
    if entity in _TOWN_GROUPS:
        return _TOWN_GROUPS[entity]
    if entity == "hero_class":
        return ("stats", "resistances")
    if entity in _SKILLS:
        return ("context", "values", "effects")
    if entity == "effect":
        return ("context", "buffs")
    if entity == "trinket":
        return ("conditions", "buffs")
    if entity == "trinket_set":
        return ("buffs",)
    if entity in ("quirk", "disease"):
        return ("conditions", "buffs")
    if entity == "buff":
        return ("definition",)
    return ()


def _occ(group, label, ordinal, value):
    if value is _MISSING:
        return Occurrence(group, label, ordinal, None, FieldStatus.MISSING)
    if value is None:
        return Occurrence(group, label, ordinal, None, FieldStatus.UNKNOWN)
    if type(value) not in (str, int, float, bool) or (type(value) is float and not isfinite(value)):
        return Occurrence(group, label, ordinal, None, FieldStatus.UNSUPPORTED)
    return Occurrence(group, label, ordinal, value, FieldStatus.PRESENT)


def _pairs(value):
    if type(value) is not tuple or len(value) > MAX_FIELDS or any(
        type(x) is not tuple or len(x) != 2 or type(x[0]) is not str for x in value
    ):
        raise ValueError("unsupported normalized pair structure")
    return value


def _one(pairs, key):
    values = tuple(v for k, v in pairs if k == key)
    if len(values) > 1:
        raise ValueError("ambiguous normalized identity or object key")
    return values[0] if values else _MISSING


def _tokens(group, label, values, ordinal=1):
    if type(values) is not tuple:
        return (_occ(group, label, ordinal, values if values is _MISSING or values is None else ()),)
    if not values:
        return (_occ(group, label, ordinal, "[기록된 빈 목록]"),)
    if len(values) > MAX_FIELDS:
        raise ValueError("compound occurrence limit")
    return tuple(_occ(group, label if len(values) == 1 else f"{label} · 값 {i}", ordinal,
                      value if type(value) is str else ()) for i, value in enumerate(values, 1))


def _node_group(pairs, group, definitions):
    labels = dict(definitions)
    counts = {}
    out = []
    for key, values in pairs:
        if key not in labels:
            continue
        counts[key] = counts.get(key, 0) + 1
        out.extend(_tokens(group, labels[key], values, counts[key]))
        if len(out) > MAX_FIELDS:
            raise ValueError("compound occurrence limit")
    for key, label in definitions:
        if key not in counts:
            out.append(_occ(group, label, 1, _MISSING))
    return tuple(out)


def _hero(parsed, selected):
    rows = parsed.get("stat_fields", _MISSING)
    if type(rows) is not tuple or len(rows) > len(_STATS):
        raise ValueError("unsupported hero stat structure")
    by_name = {}
    for row in rows:
        if type(row) is not tuple or len(row) != 5 or type(row[0]) is not str or row[0] in by_name:
            raise ValueError("ambiguous hero stat row")
        by_name[row[0]] = row
    if not set(by_name).issubset({x[0] for x in _STATS}):
        raise ValueError("unsupported hero stat label")
    out = []
    for name, path, label, arity, unit in _STATS:
        group = "저항력 원문" if path.startswith("resistances.") else "장비 0단계 능력치 원문"
        key = "resistances" if path.startswith("resistances.") else "stats"
        if key not in selected:
            continue
        unit_label = label + (" (%)" if unit == "percent" else "")
        row = by_name.get(name)
        if row is None:
            out.append(_occ(group, unit_label, 1, _MISSING))
            continue
        _, actual_path, values, actual_unit, status = row
        if actual_path != path or actual_unit != unit or type(values) is not tuple:
            raise ValueError("hero stat contract mismatch")
        if status != "RAW_OBSERVED":
            if status not in ("MISSING", "AMBIGUOUS", "INVALID_ARITY", "INVALID_VALUE", "UNVERIFIED_RULE"):
                raise ValueError("unknown hero observation status")
            out.append(_occ(group, unit_label, 1, _MISSING if status == "MISSING" else None))
            continue
        if arity == 0 or len(values) != arity or any(type(v) is not str for v in values):
            raise ValueError("invalid observed hero stat")
        for i, value in enumerate(values):
            title = label + ((" 최소", " 최대")[i] if arity == 2 else "")
            if unit == "percent":
                title += " (%)"
            out.append(_occ(group, title, 1, value))
    return tuple(out)


def project_occurrences(record, selected_groups=None):
    """Pure, bounded projection of already issued snapshot data."""
    entity = record.ref.entity_type
    available = available_groups(entity)
    if not available:
        raise ValueError("entity adapter not supported")
    selected = available if selected_groups is None else tuple(selected_groups)
    if not selected or len(set(selected)) != len(selected) or not set(selected).issubset(available):
        raise ValueError("unsupported or duplicate group selection")
    # Preserve context whenever dependent values or references are selected.
    mandatory = "context" if entity in (*_SKILLS, "effect") else "conditions" if entity in ("trinket", "quirk", "disease") else None
    if mandatory and mandatory not in selected:
        selected = (mandatory, *selected)
    parsed = record.parsed_data
    out = []
    if entity == "hero_class":
        out.extend(_hero(parsed, selected))
    elif entity in (*_SKILLS, "effect"):
        if parsed.get("node") != entity:
            raise ValueError("normalized node mismatch")
        pairs = _pairs(parsed.get("fields"))
        identity = _one(pairs, "name" if entity == "effect" else "id")
        if identity != (record.ref.data_id,):
            raise ValueError("normalized identity mismatch")
        for key in selected:
            if key == "context":
                out.extend(_node_group(pairs, "발동 조건 원문", _EFFECT_CONTEXT if entity == "effect" else _CONTEXT))
            elif key == "values":
                out.extend(_node_group(pairs, "스킬 수치 원문", _SKILL_VALUES))
            elif key == "effects":
                out.extend(_node_group(pairs, "효과 참조", _SKILL_EFFECTS))
            elif key == "buffs":
                out.extend(_node_group(pairs, "Buff 참조", (("buff_ids", "Buff ID"),)))
    elif entity in _MODIFIERS:
        definition = parsed.get("definition")
        if not isinstance(definition, Mapping) or _one(_pairs(definition.get("object_pairs")), "id") != record.ref.data_id:
            raise ValueError("normalized modifier identity mismatch")
        for key in selected:
            if key == "buffs":
                out.extend(_tokens("Buff 참조", "Buff ID", parsed.get("buff_ids", _MISSING)))
            elif entity == "trinket":
                out.extend(_tokens("착용 조건", "영웅 클래스 ID", parsed.get("class_ids", _MISSING)))
                out.append(_occ("착용 조건", "세트 ID", 1, parsed.get("set_id", _MISSING)))
            else:
                out.append(_occ("기벽·질병 조건", "긍정 여부", 1, parsed.get("is_positive", _MISSING)))
                out.extend(_tokens("기벽·질병 조건", "상호배제 ID", parsed.get("incompatible_ids", _MISSING)))
    elif entity in _TOWN_GROUPS:
        out.extend(_town_projection(record, selected))
    else:
        value = parsed.get("buff")
        if not isinstance(value, Mapping):
            raise ValueError("normalized buff object required")
        pairs = _pairs(value.get("object_pairs"))
        if _one(pairs, "id") != record.ref.data_id:
            raise ValueError("normalized buff identity mismatch")
        for key, label in _BUFF:
            out.append(_occ("Buff 정의 원문", label, 1, _one(pairs, key)))
        rule = _one(pairs, "rule_data")
        if isinstance(rule, Mapping):
            rp = _pairs(rule.get("object_pairs"))
            for key, label in (("float", "규칙 수치"), ("string", "규칙 문자열")):
                v = _one(rp, key)
                if type(v) is tuple:
                    out.extend(_tokens("Buff 규칙 원문", label, v))
                else:
                    out.append(_occ("Buff 규칙 원문", label, 1, v))
        else:
            out.append(_occ("Buff 규칙 원문", "규칙 데이터", 1, rule))
    if len(out) > MAX_FIELDS or sum(len(str(x.value)) for x in out) > MAX_TEXT:
        raise ValueError("compound display limit")
    return tuple(out)


def build_compound_display(*, ref, result, index_revision, language, selected_groups=None, sources=()):
    """Build one derived DisplayPlan; never widen the original issuer's scope.

    Synthetic derived spec paths identify display occurrences only, not real
    normalized field paths or a generic technical export registry.
    """
    name = FieldSpec("name", ValueForm.IDENTITY, ("data_id",))
    base = project_selected(scope="single", ordered_refs=(ref,), results=(result,),
        index_revision=index_revision, language=language, field_catalog=(name,), selected_keys=("name",))
    occurrences = project_occurrences(result.data, selected_groups)
    items = (Occurrence("기본 정보", "이름 안내", 1, "번역 미연결 · 데이터 ID 사용", FieldStatus.PRESENT), *occurrences)
    specs = [name]
    fields = [DisplayField(name, "데이터 ID", "기본 정보")]
    values = list(base.rows[0].fields)
    for i, item in enumerate(items):
        key = f"derived.{i}"
        spec = FieldSpec(key, ValueForm.PARSED, ("compound", key))
        specs.append(spec)
        fields.append(DisplayField(spec, f"{item.label} ({item.ordinal})", item.group))
        values.append(FieldValue(spec, item.status, item.value))
    dataset = replace(base, selected_fields=tuple(specs),
                      rows=(replace(base.rows[0], fields=tuple(values)),))
    plan = DisplayPlan(dataset, tuple(fields), "name", tuple(sources))
    display_records(plan)
    return plan


def build_compound_batch(*, ordered_refs, results, index_revision, language,
                         selected_groups=None, sources=()):
    """One document candidate for an explicit ordered record selection.

    Explicit groups apply to each record; defaults may differ by entity.
    Unsupported selections fail rather than silently narrowing the request.
    """
    refs, inputs, observations = tuple(ordered_refs), tuple(results), tuple(sources)
    if not 1 <= len(refs) <= MAX_RECORDS:
        raise ValueError("batch record limit")
    name = FieldSpec("name", ValueForm.IDENTITY, ("data_id",))
    base = project_selected(scope="selected", ordered_refs=refs, results=inputs,
        index_revision=index_revision, language=language, field_catalog=(name,), selected_keys=("name",))
    by_ref = {r.data.ref: r for r in inputs}
    source_keys = {(row.ref.source_id, row.ref.source, row.revision.source_revision)
                   for row in base.rows}
    from dd_viewer.backend.services.common.document_display import SourceTitle
    titles = {}
    for title in observations:
        if not isinstance(title, SourceTitle):
            raise TypeError("typed source observation required")
        key = (title.source_id, title.source, title.revision)
        if key not in source_keys or key in titles:
            raise ValueError("unbound, stale or duplicate batch source observation")
        titles[key] = title
    groups = None if selected_groups is None else tuple(selected_groups)
    plans = []
    count = 0
    for row in base.rows:
        key = (row.ref.source_id, row.ref.source, row.revision.source_revision)
        plan = build_compound_display(ref=row.ref, result=by_ref[row.ref],
            index_revision=index_revision, language=language, selected_groups=groups,
            sources=(titles[key],) if key in titles else ())
        count += len(plan.dataset.selected_fields)
        if count > MAX_FIELDS:
            raise ValueError("batch aggregate field limit")
        plans.append(plan)
    batch = DisplayBatchPlan(tuple(plans))
    display_records(batch)
    return batch
