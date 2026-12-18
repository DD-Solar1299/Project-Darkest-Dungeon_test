"""I10 in-memory generic PPTX fixture; no path, approval, or product authority."""
from dataclasses import dataclass
from io import BytesIO
import json
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from dd_viewer.backend.services.common.document_template import (
    DocumentFormat, RenderPlanCandidate, plan_document,
)

# Fixture limits, not final template dimensions or product acceptance criteria.
CHARS_PER_LINE = 40
LINES_PER_SLIDE = 8
MAX_SLIDES = 512
MAX_TEXT = 160_000


@dataclass(frozen=True, slots=True)
class SlideText:
    title: str
    lines: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class PptxCandidate:
    content: bytes
    slide_count: int
    record_count: int


def slide_text(plan):
    """Plan exact field text and continuation slides; never truncate a value."""
    if not isinstance(plan, RenderPlanCandidate) or plan.template.format is not DocumentFormat.PPTX:
        raise ValueError("PPTX plan required")
    spec = plan.template
    expected = plan_document(plan.dataset, template_id=spec.template_id,
        version=spec.version, document_type=spec.document_type, format=spec.format)
    if plan != expected:
        raise ValueError("render plan mismatch")
    slides = []
    total_chars = 0

    def append_context(title, values):
        nonlocal total_chars
        lines = []
        for key, value in values:
            text = json.dumps([key, value], ensure_ascii=False, allow_nan=False,
                              separators=(",", ":"))
            if any(0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0xFFFE, 0xFFFF) for c in text):
                raise ValueError("unsupported XML character")
            total_chars += len(text)
            if total_chars > MAX_TEXT:
                raise ValueError("fixture text limit")
            lines.extend(text[i:i + CHARS_PER_LINE] for i in range(0, len(text), CHARS_PER_LINE))
        pages = (len(lines) + LINES_PER_SLIDE - 1) // LINES_PER_SLIDE
        for offset in range(0, len(lines), LINES_PER_SLIDE):
            if len(slides) >= MAX_SLIDES:
                raise ValueError("fixture slide limit")
            slides.append(SlideText(f"{title} | {offset // LINES_PER_SLIDE + 1}/{pages}",
                                    tuple(lines[offset:offset + LINES_PER_SLIDE])))

    data = plan.dataset
    append_context("Document export", (
        ("Template", spec.template_id), ("Template version", spec.version),
        ("Dataset schema", data.schema_version), ("Scope", data.scope),
        ("Index revision", data.index_revision), ("Language", data.language),
        ("Records", len(data.rows)), ("Selected fields", len(data.selected_fields)),
        ("Unverified records", plan.unverified_rows),
    ))
    for index, row in enumerate(plan.dataset.rows, 1):
        rev = row.revision
        append_context(f"Record {index} context | {row.verification.value}", (
            ("Source revision", rev.source_revision), ("Record revision", rev.record_revision),
            ("Workspace revision", rev.workspace_revision),
        ))
        lines = []
        for cell in row.fields:
            # JSON scalar escaping preserves whitespace, 0, False, and empty strings.
            # Labels and unit are also escaped; no hyperlinks or executable objects.
            text = json.dumps([cell.spec.key, cell.spec.form.value, cell.spec.unit,
                               cell.status.value, cell.value], ensure_ascii=False,
                              allow_nan=False, separators=(",", ":"))
            if any(0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0xFFFE, 0xFFFF) for c in text):
                raise ValueError("unsupported XML character")
            total_chars += len(text)
            if total_chars > MAX_TEXT:
                raise ValueError("fixture text limit")
            lines.extend(text[i:i + CHARS_PER_LINE] for i in range(0, len(text), CHARS_PER_LINE))
        pages = (len(lines) + LINES_PER_SLIDE - 1) // LINES_PER_SLIDE
        for offset in range(0, len(lines), LINES_PER_SLIDE):
            if len(slides) >= MAX_SLIDES:
                raise ValueError("fixture slide limit")
            page = offset // LINES_PER_SLIDE + 1
            title = f"Record {index} | {page}/{pages} | {row.verification.value}"
            slides.append(SlideText(title, tuple(lines[offset:offset + LINES_PER_SLIDE])))
    return tuple(slides)


