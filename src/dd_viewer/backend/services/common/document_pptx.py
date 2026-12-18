"""I10 grouped PPTX card candidate; no path, approval, or product authority."""
from dataclasses import dataclass
from io import BytesIO
import json
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from dd_viewer.backend.services.common.document_template import (
    DocumentFormat, RenderPlanCandidate, plan_document,
)

# Conservative visual fixture budgets; not a font measurement or final template.
WIDTH_UNITS = 72
TITLE_UNITS = 58
LABEL_UNITS = 30
VALUE_UNITS = 56
LINES_PER_SLIDE = 16
MAX_SLIDES = 512
MAX_TEXT = 160_000


@dataclass(frozen=True, slots=True)
class SlideText:
    title: str
    lines: tuple[str, ...]
    roles: tuple[str, ...]
    positions: tuple[tuple[int, str], ...]


@dataclass(frozen=True, slots=True)
class PptxCandidate:
    content: bytes
    slide_count: int
    record_count: int


def _weight(char):
    # Allow two units for CJK, emoji, and wide Latin glyphs; deliberately
    # overestimate combining/complex scripts. Actual font rendering is a gate.
    return 2 if not char.isascii() or char in "MW@%&#" else 1


def _width(text):
    return sum(map(_weight, text))


def _wrap(text):
    if len(text) > MAX_TEXT:
        raise ValueError("fixture text limit")
    text.encode("utf-8", errors="strict")
    if any(ord(c) < 32 or ord(c) in (0xFFFE, 0xFFFF) for c in text):
        raise ValueError("unsupported XML character")
    result, start, width = [], 0, 0
    for i, char in enumerate(text):
        weight = _weight(char)
        if width + weight > WIDTH_UNITS:
            result.append(text[start:i])
            start, width = i, 0
        width += weight
    result.append(text[start:])
    return tuple(result)


def _literal(value):
    # JSON scalar only: preserve exact type, precision, whitespace, and literal
    # empty strings. Escape bidi/control formatting as visible JSON escapes.
    text = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return "".join(
        "\\u%04x" % ord(c)
        if 0x7F <= ord(c) <= 0x9F or ord(c) in (
            0x061C, 0x200E, 0x200F, *range(0x2028, 0x202F),
            *range(0x2066, 0x206A), 0xFEFF,
        ) else c for c in text
    )


