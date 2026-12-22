"""Town mod maker (Hamlet Settings): change existing town data or start a new event / district.

``fields`` / ``edit`` / ``plan`` are pure and work on file text the read service returned.
``write`` is the approved_write step: a new or empty folder outside the game, Steam library,
Save and program folders, and never over an existing file. Two ways to make a mod:

- ``override``: the whole original file at the same path with only the edited values changed
  (the game replaces a file with the same path);
- ``new``: a copy of one event or district under a new ID in its own additive file.

A new *building* is not offered: the building list is not known to be extendable by data alone.
"""
from dataclasses import dataclass
import difflib
from pathlib import Path
import re
from xml.sax.saxutils import escape

from dd_viewer.backend.services.hamlet import json_text
from dd_viewer.backend.settings.workspace_export import refuse_reason

NEW_KINDS = {"event": ("events", "id", "campaign/town_events/{id}.town_events.events.json"),
             "district": ("buildings", "name", "campaign/town/districts/{id}.districts.json")}
TEXT_KEYS = {"building": (("title", "town_name_{id}"), ("description", "building_verbose_{id}")),
             "district": (("title", "str_{id}_title"), ("description", "str_{id}_description")),
             "event": (("title", "town_event_title_{id}"), ("description", "town_event_description_{id}"))}
_ID = re.compile(r"[a-z][a-z0-9_]{1,63}")
BLANK_EVENT = '''{
            "id": "new_event",
            "base_chance": 10.0,
            "per_not_rolled_additional_chance": 0.0,
            "cooldown": 5,
            "is_unique": false,
            "requirements": {
                "minimum_week": 0,
                "dead_heroes": 0,
                "hero_level_counts": [ ],
                "upgrades_purchased": [ ],
                "trinket_storage_count": 0
            },
            "town_ambience_paramater_ids": [ ],
            "tone": "neutral",
            "sprite": "",
            "sprite_attachment": "",
            "data": [
                {
                    "type": "roster_stress_heal",
                    "string_data": "",
                    "number_data": 10.0
                }
            ]
        }'''


@dataclass(frozen=True, slots=True)
class Field:
    pointer: tuple
    label: str                     # path inside the record, e.g. data[0].string_data
    kind: str                      # string | number | bool
    value: str
    item: tuple = ()               # nearest enclosing list item (copy / remove target)
    locked: bool = False


def _finding(level, key, detail=""):
    return {"level": level, "key": "alpha.hamlet.make." + key, "detail": detail}


def _label(pointer):
    out = ""
    for part in pointer:
        out += f"[{part + 1}]" if type(part) is int else ("." if out else "") + part
    return out


def fields(text, pointer=(), locked=()):
    """Editable single values under ``pointer``. ``locked`` names top-level keys shown read-only."""
    pointer = tuple(pointer)
    out = []
    for node in json_text.scan(text):
        rel = node.pointer[len(pointer):]
        if node.pointer[:len(pointer)] != pointer or not rel or node.kind not in ("string", "number", "bool"):
            continue
        value = ("true" if node.value else "false") if node.kind == "bool" else node.value
        last = max((i for i, part in enumerate(rel) if type(part) is int), default=None)
        out.append(Field(node.pointer, _label(rel), node.kind, value,
                         pointer + rel[:last + 1] if last is not None else (), rel[0] in locked and len(rel) == 1))
    return tuple(out)


def edit(text, op, pointer, value=None):
    """One edit (set / copy / remove) → new text. Raises ValueError when it does not fit."""
    if op == "set":
        return json_text.set_value(text, pointer, value)
    if op == "copy":
        return json_text.copy_item(text, pointer)
    if op == "remove":
        return json_text.remove_item(text, pointer)
    raise ValueError("unknown edit")


def check_id(kind, new_id, known_ids=()):
    if kind not in NEW_KINDS:
        return (_finding("error", "new_kind"),)
    if not isinstance(new_id, str) or not _ID.fullmatch(new_id):
        return (_finding("error", "id_rule"),)
    if new_id.casefold() in {i.casefold() for i in known_ids}:
        return (_finding("error", "id_used", new_id),)
    return ()


def start_new(kind, new_id, text=None, pointer=()):
    """Additive file with one record: a copy of an existing one, or the blank event."""
    key, name, path = NEW_KINDS[kind]
    if text is None:
        if kind != "event":
            raise ValueError("a district starts from an existing one")
        body = BLANK_EVENT
    else:
        node = json_text.find(json_text.scan(text), pointer)
        body = text[node.start:node.end].replace("\r\n", "\n")
    out = "{\n    \"" + key + "\": [\n        " + body + "\n    ]\n}\n"
    return path.format(id=new_id), json_text.set_value(out, (key, 0, name), new_id), (key, 0)


