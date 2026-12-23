"""Animation sets and the effects skills use (Resource Manager > animation and effects).

A set is a skeleton (.skel), its atlas and the pictures the atlas names. An ``*.art.darkest`` file says which
effect sets a skill shows. Nothing is played: the program has no Spine runtime.
"""
from dataclasses import dataclass, field
import re
from uuid import UUID

ANIMATIONS_SCOPE = "resource.animations"
SET_FILES_SCOPE = "resource.set_files"
FX_FIELDS = ("fx", "targfx", "targheadfx", "targchestfx")
OWN_FX = FX_FIELDS[:3]                      # named after a set in the actor's fx folder; chest effects are shared
FX_NAME = re.compile(r"[A-Za-z0-9_]{1,64}")
_ACTOR = re.compile(r"(.*/)?(heroes/[^/]+|monsters/[^/]+)/", re.I)


def actor_of(path):
    """``heroes/<id>`` or ``monsters/<species>`` of a file, else ""."""
    found = _ACTOR.match(path)
    return ((found[1] or "") + found[2]).casefold() if found else ""


def set_name(skel):
    """``smite`` of ``heroes/crusader/fx/crusader.sprite.smite.skel``."""
    stem = skel.rpartition("/")[2][:-len(".skel")]
    return stem.casefold().rpartition(".sprite.")[2] or stem.casefold()


@dataclass(frozen=True, slots=True)
class AnimationSet:
    source_id: UUID
    source_label: str
    skel: str
    atlas: str | None
    pages: tuple[tuple[str, tuple[str, ...]], ...]      # name in the atlas, the files found for it
    version: str
    owners: tuple[tuple[UUID, str], ...] = ()           # every file with its source; a mod may use another source's picture

    @property
    def complete(self):
        return self.atlas is not None and bool(self.pages) and all(found for _, found in self.pages)

    @property
    def files(self):
        return (self.skel, *((self.atlas,) if self.atlas else ()), *(p for _, found in self.pages for p in found))

    @property
    def effect(self):
        return "/fx/" in "/" + self.skel.casefold()


@dataclass(frozen=True, slots=True)
class SkillEffects:
    """One skill line of an art file. ``fields``: the effect names by field, only the ones it has."""
    path: str
    source_id: UUID | None                  # None: from the book
    source_label: str
    skill: str
    anim: str
    fields: tuple[tuple[str, str], ...]

    def get(self, name):
        return dict(self.fields).get(name, "")


@dataclass(frozen=True, slots=True)
class ArtFile:
    source_id: UUID
    source_label: str
    path: str
    raw: bytes = field(repr=False)


@dataclass(frozen=True, slots=True)
class AnimationPage:
    sets: tuple[AnimationSet, ...]
    arts: tuple[ArtFile, ...]
    unreadable: tuple[str, ...]
    index_revision: int


@dataclass(frozen=True, slots=True)
class SetFiles:
    """The bytes of one set. ``pages``: name in the atlas and picture, in atlas order."""
    skel: str
    skel_raw: bytes = field(repr=False)
    atlas_raw: bytes = field(repr=False)
    pages: tuple[tuple[str, bytes], ...] = field(repr=False)


@dataclass(frozen=True, slots=True)
class AnimationChange:
    """A checked change of the book. ``files`` is exactly what applying it will store."""
    action: str                             # REPLACE, EFFECT or RESET
    path: str
    copy_id: UUID
    token: str | None                       # None: a new copy
    paths: tuple[str, ...]                  # files written or taken out
    warnings: tuple[tuple[str, str], ...]
    files: tuple = field(repr=False)
