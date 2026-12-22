"""Contracts of the balance analysis screen (SDD-V3-BA-001). Immutable values only."""
from dataclasses import dataclass
from enum import Enum
from dd_viewer.shared.models.analysis_combat import RESISTS, Estimate, UnitNote
from dd_viewer.shared.models.analysis_relations import RelationNode
from dd_viewer.shared.models.analysis_systems import CheckState

ROUTE = "analysis.balance"
SCOPE_SKILLS = "analysis_balance.skills"
SCOPE_STATS = "analysis_balance.stats"
SCOPE_TRINKETS = "analysis_balance.trinkets"
SCOPES = (SCOPE_SKILLS, SCOPE_STATS, SCOPE_TRINKETS)
METRIC_REVISION = 1                             # raise when a definition below changes: saved results then need a new check
MAX_SUBJECTS = 2000
CASE_KEYS = ("torch", "place", "first_round", "hp", "weapon", "armour", "skill_level", "items", "source")


class CellState(str, Enum):
    VALUE = "VALUE"
    NONE = "NONE"                               # the subject does not do this; not the same as 0
    UNKNOWN = "UNKNOWN"                         # cannot be computed from what is written and confirmed


class Unit(str, Enum):
    CHANCE = "CHANCE"
    HP = "HP"
    HP_PER_ACTION = "HP_PER_ACTION"
    COUNT = "COUNT"
    POINT = "POINT"
    GOLD = "GOLD"


class Area(str, Enum):
    ATTACK = "ATTACK"
    SURVIVAL = "SURVIVAL"
    HEAL = "HEAL"
    CONTROL = "CONTROL"
    SUPPORT = "SUPPORT"
    RELIABILITY = "RELIABILITY"
    FLEXIBILITY = "FLEXIBILITY"
    ACTION_ECONOMY = "ACTION_ECONOMY"
    SYNERGY = "SYNERGY"
    RISK = "RISK"
    COST = "COST"


@dataclass(frozen=True, slots=True)
class Metric:
    """One measure. Metrics are never added into a single score: units and denominators differ."""
    key: str
    area: Area
    unit: Unit


SKILL_METRICS = (Metric("damage", Area.ATTACK, Unit.HP_PER_ACTION), Metric("damage_one", Area.ATTACK, Unit.HP_PER_ACTION),
    Metric("crit", Area.ATTACK, Unit.CHANCE), Metric("bleed", Area.ATTACK, Unit.CHANCE), Metric("poison", Area.ATTACK, Unit.CHANCE),
    Metric("heal", Area.HEAL, Unit.HP_PER_ACTION), Metric("stun", Area.CONTROL, Unit.CHANCE), Metric("move", Area.CONTROL, Unit.CHANCE),
    Metric("ally_effects", Area.SUPPORT, Unit.COUNT), Metric("hit", Area.RELIABILITY, Unit.CHANCE),
    Metric("targets", Area.ACTION_ECONOMY, Unit.COUNT), Metric("launch_ranks", Area.FLEXIBILITY, Unit.COUNT),
    Metric("target_ranks", Area.FLEXIBILITY, Unit.COUNT), Metric("uses", Area.COST, Unit.COUNT))
STAT_METRICS = (Metric("max_hp", Area.SURVIVAL, Unit.HP), Metric("defense_rating", Area.SURVIVAL, Unit.CHANCE),
    Metric("protection_rating", Area.SURVIVAL, Unit.CHANCE), Metric("damage_low", Area.ATTACK, Unit.HP), Metric("damage_high", Area.ATTACK, Unit.HP),
    Metric("crit_chance", Area.ATTACK, Unit.CHANCE), Metric("attack_rating", Area.RELIABILITY, Unit.CHANCE),
    Metric("speed_rating", Area.ACTION_ECONOMY, Unit.POINT), *(Metric("resist." + r, Area.SURVIVAL, Unit.CHANCE) for r in RESISTS))
TRINKET_METRICS = (Metric("price", Area.COST, Unit.GOLD), *(m for m in SKILL_METRICS if m.key in
    ("damage", "crit", "heal", "stun", "move", "bleed", "poison", "hit")), *STAT_METRICS)
METRICS = {SCOPE_SKILLS: SKILL_METRICS, SCOPE_STATS: STAT_METRICS, SCOPE_TRINKETS: TRINKET_METRICS}
NOT_MEASURED = (Area.SYNERGY, Area.RISK)        # no metric yet; shown so that their absence is not read as "none"


@dataclass(frozen=True, slots=True)
class Cell:
    state: CellState
    value: Estimate | None = None


@dataclass(frozen=True, slots=True)
class Difference:
    point: float
    certain: bool                               # the direction holds over both whole ranges


def difference(before, after):
    """None when either side has no number: nothing is filled in with 0."""
    if before is None or after is None or before.value is None or after.value is None:
        return None
    a, b = before.value, after.value
    point = b.point - a.point
    if abs(point) < 1e-9:
        point = 0.0
    return Difference(point, a == b or b.low > a.high or b.high < a.low)


@dataclass(frozen=True, slots=True)
class BalanceRow:
    key: str                                    # stable over runs, used to compare with a saved result
    node: RelationNode                          # hero or trinket
    label: str                                  # skill id, growth step or trinket set; "" = the node itself
    roles: tuple[Area, ...]                     # what the written skill does; heroes and skills are only grouped by it
    before: tuple[Cell, ...]                    # one per metric
    after: tuple[Cell, ...] | None              # changed conditions, other source, or with the trinket
    before_source: str
    after_source: str
    notes: tuple[UnitNote, ...]
    combination: bool = False                   # several effects together: not confirmed by their single results


@dataclass(frozen=True, slots=True)
class Excluded:
    subject: str
    reason: str                                 # "missing" | "level" | "class" | "set" | "definition"


@dataclass(frozen=True, slots=True)
class BalanceReport:
    scope: str
    metrics: tuple[Metric, ...]
    rows: tuple[BalanceRow, ...]
    excluded: tuple[Excluded, ...]
    target: str                                 # reference target name or DUMMY
    factors: tuple[str, ...]                    # what differs between the two sides; several = cannot be told apart
    rules: tuple[str, ...]
    static: CheckState
    virtual: CheckState
    game: CheckState
    incomplete_sources: tuple[str, ...]
    base_missing: bool
    index_revision: int
    metric_revision: int = METRIC_REVISION
