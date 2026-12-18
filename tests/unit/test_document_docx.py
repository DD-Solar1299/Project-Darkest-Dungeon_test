from dataclasses import replace
from io import BytesIO
from uuid import uuid4
from zipfile import ZipFile

import pytest

from dd_viewer.backend.services.common.document_dataset import FieldSpec, ValueForm, project_selected
from dd_viewer.backend.services.common.document_template import DocumentFormat, DocumentType, plan_document
from dd_viewer.backend.services.common.document_docx import build_layout, scalar_text, render_docx, _check_package
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.snapshot import Verification


def fixture(count=2):
    refs = tuple(RecordRef("curio", uuid4(), "hidden_id", SourceType.BASE_GAME, uuid4(),
                           record_revision=2) for _ in range(count))
    raw = {"text": "한글" * 300 + "\n\t끝", "zero": 0, "false": False, "empty": "",
           "unknown": None, "nested": [1, 2], "formula": "=1+1", "private": "NOT_SELECTED"}
    keys = tuple(k for k in raw if k != "private") + ("missing",)
    fields = tuple(FieldSpec(k, ValueForm.RAW, (k,)) for k in keys)
    results = tuple(Result(ResultStatus.OK, RecordSnapshot(ref, raw_data=raw),
        revision=RevisionContext(1, 7, 2), verification=Verification.UNVERIFIED) for ref in refs)
    data = project_selected(scope="single" if count == 1 else "selected", ordered_refs=refs,
        results=results, index_revision=7, language="koreana", field_catalog=fields, selected_keys=keys)
    return plan_document(data, template_id="generic-detail", version=1,
                         document_type=DocumentType.DETAIL, format=DocumentFormat.DOCX)


def test_selection_order_and_scalar_status():
    layout = build_layout(fixture())
    assert len(layout.sections) == 2
    assert layout.sections[0].heading == "Record 1 | UNVERIFIED"
    fields = {r[0]: r[3:] for r in layout.sections[0].rows[1:]}
    assert fields['"zero"'] == ("PRESENT", "0")
    assert fields['"false"'] == ("PRESENT", "false")
    assert fields['"empty"'] == ("PRESENT", '""')
    assert fields['"unknown"'] == ("UNKNOWN", "null")
    assert fields['"missing"'] == ("MISSING", "null")
    assert fields['"nested"'] == ("UNSUPPORTED", "null")
    assert fields['"formula"'] == ("PRESENT", '"=1+1"')
    assert "한글" * 300 in fields['"text"'][1]
    assert "NOT_SELECTED" not in repr(layout) and "hidden_id" not in repr(layout)


def test_scalar_lossless_and_reject_invalid():
    import json
    for value in ("한글\r\n\t\x00", "", 1234567890123456789, -0.0, False, None):
        assert json.loads(scalar_text(value)) == value
    with pytest.raises(ValueError):
        scalar_text(float("inf"))
    with pytest.raises(ValueError):
        scalar_text(chr(0xD800))


def test_wrong_format_and_tampered_plan():
    plan = fixture()
    with pytest.raises(ValueError):
        build_layout(replace(plan, blocks=()))
    with pytest.raises(ValueError):
        build_layout(plan_document(plan.dataset, template_id="generic-detail", version=1,
                    document_type=DocumentType.DETAIL, format=DocumentFormat.TXT))


def test_document_budget():
    with pytest.raises(ValueError, match="limit"):
        build_layout(fixture(513))


@pytest.mark.parametrize("name,payload", [
    ("_rels/.rels", '<Relationships><Relationship TargetMode="External"/></Relationships>'),
    ("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:fldSimple/></w:document>'),
    ("word/embeddings/object.bin", "payload"),
])
def test_active_package_rejected(name, payload):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as z:
        z.writestr(name, payload)
    with pytest.raises(ValueError):
        _check_package(buffer.getvalue())


def test_missing_optional_dependency(monkeypatch):
    import builtins
    original = builtins.__import__
    def blocked(name, *args, **kwargs):
        if name == "docx":
            raise ImportError("fixture")
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", blocked)
    with pytest.raises(RuntimeError, match="dependency unavailable"):
        render_docx(fixture())


def test_real_docx_reopen():
    docx = pytest.importorskip("docx", reason="candidate dependency not in product lock")
    plan = fixture()
    result = render_docx(plan)
    reopened = docx.Document(BytesIO(result.content))
    assert result.record_count == 2 and result.table_count == 3
    assert len(reopened.tables) == 3
    assert reopened.paragraphs[1].text == "Record 1 | UNVERIFIED"
    assert tuple(tuple(c.text for c in r.cells) for r in reopened.tables[1].rows) == build_layout(plan).sections[0].rows
