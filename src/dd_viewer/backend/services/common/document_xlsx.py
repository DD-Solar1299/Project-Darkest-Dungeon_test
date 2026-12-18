"""I10 isolated XLSX renderer. No destination, approval or file authority."""
from dataclasses import dataclass
from io import BytesIO
from math import copysign, isfinite
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from dd_viewer.backend.services.common.document_template import (
    DocumentFormat, RenderPlanCandidate, plan_document,
)

MAX_CELLS = 250_000
MAX_TEXT = 4_000_000
MAX_SHEETS = 512
HEADERS = ("Record", "Verification", "Source revision", "Record revision",
           "Workspace revision", "Field", "Form", "Unit", "Status", "Value", "Encoding")


@dataclass(frozen=True, slots=True)
class SheetTable:
    name: str
    rows: tuple[tuple, ...]
    filtered: bool = False


@dataclass(frozen=True, slots=True)
class XlsxCandidate:
    content: bytes
    sheet_count: int
    record_count: int
    field_count: int


def _text(value):
    if not isinstance(value, str):
        raise TypeError("text required")
    if any(not (c in "\t\n\r" or 32 <= ord(c) <= 0xD7FF
               or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF)
           for c in value):
        raise ValueError("unsupported XML character")
    if len(value.encode("utf-16-le")) // 2 > 32767:
        raise ValueError("Excel cell text limit")
    return value


def encode_value(value):
    """Explicit encoding for Excel precision/empty-string limits."""
    if value is None:
        return None, "ABSENT"
    if type(value) is str:
        return (_text(value), "TEXT") if value else (None, "EMPTY_TEXT")
    if type(value) is bool:
        return value, "BOOLEAN"
    if type(value) is int:
        if abs(value) <= 999_999_999_999_999:
            return value, "INTEGER"
        return _text(str(value)), "INTEGER_TEXT"
    if type(value) is float and isfinite(value):
        if (value == 0 and copysign(1, value) < 0
                or value != 0 and not 1e-307 <= abs(value) <= 1e308
                or float(format(value, ".15g")) != value):
            return repr(value), "FLOAT_TEXT"
        return value, "FLOAT"
    raise ValueError("unsupported scalar")


def build_tables(plan):
    if not isinstance(plan, RenderPlanCandidate) or plan.template.format is not DocumentFormat.XLSX:
        raise ValueError("XLSX plan required")
    spec = plan.template
    expected = plan_document(plan.dataset, template_id=spec.template_id,
        version=spec.version, document_type=spec.document_type, format=spec.format)
    if expected != plan:
        raise ValueError("render plan mismatch")
    dataset = plan.dataset
    if (len(plan.blocks) + 1 > MAX_SHEETS
            or (len(dataset.rows) * len(dataset.selected_fields) + len(plan.blocks))
            * len(HEADERS) + 24 > MAX_CELLS):
        raise ValueError("fixture workbook limit")
    info = SheetTable("Info", (
        ("Property", "Value"),
        ("Template", spec.template_id), ("Template version", str(spec.version)),
        ("Dataset schema", str(dataset.schema_version)), ("Scope", dataset.scope),
        ("Index revision", str(dataset.index_revision)), ("Language", dataset.language),
        ("Records", str(len(dataset.rows))), ("Selected fields", str(len(dataset.selected_fields))),
        ("Unverified records", str(plan.unverified_rows)),
        ("Value encoding", "EMPTY_TEXT is present empty text; *_TEXT preserves numeric precision"),
    ))
    tables = [info]
    text_size = 0
    for block in plan.blocks:
        rows = [HEADERS]
        for index in range(block.first_row, block.stop_row):
            row = dataset.rows[index]
            rev = row.revision
            for cell in row.fields:
                value, encoding = encode_value(cell.value)
                rows.append((index + 1, row.verification.value, str(rev.source_revision),
                    str(rev.record_revision), None if rev.workspace_revision is None else str(rev.workspace_revision),
                    cell.spec.key, cell.spec.form.value, cell.spec.unit, cell.status.value, value, encoding))
        tables.append(SheetTable(f"Data_{block.ordinal:03d}", tuple(rows), True))
    for table in tables:
        for row in table.rows:
            for value in row:
                if type(value) is str:
                    text_size += len(_text(value))
                    if text_size > MAX_TEXT:
                        raise ValueError("fixture text limit")
    return tuple(tables)


def _library():
    try:
        from openpyxl import Workbook, load_workbook
    except ImportError as exc:
        raise RuntimeError("optional XLSX candidate dependency unavailable") from exc
    return Workbook, load_workbook


