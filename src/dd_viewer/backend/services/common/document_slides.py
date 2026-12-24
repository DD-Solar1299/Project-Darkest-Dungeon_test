"""Document Export: one Document -> PPTX.

The look follows the example deck of 2026-12-24: a dark title band, white panels with a coloured tab, value
tiles, squares for ranks, and one colour per category. Entries with a page template (or real tables) use the
whole slide: the first page has the picture at the side, sections flow into two columns, wide tables take the
full width, and what does not fit goes on on the next slide. Other entries are cards, packed below and beside
each other. Nothing is cut: a long table or text continues.
"""
from dataclasses import replace
from io import BytesIO
import re

from dd_viewer.backend.services.common.document_pptx import _check_package, _weight, _width as width
from dd_viewer.shared.models.document_export import RankText, pictures

FONT = "맑은 고딕"
INK, SOFT, HEAD, PAPER, WHITE = (35, 43, 48), (89, 99, 106), (32, 44, 51), (247, 247, 243), (255, 255, 255)
GROUND, RULE, MUTED, PALE, GOLD = (242, 240, 234), (215, 217, 213), (225, 225, 218), (219, 219, 211), (226, 215, 189)
ENEMY = (154, 74, 65)
BROWN, TEAL, GREEN, PURPLE = (139, 98, 49), (71, 110, 120), (98, 123, 85), (108, 98, 136)
ACCENTS = {"hero": BROWN, "monster": (152, 73, 63), "curio": (135, 99, 51), "dungeon": TEAL, "town": GREEN, "building": GREEN,
    "district": GREEN, "event": GREEN, "": TEAL}          # every other category is the codex
