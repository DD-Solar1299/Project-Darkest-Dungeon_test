"""App-owned UI layout state for SCN-HOME and SCN-QUICK. Pure, bounded, validated.

Holds only presentation choices (Home door order/visibility, quick window geometry,
opacity, always-on-top and its own pin list). Never game, mod or Save data.
"""
from dataclasses import dataclass, field
import re
from dd_viewer.shared.models.home_purpose import PURPOSE_KEYS

# Sections of the main page, top to bottom, in their default order.
HOME_SECTIONS = ("picture", "status", "add", "shortcuts", "doors", "links")
MAX_QUICK_PINS = 24
MAX_PIN_TEXT = 128
MIN_OPACITY = 0.3
_ENTITY = re.compile(r"[a-z][a-z0-9_]{0,63}")


@dataclass(frozen=True, slots=True)
class QuickPin:
    """A remembered lookup: re-searched by data_id when used, never a stale record handle."""
    entity_type: str
    data_id: str
    label: str

    def __post_init__(self):
        if not isinstance(self.entity_type, str) or not _ENTITY.fullmatch(self.entity_type):
            raise ValueError("pin entity_type")
        for value in (self.data_id, self.label):
            if not isinstance(value, str) or not value.strip() or len(value) > MAX_PIN_TEXT:
                raise ValueError("pin text")

    @property
    def key(self):
        return (self.entity_type, self.data_id)


@dataclass(frozen=True, slots=True)
class UiLayout:
    home_order: tuple[str, ...] = PURPOSE_KEYS
    home_hidden: frozenset[str] = field(default_factory=frozenset)
    quick_geometry: tuple[int, int, int, int] | None = None
    quick_opacity: float = 1.0
    quick_on_top: bool = True
    quick_pins: tuple[QuickPin, ...] = ()
    home_sections: tuple[str, ...] = HOME_SECTIONS
    home_sections_hidden: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self):
        if not isinstance(self.home_order, tuple) or sorted(self.home_order) != sorted(PURPOSE_KEYS):
            raise ValueError("home_order")
        if not isinstance(self.home_hidden, frozenset) or not self.home_hidden <= set(PURPOSE_KEYS):
            raise ValueError("home_hidden")
        if not isinstance(self.home_sections, tuple) or sorted(self.home_sections) != sorted(HOME_SECTIONS):
            raise ValueError("home_sections")
        if not isinstance(self.home_sections_hidden, frozenset) or not self.home_sections_hidden <= set(HOME_SECTIONS):
            raise ValueError("home_sections_hidden")
        g = self.quick_geometry
        if g is not None and (not isinstance(g, tuple) or len(g) != 4 or not all(type(v) is int for v in g)
                              or not (120 <= g[2] <= 4000 and 80 <= g[3] <= 4000)
                              or not all(-20000 <= v <= 20000 for v in g[:2])):
            raise ValueError("quick_geometry")
        if type(self.quick_opacity) not in (int, float) or not MIN_OPACITY <= self.quick_opacity <= 1.0:
            raise ValueError("quick_opacity")
        if type(self.quick_on_top) is not bool:
            raise ValueError("quick_on_top")
        pins = self.quick_pins
        if (not isinstance(pins, tuple) or len(pins) > MAX_QUICK_PINS or not all(isinstance(p, QuickPin) for p in pins)
                or len({p.key for p in pins}) != len(pins)):
            raise ValueError("quick_pins")

    def to_json(self):
        return {"schema_version": 1, "home_order": list(self.home_order), "home_hidden": sorted(self.home_hidden),
                "home_sections": list(self.home_sections), "home_sections_hidden": sorted(self.home_sections_hidden),
                "quick_geometry": list(self.quick_geometry) if self.quick_geometry else None,
                "quick_opacity": float(self.quick_opacity), "quick_on_top": self.quick_on_top,
                "quick_pins": [{"entity_type": p.entity_type, "data_id": p.data_id, "label": p.label} for p in self.quick_pins]}

    @classmethod
    def from_json(cls, data):
        """Strict decode; raises ValueError/TypeError/KeyError on anything unexpected.

        Sections are lenient: files written before they existed, or by a version with other sections, keep working.
        """
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("schema_version")
        order = tuple(dict.fromkeys(k for k in data.get("home_sections") or () if k in HOME_SECTIONS))
        hidden = frozenset(k for k in data.get("home_sections_hidden") or () if k in HOME_SECTIONS)
        geometry = data["quick_geometry"]
        return cls(tuple(data["home_order"]), frozenset(data["home_hidden"]),
                   tuple(geometry) if geometry is not None else None, data["quick_opacity"], data["quick_on_top"],
                   tuple(QuickPin(p["entity_type"], p["data_id"], p["label"]) for p in data["quick_pins"]),
                   (*order, *(k for k in HOME_SECTIONS if k not in order)), hidden)
