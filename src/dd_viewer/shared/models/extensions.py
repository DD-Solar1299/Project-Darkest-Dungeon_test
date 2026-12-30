"""Home extensions (SDD-V3-NAV-001, V3-NAV-017~022): links, add-ons and user guides. Pure and bounded.

Four kinds are registered in Settings and shown on Home only when the kind is switched on, the item
is shown and its target is valid. Registering grants nothing: a target opens only on a user click.
A preset item stores only what the user changed; an empty name/target or note None means "use the default of the
current UI language", so language updates never overwrite user changes (EL-04~06, EL-13).
"""
from dataclasses import dataclass, field
import re
from urllib.parse import urlsplit

from dd_viewer.shared.models.address import AddressError, parse_address
from dd_viewer.shared.models.home_purpose import PURPOSE_KEYS

LINK, GUIDE, EXTERNAL, INTERNAL = "link", "guide", "external", "internal"
KINDS = (LINK, GUIDE, EXTERNAL, INTERNAL)
DEFAULT_ENABLED = frozenset({LINK})
# (id, group). Names and URLs per UI language: modules/extensions.json, alpha.extensions.preset.<id>.*
PRESETS = (("official", "official"), ("steam", "community"), ("board", "community"),
           ("wiki", "community"), ("workshop", "mods"), ("nexus", "mods"))
KNOWN_GROUPS = ("official", "community", "mods", "patreon")
MAX_ITEMS = 80
MAX_NAME = 80
MAX_GROUP = 40
MAX_TARGET = 500
MAX_NOTE = 200
_ID = re.compile(r"[a-z0-9_]{1,40}")

ADDON_FORMAT = "dd1-addon"
ADDON_VERSION = 1
ADDON_PERMISSIONS = frozenset({"navigate", "look", "ask"})
MAX_ADDON_BUTTONS = 12
MAX_REQUEST = 4000
MAX_REQUEST_COMMANDS = 20
MAX_REQUEST_INPUTS = 6
_COMMAND = re.compile(r"[a-z][a-z0-9_]*(\.[a-z0-9_]+)+")
_INPUT = re.compile(r"\{([^{}\n]{1,40})\}")
_ADDON_KEYS = {"format", "format_version", "id", "name", "version", "author", "description", "permissions", "buttons", "look", "requests"}
# Colors a look may change: the names in frontend/components/theme.py.
LOOK_COLORS = frozenset({
    "bg_app", "surface_panel", "surface_sidebar", "surface_raised", "surface_hover", "surface_input", "text_primary",
    "text_muted", "text_disabled", "border_default", "border_divider", "border_focus", "brand", "brand_deep", "on_brand",
    "on_brand_muted", "flame", "brand_soft", "brand_text", "accent", "accent_hover", "accent_soft", "on_accent",
    "scroll_handle", "warning", "success", "error", "info", "selection_text"})
LOOK_TEXT_SIZE = (11, 18)
LOOK_CORNER = (0, 16)
_COLOR = re.compile(r"#[0-9a-f]{6}")


def _plain(value, limit, *, empty=False):
    return (isinstance(value, str) and len(value) <= limit and value == value.strip()
            and (empty or bool(value)) and value.isprintable())


def check_url(text):
    """None when text is a well-formed http/https URL, else a stable reason key. Never connects."""
    if not _plain(text, MAX_TARGET) or any(c.isspace() or c in '\\"<>`' for c in text):
        return "bad_url"
    try:
        parts = urlsplit(text)
        host = parts.hostname
        parts.port
    except ValueError:
        return "bad_url"
    if parts.scheme.lower() not in ("http", "https"):
        return "bad_scheme"
    if not host or "@" in parts.netloc:
        return "bad_url"
    return None


@dataclass(frozen=True, slots=True)
class ExtensionItem:
    item_id: str
    kind: str
    name: str = ""
    target: str = ""
    group: str = ""
    shown: bool = True
    preset: bool = False
    note: str | None = ""      # shown under the item on Home; None = preset default

    def __post_init__(self):
        if not isinstance(self.item_id, str) or not _ID.fullmatch(self.item_id):
            raise ValueError("extension id")
        if self.kind not in KINDS or type(self.shown) is not bool or type(self.preset) is not bool:
            raise ValueError("extension kind")
        if (not _plain(self.name, MAX_NAME, empty=self.preset) or not _plain(self.target, MAX_TARGET, empty=self.preset)
                or not _plain(self.group, MAX_GROUP, empty=True)
                or not (_plain(self.note, MAX_NOTE, empty=True) or (self.note is None and self.preset))):
            raise ValueError("extension text")
        if self.preset and (self.kind != LINK or self.item_id not in dict(PRESETS)):
            raise ValueError("extension preset")


