"""Pure projections of already parsed files for the codex library (no storage, no filesystem).

Observed layouts (user install copy and the GR research archive, 2026-12):
  raid/camping/*camping_skills.json     {"skills": [{id, level, cost, use_limit, effects, hero_classes, ...}]}
  shared/trait/*trait_library.json      {"traits": [{id, overstress_type, buff_ids, ...act_outs}]}
  inventory/*.inventory.items.darkest   inventory_item: .type "supply" .id "torch" .base_stack_limit ...
  inventory/*.inventory.extra_stack_limits.darkest
  loot/*loot.json                       {"loot_tables": [{id, difficulty, dungeon, entries: [{type, chances, data}]}]}
  campaign/provision/*provision.json    lists of {type, id, amount}
  audio/*narration.json                 {"filters", "entries": [{id, tone, chance, audio_events: [{audio_event, chance, tags, ...}]}]}
  dlc/<n>_<name>/[features/<name>/]...  the same folders again inside a DLC
  audio/*.load_order.json               ordered bank paths
Values stay as written. Unreadable rows are skipped; nothing here can block a source refresh.
"""
import re
from collections.abc import Mapping
from dd_viewer.shared.models.parsed import JsonObject, ParseStatus

READABLE = (ParseStatus.OK, ParseStatus.PARTIAL)
SOUND_SUFFIXES = (".bank", ".fsb", ".ogg", ".wav", ".mp3")
VIDEO_SUFFIXES = (".ogv", ".bik", ".webm", ".mp4")
SUBTITLE_SUFFIXES = (".sub", ".srt")
_COLOUR = re.compile(r"\{colour_start\|[^{}]*\}|\{colour_end\}")
_NUMBER = re.compile(r"%(\+?)d(%%)?")
_LINE_KEY = re.compile(r"str_(vo_.+?)(?:_(\d+))?")


def plain(value):
    """JsonObject -> dict (first duplicate key wins, as in the catalog), arrays -> tuples."""
    if isinstance(value, JsonObject):
        out = {}
        for k, v in value.pairs:
            out.setdefault(k, plain(v))
        return out
    if isinstance(value, tuple):
        return tuple(plain(v) for v in value)
    return value


def file_role(path):
    """Which projection reads this indexed path; None for everything else."""
    name = path.casefold().rsplit("/", 1)[-1]
    for suffix, role in (("camping_skills.json", "camping"), ("trait_library.json", "trait"), ("loot.json", "loot"),
            ("provision.json", "provision"), (".inventory.items.darkest", "item"),
            (".inventory.extra_stack_limits.darkest", "extra_stack"), ("narration.json", "narration"),
            (".load_order.json", "load_order"), ("statue_media_info.json", "media_info")):
        if name.endswith(suffix):
            return role
    if name.endswith(SOUND_SUFFIXES):
        return "sound"
    if name.endswith(VIDEO_SUFFIXES):
        return "video"
    if name.endswith(SUBTITLE_SUFFIXES):
        return "subtitle"
    return None


def _objects(parsed, key):
    if parsed is None or parsed.status not in READABLE:
        return ()
    root = plain(parsed.structured)
    rows = root.get(key) if isinstance(root, dict) else None
    return tuple(r for r in rows if isinstance(r, dict)) if isinstance(rows, tuple) else ()


def _identified(rows):
    return tuple((r["id"], r) for r in rows if isinstance(r.get("id"), str) and r["id"].strip())


def camping_skills(parsed):
    return _identified(_objects(parsed, "skills"))


def traits(parsed):
    return _identified(_objects(parsed, "traits"))


def loot_tables(parsed):
    return tuple(r for r in _objects(parsed, "loot_tables") if isinstance(r.get("id"), str))


def journal_ranges(parsed):
    """(first, last) journal page of every loot entry that gives one."""
    for table in loot_tables(parsed):
        for entry in table.get("entries") or ():
            data = entry.get("data") if isinstance(entry, dict) and entry.get("type") == "journal_page" else None
            if isinstance(data, dict):
                one = data.get("specific_page_index")
                low, high = (one, one) if type(one) is int else (data.get("min_page_index"), data.get("max_page_index"))
                if type(low) is int and type(high) is int and 0 <= low <= high:
                    yield low, high


def media_videos(parsed):
    return _objects(parsed, "videos")


def _darkest(parsed, node_name):
    if parsed is None or parsed.status not in READABLE:
        return ()
    return tuple({f.name: " ".join(v.value for v in f.values) for f in node.fields}
        for node in parsed.nodes if node.name == node_name)


def item_id(kind, data_id):
    return f"{kind}:{data_id}" if data_id else kind


def items(parsed):
    return tuple((item_id(row["type"], row.get("id", "")), row) for row in _darkest(parsed, "inventory_item")
        if row.get("type", "").strip())


