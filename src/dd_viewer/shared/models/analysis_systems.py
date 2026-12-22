"""Game system explorer (SDD-V3-GSE-001): pure view models shared by the service and the screen.

A "system" is a named group of declaration keys (effect fields, buff stat types, buff rules).
Membership only says "this definition declares such a key"; it is not proof that the engine
supports it, runs it in this order, or that two systems cause each other.
"""
from dataclasses import dataclass
from enum import Enum
from dd_viewer.shared.models.analysis_relations import LinkStatus, RelationNode

ROUTE = "analysis.systems"
SCOPE_OVERVIEW = "analysis_systems.overview"
SCOPE_SYSTEM = "analysis_systems.system"
SCOPE_RECORD = "analysis_systems.record"
SCOPE_RULES = "analysis_systems.rules"
MAX_TEXT = 128
MAX_MEMBERS = 300
MAX_KEYS = 200
MAX_USERS = 40

# Virtual state for the condition check. Numbers: (low, high); choices: allowed values. Absent = not known.
STATE_FIELDS = (
    ("torch", (0, 100)), ("hp", (0, 100)), ("stress", (0, 200)),
    ("place", ("corridor", "room", "camp")), ("outcome", ("hit", "miss")), ("attack", ("melee", "ranged")),
    ("resolve", ("normal", "afflicted", "virtued")), ("first_round", ("yes", "no")), ("deaths_door", ("yes", "no")),
    ("stealthed", ("yes", "no")), ("guarded", ("yes", "no")), ("guarding", ("yes", "no")),
)


class SystemGroup(str, Enum):
    COMBAT = "COMBAT"
    STATUS = "STATUS"
    RESOURCE = "RESOURCE"
    INTERACTION = "INTERACTION"


class PartRole(str, Enum):
    DEFINITION = "DEFINITION"
    SCOPE = "SCOPE"                  # who it can apply to
    CONDITION = "CONDITION"
    CHANCE = "CHANCE"                # a number that enters a roll; never a verdict
    ACTION = "ACTION"
    RESULT = "RESULT"                # amount, duration
    REFERENCE = "REFERENCE"
    OPTION = "OPTION"                # handling switches
    UNCLASSIFIED = "UNCLASSIFIED"


class Verdict(str, Enum):
    TRUE = "TRUE"
    FALSE = "FALSE"
    UNKNOWN = "UNKNOWN"


class Reason(str, Enum):
    COMPARED = "COMPARED"
    NOT_GIVEN = "NOT_GIVEN"          # the virtual state does not say
    BOUNDARY = "BOUNDARY"            # exactly on the threshold: inclusive or not is unverified
    UNSUPPORTED = "UNSUPPORTED"      # this condition cannot be judged here
    NOT_STATED = "NOT_STATED"        # the file leaves the value out; the default is unverified
    BAD_VALUE = "BAD_VALUE"          # the written value or its unit is not understood


class CheckState(str, Enum):
    PASS = "PASS"
    PARTIAL = "PARTIAL"
    NOT_RUN = "NOT_RUN"


class InteractionKind(str, Enum):
    CONDITION = "CONDITION"          # one system's state is written as the other's condition
    REFERENCE = "REFERENCE"          # a definition of one names a definition of the other
    TOGETHER = "TOGETHER"            # both declared in one definition: co-occurrence only


@dataclass(frozen=True, slots=True)
class SystemSummary:
    system_id: str
    groups: tuple[SystemGroup, ...]
    effects: int                                # definitions declaring a key of this system
    buffs: int
    through_buffs: int                          # effects that only reach it through a buff they name
    keys: tuple[tuple[str, int], ...]           # declared key -> number of definitions


@dataclass(frozen=True, slots=True)
class UnclassifiedKey:
    channel: str                                # "effect" | "stat" | "rule"
    key: str
    count: int
    in_base: bool                               # also written in an original-game file
    example: RelationNode


@dataclass(frozen=True, slots=True)
class SystemOverview:
    systems: tuple[SystemSummary, ...]
    unclassified: tuple[UnclassifiedKey, ...]
    unclassified_total: int
    no_action: int                              # definitions that declare no classified key at all
    definitions: int
    incomplete_sources: tuple[str, ...]
    base_missing: bool
    index_revision: int


@dataclass(frozen=True, slots=True)
class SystemMember:
    node: RelationNode
    keys: tuple[str, ...]
    through: tuple[str, ...]                    # buff IDs that bring the system in (effects only)
    users: int
    evidence_file: str
    evidence_span: str


@dataclass(frozen=True, slots=True)
class ScopeRow:
    kind: str                                   # "target" | "rule" | "monsterType" | "limit" | "used_by"
    value: str                                  # "" = the file does not state it
    count: int


@dataclass(frozen=True, slots=True)
class SystemInteraction:
    system_id: str
    kind: InteractionKind
    outgoing: bool                              # CONDITION: this system is the condition; REFERENCE: this one names the other
    count: int
    example: RelationNode
    evidence_file: str
    evidence_span: str


@dataclass(frozen=True, slots=True)
class GameRule:
    rule_id: str
    systems: tuple[str, ...]
    formula: str
    static: CheckState                          # values read from the original rules file
    virtual: CheckState                         # computed by this program
    game: CheckState                            # reproduced in the real game
    has_open: bool                              # an open question is recorded


@dataclass(frozen=True, slots=True)
class SystemDetail:
    summary: SystemSummary
    members: tuple[SystemMember, ...]
    member_total: int
    scope: tuple[ScopeRow, ...]
    interactions: tuple[SystemInteraction, ...]
    rules: tuple[GameRule, ...]
    incomplete_sources: tuple[str, ...]
    base_missing: bool
    index_revision: int


@dataclass(frozen=True, slots=True)
class RecordPart:
    role: PartRole
    key: str
    value: str
    systems: tuple[str, ...] = ()
    status: LinkStatus | None = None            # references only
    target: RelationNode | None = None


@dataclass(frozen=True, slots=True)
class ConditionCheck:
    key: str
    written: str
    verdict: Verdict
    reason: Reason
    state_field: str | None                     # which virtual-state input decides it
    inverted: bool = False


@dataclass(frozen=True, slots=True)
class SystemRecord:
    node: RelationNode
    systems: tuple[str, ...]
    parts: tuple[RecordPart, ...]
    conditions: tuple[ConditionCheck, ...]
    verdict: Verdict                            # conditions only; chance and resistance are not judged
    users: tuple[RelationNode, ...]
    user_total: int
    evidence_file: str
    evidence_span: str
    static: CheckState
    virtual: CheckState
    game: CheckState
    incomplete_sources: tuple[str, ...]
    base_missing: bool
    index_revision: int


@dataclass(frozen=True, slots=True)
class RuleList:
    rules: tuple[GameRule, ...]
    index_revision: int
