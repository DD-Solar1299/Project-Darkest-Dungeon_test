"""Named text colours of the game (*.colours.darkest) and where translations use them.

A translation writes ``{colour_start|name}...{colour_end}``; the name's value stands in a colour file as
``colour: .id "name" .rgba 200 180 110 255`` (or ``#c8b46e``), or borrows another name with ``.shared_id``.
"""
from dataclasses import dataclass, field
import re
from uuid import UUID

COLOURS_SCOPE = "resource.colours"
USES_SCOPE = "resource.colour_uses"
MAX_USES = 300
MAX_BORROW = 8                  # borrowed names followed before giving up
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
KINDS = ("RGBA", "SHARED", "EFFECT")         # EFFECT: only brightness or saturation of an image


@dataclass(frozen=True, slots=True)
class ColourDef:
    name: str
    kind: str
    rgba: tuple[int, int, int, int] | None = None
    shared: str | None = None
    path: str = ""
    source_id: UUID | None = None           # None: the saved copy
    source_label: str = ""
    base: bool = False                      # original game or its DLC


@dataclass(frozen=True, slots=True)
class ColourPage:
    defs: tuple[ColourDef, ...]
    uses: tuple[tuple[str, int], ...]       # name -> texts of ``language`` that use it
    language: str
    index_revision: int
    unreadable: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ColourUse:
    key: str
    text: str
    path: str
    source_label: str


@dataclass(frozen=True, slots=True)
class ColourUses:
    name: str
    language: str
    rows: tuple[ColourUse, ...]
    total: int


@dataclass(frozen=True, slots=True)
class ColourChange:
    """A checked change of one colour. ``files`` is exactly what applying it will store."""
    action: str                             # SET or RESET
    name: str
    rgba: tuple[int, int, int, int] | None
    copy_id: UUID
    token: str | None                       # None: a new saved copy
    path: str
    files: tuple = field(default=(), repr=False)


def resolve(name, found):
    """(r, g, b, a) of a name, following borrowed names; None when it has no plain colour.

    ``found``: name -> ColourDef.
    """
    for _ in range(MAX_BORROW):
        definition = found.get(name)
        if definition is None:
            return None
        if definition.kind != "SHARED":
            return definition.rgba
        name = definition.shared
    return None
