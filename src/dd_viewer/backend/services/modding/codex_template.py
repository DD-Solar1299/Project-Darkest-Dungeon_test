"""Codex Settings: make a mod with new or changed codex records.

Every record type here is read from files whose name is free apart from a fixed suffix, so the
mod carries its own files and never a copy of an original file:

* a new ID adds a record;
* an ID that already exists is defined again, and the definition read last is used by the game.

``plan`` is pure. ``write`` is the approved step: a new empty folder outside every registered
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
from dd_viewer.backend.settings.workspace_export import refuse_reason
from dd_viewer.shared.models.codex_draft import DRAFT_BY_ID

MOD_ID = re.compile(r"[a-z][a-z0-9_]{1,31}")
NEW_ID = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
NEW_EFFECT_ID = re.compile(r"[A-Za-z][A-Za-z0-9_ ]{0,62}[A-Za-z0-9_]")
MAX_TEXT = 200_000
OBJECT_LISTS = frozenset(("combat_start_turn_act_outs", "reaction_act_outs", "effects", "upgrade_requirements"))


class DraftError(ValueError):
    """The text of a draft cannot be read or changed; the message is shown to the user."""


# -- one record as text ---------------------------------------------------
def _load(kind, text):
    if len(text) > MAX_TEXT:
        raise DraftError("원문이 너무 길다.")
    if kind.is_json:
        try:
            parse_json(text)                     # same limits and rules as the reader
            value = json.loads(text, object_pairs_hook=_unique)
        except (ValueError, RecursionError) as error:
            raise DraftError(f"JSON 문법 오류: {error}") from None
        if not isinstance(value, dict):
            raise DraftError("항목 하나를 { } 안에 적어야 한다.")
        return value
    nodes, errors = parse_darkest(text)
    if errors or len(nodes) != 1 or nodes[0].name != kind.container:
        raise DraftError(errors[0] if errors else f"'{kind.container}:'로 시작하는 줄 하나만 적어야 한다.")
    return nodes[0]


def _unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("같은 이름의 칸이 두 번 있다")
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
            raise DraftError("true 또는 false로 적는다.")
        return text.casefold() == "true"
    if isinstance(old, (int, float)):
        try:
            number = parse_json(text)
        except ValueError:
            number = None
        if type(number) not in (int, float):
            raise DraftError("숫자로 적는다.")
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
                raise DraftError("이 칸에는 { } 묶음이 들어간다. 아래 원문에서 고친다.")
            holder[last] = [_typed(old[0] if old else "", w) for w in new.split(",") if w.strip()]
        else:
            holder[last] = _typed(old, new)
        return _dump(value)
    name, index = path
    found = [f for f in value.fields if f.name == name][index]
    quoted = any(v.quoted for v in found.values)
    words = ([w.strip() for w in new.split(",")] if new.strip() else [""]) if quoted else new.split()
    if any('"' in w or "\n" in w or "//" in w for w in words):
        raise DraftError("따옴표, 줄바꿈, //는 쓸 수 없다.")
    if not quoted and any(w.startswith(".") for w in words):
        raise DraftError("값은 점(.)으로 시작할 수 없다. 소수는 0.5처럼 적는다.")
    fields = []
    for f in value.fields:
        parts = ([f'"{w}"' for w in words] if quoted else words) if f is found else [v.raw for v in f.values]
        fields.append(" ".join(("." + f.name, *parts)))
    changed = f"{value.name}: " + " ".join(fields)
    _load(kind, changed)
    return changed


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
    for key, target in keys["quirk" if kind.type_id == "disease" else kind.type_id]:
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


_KIND_WORDS = {"buff": "버프", "effect": "효과", "hero": "영웅", "quirk": "기벽·질병", "rarity": "장신구 등급", "curio_tag": "골동품 종류",
    "stat_type": "능력치 종류", "rule_type": "조건 종류"}


# -- plan ----------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class CodexPlan:
    hero_id: str                     # name shared with the hero template writer: the id of the mod
    files: tuple[PlannedFile, ...]
    findings: tuple[Finding, ...]
    changes: tuple[tuple[str, str, str], ...] = ()     # (record and field, before, after)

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
    return pattern.format(id=found, type=item_type, kind="virtue" if trait == "virtue" else "affliction")


def _check(draft, kind, known, made, unchecked, add):
    """Adds the findings of one draft; returns its changes."""
    found = full_id(kind, draft.text)
    where = f"{kind.ko} '{found}'"
    plain_id = _item_parts(kind, draft.text)[1]
    same = found == draft.original_id
    if same:
        changes = diff(kind, draft.original_text, draft.text)
        if not changes and not any(name.strip() or text.strip() for _, name, text in draft.names):
            add("error", "no_change", f"{where}: 바뀐 값이 없다.")
        add("info", "redefines", f"{where}: 같은 ID를 다시 정의한다. 같은 항목을 고친 다른 모드와 함께 켜면 게임 모드 목록에서 위에 있는 모드의 값이 쓰인다.")
    else:
        changes = ()
        if not (NEW_EFFECT_ID if kind.type_id == "effect" else NEW_ID).fullmatch(plain_id):
            add("error", "invalid_id", f"{where}: 새 ID는 영문으로 시작하고 영문·숫자·밑줄만 쓴다(효과는 띄어쓰기 가능).")
        elif found.casefold() in {k.casefold() for k in known.get(_same_kind(kind), ())}:
            add("error", "used_id", f"{where}: 이미 있는 ID다. 고치려면 그 항목을 불러와 고친다.")
    for target, name, key in references(kind, draft.text):
        ids = known.get(target)
        if not ids and (target, name) not in made:
            unchecked.add(_KIND_WORDS[target])
        elif name not in ids and (target, name) not in made:
            add("warning", "unknown_reference", f"{where}: {key}에 적은 {_KIND_WORDS[target]} '{name}'를 등록된 자료와 이 모드에서 찾지 못했다.")
    return tuple((f"{found} · {label}", a, b) for label, a, b in changes)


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
        add("error", "invalid_mod_id", "모드 ID는 영문 소문자로 시작하고 소문자·숫자·밑줄만 2~32자로 쓴다.")
        return CodexPlan(mod_id, (), tuple(findings))
    if not drafts:
        add("error", "empty", "담은 항목이 없다.")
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
            add("error", "repeated", f"'{found}'를 {count}번 담았다. 하나만 남긴다.")
    contents, entries, resources, unchecked = {}, [], [], set()
    for draft, kind in readable:
        changes += _check(draft, kind, known, made, unchecked, add)
        contents.setdefault((kind.output.format(mod=mod_id), kind.container, kind.is_json), []).append(draft.text)
        for language, name, description in draft.names:
            for pattern, text in ((kind.name_key, name), (kind.description_key, description)):
                if pattern and text.strip():
                    if "]]>" in text:
                        add("error", "bad_text", "이름과 설명에는 ]]>를 쓸 수 없다.")
                    entries.append((language, format_key(kind, pattern, draft.text), text.strip()))
        if full_id(kind, draft.text) != draft.original_id:
            if kind.name_key and not any(name.strip() for _, name, _ in draft.names):
                add("warning", "no_name", f"{kind.ko} '{full_id(kind, draft.text)}': 이름을 적지 않아 게임에 ID나 빈 이름이 보일 수 있다.")
            if kind.icon:
                resources.append(format_key(kind, kind.icon, draft.text))
    if unchecked:
        add("info", "unchecked", "등록된 자료가 없어 확인하지 못한 연결: " + ", ".join(sorted(unchecked)))
    files = [PlannedFile("project.xml", "project", "new", _project(title.strip() or mod_id))]
    for (path, container, is_json), texts in contents.items():
        body = _dump({container: [json.loads(t) for t in texts]}) if is_json else "\n".join(t.strip() for t in texts)
        files.append(PlannedFile(path, container, "new", body + "\n"))
    if entries and not any(f.code == "bad_text" for f in findings):
        path = f"localization/{mod_id}.string_table.xml"
        table = _names_xml(entries)
        files.append(PlannedFile(path, "names", "new", table))
        try:                            # checked here so that write never stops halfway
            built = [p.rsplit("/", 1)[-1] for p, _ in compile_string_table(path, table.encode("utf-8"))]
        except Loc2Error as error:
            add("error", "bad_text", f"이름과 설명을 게임용 번역 파일로 만들 수 없다: {error}", path)
        else:
            add("info", "loc_build", "만들 때 게임이 읽는 번역 파일도 함께 만든다: " + ", ".join(built)
                + ". 문구를 고치면 다시 만든다.", path)
    for path in dict.fromkeys(resources):
        files.append(PlannedFile(path, "icon", "resource"))
        add("warning", "needs_icon", "그림은 만들지 않는다. 이 경로에 직접 넣어야 한다.", path)
    if any(d.type_id == "trinket" and full_id(k, d.text) != d.original_id for d, k in readable):
        add("info", "obtain", "새 장신구는 등급과 origin_dungeon에 따라 얻는다. 특정 보상으로 주려면 전리품 표를 따로 고쳐야 한다.")
    add("info", "not_game_tested", "만든 파일은 형식 검사만 했다. 게임에서 확인해야 한다.")
    return CodexPlan(mod_id, tuple(files), tuple(findings), tuple(changes))


class CodexTemplateService:
    """Codex Settings commands. ``write`` runs only after the user presses the button."""
    rows = staticmethod(rows)
    set_value = staticmethod(set_value)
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
        try:
            return {"result": ht.write(codex_plan, Path(folder), protected_roots=protected)}
        except ht.WriteRefused as error:
            return {"refused": error.reason}


COMMANDS = {
    "mod.codex_template.plan": {"access": "read"},
    "mod.codex_template.write": {"access": "approved_write"},
}
