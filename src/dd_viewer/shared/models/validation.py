"""Validation scope/evidence DTOs. Reports are not write authorization."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.identity import Fingerprint,require_uuid,require_revision,require_text
from dd_viewer.shared.models.workspace import WorkspaceRef
from dd_viewer.shared.errors import Severity

class ValidationScope(str,Enum):
    DOMAIN="DOMAIN"
    INTEGRATION="INTEGRATION"
    FINAL="FINAL"

class BlockingPolicy(str,Enum):
    SAVE_BLOCK="SAVE_BLOCK"
    EXPORT_BLOCK="EXPORT_BLOCK"
    WARNING="WARNING"

class RuleVerification(str,Enum):
    PASS="PASS"
    FAIL="FAIL"
    UNKNOWN="UNKNOWN"
    NOT_APPLICABLE="NOT_APPLICABLE"
    NOT_RUN="NOT_RUN"


@dataclass(frozen=True,slots=True)
class ValidationContext:
    workspace_id: UUID
    committed_ref: WorkspaceRef|None
    draft_generation: int|None
    input_fingerprint: Fingerprint
    index_revision: int
    ruleset_version: str
    scope: ValidationScope

    def __post_init__(self):
        require_uuid(self.workspace_id,"workspace_id")
        require_revision(self.index_revision,"index_revision")
        require_text(self.ruleset_version,"ruleset_version")
        if not isinstance(self.input_fingerprint,Fingerprint) or not isinstance(self.scope,ValidationScope):
            raise TypeError("typed fingerprint and scope required")
        if self.committed_ref is not None and (not isinstance(self.committed_ref,WorkspaceRef) or self.committed_ref.workspace_id!=self.workspace_id):
            raise ValueError("workspace ref mismatch")
        if self.draft_generation is not None:
            require_revision(self.draft_generation,"draft_generation")
        elif self.committed_ref is None:
            raise ValueError("committed or draft context required")


@dataclass(frozen=True,slots=True)
class RuleSpec:
    rule_id: str
    version: str
    target: str
    scope: ValidationScope
    mandatory: bool
    policy: BlockingPolicy

    def __post_init__(self):
        for key in ("rule_id","version","target"):
            require_text(getattr(self,key),key)
        if not isinstance(self.scope,ValidationScope) or not isinstance(self.policy,BlockingPolicy) or type(self.mandatory) is not bool:
            raise TypeError("typed rule metadata required")
        if self.mandatory==(self.policy is BlockingPolicy.WARNING):
            raise ValueError("mandatory rule must declare blocking effect; optional warning only")


@dataclass(frozen=True,slots=True)
class RuleObservation:
    spec: RuleSpec
    verification: RuleVerification
    severity: Severity
    evidence: tuple[Fingerprint,...]=()
    reason: str|None=None

    def __post_init__(self):
        if not isinstance(self.spec,RuleSpec) or not isinstance(self.verification,RuleVerification) or not isinstance(self.severity,Severity):
            raise TypeError("typed rule observation required")
        if type(self.evidence) is not tuple or any(not isinstance(v,Fingerprint) for v in self.evidence):
            raise TypeError("immutable typed evidence required")
        if self.reason is not None:
            require_text(self.reason,"reason")


@dataclass(frozen=True,slots=True)
class ValidationReport:
    report_id: UUID
    context: ValidationContext
    results: tuple[RuleObservation,...]
    save_blockers: tuple[str,...]
    export_blockers: tuple[str,...]

    @property
    def save_allowed(self):
        return not self.save_blockers

    @property
    def export_allowed(self):
        return not self.save_blockers and not self.export_blockers
