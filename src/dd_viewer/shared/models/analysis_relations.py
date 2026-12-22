"""Data relation explorer (SDD-V3-DRE-001): pure view models shared by the service and the screen.

A node is one definition name inside one source: (source, entity type, DataID). Two mods that
define the same DataID stay two nodes. Kind (what the reference means), status (how well the
target is known) and direction are independent.
"""
from dataclasses import dataclass
from enum import Enum
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.identity import RecordRef

ROUTE = "analysis.relations"
SCOPE_SEARCH = "analysis.relations.search"
SCOPE_EXPLORE = "analysis.relations.explore"
SCOPE_PROBLEMS = "analysis.relations.problems"
MAX_TEXT = 128
MAX_DEPTH = 6
DEFAULT_DEPTH = 2
MAX_ROWS = 1000
MAX_ITEMS = 300


class RelationKind(str, Enum):
    """V3-DRE-001 kinds. Only kinds backed by a known declaration field are assigned."""
    DEFINITION = "DEFINITION"
    REFERENCE = "REFERENCE"
    OWNERSHIP = "OWNERSHIP"
    REQUIREMENT = "REQUIREMENT"
    TRIGGER = "TRIGGER"
    MODIFIER = "MODIFIER"
    RESOURCE = "RESOURCE"
    LOCALIZATION = "LOCALIZATION"
    REWARD = "REWARD"
    RESTRICTION = "RESTRICTION"
    INTERACTION = "INTERACTION"
    DEPENDENCY = "DEPENDENCY"
    CONFLICT = "CONFLICT"
    UNKNOWN = "UNKNOWN"


class LinkStatus(str, Enum):
    RESOLVED = "RESOLVED"            # exactly one definition in the same source
    AMBIGUOUS = "AMBIGUOUS"          # the same source defines the name more than once
    CROSS_SOURCE = "CROSS_SOURCE"    # defined only in other selected sources: candidate, not a verdict
    ALIAS = "ALIAS"                  # the name matches a species or prop name instead of a DataID
    MISSING = "MISSING"              # the original game and every selected source were read, no definition
    UNKNOWN = "UNKNOWN"              # cannot tell: kind not indexed, source not fully read, or no original game


class RowMark(str, Enum):
    NONE = "NONE"
    CYCLE = "CYCLE"                  # already an ancestor on this path; not an error by itself
    SEEN = "SEEN"                    # expanded elsewhere in the same tree
    DEPTH_LIMIT = "DEPTH_LIMIT"      # has further links beyond the chosen depth


KINDS_IN_USE = (RelationKind.OWNERSHIP, RelationKind.TRIGGER, RelationKind.MODIFIER, RelationKind.REQUIREMENT,
    RelationKind.RESTRICTION, RelationKind.INTERACTION, RelationKind.REFERENCE, RelationKind.UNKNOWN)


@dataclass(frozen=True, slots=True)
class RelationNode:
    entity_type: str
    data_id: str
    name: str                                   # localized name, else the DataID
    ref: RecordRef | None = None                # None = no definition was found
    source_label: str = ""
    address: str | None = None                  # another screen that shows this record
    also_in: tuple[str, ...] = ()               # other sources defining the same name

    @property
    def explore_address(self):
        if self.ref is None:
            return None
        return Address(ROUTE, (("type", self.entity_type), ("id", self.data_id), ("source", str(self.ref.source_id)))).format()


@dataclass(frozen=True, slots=True)
class RelationRow:
    """One tree row, parents before children. ``parent`` is an index into the row tuple (-1 = root)."""
    parent: int
    depth: int
    incoming: bool
    node: RelationNode
    kind: RelationKind
    status: LinkStatus
    mark: RowMark
    confirmed: bool                             # every link from the root to here is RESOLVED
    matches: bool                               # False = kept only to show the path to a match
    evidence_file: str
    evidence_span: str
    evidence_count: int = 1


@dataclass(frozen=True, slots=True)
class RelationTree:
    root: RelationNode
    rows: tuple[RelationRow, ...]
    depth: int
    direct: int                                 # distinct records one step away
    indirect: int
    unconfirmed: int
    unresolved: int
    hidden: int                                 # rows removed by the kind/status filter
    depth_limited: int                          # rows whose further links were not followed
    row_limited: bool                           # stopped at MAX_ROWS
    incomplete_sources: tuple[str, ...]
    base_missing: bool                          # no original-game source in the selected scope
    index_revision: int

    @property
    def complete(self):
        return not (self.depth_limited or self.row_limited or self.incomplete_sources)


@dataclass(frozen=True, slots=True)
class RelationSearch:
    items: tuple[RelationNode, ...]
    total: int
    entity_types: tuple[str, ...]
    index_revision: int


@dataclass(frozen=True, slots=True)
class RelationProblem:
    origin: RelationNode
    target_type: str
    target_id: str
    kind: RelationKind
    status: LinkStatus
    evidence_file: str
    evidence_span: str
    candidates: tuple[str, ...] = ()            # source labels that do define the target


@dataclass(frozen=True, slots=True)
class RelationProblems:
    items: tuple[RelationProblem, ...]
    total: int
    counts: tuple[tuple[LinkStatus, int], ...]
    cycles: tuple[tuple[RelationNode, ...], ...]
    cycle_total: int
    incomplete_sources: tuple[str, ...]
    base_missing: bool
    index_revision: int