_CONTROL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
COLUMN_UNITS, COLUMN_LINES = 72, 24             # one card column: narrow characters across, lines down
LEFT, TOP, BOTTOM, FULL, GAP = 0.4, 1.42, 6.88, 12.53, 0.2      # inches
SIDE, INSET = 3.1, 0.14                         # the panel beside the first page; room inside a panel
SIZE, LINE = 11, 0.205                          # points of body text, inches of one line
HEADING, NOTE, PADDING, ICON, CODE = 0.4, 0.24, 0.1, 0.4, 0.16
TILE, TILES, CHIP, SQUARE = 0.68, 4, 0.27, 0.21
CARD_UNIT, CARD_TILE = 0.081, 13                # in a card: inches of one narrow character, points of a tile's value
CONTENTS_ROWS, CONTENTS_COLUMNS, CONTENTS_FROM = 22, 3, 4       # fewer entries need no list
TABLE_ROWS, TABLE_UP_TO = 13, 130               # a list with values, for up to so many entries
WORD = re.compile(r"[ -~]+? +|[!-~]+|.", re.S)     # a word with its space, or one wide character
CHANCE = re.compile(r"(?:(.*) )?(\d+(?:\.\d+)?%)")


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
    """Lines this text needs, counting wide characters as two units; a word that does not fit starts a new line."""
    lines = 0
    for part in text.split("\n"):
        lines += 1
        if width(part) <= units:
            continue
        used = 0
        for word in WORD.findall(part):
            size = width(word)
            if used and used + size - word.endswith(" ") > units:
                lines, used = lines + 1, 0
            lines += max(0, -(-size // units) - 1)          # a word longer than a line is broken
            used = used + size if size <= units else size % units
    return lines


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


def _narrow(entry):
    """A picture that is taller than wide (or square) stands beside the text of its card."""
    return bool(entry.image) and fit(entry.image, 10, 1)[0] <= 1.4


def cards(entry):
    """One entry as cards of at most COLUMN_LINES lines: [[(role, label, text), ...], ...]."""
    units = COLUMN_UNITS - 15 * _narrow(entry)
    lines = []
    if entry.meta:
        lines.append(("meta", "", clean(entry.meta)))
    if entry.description:
        lines.append(("text", "", clean(entry.description)))
    for s in entry.sections:
        if s.columns:
            continue
        rows = [(line(a), line(b)) for a, b in s.rows]
        per = tiles_across(rows, units * CARD_UNIT, CARD_TILE) if s.look == "tiles" else 0
        if per:
            rows += [("", "")] * (-len(rows) % per)
            lines += [(f"tile{per}", a, b) for a, b in rows]
        else:
            if s.title:
                lines.append(("head", "", line(s.title)))
            odds = [CHANCE.fullmatch(a) for a, _ in rows]
            if rows and all(odds):                          # "Loot 75.00%" -> the number in a box, then what happens
                lines += [("odds", m[2], ": ".join(x for x in (m[1], b) if x)) for m, (_, b) in zip(odds, rows)]
            else:
                lines += [("row", a, b) for a, b in rows]
        if s.note:
            lines.append(("meta", "", line(s.note)))
    pages, page = [], []
    left = COLUMN_LINES - (6 if entry.image and not _narrow(entry) else 0)      # a wide picture stands above the text
    for n, (role, name, text) in enumerate(lines):
        room = units - 12 if role == "odds" else units - width(name) % units if name and role[:4] != "tile" else units
        for piece in _split(text, room, COLUMN_LINES - 4):
            need = _card_lines(role, name, piece, units)
            follow = 1 if role == "head" and n + 1 < len(lines) else 0      # a heading never ends a card alone
            if need + follow > left and page:
                pages.append(page)
                page, left = [], COLUMN_LINES
            page.append((role, name, piece))
            left -= need
            if role != "odds":
                name = ""
    if page or not pages:
        pages.append(page)
    return pages


TILE_LINES = 3.8


def _card_lines(role, name, text, units):
    if role[:4] == "tile":
        return TILE_LINES / int(role[4:])
    if role == "odds":
        return max(1.5, _wrapped(text, units - 12) + 0.3)
    return _wrapped(f"{name}  {text}" if name else text, units) + 0.4 * (role == "head")


def tiles_across(rows, inches, size=15):
    """How many tiles stand side by side so that every label and value keeps to one line; 0 = these rows are no tiles."""
    if not rows or not all(a for a, _ in rows):
        return 0
    need = max(max(width(a) * 9.5 * 0.56, width(b) * size * 0.6) / 72 for a, b in rows) + 0.32
    return next((n for n in (TILES, 3, 2) if need <= inches / n and (n < TILES or len(rows) != 3)), 0)


class _Deck:
    """The presentation and the free height of the open slide's two columns."""

    def __init__(self, document, continued):
        from pptx import Presentation
        self.deck, self.title, self.continued = Presentation(), line(document.title), continued
        self.deck.slide_width, self.deck.slide_height = self.inches(13.333), self.inches(7.5)
        self.accent = ACCENTS.get(document.category_id, PURPLE)
        self.tint = tuple(round(c + (255 - c) * 0.84) for c in self.accent)
        self.trail = " / ".join(x for x in ("DARKEST DUNGEON", line(document.trail)) if x) if document.trail else self.title
        self.page, self.heading, self.side, self.under, self.origin = None, "", None, "", ""
        self.y = [BOTTOM, BOTTOM]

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

    def box(self, left, top, across, down, fill=None, middle=False, border=None, inset=None, center=False):
        from pptx.dml.color import RGBColor
        from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
        from pptx.util import Pt
        shape = self.page.shapes.add_textbox(*map(self.inches, (left, top, across, down)))
        if fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor(*fill)
        if border:
            shape.line.color.rgb, shape.line.width = RGBColor(*border), Pt(0.75)
        frame = shape.text_frame
        frame.word_wrap = True
        if inset is not None:
            frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = self.inches(inset)
        if middle:
            frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        if center:
            frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        return frame

    def write(self, left, top, across, down, text, size, color=INK, bold=False, **box):
        frame = self.box(left, top, across, down, **box)
        self.run(frame.paragraphs[0], text, size, color, bold)
        return frame

    def picture(self, png, left, top, size):
        self.page.shapes.add_picture(BytesIO(png), *map(self.inches, (left, top, *size)))

    def panel(self, left, top, across, down, title=""):
        """A white panel; its title has a coloured tab."""
        self.box(left, top, across, down, WHITE, border=RULE)
        if title:
            self.box(left, top, 0.06, HEADING, self.accent)
            self.write(left + INSET - 0.05, top, across - INSET, HEADING, title, 12.5, INK, True, middle=True)

    def slide(self, heading=""):
        """A slide with the title band and the footer."""
        from pptx.dml.color import RGBColor
        from pptx.enum.text import PP_ALIGN
        self.page = self.deck.slides.add_slide(self.deck.slide_layouts[6])
        self.page.background.fill.solid()
        self.page.background.fill.fore_color.rgb = RGBColor(*GROUND)
        self.box(0, 0, 13.333, 1.0, HEAD)
        self.box(0, 0, 0.1, 1.0, self.accent)
        self.write(LEFT - 0.1, 0.1, 10.5, 0.3, self.trail, 11, PALE)
        size = 24 if width(heading) <= 70 else 16
        self.write(LEFT - 0.1, 0.4, 11.9, 0.52, heading or self.title, size, WHITE, True, middle=True)
        self.write(11.9, 0.1, 1.1, 0.3, str(self.number()), 11, GOLD, True).paragraphs[0].alignment = PP_ALIGN.RIGHT
        self.box(LEFT, 7.0, FULL, 0.02, RULE)

    def footer(self):
        """Where the values were read."""
        text = self.origin
        while width(text) > 170:
            text = text[:-2] + "…"
        if text:
            self.write(LEFT - 0.1, 7.05, FULL, 0.3, text, 10, SOFT)

    def number(self):
        return len(self.deck.slides)

    # -- whole-slide entries ---------------------------------------------
    @property
    def area(self):
        """(left, inches across) that sections may use on the open slide."""
        return (LEFT + SIDE + GAP, FULL - SIDE - GAP) if self.side else (LEFT, FULL)

    @property
    def half(self):
        return (self.area[1] - GAP) / 2

    def open(self, heading, under=""):
        """A slide with a title band; both columns are free."""
        self.heading, self.under = heading, under
        self.slide(heading)
        self.footer()
        if under:
            self.write(LEFT - 0.1, 1.06, FULL, 0.3, under, 10.5, SOFT)
        self.y = [TOP, TOP]
        if self.side:
            self.beside(self.side)

    def more(self):
        end = f" ({self.continued})"
        self.open(self.heading if self.heading.endswith(end) else self.heading + end, self.under)

    def beside(self, entry):
        """The panel at the left of an entry's first page: picture, name, ID and what kind of thing it is."""
        self.panel(LEFT, TOP, SIDE, BOTTOM - TOP)
        self.box(LEFT, TOP, SIDE, 0.06, self.accent)
        top, inner = TOP + 0.2, SIDE - 2 * INSET
        if entry.image:
            size = fit(entry.image, inner, 2.3)
            self.box(LEFT + INSET, top, inner, size[1] + 0.1, HEAD)
            self.picture(entry.image, LEFT + (SIDE - size[0]) / 2, top + 0.05, size)
            top += size[1] + 0.2
        frame = self.box(LEFT + INSET - 0.1, top, inner + 0.2, BOTTOM - top - 0.05)
        self.run(frame.paragraphs[0], line(entry.name), 15, INK, True)
        if entry.code and entry.code != entry.name:
            self.run(frame.add_paragraph(), line(entry.code), 11, SOFT)
        for s in entry.sections:
            if self.at_side(s, entry):
                for label, text in s.rows:
                    p = frame.add_paragraph()
                    p.space_before = self.inches(0.06)
                    self.run(p, line(label) + "  ", 10, SOFT)
                    self.run(p, line(text), SIZE, INK, True)
                if s.note:
                    p = frame.add_paragraph()
                    p.space_before = self.inches(0.08)
                    self.run(p, line(s.note), 9, SOFT)

    @staticmethod
    def at_side(s, entry):
        """A short list of facts that surely fits under the picture."""
        units = _units(SIDE - 2 * INSET, 10)
        return s.look == "side" and sum(_wrapped(f"{line(a)}  {line(b)}", units) for a, b in s.rows) + _wrapped(line(s.note), units) <= (9 if entry.image else 18)

    def room(self, wide):
        return BOTTOM - (max(self.y) if wide else min(self.y))

    def place(self, down, wide=False):
        """(left, top) of a block of this height, on a new slide when it does not fit."""
        if down > self.room(wide) + 1e-6:
            self.more()
        left = self.area[0]
        if wide:
            top = max(self.y)
            self.y = [top + down] * 2
            return left, top
        side = 0 if self.y[0] <= self.y[1] else 1
        top = self.y[side]
        self.y[side] += down
        return left + side * (self.half + GAP), top

    def paragraph(self, text):
        across = self.half
        units = _units(across - 2 * INSET)
        for piece in _split(clean(text), units, 20):
            down = _wrapped(piece, units) * LINE + 0.24
            left, top = self.place(down + GAP)
            self.write(left, top, across, down, piece, SIZE, fill=WHITE, border=RULE, inset=INSET - 0.03)

    def section(self, s):
        """One section in the look it asks for; a look that cannot hold its text becomes a table."""
        rows = [(line(a), line(b)) for a, b in s.rows] if s.look == "tiles" else ()
        per = tiles_across(rows, self.area[1]) if s.look == "tiles" else 0
        if per:
            return self.tiles(s, rows, TILES if len(rows) == 3 and self.area[1] > 6 else per)
        if s.parts and s.look == "chips":
            return self.chips(s)
        if s.parts and (s.look == "panels" or s.look == "boxes" and self.boxes(s, dry=True)):
            return self.panels(s) if s.look == "panels" else self.boxes(s)
        return self.table(s)

    def title_bar(self, s, down, wide=True):
        """A bare heading above tiles or boxes; ``down`` is what must follow it on the same slide."""
        if down + HEADING > self.room(wide):
            self.more()
        left, top = self.place(HEADING, wide)
        self.write(left - 0.1, top, self.area[1] if wide else self.half, HEADING, line(s.title), 13, INK, True, middle=True)

    def note(self, s, wide=True):
        if s.note:
            across = self.area[1] if wide else self.half
            down = _wrapped(line(s.note), _units(across, 9.5)) * NOTE
            left, top = self.place(down + 0.08, wide)
            self.write(left - 0.1, top, across, down, line(s.note), 9.5, SOFT)

    def tiles(self, s, rows, per):
        self.title_bar(s, TILE)
        across = (self.area[1] - (per - 1) * 0.12) / per
        for at in range(0, len(rows), per):
            left, top = self.place(TILE + 0.1, True)
            for c, (label, value) in enumerate(rows[at:at + per]):
                self.tile(left + c * (across + 0.12), top, across, label, value)
        self.note(s)

    def tile(self, left, top, across, label, value, size=15):
        frame = self.write(left, top, across, TILE, label, 9.5, SOFT, fill=WHITE, border=RULE, middle=True, inset=0.1)
        self.run(frame.add_paragraph(), value or "—", size, INK, True)

    def chips(self, s):
        """Groups of names, one group on a line: its number, then each name in a box."""
        names = [line(n) for _, groups in s.parts for _, group in groups for n in group]
        size = 9
        wants = lambda n: width(n) * size * 0.55 / 72 + 0.16
        weights = max((wants(line(w)) for _, groups in s.parts for w, _ in groups), default=0) + 0.05
        inner = self.area[1] - 2 * INSET
        longest = max((sum(wants(line(n)) + 0.08 for n in g) for _, groups in s.parts for _, g in groups), default=0) + weights
        wide = longest > self.half - 2 * INSET
        inner = inner if wide else self.half - 2 * INSET
        note = line(s.note)
        notes = _wrapped(note, _units(inner, 9.5)) * NOTE + 0.04 if note else 0
        for last, (label, groups) in enumerate(s.parts, 1 - len(s.parts)):
            lines = []                                  # [(weight, [(x, width, name)])]; a long group takes several lines
            for weight, group in groups:
                x, row = weights, []
                for name in map(line, group):
                    across = min(wants(name), inner - weights)
                    if x + across > inner and row:
                        lines.append((weight, row))
                        weight, x, row = "", weights, []
                    row.append((x, across, name))
                    x += across + 0.08
                lines.append((weight, row))
            start = 0
            while start < len(lines):
                below = 0 if last else notes
                free = int((self.room(wide) - HEADING - 0.3 - below) / (CHIP + 0.07))
                if free < min(3, len(lines) - start):
                    self.more()
                    continue
                part = lines[start:start + free]
                below = below if start + len(part) == len(lines) else 0
                down = HEADING + len(part) * (CHIP + 0.07) + 0.1 + below
                left, top = self.place(down + GAP * 0.7, wide)
                heading = f"{line(s.title)} · {line(label)}" if wide or width(s.title + label) < 50 else line(label)
                self.panel(left, top, inner + 2 * INSET, down, heading + (f" ({self.continued})" if start else ""))
                for n, (weight, row) in enumerate(part):
                    y = top + HEADING + 0.03 + n * (CHIP + 0.07)
                    if weight:
                        self.write(left + INSET, y, weights, CHIP, line(weight), size, SOFT, middle=True, inset=0.02)
                    for x, across, name in row:
                        self.write(left + INSET + x, y, across, CHIP, name, size, INK, True, fill=self.tint, middle=True, inset=0.02, center=True)
                if below:
                    self.write(left + INSET - 0.1, top + down - below - 0.05, inner + 0.2, below, note, 9.5, SOFT)
                start += len(part)

    def panels(self, s):
        """Every row as a panel of its own with a coloured head and its facts below each other."""
        for name, facts in s.parts:
            self.table(replace(s, title=name, rows=tuple(facts), grid=(), icons=(), codes=(), note="", look="", parts=()), banner=True)
        self.note(s)

    def boxes(self, s, dry=False):
        """Every row as a small box, four across. ``dry``: only say whether they fit."""
        across = (self.area[1] - (TILES - 1) * 0.12) / TILES
        units = _units(across, 10)
        codes = s.codes if len(s.codes) == len(s.parts) else [""] * len(s.parts)
        tall = []
        for (name, facts), code in zip(s.parts, codes):
            tall.append(0.24 + _wrapped(line(name), _units(across, 13)) * 0.25 + (0.18 if code else 0)
                + sum(_wrapped(f"{line(a)}  {line(b)}" if a else line(b), units) for a, b in facts) * 0.21)
        if dry:
            return max(tall) <= 3
        for at in range(0, len(s.parts), TILES):
            down = max(tall[at:at + TILES])
            if not at:
                self.title_bar(s, down)
            left, top = self.place(down + 0.12, True)
            for c, ((name, facts), code) in enumerate(zip(s.parts[at:at + TILES], codes[at:at + TILES])):
                x = left + c * (across + 0.12)
                frame = self.write(x, top, across, down, line(name), 13, INK, True, fill=WHITE, border=RULE)
                self.box(x, top, across, 0.06, self.accent)
                frame.margin_top = self.inches(0.12)
                if code:
                    self.run(frame.add_paragraph(), line(code), 9, SOFT)
                for label, text in facts:
                    p = frame.add_paragraph()
                    if label:
                        self.run(p, line(label) + "  ", 10, SOFT)
                    self.run(p, line(text), 10, self.accent if label else INK, bool(label))
        self.note(s)

    def table(self, s, banner=False):
        """A panel with a heading, the rows as a table and the note; a long table goes on in the next column or slide."""
        from pptx.util import Pt
        columns, rows = s.grid or (s.columns, s.rows)
        columns = [line(c) for c in columns]
        rows = [[v if isinstance(v, RankText) else clean(v) for v in row] for row in rows]
        listed = not columns and not any(row[0] for row in rows)                # a list of names has no labels
        rows = [row[1:] for row in rows] if listed else rows
        icons = [pictures(i) for i in s.icons] if s.icons and len(s.icons) == len(rows) else [()] * len(rows)
        codes = [line(c) if c and line(c) != row[0] else "" for c, row in zip(s.codes, rows)] if len(s.codes) == len(rows) else [""] * len(rows)
        pad = ICON * max(map(len, icons), default=0)
        drawn = {c for c in range(len(columns)) if any(isinstance(row[c], RankText) for row in rows)}     # columns of rank squares
        squares = 4 * (SQUARE + 0.03) + 0.2
        everything = [[("" if c in drawn and isinstance(v, RankText) else str(v)) for c, v in enumerate(row)] for row in ([columns, *rows] if columns else rows)]
        half, whole = self.half - 2 * INSET, self.area[1] - 2 * INSET
        if not rows:
            wide, widths = False, [half]
        else:
            want = _natural(everything, SIZE)
            want = [max(w, squares) if c in drawn else w for c, w in enumerate(want)]
            wide = sum(want) + pad > half if columns else not listed and sum(1 for row in rows if width(row[1]) > 110) * 2 > len(rows)
            across = whole if wide else half
            if columns:
                rest = [[v for c, v in enumerate(row) if c not in drawn] for row in everything]
                others = iter(column_widths(rest, across - pad - sum(want[c] for c in drawn)))
                widths = [want[c] if c in drawn else next(others) for c in range(len(want))]
                widths[0] += pad
            else:
                name = min(max(want[0], across * 0.2), across * 0.4)
                widths = [across] if listed else [name, across - name]
        units = [_units(w - (pad if c == 0 else 0)) for c, w in enumerate(widths)]
        body = []                                   # (cells, pictures, ID, inches); a row taller than a third of a slide is split
        for row, icon, code in zip(rows, icons, codes):
            pieces = [[value] if isinstance(value, RankText) else _split(value, n, 9) for value, n in zip(row, units)]
            for i in range(max(map(len, pieces))):
                cells = [p[i] if i < len(p) else "" for p in pieces]
                high = [SQUARE + (0.17 if v.mark else 0) if isinstance(v, RankText) else _wrapped(v, n) * LINE + (CODE * _wrapped(code, units[0]) if code and c == 0 and not i else 0)
                    for c, (v, n) in enumerate(zip(cells, units))]
                body.append((cells, () if i else icon, "" if i else code, max(ICON + 0.04 if icon and not i else 0, max(high) + PADDING)))
        first = max(_wrapped(c, n) for c, n in zip(columns, units)) * LINE + PADDING if columns else 0
        title, note = line(s.title), line(s.note)
        notes = _wrapped(note, _units(whole if wide else half, 9.5)) * NOTE if note else 0
        start, again = 0, False
        while start < len(body) or not again:
            fixed = (HEADING + 0.04 if title else INSET) + first + INSET
            free = self.room(wide) - fixed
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
                taken, used = 1, body[start][-1]
                left_over -= 1
            down = fixed + used + (0 if left_over else notes)
            left, top = self.place(down, wide)
            across = self.area[1] if wide else self.half
            self.y = [y + GAP if y == top + down else y for y in self.y]
            shown = title + (f" ({self.continued})" if again else "")
            self.panel(left, top, across, down, "" if banner else shown)
            if banner:
                self.write(left, top, across, HEADING, shown, 13, WHITE, True, fill=self.accent, middle=True)
            top += HEADING + 0.04 if title else INSET
            left += INSET
            part = body[start:start + taken]
            if part:
                self.grid(left, top, widths, [(columns, (), "", first), *part] if columns else part, bool(columns), pad)
            if note and not left_over:
                self.write(left - 0.1, top + first + used + 0.02, across - INSET, notes, note, 9.5, SOFT)
            start, again = start + taken, True

    def grid(self, left, top, widths, lines, headed, pad):
        """The rows of one table, with pictures and rank squares laid over it."""
        from pptx.util import Pt
        table = self.page.shapes.add_table(len(lines), len(widths), *map(self.inches, (left, top, sum(widths), sum(row[-1] for row in lines)))).table
        table.first_row = headed
        for column, across in zip(table.columns, widths):
            column.width = self.inches(across)
        at = top
        for n, ((cells, icon, code, tall), row) in enumerate(zip(lines, table.rows)):
            row.height = self.inches(tall)
            head, x = headed and n == 0, left
            for c, (cell, value) in enumerate(zip(row.cells, cells)):
                cell.margin_left = self.inches(0.08 + (pad if c == 0 else 0))
                cell.margin_right, cell.margin_top, cell.margin_bottom = self.inches(0.05), Pt(2), Pt(2)
                self.paint(cell, HEAD if head else WHITE if (n - headed) % 2 else PAPER)
                if isinstance(value, RankText):
                    self.ranks(value, x + 0.08, at, tall)
                else:
                    self.run(cell.text_frame.paragraphs[0], value, SIZE if not head else 10, WHITE if head else INK, head or (c == 0 and len(cells) > 1))
                    if code and c == 0:
                        self.run(cell.text_frame.add_paragraph(), code, 8, SOFT)
                x += widths[c]
            for i, png in enumerate(icon):
                size = fit(png, ICON - 0.06, tall - 0.06)
                self.picture(png, left + 0.05 + i * ICON + (ICON - 0.06 - size[0]) / 2, at + (tall - size[1]) / 2, size)
            at += tall

    def ranks(self, value, left, top, tall):
        """Four squares as they stand on the field: own side 4 3 2 1, enemies 1 2 3 4."""
        color = self.accent if value.ally else ENEMY
        color = BROWN if value.ally and color == ACCENTS["monster"] else color          # own side and enemies never look alike
        top += (tall - SQUARE - (0.17 if value.mark else 0)) / 2
        for n, rank in enumerate((4, 3, 2, 1) if value.ally else (1, 2, 3, 4)):
            on = rank in value.ranks
            self.write(left + n * (SQUARE + 0.03), top, SQUARE, SQUARE, str(rank), 8, WHITE if on else SOFT, True, fill=color if on else MUTED,
                middle=True, inset=0, center=True)
        if value.mark:
            self.write(left, top + SQUARE, 4 * (SQUARE + 0.03), 0.17, value.mark, 8, SOFT, inset=0, center=True)

    @staticmethod
    def paint(cell, color):
        from pptx.dml.color import RGBColor
        from pptx.enum.text import MSO_ANCHOR
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(*color)

    def whole(self, entry, heading):
        sided = entry.image or any(self.at_side(s, entry) for s in entry.sections)
        self.side, self.origin = entry if sided else None, line(entry.origin)
        self.open(heading, line(entry.meta) if width(line(entry.meta)) <= 150 else "")
        if entry.meta and not self.under:
            self.paragraph(entry.meta)
        if entry.description:
            self.paragraph(entry.description)
        for s in entry.sections:
            if not (sided and self.at_side(s, entry)):
                self.section(s)
        self.side = None

    # -- cards -----------------------------------------------------------
    def card(self, entry, cursor):
        """Draw the entry's cards; ``cursor`` is [column, y] of the open card slide. Returns (cursor, first slide number)."""
        first, across = None, (FULL - GAP) / 2
        beside = _narrow(entry)
        units, indent = COLUMN_UNITS - 15 * beside, 1.25 * beside
        for n, part in enumerate(cards(entry)):
            image = fit(entry.image, *((1.05, 1.5) if beside else (across - 2 * INSET, 1.05))) if n == 0 and entry.image else None
            text = sum(_card_lines(*x, units) for x in part) * LINE + 0.15
            above = image[1] + 0.15 if image and not beside else 0
            down = 0.42 + max(above + text, image[1] + 0.25 if image and beside else 0)
            if cursor is None or cursor[1] + down > BOTTOM + 0.05 and cursor[1] > 1.2:
                cursor = [1, 1.2] if cursor and cursor[0] == 0 else None
            if cursor is None:
                self.slide(self.title)
                cursor = [0, 1.2]
            first = first or self.number()
            left, top = LEFT + cursor[0] * (across + GAP), cursor[1]
            self.panel(left, top, across, down)
            name = line(entry.name)
            self.write(left, top, across, 0.42, (name if width(name) <= 50 else name[:24] + "…") + (f" ({self.continued})" if n else ""),
                14, WHITE, True, fill=self.accent, middle=True)
            top += 0.42
            if image and beside:
                self.box(left + INSET, top + 0.1, 1.1, image[1] + 0.06, self.tint)
                self.picture(entry.image, left + INSET + (1.1 - image[0]) / 2, top + 0.13, image)
            elif image:
                self.picture(entry.image, left + INSET, top + 0.08, image)
                top += above
            self.lines(part, left + 0.04 + indent, top + 0.05, across - indent - 0.08, units)
            cursor[1] += down + 0.15
        return cursor, first

    def lines(self, part, left, top, across, units):
        from pptx.util import Pt
        frame, start, n = None, 0, 0
        for i, (role, label, words) in enumerate(part):
            if role[:4] == "tile":
                per = int(role[4:])
                wide = (across - 0.2) / per
                if label:
                    self.tile(left + 0.1 + n * wide, top + 0.03, wide - 0.08, label, words, CARD_TILE)
                n = (n + 1) % per
                if not n:
                    top += TILE_LINES * LINE
                frame = None
                continue
            down = _card_lines(role, label, words, units) * LINE
            if role == "odds":
                self.write(left + 0.1, top + 0.02, 0.8, 0.27, label, 11, self.accent, True, fill=self.tint, middle=True, inset=0.02, center=True)
                self.write(left + 0.95, top + 0.02, across - 0.95, down, words or "—", SIZE, inset=0.04)
                top, frame = top + down, None
                continue
            if frame is None:
                start = i
                end = next((j for j in range(i, len(part)) if part[j][0][:4] in ("tile", "odds")), len(part))
                frame = self.box(left, top, across, sum(_card_lines(*x, units) for x in part[i:end]) * LINE + 0.05)
                frame.margin_top = 0
            p = frame.paragraphs[0] if i == start else frame.add_paragraph()
            p.line_spacing = Pt(LINE * 72)          # the height that was counted, whatever the font
            top += down
            if role == "head":
                p.space_before = self.inches(0.4 * LINE)
                self.run(p, words, 11.5, self.accent, True)
                continue
            if label:
                self.run(p, label + "  ", SIZE, INK, True)
            self.run(p, words, SIZE if role != "meta" else 10, SOFT if role == "meta" else INK)

    # -- first slides ------------------------------------------------------
    def cover(self, document):
        from pptx.dml.color import RGBColor
        self.page = self.deck.slides.add_slide(self.deck.slide_layouts[6])
        self.page.background.fill.solid()
        self.page.background.fill.fore_color.rgb = RGBColor(*HEAD)
        self.box(0, 0, 0.25, 7.5, self.accent)
        if document.trail:
            self.write(0.9, 1.9, 11.5, 0.4, self.trail, 14, GOLD)
        self.write(0.9, 2.3, 11.5, 1.3, self.title, 36, WHITE, True, middle=True)
        self.box(1.0, 3.7, 1.6, 0.05, self.accent)
        frame = self.box(0.9, 3.95, 11.5, 2.5)
        for n, note in enumerate(document.notes):
            self.run(frame.paragraphs[0] if n == 0 else frame.add_paragraph(), clean(note), 14, PALE)

    def contents(self, page, entries, starts):
        """A list of names and slide numbers; names are shortened, the slide itself has them whole."""
        self.page = page
        across = FULL / CONTENTS_COLUMNS
        for c in range(CONTENTS_COLUMNS):
            at = slice(c * CONTENTS_ROWS, (c + 1) * CONTENTS_ROWS)
            names = list(zip(entries[at], starts[at]))
            if not names:
                break
            self.panel(LEFT + c * across, TOP, across - 0.15, BOTTOM - TOP)
            frame = self.box(LEFT + c * across + 0.05, TOP + 0.08, across - 0.25, BOTTOM - TOP - 0.1)
            for k, (entry, number) in enumerate(names):
                p = frame.paragraphs[0] if k == 0 else frame.add_paragraph()
                self.run(p, f"{number}   ", SIZE, self.accent, True)
                self.run(p, _short(line(entry.name), 40), SIZE)

    def summary(self, page, entries, starts, columns):
        """The same list as a table with the values of each record's tiles."""
        self.page = page
        lines = [["", *columns]]
        for entry, number in zip(entries, starts):
            facts = {line(a): line(b) for a, b in _facts(entry)}
            lines.append([str(number), line(entry.name), *([line(entry.code)] if columns[1] == "ID" else []),
                *(facts.get(c, "") for c in columns[2 if columns[1] == "ID" else 1:])])
        room = FULL - 2 * INSET
        widths = [0.6, *column_widths([row[1:] for row in lines], room - 0.6)]
        lines = [([_short(v, _units(w)) for v, w in zip(row, widths)], (), "", 0.37) for row in lines]
        self.panel(LEFT, TOP, FULL, 0.37 * len(lines) + 2 * INSET)
        self.grid(LEFT + INSET, TOP + INSET, widths, lines, True, 0)


def _short(text, units):
    if width(text) <= units:
        return text
    while text and width(text) > units - 1:
        text = text[:-1]
    return text + "…"


def _facts(entry):
    return next((s.rows for s in entry.sections if s.look == "tiles" and not s.page), ())


def _summary_columns(document, name):
    """Column names of a list with values, or () when the records have no short values in common."""
    if not CONTENTS_FROM <= len(document.entries) <= TABLE_UP_TO:
        return ()
    found = {}
    for entry in document.entries:
        for label, value in _facts(entry):
            found.setdefault(line(label), []).append(width(line(value)))
    kept = [k for k, sizes in found.items() if len(sizes) * 2 >= len(document.entries) and max(sizes) <= 40][:6]
    return (name, *(["ID"] if any(e.code for e in document.entries) else []), *kept) if kept else ()


def render_pptx(document, continued, contents="", name=""):
    """``contents`` titles the list of entries that a longer document starts with; ``name`` heads its first column."""
    deck = _Deck(document, continued)
    deck.cover(document)
    columns = _summary_columns(document, name)
    lists, per = [], TABLE_ROWS if columns else CONTENTS_ROWS * CONTENTS_COLUMNS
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
        titles = dict(entry.pages)
        for n, part in pages or [(0, entry)]:
            title = titles.get(n) or (f"{n}/{pages[-1][0]}" if pages and len(pages) > 1 else "")
            deck.whole(part, line(entry.name) + (f"  /  {title}" if title else ""))
    for i, page in enumerate(lists):                # the slide numbers are known only now
        part = slice(i * per, (i + 1) * per)
        if columns:
            deck.summary(page, document.entries[part], starts[part], columns)
        else:
            deck.contents(page, document.entries[part], starts[part])
    buffer = BytesIO()
    deck.deck.save(buffer)
    _check_package(buffer.getvalue())
    return buffer.getvalue()
