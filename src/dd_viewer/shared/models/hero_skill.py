"""Read-only level/range projection. FileRef + node span is not a fabricated RecordRef."""
from dataclasses import dataclass
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.parsed import Node,Field
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.related import RelatedItem
from dd_viewer.shared.models.localization import LocalizedValue

@dataclass(frozen=True,slots=True)
class RankObservation:
    fields: tuple[Field,...]
    status: str
    ranks: tuple[int,...]=()
    faction: str="UNKNOWN"
    selection: str="UNKNOWN"
    rule: str=""

@dataclass(frozen=True,slots=True)
class EffectBuffObservation:
    """Two direct hops, never a calculated or transitive game effect."""
    effect: RelatedItem
    buffs: tuple[RelatedItem,...]=()
    coverage: str="UNAVAILABLE"

@dataclass(frozen=True,slots=True)
class SkillLevel:
    info_ref: FileRef
    node: Node
    level: int|None
    level_status: str
    launch: RankObservation
    target: RankObservation
    record_ref: RecordRef|None=None
    binding_status: str="UNBOUND"
    effects: tuple[RelatedItem,...]=()
    effects_complete: bool=False
    effect_buffs: tuple[EffectBuffObservation,...]=()

@dataclass(frozen=True,slots=True)
class SkillAction:
    art_ref: FileRef
    kind: str
    skill_id: str
    node: Node
    animation: str
    field: Field

@dataclass(frozen=True,slots=True)
class StaticSkill:
    kind: str
    data_id: str
    status: str
    levels: tuple[SkillLevel,...]
    action: SkillAction|None
    localized_name: LocalizedValue|None=None
    localization_key: str|None=None
