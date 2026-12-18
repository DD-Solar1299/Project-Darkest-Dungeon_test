"""Redacted P02 view data. No bytes, approval tokens or physical authority."""
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.workspace import WorkspaceRef
from dd_viewer.shared.models.changes import DraftChangePreview
from dd_viewer.shared.models.validation import ValidationReport
from dd_viewer.shared.models.transaction import JournalState

@dataclass(frozen=True, slots=True)
class WorkspaceStatus:
    workspace_id: UUID
    base_ref: WorkspaceRef | None
    generation: int
    dirty: bool
    draft_fingerprint: Fingerprint
    preview: DraftChangePreview | None
    approval: str
    validation: ValidationReport | None
    validation_stale: bool
    transaction: JournalState | None
    recovery_required: bool
    recovery_count: int
    backup_count: int
    can_undo: bool
    can_redo: bool
    # This isolated slice never enables physical effects, even on validation PASS.
    physical_effects_enabled: bool = False
