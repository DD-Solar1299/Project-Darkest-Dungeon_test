"""Read-only Codex content evidence, not a new relationship store."""
from dataclasses import dataclass
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.evidence import Evidence

@dataclass(frozen=True,slots=True)
class CodexRelatedEntry:
    category: str
    data_id: str
    ref: RecordRef|None
    classification: str
    summary: str
    path: tuple[RecordRef,...]
    evidence: tuple[Evidence,...]
    resolution: str

@dataclass(frozen=True,slots=True)
class CodexRelatedReport:
    hero_ref: RecordRef
    index_revision: int
    entries: tuple[CodexRelatedEntry,...]
    coverage: str
    unsupported_categories: tuple[str,...]
    limitations: tuple[str,...]