def _check_package(content):
    with ZipFile(BytesIO(content)) as z:
        names = z.namelist()
        if z.testzip() is not None or len(set(names)) != len(names):
            raise ValueError("invalid XLSX package")
        for name in names:
            lower = name.lower()
            if any(part in lower for part in ("vbaproject", "/embeddings/", "/activex/", "/externallinks/")):
                raise ValueError("active or external payload")
            if lower.endswith(".rels"):
                if any(rel.get("TargetMode", "").casefold() == "external" for rel in ET.fromstring(z.read(name))):
                    raise ValueError("external relationship")


def render_xlsx(plan):
    """Generate and verify bytes in memory; never save to a caller path."""
    return _render_tables(build_tables(plan), len(plan.dataset.rows), len(plan.dataset.selected_fields))


def _render_tables(tables, record_count, field_count):
    Workbook, load_workbook = _library()
    from openpyxl.styles import Alignment, Font, PatternFill

    workbook = Workbook()
    workbook.remove(workbook.active)
    for table in tables:
        sheet = workbook.create_sheet(table.name)
        for r, row in enumerate(table.rows, 1):
            for c, value in enumerate(row, 1):
                cell = sheet.cell(r, c, value)
                if type(value) is str:
                    cell.data_type = "s"
                if r == 1:
                    cell.fill = PatternFill("solid", fgColor="26364A")
                    cell.font = Font(bold=True, color="FFFFFF")
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        sheet.freeze_panes = "A2"
        if table.filtered:
            sheet.auto_filter.ref = sheet.dimensions
            widths = (12, 18, 18, 18, 20, 30, 14, 14, 18, 42, 18) if len(table.rows[0]) == 11 else (10, 26, 18, 32, 20, 24, 42, 22)
        else:
            widths = (26, 60)
        from openpyxl.utils import get_column_letter
        for i, width in enumerate(widths, 1):
            sheet.column_dimensions[get_column_letter(i)].width = width
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    content = buffer.getvalue()
    _check_package(content)
    reopened = load_workbook(BytesIO(content), data_only=False)
    try:
        if reopened.sheetnames != [table.name for table in tables]:
            raise ValueError("XLSX sheet order mismatch")
        for table in tables:
            sheet = reopened[table.name]
            if (sheet.max_row != len(table.rows) or sheet.max_column != len(table.rows[0])
                    or sheet.freeze_panes != "A2"
                    or (table.filtered and sheet.auto_filter.ref != sheet.dimensions)):
                raise ValueError("XLSX structure mismatch")
            for cells, values in zip(sheet.iter_rows(), table.rows, strict=True):
                for cell, expected in zip(cells, values, strict=True):
                    if cell.hyperlink or cell.data_type in ("f", "e"):
                        raise ValueError("active or error cell")
                    actual = cell.value
                    if type(expected) is float:
                        same = type(actual) in (int, float) and actual == expected
                    else:
                        same = type(actual) is type(expected) and actual == expected
                    if not same or (type(expected) is str and cell.data_type != "s"):
                        raise ValueError("XLSX value/type readback mismatch")
    finally:
        reopened.close()
    return XlsxCandidate(content, len(tables), record_count, field_count)


def display_tables(plan):
    from dd_viewer.backend.services.common.document_display import display_records, visible_text, TITLE
    records = display_records(plan)
    headers = ("번호", "이름", "출처", "모드명/게임명", "그룹", "항목", "값", "안내")
    rows = [headers]
    for record in records:
        # Keep an identifying row even when no optional fields were selected.
        for cell in record.cells or (None,):
            if cell is None:
                group, label, value = "기본 정보", "이름", record.name
            else:
                f = cell.field
                group, label, value = cell.group, cell.label, cell.text
                if f.status.value == "PRESENT" and type(f.value) in (int, float, bool):
                    value, _ = encode_value(f.value)
                    if f.spec.unit:
                        label += " (" + visible_text(f.spec.unit) + ")"
            rows.append((record.number, record.name, record.source, record.title,
                         group, label, value, record.warning or None))
    tables = (SheetTable("Info", (("문서", "안내"), (TITLE, "숫자 정밀도 보존을 위해 일부 값은 텍스트로 표시"))),
              SheetTable("Data", tuple(rows), True))
    if sum(len(r) for t in tables for r in t.rows) > MAX_CELLS:
        raise ValueError("display fixture workbook limit")
    if sum(len(_text(v)) for t in tables for r in t.rows for v in r if type(v) is str) > MAX_TEXT:
        raise ValueError("display fixture text limit")
    return tables


def render_display_xlsx(plan):
    from dd_viewer.backend.services.common.document_display import display_counts
    tables = display_tables(plan)
    records, fields = display_counts(plan)
    return _render_tables(tables, records, fields)
