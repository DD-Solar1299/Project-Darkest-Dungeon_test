from dataclasses import FrozenInstanceError, replace
from uuid import uuid4

import pytest

from dd_viewer.backend.services.common.document_dataset import (
    FieldSpec, FieldStatus, ValueForm, project_selected,
)
from dd_viewer.backend.services.common.document_template import (
    DocumentFormat, DocumentType, LayoutKind, available_templates, plan_document,
)
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.snapshot import Verification


def dataset(count=3):
    source_id = uuid4()
    refs = tuple(RecordRef("curio", uuid4(), "test", SourceType.BASE_GAME,
                           source_id, record_revision=2) for _ in range(count))
    results = tuple(Result(ResultStatus.OK, RecordSnapshot(
        ref, raw_data={"name": "한글" * 300, "zero": 0, "flag": False,
                       "unknown": None, "nested": [1, 2], "private": "not selected"}),
        revision=RevisionContext(1, 7, 2), verification=Verification.UNVERIFIED) for ref in refs)
    keys = ("name", "zero", "flag", "unknown", "missing", "nested")
    catalog = tuple(FieldSpec(key, ValueForm.RAW, (key,)) for key in keys)
    return project_selected(scope="single" if count == 1 else "selected",
        ordered_refs=refs, results=results, index_revision=7, language="koreana",
        field_catalog=catalog, selected_keys=keys)


def plan(data, **options):
    defaults = dict(template_id="generic-detail", version=1,
                    document_type=DocumentType.DETAIL, format=DocumentFormat.PPTX)
    return plan_document(data, **(defaults | options))


@pytest.mark.parametrize("format,layout,expected", [
    (DocumentFormat.PPTX, LayoutKind.CARD, 103),
    (DocumentFormat.XLSX, LayoutKind.TABLE, 2),
    (DocumentFormat.DOCX, LayoutKind.SECTION, 103),
    (DocumentFormat.TXT, LayoutKind.TEXT, 6),
])
def test_four_formats_preserve_all_records_fields_and_order(format, layout, expected):
    data = dataset(103)
    output = plan(data, format=format)
    assert output.dataset is data
    assert output.template.layout is layout
    assert len(output.blocks) == expected
    assert tuple(i for b in output.blocks for i in range(b.first_row, b.stop_row)) == tuple(range(103))
    assert tuple(b.ordinal for b in output.blocks) == tuple(range(1, expected + 1))
    assert all(b.layout is layout for b in output.blocks)
    assert output.physical_page_count is None and output.physical_sheet_count is None
    assert output.dataset.selected_fields == data.selected_fields
    assert "private" not in repr(output)


def test_missing_unknown_unsupported_counts_and_long_text_preserved():
    data = dataset()
    output = plan(data)
    counts = {x.status: x.count for x in output.status_counts}
    assert counts == {FieldStatus.PRESENT: 9, FieldStatus.UNKNOWN: 3,
                      FieldStatus.MISSING: 3, FieldStatus.UNSUPPORTED: 3}
    assert output.unverified_rows == 3
    assert output.dataset.rows[0].fields[0].value == "한글" * 300
    assert output.dataset.rows[0].fields[1].value == 0
    assert output.dataset.rows[0].fields[2].value is False


def test_deterministic_plan_and_read_only_templates():
    data = dataset(1)
    assert plan(data) == plan(data)
    assert len(available_templates()) == 4
    with pytest.raises(FrozenInstanceError):
        available_templates()[0].version = 2
    with pytest.raises(FrozenInstanceError):
        plan(data).blocks[0].stop_row = 0


@pytest.mark.parametrize("options", [
    {"template_id": "curio-guide"},
    {"template_id": "../template"},
    {"version": 2},
    {"version": True},
    {"document_type": DocumentType.GUIDE},
    {"document_type": DocumentType.COMPARISON},
    {"document_type": DocumentType.VALIDATION},
    {"format": "pdf"},
    {"format": "pptx"},
])
def test_no_implicit_fallback_or_future_template_activation(options):
    with pytest.raises((TypeError, ValueError)):
        plan(dataset(), **options)


def test_reject_tampered_field_order_and_missing_row():
    data = dataset()
    row = data.rows[0]
    for altered in (replace(row, fields=row.fields[::-1]), replace(row, fields=row.fields[:-1])):
        with pytest.raises(ValueError):
            plan(replace(data, rows=(altered, *data.rows[1:])))
    with pytest.raises(ValueError):
        plan(replace(data, rows=()))


def test_reject_stale_duplicate_and_mutable_rows():
    data = dataset()
    row = data.rows[0]
    for rows in ((replace(row, revision=replace(row.revision, index_revision=6)), *data.rows[1:]),
                 (row, row), list(data.rows)):
        with pytest.raises(ValueError):
            plan(replace(data, rows=rows))


def test_reject_inconsistent_cell_status_and_unknown_schema():
    data = dataset()
    row = data.rows[0]
    for cell in (replace(row.fields[0], status=FieldStatus.MISSING),
                 replace(row.fields[0], value=None),
                 replace(row.fields[0], value=float("nan"))):
        with pytest.raises(ValueError):
            plan(replace(data, rows=(replace(row, fields=(cell, *row.fields[1:])), *data.rows[1:])))
    with pytest.raises(ValueError):
        plan(replace(data, schema_version=2))
