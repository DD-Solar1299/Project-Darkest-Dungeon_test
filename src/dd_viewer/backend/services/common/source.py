"""A01 preview/application boundary with injected registration store.
No persistent settings or automatic refresh dispatch in this slice.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from uuid import UUID, uuid4
from dd_viewer.backend.discovery.sources import inspect_root, SourceCandidate
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.source_scope import SourceScope


class RegistrationStore(Protocol):
    def list_scopes(self) -> tuple[SourceScope, ...]: ...
    def replace(self, expected: tuple[SourceScope, ...], updated: tuple[SourceScope, ...]) -> None: ...


@dataclass(frozen=True, slots=True)
class RefreshSource:
    source_id: UUID
    source_revision: int


class SourceService:
    def __init__(self, store: RegistrationStore):
        self._store = store

    def preview(self, path: Path, source_type: SourceType):
        return inspect_root(path, source_type)

    def list_scopes(self):
        return self._store.list_scopes()

    def apply_selected(self, candidate: SourceCandidate, *, confirmed: bool):
        """Explicit selection by trusted caller, NOT a permission/approval issuer."""
        if confirmed is not True:
            raise ValueError("selection not confirmed")
        latest = inspect_root(candidate.path, candidate.source_type, provider=candidate.provider, build_id=candidate.build_id)
        if latest != candidate or latest.status not in (SourceStatus.CANDIDATE, SourceStatus.EMPTY):
            raise ValueError("candidate stale or invalid")
        previous = self._store.list_scopes()
        new = candidate.path
        for scope in previous:
            old = scope.root
            if candidate.root_identity is not None and scope.root_identity == candidate.root_identity and new != old:
                raise ValueError("same physical source needs explicit reconciliation")
            if new == old and scope.ref.source_type == candidate.source_type:
                if scope.root_identity != candidate.root_identity or scope.exclusions != candidate.exclusions:
                    raise ValueError("changed scope needs explicit reconciliation")
                return scope, None
            if candidate.source_type is SourceType.BASE_GAME and scope.ref.source_type is SourceType.BASE_GAME:
                raise ValueError("one base source only")
            if new == old or new.is_relative_to(old) or old.is_relative_to(new):
                # Explicit Base/mods ownership exception only.
                base, mod, mod_type, excluded = (old, new, candidate.source_type, scope.exclusions) if scope.ref.source_type is SourceType.BASE_GAME else (new, old, scope.ref.source_type, candidate.exclusions)
                if not (mod_type is SourceType.LOCAL_MOD and "mods" in excluded and mod.is_relative_to(base / "mods")):
                    raise ValueError("overlapping roots")
        ref = SourceRef(uuid4(), candidate.source_type, uuid4(), 0, candidate.status)
        scope = SourceScope(ref, new, candidate.exclusions, root_identity=candidate.root_identity)
        self._store.replace(previous, (*previous, scope))
        return scope, RefreshSource(ref.source_id, ref.source_revision)
