"""Reads AngelCode BMFont text files (*.fnt) and draws a line with them. Never makes glyphs."""
from dataclasses import dataclass
from io import BytesIO
import re

MAX_FNT = 8 * 1024 * 1024
_FIELD = re.compile(r'(\w+)=(?:"([^"]*)"|(\S+))')
_PAGE_LINE = re.compile(r'^(\s*page\s.*?\bfile=)(?:"[^"\r\n]*"|\S+)', re.M)


@dataclass(frozen=True, slots=True)
class Glyph:
    x: int
    y: int
    width: int
    height: int
    xoffset: int
    yoffset: int
    advance: int
    page: int


@dataclass(frozen=True, slots=True)
class BitmapFont:
    face: str
    size: int
    line_height: int
    base: int
    pages: dict                 # page id -> file name
    glyphs: dict                # letter -> Glyph

    @property
    def letters(self):
        """Letters that show something. The game's Korean fonts list thousands with an empty 1x1 picture."""
        return frozenset(c for c, g in self.glyphs.items() if g.width > 1 or g.height > 1 or c.isspace())


def read_font(raw):
    """ValueError when it is not a usable text BMFont (the binary and XML forms are refused)."""
    if len(raw) > MAX_FNT or raw[:3] == b"BMF":
        raise ValueError("text BMFont required")
    face = size = common = None
    pages, glyphs = {}, {}
    for line in raw.decode("utf-8-sig").splitlines():
        kind = line.split(None, 1)[0] if line.strip() else ""
        if kind not in ("info", "common", "page", "char"):
            continue
        f = {k: a or b for k, a, b in _FIELD.findall(line)}
        try:
            if kind == "info":
                face, size = f.get("face", ""), abs(int(f.get("size", 0)))
            elif kind == "common":
                common = int(f["lineHeight"]), int(f["base"])
            elif kind == "page":
                pages[int(f["id"])] = f["file"]
            elif int(f["id"]) >= 0:
                glyphs[chr(int(f["id"]))] = Glyph(*(int(f[k]) for k in ("x", "y", "width", "height", "xoffset", "yoffset", "xadvance", "page")))
        except (KeyError, ValueError, OverflowError) as error:
            raise ValueError("bad line: " + line[:80]) from error
    if common is None or not pages or not glyphs or any(g.page not in pages for g in glyphs.values()):
        raise ValueError("incomplete font")
    if any("/" in p or "\\" in p for p in pages.values()):
        raise ValueError("page outside the font's folder")
    return BitmapFont(face or "", size or 0, *common, pages, glyphs)


def with_pages(raw, names):
    """The same file with its page names replaced in order."""
    names = iter(names)
    text = _PAGE_LINE.sub(lambda m: f'{m[1]}"{next(names)}"', raw.decode("utf-8-sig"))
    return text.encode("utf-8")


def page_image(raw):
    """A page as a mask of its letters. ValueError when Pillow is absent or cannot read it."""
    try:
        from PIL import Image
    except ImportError as error:
        raise ValueError("no image tool") from error
    try:
        image = Image.open(BytesIO(raw))
        if image.width > 8192 or image.height > 8192:
            raise ValueError("page too large")
        image.load()
    except (OSError, SyntaxError, Image.DecompressionBombError) as error:
        raise ValueError("unreadable page") from error
    # Letters are in the alpha channel, or in the grey one of an 8-bit page.
    return image.getchannel("A") if "A" in image.getbands() else image.convert("L")


def draw(fonts, text, colour=(224, 214, 196)):
    """PNG of ``text`` in one line. ``fonts``: ((BitmapFont, load), ...), the first that has a letter draws it;
    ``load(page name)`` → bytes. A letter none has leaves a gap."""
    from PIL import Image
    masks, x, places = {}, 0, []
    for letter in text:
        index = next((i for i, (font, _) in enumerate(fonts) if letter in font.glyphs), None)
        if index is None:
            x += max(6, fonts[0][0].line_height // 2)
            continue
        glyph = fonts[index][0].glyphs[letter]
        places.append((index, glyph, x))
        x += glyph.advance
    height = max([font.line_height for font, _ in fonts] + [g.yoffset + g.height for _, g, _ in places]) + 8
    out = Image.new("RGBA", (max(8, min(x + 16, 4096)), min(height, 512)), (0, 0, 0, 0))
    for index, glyph, at in places:
        if not glyph.width or not glyph.height:
            continue
        page = index, glyph.page
        if page not in masks:
            font, load = fonts[index]
            masks[page] = page_image(load(font.pages[glyph.page]))
        mask = masks[page].crop((glyph.x, glyph.y, glyph.x + glyph.width, glyph.y + glyph.height))
        out.paste(colour + (255,), (at + 8 + glyph.xoffset, 4 + glyph.yoffset), mask)
    data = BytesIO()
    out.save(data, "PNG")
    return data.getvalue()
