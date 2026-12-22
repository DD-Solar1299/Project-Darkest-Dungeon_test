"""Hamlet (town) screens: read projections shared by the panel, the API and MCP.

Kinds: ``town`` (one source's town files as a whole), ``building``, ``district``, ``event``.
A record is one (kind, data_id, source): when a mod repeats a base ID both are listed, no
winner is chosen. Values are kept as written in the files. Row labels that start with
``alpha.hamlet.`` are UI string keys; every other label is a field name from the file.
"""
from dataclasses import dataclass
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.catalog import CatalogLink, CatalogSection

SCREENS = ("list", "viewer", "build", "codex", "skin", "settings")
ROUTES = tuple("hamlet." + s for s in SCREENS)
KINDS = ("town", "building", "district", "event")
KINDS_BY_SCREEN = {"list": ("building",), "viewer": KINDS, "build": KINDS, "codex": KINDS, "skin": KINDS,
                   "settings": ("building", "district", "event")}
TOWN_ID = "town"
MAX_TEXT = 128


def hamlet_address(screen, kind=None, data_id=None, source_id=None, q=None, path=None):
    params = ()
    if data_id is not None:
        params = ((("kind", kind),) if kind else ()) + (("id", data_id),) + \
            ((("source", str(source_id)),) if source_id is not None else ()) + ((("path", path),) if path else ())
    elif q:
        params = (("q", q),)
    return Address("hamlet." + screen, params).format()


@dataclass(frozen=True, slots=True)
class HamletItem:
    kind: str
    data_id: str
    source_id: str
    source_label: str
    name: str
    name_status: str               # OK | FALLBACK_SOURCE | MISSING
    context: str                   # "" | "dlc/..." | "modes/..." folder the file sits in
    summary: tuple[tuple[str, str], ...]
    path: str


@dataclass(frozen=True, slots=True)
class HamletList:
    screen: str
    items: tuple[HamletItem, ...]
    total: int
    index_revision: int


@dataclass(frozen=True, slots=True)
class HamletImage:
    group: str                     # UI string key of the image group
    path: str
    source_label: str
    image: object = None           # HeroImage
    base_state: str = ""           # "" | "same" | "changed" (base game has the same path)
    base_image: object = None      # HeroImage of the base file when it differs


@dataclass(frozen=True, slots=True)
class MapBox:
    building_id: str
    name: str
    x: float
    y: float
    w: float
    h: float
    known: bool                    # a building definition with this ID exists in the read sources


@dataclass(frozen=True, slots=True)
class HamletMap:
    """Approximate 1920x1080 town picture: click boxes computed from pos3d / bbox values."""
    boxes: tuple[MapBox, ...]
    background: object = None      # HeroImage
    background_path: str = ""
    layout_path: str = ""
    layout_source: str = ""
    borrowed: bool = False         # layout or background came from another source
    width: int = 1920
    height: int = 1080


@dataclass(frozen=True, slots=True)
class HamletDocument:
    """Exact file text for the raw view and the settings screen."""
    path: str
    text: str
    pointer: tuple = ()            # where the record sits in the JSON document; () = whole file
    source_label: str = ""


@dataclass(frozen=True, slots=True)
class HamletDetail:
    screen: str
    item: HamletItem
    description: str | None
    sections: tuple[CatalogSection, ...]
    files: tuple[str, ...]
    warnings: tuple[tuple[str, str], ...]      # (UI string key, detail)
    index_revision: int
    links: tuple[CatalogLink, ...] = ()
    other_sources: tuple[CatalogLink, ...] = ()
    images: tuple[HamletImage, ...] = ()
    images_total: int = 0
    town_map: HamletMap | None = None
    documents: tuple[HamletDocument, ...] = ()
    known: tuple[tuple[str, tuple[str, ...]], ...] = ()   # settings: IDs seen in the read sources
