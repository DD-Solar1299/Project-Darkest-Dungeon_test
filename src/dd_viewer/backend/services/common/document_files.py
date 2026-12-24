"""Document Export: one Document -> PPTX, XLSX, DOCX or TXT bytes, and a new file on disk.

Every format holds the same text. Files carry no macros, links or formulas. An existing file is
never replaced, and game, mod, Save and program folders are refused.
"""
from datetime import datetime
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
import re

from dd_viewer.backend.services.common.document_docx import _check_package as _check_docx
from dd_viewer.backend.services.common.document_slides import (COLUMN_LINES, FONT, HEAD, SOFT, cards, clean, column_widths, fit as _fit, line as _line, paged,
    render_pptx, width as _width)
from dd_viewer.backend.settings.new_file import refused_folder, write_new
from dd_viewer.backend.settings.workspace_export import FOLDER
from dd_viewer.shared.models.document_export import Document, DocumentFormat, pictures

LIBRARY = {DocumentFormat.PPTX: "pptx", DocumentFormat.XLSX: "openpyxl", DocumentFormat.DOCX: "docx"}
MAX_CELL = 32000                    # Excel allows 32,767 characters
_NUMBER = re.compile(r"-?(0|[1-9]\d{0,14})(\.\d{1,10})?")


def available(fmt):
    return fmt not in LIBRARY or find_spec(LIBRARY[fmt]) is not None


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
    from docx.enum.section import WD_ORIENT
    from docx.oxml import OxmlElement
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

    page = doc.sections[0]
    if any(len(s.grid[0] if s.grid else s.columns) > 7 for e in document.entries for s in e.sections):
        page.orientation, page.page_width, page.page_height = WD_ORIENT.LANDSCAPE, page.page_height, page.page_width
    page.left_margin = page.right_margin = page.top_margin = page.bottom_margin = Inches(0.8)
    room = (page.page_width - page.left_margin - page.right_margin) / Inches(1)

    def shade(cell, colour):
        mark = OxmlElement("w:shd")
        for name, value in (("val", "clear"), ("color", "auto"), ("fill", "%02X%02X%02X" % colour)):
            mark.set(qn("w:" + name), value)
        cell._tc.get_or_add_tcPr().append(mark)

    def table_of(s):
        columns, rows = s.grid or (s.columns, s.rows)
        lines = ([columns] if columns else []) + list(rows)
        if not lines:
            return
        plain = not columns and not any(row[0] for row in rows)         # a list of names has no labels
        lines = [row[1:] for row in lines] if plain else lines
        pad = 0.55 if any(s.icons) else 0
        pad += 0.35 * (max((len(pictures(i)) for i in s.icons), default=1) - 1) if pad else 0
        widths = column_widths([[clean(v) for v in row] for row in lines], room - pad, 9) if columns else [room] if plain else [room * 0.28, room * 0.72]
        widths[0] += pad if columns else 0
        table = doc.add_table(rows=len(lines), cols=len(widths))
        table.style, table.autofit = "Table Grid", False
        for column, width in zip(table.columns, widths):
            column.width = Inches(width)
        cells = iter(table._cells)                      # row.cells is rebuilt on every call
        for n, row in enumerate(lines):
            for c, value in enumerate(row):
                cell = next(cells)
                cell.width = Inches(widths[c])
                paragraph, head = cell.paragraphs[0], bool(columns) and n == 0
                icon = s.icons[n - bool(columns)] if c == 0 and s.icons and not head else None
                for picture in pictures(icon):
                    paragraph.add_run().add_picture(BytesIO(picture), *map(Inches, _fit(picture, 0.3, 0.45)))
                    paragraph.add_run(" ")
                run = paragraph.add_run(clean(value))
                run.font.size, run.bold = Pt(9), head or (c == 0 and len(row) > 1)
                if head:
                    run.font.color.rgb = RGBColor(255, 255, 255)
                    shade(cell, HEAD)
        if columns:
            again = OxmlElement("w:tblHeader")          # the heading row comes back on the next page
            table.rows[0]._tr.get_or_add_trPr().append(again)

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
            table_of(s)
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
    details = [(n, e.name, s.title, a, b) for n, e in enumerate(document.entries, 1) for s in e.sections if not s.columns and not s.grid for a, b in s.rows]
    if details:
        sheet(w["details"], (w["number"], w["name"], w["section"], w["item"], w["value"]), details, (8, 32, 24, 28, 70))
    tables = {}                                     # the same table of every entry on one sheet, so it can be sorted and filtered
    for n, entry in enumerate(document.entries, 1):
        for s in entry.sections:
            if s.grid:
                columns, rows = tables.setdefault(s.title, ({}, []))
                columns.update(dict.fromkeys(s.grid[0]))
                rows += [(n, entry.name, dict(zip(s.grid[0], row))) for row in s.grid[1]]
    for title, (columns, rows) in tables.items():
        lines = [(n, name, *(row.get(c, "") for c in columns)) for n, name, row in rows]
        sheet(title, (w["number"], w["name"], *columns), lines,
            [8, 26, *(min(60, max(12, 2 + max(_width(row[c]) for row in lines))) for c in range(2, 2 + len(columns)))])
    for entry in document.entries:
        for s in entry.sections:
            if s.columns:
                sheet(s.title or entry.name, s.columns, s.rows, [36] + [22] * (len(s.columns) - 1))
    sheet(w["about"], (w["about"],), [(document.title,), *((note,) for note in document.notes)], (100,))
    buffer = BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def render(document, fmt, words):
    if not isinstance(document, Document):
        raise TypeError("document required")
    fmt = DocumentFormat(fmt)
    if fmt is DocumentFormat.TXT:
        return render_txt(document)
    if fmt is DocumentFormat.DOCX:
        return render_docx(document)
    return render_xlsx(document, words) if fmt is DocumentFormat.XLSX else render_pptx(document, words["continued"], words["overview"], words["name"])


class DocumentFileService:
    """Writes the finished document. ``forbidden`` folders are never written to."""

    def __init__(self, app_root, forbidden=(), downloads=None):
        self.root = Path(app_root) / FOLDER if app_root is not None else None
        self.downloads = Path(downloads) if downloads else None
        self.forbidden = tuple(forbidden)

    @staticmethod
    def available(fmt):
        return available(DocumentFormat(fmt))

    def default_folder(self, sources=()):
        """The Downloads folder; the program's own exports folder when there is none or it may not be written to."""
        usable = self.downloads is not None and self.downloads.is_dir() and not refused_folder(self.downloads, guard=self.forbidden, sources=sources)
        return self.downloads if usable else self.root

    def save(self, document, fmt, words, *, folder=None, forbidden=(), clock=datetime.now):
        """{"path", "refused"}: a new file; nothing is left behind when it fails. ``forbidden``: registered sources."""
        fmt = DocumentFormat(fmt)
        if not available(fmt):
            return {"path": None, "refused": "no_library"}
        target = Path(folder) if folder else self.default_folder(forbidden)
        if target is None:
            return {"path": None, "refused": "no_folder"}
        reason = refused_folder(target, guard=self.forbidden, sources=forbidden)      # beside a registered folder is fine
        if reason or (folder and not target.is_dir()):
            return {"path": None, "refused": reason or "no_folder"}
        content = render(document, fmt, words)
        path = write_new(target, _line(document.title), f".{fmt.value}", content, clock=clock)
        return {"path": str(path), "refused": None}