def _values(text, pointer):
    """Record under ``pointer`` as plain data."""
    root = {}
    for node in json_text.scan(text):
        if node.pointer[:len(pointer)] != tuple(pointer):
            continue
        value = {} if node.kind == "object" else [] if node.kind == "array" else \
            float(node.value) if node.kind == "number" else node.value
        rel = node.pointer[len(pointer):]
        if not rel:
            root["value"] = value
            continue
        parent = root["value"]
        for part in rel[:-1]:
            parent = parent[part]
        if isinstance(parent, list):
            parent.append(value)
        else:
            parent[rel[-1]] = value
    return root.get("value")


_ACTION_REFS = {"bonus_recruit": "hero", "specific_recruit": "hero", "idle_resolve_level": "hero",
                "embark_party_buff": "buff", "idle_buff": "buff", "activity_lock": "activity", "free_activity": "activity",
                "event_cost": "currency", "bonus_currency": "currency"}


def references(value):
    """(kind, ID) pairs a town record names, for the reference check."""
    out = set()
    if isinstance(value, dict):
        kind = _ACTION_REFS.get(value.get("type"))
        if kind and isinstance(value.get("string_data"), str) and value["string_data"]:
            out.add((kind, value["string_data"]))
        for key, v in value.items():
            if key in ("upgrade_tree_id", "tree_id") and isinstance(v, str) and v:
                out.add(("tree", v))
            elif key == "building_unlocked":
                out.update(("building", x) for x in (v if isinstance(v, list) else [v]) if isinstance(x, str) and x)
            elif key == "buff_list" and isinstance(v, list) and all(isinstance(x, str) for x in v):
                out.update(("buff", x) for x in v if x)
            elif key == "currency_cost" and isinstance(v, list):
                out.update(("currency", c["type"]) for c in v if isinstance(c, dict) and isinstance(c.get("type"), str) and c["type"])
            out |= references(v)
    elif isinstance(value, list):
        for v in value:
            out |= references(v)
    return out


def _check_numbers(value, path=""):
    """Values that cannot be meant: negative costs, chances, weeks. Upper limits are not known."""
    out = []
    if isinstance(value, dict):
        for key, v in value.items():
            here = f"{path}.{key}" if path else key
            if isinstance(v, float) and v < 0 and key in ("amount", "base_chance", "cooldown", "minimum_week", "dead_heroes",
                                                          "number_of_quests_finished", "highest_dungeon_level", "trinket_storage_count"):
                out.append(_finding("error", "negative", f"{here} = {v:g}"))
            out.extend(_check_numbers(v, here))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            out.extend(_check_numbers(v, f"{path}[{i + 1}]"))
    return out


def string_table(kind, data_id, texts):
    """``texts``: {"english": {"title": .., "description": ..}, ..} → string table XML or None."""
    keys = dict(TEXT_KEYS[kind])
    out = []
    for language, values in texts.items():
        rows = [(keys[name].format(id=data_id), " ".join(str(v).split())) for name, v in values.items() if name in keys and str(v).strip()]
        if rows:
            out.append(f'  <language id="{escape(language)}">\n' + "".join(
                f'    <entry id="{key}"><![CDATA[{text.replace("]]>", "]] >")}]]></entry>\n' for key, text in rows) + "  </language>\n")
    return '<?xml version="1.0" encoding="UTF-8"?>\n<root>\n' + "".join(out) + "</root>\n" if out else None


def project_xml(title):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<project>\n    <PreviewIconFile>preview_icon.png</PreviewIconFile>\n'
            f"    <Title>{escape(title)}</Title>\n    <Language>english</Language>\n    <UpdateDetails></UpdateDetails>\n"
            "    <Visibility>private</Visibility>\n    <UploadMode>dont_submit</UploadMode>\n    <VersionMajor>0</VersionMajor>\n"
            "    <VersionMinor>1</VersionMinor>\n    <TargetBuild>0</TargetBuild>\n    <Tags>\n        <Tags>town</Tags>\n    </Tags>\n"
            "    <ItemDescription></ItemDescription>\n</project>\n")


