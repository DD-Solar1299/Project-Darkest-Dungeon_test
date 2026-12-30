"""Monster category (requirement 1, REQ-MON-001 MON-001~005): pure projections for the
monster viewer, build, codex, skin and settings screens.

Values are kept as written in the source files. A relation exists only where a file names
it (mash groups, declared class ids); nothing here is a computed game result.
"""
from dataclasses import dataclass, field
import re

from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.identity import RecordRef

ROUTE_LIST = "monster.list"
ROUTES = ("monster.viewer", "monster.build", "monster.codex", "monster.skin", "monster.settings")

CORE_STATS = ("hp", "def", "prot", "spd")
RESISTS = ("stun_resist", "poison_resist", "bleed_resist", "debuff_resist", "move_resist")
SKILL_FIELDS = ("type", "atk", "dmg", "crit", "launch", "target", "move")
MAX_TEXT = 128


def monster_address(route, data_id, source_id=None):
    params = (("id", data_id),) + ((("source", str(source_id)),) if source_id is not None else ())
    return Address(route, params).format()


@dataclass(frozen=True, slots=True)
class Ranks:
    """A rank string as written ("~12", "@1234", "43", "") split into its parts.

    ``~`` was observed on skills that hit every listed rank and ``@`` on skills aimed at the
    user's own side; they are reported as marks, not applied as rules.
    """
    text: str
    ranks: tuple[int, ...]
    all_ranks: bool = False
    own_side: bool = False
    readable: bool = True


_RANKS = re.compile(r"([~@?]*)([1-4]*)")


def read_ranks(text):
    text = (text or "").strip()
    found = _RANKS.fullmatch(text)
    if found is None:
        return Ranks(text, (), readable=False)
    marks, digits = found.groups()
    return Ranks(text, tuple(sorted({int(d) for d in digits})), "~" in marks, "@" in marks, "?" not in marks)


@dataclass(frozen=True, slots=True)
class MonsterRow:
    ref: RecordRef
    data_id: str
    name: str
    name_status: str                  # OK | FALLBACK_SOURCE | MISSING
    species: str
    size: str
    enemy_types: tuple[str, ...]
    boss: str                         # "" | "tag" | "mash" | "tag+mash": where the file says boss
    stats: tuple[tuple[str, str], ...]
    dungeons: tuple[str, ...]
    source_label: str
    mode: str = ""                    # modes/<mode>/ folder the definition sits in


@dataclass(frozen=True, slots=True)
class MonsterFacets:
    species: tuple[str, ...] = ()
    enemy_types: tuple[str, ...] = ()
    dungeons: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class MonsterList:
    rows: tuple[MonsterRow, ...]
    facets: MonsterFacets
    total: int
    index_revision: int


@dataclass(frozen=True, slots=True)
class MonsterEffect:
    data_id: str
    found: bool                       # a definition exists in the allowed sources
    facts: tuple[tuple[str, str], ...] = ()   # effect fields as written
    source_label: str = ""


@dataclass(frozen=True, slots=True)
class MonsterSkill:
    data_id: str
    values: tuple[tuple[str, str], ...]
    launch: Ranks
    target: Ranks
    effects: tuple[MonsterEffect, ...]
    art: tuple[tuple[str, str], ...] = ()     # .anim/.fx names from the art file
    name: str = ""                            # text the game shows, "" when none is registered


@dataclass(frozen=True, slots=True)
class MonsterLink:
    label: str
    address: str                      # internal, never shown to the user


@dataclass(frozen=True, slots=True)
class MonsterImage:
    """One PNG that belongs to the monster folder. ``file`` is exact; bytes are read on request."""
    file: FileRef
    dimensions: tuple[int, int] | None


@dataclass(frozen=True, slots=True)
class MonsterDetail:
    row: MonsterRow
    names: tuple[tuple[str, str], ...]        # (language, text) entries that exist
    skills: tuple[MonsterSkill, ...]
    traits: tuple[tuple[str, str], ...]       # other declarations: (line name, fields as written)
    brain: str
    ai: tuple[tuple[str, str], ...]           # brain definition flattened, as written
    ai_status: str                            # OK | NONE | NOT_FOUND | NOT_READ
    links: tuple[MonsterLink, ...]            # monsters this definition names
    dungeon_links: tuple[MonsterLink, ...]
    siblings: tuple[MonsterLink, ...]         # other variants of the species
    other_sources: tuple[MonsterLink, ...]
    files: tuple[str, ...]
    raw: tuple[str, ...]
    image: MonsterImage | None
    index_revision: int


@dataclass(frozen=True, slots=True)
class Encounter:
    """One group line of a mash file."""
    dungeon: str
    file: str
    slot: str
    chance: str
    share: str                        # weight / sum of the same slot in the same file, or ""
    monsters: tuple[str, ...]
    conditional: bool
    source_label: str


@dataclass(frozen=True, slots=True)
class MonsterBuild:
    row: MonsterRow
    columns: tuple[MonsterRow, ...]           # compared monsters, this one first
    stats: tuple[tuple[str, tuple[str, ...]], ...]    # stat -> value per column
    skills: tuple[tuple[str, tuple[str, ...]], ...]   # skill id -> facts per column
    launch_counts: tuple[int, ...]            # skills usable from rank 1..4 (this monster)
    target_counts: tuple[int, ...]            # skills that can reach hero rank 1..4
    encounters: tuple[Encounter, ...]
    companions: tuple[tuple[str, int], ...]   # monsters named in the same groups, by group count
    index_revision: int


@dataclass(frozen=True, slots=True)
class CodexGroup:
    key: str
    rows: tuple[MonsterRow, ...]


@dataclass(frozen=True, slots=True)
class MonsterCodex:
    group_by: str                     # species | dungeon | enemy_type
    groups: tuple[CodexGroup, ...]
    ungrouped: int                    # monsters without a value for this grouping
    total: int
    index_revision: int


@dataclass(frozen=True, slots=True)
class SkinFile:
    file: FileRef
    kind: str                         # PNG | ATLAS | SKEL
    place: str                        # variant | shared | other_variant
    detail: str                       # dimensions, atlas page check or header version
    replaces: tuple[str, ...]         # other sources that hold the same path


@dataclass(frozen=True, slots=True)
class MonsterSkin:
    row: MonsterRow
    files: tuple[SkinFile, ...]
    index_revision: int


@dataclass(frozen=True, slots=True)
class DraftResource:
    path: str
    data: bytes = field(repr=False)


@dataclass(frozen=True, slots=True)
class MonsterDraftSource:
    """Texts the settings screen edits. The files themselves stay read-only."""
    row: MonsterRow
    name: str
    info_path: str
    info_text: str = field(repr=False)
    art_path: str
    art_text: str = field(repr=False)
    known_ids: frozenset[str]                 # monster and species ids already used
    dungeons: tuple[str, ...]
    resources: tuple[DraftResource, ...]      # only when borrowing art was requested
    resource_note: str                        # "" | "too_large" | "unreadable"
    source_roots: tuple[str, ...] = field(repr=False)
    index_revision: int


@dataclass(frozen=True, slots=True)
class MonsterEdit:
    """One value to change in the definition text."""
    line: str                                 # stats | skill | initiative | display
    field: str
    value: str                                # effect: one name per line; others as it should be written
    skill: str | None = None


@dataclass(frozen=True, slots=True)
class MashEntry:
    dungeon: str
    level: str                                # number in the mash file name
    slot: str
    chance: str
    monsters: tuple[str, ...]                 # "" stands for the new monster
