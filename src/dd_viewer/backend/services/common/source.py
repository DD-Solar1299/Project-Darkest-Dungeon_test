"""A01 preview/application boundary with injected registration store.
No persistent settings or automatic refresh dispatch in this slice.
"""
from dataclasses import dataclass, replace
from pathlib import Path
import sys
from typing import Protocol
from uuid import UUID, uuid4
from dd_viewer.backend.discovery.sources import (MAC_DATA, in_mac_app, inspect_root, SourceCandidate,
    default_games, discover_selected, fixed_drives, game_data_folder, read_steam_library_metadata, source_note, steam_game_folder,
    steam_libraries)
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.registration import MAX_GAMES
from dd_viewer.shared.models.source_scope import SourceScope, used_scopes


class RegistrationStore(Protocol):
    def list_scopes(self) -> tuple[SourceScope, ...]: ...
    def replace(self, expected: tuple[SourceScope, ...], updated: tuple[SourceScope, ...]) -> None: ...


class RegistrationRefused(ValueError):
    """``reason``: protected, same_folder, other_type, overlap, changed, too_many_games."""
    def __init__(self, reason, text):
        super().__init__(text)
        self.reason = reason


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


WORKSHOP_FOLDER = "262060"           # Steam app id: steamapps/workshop/content/262060


def workshop_folder(game: Path):
    """Workshop folder of the Steam library the game is installed in; None for a copy outside Steam."""
    if in_mac_app(game):                 # <game>/_osx/Darkest.app/Contents/Resources/data
        game = game.parents[len(MAC_DATA) + 1]
    library = game.parent.parent
    if game.parent.name.casefold() != "common" or library.name.casefold() != "steamapps":
        return None
    return library / "workshop" / "content" / WORKSHOP_FOLDER


def _moved(scope, candidate):
    ref = replace(scope.ref, source_revision=scope.ref.source_revision + 1, status=candidate.status)
    return SourceScope(ref, candidate.path, candidate.exclusions, scope.context, root_identity=candidate.root_identity)


