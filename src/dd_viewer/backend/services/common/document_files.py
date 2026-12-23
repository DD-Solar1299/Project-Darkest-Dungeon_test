"""Document Export: one Document -> PPTX, XLSX, DOCX or TXT bytes, and a new file on disk.

Every format holds the same text. Files carry no macros, links or formulas. An existing file is
never replaced, and game, mod, Save and program folders are refused.
"""
from dataclasses import replace
from datetime import datetime
from importlib.util import find_spec
from io import BytesIO
import os
from pathlib import Path
import re
from uuid import uuid4

from dd_viewer.backend.services.common.document_docx import _check_package as _check_docx
from dd_viewer.backend.services.common.document_pptx import _check_package as _check_pptx, _width
from dd_viewer.backend.settings.workspace_export import FOLDER, refuse_reason
from dd_viewer.shared.models.document_export import Document, DocumentFormat

LIBRARY = {DocumentFormat.PPTX: "pptx", DocumentFormat.XLSX: "openpyxl", DocumentFormat.DOCX: "docx"}
FONT = "맑은 고딕"
MAX_CELL = 32000                    # Excel allows 32,767 characters
INK, SOFT, HEAD, PAPER = (31, 41, 55), (100, 110, 125), (47, 76, 103), (248, 250, 252)
_CONTROL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
_NUMBER = re.compile(r"-?(0|[1-9]\d{0,14})(\.\d{1,10})?")


def clean(text):
    """Text every format can hold: no control characters, "\\n" written in game files becomes a line break."""
    return _CONTROL.sub("", str(text).replace("\r\n", "\n").replace("\r", "\n").replace("\\n", "\n"))


def _line(text):
    return " ".join(clean(text).split())


def available(fmt):
    return fmt not in LIBRARY or find_spec(LIBRARY[fmt]) is not None


def paged(entry):
    """[(page, entry with only that page), ...] for a page template, else None. Picture and text stand on the first page."""
    numbers = sorted({s.page for s in entry.sections if s.page})
    if not numbers:
        return None
    first = numbers[0]
    return [(n, replace(entry, sections=tuple(s for s in entry.sections if (s.page or numbers[-1]) == n),
        **({} if n == first else {"meta": "", "description": "", "image": None}))) for n in numbers]


# -- TXT -------------------------------------------------------------------
def render_txt(document):
    out = [_line(document.title), "=" * 60, *map(_line, document.notes)]
    for n, entry in enumerate(document.entries, 1):
        out += ["", "", f"{n}. {_line(entry.name)}", "-" * 60]
        out += [clean(t) for t in (entry.meta, entry.description) if t]
        for s in entry.sections:
            out.append("")
            if s.title:
                out.append(f"[{_line(s.title)}]")
            if s.columns:
                out.append(" | ".join(map(_line, s.columns)))
                out += [" | ".join(map(_line, row)) for row in s.rows]
            else:
                out += [f"- {_line(a)}: {_line(b)}" if a else f"- {_line(b)}" for a, b in s.rows]
            if s.note:
                out.append(f"({_line(s.note)})")
    return ("\n".join(out) + "\n").replace("\n", "\r\n").encode("utf-8")


