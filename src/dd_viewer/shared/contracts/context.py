"""Request, preview and navigation DTOs. A DTO is not authorization."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from dd_viewer.shared.models.identity import RecordRef, Fingerprint, require_revision, require_text, require_uuid
from dd_viewer.shared.models.snapshot import freeze, Verification


@dataclass(frozen=True, slots=True)
class RequestContext:
    """Only the trusted adapter may establish authority; never trust caller-constructed context."""
    caller: str
    capability: str
    scope: str
    operation_id: UUID
    session_id: UUID | None = None

    def __post_init__(self):
        for name in ("caller", "capability", "scope"):
            require_text(getattr(self, name), name)
        require_uuid(self.operation_id, "operation_id")
        if self.session_id is not None:
            require_uuid(self.session_id, "session_id")


@dataclass(frozen=True, slots=True)
class ChangePreview:
    preview_id: UUID
    workspace_id: UUID
    base_revision: int
    changes: tuple[Any, ...]
    conflicts: tuple[Any, ...]
    validation: Verification
    approval_scope: str

    def __post_init__(self):
        require_uuid(self.preview_id, "preview_id")
        require_uuid(self.workspace_id, "workspace_id")
        require_revision(self.base_revision, "base_revision")
        require_text(self.approval_scope, "approval_scope")
        if not isinstance(self.validation, Verification):
            raise TypeError("typed validation required")
        for name in ("changes", "conflicts"):
            value = getattr(self, name)
            if not isinstance(value, (tuple, list)):
                raise TypeError(f"{name} must be a sequence")
            object.__setattr__(self, name, freeze(value))


@dataclass(frozen=True, slots=True)
class ApprovalRef:
    """Opaque reference only. No issuer, validator, or permission-grant method here."""
    token: str = field(repr=False)
    purpose: str
    operation_id: UUID
    target_id: UUID
    expected_revision: int
    plan_fingerprint: Fingerprint
    request_context: RequestContext
    destination_fingerprint: Fingerprint | None = None
    overwrite_scope: str | None = None

    def __post_init__(self):
        require_text(self.token, "token")
        require_text(self.purpose, "purpose")
        require_uuid(self.operation_id, "operation_id")
        require_uuid(self.target_id, "target_id")
        require_revision(self.expected_revision, "expected_revision")
        if not isinstance(self.plan_fingerprint, Fingerprint):
            raise TypeError("typed plan fingerprint required")
        if not isinstance(self.request_context, RequestContext) or self.request_context.operation_id != self.operation_id:
            raise ValueError("approval request operation mismatch")
        if self.destination_fingerprint is not None and not isinstance(self.destination_fingerprint, Fingerprint):
            raise TypeError("typed destination fingerprint required")
        if self.overwrite_scope is not None:
            require_text(self.overwrite_scope, "overwrite_scope")
            if self.destination_fingerprint is None:
                raise ValueError("overwrite scope requires destination fingerprint")


@dataclass(frozen=True, slots=True)
class NavigationContext:
    origin_route: str
    selected_ref: RecordRef | None = None
    query: str | None = None
    filters: Mapping[str, Any] = field(default_factory=dict)
    sort: tuple[str, ...] = ()
    scroll: int = 0
    workspace_ref: UUID | None = None
    build_ref: UUID | None = None

    def __post_init__(self):
        require_text(self.origin_route, "origin_route")
        if self.selected_ref is not None and not isinstance(self.selected_ref, RecordRef):
            raise TypeError("typed selected_ref required")
        if self.query is not None and not isinstance(self.query, str):
            raise TypeError("query must be text")
        if not isinstance(self.filters, Mapping):
            raise TypeError("filters must be a mapping")
        object.__setattr__(self, "filters", freeze(self.filters))
        if not isinstance(self.sort, (list, tuple)):
            raise TypeError("sort must be a sequence")
        for key in self.sort:
            require_text(key, "sort key")
        object.__setattr__(self, "sort", tuple(self.sort))
        require_revision(self.scroll, "scroll")
        for name in ("workspace_ref", "build_ref"):
            if getattr(self, name) is not None:
                require_uuid(getattr(self, name), name)
