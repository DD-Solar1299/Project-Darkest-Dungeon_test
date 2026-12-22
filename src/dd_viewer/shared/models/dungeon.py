"""Dungeon screens (viewer / build / codex / skin / settings): pure read projections.

One page object feeds all five screens. Tables carry plain cells as written in the source files,
the file and line they came from, and internal addresses for the buttons next to them. Table
column names and table titles are UI string keys below ``alpha.dungeon.``.
"""
from dataclasses import dataclass, field
from uuid import UUID
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.catalog import CatalogLink

VIEWS = ("viewer", "build", "codex", "skin", "settings")
ROUTES = tuple("dungeon." + v for v in VIEWS)
IMAGE_SCOPE = "dungeon.image"

# Encounter rows (*.mash.darkest) and prop rows (*.props.darkest) observed in the base install.
ENCOUNTER_KINDS = ("hall", "room", "boss", "stall", "named")
PROP_POOLS = ("hall_curios", "room_curios", "room_treasures", "secret_room_treasures", "prison_doors", "traps", "obstacles")
CURIO_POOLS = ("hall_curios", "room_curios", "room_treasures", "secret_room_treasures")
MAX_SLOTS = 4          # every observed base encounter fits four positions


def dungeon_address(view, dungeon_id, source_id=None):
    params = (("id", dungeon_id),) + ((("source", str(source_id)),) if source_id is not None else ())
    return Address("dungeon." + view, params).format()


@dataclass(frozen=True, slots=True)
class DungeonChoice:
    dungeon_id: str
    name: str
    source_id: UUID
    source_label: str
    files: int


@dataclass(frozen=True, slots=True)
class DungeonRow:
    cells: tuple[str, ...]
    links: tuple[CatalogLink, ...] = ()
    path: str = ""
    line: int = 0
    key: str = ""              # exact handle for edits: JSON pointer, or the row kind


@dataclass(frozen=True, slots=True)
class DungeonTable:
    table_id: str
    columns: tuple[str, ...]
    rows: tuple[DungeonRow, ...] = ()
    note: str | None = None    # UI string id

    def column(self, name):
        return self.columns.index(name)


@dataclass(frozen=True, slots=True)
class DungeonDocument:
    """Committed text file the settings screen may copy into a new mod (never edited in place)."""
    path: str
    raw: bytes = field(repr=False)
    shared: bool = False       # used by more than this dungeon


@dataclass(frozen=True, slots=True)
class DungeonImage:
    path: str
    group: str                 # file name part after the dungeon id, e.g. "corridor_bg"
    image: object = None       # HeroImage-shaped bounded PNG
    base_state: str = ""       # "" | "same" | "changed" | "added" (against the original game)
    base_image: object = None
    replaced_by: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class DungeonPage:
    view: str
    index_revision: int
    choices: tuple[DungeonChoice, ...]
    dungeon_id: str = ""
    name: str = ""
    name_status: str = "MISSING"
    source_id: UUID | None = None
    source_label: str = ""
    is_base: bool = False
    tables: tuple[DungeonTable, ...] = ()
    images: tuple[DungeonImage, ...] = ()
    documents: tuple[DungeonDocument, ...] = ()
    others: tuple[CatalogLink, ...] = ()
    files: tuple[str, ...] = ()
    problems: tuple[str, ...] = ()
    known_monsters: tuple[tuple[str, str], ...] = ()     # (id, label), settings only
    known_props: tuple[tuple[str, str], ...] = ()
    used_indexes: tuple[str, ...] = ()                   # id_index values already taken
    protected: tuple[str, ...] = field(default=(), repr=False)   # local source folders; never exported

    def table(self, table_id):
        return next((t for t in self.tables if t.table_id == table_id), None)


@dataclass(frozen=True, slots=True)
class DungeonImageResult:
    path: str
    image: object


@dataclass(frozen=True, slots=True)
class PlaceCard:
    """One place of the dungeon plan (hall, room, boss, ...) at one difficulty."""
    place: str
    groups: int                                   # encounter rows
    weight: str                                   # sum of written weights ("" when none)
    monsters: tuple[tuple[str, int], ...]         # (label, rows naming it), most named first
    props: tuple[tuple[str, tuple[str, ...]], ...]  # (pool, labels)


_PLACE_POOLS = (("hall", ("hall_curios", "traps", "obstacles")),
    ("room", ("room_curios", "room_treasures", "prison_doors")), ("boss", ()), ("stall", ()), ("named", ()),
    ("secret_room", ("secret_room_treasures",)))


def difficulties(page):
    table = page.table("encounters")
    if table is None:
        return ()
    i = table.column("difficulty")
    return tuple(sorted({r.cells[i] for r in table.rows if r.cells[i]}, key=lambda v: (not v.isdigit(), int(v) if v.isdigit() else 0, v)))


def place_cards(page, difficulty=None):
    """Group the written spawn rows by place. Counts and sums only; no spawn odds are computed."""
    enc, props = page.table("encounters"), page.table("props")
    cards = []
    for place, pools in _PLACE_POOLS:
        rows = [r for r in enc.rows if r.cells[enc.column("kind")] == place
            and (not difficulty or r.cells[enc.column("difficulty")] == difficulty)] if enc else []
        counts = {}
        total, weighted = 0.0, False
        for r in rows:
            for label in dict.fromkeys(x for x in r.cells[enc.column("monsters")].split(" + ") if x):
                counts[label] = counts.get(label, 0) + 1
            try:
                total += float(r.cells[enc.column("weight")])
                weighted = True
            except ValueError:
                pass
        found = tuple((pool, tuple(r.cells[props.column("prop")] for r in props.rows
            if r.cells[props.column("pool")] == pool)) for pool in pools) if props else ()
        found = tuple(x for x in found if x[1])
        if rows or found:
            cards.append(PlaceCard(place, len(rows), f"{total:g}" if weighted else "",
                tuple(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))), found))
    return tuple(cards)
