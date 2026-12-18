"""Unpublished candidates and direct reference claims."""
from dataclasses import dataclass, field
from typing import Any
from dd_viewer.shared.models.identity import RecordKey
from dd_viewer.shared.models.evidence import Evidence
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.snapshot import freeze


@dataclass(frozen=True, slots=True)
class ReferenceClaim:
    target_type: str
    target_data_id: str
    evidence: Evidence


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
        object.__setattr__(self, "raw_data", freeze(self.raw_data))
        object.__setattr__(self, "parsed_data", freeze(self.parsed_data))


@dataclass(frozen=True, slots=True)
class NormalizationReport:
    candidates: tuple[RecordCandidate, ...]
    diagnostics: tuple[str, ...]
    complete: bool
