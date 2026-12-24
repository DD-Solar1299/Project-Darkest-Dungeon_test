"""Codex Settings: make a mod with new or changed codex records.

Every record type here is read from files whose name is free apart from a fixed suffix, so the
mod carries its own files and never a copy of an original file:

* a new ID adds a record;
* an ID that already exists is defined again, and the definition read last is used by the game.

Voice line subtitles and journal pages are localization entries only. Sound banks and videos are
made by the user elsewhere; the mod gets a copy of the file and, for a bank, the lists the game needs.

``plan`` writes nothing (it only looks at the start of files the user handed over). ``write`` is the approved step: a new empty folder outside every registered
source, Steam library, game and Save folder, never overwriting a file.
"""
from dataclasses import dataclass
import json
from pathlib import Path
import re
from xml.sax.saxutils import escape
from dd_viewer.backend.localization.loc2 import Loc2Error, compile_string_table
from dd_viewer.backend.parser.formats import parse_darkest, parse_json
from dd_viewer.backend.services.modding import hero_template as ht
from dd_viewer.backend.services.modding.hero_template import Finding, PlannedFile
from dd_viewer.backend.services.modding.say import say
from dd_viewer.backend.settings.workspace_export import refuse_reason
from dd_viewer.shared.models.codex_draft import DRAFT_BY_ID
from dd_viewer.shared.models.messages import Message
from dd_viewer.shared.models.game_media import EVENT, GUID, LOAD_WHEN     # LOAD_WHEN: names seen in the game's files

MOD_ID = re.compile(r"[a-z][a-z0-9_]{1,31}")
NEW_ID = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
NEW_EFFECT_ID = re.compile(r"[A-Za-z][A-Za-z0-9_ ]{0,62}[A-Za-z0-9_]")
# IDs that are not plain names: (what a new one must look like, how to say it).
ID_RULES = {
    "effect": (NEW_EFFECT_ID, say("codex.rule_effect")),
    "subtitle": (re.compile(r"vo_[A-Za-z0-9_]{1,80}"), say("codex.rule_subtitle")),
    "journal": (re.compile(r"0|[1-9][0-9]{0,4}"), say("codex.rule_journal")),
    "video": (re.compile(r"(?:dlc/(?:[A-Za-z0-9_]+/)+)?video/[A-Za-z0-9_]{1,64}\.ogv"), say("codex.rule_video")),
}
DEFAULT_ID_RULE = (NEW_ID, say("codex.rule_id"))
MAX_TEXT = 200_000
MAX_ATTACHMENT = 512 * 1024 * 1024
OBJECT_LISTS = frozenset(("combat_start_turn_act_outs", "reaction_act_outs", "effects", "upgrade_requirements", "audio_events",
    "event_guid_overrides"))


def _named(kind):
    return Message(kind.ko, "draft." + kind.type_id)


class DraftError(ValueError):
    """The text of a draft cannot be read or changed; the message is shown to the user."""


# -- one record as text ---------------------------------------------------
def _load(kind, text):
    if len(text) > MAX_TEXT:
        raise DraftError(say("codex.too_long"))
    if kind.is_json:
        try:
            parse_json(text)                     # same limits and rules as the reader
            value = json.loads(text, object_pairs_hook=_unique)
        except (ValueError, RecursionError) as error:
            raise DraftError(say("codex.json_error", error=error)) from None
        if not isinstance(value, dict):
            raise DraftError(say("codex.one_object"))
        return value
    nodes, errors = parse_darkest(text)
    if errors or len(nodes) != 1 or nodes[0].name != kind.container:
        raise DraftError(errors[0] if errors else say("codex.one_line", container=kind.container))
    return nodes[0]


def _unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError(say("codex.twice"))
    return out


def _dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2)


def _is_leaf(value):
    return not isinstance(value, dict) and not (isinstance(value, list) and any(isinstance(v, (dict, list)) for v in value))


def rows(kind, text):
    """((path, value as text), ...) of every single value. Path parts: key, list index, or (field, occurrence)."""
    value, out = _load(kind, text), []
    if not kind.is_json:
        seen = {}
        for found in value.fields:
            index = seen[found.name] = seen.get(found.name, -1) + 1
            out.append(((found.name, index), _join([v.value for v in found.values], any(v.quoted for v in found.values))))
        return tuple(out)
    def walk(node, path):
        if path and _is_leaf(node):
            out.append((path, _join([_plain(v) for v in node], True) if isinstance(node, list) else _plain(node)))
        else:
            for key, child in node.items() if isinstance(node, dict) else enumerate(node):
                walk(child, (*path, key))
    walk(value, ())
    return tuple(out)