# -- DOCX ------------------------------------------------------------------
def render_docx(document):
    from docx import Document as Word
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor
    doc = Word()
    for name in ("Normal", "Title", "Heading 1", "Heading 2"):
        style = doc.styles[name]
        style.font.name = FONT
        fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
        for attribute in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            fonts.attrib.pop(qn(attribute), None)       # a theme font would win over the name
        fonts.set(qn("w:eastAsia"), FONT)
    doc.styles["Normal"].font.size = Pt(10)

    def small(text):
        run = doc.add_paragraph().add_run(clean(text))
        run.font.size, run.font.color.rgb = Pt(9), RGBColor(*SOFT)

    doc.add_heading(_line(document.title), 0)
    for note in document.notes:
        small(note)
    for number, entry in enumerate(document.entries):
        pages = paged(entry)
        head = doc.add_heading(_line(entry.name), 1)
        head.paragraph_format.page_break_before = bool(pages and number)
        on = min((s.page for s in entry.sections if s.page), default=0)
        if entry.meta:
            small(entry.meta)
        if entry.image:
            width, height = _fit(entry.image, 1.4, 1.4)
            doc.add_picture(BytesIO(entry.image), Inches(width), Inches(height))
        if entry.description:
            doc.add_paragraph(clean(entry.description))
        for s in entry.sections if pages is None else [s for _, part in pages for s in part.sections]:
            if s.title:
                head = doc.add_heading(_line(s.title), 2)
                if s.page > on:
                    head.paragraph_format.page_break_before, on = True, s.page
            rows = ([s.columns] if s.columns else []) + list(s.rows)
            if rows:
                table = doc.add_table(rows=len(rows), cols=len(rows[0]))
                table.style = "Table Grid"
                cells = iter(table._cells)              # row.cells is rebuilt on every call
                for n, row in enumerate(rows):
                    for value in row:
                        run = next(cells).paragraphs[0].add_run(clean(value))
                        run.font.size, run.bold = Pt(9), bool(s.columns) and n == 0
            if s.note:
                small(s.note)
    buffer = BytesIO()
    doc.save(buffer)
    _check_docx(buffer.getvalue())
    return buffer.getvalue()