def _presentation():
    try:
        from pptx import Presentation
    except ImportError as exc:
        raise RuntimeError("optional PPTX candidate dependency unavailable") from exc
    return Presentation


def _check_package(content):
    """Check generated ZIP and reject external links or active embedded payloads."""
    with ZipFile(BytesIO(content)) as z:
        if z.testzip() is not None or len(set(z.namelist())) != len(z.namelist()):
            raise ValueError("invalid PPTX package")
        for name in z.namelist():
            lower = name.lower()
            if "vbaproject" in lower or "/embeddings/" in lower or "/activex/" in lower:
                raise ValueError("active embedded payload")
            if name.endswith(".rels"):
                for rel in ET.fromstring(z.read(name)):
                    if rel.get("TargetMode", "").casefold() == "external":
                        raise ValueError("external relationship")


def render_pptx(plan):
    """Return only reopened, verified in-memory bytes, not a saved output receipt."""
    return _render_slides(slide_text(plan), len(plan.dataset.rows))


def _render_slides(expected, record_count):
    Presentation = _presentation()
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(20), Inches(11.25)
    for page in expected:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        def text_box(text, top, height, size):
            shape = slide.shapes.add_textbox(Inches(1), Inches(top), Inches(18), Inches(height))
            frame = shape.text_frame
            frame.word_wrap = False
            frame.margin_left = frame.margin_right = Pt(0)
            frame.margin_top = frame.margin_bottom = Pt(0)
            paragraph = frame.paragraphs[0]
            run = paragraph.add_run()
            run.text = text
            run.font.size = Pt(size)
            run.font.color.rgb = RGBColor(31, 41, 55)
        text_box(page.title, 0.55, 0.85, 26)
        for i, line in enumerate(page.lines):
            text_box(line, 1.65 + i * 1.05, 0.75, 22)
    buffer = BytesIO()
    prs.save(buffer)
    content = buffer.getvalue()
    _check_package(content)
    reopened = Presentation(BytesIO(content))
    if (reopened.slide_width, reopened.slide_height) != (Inches(20), Inches(11.25)):
        raise ValueError("PPTX size mismatch")
    actual = tuple(tuple(shape.text for shape in slide.shapes) for slide in reopened.slides)
    if actual != tuple((page.title, *page.lines) for page in expected):
        raise ValueError("PPTX text/slide readback mismatch")
    return PptxCandidate(content, len(expected), record_count)


def display_slides(plan):
    """Readable, grouped fixture pages; not the V2 physical card template."""
    from dd_viewer.backend.services.common.document_display import display_records, record_lines, TITLE
    slides = []
    total = 0
    for record in display_records(plan):
        context = tuple(record.context[i:i + CHARS_PER_LINE]
                        for i in range(0, len(record.context), CHARS_PER_LINE))
        # A long title/source must not silently overflow or lose its identity.
        if len(record.name) > CHARS_PER_LINE or len(context) >= LINES_PER_SLIDE:
            raise ValueError("display fixture title/context limit")
        body = tuple(chunk for line in record_lines(record)
                     for chunk in (line[i:i + CHARS_PER_LINE]
                                   for i in range(0, len(line), CHARS_PER_LINE)))
        budget = LINES_PER_SLIDE - len(context)
        count = max(1, (len(body) + budget - 1) // budget)
        for page in range(count):
            title = f"{record.number}. {record.name} | {page + 1}/{count}"
            lines = (*context, *body[page * budget:(page + 1) * budget])
            total += len(title) + sum(map(len, lines))
            if len(slides) >= MAX_SLIDES or total > MAX_TEXT:
                raise ValueError("display fixture slide limit")
            slides.append(SlideText(title, lines))
    return (SlideText(TITLE, ("합성 표시 검토 · 실제 제품 검증 아님",)), *slides)


def render_display_pptx(plan):
    from dd_viewer.backend.services.common.document_display import display_counts
    slides = display_slides(plan)
    records, _ = display_counts(plan)
    return _render_slides(slides, records)
