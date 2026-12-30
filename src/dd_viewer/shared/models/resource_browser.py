"""Resource Manager > resource browser (CR-V2-RES-001, S01/S02): pure row and detail projections.

One row is one committed file of one registered source. Groups follow the file extension only.
``issue`` describes what the committed inventory shows (a texture an atlas names was not found);
it is not a verdict about whether the game can load the file.
"""
from dataclasses import dataclass, field
from uuid import UUID
from dd_viewer.shared.models.address import Address, MAX_LENGTH
from dd_viewer.shared.models.catalog import CatalogLink, CatalogSection

ROUTE = "tools.resource_manager"
LIST_SCOPE = "resource.list"
DETAIL_SCOPE = "resource.detail"
MEDIA_SCOPE = "resource.media"
FILES_SCOPE = "resource.files"
GROUPS = ("IMAGE", "ANIMATION", "MEDIA", "TEXT", "FONT", "LAYOUT", "DATA", "OTHER")
# What this program can do with the file today.
SUPPORT = ("PREVIEW", "PLAY", "METADATA", "RECORDS", "TRANSLATION", "LIST_ONLY")
ISSUES = ("PAGE_NOT_FOUND", "ATLAS_NOT_FOUND", "UNREADABLE", "UNSUPPORTED_VERSION")
MAX_ROWS = 1000
MAX_TEXT = 128
MAX_LINKS = 40
MAX_MEDIA_BYTES = 256 * 1024 * 1024
MAX_PICKED, MAX_PICKED_BYTES = 500, 64 * 1024 * 1024      # files copied into a book at once
VIDEO_SUFFIXES = (".ogv", ".mp4", ".webm")
PLAYABLE = (".ogg", ".wav", ".mp3") + VIDEO_SUFFIXES      # .bank/.fsb (FMOD) and Bink are not decoded

_SUFFIX_GROUPS = (
    (".layout.darkest", "LAYOUT"), (".colours.darkest", "LAYOUT"),
    (".string_table.xml", "TEXT"), (".loc2", "TEXT"), (".loc", "TEXT"),
    (".png", "IMAGE"), (".jpg", "IMAGE"), (".jpeg", "IMAGE"), (".tga", "IMAGE"), (".dds", "IMAGE"),
    (".skel", "ANIMATION"), (".atlas", "ANIMATION"),
    (".bank", "MEDIA"), (".fsb", "MEDIA"), (".ogg", "MEDIA"), (".wav", "MEDIA"), (".mp3", "MEDIA"),
    (".bik", "MEDIA"), (".bk2", "MEDIA"), (".mp4", "MEDIA"), (".webm", "MEDIA"), (".ogv", "MEDIA"),
    (".fnt", "FONT"), (".ttf", "FONT"), (".otf", "FONT"),
    (".darkest", "DATA"), (".json", "DATA"), (".csv", "DATA"), (".xml", "DATA"), (".txt", "DATA"),
)


def group_of(path):
    name = path.casefold()
    return next((group for suffix, group in _SUFFIX_GROUPS if name.endswith(suffix)), "OTHER")


# Areas of the Resource Manager; "" is every file.
AREAS = ("", "image", "media", "ui", "animation")
_AREA_GROUPS = {"image": ("IMAGE",), "media": ("MEDIA",), "ui": ("LAYOUT",), "animation": ("ANIMATION",)}
_AREA_FOLDERS = {"ui": ("panels/", "cursors/", "overlays/"), "animation": ("fx/",)}


def in_area(path, group, area):
    return not area or group in _AREA_GROUPS[area] or path.casefold().startswith(_AREA_FOLDERS.get(area, "\0"))