def extra_stacks(parsed):
    return _darkest(parsed, "extra_stack_limit")


def provision_rows(parsed):
    """(list name, list index, item DataID, amount) for every {type, id, amount} row."""
    if parsed is None or parsed.status not in READABLE:
        return ()
    root = plain(parsed.structured)
    out = []
    for name, lists in root.items() if isinstance(root, dict) else ():
        for index, rows in enumerate(lists if isinstance(lists, tuple) else ()):
            for row in rows if isinstance(rows, tuple) else ():
                if isinstance(row, dict) and isinstance(row.get("type"), str) and isinstance(row.get("id"), str):
                    out.append((name, index, item_id(row["type"], row["id"]), row.get("amount")))
    return tuple(out)


def strings(value, path=()):
    """Every string leaf as (key path, text), in file order."""
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, Mapping):
        for k, v in value.items():
            yield from strings(v, (*path, k))
    elif isinstance(value, tuple):
        for v in value:
            yield from strings(v, path)


def load_order(parsed):
    if parsed is None or parsed.status not in READABLE:
        return ()
    return tuple(text for _, text in strings(plain(parsed.structured)) if "/" in text or text.casefold().endswith(".bank"))


def narration_entries(parsed):
    """Objects with an id inside a top-level array (or a top-level array itself)."""
    if parsed is None or parsed.status not in READABLE:
        return ()
    root = plain(parsed.structured)
    arrays = [root] if isinstance(root, tuple) else [v for v in root.values() if isinstance(v, tuple)] \
        if isinstance(root, dict) else []
    return _identified(tuple(r for rows in arrays for r in rows if isinstance(r, dict)))


def narration_events(entry):
    """Audio event strings of one entry: event-like key, or a value that is an event path / vo_ name."""
    out = []
    for path, text in strings(entry):
        if path == ("id",) or not text.strip():
            continue
        named = bool(path) and "event" in str(path[-1]).casefold()     # not the tags or filter beside it
        voice = text.rsplit("/", 1)[-1].casefold().startswith("vo_")
        if named or voice or text.startswith(("event:/", "/")):
            out.append(text)
    return tuple(dict.fromkeys(out))


def voice_line(event):
    """Audio event -> voice line name used by subtitle keys (str_vo_..._<n>).
    Observed on every subtitled event: "/vo/load/crypts_01" -> vo_load_crypts_01."""
    name = event.strip().removeprefix("event:").strip("/").replace("/", "_")
    return name if name.startswith("vo_") else "vo_" + name


def line_conditions(entry, line):
    """When an entry may play a line: its audio events as (field, value) pairs, defaults left out."""
    found = []
    for event in entry.get("audio_events") or ():
        if isinstance(event, dict) and isinstance(event.get("audio_event"), str) and voice_line(event["audio_event"]) == line:
            found.append(tuple((k, event[k]) for k in ("chance", "tags", "filter", "max_raid_occurrences",
                "max_town_visit_occurrences", "max_campaign_occurrences", "usage_restriction") if event.get(k)))
    return tuple(found)


def in_folder(path, relative):
    """True when an indexed path is this game path, in the main game or inside a DLC folder."""
    path, relative = path.casefold(), relative.casefold()
    return path == relative or path.startswith("dlc/") and path.endswith("/" + relative)


def subtitle_line(key):
    """Localization key -> (voice line, part number), or None."""
    match = _LINE_KEY.fullmatch(key)
    return (match.group(1), int(match.group(2) or 0)) if match else None


def readable(text):
    """Game text without its colour marks ({colour_start|name}...{colour_end}); the words stay."""
    return _COLOUR.sub("", text)


def camping_effect_text(text, effect):
    """Game sentence of one camping effect with its amount filled in.

    Observed: "%d%%" sentences take fractions (0.15 = 15%), the others whole numbers. A buff's shown
    number comes from the buff itself, so its sentence stays without a number. None = not understood."""
    marks, amount = _NUMBER.findall(text), effect.get("amount")
    if not marks:
        return text if "%" not in text else None
    if effect.get("type") == "buff" or len(marks) != 1 or type(amount) not in (int, float):
        return None
    sign, percent = marks[0]
    value = amount * 100 if percent else amount
    return _NUMBER.sub(lambda _: f"{value:{'+' if sign else ''}g}{'%' if percent else ''}", text)


def position_text(raw):
    """Launch/target tokens -> (side, selection, ranks), or None when not understood.
    Observed grammar: '@' = own side, '~' = every listed rank at once, '?' = random, digits = ranks,
    empty = the user of the skill."""
    if not raw:
        return "self", None, ""
    match = re.fullmatch(r"([@~?]*)([1-4]+)", raw)
    if match is None:
        return None
    marks, digits = match.groups()
    return ("ally" if "@" in marks else "enemy", "all" if "~" in marks else "random" if "?" in marks else "one",
        " ".join(sorted(digits)))