def preset_items():
    return tuple(ExtensionItem(key, LINK, group=group, preset=True, note=None) for key, group in PRESETS)


@dataclass(frozen=True, slots=True)
class ExtensionSet:
    items: tuple[ExtensionItem, ...] = field(default_factory=preset_items)
    enabled: frozenset[str] = DEFAULT_ENABLED

    def __post_init__(self):
        if (not isinstance(self.items, tuple) or len(self.items) > MAX_ITEMS
                or not all(isinstance(i, ExtensionItem) for i in self.items)
                or len({i.item_id for i in self.items}) != len(self.items)):
            raise ValueError("extension items")
        if not isinstance(self.enabled, frozenset) or not self.enabled <= set(KINDS):
            raise ValueError("extension enabled")

    def of(self, kind):
        return tuple(i for i in self.items if i.kind == kind)

    def to_json(self):
        return {"schema_version": 1, "enabled": sorted(self.enabled), "items": [
            {"id": i.item_id, "kind": i.kind, "name": i.name, "target": i.target, "group": i.group,
             "shown": i.shown, "preset": i.preset, "note": i.note} for i in self.items]}

    @classmethod
    def from_json(cls, data):
        """Strict decode. Presets added by a later version are appended; dropped presets disappear."""
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("schema_version")
        known = dict(PRESETS)
        items = [ExtensionItem(d["id"], d["kind"], d["name"], d["target"], d["group"], d["shown"], d["preset"], d["note"])
                 for d in data["items"] if not (d["preset"] is True and d["id"] not in known)]
        have = {i.item_id for i in items}
        items += [p for p in preset_items() if p.item_id not in have]
        return cls(tuple(items), frozenset(data["enabled"]))


@dataclass(frozen=True, slots=True)
class AddonLook:
    """How the program looks: colors, text size, corners and the Home cards. None/empty = the program's own."""
    dark: tuple[tuple[str, str], ...] = ()        # (color name, "#rrggbb")
    light: tuple[tuple[str, str], ...] = ()
    text_size: int | None = None
    corner: int | None = None
    home_order: tuple[str, ...] = ()
    home_hidden: frozenset[str] = frozenset()

    def to_json(self):
        out = {"dark": dict(self.dark), "light": dict(self.light), "text_size": self.text_size, "corner": self.corner,
               "home_order": list(self.home_order), "home_hidden": sorted(self.home_hidden)}
        return {key: value for key, value in out.items() if value not in (None, {}, [])}


@dataclass(frozen=True, slots=True)
class AddonRequest:
    """A request the user gives to a connected AI. ``{words}`` in the text are filled in before copying.

    ``commands`` are read commands of the local API that the AI should use; the add-on itself runs nothing."""
    label: str
    text: str
    commands: tuple[str, ...] = ()

    @property
    def inputs(self):
        return tuple(dict.fromkeys(_INPUT.findall(self.text)))

    def filled(self, answers):
        """The text with each ``{words}`` replaced once; an answer is never read as another input."""
        return _INPUT.sub(lambda m: answers.get(m[1], "").strip() or m[0], self.text)


@dataclass(frozen=True, slots=True)
class AddonManifest:
    """An internal add-on is data only: text, buttons that open internal addresses, a look and AI requests. No code."""
    addon_id: str
    name: str
    version: str
    author: str
    description: str
    buttons: tuple[tuple[str, str], ...]
    look: AddonLook | None = None
    requests: tuple[AddonRequest, ...] = ()