def plan(kind, data_id, mode, documents, *, texts=None, mod_title=None, known=None):
    """What would be written, plus findings. ``documents``: [{path, pointer, original, current}, ...]
    with ``original`` None for a new file. Errors block writing."""
    findings, files, known = [], [], {k: set(v) for k, v in (known or {}).items()}
    if mode not in ("override", "new") or kind not in TEXT_KEYS:
        return {"ok": False, "findings": [_finding("error", "mode")], "files": [], "changes": []}
    if mode == "new":
        findings += check_id(kind, data_id, known.get(kind, ()))
    changes = []
    for doc in documents:
        path, current, original = doc["path"], doc["current"], doc.get("original")
        if original is not None and current == original:
            continue
        try:
            value = _values(current, tuple(doc.get("pointer") or ()))
        except (ValueError, RecursionError) as error:
            findings.append(_finding("error", "broken_json", f"{path}: {error}"))
            continue
        before = references(_values(original, tuple(doc.get("pointer") or ()))) if original is not None else set()
        for ref_kind, name in sorted(references(value)):
            if known.get(ref_kind) and name not in known[ref_kind]:
                # A new unknown reference blocks, unless the original already had it or the base
                # game was not read, so its IDs cannot be known.
                soft = (ref_kind, name) in before or ref_kind == "currency" or not known.get("base")
                findings.append(_finding("warning" if soft else "error", "unknown_" + ref_kind, name))
        findings += _check_numbers(value)
        files.append({"path": path, "content": current, "origin": "changed" if original is not None else "new"})
        if original is not None:
            changes += [line for line in difflib.unified_diff(original.splitlines(), current.splitlines(), path, path, lineterm="", n=0)
                        if not line.startswith("@@")]
            findings.append(_finding("info", "same_path", path))
    table = string_table(kind, data_id, texts or {})
    if table:
        files.append({"path": f"localization/{data_id}.string_table.xml", "content": table, "origin": "text"})
        findings.append(_finding("info", "loc_build"))
    elif mode == "new":
        findings.append(_finding("warning", "no_title"))
    if not files:
        findings.append(_finding("error", "no_change"))
    else:
        files.append({"path": "project.xml", "content": project_xml((mod_title or "").strip() or f"{data_id} town mod"), "origin": "project"})
        if mode == "new" and kind == "event":
            findings.append(_finding("info", "event_image", f"campaign/town/town_event/town_event.image_{data_id}.png"))
    return {"ok": not any(f["level"] == "error" for f in findings), "findings": findings, "files": files, "changes": changes}


def write(made, destination, *, protected=()):
    """Write a plan. Returns {destination, written} or {refused, detail}; all files or none."""
    if not made["ok"]:
        return {"refused": "plan_has_errors", "detail": ""}
    dest = Path(destination)
    reason = refuse_reason(dest, protected)
    if reason:
        return {"refused": reason, "detail": str(dest)}
    dest = dest.resolve()
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        return {"refused": "not_empty", "detail": str(dest)}
    targets = []
    for f in made["files"]:
        target = (dest / f["path"]).resolve()
        if Path(f["path"]).is_absolute() or ".." in Path(f["path"]).parts or not target.is_relative_to(dest) or target == dest:
            return {"refused": "unsafe_path", "detail": f["path"]}
        targets.append((target, f))
    created, written = [], []
    try:
        for target, f in targets:
            for folder in reversed([p for p in (target.parent, *target.parent.parents) if not p.exists()]):
                folder.mkdir()
                created.append(folder)
            with open(target, "xb") as handle:    # never overwrite
                written.append(target)
                handle.write(f["content"].encode("utf-8"))
    except OSError as error:
        for target in written:
            target.unlink(missing_ok=True)
        for folder in reversed(created):
            folder.rmdir()
        return {"refused": "io_error", "detail": error.__class__.__name__}
    return {"refused": None, "destination": str(dest), "written": [f["path"] for _, f in targets]}


class HamletModService:
    """The town mod commands with JSON-able arguments: one implementation for screen, API and MCP."""

    fields = staticmethod(fields)
    edit = staticmethod(edit)
    check_id = staticmethod(check_id)
    start_new = staticmethod(start_new)
    plan = staticmethod(plan)

    def __init__(self, protected=()):
        self.protected = tuple(protected)

    def write(self, made, destination):
        return write(made, destination, protected=self.protected)


def create():
    from dd_viewer.modules import app_context
    return HamletModService(app_context().protected_roots)


def _command(name):
    return lambda service, **kw: getattr(service, name)(**kw)


COMMANDS = {f"mod.hamlet.{name}": {"handler": _command(name), "access": "approved_write" if name == "write" else "read"}
            for name in ("fields", "edit", "check_id", "start_new", "plan", "write")}