# The six menus a file belongs to, by the folders it is in. The first folder from the left that says so counts, so
# files under dlc/<name>/ or modes/<name>/ are found too. Shared panels, fonts, texts and the like belong to none.
CATEGORIES = ("hero", "monster", "curio", "dungeon", "hamlet", "codex")
_CATEGORY_FOLDERS = {
    "heroes": "hero", "raid/camping": "hero", "shared/party_name": "hero", "campaign/roster": "hero",
    "monsters": "monster", "raid/ai": "monster", "curios": "curio", "panels/icons_curio_tracker": "curio",
    "dungeons": "dungeon", "maps": "dungeon", "props": "dungeon", "campaign/quest": "dungeon", "panels/icons_map": "dungeon",
    "campaign/town": "hamlet", "campaign/town_events": "hamlet", "campaign/estate": "hamlet", "campaign/heirloom_exchange": "hamlet",
    "upgrades/building": "hamlet",
    "trinkets": "codex", "shared/trinket": "codex", "shared/quirk": "codex", "shared/trait": "codex", "shared/buffs": "codex",
    "effects": "codex", "inventory": "codex", "campaign/provision": "codex", "panels/icons_equip": "codex", "audio": "codex", "video": "codex",
}


def category_of(path):
    folders = path.casefold().split("/")[:-1]
    for i, name in enumerate(folders):
        if name == "props" and "curios" in folders[i + 1:]:
            return "curio"                  # props/<dungeon>/curios/<sprite> holds the pictures of a curio
        found = _CATEGORY_FOLDERS.get("/".join(folders[i:i + 2])) or _CATEGORY_FOLDERS.get(name)
        if found:
            return found
        if name == "fx" and folders[i + 1:] and folders[i + 1].startswith(("town_", "estate_")):
            return "hamlet"
    return ""


def support_of(path, has_records=False):
    name = path.casefold()
    if name.endswith(".png"):
        return "PREVIEW"
    if name.endswith(PLAYABLE):
        return "PLAY"
    if name.endswith((".skel", ".atlas")):
        return "METADATA"
    if name.endswith(".string_table.xml"):
        return "TRANSLATION"
    return "RECORDS" if has_records else "LIST_ONLY"


def top_folder(path):
    return path.split("/", 1)[0] if "/" in path else ""


def resource_address(path, source_id=None):
    """Internal address of one file, or None when it would exceed the address length limit."""
    params = (("path", path),) + ((("source", str(source_id)),) if source_id is not None else ())
    text = Address(ROUTE, params).format()
    return text if len(text) <= MAX_LENGTH else None


@dataclass(frozen=True, slots=True)
class ResourceRow:
    source_id: UUID
    source_label: str
    path: str
    group: str
    size_bytes: int
    dimensions: tuple[int, int] | None = None
    issue: str | None = None
    same_path: int = 0              # other registered sources that hold a file at this path


@dataclass(frozen=True, slots=True)
class ResourcePage:
    rows: tuple[ResourceRow, ...]
    total: int                                 # rows matching every filter
    counts: tuple[tuple[str, int], ...]        # group -> files in scope (before group/folder/text filters)
    folders: tuple[str, ...]
    categories: tuple[tuple[str, int], ...]    # menu -> files in scope, like counts
    files_total: int
    issues_total: int
    offset: int
    index_revision: int
    truncated: bool = False


@dataclass(frozen=True, slots=True)
class ResourceMedia:
    """The bytes of one sound or video, equal to the committed file."""
    source_id: UUID
    path: str
    data: bytes = field(repr=False)

    @property
    def video(self):
        return self.path.casefold().endswith(VIDEO_SUFFIXES)


@dataclass(frozen=True, slots=True)
class ResourceFiles:
    """Exact bytes of the chosen files, and the paths that could not be read as registered."""
    files: tuple[tuple[str, bytes], ...] = field(repr=False)
    failed: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ResourceDetail:
    row: ResourceRow
    support: str
    sections: tuple[CatalogSection, ...]
    index_revision: int
    links: tuple[CatalogLink, ...] = field(default=())   # screens that use this file
    image: object = None                                 # HeroImage-shaped PNG preview (runtime attaches it)
