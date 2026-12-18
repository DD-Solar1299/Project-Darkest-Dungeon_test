"""I10 isolated DOCX renderer; no filesystem or export authority."""
from dataclasses import dataclass
from io import BytesIO
import json
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from dd_viewer.backend.services.common.document_template import (
    DocumentFormat, RenderPlanCandidate, plan_document,
)

MAX_RECORDS = 512
MAX_FIELDS = 20000
MAX_TEXT = 2000000
HEADERS = ("Field", "Form", "Unit", "Status", "Value (JSON scalar)")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


@dataclass(frozen=True, slots=True)
class RecordSection:
    heading: str
    revision: str
    rows: tuple[tuple[str, ...], ...]


@dataclass(frozen=True, slots=True)
class DocxLayout:
    title: str
    metadata: tuple[tuple[str, str], ...]
    sections: tuple[RecordSection, ...]


@dataclass(frozen=True, slots=True)
class DocxCandidate:
    content: bytes
    record_count: int
    table_count: int


def scalar_text(value):
    # JSON preserves exact scalar type, newlines, empty string, and negative zero.
    if value is not None and type(value) not in (str, int, float, bool):
        raise ValueError("unsupported scalar")
    text = json.dumps(value, ensure_ascii=False, allow_nan=False)
    if any(0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0xFFFE, 0xFFFF) for c in text):
        raise ValueError("unsupported XML character")
    return text


def build_layout(plan):
    if not isinstance(plan, RenderPlanCandidate) or plan.template.format is not DocumentFormat.DOCX:
        raise ValueError("DOCX plan required")
    spec = plan.template
    expected = plan_document(plan.dataset, template_id=spec.template_id,
        version=spec.version, document_type=spec.document_type, format=spec.format)
    if plan != expected:
        raise ValueError("render plan mismatch")
    data = plan.dataset
    if len(data.rows) > MAX_RECORDS or len(data.rows) * len(data.selected_fields) > MAX_FIELDS:
        raise ValueError("fixture document limit")
    metadata = (
        ("Template", spec.template_id), ("Template version", str(spec.version)),
        ("Dataset schema", str(data.schema_version)), ("Scope", data.scope),
        ("Index revision", str(data.index_revision)), ("Language", scalar_text(data.language)),
        ("Records", str(len(data.rows))), ("Selected fields", str(len(data.selected_fields))),
        ("Unverified records", str(plan.unverified_rows)),
    )
    sections = []
    text_size = sum(len(k) + len(v) for k, v in metadata)
    for block in plan.blocks:
        for index in range(block.first_row, block.stop_row):
            row = data.rows[index]
            rev = row.revision
            heading = f"Record {index + 1} | {row.verification.value}"
            revision = (f"Source revision: {rev.source_revision} | Record revision: {rev.record_revision}"
                        f" | Workspace revision: {rev.workspace_revision}")
            fields = [HEADERS]
            for cell in row.fields:
                fields.append((scalar_text(cell.spec.key), cell.spec.form.value,
                    scalar_text(cell.spec.unit), cell.status.value, scalar_text(cell.value)))
            text_size += len(heading) + len(revision) + sum(len(v) for r in fields for v in r)
            if text_size > MAX_TEXT:
                raise ValueError("fixture text limit")
            sections.append(RecordSection(heading, revision, tuple(fields)))
    return DocxLayout("Document export", metadata, tuple(sections))


def _library():
    try:
        from docx import Document
    except ImportError as exc:
        raise RuntimeError("optional DOCX candidate dependency unavailable") from exc
    return Document


def _check_package(content):
    with ZipFile(BytesIO(content)) as z:
        names = z.namelist()
        if z.testzip() is not None or len(set(names)) != len(names):
            raise ValueError("invalid DOCX package")
        for name in names:
            lower = name.lower()
            if any(part in lower for part in ("vbaproject", "/embeddings/", "/activex/", "/afchunk")):
                raise ValueError("active embedded payload")
            if lower.endswith(".rels"):
                if any(r.get("TargetMode", "").casefold() == "external" for r in ET.fromstring(z.read(name))):
                    raise ValueError("external relationship")
            if lower.startswith("word/") and lower.endswith(".xml"):
                root = ET.fromstring(z.read(name))
                if any(e.tag in {W + k for k in ("instrText", "fldSimple", "fldChar", "altChunk", "object")}
                       for e in root.iter()):
                    raise ValueError("active document field")


def render_docx(plan):
    """Return reopened, compared bytes; physical pagination is not asserted."""
    return _render_layout(build_layout(plan))


def _render_layout(layout):
    Document = _library()
    doc = Document()
    doc.add_heading(layout.title, 0)
    expected_paragraphs = [layout.title]
    expected_tables = []
    expected_order = ["p"]

    def table(rows):
        grid = doc.add_table(rows=0, cols=len(rows[0]))
        grid.style = "Table Grid"
        for values in rows:
            cells = grid.add_row().cells
            for cell, value in zip(cells, values, strict=True):
                cell.text = value
        expected_tables.append(rows)
        expected_order.append("tbl")

    table((("Property", "Value"), *layout.metadata))
    for section in layout.sections:
        doc.add_heading(section.heading, 1)
        doc.add_paragraph(section.revision)
        expected_paragraphs.extend((section.heading, section.revision))
        expected_order.extend(("p", "p"))
        table(section.rows)
    buffer = BytesIO()
    doc.save(buffer)
    content = buffer.getvalue()
    _check_package(content)
    reopened = Document(BytesIO(content))
    actual_order = [node.tag[len(W):] for node in reopened.element.body if node.tag != W + "sectPr"]
    actual_tables = [tuple(tuple(c.text for c in row.cells) for row in t.rows) for t in reopened.tables]
    if (actual_order != expected_order or [p.text for p in reopened.paragraphs] != expected_paragraphs
            or actual_tables != expected_tables):
        raise ValueError("DOCX structure or text readback mismatch")
    return DocxCandidate(content, len(layout.sections), len(expected_tables))


def display_layout(plan):
    from dd_viewer.backend.services.common.document_display import display_records, TITLE
    records = display_records(plan)
    sections = tuple(RecordSection(f"{r.number}. {r.name}", r.context,
        (("그룹", "항목", "값"), *((c.group, c.label, c.text) for c in r.cells)))
        for r in records)
    layout = DocxLayout(TITLE, (("안내", "합성 표시 검토 · 실제 제품 검증 아님"),), sections)
    size = sum(len(s.heading) + len(s.revision) + sum(len(v) for row in s.rows for v in row)
               for s in sections)
    if len(sections) > MAX_RECORDS or sum(len(s.rows) for s in sections) > MAX_FIELDS or size > MAX_TEXT:
        raise ValueError("display fixture document limit")
    return layout


def render_display_docx(plan):
    return _render_layout(display_layout(plan))
