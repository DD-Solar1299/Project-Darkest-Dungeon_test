"""Local UI command envelopes for the first read-only session.
Not a public API, MCP capability, durable settings or arbitrary task dispatcher.
"""
from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID
from typing import Protocol, Callable
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus, RecordRef, require_uuid, require_revision
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_build import BuildSelection,BuildSnapshot
from dd_viewer.shared.models.build_comparison import BuildComparisonRequest
from dd_viewer.shared.contracts.result import Result
from dd_viewer.shared.contracts.workspace_session import WorkspaceIntent
from dd_viewer.shared.contracts.workspace_copy import CopyIntent
from dd_viewer.shared.contracts.workspace_project import ProjectIntent
from dd_viewer.shared.contracts.workspace_store import StoreIntent
from dd_viewer.shared.contracts.skin_plan_session import SkinPlanIntent

SOURCE_TYPES=(SourceType.BASE_GAME,SourceType.LOCAL_MOD,SourceType.STEAM_MOD,SourceType.USER_CUSTOM)
MAX_PICKED=64        # folders picked at once


class ReadOperation(str,Enum):
    LIST="LIST"
    PREVIEW="PREVIEW"
    REGISTER="REGISTER"
    REFRESH="REFRESH"
    REMOVE="REMOVE"
    SEARCH="SEARCH"
    VIEW_LIST="VIEW_LIST"
    DETAIL="DETAIL"
    HERO_DETAIL="HERO_DETAIL"
    HERO_BUILD="HERO_BUILD"
    HERO_CODEX="HERO_CODEX"
    HERO_SKINS="HERO_SKINS"
    HERO_SKIN_IMAGE="HERO_SKIN_IMAGE"
    HERO_FILE="HERO_FILE"
    LOC_FILES="LOC_FILES"
    LOC_DIAGNOSE="LOC_DIAGNOSE"
    WORKSPACE="WORKSPACE"
    CATALOG_LIST="CATALOG_LIST"
    CATALOG_DETAIL="CATALOG_DETAIL"
    TRANSLATION_TABLE="TRANSLATION_TABLE"
    MODULE_READ="MODULE_READ"   # screen-module service, chosen by Query.scope (dd_viewer.modules)
    MOD_FOLDER="MOD_FOLDER"     # look at / register every mod directly under one folder
    USE_GAME="USE_GAME"         # of several registered games, the one the screens read
    RELOCATE="RELOCATE"         # the previewed folder is where a registered source is now
    DEFAULTS="DEFAULTS"         # register the default folders; confirmed: also those the user removed before
    ADD_MODS="ADD_MODS"         # register what was dropped on the main page: a mod folder, a folder of mods or a .zip


@dataclass(frozen=True,slots=True)
class SourceRow:
    ref: SourceRef
    path: str = field(repr=False)
    observation: SourceStatus
    scan_state: str
    committed_files: int | None = None
    in_use: bool = True         # False: another registered game is the one in use
    default: bool = False       # found by the program: the installed games and their mod folders
    note: str = ""              # "reliquary" (Black Reliquary) or "overwrite" (a pack copied over the game)


@dataclass(frozen=True,slots=True)
class CandidateView:
    token: UUID
    source_type: SourceType
    path: str = field(repr=False)
    status: SourceStatus
    reasons: tuple[str,...] = ()
    found: tuple[tuple[SourceType,str],...] = ()    # what registering would add, in order
    known: int = 0                                  # already registered
    moved: tuple[str,str] | None = field(default=None,repr=False)   # (name, old path): this folder was registered there
    unusable: tuple[str,...] = ()                   # names of picked folders that hold nothing of this type


@dataclass(frozen=True,slots=True)
class SourceUpdate:
    rows: tuple[SourceRow,...]
    refresh_ref: SourceRef | None = None
    message_key: str = "source.list"
    pending: tuple[SourceRef,...] = ()               # further sources to read after refresh_ref
    added: int = 0
    refused: tuple[tuple[str,str],...] = ()          # (name, reason key)
    suggested: tuple[tuple[SourceType,str],...] = field(default=(),repr=False)   # usual mod folders of the game in use
    defaults: tuple[tuple[SourceType,str],...] | None = field(default=None,repr=False)    # None: not looked for yet


