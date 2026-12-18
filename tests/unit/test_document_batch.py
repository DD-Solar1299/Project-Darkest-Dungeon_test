"""Variable compound records use the same four display writers."""
from dataclasses import replace
from uuid import uuid4

import pytest

from dd_viewer.backend.services.common.document_compound import build_compound_batch
from dd_viewer.backend.services.common.document_display import (
    DisplayBatchPlan, SourceTitle, display_counts, display_records,
)
from dd_viewer.backend.services.common.document_pptx import display_slides, render_display_pptx
from dd_viewer.backend.services.common.document_xlsx import display_tables, render_display_xlsx
from dd_viewer.backend.services.common.document_docx import display_layout, render_display_docx
from dd_viewer.backend.services.common.document_txt import display_lines, render_display_txt
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.snapshot import Verification


def skill(source, name, effects, revision=1):
    ref = RecordRef("combat_skill", uuid4(), name, SourceType.LOCAL_MOD, source, record_revision=2)
    fields = (("id", (name,)), ("level", ("0",)), ("launch", ("12",)),
              ("target", ("34",)), *tuple(("effect", (effect,)) for effect in effects))
    return Result(ResultStatus.OK, RecordSnapshot(ref,
        parsed_data={"node": "combat_skill", "fields": fields}),
        revision=RevisionContext(revision, 7, 2), verification=Verification.UNVERIFIED)


def inputs():
    a, b = uuid4(), uuid4()
    first = skill(a, "same_id", ("first_a", "first_b", "first_b"))
    second = skill(b, "same_id", ("second_a",))
    third = skill(a, "third", ())
    titles = (SourceTitle(a, SourceType.LOCAL_MOD, 1, "합성 A"),
              SourceTitle(b, SourceType.LOCAL_MOD, 1, "합성 B"))
    return (first, second, third), titles


def batch(results=None, titles=None):
    if results is None:
        results, titles = inputs()
    return build_compound_batch(ordered_refs=tuple(r.data.ref for r in results),
        results=tuple(reversed(results)), index_revision=7, language="koreana",
        selected_groups=("effects",), sources=titles or ())


def test_variable_occurrences_and_exact_order():
    p = batch()
    records = display_records(p)
    assert [r.number for r in records] == [1, 2, 3]
    assert [r.name for r in records] == ["same_id", "same_id", "third"]
    assert [r.title for r in records] == ["합성 A", "합성 B", "합성 A"]
    values = [[c.text for c in r.cells if c.group == "효과 참조"] for r in records]
    assert values[0][:3] == ["first_a", "first_b", "first_b"]
    assert values[1][0] == "second_a"
    assert not any("first_" in x for row in values[1:] for x in row)
    assert len(records[0].cells) > len(records[1].cells)
    assert len(records[1].cells) == len(records[2].cells)
    assert display_counts(p) == (3, sum(len(r.cells) + 1 for r in records))


def test_one_document_four_layouts_and_txt():
    p = batch()
    slides, sheets, doc, lines = display_slides(p), display_tables(p), display_layout(p), display_lines(p)
    for layout in (slides, sheets, doc, lines):
        s = str(layout)
        assert all(x in s for x in ("first_a", "first_b", "second_a", "합성 A", "합성 B", "third"))
    data = sheets[1].rows[1:]
    assert {row[0] for row in data} == {1, 2, 3}
    assert [row[6] for row in data if row[0] == 1 and row[4] == "효과 참조"][:3] == [
        "first_a", "first_b", "first_b"]
    assert len(doc.sections) == 3
    assert all(any(str(n) + "." in slide.title for slide in slides) for n in (1, 2, 3))
    output = render_display_txt(p)
    assert output.record_count == 3 and output.field_count == display_counts(p)[1]
    assert output.content.decode("utf-8").splitlines() == list(lines)


def test_reject_duplicate_stale_incomplete_and_conflicting_revision():
    rs, titles = inputs()
    with pytest.raises(ValueError, match="duplicate"):
        batch((rs[0], rs[0]), titles)
    with pytest.raises(ValueError, match="revision"):
        batch((rs[0], replace(rs[1], revision=RevisionContext(1, 8, 2))), titles)
    with pytest.raises(ValueError, match="source revision"):
        batch((rs[0], skill(rs[0].data.ref.source_id, "new", ("b",), 2)), ())
    with pytest.raises(ValueError, match="stale"):
        batch(rs, (replace(titles[0], revision=3),))
    with pytest.raises(ValueError, match="incomplete"):
        build_compound_batch(ordered_refs=tuple(r.data.ref for r in rs),
            results=rs[:1], index_revision=7, language="koreana")


def test_direct_batch_validation_and_bounds(monkeypatch):
    p = batch()
    with pytest.raises(ValueError, match="duplicate"):
        display_records(DisplayBatchPlan((p.plans[0], p.plans[0])))
    with pytest.raises(ValueError, match="language"):
        display_records(DisplayBatchPlan((p.plans[0], replace(p.plans[1],
            dataset=replace(p.plans[1].dataset, language="english")))))
    with pytest.raises(ValueError, match="title"):
        display_records(DisplayBatchPlan((p.plans[0], replace(p.plans[2], sources=()))))
    from dd_viewer.backend.services.common import document_display
    monkeypatch.setattr(document_display, "MAX_FIELDS", display_counts(p)[1] - 1)
    with pytest.raises(ValueError, match="aggregate"):
        display_records(p)


@pytest.mark.parametrize("library, renderer", [
    ("pptx", render_display_pptx), ("openpyxl", render_display_xlsx), ("docx", render_display_docx),
])
def test_optional_actual_batch_file(library, renderer):
    pytest.importorskip(library)
    result = renderer(batch())
    assert result.content.startswith(b"PK") and result.record_count == 3
