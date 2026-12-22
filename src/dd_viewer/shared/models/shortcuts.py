"""DIR-02 shortcut list and the ones pinned to the main window. Pure, bounded, validated."""
from dataclasses import dataclass

from dd_viewer.shared.models.address import Address, parse_address

DEFAULT_SHORTCUTS = ("home", "resume", "hero.list", "hero.viewer", "hero.build", "hero.codex", "hero.skin",
                     "hero.settings", "data.workspace", "favorites", "settings")
MAX_SHORTCUTS = 48
MAX_PINNED = 12


@dataclass(frozen=True, slots=True)
class ShortcutSet:
    items: tuple[Address, ...] = tuple(Address(r) for r in DEFAULT_SHORTCUTS)
    pinned: tuple[Address, ...] = ()   # display order in the pinned bar; always a subset of items

    def __post_init__(self):
        for name, values, limit in (("items", self.items, MAX_SHORTCUTS), ("pinned", self.pinned, MAX_PINNED)):
            if (not isinstance(values, tuple) or not all(isinstance(a, Address) for a in values)
                    or len(set(values)) != len(values) or len(values) > limit):
                raise ValueError(name)
        if not set(self.pinned) <= set(self.items):
            raise ValueError("pinned")

    def to_json(self):
        return {"schema_version": 1, "items": [a.format() for a in self.items],
                "pinned": [a.format() for a in self.pinned]}

    @classmethod
    def from_json(cls, data):
        """Strict decode; raises ValueError/TypeError/KeyError on anything unexpected."""
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("schema_version")
        return cls(tuple(parse_address(t) for t in data["items"]), tuple(parse_address(t) for t in data["pinned"]))
