"""Sounds and videos of the game and mods (Resource Manager > sound and video)."""
from dataclasses import dataclass, field
import re
from uuid import UUID

MEDIA_LIST_SCOPE = "resource.media_list"
BANK_SCOPE = "resource.bank"
KINDS = ("VIDEO", "BANK", "SOUND")
VIDEO = (".ogv", ".bik", ".bk2", ".mp4", ".webm")
SOUND = (".ogg", ".wav", ".mp3")
LOAD_WHEN = ("app", "campaign", "dungeon", "heroes", "narration", "raid", "system", "town", "wave_dungeon")
GUID = re.compile(r"\{[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\}")
EVENT = re.compile(r"event:/[^\s\"]+[^\s\"/]")
MAX_SOUNDS = 5000


def kind_of(path):
    name = path.casefold()
    return "VIDEO" if name.endswith(VIDEO) else "BANK" if name.endswith((".bank", ".fsb")) else "SOUND" if name.endswith(SOUND) else None


@dataclass(frozen=True, slots=True)
class MediaRow:
    source_id: UUID
    source_label: str
    path: str
    kind: str
    size_bytes: int
    playable: bool
    lists: tuple[str, ...] = ()             # files that tell the game to load this bank, or a video's subtitles
    others: int = 0                         # the same path in other sources


@dataclass(frozen=True, slots=True)
class SoundEvent:
    """One line of a guid_overrides file: the game's event plays the sound with this GUID."""
    event: str
    guid: str
    when: str
    path: str
    source_label: str


@dataclass(frozen=True, slots=True)
class MediaList:
    rows: tuple[MediaRow, ...]
    events: tuple[SoundEvent, ...]
    unreadable: tuple[str, ...]             # lists that could not be read
    index_revision: int


@dataclass(frozen=True, slots=True)
class BankSound:
    name: str
    seconds: float
    channels: int
    rate: int


@dataclass(frozen=True, slots=True)
class BankContents:
    version: int | None                     # FMOD's number for the bank format
    codec: str
    sounds: tuple[BankSound, ...]
    total: int


@dataclass(frozen=True, slots=True)
class BankAnswer:
    source_id: UUID
    path: str
    bank: BankContents


@dataclass(frozen=True, slots=True)
class MediaCheck:
    """A checked change of the book. ``files`` is exactly what applying it will store."""
    action: str                             # REPLACE, ADD_BANK, EVENT or RESET
    path: str
    copy_id: UUID
    token: str | None                       # None: a new saved copy
    size_bytes: int = 0
    paths: tuple[str, ...] = ()             # files the change writes or takes out
    warnings: tuple[tuple[str, str], ...] = ()    # (key, detail)
    files: tuple = field(default=(), repr=False)