# -- XLSX ------------------------------------------------------------------
def render_xlsx(document, words):
    """``words`` names the sheets and columns: overview, details, number, name, info, description, section, item, value."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    book, used = Workbook(), set()

    def sheet(title, columns, rows, widths):
        name = base = re.sub(r"[\[\]:*?/\\']", " ", _line(title)).strip()[:28] or "Sheet"
        n = 2
        while name.casefold() in used:
            name, n = f"{base[:25]} {n}", n + 1
        used.add(name.casefold())
        page = book.create_sheet(name)
        for r, row in enumerate([columns, *rows], 1):
            for c, value in enumerate(row, 1):
                cell = page.cell(r, c)
                if isinstance(value, int) or (r > 1 and _NUMBER.fullmatch(value)):
                    cell.value = value if isinstance(value, int) else float(value) if "." in value else int(value)
                else:
                    cell.value = clean(value)[:MAX_CELL]
                    cell.data_type = "s"                # text such as "=1+1" is never a formula
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        for c, width in enumerate(widths, 1):
            head = page.cell(1, c)
            head.font, head.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="%02X%02X%02X" % HEAD)
            page.column_dimensions[get_column_letter(c)].width = width
        page.freeze_panes = "A2"
        page.auto_filter.ref = f"A1:{get_column_letter(len(columns))}{len(rows) + 1}"

    book.remove(book.active)
    w = words
    overview = [(n, e.name, e.meta, e.description) for n, e in enumerate(document.entries, 1)]
    sheet(w["overview"], (w["number"], w["name"], w["info"], w["description"]), overview, (8, 32, 44, 70))
    details = [(n, e.name, s.title, a, b) for n, e in enumerate(document.entries, 1) for s in e.sections if not s.columns for a, b in s.rows]
    if details:
        sheet(w["details"], (w["number"], w["name"], w["section"], w["item"], w["value"]), details, (8, 32, 24, 28, 70))
    for entry in document.entries:
        for s in entry.sections:
            if s.columns:
                sheet(s.title or entry.name, s.columns, s.rows, [36] + [22] * (len(s.columns) - 1))
    sheet(w["about"], (w["about"],), [(document.title,), *((note,) for note in document.notes)], (100,))
    buffer = BytesIO()
    book.save(buffer)
    return buffer.getvalue()


# -- PPTX ------------------------------------------------------------------
COLUMN_UNITS, COLUMN_LINES, TABLE_ROWS = 74, 27, 12


def _wrapped(text, units):
    """Lines this text needs, counting wide characters as two units."""
    return sum(max(1, -(-_width(part) // units)) for part in text.split("\n"))


def _split(text, units, lines):
    """Pieces of a long text that each fit in ``lines`` lines."""
    if _wrapped(text, units) <= lines:
        return [text]
    out, piece = [], ""
    for char in text:
        if _wrapped(piece + char, units) > lines and piece:
            out.append(piece)
            piece = ""
        piece += char
    return out + [piece]


def cards(entry):
    """One entry as cards of at most COLUMN_LINES lines: [[(role, label, text), ...], ...]."""
    lines = []
    if entry.meta:
        lines.append(("meta", "", clean(entry.meta)))
    if entry.description:
        lines.append(("text", "", clean(entry.description)))
    for s in entry.sections:
        if s.columns:
            continue
        if s.title:
            lines.append(("head", "", _line(s.title)))
        lines += [("row", _line(a), _line(b)) for a, b in s.rows]
        if s.note:
            lines.append(("meta", "", _line(s.note)))
    pages, page = [], []
    room = COLUMN_LINES - (7 if entry.image else 0)         # the picture stands above the first card's text
    left = room
    for n, (role, name, text) in enumerate(lines):
        for piece in _split(text, COLUMN_UNITS - _width(name) % COLUMN_UNITS if name else COLUMN_UNITS, COLUMN_LINES - 4):
            need = _wrapped(f"{name}  {piece}" if name else piece, COLUMN_UNITS)
            follow = 1 if role == "head" and n + 1 < len(lines) else 0      # a heading never ends a card alone
            if need + follow > left and page:
                pages.append(page)
                page, left = [], COLUMN_LINES
            page.append((role, name, piece))
            left -= need
            name = ""
    if page or not pages:
        pages.append(page)
    return pages


def _fit(png, width, height):
    """Size in inches of a PNG scaled into a box."""
    w, h = int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")
    scale = min(width / max(1, w), height / max(1, h))
    return w * scale, h * scale


def render_pptx(document, continued):
    """Two cards per slide; a long entry goes on in the next card."""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR
    from pptx.oxml.ns import qn
    from pptx.util import Inches, Pt
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)

    def run(paragraph, text, size, color=INK, bold=False):
        r = paragraph.add_run()
        r.text = text.replace("\n", "\v")                   # a line break inside the paragraph
        r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(size), bold, FONT, RGBColor(*color)
        r._r.get_or_add_rPr().append(r._r.makeelement(qn("a:ea"), {"typeface": FONT}))

    def slide(title=None):
        page = deck.slides.add_slide(deck.slide_layouts[6])
        if title:
            run(box(page, 0.4, 0.15, 12.5, 0.45).paragraphs[0], title, 12, SOFT)
            run(box(page, 11.9, 7.05, 1.0, 0.35).paragraphs[0], str(len(deck.slides)), 10, SOFT)
        return page

    def box(page, left, top, width, height, fill=None):
        shape = page.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
        if fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor(*fill)
        shape.text_frame.word_wrap = True
        return shape.text_frame

    cover = slide()
    frame = box(cover, 0.9, 2.4, 11.5, 1.2, HEAD)
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    run(frame.paragraphs[0], _line(document.title), 32, (255, 255, 255), True)
    frame = box(cover, 0.9, 3.8, 11.5, 2.5)
    for n, note in enumerate(document.notes):
        run(frame.paragraphs[0] if n == 0 else frame.add_paragraph(), clean(note), 14, SOFT)
    page, side = None, 2
    whole = [(n, len(split), part) for entry in document.entries for split in [paged(entry) or [(0, entry)]] for n, part in split]
    before = 0
    for template, count, entry in whole:
        if template or before:
            side = 2                                        # a template page shares its slide with nothing else
        before = template
        tables = bool(entry.sections) and not entry.image and all(s.columns for s in entry.sections)
        parts = [] if tables else cards(entry)              # a table carries its own description
        for n, part in enumerate(parts):
            if side == 2:
                page, side = slide(_line(document.title)), 0
            left = 0.4 + side * 6.35
            side += 1
            frame = box(page, left, 0.7, 6.15, 0.5, HEAD)
            frame.vertical_anchor = MSO_ANCHOR.MIDDLE
            name = _line(entry.name)
            run(frame.paragraphs[0], (name if _width(name) <= 50 else name[:24] + "…") + (f"  {template}/{count}" if template else "") + (f" ({continued})" if n else ""), 16, (255, 255, 255), True)
            top = 1.2
            if n == 0 and entry.image:
                width, height = _fit(entry.image, 5.8, 1.45)
                page.shapes.add_picture(BytesIO(entry.image), Inches(left + 0.15), Inches(1.3), Inches(width), Inches(height))
                top = 2.8
            frame = box(page, left, top, 6.15, 7.0 - top, PAPER)
            for i, (role, label, text) in enumerate(part):
                p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
                if role == "head":
                    run(p, text, 12, HEAD, True)
                    continue
                if label:
                    run(p, label + "  ", 11, INK, True)
                run(p, text, 11, SOFT if role == "meta" else INK)
        for s in entry.sections:
            if not s.columns:
                continue
            side = 2
            for start in range(0, max(1, len(s.rows)), TABLE_ROWS):
                rows = (s.columns, *s.rows[start:start + TABLE_ROWS])
                page = slide(_line(document.title))
                heading = _line(s.title or entry.name) + (f" ({continued})" if start else "")
                run(box(page, 0.4, 0.6, 12.5, 0.5).paragraphs[0], heading, 18, HEAD, True)
                table = page.shapes.add_table(len(rows), len(s.columns), Inches(0.4), Inches(1.5), Inches(12.5), Inches(0.38 * len(rows))).table
                about = " · ".join(_line(t) for t in (entry.meta, entry.description) if t) if tables else ""
                if about:
                    run(box(page, 0.4, 1.05, 12.5, 0.4).paragraphs[0], about, 11, SOFT)
                limit = int(12.5 * 72 / 5.5 / len(s.columns)) - 4
                for r, row in enumerate(rows):
                    for c, value in enumerate(row):
                        text = _line(value)
                        while _width(text) > limit:
                            text = text[:-2] + "…" if text.endswith("…") else text[:-1] + "…"
                        run(table.cell(r, c).text_frame.paragraphs[0], text, 11, (255, 255, 255) if r == 0 else INK, r == 0)
                if s.note and start + TABLE_ROWS >= len(s.rows):
                    run(box(page, 0.4, 6.65, 12.0, 0.4).paragraphs[0], _line(s.note), 10, SOFT)
    buffer = BytesIO()
    deck.save(buffer)
    _check_pptx(buffer.getvalue())
    return buffer.getvalue()


def render(document, fmt, words):
    if not isinstance(document, Document):
        raise TypeError("document required")
    fmt = DocumentFormat(fmt)
    if fmt is DocumentFormat.TXT:
        return render_txt(document)
    if fmt is DocumentFormat.DOCX:
        return render_docx(document)
    return render_xlsx(document, words) if fmt is DocumentFormat.XLSX else render_pptx(document, words["continued"])


class DocumentFileService:
    """Writes the finished document. ``forbidden`` folders are never written to."""

    def __init__(self, app_root, forbidden=()):
        self.root = Path(app_root) / FOLDER if app_root is not None else None
        self.forbidden = tuple(forbidden)

    @staticmethod
    def available(fmt):
        return available(DocumentFormat(fmt))

    def save(self, document, fmt, words, *, folder=None, forbidden=(), clock=datetime.now):
        """{"path", "refused"}: a new file; nothing is left behind when it fails. ``forbidden``: registered sources."""
        fmt = DocumentFormat(fmt)
        if not available(fmt):
            return {"path": None, "refused": "no_library"}
        target = Path(folder) if folder else self.root
        if target is None:
            return {"path": None, "refused": "no_folder"}
        reason = refuse_reason(target.absolute(), self.forbidden)
        real = target.resolve()
        if any(real.is_relative_to(Path(root).resolve()) for root in forbidden):    # beside a registered folder is fine
            reason = "source_or_program_folder"
        if reason or (folder and not target.is_dir()):
            return {"path": None, "refused": reason or "no_folder"}
        content = render(document, fmt, words)
        target.mkdir(parents=True, exist_ok=True)
        stem = re.sub(r'[<>:"/\\|?*]', " ", _line(document.title)).strip(" .")[:60] or "document"
        stem += clock().strftime("_%Y%m%d-%H%M%S")
        path, n = target / f"{stem}.{fmt.value}", 2
        temporary = target / f".tmp-{uuid4().hex}"
        try:
            with open(temporary, "xb") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            while path.exists():
                path, n = target / f"{stem}_{n}.{fmt.value}", n + 1
            os.rename(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
        return {"path": str(path), "refused": None}
