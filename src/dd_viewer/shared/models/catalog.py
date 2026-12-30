"""Catalog (V1 viewer breadth): pure category specs and read projections.

One catalog screen serves every non-hero category (trinkets, monsters, dungeons, town
buildings, curios, quirks, diseases). A category names its record entity types, the observed
localization key pattern for its display name, and the screen route that opens it.
Projections carry exact RecordRefs; text values are kept as written in the source files.
"""
from dataclasses import dataclass, field
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.address import Address


@dataclass(frozen=True, slots=True)
class CatalogCategory:
    category_id: str
    route_id: str
    entity_types: tuple[str, ...]
    name_key: str | None            # e.g. "str_monstername_{id}"; None = DataID only
    description_key: str | None = None
    ko: str = ""
    en: str = ""
    image_path: str | None = None    # source-relative static icon path pattern, e.g. "...{id}.png"

    def name_for(self, data_id):
        return self.name_key.format(id=data_id) if self.name_key else None

    def description_for(self, data_id):
        return self.description_key.format(id=data_id) if self.description_key else None

    def label(self, language):
        return self.ko if language == "koreana" else self.en


# Name keys observed in the user's install copy (localization/*.string_table.xml, 2026-12-21).
CATEGORIES = (
    CatalogCategory("trinket", "codex.trinket", ("trinket",), "str_inventory_title_trinket{id}",
        "str_inventory_description_trinket{id}", "장신구", "Trinkets",
        image_path="panels/icons_equip/trinket/inv_trinket+{id}.png"),
    CatalogCategory("monster", "monster.list", ("monster",), "str_monstername_{id}", None, "몬스터", "Monsters"),
    CatalogCategory("dungeon", "dungeon.list", ("dungeon", "dungeon_mash", "dungeon_props"), "dungeon_name_{id}",
        None, "던전", "Dungeons"),
    CatalogCategory("building", "hamlet.list", ("town_building",), "town_name_{id}", None, "마을 건물", "Town Buildings"),
    CatalogCategory("quirk", "codex.quirk", ("quirk",), "str_quirk_name_{id}", "str_quirk_description_{id}", "기벽", "Quirks"),
    CatalogCategory("curio", "curio.list", ("curio",), "str_curio_title_{id}", "str_curio_content_{id}", "골동품", "Curios"),
    CatalogCategory("effect", "codex.effect", ("effect",), None, None, "효과", "Effects"),
    CatalogCategory("buff", "codex.buff", ("buff",), None, None, "버프 / 디버프", "Buffs / Debuffs"),
    CatalogCategory("disease", "codex.disease", ("disease",), "str_quirk_name_{id}", "str_quirk_description_{id}", "질병", "Diseases"),
)
def _module_categories():
    """Catalog categories declared by screen modules (dd_viewer.modules), as plain dicts."""
    from dd_viewer.modules import modules
    return tuple(CatalogCategory(**d) for m in modules() for d in m.categories)


CATEGORIES = CATEGORIES + _module_categories()
CATEGORY_BY_ID = {c.category_id: c for c in CATEGORIES}
CATEGORY_BY_ROUTE = {c.route_id: c for c in CATEGORIES}
CATEGORY_BY_ENTITY = {e: c for c in CATEGORIES for e in c.entity_types}
MAX_TEXT = 128
MAX_ITEMS = 5000   # base game alone has 2,019 buffs


def record_address(category_id, data_id, source_id=None):
    """Internal address of one catalog record (?id=, optional ?source=)."""
    category = CATEGORY_BY_ID[category_id]
    params = (("id", data_id),) + ((("source", str(source_id)),) if source_id is not None else ())
    return Address(category.route_id, params).format()


def search_address(category_id, text):
    return Address(CATEGORY_BY_ID[category_id].route_id, (("q", text),)).format()


def category_for_scope(scope):
    """Query scope "catalog.<category>" → category, else None."""
    if isinstance(scope, str) and scope.startswith("catalog."):
        return CATEGORY_BY_ID.get(scope[len("catalog."):])
    return None


@dataclass(frozen=True, slots=True)
class CatalogItem:
    category_id: str
    ref: RecordRef
    data_id: str
    name: str                      # localized name, or DataID when no entry exists
    name_status: str               # "OK" | "FALLBACK_SOURCE" | "FILE_TITLE" | "MISSING"
    summary: str                   # one short line of key facts
    source_label: str
    note: str | None = None        # what a list writes under the name; None = the summary
    facts: tuple[tuple[str, str], ...] = ()   # (column id, value): facts a list shows in columns of their own


@dataclass(frozen=True, slots=True)
class CatalogList:
    category_id: str
    items: tuple[CatalogItem, ...]
    index_revision: int
    total: int
    truncated: bool = False


@dataclass(frozen=True, slots=True)
class CatalogLink:
    """A button to another screen. ``address`` is the internal dd1:// address; never shown."""
    label: str
    address: str
    category_id: str | None = None
    data_id: str | None = None


@dataclass(frozen=True, slots=True)
class CatalogSection:
    title_key: str                                  # UI string key
    rows: tuple[tuple[str, str], ...] = ()          # (label, value) as written
    links: tuple[CatalogLink, ...] = ()
    note_key: str | None = None


@dataclass(frozen=True, slots=True)
class CatalogDetail:
    category_id: str
    ref: RecordRef
    data_id: str
    name: str
    name_status: str
    description: str | None
    source_label: str
    sections: tuple[CatalogSection, ...]
    files: tuple[str, ...]
    index_revision: int
    other_sources: tuple[CatalogLink, ...] = field(default=())
    image: object = None             # HeroImage-shaped static icon (role "ICON"), attached by the runtime
    image_path: str | None = None