class SourceService:
    def __init__(self, store: RegistrationStore, *, protected_roots=(), managed_root=None):
        self._store = store
        self._defaults = None            # what ``find_defaults`` found last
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

    def used_scopes(self):
        return used_scopes(self._store.list_scopes())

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
            raise RegistrationRefused("changed", "candidate stale or invalid")
        previous = self._store.list_scopes()
        new = candidate.path
        if self.is_protected(new):
            raise RegistrationRefused("protected", "source overlaps protected app/workspace/export root")
        for scope in previous:
            old = scope.root
            if candidate.root_identity is not None and scope.root_identity == candidate.root_identity and new != old:
                raise RegistrationRefused("same_folder", "same physical source needs explicit reconciliation")
            if new == old and scope.ref.source_type == candidate.source_type:
                if scope.root_identity != candidate.root_identity:
                    raise RegistrationRefused("changed", "changed scope needs explicit reconciliation")
                return scope, None
        ref = SourceRef(uuid4(), candidate.source_type, uuid4(), 0, candidate.status)
        added = SourceScope(ref, new, candidate.exclusions, root_identity=candidate.root_identity)
        for scope in previous:
            old = scope.root
            if new == old:
                raise RegistrationRefused("other_type", "folder registered as another type")
            if (new.is_relative_to(old) or old.is_relative_to(new)) and not (scope.may_hold(added) or added.may_hold(scope)):
                raise RegistrationRefused("overlap", "overlapping roots")
        games = [s for s in previous if s.ref.source_type is SourceType.BASE_GAME]
        if candidate.source_type is SourceType.BASE_GAME and len(games) >= MAX_GAMES:
            raise RegistrationRefused("too_many_games", "too many registered games")
        if candidate.source_type is SourceType.BASE_GAME and games and not games[0].root.is_dir():
            updated = (added, *previous)       # the game in use is gone, so the new one takes its place
        else:
            updated = (*previous, added)
        self._store.replace(previous, updated)
        return added, RefreshSource(ref.source_id, ref.source_revision)

    def moved_from(self, candidate: SourceCandidate):
        """The registration this folder belonged to before it was moved, renamed or put back; None when it is new."""
        for scope in self._store.list_scopes():
            if scope.ref.source_type is not candidate.source_type:
                continue
            if scope.root == candidate.path:
                return scope if scope.root_identity != candidate.root_identity else None
            if candidate.root_identity is not None and scope.root_identity == candidate.root_identity and not scope.root.is_dir():
                return scope
        return None

    def relocate(self, source_id, candidate: SourceCandidate, *, expected_revision, confirmed: bool):
        """Point a registration to the folder the user picked. It keeps its identity, so favourites and mod lists
        stay; the content is read again. Other missing sources that sat beside or below the old folder are followed
        when the same place next to the new folder holds a valid source. Returns the changed scopes, asked one first."""
        if confirmed is not True:
            raise ValueError("selection not confirmed")
        latest = inspect_root(candidate.path, candidate.source_type, provider=candidate.provider, build_id=candidate.build_id)
        if latest != candidate or latest.status not in (SourceStatus.CANDIDATE, SourceStatus.EMPTY):
            raise RegistrationRefused("changed", "candidate stale or invalid")
        if self.is_protected(candidate.path):
            raise RegistrationRefused("protected", "source overlaps protected app/workspace/export root")
        previous = self._store.list_scopes()
        old = next((s for s in previous if s.ref.source_id == source_id), None)
        if old is None or old.ref.source_revision != expected_revision or old.ref.source_type is not candidate.source_type:
            raise ValueError("unknown or stale registration")
        moved = {source_id: _moved(old, latest)}
        before, after = old.root, candidate.path
        while before.name == after.name and before != before.parent and after != after.parent:
            before, after = before.parent, after.parent
        taken = {s.root for s in previous} | {candidate.path}
        for scope in previous:
            if scope.ref.source_id == source_id or not scope.root.is_relative_to(before):
                continue
            target = after / scope.root.relative_to(before)
            if scope.root.is_dir():
                if target != scope.root or not target.is_relative_to(candidate.path):
                    continue               # still where it was; only a folder put back in place is looked at again
                found = inspect_root(target, scope.ref.source_type)
                if found.status is SourceStatus.CANDIDATE and found.root_identity != scope.root_identity:
                    moved[scope.ref.source_id] = _moved(scope, found)
                continue
            if target in taken or self.is_protected(target):
                continue
            found = inspect_root(target, scope.ref.source_type)
            if found.status is SourceStatus.CANDIDATE:
                moved[scope.ref.source_id] = _moved(scope, found)
        try:
            self._store.replace(previous, tuple(moved.get(s.ref.source_id, s) for s in previous), moved=frozenset(moved))
        except ValueError as error:
            raise RegistrationRefused("overlap", str(error)) from error
        return tuple(moved.values())

    def use_game(self, source_id, *, expected_revision):
        """Make a registered game the one the screens read. Nothing is read or changed on disk."""
        previous = self._store.list_scopes()
        chosen = next((s for s in previous if s.ref.source_id == source_id), None)
        if chosen is None or chosen.ref.source_revision != expected_revision or chosen.ref.source_type is not SourceType.BASE_GAME:
            raise ValueError("unknown or stale registration")
        self._store.replace(previous, (chosen, *(s for s in previous if s is not chosen)))
        return chosen

    def suggested_folders(self):
        """((type, folder), ...): where the mods of the game in use normally are. Only folders that exist.
        Before a game is registered: the game itself, when it was found."""
        game = next((s.root for s in self.used_scopes() if s.ref.source_type is SourceType.BASE_GAME), None)
        if game is None:
            found = (steam_game_folder(sys.platform, Path.home()) if self._defaults is None
                     else next((p for kind, p in self._defaults if kind is SourceType.BASE_GAME), None))
            return ((SourceType.BASE_GAME, found),) if found is not None else ()
        rows = ((SourceType.LOCAL_MOD, game / "mods"), (SourceType.STEAM_MOD, workshop_folder(game)))
        return tuple((kind, folder) for kind, folder in rows if folder is not None and folder.is_dir())

    def find_defaults(self):
        """Look for the default folders again: ((type, folder), ...) of the original game, Black Reliquary, the
        original's ``mods`` and the Workshop folder. Folders are only listed.

        A registered original game that is still there is the one whose mods count, wherever it is."""
        libraries = steam_libraries(sys.platform, Path.home())
        games = default_games(libraries, fixed_drives())
        games = {name: game_data_folder(folder) for name, folder in games.items()}
        rows = [(SourceType.BASE_GAME, games[name]) for name in ("original", "reliquary") if name in games]
        mine = next((s.root for s in self._store.list_scopes() if s.ref.source_type is SourceType.BASE_GAME
            and s.root.is_dir() and source_note(s.root, SourceType.BASE_GAME) != "reliquary"), games.get("original"))
        if mine is not None and (mine / "mods").is_dir():
            rows.append((SourceType.LOCAL_MOD, mine / "mods"))
        shops = [workshop_folder(mine)] if mine is not None else []
        shops += [library / "steamapps" / "workshop" / "content" / WORKSHOP_FOLDER for library in libraries]
        shop = next((folder for folder in shops if folder is not None and folder.is_dir()), None)
        if shop is not None:
            rows.append((SourceType.STEAM_MOD, shop))
        self._defaults = tuple(rows)
        return self._defaults

    @property
    def defaults(self):
        return self._defaults or ()

    def is_default(self, scope):
        """Is this registration one of the default games, or a mod in a default mod folder?"""
        base = scope.ref.source_type is SourceType.BASE_GAME
        return any(kind is scope.ref.source_type and (scope.root if base else scope.root.parent) == folder
                   for kind, folder in self.defaults)

    def revalidate(self, source_id):
        """Return a fresh observation; never overwrite registered identity or status implicitly."""
        matches = [s for s in self._store.list_scopes() if s.ref.source_id == source_id]
        if len(matches) != 1:
            raise ValueError("unknown or ambiguous registered source")
        scope = matches[0]
        candidate = inspect_root(scope.root, scope.ref.source_type)
        if candidate.root_identity is not None and candidate.root_identity != scope.root_identity:
            return candidate, False
        return candidate, candidate.status in (SourceStatus.CANDIDATE, SourceStatus.EMPTY) and (
            # A mods folder may appear in or vanish from a game at any time; it is never read as part of the game.
            candidate.exclusions == scope.exclusions or scope.ref.source_type is SourceType.BASE_GAME)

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
