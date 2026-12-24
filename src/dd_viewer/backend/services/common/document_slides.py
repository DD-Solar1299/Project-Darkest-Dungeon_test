"""Document Export: one Document -> PPTX.

Entries with a page template (or real tables) use the whole slide: sections flow into two columns, wide
tables take the full width, and what does not fit goes on on the next slide. Other entries are cards,
packed below and beside each other. Nothing is cut: a long table or text continues.
"""
from dataclasses import replace
from io import BytesIO
import re

from dd_viewer.backend.services.common.document_pptx import _check_package, _weight, _width as width

FONT = "맑은 고딕"
INK, SOFT, HEAD, PAPER, WHITE = (31, 41, 55), (100, 110, 125), (47, 76, 103), (244, 247, 250), (255, 255, 255)
_CONTROL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
COLUMN_UNITS, COLUMN_LINES = 74, 27             # one card column: narrow characters across, lines down
LEFT, TOP, BOTTOM, FULL, GAP = 0.4, 1.2, 6.95, 12.53, 0.25      # inches
HALF = (FULL - GAP) / 2
SIZE, LINE = 11, 0.205                          # points of body text, inches of one line
HEADING, NOTE, PADDING, ICON = 0.36, 0.26, 0.09, 0.36
CONTENTS_ROWS, CONTENTS_COLUMNS, CONTENTS_FROM = 24, 3, 4        # fewer entries need no list


def clean(text):
    """Text every format can hold: no control characters, "\\n" written in game files becomes a line break."""
    return _CONTROL.sub("", str(text).replace("\r\n", "\n").replace("\r", "\n").replace("\\n", "\n"))


def line(text):
    return " ".join(clean(text).split())


def paged(entry):
    """[(page, entry with only that page), ...] for a page template, else None. Picture and text stand on the first page."""
    numbers = sorted({s.page for s in entry.sections if s.page})
    if not numbers:
        return None
    first = numbers[0]
    return [(n, replace(entry, sections=tuple(s for s in entry.sections if (s.page or numbers[-1]) == n),
        **({} if n == first else {"meta": "", "description": "", "image": None}))) for n in numbers]


def fit(png, across, down):
    """Size in inches of a PNG scaled into a box."""
    w, h = int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")
    scale = min(across / max(1, w), down / max(1, h))
    return w * scale, h * scale


