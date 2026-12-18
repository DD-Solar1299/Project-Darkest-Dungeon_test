"""Unpublished candidates and direct reference claims."""
from dataclasses import dataclass, field
from typing import Any
from dd_viewer.shared.models.identity import RecordKey, require_text
from dd_viewer.shared.models.evidence import Evidence
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.snapshot import freeze


@dataclass(frozen=True, slots=True)
class ReferenceClaim:
    target_type: str
    target_data_id: str
    evidence: Evidence

    def __post_init__(self):
        require_text(self.target_type, "target_type")
        require_text(self.target_data_id, "target_data_id")
        if not isinstance(self.evidence, Evidence):
            raise TypeError("typed evidence required")


@dataclass(frozen=True, slots=True)
class RecordCandidate:
    key: RecordKey
    file_ref: FileRef
    raw_data: Any = field(repr=False)
    parsed_data: Any
    evidence: tuple[Evidence, ...]
    claims: tuple[ReferenceClaim, ...] = ()

    def __post_init__(self):
        self.file_ref.require_exact()
        if self.file_ref.source_id != self.key.source_id:
            raise ValueError("source mismatch")
        evidence, claims = tuple(self.evidence), tuple(self.claims)
        if not evidence or any(not isinstance(e, Evidence) or e.file_ref != self.file_ref for e in evidence):
            raise ValueError("candidate requires matching file evidence")
        if any(not isinstance(c, ReferenceClaim) or c.evidence.file_ref != self.file_ref for c in claims):
            raise ValueError("claim evidence file mismatch")
        object.__setattr__(self, "evidence", evidence)
        object.__setattr__(self, "claims", claims)
        object.__setattr__(self, "raw_data", freeze(self.raw_data))
        object.__setattr__(self, "parsed_data", freeze(self.parsed_data))


@dataclass(frozen=True, slots=True)
class NormalizationReport:
    candidates: tuple[RecordCandidate, ...]
    diagnostics: tuple[str, ...]
    complete: bool
