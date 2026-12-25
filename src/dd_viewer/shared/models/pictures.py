"""Small pictures for the rows of a list (read scope ``pictures``)."""
from dataclasses import dataclass

KINDS = ("monster", "curio", "trinket", "item", "building", "district", "event", "dungeon")
MAX_KEYS = 24           # rows asked for in one read
SIZE = 96               # longest side of a finished picture


@dataclass(frozen=True, slots=True)
class PictureKey:
    """One record: its kind, the source (id as text) and the DataID."""
    kind: str
    source_id: str
    data_id: str


@dataclass(frozen=True, slots=True)
class Pictures:
    items: tuple            # ((PictureKey, HeroImage or None when the files hold no usable picture), ...)
    index_revision: int