@dataclass(frozen=True,slots=True)
class ReadCommand:
    operation: ReadOperation
    path: str | None = field(default=None,repr=False)
    paths: tuple[str,...] = field(default=(),repr=False)     # PREVIEW only: several folders looked at together
    source_type: SourceType | None = None
    token: UUID | None = None
    source_id: UUID | None = None
    source_revision: int | None = None
    query: Query | None = None
    source_types: tuple[SourceType,...] = ()
    confirmed: bool = False
    record_ref: RecordRef | None = None
    expected_index_revision: int | None = None
    workspace: WorkspaceIntent | CopyIntent | ProjectIntent | StoreIntent | SkinPlanIntent | None = None
    hero_language: str|None=None
    hero_reference_language: str|None=None
    roster_preview: bool=False
    standing_preview: bool=False       # hero list only: make the standing pictures too
    hero_file: FileRef|None=None
    build_selection: BuildSelection|None=None
    build_check: bool=False
    build_compare: BuildComparisonRequest|None=None
    build_handoff: BuildSnapshot|None=None
    skin_source_id: UUID|None=None
    skin_candidate_id: UUID|None=None
    skin_image_file: FileRef|None=None
    loc_file: FileRef|None=None
    loc_source_language: str|None=None
    loc_target_language: str|None=None

    def __post_init__(self):
        if not isinstance(self.operation,ReadOperation) or type(self.confirmed) is not bool:
            raise ValueError("invalid operation")
        if self.operation in (ReadOperation.LOC_FILES,ReadOperation.LOC_DIAGNOSE):
            require_uuid(self.source_id,"localization source")
            if (self.confirmed or not isinstance(self.source_types,tuple) or len(self.source_types)!=1 or not isinstance(self.source_types[0],SourceType) or self.source_types[0] not in SOURCE_TYPES
                or any(v is not None for v in (self.path,self.source_type,self.token,self.source_revision,self.query,self.record_ref,
                    self.workspace,self.hero_language,self.hero_reference_language,self.hero_file,self.build_selection,
                    self.build_compare,self.build_handoff,self.skin_source_id,self.skin_candidate_id,self.skin_image_file))
                or self.roster_preview or self.standing_preview or self.build_check):
                raise ValueError("exclusive localization read request required")
            if self.operation is ReadOperation.LOC_FILES:
                if any(v is not None for v in (self.loc_file,self.loc_source_language,self.loc_target_language,self.expected_index_revision)):
                    raise ValueError("file list selection only")
            else:
                if (not isinstance(self.loc_file,FileRef) or self.loc_file.source_id!=self.source_id
                    or self.loc_file.source!=self.source_types[0] or self.loc_file.fingerprint is None
                    or self.loc_file.absolute_path is not None):
                    raise ValueError("exact localization file required")
                self.loc_file.require_exact()
                require_revision(self.expected_index_revision,"expected index revision")
                if any(not isinstance(x,str) or not x.strip() or len(x)>64 for x in (self.loc_source_language,self.loc_target_language)):
                    raise ValueError("explicit languages required")
                if self.loc_source_language.casefold()==self.loc_target_language.casefold():
                    raise ValueError("distinct languages required")
        elif any(v is not None for v in (self.loc_file,self.loc_source_language,self.loc_target_language)):
            raise ValueError("unexpected localization selection")
        if self.operation is ReadOperation.DEFAULTS and any(v is not None for v in (self.path,self.source_type,self.token,
                self.source_id,self.source_revision,self.query,self.workspace,self.record_ref)):
            raise ValueError("no selection for the default folders")
        if self.paths and self.operation is not ReadOperation.PREVIEW:
            raise ValueError("unexpected source paths")
        if type(self.standing_preview) is not bool or (self.standing_preview and (self.operation is not ReadOperation.VIEW_LIST or not isinstance(self.query,Query) or self.query.scope!='hero_list')):
            raise ValueError("standing preview is a hero list option")
        if type(self.roster_preview) is not bool or (self.roster_preview and (self.operation is not ReadOperation.VIEW_LIST or not isinstance(self.query,Query) or self.query.scope!='hero_list')):
            raise ValueError('roster preview requires hero list query')
        if self.operation is ReadOperation.HERO_SKINS:
            if (not isinstance(self.record_ref,RecordRef) or self.record_ref.entity_type!="hero_class"
                or not self.source_types or self.confirmed or any(v is not None for v in
                    (self.path,self.query,self.source_type,self.token,self.source_id,self.source_revision))):
                raise ValueError("exact hero and explicit skin source scope required")
            require_revision(self.expected_index_revision,"expected index revision")
            if self.skin_source_id is not None:require_uuid(self.skin_source_id,"skin source id")
        elif self.operation is ReadOperation.HERO_SKIN_IMAGE:
            if (not isinstance(self.record_ref,RecordRef) or self.record_ref.entity_type!="hero_class"
                or not isinstance(self.skin_image_file,FileRef) or self.skin_image_file.fingerprint is None
                or self.skin_image_file.absolute_path is not None or self.skin_image_file.source_id!=self.skin_source_id
                or self.source_types!=(self.skin_image_file.source,) or self.confirmed
                or not self.skin_image_file.path.casefold().endswith((".png",".atlas",".skel"))
                or any(v is not None for v in (self.path,self.query,self.source_type,self.token,self.source_id,self.source_revision))):
                raise ValueError("exact skin image request required")
            self.skin_image_file.require_exact()
            require_uuid(self.skin_source_id,"skin source")
            require_uuid(self.skin_candidate_id,"skin candidate")
            require_revision(self.expected_index_revision,"expected index revision")
        elif self.skin_source_id is not None:
            raise ValueError("unexpected skin source scope")
        if self.operation is not ReadOperation.HERO_SKIN_IMAGE and (self.skin_candidate_id is not None or self.skin_image_file is not None):
            raise ValueError("unexpected skin image selection")
        if self.operation is ReadOperation.HERO_FILE:
            if (not isinstance(self.hero_file,FileRef) or self.hero_file.fingerprint is None
                or self.hero_file.absolute_path is not None or not isinstance(self.record_ref,RecordRef)
                or self.record_ref.entity_type!="hero_class" or self.hero_file.source_id!=self.record_ref.source_id
                or self.hero_file.source!=self.record_ref.source or self.confirmed
                or any(v is not None for v in (self.path,self.query,self.source_type,self.token,self.source_id,self.source_revision))):
                raise ValueError("exact related file request required")
            self.hero_file.require_exact()
            require_revision(self.expected_index_revision,"expected index revision")
        elif self.hero_file is not None:
            raise ValueError("unexpected file selection")
        if self.build_compare is not None and (self.operation is not ReadOperation.HERO_BUILD or
            not isinstance(self.build_compare,BuildComparisonRequest) or self.build_selection is not None or self.build_check):
            raise ValueError("exclusive comparison request required")
        if self.build_handoff is not None and (self.operation is not ReadOperation.HERO_DETAIL or
            not isinstance(self.build_handoff,BuildSnapshot) or self.build_handoff.hero_ref!=self.record_ref or
            self.build_handoff.index_revision!=self.expected_index_revision):
            raise ValueError("exact build handoff required")
        if type(self.build_check) is not bool or (self.build_check and (self.operation is not ReadOperation.HERO_BUILD or not isinstance(self.build_selection,BuildSelection))):
            raise ValueError('build check requires explicit saved selection')
        if self.build_selection is not None and (self.operation is not ReadOperation.HERO_BUILD or not isinstance(self.build_selection,BuildSelection)):
            raise ValueError('unexpected build selection')
        if self.operation in (ReadOperation.HERO_DETAIL,ReadOperation.HERO_BUILD,ReadOperation.HERO_CODEX):
            if (not isinstance(self.hero_language,str) or not self.hero_language.strip() or len(self.hero_language)>64
                or (self.hero_reference_language is not None and (not isinstance(self.hero_reference_language,str) or not self.hero_reference_language.strip() or len(self.hero_reference_language)>64))
                or not isinstance(self.record_ref,RecordRef) or self.record_ref.entity_type!="hero_class"
                or self.query is not None or self.confirmed or any(v is not None for v in (self.path,self.source_type,self.token,self.source_id,self.source_revision))):
                raise ValueError("exact static hero request required")
            require_revision(self.expected_index_revision,"expected index revision")
        elif self.hero_language is not None or self.hero_reference_language is not None:
            raise ValueError("unexpected hero language")
        if self.operation in (ReadOperation.CATALOG_LIST,ReadOperation.CATALOG_DETAIL):
            # Catalog reads: typed Query (scope catalog.<category> or catalog.detail) + source types.
            if (not isinstance(self.query,Query) or not self.query.scope.startswith("catalog.") or self.confirmed
                or not isinstance(self.source_types,tuple) or not self.source_types
                or any(v is not None for v in (self.path,self.source_type,self.token,self.source_id,self.source_revision,self.workspace))):
                raise ValueError("catalog read request required")
            if self.operation is ReadOperation.CATALOG_DETAIL:
                if not isinstance(self.record_ref,RecordRef) or self.record_ref.record_revision is None:
                    raise ValueError("exact versioned record required")
            elif self.record_ref is not None:
                raise ValueError("unexpected record for catalog list")
        if self.operation is ReadOperation.MODULE_READ:
            # Module read: typed Query whose scope names a module ("monster" or "monster.<x>") + source types.
            if (not isinstance(self.query,Query) or self.confirmed or self.record_ref is not None
                or not isinstance(self.source_types,tuple) or not self.source_types
                or any(v is not None for v in (self.path,self.source_type,self.token,self.source_id,self.source_revision,self.workspace))):
                raise ValueError("module read request required")
        if self.operation is ReadOperation.TRANSLATION_TABLE:
            # Translation table: Query scope "translation", language = target; source_filter optional.
            if (not isinstance(self.query,Query) or self.query.scope!="translation" or self.confirmed
                or not isinstance(self.source_types,tuple) or not self.source_types or self.record_ref is not None
                or any(v is not None for v in (self.path,self.source_type,self.token,self.source_id,self.source_revision,self.workspace))):
                raise ValueError("translation read request required")
        if self.operation is ReadOperation.ADD_MODS and self.confirmed is not True:
            raise ValueError("explicit registration confirmation required")
        if self.operation in (ReadOperation.MOD_FOLDER,ReadOperation.ADD_MODS):
            # A folder that holds many mods: confirmed=False looks, confirmed=True registers what was found.
            if (not isinstance(self.path,str) or not self.path.strip() or self.source_types
                or any(v is not None for v in (self.query,self.source_type,self.token,self.source_id,self.source_revision,self.workspace,self.record_ref))):
                raise ValueError("mod container folder required")
        if self.operation is ReadOperation.WORKSPACE:
            if not isinstance(self.workspace, (WorkspaceIntent, CopyIntent, ProjectIntent, StoreIntent, SkinPlanIntent)) or self.confirmed or any(v is not None for v in (self.path,self.source_type,self.token,self.source_id,self.source_revision,self.query,self.record_ref,self.expected_index_revision)) or self.source_types:
                raise ValueError('workspace envelope must contain only typed intent')
        elif self.workspace is not None:
            raise ValueError('unexpected workspace intent')
        if self.operation is ReadOperation.PREVIEW:
            if not isinstance(self.path,str) or not self.path.strip() or not isinstance(self.source_type,SourceType) or self.source_type not in SOURCE_TYPES:
                raise ValueError("explicit source path/type required")
            if not isinstance(self.paths,tuple) or len(self.paths)>MAX_PICKED or any(not isinstance(p,str) or not p.strip() for p in self.paths):
                raise ValueError("explicit source paths required")
        elif self.operation is ReadOperation.REGISTER:
            require_uuid(self.token,"candidate token")
            if not self.confirmed:
                raise ValueError("explicit registration confirmation required")
        elif self.operation in (ReadOperation.REFRESH,ReadOperation.REMOVE,ReadOperation.USE_GAME,ReadOperation.RELOCATE):
            if self.operation is ReadOperation.RELOCATE:
                require_uuid(self.token,"candidate token")
            require_uuid(self.source_id,"source_id")
            require_revision(self.source_revision,"source_revision")
            if not self.confirmed:
                raise ValueError("explicit confirmation required")
        elif self.operation in (ReadOperation.DETAIL,ReadOperation.HERO_DETAIL,ReadOperation.HERO_FILE,ReadOperation.HERO_BUILD,ReadOperation.HERO_CODEX,ReadOperation.HERO_SKINS,ReadOperation.HERO_SKIN_IMAGE):
            if not isinstance(self.record_ref,RecordRef) or self.record_ref.record_revision is None:
                raise ValueError("exact versioned record required")
            if self.expected_index_revision is not None:
                require_revision(self.expected_index_revision,"expected index revision")
        elif self.operation is ReadOperation.VIEW_LIST:
            if not isinstance(self.query,Query) or self.query.source_filter is not None:
                raise ValueError("viewer query with derived source scope required")
        elif self.operation is ReadOperation.SEARCH:
            if not isinstance(self.query,Query) or self.query.scope!="GLOBAL" or self.query.source_filter is not None:
                raise ValueError("local global query with derived scope required")
        if self.operation in (ReadOperation.SEARCH,ReadOperation.VIEW_LIST,ReadOperation.DETAIL,ReadOperation.HERO_DETAIL,ReadOperation.HERO_FILE,ReadOperation.HERO_BUILD,ReadOperation.HERO_CODEX,ReadOperation.HERO_SKINS,ReadOperation.HERO_SKIN_IMAGE):
            if not isinstance(self.source_types,tuple) or any(not isinstance(t,SourceType) or t not in SOURCE_TYPES for t in self.source_types) or len(set(self.source_types))!=len(self.source_types):
                raise ValueError("invalid source filter")


class ReadSession(Protocol):
    def execute(self,command: ReadCommand,cancelled: Callable[[],bool]) -> Result: ...
    def close(self) -> None: ...
