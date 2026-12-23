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
        return values


BASE_GAME_EXCLUSIONS = ("mods", "dlc/dlc")
