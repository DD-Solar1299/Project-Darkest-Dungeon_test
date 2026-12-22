"""Resource Manager > saved copy > skins (CR-V2-RES-001 R004): picture sets of one saved copy.

A hero skin is the folder ``heroes/<id>/<id>_<letter>``; the letter is its slot. Other content has
no slots, so its folder is listed as one set of images that can only be recoloured as a whole.
"""
from dataclasses import dataclass, field
from string import ascii_uppercase
from uuid import UUID
from dd_viewer.shared.models.hero_images import HeroImage

SLOTS = tuple(ascii_uppercase)
ORIGINAL_SLOTS = SLOTS[:4]                  # letters the game's own heroes use
KINDS = ("HERO", "MONSTER", "CURIO", "DUNGEON", "TOWN")
SKIN_ACTIONS = ("ADD", "COPY", "MOVE", "SWAP", "RECOLOUR", "REMOVE")
# Shown to the user before the change; none of them blocks it.
SKIN_WARNINGS = ("ORIGINAL_SLOT", "SLOT_UNVERIFIED", "MISSING_FILES", "OWN_ANIMATION", "LEFT_OUT", "SLOT_NAMED",
    "NOT_RECOLOURED")


@dataclass(frozen=True, slots=True)
class SkinSet:
    kind: str
    folder: str                             # path inside the copy; identifies the set
    owner: str                              # hero, monster, ... id
    slot: str | None                        # hero skins only
    files: int
    images: int
    size_bytes: int
    picture: str | None = None              # path of the image that stands for the set
    image: HeroImage | None = field(default=None, repr=False)
    missing: tuple[str, ...] = ()           # files another skin of this hero in the copy has


@dataclass(frozen=True, slots=True)
class SkinsView:
    copy_id: UUID
    token: str
    sets: tuple[SkinSet, ...]

    def used_slots(self, hero):
        return frozenset(s.slot.upper() for s in self.sets if s.slot and s.owner.casefold() == hero.casefold())


@dataclass(frozen=True, slots=True)
class SkinFolder:
    """What a folder the user picked looks like, before anything is copied."""
    path: str
    hero: str | None                        # from the folder name <id>_<letter>, else unknown
    slot: str | None
    files: int
    size_bytes: int


@dataclass(frozen=True, slots=True)
class SkinChange:
    """A checked change of a whole skin. ``files`` is exactly what applying it will store."""
    action: str
    copy_id: UUID
    token: str | None                       # None: a new copy that starts with this skin
    folder: str
    target: str | None = None               # folder after ADD, COPY, MOVE and SWAP
    count: int = 0                          # files written, moved or removed
    warnings: tuple[tuple[str, tuple[str, ...]], ...] = ()      # (SKIN_WARNINGS value, names)
    files: tuple = field(default=(), repr=False)
