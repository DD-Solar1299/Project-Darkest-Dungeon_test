"""A01 preview/application boundary with injected registration store.
No persistent settings or automatic refresh dispatch in this slice.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from uuid import UUID, uuid4
from dd_viewer.backend.discovery.sources import inspect_root, SourceCandidate, discover_selected, read_steam_library_metadata
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.source_scope import SourceScope


class RegistrationStore(Protocol):
    def list_scopes(self) -> tuple[SourceScope, ...]: ...
    def replace(self, expected: tuple[SourceScope, ...], updated: tuple[SourceScope, ...]) -> None: ...


@dataclass(frozen=True, slots=True)
class RefreshSource:
    source_id: UUID
    source_revision: int


@dataclass(frozen=True, slots=True)
class RelocationPreview:
    original: SourceRef
    previous_status: SourceStatus
    candidate: SourceCandidate
    stat_identity_matches: bool
    reconciliation_candidate: bool
    # A matching stat tuple is not verified physical identity across machines/volumes.
    same_identity_rebind_enabled: bool = False


class SourceService:
    def __init__(self, store: RegistrationStore, *, protected_roots=(), managed_root=None):
        self._store = store
        # The one folder inside the app data folder that may hold sources: mods unpacked from a dropped file.
        self.managed_root = Path(managed_root) if managed_root is not None else None
        self._protected_roots = tuple(Path(p) for p in protected_roots)
        if any(not p.is_absolute() or '..' in p.parts for p in self._protected_roots):
            raise ValueError("explicit protected roots required")

    def is_protected(self, path):
        """True for a program or app data folder (or a folder around one); unpacked mods are allowed."""
        path = Path(path)
        if self.managed_root is not None and path != self.managed_root and path.is_relative_to(self.managed_root):
            return False
        return any(path == p or path.is_relative_to(p) or p.is_relative_to(path) for p in self._protected_roots)

    def preview(self, path: Path, source_type: SourceType):
        return inspect_root(path, source_type)

    def list_scopes(self):
        return self._store.list_scopes()

    def discover(self, *, manual=(), steam_libraries=(), local_containers=()):
        """Only caller-selected roots; candidates do not change registration."""
        return discover_selected(manual=manual,steam_libraries=steam_libraries,local_containers=local_containers)

    def steam_library_preview(self, steam_root):
        """Read library path candidates; caller explicitly selects which to inspect."""
        return read_steam_library_metadata(steam_root)

    def relocation_preview(self, source_id, path, *, expected_revision):
        """Observe potential same-identity movement without granting a rebind."""
        matches = [s for s in self._store.list_scopes() if s.ref.source_id == source_id]
        if len(matches) != 1 or matches[0].ref.source_revision != expected_revision:
            raise ValueError("unknown or stale registration")
        scope = matches[0]
        previous = inspect_root(scope.root,scope.ref.source_type)
        candidate = inspect_root(path,scope.ref.source_type)
        identity_match = (scope.root_identity is not None and candidate.root_identity == scope.root_identity)
        eligible = previous.status is SourceStatus.MISSING and candidate.status in (SourceStatus.CANDIDATE,SourceStatus.EMPTY)
        return RelocationPreview(scope.ref,previous.status,candidate,identity_match,eligible and identity_match)


    def apply_selected(self, candidate: SourceCandidate, *, confirmed: bool):
        """Explicit selection by trusted caller, NOT a permission/approval issuer."""
        if confirmed is not True:
            raise ValueError("selection not confirmed")
        latest = inspect_root(candidate.path, candidate.source_type, provider=candidate.provider, build_id=candidate.build_id)
        if latest != candidate or latest.status not in (SourceStatus.CANDIDATE, SourceStatus.EMPTY):
            raise ValueError("candidate stale or invalid")
        previous = self._store.list_scopes()
        new = candidate.path
        if self.is_protected(new):
            raise ValueError("source overlaps protected app/workspace/export root")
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
                if not (SourceType.BASE_GAME in (scope.ref.source_type, candidate.source_type) and mod_type is SourceType.LOCAL_MOD and "mods" in excluded and mod.is_relative_to(base / "mods")):
                    raise ValueError("overlapping roots")
        ref = SourceRef(uuid4(), candidate.source_type, uuid4(), 0, candidate.status)
        scope = SourceScope(ref, new, candidate.exclusions, root_identity=candidate.root_identity)
        self._store.replace(previous, (*previous, scope))
        return scope, RefreshSource(ref.source_id, ref.source_revision)


    def revalidate(self, source_id):
        """Return a fresh observation; never overwrite registered identity or status implicitly."""
        matches = [s for s in self._store.list_scopes() if s.ref.source_id == source_id]
        if len(matches) != 1:
            raise ValueError("unknown or ambiguous registered source")
        scope = matches[0]
        candidate = inspect_root(scope.root, scope.ref.source_type)
        if candidate.root_identity is not None and candidate.root_identity != scope.root_identity:
            return candidate, False
        return candidate, candidate.status in (SourceStatus.CANDIDATE, SourceStatus.EMPTY) and candidate.exclusions == scope.exclusions

    def unregister(self, source_id, *, expected_revision, confirmed: bool, busy: bool):
        """Remove registration only; caller handles derived index and refresh independently."""
        if confirmed is not True or busy is not False:
            raise ValueError("registration removal not permitted")
        previous = self._store.list_scopes()
        matches = [s for s in previous if s.ref.source_id == source_id]
        if len(matches) != 1 or matches[0].ref.source_revision != expected_revision:
            raise ValueError("unknown or stale registration")
        self._store.replace(previous, tuple(s for s in previous if s.ref.source_id != source_id))
        return matches[0].ref


    def replace_selected(self, source_id, candidate: SourceCandidate, *, expected_revision, confirmed: bool, busy: bool):
        """Replace a registered root with a *new* source identity.
        Same-physical moves need a separately verified reconciliation; never guess.
        Registration replacement is atomic through the injected store only.
        """
        if confirmed is not True or busy is not False:
            raise ValueError("source replacement not permitted")
        previous = self._store.list_scopes()
        matches = [s for s in previous if s.ref.source_id == source_id]
        if len(matches) != 1 or matches[0].ref.source_revision != expected_revision:
            raise ValueError("unknown or stale registration")
        old = matches[0]
        if candidate.source_type != old.ref.source_type:
            raise ValueError("source type changed")
        latest = inspect_root(candidate.path, candidate.source_type, provider=candidate.provider, build_id=candidate.build_id)
        if latest != candidate or latest.status not in (SourceStatus.CANDIDATE, SourceStatus.EMPTY):
            raise ValueError("candidate stale or invalid")
        new = candidate.path
        if new == old.root or latest.root_identity == old.root_identity:
            raise ValueError("same-root change requires explicit identity reconciliation")
        if any(new == p or new.is_relative_to(p) or p.is_relative_to(new) for p in self._protected_roots):
            raise ValueError("source overlaps protected root")
        others = tuple(s for s in previous if s.ref.source_id != source_id)
        for scope in others:
            # Do not silently detach nested registrations or move their paths.
            if scope.root.is_relative_to(old.root) or old.root.is_relative_to(scope.root):
                raise ValueError("nested registration needs separate reconciliation")
            if scope.root == new or scope.root.is_relative_to(new) or new.is_relative_to(scope.root) or scope.root_identity == latest.root_identity:
                raise ValueError("new root overlaps a registered source")
        ref = SourceRef(uuid4(), latest.source_type, uuid4(), 0, latest.status)
        updated = SourceScope(ref, new, latest.exclusions, root_identity=latest.root_identity)
        self._store.replace(previous, tuple(updated if s.ref.source_id == source_id else s for s in previous))
        return old.ref, updated, RefreshSource(ref.source_id, ref.source_revision)
