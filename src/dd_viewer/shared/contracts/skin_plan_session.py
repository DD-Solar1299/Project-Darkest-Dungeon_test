"""Local HS18 worker intents. No durable commit, registry or export authority."""
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.identity import Fingerprint, require_uuid, require_revision
from dd_viewer.shared.models.skin_config import SkinConfig
from dd_viewer.shared.models.skin_merge_plan import HeroPlanInput
from dd_viewer.shared.models.skin_config_restore import RestoreProjection

@dataclass(frozen=True,slots=True)
class SkinPlanRow:
    workspace_id: UUID
    generation: int
    plan_id: UUID
    file_id: UUID
    fingerprint: Fingerprint
    name: str
    schema_version: int|None
    read_status: str
    hero_count: int
    editing_opened: bool=False

    def __post_init__(self):
        for key in ("workspace_id","plan_id","file_id"):require_uuid(getattr(self,key),key)
        require_revision(self.generation,"draft generation")
        require_revision(self.hero_count,"hero count")
        if not isinstance(self.fingerprint,Fingerprint) or type(self.editing_opened) is not bool:
            raise ValueError("exact configuration row required")
        if self.schema_version is not None and type(self.schema_version) is not int:
            raise ValueError("invalid schema version")
        if type(self.name) is not str or type(self.read_status) is not str:
            raise ValueError("invalid configuration row text")

@dataclass(frozen=True,slots=True)
class SkinPlanWorkspaceRow:
    """Exact existing uncommitted Workspace without a configuration namespace."""
    workspace_id: UUID
    generation: int
    fingerprint: Fingerprint
    original_copy_count: int

    def __post_init__(self):
        require_uuid(self.workspace_id,"workspace_id")
        require_revision(self.generation,"draft generation")
        require_revision(self.original_copy_count,"original copy count")
        if not isinstance(self.fingerprint,Fingerprint) or not self.original_copy_count:
            raise ValueError("exact existing copy draft required")


@dataclass(frozen=True,slots=True)
class SkinPlanIntent:
    operation: str
    target: SkinPlanRow|SkinPlanWorkspaceRow|None=None
    pack_name: str|None=None
    inputs: tuple[HeroPlanInput,...]=()
    preview_id: UUID|None=None
    confirmed: bool=False

    def __post_init__(self):
        if self.operation not in ("LIST","PREVIEW_SAVE","APPLY_SAVE","LOAD","CANCEL") or type(self.confirmed) is not bool:
            raise ValueError("typed skin plan intent required")
        if self.target is not None and not isinstance(self.target,(SkinPlanRow,SkinPlanWorkspaceRow)):
            raise TypeError("exact target row required")
        if self.operation=="PREVIEW_SAVE":
            if (type(self.pack_name) is not str or not self.pack_name.strip() or len(self.pack_name)>256
                or type(self.inputs) is not tuple or not self.inputs
                or any(not isinstance(i,HeroPlanInput) for i in self.inputs)):
                raise ValueError("explicit current plan inputs required")
        elif self.pack_name is not None or self.inputs:
            raise ValueError("unexpected configuration payload")
        if self.operation in ("APPLY_SAVE","CANCEL"):
            require_uuid(self.preview_id,"preview_id")
        elif self.preview_id is not None:
            raise ValueError("unexpected preview identity")
        if self.operation=="LOAD" and not isinstance(self.target,SkinPlanRow):
            raise ValueError("exact load target required")
        if self.operation not in ("LOAD","PREVIEW_SAVE") and self.target is not None:
            raise ValueError("unexpected target")
        if self.confirmed!=(self.operation in ("APPLY_SAVE","LOAD")):
            raise ValueError("explicit local confirmation required")

@dataclass(frozen=True,slots=True)
class SkinPlanView:
    rows: tuple[SkinPlanRow,...]
    index_revision: int
    status: str
    selected: SkinPlanRow|None=None
    preview_id: UUID|None=None
    config: SkinConfig|None=None
    restored: RestoreProjection|None=None
    workspace_targets: tuple[SkinPlanWorkspaceRow,...]=()

    @property
    def durable_saved(self):return False
    @property
    def export_allowed(self):return False
