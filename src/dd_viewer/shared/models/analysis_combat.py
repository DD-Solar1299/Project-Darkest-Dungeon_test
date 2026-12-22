"""Combat simulation (SDD-V3-CS-001): pure view models shared by the service and the screen.

One action at a time. Values that rest on an unconfirmed game rule are ranges: ``low``/``high``
span the candidate readings, ``point`` is the reading used for a dice run. Nothing here is a
real-game result.
"""
from dataclasses import dataclass
from enum import Enum
from dd_viewer.shared.models.analysis_relations import RelationNode
from dd_viewer.shared.models.analysis_systems import CheckState, ConditionCheck

ROUTE = "analysis.combat"
SCOPE_ROSTER = "analysis_combat.roster"
SCOPE_ACTION = "analysis_combat.action"
DUMMY = "training_dummy"             # built-in target: HP 100, everything else 0
RANKS = 4
MAX_ITEMS = 16                       # modifiers (trinkets, quirks, buffs) on one unit
MODIFIER_TYPES = ("trinket", "quirk", "disease", "buff")
SIDES = ("heroes", "monsters")
STATS = ("max_hp", "attack_rating", "crit_chance", "defense_rating", "protection_rating", "speed_rating", "damage_low", "damage_high")
RESISTS = ("stun", "bleed", "poison", "move", "debuff", "disease")


class TargetKind(str, Enum):
    SELF = "SELF"
    SINGLE = "SINGLE"
    MULTIPLE = "MULTIPLE"
    RANDOM = "RANDOM"
    UNKNOWN = "UNKNOWN"


class ActionStatus(str, Enum):
    READY = "READY"
    WRONG_RANK = "WRONG_RANK"        # the user stands where the skill cannot be used
    NO_TARGET = "NO_TARGET"          # nobody stands in the skill's target ranks
    BAD_TARGET = "BAD_TARGET"        # the chosen target is not a valid one
    DOWN = "DOWN"                    # the user has no HP left
    UNKNOWN = "UNKNOWN"              # the written ranks cannot be read


class NoteKind(str, Enum):
    NOT_JUDGED = "NOT_JUDGED"        # a modifier whose condition cannot be judged: not applied
    NOT_MET = "NOT_MET"
    UNSUPPORTED = "UNSUPPORTED"      # a modifier or field this calculation does not use
    MISSING = "MISSING"              # no single definition was found
    LIMIT = "LIMIT"                  # a written limit that a single action cannot check


@dataclass(frozen=True, slots=True)
class Estimate:
    low: float
    high: float
    point: float

    @property
    def exact(self):
        return self.low == self.high


@dataclass(frozen=True, slots=True)
class SkillOption:
    skill_id: str
    levels: int


@dataclass(frozen=True, slots=True)
class UnitOption:
    node: RelationNode
    size: int
    weapons: int                                # equipment steps found (0 for monsters)
    armours: int
    skills: tuple[SkillOption, ...]


@dataclass(frozen=True, slots=True)
class CombatRoster:
    heroes: tuple[UnitOption, ...]
    monsters: tuple[UnitOption, ...]
    modifiers: tuple[RelationNode, ...]
    incomplete_sources: tuple[str, ...]
    base_missing: bool
    index_revision: int


@dataclass(frozen=True, slots=True)
class StatLine:
    stat: str                                   # STATS name or "resist.<RESISTS name>"
    base: float | None                          # None = the file does not give a readable value
    value: Estimate | None
    sources: tuple[str, ...]                    # what changed it, as written


@dataclass(frozen=True, slots=True)
class UnitNote:
    kind: NoteKind
    text: str
    check: ConditionCheck | None = None


@dataclass(frozen=True, slots=True)
class CombatUnit:
    side: str
    index: int
    unit_id: str
    name: str
    source_label: str
    ranks: tuple[int, ...]
    hp: float | None
    stats: tuple[StatLine, ...]
    notes: tuple[UnitNote, ...]


@dataclass(frozen=True, slots=True)
class EffectForecast:
    effect_id: str
    recipient: str                              # written .target value, "" = not stated
    checks: tuple[ConditionCheck, ...]
    actions: tuple[tuple[str, str], ...]        # (field, value) as written
    written_chance: float | None
    resist: str | None                          # RESISTS name that is subtracted
    chance: Estimate | None                     # once its hit condition holds; None = cannot be computed
    file: str


@dataclass(frozen=True, slots=True)
class TargetForecast:
    side: str
    index: int
    hit: Estimate | None                        # None = the skill makes no attack roll
    crit: Estimate | None
    damage: Estimate | None
    crit_damage: Estimate | None
    heal: Estimate | None
    hp_after: Estimate | None                   # after a normal hit or heal
    effects: tuple[EffectForecast, ...]


@dataclass(frozen=True, slots=True)
class Step:
    """One recorded calculation step; ``key`` names the sentence, ``rule`` the recorded rule it rests on."""
    key: str
    text: str
    rule: str | None = None


@dataclass(frozen=True, slots=True)
class Roll:
    """One line of a dice run. ``needed`` is the chance, ``rolled`` the simulator's own number."""
    side: str
    index: int
    key: str                                    # "hit" | "crit" | "damage" | "heal" | "effect"
    subject: str
    needed: float | None
    rolled: float | None
    success: bool | None                        # None = not decided here
    amount: float | None = None


@dataclass(frozen=True, slots=True)
class CombatAction:
    status: ActionStatus
    units: tuple[CombatUnit, ...]
    actor: int                                  # index into units
    skill_id: str
    launch: tuple[int, ...]
    target_ranks: tuple[int, ...]
    target_kind: TargetKind
    target_side: str
    valid_targets: tuple[int, ...]              # indexes into units
    targets: tuple[TargetForecast, ...]
    other_effects: tuple[EffectForecast, ...]   # effects written for the user, a group, or without a recipient
    notes: tuple[UnitNote, ...]
    steps: tuple[Step, ...]
    seed: int | None
    rolls: tuple[Roll, ...]
    rules: tuple[str, ...]                      # recorded rules used; none of them is proven in full
    static: CheckState
    virtual: CheckState
    game: CheckState
    incomplete_sources: tuple[str, ...]
    base_missing: bool
    index_revision: int
