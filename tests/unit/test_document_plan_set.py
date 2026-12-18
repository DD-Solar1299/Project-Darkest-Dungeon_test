"""I10 semantic parity across four existing format projections."""
from dataclasses import replace
import json
from uuid import uuid4

import pytest

from dd_viewer.backend.services.common.document_dataset import FieldSpec, ValueForm, project_selected
from dd_viewer.backend.services.common.document_template import DocumentFormat, DocumentType
from dd_viewer.backend.services.common.document_plan_set import plan_formats
from dd_viewer.backend.services.common.document_pptx import slide_text
from dd_viewer.backend.services.common.document_xlsx import build_tables
from dd_viewer.backend.services.common.document_docx import build_layout
from dd_viewer.backend.services.common.document_txt import build_lines, render_txt, verify_txt
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.snapshot import Verification


def fixture(count=2):
    refs = tuple(RecordRef("curio", uuid4(), "private-id", SourceType.BASE_GAME, uuid4(),
                          record_revision=2) for _ in range(count))
    raw = {"name": "합성 골동품", "zero": 0, "enabled": False, "empty": "",
           "unknown": None, "nested": [1, 2], "precise": 1234567890123456789,
           "float": -0.0, "literal": "=1+1", "private": "NOT_SELECTED"}
    fields = tuple(FieldSpec(k, ValueForm.RAW, (k,), "HP" if k == "zero" else None)
                   for k in (*[k for k in raw if k != "private"], "missing"))
    results = tuple(Result(ResultStatus.OK, RecordSnapshot(ref, raw_data=raw),
        revision=RevisionContext(1, 7, 2), verification=Verification.UNVERIFIED) for ref in refs)
    return project_selected(scope="single" if count == 1 else "selected",
        ordered_refs=refs, results=results, index_revision=7, language="koreana",
        field_catalog=fields, selected_keys=tuple(f.key for f in fields))


def plans(data, formats=tuple(DocumentFormat)):
    return plan_formats(data, template_id="generic-detail", version=1,
                        document_type=DocumentType.DETAIL, formats=formats)


def _card_entries(slides):
    """Read the rendered card plan independently; repeated context isn't data."""
    label = None
    value = []
    for page in slides:
        for line, role in zip(page.lines, page.roles):
            if role == "label":
                if label is not None:
                    yield label, json.loads("".join(value))
                label, value = line, []
            elif role == "label_more":
                label += line
            elif role == "value":
                value.append(line)
    if label is not None:
        yield label, json.loads("".join(value))


def _field_header(label):
    decoder = json.JSONDecoder()
    key, end = decoder.raw_decode(label)
    form, remainder = label[end + 3:].split(" | Unit: ", 1)
    unit, end = decoder.raw_decode(remainder)
    status = remainder[end + 3:]
    return [key, form, unit, status]


def _cell(value, encoding):
    if encoding == "EMPTY_TEXT":
        return ""
    if encoding == "INTEGER_TEXT":
        return int(value)
    if encoding == "FLOAT_TEXT":
        return float(value)
    if encoding == "FLOAT":
        return float(value)
    return value


def _canonical(entries):
    return json.dumps(entries, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def test_one_dataset_four_format_plans():
    data = fixture(41)
    result = plans(data)
    assert tuple(p.template.format for p in result) == tuple(DocumentFormat)
    assert all(p.dataset is data for p in result)
    assert [len(p.blocks) for p in result] == [41, 1, 41, 3]
    assert all(p.status_counts == result[0].status_counts for p in result)


def test_four_format_field_value_parity():
    data = fixture()
    pptx, xlsx, docx, txt = plans(data)
    expected = [[c.spec.key, c.spec.form.value, c.spec.unit, c.status.value, c.value]
                for row in data.rows for c in row.fields]
    slides = slide_text(pptx)
    p = [[*_field_header(label), value] for label, value in _card_entries(
        s for s in slides if s.title.startswith("Record "))]
    x = [[r[5], r[6], r[7], r[8], _cell(r[9], r[10])]
         for sheet in build_tables(xlsx)[1:] for r in sheet.rows[1:]]
    d = [[json.loads(r[0]), r[1], json.loads(r[2]), r[3], json.loads(r[4])]
         for s in build_layout(docx).sections for r in s.rows[1:]]
    t = []
    for line in build_lines(txt):
        if line.startswith("Field: "):
            f = json.loads(line.partition(": ")[2])
            t.append([f[k] for k in ("key", "form", "unit", "status", "value")])
    assert all(_canonical(v) == _canonical(expected) for v in (p, x, d, t))
    assert "NOT_SELECTED" not in _canonical([p, x, d, t])
    verify_txt(render_txt(txt).content, txt)


def test_pptx_context_preserves_scope_language_and_revisions():
    data = fixture()
    pptx = plans(data, (DocumentFormat.PPTX,))[0]
    slides = slide_text(pptx)
    info = dict(_card_entries(s for s in slides if s.title.startswith("Document export")))
    assert info["Scope"] == data.scope and info["Language"] == data.language
    assert info["Index revision"] == data.index_revision
    for i, row in enumerate(data.rows, 1):
        pages = [s for s in slides if s.title.startswith(f"Record {i} |")]
        assert pages
        expected = (f"Source revision: {row.revision.source_revision} | Record revision: {row.revision.record_revision}",
                    f"Workspace revision: {json.dumps(row.revision.workspace_revision)}")
        assert all(tuple(line for line, role in zip(s.lines, s.roles) if role == "context") == expected
                   for s in pages)


@pytest.mark.parametrize("formats", [(), (DocumentFormat.TXT, DocumentFormat.TXT), ("txt",), [DocumentFormat.TXT]])
def test_invalid_format_selection(formats):
    with pytest.raises((TypeError, ValueError)):
        plans(fixture(), formats)