def _pack(prefix, suffix, context, entries):
    """Pack whole cards when possible; repeat group and label for long values.

    Each entry is (group, label, value). No reordering, synthetic fields, or
    splitting a heading from its first value. Repeated labels are presentation
    context, not additional selected occurrences.
    """
    context = tuple(chunk for text in context for chunk in _wrap(text))
    if len(context) > 8:
        raise ValueError("fixture header/context limit")
    capacity = LINES_PER_SLIDE - len(context)
    pages, lines, roles, positions = [], [], [], []
    previous = None
    total = used = 0

    def place(text, role, column):
        nonlocal total
        total += len(text)
        if total > MAX_TEXT:
            raise ValueError("fixture text limit")
        lines.append(text)
        roles.append(role)
        positions.append((used, column))

    def add(texts, role):
        nonlocal used
        for text in texts:
            place(text, role, "full")
            used += 1

    def pair(label, value):
        nonlocal used
        place(label, "label", "left")
        place(value, "value", "right")
        used += 1

    def flush():
        nonlocal previous, used
        if len(pages) >= MAX_SLIDES:
            raise ValueError("fixture slide limit")
        pages.append((tuple(lines), tuple(roles), tuple(positions)))
        lines.clear()
        roles.clear()
        positions.clear()
        previous = None
        used = 0

    for group, label, value in entries:
        heading = _wrap("[" + group + "]")
        label_lines = _wrap(label)
        value_lines = _wrap(value)
        # A short field uses two separate text boxes on one physical row.
        # Longer labels/values retain the full-width continuation path.
        if _width(label) <= LABEL_UNITS and _width(value) <= VALUE_UNITS:
            if len(heading) + 1 > capacity:
                raise ValueError("fixture card heading limit")
            needed = (len(heading) if previous != group else 0) + 1
            if used and used + needed > capacity:
                flush()
            if previous != group:
                add(heading, "group")
                previous = group
            pair(label, value)
            continue
        overhead = len(heading) + len(label_lines)
        if overhead + 1 > capacity:
            raise ValueError("fixture card heading limit")
        needed = (len(heading) if previous != group else 0) + len(label_lines)
        if used and (needed + 1 > capacity - used or (
            overhead + len(value_lines) <= capacity
            and needed + len(value_lines) > capacity - used
        )):
            flush()
        offset = 0
        while offset < len(value_lines):
            if previous != group:
                add(heading, "group")
                previous = group
            if offset == 0:
                add(label_lines[:1], "label")
                add(label_lines[1:], "label_more")
            else:
                add(label_lines, "repeat_label")
            available = capacity - used
            if available <= 0:
                raise ValueError("fixture card layout overflow")
            end = min(offset + available, len(value_lines))
            add(value_lines[offset:end], "value")
            offset = end
            if offset < len(value_lines):
                flush()
    if lines or not pages:
        flush()
    result = []
    for index, (body, body_roles, body_positions) in enumerate(pages, 1):
        title = f"{prefix} | {index}/{len(pages)}{suffix}"
        slots = (*( (i, "full") for i in range(len(context))),
                 *((i + len(context), col) for i, col in body_positions))
        if _width(title) > TITLE_UNITS or any(i >= LINES_PER_SLIDE for i, _ in slots):
            raise ValueError("fixture slide title/layout limit")
        result.append(SlideText(title, (*context, *body),
                                (*("context" for _ in context), *body_roles), slots))
    return result


def _extend(slides, pages):
    slides.extend(pages)
    if len(slides) > MAX_SLIDES or sum(len(p.title) + sum(map(len, p.lines)) for p in slides) > MAX_TEXT:
        raise ValueError("fixture slide/text limit")


