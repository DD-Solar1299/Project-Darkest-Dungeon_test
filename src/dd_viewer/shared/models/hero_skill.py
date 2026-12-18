"""Read-only level/range projection. FileRef + node span is not a fabricated RecordRef."""
from dataclasses import dataclass
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.parsed import Node,Field

@dataclass(frozen=True,slots=True)
class RankObservation:
    fields: tuple[Field,...]
    status: str
    ranks: tuple[int,...]=()
    faction: str="UNKNOWN"
    selection: str="UNKNOWN"
    rule: str=""

@dataclass(frozen=True,slots=True)
class SkillLevel:
    info_ref: FileRef
    node: Node
    level: int|None
    level_status: str
    launch: RankObservation
    target: RankObservation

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
