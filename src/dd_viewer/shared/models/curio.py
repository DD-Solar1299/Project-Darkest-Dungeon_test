"""Curio screens (list, viewer, codex, skin, settings): pure block reader and projections.

A curio is one block of ``*curio_type_library.csv`` (observed layout, 60 of 60 base blocks):

    start row    [1] number, [2] title, [4] alignment
    header row   [2] "ID STRING", [4] "RESULT TYPES", [5] "WEIGHT", [6] "% CHANCE" ...
    result rows  [2]/[3] ID, region, full-curio flag and tags; [4] kind, [5] weight, [6] % text,
                 [7..15] three times (result, weight, % text), [16] tracker id, [17] text, [18] notes
    item header  [2] "Item Interactions"
    item rows    [4] item id, [5] result kind, [7..18] as above

Three numbers stay separate everywhere: the weight of a result kind, the weight of one result
inside that kind, and a loot table's own entry weights. For Loot the inner number is a draw
count ("<- # Draws"), not a weight. Shares are only the arithmetic weight / sum; whether the
engine changes them (quirks, afflictions, camping) is not claimed.
"""
from dataclasses import dataclass, field

from dd_viewer.shared.models.identity import RecordRef

LIST, VIEWER, CODEX, SKIN, SETTINGS = "curio.list", "curio.viewer", "curio.codex", "curio.skin", "curio.settings"
ROUTES = (LIST, VIEWER, CODEX, SKIN, SETTINGS)
RESULT_KINDS = ("Nothing", "Loot", "Quirk", "Effect", "Purge", "Scouting", "Teleport", "Disease", "Summon")
COLUMNS = 19
NUMBER, LABEL, LABEL2, KIND, WEIGHT, CHANCE, OUTCOME, TRACKER, STRING, NOTES = 1, 2, 3, 4, 5, 6, 7, 16, 17, 18
OUTCOME_SLOTS = 3
DRAWS = "<- # Draws"
QUIRK_WORDS = ("positive", "negative")      # observed instead of an exact quirk id
DISEASE_WORDS = ("random",)
LOOT_WORDS = ("Nothing",)
_LABELS = {"ID STRING": "id", "REGION FOUND": "region", "FULL CURIO?": "full", "TAGS": "tags"}
_EMPTY = ("", "N/A")


def cell(row, i):
    return row[i].strip() if i < len(row) else ""


def number(text):
    """Finite non-negative number as written, else None."""
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    return value if 0 <= value < float("inf") else None


@dataclass(frozen=True, slots=True)
class BlockRow:
    index: int                                   # position inside the block (0 = start row)
    kind: str
    weight: str                                  # result kind weight; "" for item rows
    chance: str
    outcomes: tuple[tuple[str, str, str], ...]   # (result, weight or draws, % text)
    tracker: str
    text: str
    notes: str
    item: str | None = None


@dataclass(frozen=True, slots=True)
class CurioBlock:
    curio_id: str
    title: str
    alignment: str
    regions: tuple[str, ...]
    full: str
    tags: tuple[str, ...]
    results: tuple[BlockRow, ...]                # rows that carry a weight, a % or an outcome
    items: tuple[BlockRow, ...]
    rows: tuple[tuple[str, ...], ...] = field(repr=False, default=())


def read_outcomes(row):
    found = []
    for i in range(OUTCOME_SLOTS):
        at = OUTCOME + 3 * i
        if cell(row, at) not in _EMPTY:
            found.append((cell(row, at), cell(row, at + 1), cell(row, at + 2)))
    return tuple(found)


def read_block(rows):
    """Rows of one block (start row first) → CurioBlock."""
    rows = tuple(tuple(r) for r in rows)
    head = {"id": [], "region": [], "full": [], "tags": []}
    results, items, label, in_items = [], [], None, False
    for index, row in enumerate(rows[1:], 1):
        first, second, kind = cell(row, LABEL), cell(row, LABEL2), cell(row, KIND)
        if first == "Item Interactions":
            in_items, label = True, None
            continue
        if first in _LABELS:
            label = _LABELS[first]
        elif first or second:
            if label:
                # Tags use two columns ("Treasure", "All"); the other labels use one.
                head[label].extend(v for v in ((first, second) if label == "tags" else (first,)) if v)
        else:
            label = None
        if index == 1 and kind == "RESULT TYPES" or not kind:
            continue
        rest = (read_outcomes(row), cell(row, TRACKER), cell(row, STRING), cell(row, NOTES))
        if in_items:
            if cell(row, WEIGHT):
                items.append(BlockRow(index, cell(row, WEIGHT), "", "", *rest, item=kind))
        elif cell(row, WEIGHT) or cell(row, CHANCE) or rest[0]:
            results.append(BlockRow(index, kind, cell(row, WEIGHT), cell(row, CHANCE), *rest))
    start = rows[0] if rows else ()
    return CurioBlock((head["id"] or [""])[0], cell(start, LABEL), cell(start, KIND), tuple(head["region"]),
        (head["full"] or [""])[0], tuple(dict.fromkeys(head["tags"])), tuple(results), tuple(items), rows)


def split_library(rows):
    """Library rows → (prologue rows, [block rows, ...])."""
    # The number can be missing (Crimson Court key chests); the "ID STRING" row below also marks a start.
    starts = [i for i, r in enumerate(rows) if cell(r, LABEL) and (cell(r, NUMBER).isdigit()
        or i + 1 < len(rows) and cell(rows[i + 1], LABEL) == "ID STRING")]
    if not starts:
        return tuple(rows), []
    return tuple(rows[:starts[0]]), [tuple(rows[a:b]) for a, b in zip(starts, (*starts[1:], len(rows)))]


