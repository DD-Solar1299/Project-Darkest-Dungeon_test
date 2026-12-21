"""SCN-HOME purpose entries: Home doors for scenarios A-H (CR-UX-SCN-001).

Each entry is only a named bundle of existing internal addresses. It grants no capability,
reads no data and never invents a destination; whether a target opens is still decided by
the NavigationService (unbuilt routes stay visible but disabled with their reason).
"""
from dataclasses import dataclass
from dd_viewer.shared.models.address import Address

QUICK_ROUTE = "quick"  # opens the quick lookup window, not a page


@dataclass(frozen=True, slots=True)
class PurposeEntry:
    key: str
    scenario: str
    targets: tuple[Address, ...]

    def __post_init__(self):
        if not isinstance(self.key, str) or len(self.key) != 1 or not self.key.isalpha():
            raise ValueError("purpose key")
        if not self.targets or not all(isinstance(t, Address) for t in self.targets):
            raise ValueError("purpose targets")


def _entry(key, scenario, *routes):
    return PurposeEntry(key, scenario, tuple(Address(r) for r in routes))


PURPOSES = (
    _entry("a", "A", "hero.list", "hero.codex", "codex.quirk", "monster.list"),
    _entry("b", "B", "tools.mod_manager", "data.local", "data.steam"),
    _entry("c", "C", "data.workspace", "tools.mod_builder", "hero.skin", "data.export"),
    _entry("d", "D", "hero.viewer", "hero.skin", "hero.codex"),
    _entry("e", "E", "hero.viewer", "hero.build", "favorites"),
    _entry("f", "F", "resume", "hero.build", "hero.codex", "codex.skill"),
    _entry("g", "G", "tools.mod_manager", "data.custom", "tools.translation"),
    _entry("h", "H", QUICK_ROUTE, "favorites", "hero.list"),
)
PURPOSE_KEYS = tuple(p.key for p in PURPOSES)


def purpose(key):
    return next((p for p in PURPOSES if p.key == key), None)