class AddonError(ValueError):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _parse_look(data):
    if not isinstance(data, dict) or set(data) - {"dark", "light", "text_size", "corner", "home_order", "home_hidden"}:
        raise AddonError("addon_look")
    colors = []
    for name in ("dark", "light"):
        table = data.get(name, {})
        if not isinstance(table, dict) or not set(table) <= LOOK_COLORS:
            raise AddonError("addon_look")
        rows = tuple((key, value.lower() if isinstance(value, str) else "") for key, value in table.items())
        if not all(_COLOR.fullmatch(value) for _, value in rows):
            raise AddonError("addon_look")
        colors.append(rows)
    numbers = []
    for name, (low, high) in (("text_size", LOOK_TEXT_SIZE), ("corner", LOOK_CORNER)):
        value = data.get(name)
        if value is not None and (type(value) is not int or not low <= value <= high):
            raise AddonError("addon_look")
        numbers.append(value)
    homes = []
    for name in ("home_order", "home_hidden"):
        keys = data.get(name, [])
        if not isinstance(keys, list) or not all(k in PURPOSE_KEYS for k in keys) or len(set(keys)) != len(keys):
            raise AddonError("addon_look")
        homes.append(tuple(keys))
    return AddonLook(*colors, *numbers, homes[0], frozenset(homes[1]))


def _parse_request(row):
    if not isinstance(row, dict) or not {"label", "text"} <= set(row) <= {"label", "text", "commands"} or not _plain(row["label"], MAX_NAME):
        raise AddonError("addon_request")
    text, commands = row["text"], row.get("commands", [])
    if (not isinstance(text, str) or not text.strip() or len(text) > MAX_REQUEST
            or not all(line.isprintable() for line in text.split("\n"))
            or not isinstance(commands, list) or len(commands) > MAX_REQUEST_COMMANDS
            or not all(isinstance(c, str) and _COMMAND.fullmatch(c) for c in commands)):
        raise AddonError("addon_request")
    request = AddonRequest(row["label"], text.strip(), tuple(dict.fromkeys(commands)))
    if len(request.inputs) > MAX_REQUEST_INPUTS:
        raise AddonError("addon_request")
    return request


def request_addon(addon_id, name, request):
    """The add-on file for an AI request made inside the program."""
    return {"format": ADDON_FORMAT, "format_version": ADDON_VERSION, "id": addon_id, "name": name, "version": "1.0",
            "permissions": ["ask"], "requests": [{"label": request.label, "text": request.text, "commands": list(request.commands)}]}


def look_addon(addon_id, name, look):
    """The add-on file for a look made inside the program."""
    return {"format": ADDON_FORMAT, "format_version": ADDON_VERSION, "id": addon_id, "name": name, "version": "1.0",
            "permissions": ["look"], "look": look.to_json()}


def parse_addon(data):
    """Strict: anything this version does not know blocks the add-on instead of being ignored."""
    if not isinstance(data, dict) or data.get("format") != ADDON_FORMAT:
        raise AddonError("addon_format")
    if type(data.get("format_version")) is not int or data["format_version"] != ADDON_VERSION:
        raise AddonError("addon_version")
    if set(data) - _ADDON_KEYS:
        raise AddonError("addon_format")
    wanted = data.get("permissions", [])
    if not isinstance(wanted, list) or not all(isinstance(p, str) for p in wanted):
        raise AddonError("addon_format")
    if not set(wanted) <= ADDON_PERMISSIONS:
        raise AddonError("addon_permission")
    texts = (data.get("name"), data.get("version"), data.get("author", ""), data.get("description", ""))
    rows = data.get("buttons", [])
    if (not isinstance(data.get("id"), str) or not _ID.fullmatch(data["id"])
            or not _plain(texts[0], MAX_NAME) or not _plain(texts[1], 20)
            or not _plain(texts[2], MAX_NAME, empty=True) or not _plain(texts[3], MAX_TARGET, empty=True)
            or not isinstance(rows, list) or len(rows) > MAX_ADDON_BUTTONS):
        raise AddonError("addon_format")
    buttons = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"label", "address"} or not _plain(row["label"], MAX_NAME):
            raise AddonError("addon_format")
        try:
            buttons.append((row["label"], parse_address(row["address"]).format()))
        except AddressError:
            raise AddonError("addon_address") from None
    if buttons and "navigate" not in wanted:
        raise AddonError("addon_permission")
    look = _parse_look(data["look"]) if "look" in data else None
    if look is not None and "look" not in wanted:
        raise AddonError("addon_permission")
    asks = data.get("requests", [])
    if not isinstance(asks, list) or len(asks) > MAX_ADDON_BUTTONS:
        raise AddonError("addon_request")
    requests = tuple(map(_parse_request, asks))
    if requests and "ask" not in wanted:
        raise AddonError("addon_permission")
    return AddonManifest(data["id"], *texts, tuple(buttons), look, requests)
