from dataclasses import replace
from io import BytesIO
from uuid import uuid4
from zipfile import ZipFile

import pytest

from dd_viewer.backend.services.common.document_dataset import FieldSpec, ValueForm, project_selected
from dd_viewer.backend.services.common.document_template import DocumentFormat, DocumentType, plan_document
from dd_viewer.backend.services.common.document_pptx import render_pptx, slide_text, _check_package
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.snapshot import Verification


def fixture(count=2, text="한글" * 400 + "\n끝\t=SUM(A1:A2)"):
    refs = tuple(RecordRef("curio", uuid4(), "test", SourceType.BASE_GAME, uuid4(),
                           record_revision=2) for _ in range(count))
    fields = tuple(FieldSpec(k, ValueForm.RAW, (k,)) for k in ("name", "zero", "flag", "unknown", "missing"))
    results = tuple(Result(ResultStatus.OK, RecordSnapshot(ref, raw_data={
        "name": text, "zero": 0, "flag": False, "unknown": None, "private": "NOT_SELECTED"}),
        revision=RevisionContext(1, 7, 2), verification=Verification.UNVERIFIED) for ref in refs)
    data = project_selected(scope="single" if count == 1 else "selected", ordered_refs=refs,
        results=results, index_revision=7, language="koreana", field_catalog=fields,
        selected_keys=tuple(f.key for f in fields))
    return plan_document(data, template_id="generic-detail", version=1,
                         document_type=DocumentType.DETAIL, format=DocumentFormat.PPTX)


def test_continuation_exact_selected_text_and_status():
    plan = fixture()
    slides = slide_text(plan)
    assert len(slides) > 2
    pages = [p for p in slides if p.title.startswith("Record 1 |")]
    assert len(pages) > 1
    joined = "".join(line for p in pages for line, role in zip(p.lines, p.roles)
                     if role == "value")
    assert "한글" * 400 in joined and "\\n끝\\t=SUM(A1:A2)" in joined
    assert joined.endswith("0falsenullnull")
    assert any('"zero" | RAW | Unit: null | PRESENT' in p.lines for p in pages)
    assert any('"unknown" | RAW | Unit: null | UNKNOWN' in p.lines for p in pages)
    assert any('"missing" | RAW | Unit: null | MISSING' in p.lines for p in pages)
    assert "NOT_SELECTED" not in str(slides)
    from dd_viewer.backend.services.common.document_pptx import _width, WIDTH_UNITS, LINES_PER_SLIDE
    assert all(all(i < LINES_PER_SLIDE for i, _ in p.positions) and len(p.lines) == len(p.roles) == len(p.positions)
               and all(_width(line) <= WIDTH_UNITS for line in p.lines) for p in slides)
    assert all("UNVERIFIED" in p.title for p in slides if p.title.startswith("Record "))
    assert slides[0].title.startswith("Document export")
    assert all("Source revision: 1 | Record revision: 2" in p.lines for p in pages)
    assert any("repeat_label" in p.roles for p in pages)


def test_card_pagination_preserves_order_and_does_not_orphan_group():
    from dd_viewer.backend.services.common.document_pptx import _pack
    entries = (("A", "first", "x" * 72 * 11),
               ("B", "second", "y" * 72 * 4),
               ("B", "third", "한" * 900),
               ("A", "fourth", ""))
    pages = _pack("Test", "", ("Source",), entries)
    assert len(pages) >= 4
    assert all(p.lines[0] == "Source" and p.roles[-1] == "value" for p in pages)
    assert [line for p in pages for line, role in zip(p.lines, p.roles) if role == "label"] == [
        "first", "second", "third", "fourth"]
    assert "".join(line for p in pages for line, role in zip(p.lines, p.roles) if role == "value") == (
        "x" * 72 * 11 + "y" * 72 * 4 + "한" * 900)
    assert all("group" in p.roles for p in pages)
    assert pages == _pack("Test", "", ("Source",), entries)


