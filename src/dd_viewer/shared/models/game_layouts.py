"""Game UI layout files (Resource Manager > game UI): what each value looks like, and where it can be drawn.

The kind of a value comes from its field name only. The program does not know every rule the game applies
to these numbers, so the drawing is a rough placement and says so on screen.
"""
from dataclasses import dataclass, field
import re
from uuid import UUID

LAYOUTS_SCOPE = "resource.layouts"
SCREEN = (1920, 1080)                       # game_over: a 1920x1080 background at 0 0
KINDS = ("POSITION", "SIZE", "COLOUR", "ALIGN", "OTHER")
_KIND_WORDS = (("COLOUR", ("colour", "color", "rgba")), ("ALIGN", ("align", "justif")),
    ("SIZE", ("size", "width", "height", "scale")), ("POSITION", ("pos", "offset", "origin", "anchor")))
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)")
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
BOOLS = ("true", "false")


def is_layout(path):
    return path.casefold().endswith("layout.darkest")


def kind_of_field(name):
    low = name.casefold()
    return next((kind for kind, words in _KIND_WORDS if any(w in low for w in words)), "OTHER")


@dataclass(frozen=True, slots=True)
class LayoutValue:
    text: str
    start: int                              # place in the file, in bytes

    @property
    def number(self):
        return float(self.text) if _NUMBER.fullmatch(self.text) else None


@dataclass(frozen=True, slots=True)
class LayoutField:
    element: str
    name: str
    values: tuple[LayoutValue, ...]

    @property
    def kind(self):
        return kind_of_field(self.name)

    def allows(self, index, text):
        """A value may only be replaced by one of the same type, so the file keeps its shape."""
        old = self.values[index].text
        if self.values[index].number is not None:
            return bool(_NUMBER.fullmatch(text)) and ("." in old or "." not in text) and len(text) <= 16
        if old.casefold() in BOOLS:
            return text.casefold() in BOOLS
        return self.kind == "ALIGN" and bool(_WORD.fullmatch(old) and _WORD.fullmatch(text)) and len(text) <= 32

    def editable(self, index):
        return self.allows(index, self.values[index].text)

    @property
    def rgb(self):
        """Red, green and blue when the field is a colour of whole numbers up to 255."""
        numbers = [v.number for v in self.values]
        if self.kind == "COLOUR" and len(numbers) in (3, 4) and all(n is not None and n == int(n) and 0 <= n <= 255 for n in numbers) \
                and all("." not in v.text for v in self.values):
            return tuple(int(n) for n in numbers[:3])
        return None


@dataclass(frozen=True, slots=True)
class Place:
    """One position to draw. ``field`` is its number in the file."""
    field: int
    x: float
    y: float
    width: float = 0
    height: float = 0


def places(fields):
    """Positions on the screen. An offset counts from something the file does not say, so it is not drawn,
    except the one that belongs to a size of the same name (``bbox_offset`` and ``bbox_size``)."""
    out = []
    by_element = {}
    for i, f in enumerate(fields):
        by_element.setdefault(f.element, []).append((i, f))
    for rows in by_element.values():
        pairs = {f.name.casefold(): _pair(f) for _, f in rows}
        for i, f in rows:
            low, at = f.name.casefold(), _pair(f)
            if f.kind != "POSITION" or "offset" in low or at is None:
                continue
            stem = re.sub(r"pos.*$", "", low)
            size, moved = pairs.get(stem + "size"), (0, 0)
            if size is None:
                size, moved = pairs.get(stem + "bbox_size"), pairs.get(stem + "bbox_offset") or (0, 0)
            width, height = size or (0, 0)
            out.append(Place(i, at[0] + moved[0], at[1] + moved[1], max(0, width), max(0, height)))
    return tuple(out)


def _pair(f):
    numbers = [v.number for v in f.values[:2]]
    return tuple(numbers) if len(numbers) == 2 and None not in numbers else None


@dataclass(frozen=True, slots=True)
class LayoutFile:
    source_id: UUID
    source_label: str
    path: str
    raw: bytes = field(repr=False)
    pictures: tuple[str, ...] = ()          # PNGs of the same folder, for the background of the drawing


@dataclass(frozen=True, slots=True)
class LayoutPage:
    files: tuple[LayoutFile, ...]
    unreadable: tuple[str, ...]
    index_revision: int
