"""Immutable direct relation projections, shared by UI and A08."""
from dataclasses import dataclass
from enum import Enum
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.evidence import Evidence

class RelationStatus(str, Enum):
    RESOLVED = "RESOLVED"
    AMBIGUOUS = "AMBIGUOUS"
    MISSING = "MISSING"
    UNKNOWN = "UNKNOWN"
    UNSUPPORTED = "UNSUPPORTED"


@dataclass(frozen=True, slots=True)
class RelationRef:
    from_ref: RecordRef
    target_type: str
    target_data_id: str
    target_ref: RecordRef | None
    candidates: tuple[RecordRef, ...]
    resolution: RelationStatus
    evidence: Evidence
    index_revision: int


class RelationDirection(str,Enum):
    OUTGOING="OUTGOING"
    INCOMING="INCOMING"
    BOTH="BOTH"


@dataclass(frozen=True,slots=True)
class RelatedItem:
    direction: RelationDirection
    edge: RelationRef

    @property
    def other_ref(self):
        if self.edge.resolution is not RelationStatus.RESOLVED:
            return None
        return self.edge.from_ref if self.direction is RelationDirection.INCOMING else self.edge.target_ref
