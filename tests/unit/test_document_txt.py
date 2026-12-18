from dataclasses import replace
import json
from uuid import uuid4

import pytest

from dd_viewer.backend.services.common.document_dataset import FieldSpec, ValueForm, project_selected
from dd_viewer.backend.services.common.document_template import DocumentFormat, DocumentType, plan_document
from dd_viewer.backend.services.common.document_txt import build_lines, render_txt, verify_txt
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.snapshot import Verification


def fixture(count=2, extra=""):
    refs = tuple(RecordRef("curio", uuid4(), "hidden_id", SourceType.BASE_GAME, uuid4(),
                           record_revision=2) for _ in range(count))
    raw = {"text": "한글 😀\n\r\t\x00\x1b\x85\u2028\u202e" + extra, "zero": 0,
           "false": False, "empty": "", "unknown": None, "nested": [1, 2],
           "large": 1234567890123456789, "float": 1.0, "negative_zero": -0.0,
           "literal": "=1+1", "private": "NOT_SELECTED"}
    keys = tuple(k for k in raw if k != "private") + ("missing",)
    fields = tuple(FieldSpec(k, ValueForm.RAW, (k,)) for k in keys)
    results = tuple(Result(ResultStatus.OK, RecordSnapshot(ref, raw_data=raw),
        revision=RevisionContext(1, 7, 2), verification=Verification.UNVERIFIED) for ref in refs)
    data = project_selected(scope="single" if count == 1 else "selected", ordered_refs=refs,
        results=results, index_revision=7, language="koreana", field_catalog=fields, selected_keys=keys)
    return plan_document(data, template_id="generic-detail", version=1,
                         document_type=DocumentType.DETAIL, format=DocumentFormat.TXT)


def test_utf8_exact_values_and_selection():
    plan = fixture()
    output = render_txt(plan)
    assert output.record_count == 2 and output.block_count == 1
    text = output.content.decode("utf-8")
    assert not output.content.startswith(b"\xef\xbb\xbf")
    assert "한글 😀" in text
    assert all(c not in text for c in ("\r", "\t", "\x00", "\x1b", "\x85", "\u2028", "\u202e"))
    assert "NOT_SELECTED" not in text and "hidden_id" not in text
    fields = [json.loads(line.partition(": ")[2]) for line in text.split("\n")
              if line.startswith("Field: ")]
    values = {f["key"]: f for f in fields[:output.field_count]}
    for key, value, status in (
        ("zero", 0, "PRESENT"), ("false", False, "PRESENT"), ("empty", "", "PRESENT"),
        ("unknown", None, "UNKNOWN"), ("missing", None, "MISSING"),
        ("nested", None, "UNSUPPORTED"), ("large", 1234567890123456789, "PRESENT"),
        ("float", 1.0, "PRESENT"), ("negative_zero", -0.0, "PRESENT"),
        ("literal", "=1+1", "PRESENT"),
    ):
        assert values[key]["status"] == status
        assert type(values[key]["value"]) is type(value) and values[key]["value"] == value
    assert str(values["negative_zero"]["value"]) == "-0.0"
    assert values["text"]["value"] == "한글 😀\n\r\t\x00\x1b\x85\u2028\u202e"


def test_logical_blocks_and_order():
    plan = fixture(41)
    out = render_txt(plan)
    assert out.block_count == 3 and out.record_count == 41
    entries = [(line.partition(": ")[0], json.loads(line.partition(": ")[2]))
               for line in build_lines(plan)[1:]]
    assert [v["records"] for k, v in entries if k == "Block"] == [20, 20, 1]
    assert [v["ordinal"] for k, v in entries if k == "Record"] == list(range(1, 42))
    assert len([v for k, v in entries if k == "Field"]) == 41 * out.field_count
    assert entries[0][1]["images"] == "NOT_SUPPORTED"


@pytest.mark.parametrize("mutate", [
    lambda b: b"\xef\xbb\xbf" + b,
    lambda b: b[:-1],
    lambda b: b.replace(b"\n", b"\r\n"),
    lambda b: b.replace(b'"value": false', b'"value": 0'),
    lambda b: b.replace(b'"value": -0.0', b'"value": 0.0'),
    lambda b: b + b"\xff",
])
def test_readback_rejects_changed_bytes(mutate):
    plan = fixture()
    content = render_txt(plan).content
    changed = mutate(content)
    assert changed != content
    with pytest.raises(ValueError):
        verify_txt(changed, plan)


def test_wrong_format_and_tampered_plan():
    plan = fixture()
    with pytest.raises(ValueError):
        render_txt(replace(plan, blocks=()))
    with pytest.raises(ValueError):
        render_txt(plan_document(plan.dataset, template_id="generic-detail", version=1,
                    document_type=DocumentType.DETAIL, format=DocumentFormat.DOCX))


def test_budget_and_invalid_unicode(monkeypatch):
    from dd_viewer.backend.services.common import document_txt
    monkeypatch.setattr(document_txt, "MAX_BYTES", 50)
    with pytest.raises(ValueError, match="limit"):
        render_txt(fixture())
    monkeypatch.setattr(document_txt, "MAX_BYTES", 8 * 1024 * 1024)
    with pytest.raises(UnicodeError):
        render_txt(fixture(extra=chr(0xD800)))


def test_actual_file_readback(tmp_path):
    plan = fixture(extra="긴 문자열" * 1000)
    out = render_txt(plan)
    path = tmp_path / "fixture.txt"
    path.write_bytes(out.content)
    verify_txt(path.read_bytes(), plan)
    assert path.read_bytes() == render_txt(plan).content
