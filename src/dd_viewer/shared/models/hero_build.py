"""Immutable transient Build projection. Not a saved app Build or game edit."""
from dataclasses import dataclass
from dd_viewer.shared.models.identity import RecordRef,require_revision
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_projection import HeroFieldObservation
from dd_viewer.shared.models.hero_skill import StaticSkill
from dd_viewer.shared.models.localization import LocalizedValue

@dataclass(frozen=True,slots=True)
class BuildSelection:
    generation: int
    weapon: RecordRef|None=None
    armour: RecordRef|None=None
    skill: RecordRef|None=None

    def __post_init__(self):
        require_revision(self.generation,"selection generation")
        for ref,kinds in ((self.weapon,("weapon",)),(self.armour,("armour",)),
                          (self.skill,("combat_skill","combat_move_skill","riposte_skill"))):
            if ref is not None and (not isinstance(ref,RecordRef) or ref.record_revision is None or ref.entity_type not in kinds):
                raise ValueError("exact build component required")

@dataclass(frozen=True,slots=True)
class EquipmentOption:
    ref: RecordRef
    file_ref: FileRef
    line: int
    values: tuple[HeroFieldObservation,...]
    base_candidate: bool=False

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
