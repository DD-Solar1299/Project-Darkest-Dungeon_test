"""Exact lexical edit input; no supported-game-schema or write authority."""
from dataclasses import dataclass,field
from uuid import UUID
from dd_viewer.shared.models.identity import Fingerprint,require_uuid
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.parsed import ParseStatus
from dd_viewer.shared.models.validation import RuleVerification

@dataclass(frozen=True,slots=True)
class TokenEdit:
    file_id: UUID
    expected: Fingerprint
    start: int
    end: int
    replacement: bytes=field(repr=False)
    def __post_init__(self):
        require_uuid(self.file_id,"file_id")
        if not isinstance(self.expected,Fingerprint) or type(self.start) is not int or type(self.end) is not int or not 0<=self.start<self.end:
            raise ValueError("exact nonempty byte span and fingerprint required")
        if type(self.replacement) is not bytes or not self.replacement:
            raise ValueError("nonempty immutable token required")

@dataclass(frozen=True,slots=True)
class FileInspection:
    file_id: UUID
    path: str
    fingerprint: Fingerprint
    kind: FileKind
    syntax: ParseStatus
    preservation: RuleVerification
    reason: str
