"""Provisional file candidates; NOT canonical game class IDs or RecordRefs."""
from dataclasses import dataclass
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_projection import HeroFieldObservation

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
