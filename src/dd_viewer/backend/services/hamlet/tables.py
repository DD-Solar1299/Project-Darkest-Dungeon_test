"""Town files of the committed index → plain tables. No filesystem access, no game rules.

File patterns follow the names the game executable looks for; a town folder that sits one level
too deep, or a file whose name does not match, is still shown but flagged.
"""
from dataclasses import dataclass, field
import re
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.parsed import JsonObject

_BUILDING = re.compile(r"(?P<pre>(?:.*/)?)campaign/town/buildings/(?P<id>[^/]+)/(?P<file>[^/]+)\.building\.json", re.I)
_DISTRICT = re.compile(r"(?P<pre>(?:.*/)?)campaign/town/districts?/(?P<file>[^/]+)\.json", re.I)
_EVENT = re.compile(r"(?P<pre>(?:.*/)?)campaign/town_events/(?P<file>[^/]+)\.json", re.I)
_LAYOUT = re.compile(r"(?P<pre>(?:.*/)?)campaign/town/(?P<file>[^/]*town\.layout\.darkest)", re.I)
_OTHER = re.compile(r"(?P<pre>(?:.*/)?)campaign/(?:town/(?P<town>town_render_data\.json)|(?:.*/)?(?P<misc>estate\.json|heirloom_exchange\.json))", re.I)
_CONTEXT = re.compile(r"(?:(?:dlc/[0-9]+_[^/]+|modes/[^/]+|features/[^/]+)/)*", re.I)
_LAYOUT_HEAD = re.compile(r"^\s*([A-Za-z0-9_]+)\s*:\s*(.*)$")
_LAYOUT_FIELD = re.compile(r"\.([A-Za-z0-9_]+)\s+([^.\s][^\s]*(?:\s+(?!\.[A-Za-z_])[^\s]+)*|\.\d[^\s]*(?:\s+(?!\.[A-Za-z_])[^\s]+)*)")


@dataclass(frozen=True)
class Entry:
    kind: str
    data_id: str
    data: dict
    path: str
    pointer: tuple = ()
    context: str = ""
    warnings: tuple = ()


@dataclass
class TownTables:
    buildings: list = field(default_factory=list)
    districts: list = field(default_factory=list)
    events: list = field(default_factory=list)
    layouts: list = field(default_factory=list)      # (path, {name: {field: text}})
    render: list = field(default_factory=list)       # (path, plain dict)
    estate: list = field(default_factory=list)       # (path, plain dict)
    guarantees: list = field(default_factory=list)   # (path, plain dict)
    broken: list = field(default_factory=list)       # paths that could not be read
    images: list = field(default_factory=list)       # PNG paths under town folders
    fx: list = field(default_factory=list)           # other town resources (atlas, skel)

    @property
    def present(self):
        return bool(self.buildings or self.districts or self.events or self.layouts or self.render or self.images)


def plain(value):
    """Parsed JSON → dict / list. A repeated key keeps the first value."""
    if isinstance(value, JsonObject):
        out = {}
        for k, v in value.pairs:
            out.setdefault(k, plain(v))
        return out
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    return value


def read_layout(text):
    """``name_layout:`` blocks with ``.field values`` on the same or the following lines."""
    out, current = {}, None
    for line in text.splitlines():
        line = line.split("//", 1)[0]
        head = _LAYOUT_HEAD.match(line)
        if head:
            current = out.setdefault(head.group(1), {})
            line = head.group(2)
        if current is not None:
            for m in _LAYOUT_FIELD.finditer(line):
                current[m.group(1)] = " ".join(m.group(2).split())
    return out


def _town_resource(path):
    low = path.casefold()
    return "campaign/town/" in low or "colours/town_screen" in low or re.search(r"(^|/)fx/(town_|image_recruit)", low) or \
        re.search(r"(^|/)(town)/town_event/", low)


def _context(pre):
    return pre.rstrip("/"), (() if _CONTEXT.fullmatch(pre) else (("alpha.hamlet.warn.nested", pre.rstrip("/")),))


def read_tables(store, source_id, cancelled=lambda: False):
    out = TownTables()
    for entry in store.list_inventory(source_id):
        if cancelled():
            return out
        path = entry.ref.path
        low = path.casefold()
        if entry.kind is FileKind.RESOURCE:
            if _town_resource(path):
                (out.images if low.endswith(".png") else out.fx).append(path)
            continue
        if not low.endswith((".json", ".layout.darkest")):
            continue
        for pattern, handler in ((_BUILDING, _building), (_DISTRICT, _districts), (_EVENT, _events), (_LAYOUT, _layout), (_OTHER, _other)):
            m = pattern.fullmatch(path)
            if m is None:
                continue
            snapshot = store.file_snapshot(entry.ref)
            parsed = snapshot.parsed if snapshot else None
            try:
                if parsed is None:
                    raise ValueError("no parse result")
                handler(out, m, path, parsed)
            except (ValueError, TypeError, AttributeError, UnicodeDecodeError):
                out.broken.append(path)
            break
    return out


def _object(parsed):
    value = plain(parsed.structured)
    if not isinstance(value, dict):
        raise ValueError("JSON object required")
    return value


def _building(out, m, path, parsed):
    context, warnings = _context(m["pre"])
    out.buildings.append(Entry("building", m["id"], _object(parsed), path, (), context, warnings))


def _records(kind, key, name, out, m, path, parsed, warnings):
    data = _object(parsed)
    rows = data.get(key)
    if not isinstance(rows, list):
        raise ValueError("record list required")
    context, nested = _context(m["pre"])
    if data.get("enabled") is False:
        warnings += (("alpha.hamlet.warn.disabled", path),)
    for i, row in enumerate(rows):
        if isinstance(row, dict) and isinstance(row.get(name), str) and row[name].strip():
            out.append(Entry(kind, row[name], row, path, (key, i), context, nested + warnings))


def _districts(out, m, path, parsed):
    ok = m["file"].casefold().endswith("districts")
    _records("district", "buildings", "name", out.districts, m, path, parsed,
             () if ok else (("alpha.hamlet.warn.file_name", "*districts.json"),))


def _events(out, m, path, parsed):
    data = _object(parsed)
    if "events" not in data:
        out.guarantees.append((path, data))
        return
    ok = m["file"].casefold().endswith(".town_events.events")
    _records("event", "events", "id", out.events, m, path, parsed,
             () if ok else (("alpha.hamlet.warn.file_name", "*.town_events.events.json"),))


def _layout(out, m, path, parsed):
    out.layouts.append((path, read_layout(parsed.raw.decode("utf-8-sig", errors="replace"))))


def _other(out, m, path, parsed):
    (out.render if m["town"] else out.estate).append((path, _object(parsed)))
