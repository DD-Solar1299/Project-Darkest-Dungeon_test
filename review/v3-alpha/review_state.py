"""V3 UI review state, not a product service or a new approved DTO."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
ALL_SOURCES = (0, 1, 2, 3)
GLOBAL_IDS = ("home", "favorites", "settings")
KINDS = frozenset(("controls", "table", "fields", "raw", "listmode",
    "cardgrid", "stats", "cardlinks", "playback", "preview", "skinpreview",
    "buildmode", "scene", "graph", "battle", "modscope"))


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class ReviewData:
    config: dict
    specs: dict
    catalogs: dict

    @classmethod
    def load(cls, root=ROOT):
        root = Path(root)
        config = load_json(root / "native-review-config.json")
        specs = load_json(root / "screen-specs.json")
        manifest = load_json(root / "manifest.json")
        catalogs = {}
        reference = None
        for item in manifest["catalogs"]:
            doc = load_json(root / item["path"])
            keys = doc["keys"]
            locale = doc["language_id"]
            if (doc["schema_version"] != 1 or locale != item["language_id"]
                    or locale in catalogs or len(keys) != 1189
                    or not all(isinstance(v, str) for v in keys.values())):
                raise ValueError("Invalid original language catalog")
            if reference is None:
                reference = set(keys)
            if set(keys) != reference:
                raise ValueError("Original catalog key mismatch")
            catalogs[locale] = doc
        if len(catalogs) != 14 or not {"en", "ko", "ko-x-project"} <= catalogs.keys():
            raise ValueError("Language inventory mismatch")
        routes = config["routes"]
        ids = {r["id"] for r in routes}
        groups = {g["id"] for g in config["groups"]}
        if (len(routes) != 55 or len(ids) != 55 or len(groups) != 10
                or set(specs["screens"]) != ids
                or ids != {r["id"] for r in manifest["routes"]}
                or any(r["group"] not in groups for r in routes)
                or len(specs["internalViews"]) != 30
                or set(config["icons"]) != groups):
            raise ValueError("Route inventory mismatch")
        if len(specs["screens"]["hero.settings"]["tabs"]) != 14:
            raise ValueError("Hero editor inventory mismatch")
        known = set(catalogs["en"]["keys"]) | set(specs["delta"])
        panels = []
        for screen in specs["screens"].values():
            panels.extend(screen["left"])
            panels.extend(p for t in screen["tabs"] for p in t["panels"])
            if len({t.get("subview", t["title"]) for t in screen["tabs"]}) != len(screen["tabs"]):
                raise ValueError("Duplicate tab identity")
        panels.extend(p for t in specs["settingsTabs"] for p in t["panels"])
        for panel in panels:
            if panel["kind"] not in KINDS or not set(
                [panel["title"], *panel["fields"], *panel["actions"]]
            ) <= known:
                raise ValueError("Panel inventory mismatch")
        for internal in specs["internalViews"]:
            tabs = (specs["settingsTabs"] if internal["route_id"] == "settings"
                    else specs["screens"][internal["route_id"]]["tabs"])
            if not any(t.get("subview") == internal["subview"] for t in tabs):
                raise ValueError("Missing internal view")
        if not set(specs["usedKeys"]) <= reference:
            raise ValueError("Missing original projected key")
        return cls(config, specs, catalogs)

    @property
    def routes(self):
        return {r["id"]: r for r in self.config["routes"]}

    def text(self, key, locale):
        # The official files are not edited. Draft EN/KO overlay is review-only.
        original = self.catalogs.get(locale, {}).get("keys", {})
        if key in original:
            return original[key]
        if key in self.catalogs["en"]["keys"]:
            return self.catalogs["en"]["keys"][key]
        candidate = self.specs["delta"].get(key)
        if candidate:
            return candidate["ko" if locale in ("ko", "ko-x-project") else "en"]
        return key  # defensive display fallback for missing UI keys

    def route_key(self, route):
        if route in self.config["globals"]:
            return self.config["globals"][route]
        return self.routes[route]["key"]


@dataclass(frozen=True)
class UiReadStamp:
    """Local presentation freshness token, never an API RequestContext."""
    route: str
    generation: int
    ordinal: int


@dataclass
class RouteView:
    tab: str | None = None
    mode: str = "grid"
    build: str = "original"
    skin: str = "candidate"
    mod_scope: str = "all"
    speed: float = 1.0
    loop: bool = False
    scroll: int = 0


@dataclass
class ReviewSession:
    data: ReviewData
    route: str = "home"
    history: list[str] = field(default_factory=list)
    views: dict[str, RouteView] = field(default_factory=dict)
    locale: str = "ko-x-project"
    game_locale: str = "en"
    theme: str = "dark"
    scale: int = 100
    scope: tuple[int, ...] = ALL_SOURCES
    pending_scope: tuple[int, ...] | None = None
    generation: int = 0
    ordinal: int = 0
    preferences_draft: dict | None = None
    favorites: set[str] = field(default_factory=set)
    pins: set[str] = field(default_factory=lambda: {"hero"})
    hover: str | None = None
    suppressed: str | None = None
    manual_collapsed: bool = False
    auto_collapsed: bool = False

    @property
    def collapsed(self):
        return self.manual_collapsed or self.auto_collapsed

    def view(self, route=None):
        return self.views.setdefault(route or self.route, RouteView())

    def navigate(self, route):
        if route not in self.data.routes and route not in GLOBAL_IDS:
            return False
        if route == self.route:
            return False
        self.history = (self.history + [self.route])[-100:]
        self.route = route
        self.generation += 1
        return True

    def back(self):
        if not self.history:
            return False
        self.route = self.history.pop()
        self.generation += 1
        return True

    def set_width(self, width):
        self.auto_collapsed = width < 1000
        if self.collapsed:
            self.hover = None

    def expanded(self, group):
        return not self.collapsed and (group in self.pins or self.hover == group)

    def toggle_group(self, group):
        if self.collapsed:
            return
        if group in self.pins:
            self.pins.remove(group)
            self.suppressed = group
        else:
            self.pins.add(group)
        self.hover = None

    def enter(self, group):
        if not self.collapsed and group not in self.pins and group != self.suppressed:
            self.hover = group

    def leave(self, group):
        if self.hover == group:
            self.hover = None
        if self.suppressed == group:
            self.suppressed = None

    def open_scope(self):
        self.pending_scope = self.scope

    def change_source(self, index, selected):
        if self.pending_scope is None or index not in ALL_SOURCES:
            raise ValueError("No staged scope or invalid source")
        values = set(self.pending_scope)
        (values.add if selected else values.discard)(index)
        self.pending_scope = tuple(sorted(values))

    def cancel_scope(self):
        self.pending_scope = None

    def apply_scope(self):
        if self.pending_scope is None:
            return False
        changed = self.scope != self.pending_scope
        self.scope = self.pending_scope
        self.pending_scope = None
        if changed:
            self.generation += 1
        return changed

    def open_preferences(self):
        if self.preferences_draft is None:
            self.preferences_draft = {"locale": self.locale, "game_locale": self.game_locale,
                                      "theme": self.theme, "scale": self.scale}
        return self.preferences_draft

    def cancel_preferences(self):
        self.preferences_draft = None

    def apply_preferences(self):
        if self.preferences_draft is not None:
            self.set_preferences(**self.preferences_draft)
            self.preferences_draft = None

    def set_preferences(self, locale, game_locale, theme, scale):
        if (locale not in self.data.catalogs or game_locale not in self.data.catalogs
                or game_locale == "ko-x-project" or theme not in ("dark", "light", "system")
                or scale not in range(80, 151, 10)):
            raise ValueError("Invalid review preferences")
        self.locale, self.game_locale, self.theme, self.scale = locale, game_locale, theme, scale

    def issue_read_stamp(self):
        self.ordinal += 1
        return UiReadStamp(self.route, self.generation, self.ordinal)

    def accepts(self, stamp):
        return stamp == UiReadStamp(self.route, self.generation, self.ordinal)

    def service_supported(self, route, action):
        # Explicitly fail closed. Product capability/permission is not inferred from UI.
        return False
