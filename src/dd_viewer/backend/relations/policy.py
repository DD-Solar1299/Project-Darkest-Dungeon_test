"""Resolve direct claims only in the explicit source. No inferred cross-source winner."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID

from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.evidence import Evidence, EvidenceType
from dd_viewer.shared.models.normalized import ReferenceClaim
from dd_viewer.shared.contracts.query import Resolution, ResolutionKind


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


def evaluate(origin: RecordRef, claim: ReferenceClaim, resolution: Resolution, index_revision: int):
    evidence = claim.evidence
    candidates = resolution.candidates
    valid = (evidence.source_id == origin.source_id and evidence.file_ref.source == origin.source
        and evidence.evidence_type is EvidenceType.DIRECT_ID
        and isinstance(evidence.raw_value, str)
        and evidence.raw_value in (claim.target_data_id, '"' + claim.target_data_id + '"')
        and evidence.fingerprint is not None
        and evidence.file_ref.fingerprint == evidence.fingerprint
        and all(c.source_id == origin.source_id and c.entity_type == claim.target_type and c.data_id == claim.target_data_id for c in candidates))
    if not valid:
        return RelationRef(origin, claim.target_type, claim.target_data_id, None, (), RelationStatus.UNSUPPORTED, evidence, index_revision)
    status = {
        ResolutionKind.EXACT: RelationStatus.RESOLVED,
        ResolutionKind.AMBIGUOUS: RelationStatus.AMBIGUOUS,
        ResolutionKind.MISSING: RelationStatus.MISSING,
        ResolutionKind.UNKNOWN: RelationStatus.UNKNOWN,
    }[resolution.kind]
    return RelationRef(origin, claim.target_type, claim.target_data_id, resolution.exact_ref, candidates, status, evidence, index_revision)