def loot_table_ids(result):
    """Table ids in a Loot result. Mods join two tables with "&" (observed: "G&DOOMWHEEL_WP")."""
    return tuple(part for part in result.split("&") if part)


def share(weight, weights):
    """weight / sum in percent, or None when any weight is unknown or the sum is zero."""
    values = [number(w) for w in weights]
    own = number(weight)
    total = sum(v for v in values if v is not None)
    return None if own is None or None in values or total <= 0 else own / total * 100


def share_text(value):
    return "" if value is None else f"{value:.2f}%"


def chance_status(written, computed):
    """Compare the % column with weight / sum: MATCH, DIFFERS or NOT_COMPARABLE."""
    value = number(written.rstrip("%")) if written.endswith("%") else None
    if value is None or computed is None:
        return "NOT_COMPARABLE"
    return "MATCH" if abs(value - computed) <= 0.0051 else "DIFFERS"


# ------------------------------------------------------------------ projections

@dataclass(frozen=True, slots=True)
class CurioLink:
    """A button; ``address`` is the internal dd1:// address and is never shown."""
    label: str
    address: str


@dataclass(frozen=True, slots=True)
class CurioCard:
    ref: RecordRef
    data_id: str
    name: str
    name_status: str
    alignment: str
    regions: tuple[str, ...]
    tags: tuple[str, ...]
    kinds: tuple[str, ...]
    items: tuple[str, ...]
    dungeons: tuple[str, ...]
    source_label: str
    places: tuple[str, ...] = ()                           # dungeons, else regions, by the names the game shows


@dataclass(frozen=True, slots=True)
class CurioList:
    items: tuple[CurioCard, ...]
    index_revision: int
    total: int                                             # before filters
    facets: tuple[tuple[str, tuple[str, ...]], ...] = ()   # (filter name, values present)


@dataclass(frozen=True, slots=True)
class CurioOutcome:
    result: str
    weight: str
    chance: str
    share: float | None
    link: CurioLink | None = None
    status: str = "AS_WRITTEN"     # FOUND | NOT_FOUND | SPECIAL | AS_WRITTEN


@dataclass(frozen=True, slots=True)
class CurioResult:
    kind: str
    weight: str
    chance: str
    share: float | None
    chance_status: str
    outcomes: tuple[CurioOutcome, ...]
    text: str
    text_source: str               # "LOCALIZATION" | "FILE" | ""
    tracker: str
    item: str | None = None
    item_name: str | None = None


@dataclass(frozen=True, slots=True)
class CurioLoot:
    table_id: str
    difficulty: str
    dungeon: str
    source_label: str
    path: str
    entries: tuple[tuple[str, str, str], ...]     # (type, target, entry weight)
    shared_with: tuple[CurioLink, ...] = ()       # other curios that name this table


@dataclass(frozen=True, slots=True)
class CurioEffect:
    name: str
    source_label: str
    path: str
    fields: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class CurioQuirk:
    """A quirk or disease whose ``curio_tag`` is one of this curio's tags."""
    quirk_id: str
    tag: str
    chance: str                    # curio_tag_chance as written
    link: CurioLink
    source_label: str


@dataclass(frozen=True, slots=True)
class CurioDetail:
    ref: RecordRef
    data_id: str
    name: str
    name_status: str
    source_label: str
    alignment: str
    regions: tuple[str, ...]
    full: str
    tags: tuple[str, ...]
    results: tuple[CurioResult, ...]
    items: tuple[CurioResult, ...]
    texts: tuple[tuple[str, str], ...]            # (localization key, text)
    props: tuple[tuple[str, str], ...]            # (prop name, sprite)
    dungeons: tuple[CurioLink, ...]
    loot: tuple[CurioLoot, ...]
    effects: tuple[CurioEffect, ...]
    quirks: tuple[CurioQuirk, ...]
    comparison: tuple[tuple[str, str], ...] | None    # None: base record or no base definition
    other_sources: tuple[CurioLink, ...]
    files: tuple[str, ...]
    index_revision: int


@dataclass(frozen=True, slots=True)
class CurioImage:
    prop: str
    sprite: str
    source_label: str
    folder: str
    files: tuple[str, ...]
    pages: tuple[tuple[str, bool], ...]           # atlas page name, is the PNG in this folder
    image: object = None                          # HeroImage-shaped PNG
    status: str = "MISSING"                       # COMPLETE | PARTIAL | MISSING


@dataclass(frozen=True, slots=True)
class CurioSkins:
    ref: RecordRef
    data_id: str
    name: str
    source_label: str
    images: tuple[CurioImage, ...]
    index_revision: int


@dataclass(frozen=True, slots=True)
class CurioSource:
    """Everything the curio mod planner needs, read once from the index."""
    ref: RecordRef
    data_id: str
    source_label: str
    prologue: tuple[tuple[str, ...], ...]
    block: CurioBlock
    prop_header: tuple[str, ...]
    prop: tuple[str, ...]                         # curio_props.csv row that points at this curio
    curio_ids: tuple[str, ...]
    prop_ids: tuple[str, ...]
    quirks: tuple[str, ...]
    diseases: tuple[str, ...]
    effects: tuple[str, ...]
    loot_tables: tuple[str, ...]
    items: tuple[str, ...]
    tags: tuple[str, ...]
    sprites: tuple[str, ...]
    protected: tuple[str, ...] = field(default=(), repr=False)   # registered source folders
    index_revision: int = 0
