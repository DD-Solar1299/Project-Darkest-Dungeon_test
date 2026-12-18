"""Read-only codex evidence; candidates are not established story/dialogue links."""
from dataclasses import dataclass
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.localization import LocalizedValue
from dd_viewer.shared.models.hero_mechanics import MechanicReport
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.related import RelatedItem
from dd_viewer.shared.models.hero_build import BuildingObservation
from dd_viewer.shared.models.hero_codex_related import CodexRelatedReport
from dd_viewer.shared.models.hero_special_events import SpecialEventReport

@dataclass(frozen=True,slots=True)
class CodexKeyClaim:
    key: str
    origin_ref: RecordRef
    file_ref: FileRef
    line: int
    field: str
    raw: str

@dataclass(frozen=True,slots=True)
class CodexTextCandidate:
    key: str
    value: LocalizedValue
    association: str="UNVERIFIED_KEY_TOKEN_CANDIDATE"
    category: str="UNCLASSIFIED"
    claims: tuple[CodexKeyClaim,...]=()
    trigger_status: str="UNVERIFIED_RUNTIME"

@dataclass(frozen=True,slots=True)
class CodexContent:
    ref: RecordRef
    file_ref: FileRef
    span: str
    definition: tuple
    members: tuple[str,...]
    recruit_claims: tuple
    relations: tuple[RelatedItem,...]
    relation_status: str
    name: LocalizedValue|None=None
    name_key_candidate: str|None=None

@dataclass(frozen=True,slots=True)
class HeroCodex:
    hero_ref: RecordRef
    index_revision: int
    detail: ViewerDetail
    registered_names: tuple[str,...]
    text_candidates: tuple[CodexTextCandidate,...]
    text_status: str
    truncated: bool
    mechanics: MechanicReport|None
    background_status: str="UNVERIFIED_MAPPING"
    journal_status: str="UNVERIFIED_MAPPING"
    party_status: str="UNSUPPORTED_SCHEMA"
    town_event_status: str="UNSUPPORTED_SCHEMA"
    special_event_status: str="UNSUPPORTED_SCHEMA"
    comic_status: str="UNSUPPORTED_INTERNAL_ASSET_STORE"
    relationship_status: str="UNSUPPORTED_APP_RELATION_STORE"
    related_content_status: str="UNVERIFIED_RELATION_MAPPING"
    parties: tuple[CodexContent,...]=()
    town_events: tuple[CodexContent,...]=()
    buildings: tuple[BuildingObservation,...]=()
    related_content: CodexRelatedReport|None=None
    special_events: SpecialEventReport|None=None