def _wrapped(text, units):
    """Lines this text needs, counting wide characters as two units."""
    return sum(max(1, -(-width(part) // units)) for part in text.split("\n"))


def _split(text, units, lines):
    """Pieces of a long text that each fit in ``lines`` lines."""
    if _wrapped(text, units) <= lines:
        return [text]
    out, piece, full, used = [], [], 0, 0           # finished lines, units of the open line
    for char in text:
        weight = _weight(char)
        if char == "\n" or used + weight > units:
            full, used = full + 1, 0
            if full >= lines:
                out.append("".join(piece))
                piece, full = [], 0
                if char == "\n":
                    continue                # the break is where the text was split
        piece.append(char)
        used += 0 if char == "\n" else weight
    return out + ["".join(piece)]


def _units(inches, size=SIZE):
    """Narrow characters that surely fit across a table cell."""
    return max(2, int((inches - 0.16) * 72 / (size * 0.53)))


def _natural(rows, size):
    """Inches each column would like, from its longest line."""
    return [max(max(map(width, row[c].split("\n"))) for row in rows) * size * 0.53 / 72 + 0.2 for c in range(len(rows[0]))]


def column_widths(rows, room, size=SIZE):
    """Column widths in inches that fill ``room``: short columns keep their width, long ones share the rest."""
    want = _natural(rows, size)
    if sum(want) <= room:
        return [w * room / sum(want) for w in want]
    fixed, free = 0.0, set(range(len(want)))
    while True:                                     # a column that needs less than an equal share gets what it needs
        share = (room - fixed) / len(free)
        small = {c for c in free if want[c] <= share}
        if not small or small == free:
            break
        fixed += sum(want[c] for c in small)
        free -= small
    share = (room - fixed) / len(free)
    return [share if c in free else w for c, w in enumerate(want)]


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
            lines.append(("head", "", line(s.title)))
        lines += [("row", line(a), line(b)) for a, b in s.rows]
        if s.note:
            lines.append(("meta", "", line(s.note)))
    pages, page = [], []
    left = COLUMN_LINES - (7 if entry.image else 0)         # the picture stands above the first card's text
    for n, (role, name, text) in enumerate(lines):
        for piece in _split(text, COLUMN_UNITS - width(name) % COLUMN_UNITS if name else COLUMN_UNITS, COLUMN_LINES - 4):
            need = _card_lines(name, piece)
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


def _card_lines(name, text):
    return _wrapped(f"{name}  {text}" if name else text, COLUMN_UNITS)


class _Deck:
    """The presentation and the free height of the open slide's two columns."""

    def __init__(self, document, continued):
        from pptx import Presentation
        self.deck, self.title, self.continued = Presentation(), line(document.title), continued
        self.deck.slide_width, self.deck.slide_height = self.inches(13.333), self.inches(7.5)
        self.page, self.heading, self.y = None, "", [BOTTOM, BOTTOM]

    @staticmethod
    def inches(value):
        return int(value * 914400)

    # -- drawing ---------------------------------------------------------
    def run(self, paragraph, text, size, color=INK, bold=False):
        from pptx.dml.color import RGBColor
        from pptx.oxml.ns import qn
        from pptx.util import Pt
        r = paragraph.add_run()
        r.text = text.replace("\n", "\v")                   # a line break inside the paragraph
        r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(size), bold, FONT, RGBColor(*color)
        r._r.get_or_add_rPr().append(r._r.makeelement(qn("a:ea"), {"typeface": FONT}))

    def box(self, left, top, across, down, fill=None, middle=False):
        from pptx.dml.color import RGBColor
        from pptx.enum.text import MSO_ANCHOR
        shape = self.page.shapes.add_textbox(*map(self.inches, (left, top, across, down)))
        if fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor(*fill)
        shape.text_frame.word_wrap = True
        if middle:
            shape.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        return shape.text_frame

    def picture(self, png, left, top, size):
        self.page.shapes.add_picture(BytesIO(png), *map(self.inches, (left, top, *size)))

    def slide(self):
        self.page = self.deck.slides.add_slide(self.deck.slide_layouts[6])
        self.run(self.box(LEFT, 0.1, 11, 0.35).paragraphs[0], self.title, 10, SOFT)
        self.run(self.box(12.1, 7.05, 0.9, 0.35).paragraphs[0], str(self.number()), 10, SOFT)

    def number(self):
        return len(self.deck.slides)

    # -- whole-slide entries ---------------------------------------------
    def open(self, heading):
        """A slide with a title bar; both columns are free."""
        self.heading = heading
        self.slide()
        self.run(self.box(LEFT, 0.5, FULL, 0.55, HEAD, middle=True).paragraphs[0], heading, 20, WHITE, True)
        self.y = [TOP, TOP]

    def more(self):
        end = f" ({self.continued})"
        self.open(self.heading if self.heading.endswith(end) else self.heading + end)

    def room(self, wide):
        return BOTTOM - (max(self.y) if wide else min(self.y))

    def place(self, down, wide=False):
        """(left, top) of a block of this height, on a new slide when it does not fit."""
        if down > self.room(wide) + 1e-6:
            self.more()
        if wide:
            top = max(self.y)
            self.y = [top + down] * 2
            return LEFT, top
        side = 0 if self.y[0] <= self.y[1] else 1
        top = self.y[side]
        self.y[side] += down
        return LEFT + side * (HALF + GAP), top

    def paragraph(self, text, color=INK):
        for piece in _split(clean(text), _units(HALF), 24):
            down = _wrapped(piece, _units(HALF)) * LINE + 0.15
            left, top = self.place(down)
            self.run(self.box(left, top, HALF, down).paragraphs[0], piece, SIZE, color)

    def section(self, s):
        """A heading, the rows as a table and the note; a long table goes on in the next column or slide."""
        from pptx.util import Pt
        columns, rows = s.grid or (s.columns, s.rows)
        columns, rows = [line(c) for c in columns], [[clean(v) for v in row] for row in rows]
        listed = not columns and not any(row[0] for row in rows)                # a list of names has no labels
        rows = [row[1:] for row in rows] if listed else rows
        icons = list(s.icons) if s.icons and len(s.icons) == len(rows) else [None] * len(rows)
        pad = ICON if any(icons) else 0
        everything = [columns, *rows] if columns else rows
        if not rows:
            wide, widths = False, [HALF]
        else:
            want = _natural(everything, SIZE)
            wide = sum(want) + pad > HALF if columns else not listed and sum(1 for row in rows if width(row[1]) > 110) * 2 > len(rows)
            across = FULL if wide else HALF
            if columns:
                widths = column_widths(everything, across - pad)
                widths[0] += pad
            else:
                name = min(max(want[0], across * 0.2), across * 0.4)
                widths = [across] if listed else [name, across - name]
        units = [_units(w - (pad if c == 0 else 0)) for c, w in enumerate(widths)]
        body = []                                   # (cells, picture, inches); a row taller than a third of a slide is split
        for row, icon in zip(rows, icons):
            pieces = [_split(value, n, 9) for value, n in zip(row, units)]
            for i in range(max(map(len, pieces))):
                cells = [p[i] if i < len(p) else "" for p in pieces]
                body.append((cells, None if i else icon, max(ICON if icon and not i else 0,
                    max(_wrapped(v, n) for v, n in zip(cells, units)) * LINE + PADDING)))
        first = max(_wrapped(c, n) for c, n in zip(columns, units)) * LINE + PADDING if columns else 0
        title, note = line(s.title), line(s.note)
        notes = _wrapped(note, _units(FULL if wide else HALF, 10)) * NOTE if note else 0
        start, again = 0, False
        while start < len(body) or not again:
            fixed = (HEADING if title else 0) + first
            free = self.room(wide) - fixed - GAP / 2
            taken = used = 0
            for *_, down in body[start:]:
                last = notes if start + taken + 1 == len(body) else 0
                if used + down + last > free:
                    break
                taken, used = taken + 1, used + down
            left_over = len(body) - start - taken
            fresh = (max if wide else min)(self.y) <= TOP
            if (left_over and taken < min(3, len(body) - start) or not body and notes > free) and not fresh:
                self.more()
                continue
            if left_over and not taken:             # cannot happen for split rows; keeps the loop finite
                taken, used = 1, body[start][2]
                left_over -= 1
            down = fixed + used + (0 if left_over else notes) + GAP / 2
            left, top = self.place(down, wide)
            if title:
                self.run(self.box(left - 0.08, top, HALF, HEADING).paragraphs[0], title + (f" ({self.continued})" if again else ""), 13, HEAD, True)
                top += HEADING
            part = body[start:start + taken]
            if part:
                lines = [(columns, None, first), *part] if columns else part
                table = self.page.shapes.add_table(len(lines), len(widths), *map(self.inches, (left, top, sum(widths), first + used))).table
                table.first_row = bool(columns)
                for column, across in zip(table.columns, widths):
                    column.width = self.inches(across)
                at = top
                for n, ((cells, icon, tall), row) in enumerate(zip(lines, table.rows)):
                    row.height = self.inches(tall)
                    head = bool(columns) and n == 0
                    for c, (cell, value) in enumerate(zip(row.cells, cells)):
                        cell.margin_left = self.inches(0.08 + (pad if c == 0 else 0))
                        cell.margin_right, cell.margin_top, cell.margin_bottom = self.inches(0.05), Pt(2), Pt(2)
                        self.paint(cell, HEAD if head else WHITE if (n - bool(columns)) % 2 else PAPER)
                        self.run(cell.text_frame.paragraphs[0], value, SIZE, WHITE if head else INK, head or (c == 0 and len(cells) > 1))
                    if icon:
                        side = min(tall, ICON) - 0.05
                        self.picture(icon, left + 0.05, at + (tall - side) / 2, fit(icon, side, side))
                    at += tall
            if note and not left_over:
                self.run(self.box(left - 0.08, top + first + used, FULL if wide else HALF, notes).paragraphs[0], note, 10, SOFT)
            start, again = start + taken, True

    @staticmethod
    def paint(cell, color):
        from pptx.dml.color import RGBColor
        from pptx.enum.text import MSO_ANCHOR
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(*color)

    def whole(self, entry, heading):
        self.open(heading)
        if entry.image:
            size = fit(entry.image, HALF, 2.2)
            if size[0] < 2.6:                       # a portrait: scaled up less, it is a small picture
                size = fit(entry.image, 1.5, 1.5)
            left, top = self.place(size[1] + 0.15)
            self.picture(entry.image, left, top, size)
        for text, color in ((entry.meta, SOFT), (entry.description, INK)):
            if text:
                self.paragraph(text, color)
        for s in entry.sections:
            self.section(s)

    # -- cards -----------------------------------------------------------
    def card(self, entry, cursor):
        """Draw the entry's cards; ``cursor`` is [column, y] of the open card slide. Returns (cursor, first slide number)."""
        first = None
        for n, part in enumerate(cards(entry)):
            image = fit(entry.image, 5.8, 1.15) if n == 0 and entry.image else None
            text = sum(_card_lines(label, words) for _, label, words in part) * LINE + 0.12
            down = 0.4 + text + (image[1] + 0.15 if image else 0)
            if cursor is None or cursor[1] + down > BOTTOM + 0.05 and cursor[1] > 0.6:
                cursor = [1, 0.55] if cursor and cursor[0] == 0 else None
            if cursor is None:
                self.slide()
                cursor = [0, 0.55]
            first = first or self.number()
            left, top = LEFT + cursor[0] * (HALF + GAP), cursor[1]
            name = line(entry.name)
            self.run(self.box(left, top, HALF, 0.4, HEAD, middle=True).paragraphs[0],
                (name if width(name) <= 50 else name[:24] + "…") + (f" ({self.continued})" if n else ""), 14, WHITE, True)
            top += 0.4
            if image:
                self.picture(entry.image, left + 0.1, top + 0.08, image)
                top += image[1] + 0.15
            frame = self.box(left, top, HALF, text, PAPER)
            for i, (role, label, words) in enumerate(part):
                p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
                if role == "head":
                    self.run(p, words, 12, HEAD, True)
                    continue
                if label:
                    self.run(p, label + "  ", SIZE, INK, True)
                self.run(p, words, SIZE, SOFT if role == "meta" else INK)
            cursor[1] += down + 0.15
        return cursor, first


def render_pptx(document, continued, contents=""):
    """``contents`` titles the list of entries that a longer document starts with."""
    deck = _Deck(document, continued)
    deck.page = deck.deck.slides.add_slide(deck.deck.slide_layouts[6])
    deck.run(deck.box(0.9, 2.4, 11.5, 1.2, HEAD, middle=True).paragraphs[0], line(document.title), 32, WHITE, True)
    frame = deck.box(0.9, 3.8, 11.5, 2.5)
    for n, note in enumerate(document.notes):
        deck.run(frame.paragraphs[0] if n == 0 else frame.add_paragraph(), clean(note), 14, SOFT)
    lists, per = [], CONTENTS_ROWS * CONTENTS_COLUMNS
    if len(document.entries) >= CONTENTS_FROM:
        for _ in range(0, len(document.entries), per):
            deck.open(contents or line(document.title))
            lists.append(deck.page)
    starts, cursor = [], None
    for entry in document.entries:
        pages = paged(entry)
        if pages is None and not any(s.columns for s in entry.sections):
            cursor, first = deck.card(entry, cursor)
            starts.append(first)
            continue
        cursor = None
        starts.append(deck.number() + 1)
        for n, part in pages or [(0, entry)]:
            deck.whole(part, line(entry.name) + (f"  {n}/{pages[-1][0]}" if pages and len(pages) > 1 else ""))
    for i, page in enumerate(lists):                # the page numbers are known only now
        deck.page = page
        for c in range(CONTENTS_COLUMNS):
            at = i * per + c * CONTENTS_ROWS
            names = [(line(e.name), number) for e, number in zip(document.entries[at:at + CONTENTS_ROWS], starts[at:at + CONTENTS_ROWS])]
            if not names:
                break
            across = FULL / CONTENTS_COLUMNS
            frame = deck.box(LEFT + c * across, TOP, across - 0.15, BOTTOM - TOP)
            for k, (name, number) in enumerate(names):
                p = frame.paragraphs[0] if k == 0 else frame.add_paragraph()
                while width(name) > 40:
                    name = name[:-2] + "…"
                deck.run(p, f"{number}   ", SIZE, HEAD, True)
                deck.run(p, name, SIZE)
    buffer = BytesIO()
    deck.deck.save(buffer)
    _check_package(buffer.getvalue())
    return buffer.getvalue()
