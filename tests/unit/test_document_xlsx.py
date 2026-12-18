from dataclasses import replace
from io import BytesIO
from uuid import uuid4
from zipfile import ZipFile

import pytest

from dd_viewer.backend.services.common.document_dataset import FieldSpec, ValueForm, project_selected
from dd_viewer.backend.services.common.document_template import DocumentFormat, DocumentType, plan_document
from dd_viewer.backend.services.common.document_xlsx import build_tables, encode_value, render_xlsx, _check_package
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.snapshot import Verification


def fixture(count=2):
    refs = tuple(RecordRef("curio", uuid4(), "hidden_id", SourceType.BASE_GAME, uuid4(),
                           record_revision=2) for _ in range(count))
    raw = {"text": "한글\n문자", "formula": "=1+1", "error": "#N/A", "zero": 0,
           "false": False, "empty": "", "unknown": None, "nested": [1, 2],
           "large": 1234567890123456, "float": 1.25, "precise": 0.12345678901234567,
           "negative_zero": -0.0, "private": "NOT_SELECTED"}
    keys = tuple(k for k in raw if k != "private") + ("missing",)
    fields = tuple(FieldSpec(k, ValueForm.RAW, (k,)) for k in keys)
    results = tuple(Result(ResultStatus.OK, RecordSnapshot(ref, raw_data=raw),
        revision=RevisionContext(1, 7, 2), verification=Verification.UNVERIFIED) for ref in refs)
    data = project_selected(scope="single" if count == 1 else "selected", ordered_refs=refs,
        results=results, index_revision=7, language="koreana", field_catalog=fields, selected_keys=keys)
    return plan_document(data, template_id="generic-detail", version=1,
                         document_type=DocumentType.DETAIL, format=DocumentFormat.XLSX)


def test_selected_order_status_and_encoding():
    tables = build_tables(fixture())
    data = tables[1].rows[1:]
    fields = {r[5]: r[8:] for r in data if r[0] == 1}
    assert fields["zero"] == ("PRESENT", 0, "INTEGER")
    assert fields["false"] == ("PRESENT", False, "BOOLEAN")
    assert fields["empty"] == ("PRESENT", None, "EMPTY_TEXT")
    assert fields["missing"] == ("MISSING", None, "ABSENT")
    assert fields["unknown"] == ("UNKNOWN", None, "ABSENT")
    assert fields["nested"] == ("UNSUPPORTED", None, "ABSENT")
    assert fields["large"] == ("PRESENT", "1234567890123456", "INTEGER_TEXT")
    assert fields["precise"][-1] == "FLOAT_TEXT"
    assert fields["negative_zero"][-2:] == ("-0.0", "FLOAT_TEXT")
    assert fields["formula"][-2:] == ("=1+1", "TEXT")
    assert "NOT_SELECTED" not in repr(tables) and "hidden_id" not in repr(tables)


def test_split_blocks_and_exact_record_order():
    plan = fixture(101)
    tables = build_tables(plan)
    n = len(plan.dataset.selected_fields)
    assert [s.name for s in tables] == ["Info", "Data_001", "Data_002"]
    assert [r[0] for s in tables[1:] for r in s.rows[1::n]] == list(range(1, 102))


def test_excel_limits_and_precision():
    assert encode_value(1.0) == (1.0, "FLOAT")
    assert encode_value(1e-310) == ("1e-310", "FLOAT_TEXT")
    with pytest.raises(ValueError, match="limit"):
        encode_value("😀" * 16384)
    with pytest.raises(ValueError, match="XML"):
        encode_value("bad\x00")
    with pytest.raises(ValueError):
        encode_value(float("inf"))


def test_wrong_format_and_tampered_plan():
    plan = fixture()
    with pytest.raises(ValueError):
        build_tables(replace(plan, blocks=()))
    with pytest.raises(ValueError):
        build_tables(plan_document(plan.dataset, template_id="generic-detail", version=1,
                    document_type=DocumentType.DETAIL, format=DocumentFormat.PPTX))


def test_external_relationship_rejected():
    buffer = BytesIO()
    with ZipFile(buffer, "w") as z:
        z.writestr("_rels/.rels", '<Relationships><Relationship TargetMode="External"/></Relationships>')
    with pytest.raises(ValueError, match="external"):
        _check_package(buffer.getvalue())


def test_missing_optional_dependency(monkeypatch):
    import builtins
    original = builtins.__import__
    def blocked(name, *args, **kwargs):
        if name == "openpyxl":
            raise ImportError("fixture")
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", blocked)
    with pytest.raises(RuntimeError, match="dependency unavailable"):
        render_xlsx(fixture())


def test_real_xlsx_reopen():
    openpyxl = pytest.importorskip("openpyxl", reason="candidate dependency not in product lock")
    result = render_xlsx(fixture())
    wb = openpyxl.load_workbook(BytesIO(result.content), data_only=False)
    try:
        assert result.record_count == 2 and result.sheet_count == 2
        sheet = wb["Data_001"]
        rows = {r[5].value: r for r in sheet.iter_rows(min_row=2) if r[0].value == 1}
        assert rows["formula"][9].value == "=1+1" and rows["formula"][9].data_type == "s"
        assert rows["error"][9].value == "#N/A" and rows["error"][9].data_type == "s"
        assert rows["false"][9].value is False
        assert rows["large"][9].value == "1234567890123456"
        assert rows["empty"][10].value == "EMPTY_TEXT"
        assert sheet.auto_filter.ref == sheet.dimensions and sheet.freeze_panes == "A2"
    finally:
        wb.close()
