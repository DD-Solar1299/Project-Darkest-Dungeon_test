"""I10 town/upgrade display from existing I04 normalized definitions."""
from dataclasses import replace
import json
from uuid import uuid4

import pytest

from dd_viewer.backend.parser.formats import parse_bytes
from dd_viewer.backend.normalization.normalize import normalize
from dd_viewer.backend.services.common.document_compound import (
    available_groups, build_compound_batch, project_occurrences,
)
from dd_viewer.backend.services.common.document_display import display_records
from dd_viewer.backend.services.common.document_dataset import FieldStatus
from dd_viewer.backend.services.common.document_pptx import display_slides
from dd_viewer.backend.services.common.document_xlsx import display_tables
from dd_viewer.backend.services.common.document_docx import display_layout
from dd_viewer.backend.services.common.document_txt import render_display_txt
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.snapshot import Verification


def normalized(kind, path, content, source):
    file = FileRef(path, source=SourceType.LOCAL_MOD, exists=True, source_id=source)
    report = normalize(parse_bytes(file, kind, json.dumps(content).encode("utf-8")))
    assert report.complete, report.diagnostics
    results = []
    for c in report.candidates:
        ref = RecordRef(c.key.data_type, uuid4(), c.key.data_id,
                        SourceType.LOCAL_MOD, source, record_revision=2)
        results.append(Result(ResultStatus.OK, RecordSnapshot(ref, parsed_data=c.parsed_data),
                              revision=RevisionContext(1, 7, 2), verification=Verification.UNVERIFIED))
    return tuple(results)


def fixtures():
    source = uuid4()
    event, = normalized(FileKind.TOWN_EVENT, "campaign/town_events/demo.town_events.events.json",
        {"events": [{"id": "event1", "base_chance": 0, "per_not_rolled_additional_chance": 0,
                     "cooldown": 0, "is_unique": False, "tone": "good",
                     "requirements": {"minimum_week": 2, "dead_heroes": 0,
                         "hero_level_counts": [{"level": 1, "count": 2}, {"level": 3, "count": 1}],
                         "upgrades_purchased": [{"tree_id": "tree", "requirement_code": "r0"}]},
                     "data": [{"type": "roster_stress_heal", "string_data": "x", "number_data": 0},
                              {"type": "bonus_recruit", "string_data": "alpha", "number_data": 1}],
                     "private": "NOT_SELECTED"}]}, source)
    tree, req, empty = normalized(FileKind.UPGRADE, "upgrades/building/demo.upgrades.json",
        {"trees": [{"id": "tree", "is_instanced": False, "tags": ["building"],
                    "requirements": [{"code": "r1",
                        "currency_cost": [{"type": "gold", "amount": 0}, {"type": "deed", "amount": 2}],
                        "prerequisite_requirements": [{"tree_id": "tree", "requirement_code": "r0"}]},
                        {"code": "r2", "currency_cost": [], "prerequisite_requirements": []}]}]}, source)
    return event, tree, req, empty


def group_values(items, group):
    return {x.label: x.value for x in items if x.group == group}


def test_event_actions_preserve_eligibility_and_raw_types():
    event, *_ = fixtures()
    items = project_occurrences(event.data, ("actions",))
    assert group_values(items, "마을 이벤트 원문")["기본 chance 원문"] == 0
    assert group_values(items, "마을 이벤트 원문")["고유 여부"] is False
    assert group_values(items, "발동 조건")["최소 주차"] == 2
    assert group_values(items, "발동 조건 · 영웅 레벨 조건 1") == {"레벨": 1, "수량": 2}
    assert group_values(items, "발동 조건 · 영웅 레벨 조건 2") == {"레벨": 3, "수량": 1}
    assert group_values(items, "이벤트 행동 · 행동 1") == {
        "행동 유형": "roster_stress_heal", "문자열 원문": "x", "수치 원문": 0}
    assert group_values(items, "이벤트 행동 · 행동 2")["문자열 원문"] == "alpha"
    assert "NOT_SELECTED" not in str(items)


def test_upgrade_pairs_and_empty_list():
    _, tree, req, empty = fixtures()
    items = project_occurrences(req.data, ("costs",))
    assert group_values(items, "강화 요구사항 · 비용 1") == {"자원 유형": "gold", "비용 원문": 0}
    assert group_values(items, "강화 요구사항 · 비용 2") == {"자원 유형": "deed", "비용 원문": 2}
    assert group_values(items, "강화 요구사항 · 선행 조건 1") == {"강화 트리 ID": "tree", "요구사항 코드": "r0"}
    assert any(x.value == "[기록된 빈 목록]" and x.label == "비용" for x in project_occurrences(empty.data))
    nested = project_occurrences(tree.data, ("requirements",))
    assert group_values(nested, "강화 트리 원문")["인스턴스 여부 원문"] is False
    assert group_values(nested, "강화 요구사항 1")["요구사항 코드"] == "r1"
    assert group_values(nested, "강화 요구사항 2")["요구사항 코드"] == "r2"
    assert group_values(nested, "강화 요구사항 1 · 비용 2")["비용 원문"] == 2


def test_mixed_batch_reuses_four_layouts():
    results = fixtures()
    plan = build_compound_batch(ordered_refs=tuple(r.data.ref for r in results),
        results=results, index_revision=7, language="koreana")
    assert [r.name for r in display_records(plan)] == ["event1", "tree", "r1", "r2"]
    txt = render_display_txt(plan)
    assert txt.record_count == 4
    for layout in (display_slides(plan), display_tables(plan), display_layout(plan),
                   txt.content.decode("utf-8")):
        assert all(v in str(layout) for v in ("event1", "roster_stress_heal", "gold", "deed"))
        assert "NOT_SELECTED" not in str(layout)


def test_reject_unknown_schema_and_ambiguous_identity():
    event, *_ = fixtures()
    for entity in ("monster", "curio", "dungeon", "building"):
        assert not available_groups(entity)
    with pytest.raises(ValueError, match="identity"):
        project_occurrences(replace(event.data, parsed_data={"definition": {
            "object_pairs": (("id", "wrong"),)}}))
    with pytest.raises(ValueError, match="ambiguous"):
        project_occurrences(replace(event.data, parsed_data={"definition": {
            "object_pairs": (("id", "event1"), ("id", "event1"))}}))


def test_missing_null_and_unsupported_stay_distinct():
    event, *_ = fixtures()
    data = replace(event.data, parsed_data={"definition": {"object_pairs": (
        ("id", "event1"), ("base_chance", None), ("requirements", ()),
        ("data", ()),)}})
    items = project_occurrences(data)
    by_label = {x.label: x for x in items}
    assert by_label["기본 chance 원문"].status is FieldStatus.UNKNOWN
    assert by_label["재발동 대기 원문"].status is FieldStatus.MISSING
    assert by_label["요구사항"].status is FieldStatus.UNSUPPORTED
    assert by_label["행동"].value == "[기록된 빈 목록]"
