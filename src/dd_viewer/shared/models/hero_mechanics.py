"""Shared read-only evidence for Build/Viewer and future Codex consumers."""
from dataclasses import dataclass
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.parsed import Node,Field

@dataclass(frozen=True,slots=True)
class MechanicEvidence:
    kind: str
    file_ref: FileRef
    node: Node
    ref: RecordRef|None=None
    status: str="RAW_OBSERVED"

@dataclass(frozen=True,slots=True)
class ModeOption:
    ref: RecordRef
    evidence: MechanicEvidence
    authored_raid_default: bool|None

@dataclass(frozen=True,slots=True)
class SkillModeCondition:
    ref: RecordRef|None
    file_ref: FileRef
    skill_id: str
    level: int|None
    line: int
    fields: tuple[Field,...]
    valid_modes: tuple[str,...]|None
    status: str="UNKNOWN_NO_VIRTUAL_MODE"

@dataclass(frozen=True,slots=True)
class MechanicReport:
    hero_ref: RecordRef
    index_revision: int
    discovery_status: str
    evidence: tuple[MechanicEvidence,...]=()
    mode_options: tuple[ModeOption,...]=()
    skill_conditions: tuple[SkillModeCondition,...]=()
    selected_mode: RecordRef|None=None
    mode_selection_supported: bool=False
    actual_state_status: str="UNKNOWN_NOT_SIMULATED"
    state_application_status: str="UNSUPPORTED_UNVERIFIED"
    resource_stage_status: str="UNSUPPORTED_NO_VERIFIED_SCHEMA"
    execution_allowed: bool=False
