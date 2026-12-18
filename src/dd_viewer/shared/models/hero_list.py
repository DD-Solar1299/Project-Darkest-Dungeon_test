"""Provisional file candidates; NOT canonical game class IDs or RecordRefs."""
from dataclasses import dataclass
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_projection import HeroFieldObservation
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.localization import LocalizedValue
from dd_viewer.shared.models.evidence import Evidence
from dd_viewer.shared.models.hero_images import HeroImages

@dataclass(frozen=True,slots=True)
class HeroFileCandidate:
    info_ref: FileRef
    source_revision: int
    candidate_name: str
    stale: bool

@dataclass(frozen=True,slots=True)
class HeroCandidateItem:
    candidate: HeroFileCandidate
    resistance_fields: tuple[HeroFieldObservation,...]=()
    observation_status: str="UNKNOWN"
    identity_status: str="UNVERIFIED_CLASS_ID"
    localization_status: str="UNBOUND"
    image_status: str="UNVERIFIED"
    record_ref: RecordRef|None=None
    id_index: str|None=None
    stat_fields: tuple[tuple[str,str,tuple[str,...],str,str],...]=()
    localized: LocalizedValue|None=None
    display_name: str|None=None
    evidence: tuple[Evidence,...]=()
    search_names: tuple[str,...]=()
    search_complete: bool=False
    registered_names: tuple[str,...]=()
    pinned: bool=False
    images: HeroImages|None=None
