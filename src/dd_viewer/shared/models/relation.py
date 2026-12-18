"""Relation model — Phase 1: Direct ID / file refs only, confidence 1.0.

No guessing. Every relation must carry Evidence + Confidence.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from uuid import UUID


class RelationType(str, Enum):
    REFERENCES = "REFERENCES"
    USES = "USES"
    EXCLUSIVE_TO = "EXCLUSIVE_TO"
    # Structural rules later — not Phase 1


@dataclass
class Relation:
    from_record_id: UUID
    to_record_id: UUID | None = None
    to_data_id: str | None = None
    to_path: str | None = None  # when relating to a FileRef
    relation_type: RelationType = RelationType.REFERENCES
    evidence_type: str = "direct_id"  # e.g. direct_id | file_path
    evidence_source: str = ""  # e.g. "art.darkest" or file path
    evidence_detail: str = ""  # exact key or line evidence
    confidence: float = 1.0  # Phase 1 locked to 1.0 for accepted relations

    def validate_phase1(self) -> None:
        if self.confidence != 1.0:
            raise ValueError("Phase 1 relations must have confidence == 1.0")
        if self.evidence_type not in ("direct_id", "file_path"):
            raise ValueError("Phase 1 only allows direct_id or file_path evidence")
        if not self.evidence_source.strip() or not self.evidence_detail.strip():
            raise ValueError("Phase 1 relation requires evidence source and detail")
        if self.to_record_id is None and not (self.to_data_id or "").strip() and not (self.to_path or "").strip():
            raise ValueError("Phase 1 relation requires a target")