def test_header_limit_fails_closed():
    from dd_viewer.backend.services.common.document_pptx import _pack
    with pytest.raises(ValueError, match="context limit"):
        _pack("Test", "", ("한" * 900,), ())
    with pytest.raises(ValueError, match="heading limit"):
        _pack("Test", "", (), (("group", "한" * 900, "value"),))


def test_wrong_format_and_tampered_plan_rejected():
    plan = fixture()
    bad = plan_document(plan.dataset, template_id="generic-detail", version=1,
                        document_type=DocumentType.DETAIL, format=DocumentFormat.XLSX)
    with pytest.raises(ValueError):
        slide_text(bad)
    with pytest.raises(ValueError):
        slide_text(replace(plan, blocks=()))


def test_no_truncation_on_fixture_limit():
    with pytest.raises(ValueError, match="limit"):
        slide_text(fixture(count=1, text="x" * 160001))


def test_external_relationship_rejected():
    b = BytesIO()
    with ZipFile(b, "w") as z:
        z.writestr("_rels/.rels", '<Relationships><Relationship TargetMode="External"/></Relationships>')
    with pytest.raises(ValueError, match="external"):
        _check_package(b.getvalue())


def test_missing_optional_dependency_is_explicit(monkeypatch):
    import builtins
    orig = builtins.__import__
    def blocked(name, *args, **kwargs):
        if name == "pptx":
            raise ImportError("fixture")
        return orig(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", blocked)
    with pytest.raises(RuntimeError, match="dependency unavailable"):
        render_pptx(fixture(count=1, text="test"))


def test_real_pptx_reopen():
    pptx = pytest.importorskip("pptx", reason="isolated candidate dependency not in product lock")
    plan = fixture()
    result = render_pptx(plan)
    reopened = pptx.Presentation(BytesIO(result.content))
    assert result.record_count == 2
    assert result.slide_count == len(reopened.slides) == len(slide_text(plan))
    assert tuple(tuple(s.text for s in page.shapes) for page in reopened.slides) == tuple(
        (page.title, *page.lines) for page in slide_text(plan))
    assert reopened.slide_width == 18288000 and reopened.slide_height == 10287000
    for slide, expected in zip(reopened.slides, slide_text(plan)):
        assert [s.name for s in slide.shapes] == ["I10:title", *("I10:" + r for r in expected.roles)]
        assert all(s.left >= 0 and s.top >= 0 and s.left + s.width <= reopened.slide_width
                   and s.top + s.height <= reopened.slide_height for s in slide.shapes)
        for i, a in enumerate(slide.shapes):
            for b in list(slide.shapes)[i+1:]:
                assert (a.top+a.height <= b.top or b.top+b.height <= a.top
                        or a.left+a.width <= b.left or b.left+b.width <= a.left)


def test_short_cards_share_one_physical_row_and_long_cards_continue():
    from dd_viewer.backend.services.common.document_pptx import _pack
    entries = tuple(("A", f"label{i}", str(i)) for i in range(8))
    pages = _pack("Test", "", ("source",), entries)
    assert len(pages) == 1
    page, = pages
    pairs = [(row, col, line) for line, (row, col) in zip(page.lines, page.positions)
             if col != "full"]
    assert pairs == [(i+2, col, text) for i in range(8)
                     for col, text in (("left", f"label{i}"), ("right", str(i)))]
    mixed = _pack("Test", "", ("source",),
                  (*entries, ("B", "long", "한" * 800), ("A", "last", "done")))
    assert len(mixed) > 1
    assert "".join(line for p in mixed for line, role in zip(p.lines,p.roles)
                   if role == "value") == "01234567" + "한" * 800 + "done"
    assert any("repeat_label" in p.roles for p in mixed)
    assert all(p.roles[-1] == "value" for p in mixed)


def test_compact_width_boundary():
    from dd_viewer.backend.services.common.document_pptx import _pack
    p, = _pack("Test", "", (), (("A", "한"*15, "한"*28), ("A", "한"*16, "short"),
                                ("A", "short", "한"*29)))
    assert sum(col == "left" for _, col in p.positions) == 1
    assert sum(col == "right" for _, col in p.positions) == 1
