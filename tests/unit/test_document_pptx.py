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
    joined = "".join(line for p in slides if p.title.startswith("Record 1 |") for line in p.lines)
    assert "한글" * 400 in joined and "\\n끝\\t=SUM(A1:A2)" in joined
    assert '["zero","RAW",null,"PRESENT",0]' in joined
    assert '["flag","RAW",null,"PRESENT",false]' in joined
    assert '["unknown","RAW",null,"UNKNOWN",null]' in joined
    assert '["missing","RAW",null,"MISSING",null]' in joined
    assert "NOT_SELECTED" not in joined
    assert all(len(p.lines) <= 8 and all(len(line) <= 40 for line in p.lines) for p in slides)
    assert all("UNVERIFIED" in p.title for p in slides if p.title.startswith("Record "))
    assert slides[0].title.startswith("Document export")
    context = "".join(line for p in slides if p.title.startswith("Record 1 context |") for line in p.lines)
    assert '["Source revision",1]' in context and '["Record revision",2]' in context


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
