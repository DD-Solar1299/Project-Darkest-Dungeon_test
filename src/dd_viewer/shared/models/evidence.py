"""Evidence keeps origin and verification distinct from inferred confidence."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from uuid import UUID

from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.identity import require_text, require_uuid, Fingerprint
from dd_viewer.shared.models.snapshot import Verification, freeze


class EvidenceType(str, Enum):
    DIRECT_ID = "direct_id"
    FILE_PATH = "file_path"
    PATTERN = "pattern"
    USER = "user"
    AI = "ai"


@dataclass(frozen=True, slots=True)
class Evidence:
    source_id: UUID
    file_ref: FileRef
    span: str
    raw_value: Any = field(repr=False)
    evidence_type: EvidenceType
    verification: Verification = Verification.UNKNOWN
    parser_version: str | None = None
    confidence: float | None = None
    fingerprint: Fingerprint | None = None

    def __post_init__(self):
        require_uuid(self.source_id, "source_id")
        if not isinstance(self.file_ref, FileRef):
            raise TypeError("typed FileRef required")
        self.file_ref.require_exact()
        if self.source_id != self.file_ref.source_id:
            raise ValueError("evidence source mismatch")
        require_text(self.span, "span")
        if not isinstance(self.evidence_type, EvidenceType) or not isinstance(self.verification, Verification):
            raise ValueError("typed evidence and verification required")
        if self.parser_version is not None:
            require_text(self.parser_version, "parser_version")
        if self.confidence is not None and (
            type(self.confidence) not in (int, float) or not 0 <= self.confidence <= 1
        ):
            raise ValueError("confidence must be between zero and one")
        if self.fingerprint is not None and not isinstance(self.fingerprint, Fingerprint):
            raise TypeError("typed fingerprint required")
        if self.fingerprint is not None and self.file_ref.fingerprint is not None and self.fingerprint != self.file_ref.fingerprint:
            raise ValueError("fingerprint mismatch")
        object.__setattr__(self, "raw_value", freeze(self.raw_value))
