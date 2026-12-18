"""I10 compound candidate: actual parser/normalizer schemas, synthetic inputs."""
from dataclasses import replace
from uuid import uuid4

import pytest

from dd_viewer.backend.parser.formats import parse_bytes
from dd_viewer.backend.normalization.normalize import normalize
from dd_viewer.backend.services.common.document_compound import (
    available_groups, build_compound_display, project_occurrences,
)
from dd_viewer.backend.services.common.document_display import display_records, SourceTitle
from dd_viewer.backend.services.common.document_dataset import FieldStatus
from dd_viewer.backend.services.common.document_pptx import display_slides, render_display_pptx
from dd_viewer.backend.services.common.document_xlsx import display_tables, render_display_xlsx
from dd_viewer.backend.services.common.document_docx import display_layout, render_display_docx
from dd_viewer.backend.services.common.document_txt import display_lines, render_display_txt
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.snapshot import Verification


def normalized(kind, path, content, entity, key):
    source = uuid4()
    file = FileRef(path, source=SourceType.LOCAL_MOD, exists=True, source_id=source)
    report = normalize(parse_bytes(file, kind, content.encode("utf-8")))
    assert report.complete, report.diagnostics
    c = next(c for c in report.candidates if c.key.data_type == entity and c.key.data_id == key)
    ref = RecordRef(entity, uuid4(), key, SourceType.LOCAL_MOD, source, record_revision=2)
    return Result(ResultStatus.OK, RecordSnapshot(ref, parsed_data=c.parsed_data),
                  revision=RevisionContext(1, 7, 2), verification=Verification.UNVERIFIED)


def plan(result, groups=None, **kwargs):
    return build_compound_display(ref=result.data.ref, result=result, index_revision=7,
                                  language="koreana", selected_groups=groups, **kwargs)


def hero():
    return normalized(FileKind.HERO_INFO, "heroes/alpha/alpha.info.darkest",
        'resistances: .stun 0% .poison 60%\nweapon: .name "alpha_weapon_0" .atk 0% .dmg 6 12 .crit 3% .spd 1\narmour: .name "alpha_armour_0" .def 5% .prot 0 .hp 33 .spd 0\nid_index: .index 0\n',
        "hero_class", "alpha")


def skill():
    return normalized(FileKind.HERO_INFO, "heroes/alpha/alpha.info.darkest",
        'combat_skill: .id "strike" .level 0 .launch 12 .target 34 .effect "first" "second" .effect "third" .dmg 0 .valid_modes "human"\n',
        "combat_skill", "strike")


def modifier():
    return normalized(FileKind.TRINKET, "trinkets/test.entries.trinkets.json",
        '{"entries":[{"id":"one","hero_class_requirements":["alpha","beta"],"buffs":["b","b","c"],"private":"NOT_SELECTED"}]}',
        "trinket", "one")


def test_hero_real_normalizer_shape():
    r = hero()
    items = project_occurrences(r.data)
    vals = {x.label: (x.status, x.value) for x in items}
    assert vals["최대 체력"][1] == "33"
    assert vals["피해량 최소"][1] == "6" and vals["피해량 최대"][1] == "12"
    assert vals["방어력 (%)"][1] == "0" and vals["기절 저항 (%)"][1] == "0%"
    assert vals["기상 확률 (%)"][0] is FieldStatus.UNKNOWN
    assert vals["출혈 저항 (%)"][0] is FieldStatus.MISSING
    assert {x.group for x in project_occurrences(r.data, ("resistances",))} == {"저항력 원문"}


def test_skill_repeat_order_and_required_context():
    r = skill()
    items = project_occurrences(r.data, ("effects",))
    effects = [x for x in items if x.group == "효과 참조" and x.status is FieldStatus.PRESENT]
    assert [(x.ordinal, x.value) for x in effects] == [(1, "first"), (1, "second"), (2, "third")]
    assert any(x.label == "단계" and x.value == "0" for x in items)
    assert any(x.label == "사용 위치" and x.value == "12" for x in items)
    assert all(x.group != "스킬 수치 원문" for x in items)


def test_modifier_repeat_conditions_and_no_private():
    r = modifier()
    p = plan(r, ("buffs",))
    cells = display_records(p)[0].cells
    assert [x.text for x in cells if x.group == "Buff 참조"] == ["b", "b", "c"]
    assert [x.text for x in cells if x.group == "착용 조건"][:2] == ["alpha", "beta"]
    assert "NOT_SELECTED" not in str(cells)


def test_buff_and_effect_normalized():
    r = normalized(FileKind.BUFF, "shared/buffs/test.buffs.json",
        '{"buffs":[{"id":"b","stat_type":"max_hp","amount":0,"is_false_rule":false,"rule_data":{"float":0,"string":"x"}}]}',
        "buff", "b")
    v = {x.label:x.value for x in project_occurrences(r.data)}
    assert type(v["수치 원문"]) is int and v["수치 원문"] == 0
    assert v["규칙 반전"] is False and v["규칙 수치"] == 0
    e = normalized(FileKind.EFFECT, "effects/test.effects.darkest",
        'effect: .name "e" .target "performer" .chance 0% .buff_ids "b" "c"\n',
        "effect", "e")
    items = project_occurrences(e.data, ("buffs",))
    assert [x.value for x in items if x.group == "Buff 참조"] == ["b", "c"]
    assert any(x.label == "확률 원문" and x.value == "0%" for x in items)


def test_quirk_empty_false_and_unknown():
    r = normalized(FileKind.QUIRK_LIBRARY, "shared/quirk/test.quirk_library.json",
        '{"quirks":[{"id":"q","is_disease":false,"is_positive":false,"buffs":[],"incompatible_quirks":[]}]}',
        "quirk", "q")
    v = {x.label:x.value for x in project_occurrences(r.data)}
    assert v["긍정 여부"] is False and v["Buff ID"] == "[기록된 빈 목록]"
    assert v["상호배제 ID"] == "[기록된 빈 목록]"


def test_four_existing_display_paths():
    r = skill()
    source = SourceTitle(r.data.ref.source_id, SourceType.LOCAL_MOD, 1, "합성 모드")
    p = plan(r, ("effects",), sources=(source,))
    for rendered in (display_slides(p), display_tables(p), display_layout(p), display_lines(p)):
        s = str(rendered)
        assert all(v in s for v in ("first", "second", "third", "합성 모드", "strike"))
        assert "source_revision" not in s
    assert "third" in render_display_txt(p).content.decode("utf-8")


def test_reject_invalid_selection_revision_identity():
    r = skill()
    assert available_groups("curio") == ()
    with pytest.raises(ValueError, match="group selection"):
        plan(r, ("random",))
    with pytest.raises(ValueError, match="revision"):
        plan(replace(r, revision=RevisionContext(1, 8, 2)))
    with pytest.raises(ValueError, match="identity"):
        plan(replace(r, data=replace(r.data, parsed_data={"node":"combat_skill","fields":(("id",("wrong",)),)})))
    with pytest.raises(ValueError, match="stale"):
        plan(r, sources=(SourceTitle(r.data.ref.source_id, SourceType.LOCAL_MOD, 2, "old"),))


@pytest.mark.parametrize("library, renderer", [
    ("pptx", render_display_pptx), ("openpyxl", render_display_xlsx), ("docx", render_display_docx),
])
def test_optional_actual_compound_file(library, renderer):
    pytest.importorskip(library)
    output = renderer(plan(skill(), ("effects",)))
    assert output.content.startswith(b"PK") and output.record_count == 1