def _join(words, quoted):
    return (", " if quoted else " ").join(words)


def _plain(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def path_label(path):
    """Readable form of a row path: effects[1].chance.amount; .darkest fields repeat as name (2)."""
    if len(path) == 2 and isinstance(path[1], int) and not isinstance(path[0], int):
        return path[0] if path[1] == 0 else f"{path[0]} ({path[1] + 1})"
    text = ""
    for part in path:
        text += f"[{part + 1}]" if isinstance(part, int) else ("." if text else "") + part
    return text


def _typed(old, text):
    """Typed text in the JSON type of the value it replaces."""
    text = text.strip()
    if isinstance(old, bool):
        if text.casefold() not in ("true", "false"):
            raise DraftError(say("codex.true_false"))
        return text.casefold() == "true"
    if isinstance(old, (int, float)):
        try:
            number = parse_json(text)
        except ValueError:
            number = None
        if type(number) not in (int, float):
            raise DraftError(say("codex.number"))
        return number
    if old is None and text == "null":
        return None
    return text


def set_value(kind, text, path, new):
    """The record text with one value replaced; everything else keeps its value and order."""
    value = _load(kind, text)
    if kind.is_json:
        *parents, last = path
        holder = value
        for part in parents:
            holder = holder[part]
        old = holder[last]
        if isinstance(old, list):
            if not old and last in OBJECT_LISTS and new.strip():
                raise DraftError(say("codex.group_here"))
            holder[last] = [_typed(old[0] if old else "", w) for w in new.split(",") if w.strip()]
        else:
            holder[last] = _typed(old, new)
        return _dump(value)
    name, index = path
    found = [f for f in value.fields if f.name == name][index]
    quoted = any(v.quoted for v in found.values)
    words = ([w.strip() for w in new.split(",")] if new.strip() else [""]) if quoted else new.split()
    if any('"' in w or "\n" in w or "//" in w for w in words):
        raise DraftError(say("codex.bad_characters"))
    if not quoted and any(w.startswith(".") for w in words):
        raise DraftError(say("codex.leading_dot"))
    fields = []
    for f in value.fields:
        parts = ([f'"{w}"' for w in words] if quoted else words) if f is found else [v.raw for v in f.values]
        fields.append(" ".join(("." + f.name, *parts)))
    changed = f"{value.name}: " + " ".join(fields)
    _load(kind, changed)
    return changed


def _group(kind, text, path):
    """(whole value, the list, the index) of the innermost { } of a list that holds this value."""
    value = _load(kind, text)
    if kind.is_json:
        for size in range(len(path) - 1, 0, -1):
            if isinstance(path[size], int):
                holder = value
                for part in path[:size]:
                    holder = holder[part]
                if isinstance(holder[path[size]], dict):
                    return value, holder, path[size]
    raise DraftError(say("codex.pick_in_group"))


def copy_group(kind, text, path):
    """The record text with the { } around one value repeated right after it."""
    value, holder, index = _group(kind, text, path)
    holder.insert(index + 1, json.loads(json.dumps(holder[index])))
    return _dump(value)


def remove_group(kind, text, path):
    value, holder, index = _group(kind, text, path)
    if len(holder) == 1:
        raise DraftError(say("codex.last_group"))
    del holder[index]
    return _dump(value)


def record_id(kind, text):
    value = _load(kind, text)
    if kind.is_json:
        found = value.get(kind.id_field)
        return found if isinstance(found, str) else ""
    return next((v.value for f in value.fields if f.name == kind.id_field for v in f.values), "")


def darkest_line(node):
    """A parsed line written back with its own tokens."""
    return f"{node.name}: " + " ".join(" ".join(("." + f.name, *(v.raw for v in f.values))) for f in node.fields)


# -- references --------------------------------------------------------------
def _all(value, key):
    """Every string under ``key`` anywhere in a JSON value."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k == key:
                yield from (x for x in (v if isinstance(v, list) else [v]) if isinstance(x, str) and x)
            yield from _all(v, key)
    elif isinstance(value, list):
        for v in value:
            yield from _all(v, key)


def references(kind, text):
    """((kind of ID, ID, field), ...) named by one record."""
    value = _load(kind, text)
    if not kind.is_json:
        named = {"buff_ids": "buff", "riposte_effect": "effect"}
        return tuple((named[f.name], v.value, f.name) for f in value.fields if f.name in named for v in f.values if v.value.strip())
    out = []
    keys = {"trinket": (("buffs", "buff"), ("hero_class_requirements", "hero"), ("rarity", "rarity")),
        "quirk": (("buffs", "buff"), ("incompatible_quirks", "quirk"), ("curio_tag", "curio_tag")),
        "buff": (("stat_type", "stat_type"), ("rule_type", "rule_type")),
        "camping": (("hero_classes", "hero"),),
        "affliction": (("buff_ids", "buff"), ("curio_tag", "curio_tag"), ("effect", "effect"))}
    if kind.type_id == "narration":
        return tuple(dict.fromkeys(("event", _event(found), "audio_event") for found in _all(value, "audio_event") if found.strip()))
    for key, target in keys.get("quirk" if kind.type_id == "disease" else kind.type_id, ()):
        out += [(target, found, key) for found in _all(value, key)
            if not (target == "curio_tag" and found.strip().casefold() == "none")]     # the game's own word for "no tag"
    if kind.type_id == "trinket":
        for key in value:
            if key.endswith("_additional_effects"):
                out += [("effect", found, key) for found in _all({key: value[key]}, key)]
    if kind.type_id == "camping":
        out += [("buff", e["sub_type"], "sub_type") for e in value.get("effects") or () if isinstance(e, dict)
            and e.get("type") == "buff" and isinstance(e.get("sub_type"), str) and e["sub_type"]]
    return tuple(dict.fromkeys(out))


def _event(name):
    """One spelling for narration ("/vo/x") and bank lists ("event:/vo/x")."""
    return name.strip().removeprefix("event:")


_KIND_WORDS = {"event": say("codex.kind_event"), "buff": say("codex.kind_buff"), "effect": say("codex.kind_effect"), "hero": say("codex.kind_hero"), "quirk": say("codex.kind_quirk"), "rarity": say("codex.kind_rarity"), "curio_tag": say("codex.kind_curio_tag"),
    "stat_type": say("codex.kind_stat_type"), "rule_type": say("codex.kind_rule_type")}


# -- plan ----------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class CodexPlan:
    hero_id: str                     # name shared with the hero template writer: the id of the mod
    files: tuple[PlannedFile, ...]
    findings: tuple[Finding, ...]
    changes: tuple[tuple[str, str, str], ...] = ()     # (record and field, before, after)
    attachments: tuple[tuple[str, str], ...] = ()       # (full path on this computer, path in the mod)

    @property
    def ok(self):
        return not any(f.level == "error" for f in self.findings)

    def as_dict(self):
        return {"id": self.hero_id, "ok": self.ok, "files": [f.as_dict() for f in self.files],
            "findings": [f.as_dict() for f in self.findings], "changes": [list(c) for c in self.changes]}


def diff(kind, before, after):
    """((field, before, after), ...) between two texts of the same record type."""
    old, new = dict(rows(kind, before)), dict(rows(kind, after))
    return tuple((path_label(p), old.get(p, "∅"), new.get(p, "∅")) for p in dict.fromkeys((*old, *new)) if old.get(p) != new.get(p))


def _same_kind(kind):
    """Diseases and quirks are one ID space in one file."""
    return "quirk" if kind.type_id == "disease" else kind.type_id


def _item_parts(kind, text):
    if kind.type_id != "item":
        return "", record_id(kind, text)
    values = {f.name: (f.values[0].value if f.values else "") for f in _load(kind, text).fields}
    return values.get("type", ""), values.get("id", "")


def full_id(kind, text):
    """The DataID the codex uses: items carry their type."""
    item_type, found = _item_parts(kind, text)
    return (f"{item_type}:{found}" if found else item_type) if kind.type_id == "item" else found


def format_key(kind, pattern, text):
    item_type, found = _item_parts(kind, text)
    trait = _load(kind, text).get("overstress_type") if kind.type_id == "affliction" else ""
    when = _load(kind, text).get("load_when") if kind.type_id == "sound" else ""
    return pattern.format(id=found, type=item_type, when=when, kind="virtue" if trait == "virtue" else "affliction")


def subtitle_entries(kind, draft, language, text, add):
    """((key, text), ...): one line of text is one part, shown one after another."""
    found, parts = record_id(kind, draft.text), [line.strip() for line in text.splitlines() if line.strip()]
    if found == draft.original_id:
        old = next((t for lang, _, t in draft.original_names if lang == language), "").splitlines()
        if len(parts) < len(old):
            add("error", "subtitle_parts", say("codex.fewer_lines", ko=_named(kind), found=found, old=len(old)))
    return tuple((f"str_{found}_{i}", part) for i, part in enumerate(parts))


def attachment_error(path):
    """Why a handed-over file cannot be used, or None. Reads only its first bytes."""
    starts = {".png": lambda b: b.startswith(b"\x89PNG\r\n\x1a\n"), ".ogv": lambda b: b.startswith(b"OggS"),
        ".bank": lambda b: b.startswith(b"RIFF") and b[8:12] == b"FEV "}
    file = Path(path)
    try:
        if not file.is_absolute() or not file.is_file():
            return say("codex.file_missing")
        size = file.stat().st_size
        with open(file, "rb") as handle:
            head = handle.read(16)
    except OSError:
        return say("codex.file_unreadable")
    if size > MAX_ATTACHMENT:
        return say("codex.file_large")
    known = starts.get(file.suffix.casefold())
    return None if known and known(head) else say("codex.file_wrong")


def _check(draft, kind, known, made, unchecked, add):
    """Adds the findings of one draft; returns its changes."""
    found = full_id(kind, draft.text)
    where = say("codex.where", ko=_named(kind), found=found)
    plain_id = _item_parts(kind, draft.text)[1]
    same = found == draft.original_id
    if same:
        changes = diff(kind, draft.original_text, draft.text)
        if not changes and not draft.attachment and not any(name.strip() or text.strip() for _, name, text in draft.names):
            add("error", "no_change", say("codex.no_change", where=where))
        if kind.type_id == "narration":
            add("info", "adds_lines", say("codex.adds_lines", where=where))
        elif kind.type_id == "video":
            add("info", "replaces_file", say("codex.replaces_video", where=where))
        else:
            add("info", "redefines", say("codex.redefines", where=where))
    else:
        changes = ()
        rule, how = ID_RULES.get(kind.type_id, DEFAULT_ID_RULE)
        if not rule.fullmatch(plain_id):
            add("error", "invalid_id", say("codex.new_id", where=where, how=how))
        elif kind.type_id == "narration":
            if not known.get("narration"):
                unchecked.add(say("codex.narration_situation"))
            elif found not in known["narration"]:
                add("warning", "unknown_situation", say("codex.unknown_situation", where=where))
        elif found.casefold() in {k.casefold() for k in known.get(_same_kind(kind), ())}:
            add("error", "used_id", say("codex.used_id", where=where))
    _check_media(draft, kind, where, same, known, unchecked, add)
    for target, name, key in references(kind, draft.text):
        ids = known.get(target)
        if not ids and (target, name) not in made:
            unchecked.add(_KIND_WORDS[target])
        elif name not in ids and (target, name) not in made:
            add("warning", "unknown_reference", say("codex.unknown_reference", where=where, key=key, kind_words=_KIND_WORDS[target], name=name))
    return tuple((f"{found} · {label}", a, b) for label, a, b in changes)


def _check_media(draft, kind, where, same, known, unchecked, add):
    value = _load(kind, draft.text) if kind.is_json else {}
    if kind.type_id == "narration" and not any(isinstance(e, dict) for e in value.get("audio_events") or ()):
        add("error", "no_lines", say("codex.no_lines", where=where))
    if kind.text_only and not same and not any(text.strip() for _, _, text in draft.names):
        add("error", "no_text", say("codex.no_text", where=where))
    if kind.type_id == "journal" and not same and not known.get("journal_drop"):
        unchecked.add(say("codex.journal_loot"))
    elif kind.type_id == "journal" and not same and record_id(kind, draft.text) not in known["journal_drop"]:
        add("warning", "not_dropped", say("codex.not_dropped", where=where))
    if kind.type_id == "sound":
        if value.get("load_when") not in LOAD_WHEN:
            add("error", "load_when", say("codex.load_when", where=where, load_when=LOAD_WHEN))
        rows = value.get("event_guid_overrides")
        rows = rows if isinstance(rows, list) else [rows]
        for row in rows:
            row = row if isinstance(row, dict) else {}
            if not EVENT.fullmatch(str(row.get("event_id"))) or not GUID.fullmatch(str(row.get("guid_override"))):
                add("error", "event_guid", say("codex.event_guid", where=where))
                break
        if not rows:
            add("error", "event_guid", say("codex.no_event", where=where))
    if draft.attachment:
        reason = attachment_error(draft.attachment)
        wanted = kind.attached.format(id="x", type="x", when="x").rsplit(".", 1)[-1] if kind.attached and kind.type_id != "video" else "ogv"
        if kind.attached is None:
            add("error", "attachment", say("codex.no_attachment", where=where))
        elif not reason and Path(draft.attachment).suffix.casefold() != "." + wanted:
            reason = say("codex.wrong_extension", wanted=wanted)
        if reason:
            add("error", "attachment", say("codex.bad_attachment", where=where, reason=reason), draft.attachment)


def _own_files(kind, draft):
    """Files of one sound bank: which banks to load, and which event is which sound."""
    value, found = _load(kind, draft.text), record_id(kind, draft.text)
    stem = f"audio/{found}.{value.get('load_when')}"
    return (PlannedFile(stem + ".load_order.json", "load_order", "new", _dump({"load_order": [f"secondary_banks/{found}.bank"]}) + "\n"),
        PlannedFile(stem + ".guid_overrides.json", "guid_overrides", "new",
            _dump({"event_guid_overrides": value.get("event_guid_overrides")}) + "\n"))


def _body(container, texts):
    values = [json.loads(t) for t in texts]
    if container == "entries" and any("audio_events" in v for v in values):
        # Narration files also list the filter names their lines use.
        filters = dict.fromkeys(f for v in values for f in _all(v, "filter"))
        return _dump({"filters": list(filters), container: values})
    return _dump({container: values})


def _names_xml(entries):
    out = ['<?xml version="1.0" encoding="UTF-8"?>', "<root>"]
    for language in dict.fromkeys(lang for lang, _, _ in entries):
        out.append(f'  <language id="{language}">')
        out += [f'    <entry id="{escape(key, {chr(34): "&quot;"})}"><![CDATA[{text}]]></entry>' for lang, key, text in entries if lang == language]
        out.append("  </language>")
    return "\n".join((*out, "</root>")) + "\n"


def _project(title):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<project>\n    <PreviewIconFile>preview_icon.png</PreviewIconFile>\n'
        f"    <Title>{escape(title)}</Title>\n    <Language>english</Language>\n    <UpdateDetails></UpdateDetails>\n"
        "    <Visibility>private</Visibility>\n    <UploadMode>dont_submit</UploadMode>\n    <VersionMajor>0</VersionMajor>\n"
        "    <VersionMinor>1</VersionMinor>\n    <TargetBuild>0</TargetBuild>\n    <Tags></Tags>\n    <ItemDescription></ItemDescription>\n</project>\n")


def plan(drafts, *, mod_id, title="", known=()):
    """CodexPlan for a tuple of Draft. ``known`` = ((kind, IDs), ...) of the registered sources."""
    known, findings, changes = {kind: frozenset(found) for kind, found in known}, [], []
    add = lambda level, code, message, path="": findings.append(Finding(level, code, message, path))
    if not MOD_ID.fullmatch(mod_id):
        add("error", "invalid_mod_id", say("codex.mod_id"))
        return CodexPlan(mod_id, (), tuple(findings))
    if not drafts:
        add("error", "empty", say("codex.empty"))
        return CodexPlan(mod_id, (), tuple(findings))
    readable = []
    for draft in drafts:
        kind = DRAFT_BY_ID[draft.type_id]
        try:
            full_id(kind, draft.text)
            readable.append((draft, kind))
        except DraftError as error:
            add("error", "syntax", f"{kind.ko} {draft.original_id}: {error}")
    made = {}
    for draft, kind in readable:
        key = (_same_kind(kind), full_id(kind, draft.text))
        made[key] = made.get(key, 0) + 1
    for (_, found), count in made.items():
        if count > 1:
            add("error", "repeated", say("codex.added_twice", found=found, count=count))
    for draft, kind in readable:
        if kind.type_id == "sound":     # its events count as known for the narration lines of this mod
            listed = _load(kind, draft.text).get("event_guid_overrides")
            for row in listed if isinstance(listed, list) else ():
                if isinstance(row, dict) and isinstance(row.get("event_id"), str):
                    made.setdefault(("event", _event(row["event_id"])), 1)
    contents, entries, resources, unchecked, files, attachments = {}, [], [], set(), [], []
    for draft, kind in readable:
        changes += _check(draft, kind, known, made, unchecked, add)
        if kind.type_id == "sound":
            files += _own_files(kind, draft)
        elif not kind.text_only and kind.type_id != "video":
            contents.setdefault((kind.output.format(mod=mod_id), kind.container, kind.is_json), []).append(draft.text)
        for language, name, description in draft.names:
            for pattern, text in ((kind.name_key, name), (kind.description_key, description)):
                if pattern and text.strip():
                    if "]]>" in text:
                        add("error", "bad_text", say("codex.bad_name_text"))
                    if kind.type_id == "subtitle":
                        entries += [(language, *row) for row in subtitle_entries(kind, draft, language, text, add)]
                    else:
                        entries.append((language, format_key(kind, pattern, draft.text), text.strip()))
        if full_id(kind, draft.text) != draft.original_id:
            if kind.name_key and not any(name.strip() for _, name, _ in draft.names):
                add("warning", "no_name", say("codex.no_name", ko=_named(kind), full_id=full_id(kind, draft.text)))
        if kind.attached and draft.attachment:
            attachments.append((draft.attachment, format_key(kind, kind.attached, draft.text)))
        elif kind.file or kind.icon and full_id(kind, draft.text) != draft.original_id:
            resources.append(format_key(kind, kind.attached, draft.text))
    if unchecked:
        add("info", "unchecked", say("codex.unchecked", unchecked=sorted(unchecked)))
    files.insert(0, PlannedFile("project.xml", "project", "new", _project(title.strip() or mod_id)))
    for (path, container, is_json), texts in contents.items():
        body = _body(container, texts) if is_json else "\n".join(t.strip() for t in texts)
        files.append(PlannedFile(path, container, "new", body + "\n"))
    if entries and not any(f.code == "bad_text" for f in findings):
        path = f"localization/{mod_id}.string_table.xml"
        table = _names_xml(entries)
        files.append(PlannedFile(path, "names", "new", table))
        try:                            # checked here so that write never stops halfway
            built = [p.rsplit("/", 1)[-1] for p, _ in compile_string_table(path, table.encode("utf-8"))]
        except Loc2Error as error:
            add("error", "bad_text", say("codex.loc_failed", error=error), path)
        else:
            add("info", "loc_build", say("codex.loc_build", built=built), path)
    for path in dict.fromkeys(resources):
        files.append(PlannedFile(path, "icon", "resource"))
        add("warning", "needs_icon", say("codex.needs_files"), path)
    files += [PlannedFile(path, "attachment", "attached") for _, path in attachments]
    if any(d.type_id == "trinket" and full_id(k, d.text) != d.original_id for d, k in readable):
        add("info", "obtain", say("codex.trinket_source"))
    if any(d.type_id == "video" for d, _ in readable):
        add("info", "video_format", say("codex.video_format"))
    add("info", "not_game_tested", say("codex.format_only"))
    return CodexPlan(mod_id, tuple(files), tuple(findings), tuple(changes), tuple(attachments))


class CodexTemplateService:
    """Codex Settings commands. ``write`` runs only after the user presses the button."""
    rows = staticmethod(rows)
    set_value = staticmethod(set_value)
    copy_group = staticmethod(copy_group)
    remove_group = staticmethod(remove_group)
    path_label = staticmethod(path_label)
    full_id = staticmethod(full_id)
    plan = staticmethod(plan)
    DraftError = DraftError

    def __init__(self, extra_protected=()):
        self.extra_protected = tuple(extra_protected)

    def write(self, codex_plan, folder, source_roots=()):
        """{"refused": reason} or {"result": written paths}."""
        protected = (*self.extra_protected, *source_roots)
        reason = refuse_reason(folder, protected)
        if reason:
            return {"refused": reason}
        # Looked at again: a chosen file may have moved since the preview.
        if any(attachment_error(source) for source, _ in codex_plan.attachments):
            return {"refused": "attachment_missing"}
        try:
            return {"result": ht.write(codex_plan, Path(folder), protected_roots=protected,
                borrowed=tuple((source, path, False) for source, path in codex_plan.attachments), read_base=lambda p: Path(p).read_bytes())}
        except ht.WriteRefused as error:
            return {"refused": error.reason}


COMMANDS = {
    "mod.codex_template.plan": {"access": "read"},
    "mod.codex_template.write": {"access": "approved_write"},
}
