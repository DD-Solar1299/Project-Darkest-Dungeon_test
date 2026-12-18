"""Immutable transient Build projection. Not a saved app Build or game edit."""
from dataclasses import dataclass
from decimal import Decimal
import re
from dd_viewer.shared.models.identity import RecordRef,require_revision
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_projection import HeroFieldObservation
from dd_viewer.shared.models.hero_skill import StaticSkill
from dd_viewer.shared.models.localization import LocalizedValue
from dd_viewer.shared.models.related import RelatedItem
from dd_viewer.shared.models.hero_mechanics import MechanicReport

BASE_STAT_SLOTS=(("Max HP","integer"),("DMG","range"),("Protection","percent"),
    ("DODGE","percent"),("SPD","integer"),("ACC","percent"),("CRIT","percent"),("Virtue Chance","percent"))
RESISTANCE_SLOTS=tuple((name,"percent") for name in ("Stun","Debuff","Move","Blight","Disease","Bleed","Deathblow","Trap"))
STAT_SLOTS=BASE_STAT_SLOTS+RESISTANCE_SLOTS

@dataclass(frozen=True,slots=True)
class StatOverride:
    name: str
    values: tuple[str,...]

    def __post_init__(self):
        unit=dict(STAT_SLOTS).get(self.name) if isinstance(self.name,str) else None
        if unit is None or type(self.values) is not tuple or len(self.values)!=(2 if unit=="range" else 1):
            raise ValueError("known stat and exact arity required")
        # Bounded input syntax, not game balance limits.
        if any(not isinstance(v,str) or len(v)>24 or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?",v) for v in self.values):
            raise ValueError("finite decimal text required")
        if unit in ("integer","range") and any(Decimal(v)!=Decimal(v).to_integral_value() for v in self.values):
            raise ValueError("integer input required")
        if unit=="range" and Decimal(self.values[0])>Decimal(self.values[1]):
            raise ValueError("ordered damage endpoints required")

@dataclass(frozen=True,slots=True)
class BuildSelection:
    generation: int
    weapon: RecordRef|None=None
    armour: RecordRef|None=None
    skill: RecordRef|None=None
    extra_skills: tuple[RecordRef,...]=()
    direct_mode: bool=False
    overrides: tuple[StatOverride,...]=()
    modifiers: tuple[RecordRef,...]=()
    resolve_level: int|None=None
    mechanic_mode: RecordRef|None=None

    def __post_init__(self):
        require_revision(self.generation,"selection generation")
        for ref,kinds in ((self.weapon,("weapon",)),(self.armour,("armour",)),
                          (self.skill,("combat_skill","combat_move_skill","riposte_skill"))):
            if ref is not None and (not isinstance(ref,RecordRef) or ref.record_revision is None or ref.entity_type not in kinds):
                raise ValueError("exact build component required")
        if type(self.extra_skills) is not tuple or len(self.extra_skills)>127 or any(
            not isinstance(ref,RecordRef) or ref.record_revision is None or ref.entity_type not in
            ("combat_skill","combat_move_skill","riposte_skill") for ref in self.extra_skills):
            raise ValueError("bounded exact skill refs required")
        refs=self.skill_refs
        if len({(ref.entity_type,ref.data_id) for ref in refs})!=len(refs):
            raise ValueError("one selected level per skill identity")
        if (type(self.direct_mode) is not bool or type(self.overrides) is not tuple or len(self.overrides)>16
            or any(not isinstance(v,StatOverride) for v in self.overrides)
            or len({v.name for v in self.overrides})!=len(self.overrides) or (self.overrides and not self.direct_mode)):
            raise ValueError("separate direct mode and unique stat inputs required")
        if (type(self.modifiers) is not tuple or len(self.modifiers)>128 or
            any(not isinstance(r,RecordRef) or r.record_revision is None or r.entity_type not in ("trinket","quirk","disease","effect","buff") for r in self.modifiers)
            or len({r.record_id for r in self.modifiers})!=len(self.modifiers)):
            raise ValueError("bounded unique exact modifier refs required")
        if self.resolve_level is not None and (type(self.resolve_level) is not int or not 0<=self.resolve_level<=999999):
            raise ValueError("bounded nonnegative virtual resolve level required")
        if self.mechanic_mode is not None and (not isinstance(self.mechanic_mode,RecordRef) or self.mechanic_mode.entity_type!="hero_mode" or self.mechanic_mode.record_revision is None):
            raise ValueError("exact declared hero mode required")

    @property
    def skill_refs(self):
        return ((self.skill,) if self.skill is not None else ())+self.extra_skills

@dataclass(frozen=True,slots=True)
class EquipmentOption:
    ref: RecordRef
    file_ref: FileRef
    line: int
    values: tuple[HeroFieldObservation,...]
    base_candidate: bool=False
    name_suffix: int|None=None

@dataclass(frozen=True,slots=True)
class EquipmentStatEvidence:
    ref: RecordRef
    file_ref: FileRef
    line: int
    observation: HeroFieldObservation

@dataclass(frozen=True,slots=True)
class BuildStat:
    name: str
    unit: str
    base_fields: tuple
    selected_equipment: tuple[EquipmentStatEvidence,...]
    normal_status: str="UNVERIFIED_RULES"
    normal_values: tuple[str,...]|None=None
    direct_values: tuple[str,...]|None=None

@dataclass(frozen=True,slots=True)
class BuildEffectEvidence:
    skill_ref: RecordRef
    relation: RelatedItem
    application_status: str="POTENTIAL_REFERENCE_ONLY"

@dataclass(frozen=True,slots=True)
class ModifierObservation:
    ref: RecordRef
    file_ref: FileRef
    span: str
    conditions: tuple[str,...]
    relations: tuple[RelatedItem,...]
    relation_coverage: str
    definition: tuple
    status: str="SELECTED_NOT_APPLIED"

@dataclass(frozen=True,slots=True)
class SetObservation:
    ref: RecordRef|None
    data_id: str
    source_id: str
    members: tuple[RecordRef,...]
    status: str
    relations: tuple[RelatedItem,...]=()

@dataclass(frozen=True,slots=True)
class UpgradeRequirementObservation:
    ref: RecordRef
    file_ref: FileRef
    span: str
    definition: tuple
    gold: int|None
    minimum_resolve: int|None
    level_status: str
    raw_status: str="AUTHORED_NOT_EFFECTIVE"

@dataclass(frozen=True,slots=True)
class UpgradeObservation:
    component: RecordRef
    info_ref: FileRef
    line: int
    code: str|None
    tree_id: str
    tree: RecordRef|None
    status: str
    requirements: tuple[UpgradeRequirementObservation,...]=()
    complete: bool=False

@dataclass(frozen=True,slots=True)
class BuildingObservation:
    role: str
    status: str
    tree_refs: tuple[RecordRef,...]=()
    evidence_url: str=""

@dataclass(frozen=True,slots=True)
class BuildSnapshot:
    hero_ref: RecordRef
    index_revision: int
    localization: LocalizedValue
    mode: str
    selection: BuildSelection
    base_stat_fields: tuple
    equipment: tuple[EquipmentOption,...]
    skills: tuple[StaticSkill,...]
    final_status: str="UNVERIFIED_RULES"
    execution_allowed: bool=False
    blockers: tuple[str,...]=("GAME_CALCULATION_UNVERIFIED","LOADOUT_RULES_UNVERIFIED",
        "SAVE_BLOCKED_A06","PERSISTENCE_PENDING","DEPENDENCIES_INCOMPLETE")
    stats: tuple[BuildStat,...]=()
    potential_effects: tuple[BuildEffectEvidence,...]=()
    effect_coverage: str="NOT_SELECTED"
    active_effects_status: str="UNKNOWN_NOT_SIMULATED"
    modifier_observations: tuple[ModifierObservation,...]=()
    set_observations: tuple[SetObservation,...]=()
    upgrade_observations: tuple[UpgradeObservation,...]=()
    buildings: tuple[BuildingObservation,...]=()
    initial_recommendation: tuple[str,str,str]|None=None
    original_tags_status: str="UNKNOWN_UNVERIFIED_MAPPING"
    analysis_tags_status: str="NOT_ANALYZED"
    mechanics: MechanicReport|None=None
