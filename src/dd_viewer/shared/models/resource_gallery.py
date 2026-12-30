"""Resource Manager > pictures: the registered pictures as a picture book instead of a file list.

Contents: the six menus (and shared files) → owners (a hero, a monster, a building) → plates. A plate is one
picture the game uses; its looks are the versions of it that were found: other skins of the same owner and
the same picture in other sources. Which source wins in the game is not decided here.
"""
from dataclasses import dataclass, field
import re

from dd_viewer.shared.models.resource_browser import CATEGORIES, category_of

GALLERY_SCOPE = "resource.gallery"
PICTURES_SCOPE = "resource.pictures"
SHARED = "shared"                       # files that belong to none of the six menus
SHELVES = (*CATEGORIES, SHARED)
SECTIONS = ("PORTRAIT", "POSE", "ABILITY", "EQUIP", "ICON", "PICTURE", "EFFECT")
# Fixed names in the game's files, in the order they are shown.
POSES = ("idle", "combat", "walk", "attack", "defend", "investigate", "camp", "heroic", "afflicted", "dead")
NUMBERS = {n: i for i, n in enumerate(("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"), 1)}
MAX_PLATES = 3000                       # of one answer
MAX_LOOKS = 24                          # pictures asked for in one read
SMALL, LARGE = 192, 840                 # longest side of a finished picture

# Folder that holds one folder for each owner, by menu.
_HOLDERS = {"hero": ("heroes",), "monster": ("monsters",), "curio": ("curios",), "dungeon": ("dungeons", "props"),
    "hamlet": ("buildings", "districts", "district"), "codex": ("icons_equip",)}
_SKIN = re.compile(r"(.+)_([a-z])")


def owner_of(path):
    """(menu, owner folder name in small letters) of a file; the owner is "" for loose files of a menu."""
    category = category_of(path) or SHARED
    folders = path.casefold().split("/")[:-1]
    for holder in _HOLDERS.get(category, ()):
        if holder in folders[:-1]:
            return category, folders[folders.index(holder) + 1]
    if category != SHARED:
        return category, ""
    return SHARED, "/".join(folders[:2] if folders[:1] in (["panels"], ["fx"]) else folders[:1])


def section_of(path):
    folders, _, name = path.casefold().rpartition("/")
    if name.endswith((".skel", ".atlas")):
        return "EFFECT" if "fx" in folders.split("/") else "POSE"
    if "portrait" in name:
        return "PORTRAIT"
    if ".ability." in name or "skill" in name:
        return "ABILITY"
    if "icons_equip" in folders or name.startswith("eqp_"):
        return "EQUIP"
    return "ICON" if "icon" in name or "icons" in folders else "PICTURE"


def short_name(path, owner):
    """File name without its extension and the owner's name in front."""
    stem = path.rpartition("/")[2].rpartition(".")[0]
    for start in (owner + ".", owner + "_"):
        if owner and stem.casefold().startswith(start) and len(stem) > len(start):
            stem = stem[len(start):]
    return stem[7:] if stem.casefold().startswith("sprite.") and len(stem) > 7 else stem


def plate_order(plate):
    name = plate.name.casefold()
    first = name.partition("_")[0]
    known = POSES.index(first) if plate.section == "POSE" and first in POSES else NUMBERS.get(name.rpartition(".")[2], len(POSES) + 1)
    return SECTIONS.index(plate.section), known, name, plate.key, plate.skin


def picture_key(path, owner):
    """The same text for every skin of one picture. A DLC's own folders in front are left out:
    dlc/<name>/features/<x>/heroes/<id>/ holds the hero <id> like heroes/<id>/ does."""
    folders = path.casefold().split("/")
    if folders[0] == "dlc":
        holders = {h for names in _HOLDERS.values() for h in names}
        start = next((i for i in range(1, len(folders) - 1) if folders[i] in holders and folders[i + 1] == owner), 0)
        folders = folders[start:]
    skin = skin_of(path, owner)
    return "/".join("*" if skin and name == f"{owner}_{skin.casefold()}" else name for name in folders)


def skin_of(path, owner):
    """Letter of the skin folder ``<owner>_<letter>`` the file is in, or ""."""
    for name in path.casefold().split("/")[:-1]:
        found = _SKIN.fullmatch(name)
        if found and found.group(1) == owner:
            return found.group(2).upper()
    return ""


def to_skin(path, owner, letter):
    """The same file of another skin; unchanged when it is in no skin folder."""
    folders = path.split("/")
    for i, name in enumerate(folders[:-1]):
        found = _SKIN.fullmatch(name.casefold())
        if letter and found and found.group(1) == owner:
            folders[i] = name[:-1] + letter
    return "/".join(folders)


@dataclass(frozen=True, slots=True)
class Look:
    """One version of a picture. ``files``: (source id, path) to draw it, a PNG alone or skeleton, atlas, sheets.

    ``copies``: the files of its own source a mod needs to show it. A skeleton or atlas that equals the base
    game's is left out.
    """
    source_id: str
    source_label: str
    base: bool
    skin: str
    files: tuple[tuple[str, str], ...]
    copies: tuple[tuple[str, str], ...]
    dimensions: tuple[int, int] | None = None
    digest: str = ""                    # SHA-256 of ``path``, to tell which look a book holds

    @property
    def animated(self):
        return len(self.files) > 1

    @property
    def path(self):
        """The PNG: the picture itself, or the first sheet of an animation."""
        return self.files[2 if self.animated else 0][1]


@dataclass(frozen=True, slots=True)
class Plate:
    category: str
    owner: str
    section: str
    key: str                            # the same for every skin of one picture
    name: str                           # file name without owner and extension
    skin: str                           # the skin this plate shows first, "" for all
    looks: tuple[Look, ...]


@dataclass(frozen=True, slots=True)
class Owner:
    category: str
    owner: str
    name: str                           # from the game's texts, "" when there is none
    count: int
    cover: Look


@dataclass(frozen=True, slots=True)
class GalleryPage:
    shelves: tuple[tuple[str, int], ...]        # menu → plates
    owners: tuple[Owner, ...]                   # every owner, sorted by menu and name
    category: str
    owner: str | None                           # None: the owners of the menu are shown, not plates
    plates: tuple[Plate, ...]
    total: int                                  # plates before MAX_PLATES
    index_revision: int


@dataclass(frozen=True, slots=True)
class LookPictures:
    """``items``: (files of the look, HeroImage or None when no picture could be made), as asked."""
    items: tuple = field(repr=False)
