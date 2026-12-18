"""HD-005/006 read-only special-event observations. No assumed native event grammar."""
from dataclasses import dataclass
from enum import Enum
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.evidence import Evidence
from dd_viewer.shared.models.related import RelatedItem

class SpecialEventCategory(str,Enum):
    CAMPING="CAMPING"
    COMBAT="COMBAT"
    DUNGEON="DUNGEON"

class SpecialEventCoverage(str,Enum):
    UNSUPPORTED_SCHEMA="UNSUPPORTED_SCHEMA"
    ANALYSIS_UNAVAILABLE="ANALYSIS_UNAVAILABLE"
    ANALYSIS_PARTIAL="ANALYSIS_PARTIAL"
    OBSERVED="DIRECT_DECLARATIONS_OBSERVED"
    NOT_OBSERVED="NOT_OBSERVED_IN_SUPPORTED_FIELDS"

@dataclass(frozen=True,slots=True)
class SpecialEventObservation:
    ref: RecordRef
    association_evidence: Evidence
    fields: tuple
    links: tuple[RelatedItem,...]
    limitations: tuple[str,...]
    runtime_verified: bool=False

@dataclass(frozen=True,slots=True)
class SpecialEventSection:
    category: SpecialEventCategory
    coverage: SpecialEventCoverage
    observations: tuple[SpecialEventObservation,...]=()
    diagnostics: tuple[str,...]=()
    # Only a verified schema and complete enumeration can establish scoped absence.
    hide_when_empty: bool=False

@dataclass(frozen=True,slots=True)
class SpecialEventReport:
    hero_ref: RecordRef
    index_revision: int
    sections: tuple[SpecialEventSection,...]
    @property
    def coverage(self):
        values={s.coverage for s in self.sections}
        if values=={SpecialEventCoverage.UNSUPPORTED_SCHEMA}:return "UNSUPPORTED_SCHEMA"
        if values=={SpecialEventCoverage.ANALYSIS_UNAVAILABLE}:return "ANALYSIS_UNAVAILABLE"
        if values=={SpecialEventCoverage.NOT_OBSERVED}:return "NOT_OBSERVED_IN_SUPPORTED_FIELDS"
        if values<= {SpecialEventCoverage.OBSERVED,SpecialEventCoverage.NOT_OBSERVED}:return "DIRECT_DECLARATIONS_OBSERVED"
        return "ANALYSIS_PARTIAL"
