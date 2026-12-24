"""Internal, non-wire source scope. No filesystem operations."""
from dataclasses import dataclass, field
from pathlib import Path
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.file_ref import _relative_path


@dataclass(frozen=True, slots=True)
class SourceScope:
    ref: SourceRef
    root: Path = field(repr=False)
    exclusions: tuple[str, ...] = ()
    context: tuple[str, ...] = ()
    root_identity: tuple[int, int] | None = None

    def __post_init__(self):
        if not isinstance(self.ref, SourceRef) or not isinstance(self.root, Path) or not self.root.is_absolute() or ".." in self.root.parts:
            raise ValueError("exact source and explicit absolute root required")
        if self.ref.source_type not in (SourceType.BASE_GAME, SourceType.LOCAL_MOD, SourceType.STEAM_MOD, SourceType.USER_CUSTOM):
            raise ValueError("only four read-only content source types")
        if self.ref.status not in (SourceStatus.CANDIDATE, SourceStatus.VALID, SourceStatus.EMPTY):
            raise ValueError("source not eligible for scoped reads")
        if self.root == self.root.parent:
            raise ValueError("drive/root-wide scope forbidden")
        if self.root_identity is not None and (type(self.root_identity) is not tuple or len(self.root_identity) != 2 or any(type(x) is not int for x in self.root_identity)):
            raise ValueError("invalid root identity")
        values = tuple(self.exclusions)
        if any(not _relative_path(x) for x in values):
            raise ValueError("unsafe exclusion")
        object.__setattr__(self, "exclusions", values)
        context = tuple(self.context)
        if any(type(value) is not str for value in context):
            raise ValueError("text source context required")
        object.__setattr__(self, "context", context)

    @property
    def read_exclusions(self):
        """Case-folded paths never read from this source (with everything below them).
        Base game: the game's own ``mods`` folder holds separate mods, and a nested ``dlc/dlc`` copy is
        not content the game loads (it sees ``dlc/dlc`` as one DLC without data folders); both used to be
        indexed as base game records (observed on a real install: ~63% of 37,624 files)."""
        values = tuple(x.casefold() for x in self.exclusions)
        if self.ref.source_type is SourceType.BASE_GAME:
            values += tuple(x for x in BASE_GAME_EXCLUSIONS if x not in values)
        elif self.ref.source_type is SourceType.USER_CUSTOM and "mods" not in values:
            values += ("mods",)     # a pack copied over the game: the mods inside it are sources of their own
        return values

    def may_hold(self, inner):
        """The one allowed nesting: a mod below the ``mods`` folder of a game or of a pack copied over the game."""
        types = {SourceType.BASE_GAME: (SourceType.LOCAL_MOD,),
                 SourceType.USER_CUSTOM: (SourceType.LOCAL_MOD, SourceType.USER_CUSTOM)}.get(self.ref.source_type, ())
        mods = self.root / "mods"
        return inner.ref.source_type in types and inner.root != mods and inner.root.is_relative_to(mods)


def used_scopes(scopes):
    """What the screens read. Several games may be registered (Black Reliquary runs on its own); only the first
    one is in use, and mods inside another game's folder rest together with that game."""
    scopes = tuple(scopes)
    games = [s for s in scopes if s.ref.source_type is SourceType.BASE_GAME]
    resting = tuple(s.root for s in games[1:])
    return tuple(s for s in scopes if not any(s.root == r or s.root.is_relative_to(r) for r in resting))


BASE_GAME_EXCLUSIONS = ("mods", "dlc/dlc")
