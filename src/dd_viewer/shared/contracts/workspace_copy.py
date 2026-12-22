"""Local copy intent and redacted project projections; never a write grant."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.identity import SourceRef, SourceType, RecordRef, Fingerprint, require_uuid, require_revision
from dd_viewer.shared.models.workspace import WorkspaceRef
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.contracts.workspace_project import ProjectTarget
from dd_viewer.shared.contracts.workspace_store import SavedProjectRow,ExportReceipt

class CopyOperation(str, Enum):
    LIST = "LIST"
    PREVIEW = "PREVIEW"
    APPLY = "APPLY"
    CANCEL = "CANCEL"
    IMPORT_STATUS = "IMPORT_STATUS"

@dataclass(frozen=True, slots=True)
class CopyIntent:
    operation: CopyOperation
    selections: tuple[UUID,...] = ()
    target_id: UUID | None = None
    target_generation: int | None = None
    plan_id: UUID | None = None
    confirmed: bool = False
    hero_ref: RecordRef|None=None
    hero_scope: str|None=None
    expected_index_revision: int|None=None
    hero_file: FileRef|None=None

    def __post_init__(self):
        if not isinstance(self.operation, CopyOperation) or type(self.confirmed) is not bool:
            raise ValueError("typed local copy intent required")
        if self.hero_ref is not None:
            if (self.operation is not CopyOperation.LIST or not isinstance(self.hero_ref,RecordRef)
                or self.hero_ref.entity_type!="hero_class" or self.hero_ref.record_revision is None
                or self.hero_scope not in ("RELATED","WHOLE_MOD","SELECTED_FILE")):
                raise ValueError("exact hero copy scope required")
            require_revision(self.expected_index_revision,"expected index revision")
            if self.hero_scope=="WHOLE_MOD" and self.hero_ref.source is SourceType.BASE_GAME:
                raise ValueError("whole base game copy prohibited")
            if self.hero_scope=="SELECTED_FILE":
                if (not isinstance(self.hero_file,FileRef) or self.hero_file.fingerprint is None or self.hero_file.absolute_path is not None
                    or self.hero_file.source_id!=self.hero_ref.source_id or self.hero_file.source!=self.hero_ref.source):
                    raise ValueError("exact selected related file required")
                self.hero_file.require_exact()
            elif self.hero_file is not None:
                raise ValueError("unexpected selected file")
        elif self.hero_scope is not None or self.expected_index_revision is not None or self.hero_file is not None:
            raise ValueError("unexpected hero copy scope")
        if type(self.selections) is not tuple or len(self.selections)>16:
            raise ValueError("at most 16 selected independent text files")
        for key in self.selections:
            require_uuid(key,"selection")
        if len(set(self.selections))!=len(self.selections):
            raise ValueError("duplicate selection")
        if self.operation is CopyOperation.PREVIEW:
            if not self.selections:
                raise ValueError("explicit selection required")
            if self.target_id is not None:
                require_uuid(self.target_id,"target project")
                require_revision(self.target_generation,"target generation")
            elif self.target_generation is not None:
                raise ValueError("new draft has no generation")
        elif self.selections or self.target_id is not None or self.target_generation is not None:
            raise ValueError("unexpected selection or target")
        if self.operation in (CopyOperation.APPLY,CopyOperation.CANCEL):
            require_uuid(self.plan_id,"plan")
        elif self.plan_id is not None:
            raise ValueError("unexpected plan")
        if self.confirmed != (self.operation is CopyOperation.APPLY):
            raise ValueError("explicit copy approval required")

@dataclass(frozen=True, slots=True)
class CopySourceRow:
    selection_id: UUID
    source: SourceRef
    path: str
    fingerprint: Fingerprint
    size: int

@dataclass(frozen=True, slots=True)
class DraftFileRow:
    path: str
    source: SourceRef|None
    source_path: str|None
    fingerprint: Fingerprint
    file_id: UUID

@dataclass(frozen=True, slots=True)
class DraftProjectRow:
    workspace_id: UUID
    generation: int
    dirty: bool
    files: tuple[DraftFileRow,...]
    editing_opened: bool = False

@dataclass(frozen=True, slots=True)
class CopyResultRow:
    path: str
    source_id: UUID
    status: str
    reason: str

@dataclass(frozen=True, slots=True)
class CopyProjectsView:
    index_revision: int
    sources: tuple[CopySourceRow,...] = ()
    drafts: tuple[DraftProjectRow,...] = ()
    registered: tuple[WorkspaceRef,...] = ()
    truncated: bool = False
    plan_id: UUID | None = None
    results: tuple[CopyResultRow,...] = ()
    outcome: str = "NOT_RUN"
    targets: tuple[ProjectTarget,...] = ()
    import_blocker: str = "A01_UNVERIFIED: archive creation / RO registration / external import disabled"
    hero_ref: RecordRef|None=None
    hero_scope: str|None=None
    scope_notes: tuple[str,...]=()
    scope_blocked: bool=False
    preview_target_id: UUID|None=None
    preview_target_generation: int|None=None
    saved: tuple[SavedProjectRow,...]=()
    saves_persistent: bool=False
    save_load_errors: int=0
    export: ExportReceipt|None=None