def slide_text(plan):
    """Plan technical cards with readable field headers and exact scalar values."""
    if not isinstance(plan, RenderPlanCandidate) or plan.template.format is not DocumentFormat.PPTX:
        raise ValueError("PPTX plan required")
    spec = plan.template
    expected = plan_document(plan.dataset, template_id=spec.template_id,
        version=spec.version, document_type=spec.document_type, format=spec.format)
    if plan != expected:
        raise ValueError("render plan mismatch")
    data = plan.dataset
    slides = []
    info = (
        ("Template", spec.template_id), ("Template version", spec.version),
        ("Dataset schema", data.schema_version), ("Scope", data.scope),
        ("Index revision", data.index_revision), ("Language", data.language),
        ("Records", len(data.rows)), ("Selected fields", len(data.selected_fields)),
        ("Unverified records", plan.unverified_rows),
    )
    _extend(slides, _pack("Document export", "", (),
        (("Document metadata", key, _literal(value)) for key, value in info)))
    for index, row in enumerate(data.rows, 1):
        rev = row.revision
        context = (
            f"Source revision: {_literal(rev.source_revision)} | Record revision: {_literal(rev.record_revision)}",
            f"Workspace revision: {_literal(rev.workspace_revision)}",
        )
        entries = (
            ("Selected fields",
             f"{_literal(cell.spec.key)} | {cell.spec.form.value} | Unit: {_literal(cell.spec.unit)} | {cell.status.value}",
             _literal(cell.value)) for cell in row.fields
        )
        _extend(slides, _pack(f"Record {index}", f" | {row.verification.value}", context, entries))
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
    from pptx.enum.text import MSO_ANCHOR

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(20), Inches(11.25)
    palette = {
        "title": ((29, 48, 70), (255, 255, 255), 30),
        "context": ((229, 237, 245), (36, 58, 80), 19),
        "group": ((47, 76, 103), (255, 255, 255), 21),
        "label": ((220, 231, 240), (29, 48, 70), 21),
        "label_more": ((220, 231, 240), (29, 48, 70), 21),
        "repeat_label": ((234, 239, 244), (29, 48, 70), 21),
        "value": ((248, 250, 252), (31, 41, 55), 22),
    }
    geometry = []
    for page in expected:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor(241, 245, 249)
        placements = []

        def text_box(text, role, top, height, column="full"):
            if column == "left":
                left, width = 0.95, 6.0
            elif column == "right":
                left, width = 7.07, 11.98
            else:
                left, width = (0.65, 18.7) if role in ("title", "context", "group") else (0.95, 18.1)
            box = tuple(Inches(v) for v in (left, top, width, height))
            if box[0] + box[2] > prs.slide_width or box[1] + box[3] > prs.slide_height:
                raise ValueError("PPTX geometry overflow")
            shape = slide.shapes.add_textbox(*box)
            shape.name = "I10:" + role
            background, foreground, size = palette[role]
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor(*background)
            shape.line.fill.background()
            frame = shape.text_frame
            frame.word_wrap = False
            frame.vertical_anchor = MSO_ANCHOR.MIDDLE
            frame.margin_left = frame.margin_right = Pt(12)
            frame.margin_top = frame.margin_bottom = Pt(0)
            run = frame.paragraphs[0].add_run()
            run.text = text
            run.font.size = Pt(size)
            run.font.bold = role in ("title", "group", "label")
            run.font.color.rgb = RGBColor(*foreground)
            placements.append((shape.name, text, *box))

        text_box(page.title, "title", 0.4, 0.78)
        for line, role, (i, column) in zip(page.lines, page.roles, page.positions, strict=True):
            text_box(line, role, 1.4 + i * 0.565, 0.54, column)
        # Boxes sharing a row must be horizontally disjoint, not merely
        # ordered vertically. Check every rectangle before saving.
        for n, (_, _, x, y, w, h) in enumerate(placements):
            for _, _, x2, y2, w2, h2 in placements[n + 1:]:
                if x < x2+w2 and x2 < x+w and y < y2+h2 and y2 < y+h:
                    raise ValueError("PPTX geometry overlap")
        geometry.append(tuple(placements))
    buffer = BytesIO()
    prs.save(buffer)
    content = buffer.getvalue()
    _check_package(content)
    reopened = Presentation(BytesIO(content))
    if (reopened.slide_width, reopened.slide_height) != (Inches(20), Inches(11.25)):
        raise ValueError("PPTX size mismatch")
    actual = tuple(tuple((s.name, s.text, s.left, s.top, s.width, s.height)
                         for s in slide.shapes) for slide in reopened.slides)
    if actual != tuple(geometry):
        raise ValueError("PPTX text/geometry readback mismatch")
    return PptxCandidate(content, len(expected), record_count)


def display_slides(plan):
    """Readable group cards from existing display records; no V2 domain template."""
    from dd_viewer.backend.services.common.document_display import display_records, TITLE
    slides = []
    for record in display_records(plan):
        prefix = f"{record.number}. {record.name}"
        context = [TITLE + " · 실제 제품 검증 아님", record.context]
        if _width(prefix) > TITLE_UNITS - 12:
            prefix = f"{record.number}. 레코드"
            context.insert(0, "이름: " + record.name)
        entries = ((cell.group, cell.label, cell.text) for cell in record.cells)
        _extend(slides, _pack(prefix, "", context, entries))
    return tuple(slides)


def render_display_pptx(plan):
    from dd_viewer.backend.services.common.document_display import display_counts
    slides = display_slides(plan)
    records, _ = display_counts(plan)
    return _render_slides(slides, records)
