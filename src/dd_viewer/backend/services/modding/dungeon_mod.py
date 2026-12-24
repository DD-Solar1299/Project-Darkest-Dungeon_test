"""Dungeon mod maker (SDD-V2-DUN-SETTING-001): plan → check → write into a new folder.

The originals are the committed texts the dungeon settings page returned; they are never changed.
Edits are small and exact (one line, one JSON value, one image), everything else keeps its bytes,
so unknown fields survive. The result is a new mod folder:

- added encounters go to a new ``<mod>.<dungeon>.<difficulty>.mash.darkest`` (the way the official
  DLC adds rows) and leave the original file alone;
- changed or removed rows and values need a full copy at the same path, which replaces it;
- a new dungeon starts from an existing one with its files renamed.

Commands take and return plain values so the screen, API and MCP share one implementation.
``write`` is the approved_write step.
"""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape
from dd_viewer.backend.localization.loc2 import compile_string_table
from dd_viewer.backend.parser.formats import parse_darkest, parse_json
from dd_viewer.backend.services.modding.hero_template import Finding, PlannedFile, WriteRefused, write as write_files
from dd_viewer.backend.services.modding.say import in_english, say
from dd_viewer.backend.settings.workspace_export import refuse_reason
from dd_viewer.shared.models.dungeon import ENCOUNTER_KINDS, PROP_POOLS, MAX_SLOTS
from dd_viewer.shared.models.parsed import JsonObject

ID = re.compile(r"[a-z][a-z0-9_]{0,31}")
NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?")
TOKEN = re.compile(r"[A-Za-z0-9_+\-]+")
PNG = b"\x89PNG\r\n\x1a\n"
MAX_EDITS = 500
CHECKLIST = "DUNGEON_MOD_CHECKLIST.md"
OPS = ("add_encounter", "add_prop", "set_row", "remove_row", "set_value", "image", "new_dungeon")


# ---------------------------------------------------------------- JSON values

def load_json(raw):
    return parse_json(raw.decode("utf-8-sig"))


def json_values(value, pointer=""):
    """(JSON pointer, scalar) in file order."""
    if isinstance(value, JsonObject):
        for k, v in value.pairs:
            yield from json_values(v, pointer + "/" + k.replace("~", "~0").replace("/", "~1"))
    elif isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            yield from json_values(v, f"{pointer}/{i}")
    else:
        yield pointer, value


_JSON_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|[{}\[\],:]|[^\s{}\[\],:"]+')


def json_spans(text):
    """{pointer: (start, end)} of every scalar, first occurrence wins. ``text`` must be valid JSON."""
    out, stack, pointer_key = {}, [], None
    for m in _JSON_TOKEN.finditer(text):
        t = m.group()
        if t in "{[":
            stack.append([t, 0, None])
        elif t in "}]":
            stack.pop()
        elif t == ",":
            stack[-1][1] += 1
            stack[-1][2] = None
        elif t == ":":
            continue
        elif stack and stack[-1][0] == "{" and stack[-1][2] is None:
            stack[-1][2] = json.loads(t)
        else:
            pointer = "".join("/" + (s[2].replace("~", "~0").replace("/", "~1") if s[0] == "{" else str(s[1])) for s in stack)
            out.setdefault(pointer, m.span())
    return out


def _json_literal(old, text):
    """New JSON literal of the same type as ``old``; ValueError when the text does not fit."""
    if isinstance(old, bool):
        if text not in ("true", "false"):
            raise ValueError
        return text
    if isinstance(old, int):
        if not re.fullmatch(r"-?(0|[1-9][0-9]*)", text):
            raise ValueError
        return text
    if isinstance(old, float):
        if not re.fullmatch(r"-?(0|[1-9][0-9]*)(\.[0-9]+)?", text):
            raise ValueError
        return text
    if isinstance(old, str) and len(text) <= 256 and all(ord(c) >= 32 for c in text):
        return json.dumps(text, ensure_ascii=False)
    raise ValueError


# ---------------------------------------------------------------- plan

@dataclass(frozen=True, slots=True)
class DungeonModPlan:
    """Duck-compatible with the shared folder writer (``ok``, ``files``)."""
    mod_id: str
    dungeon_id: str
    files: tuple[PlannedFile, ...]
    images: tuple[tuple[str, bytes], ...] = field(repr=False)
    findings: tuple[Finding, ...] = ()

    @property
    def hero_id(self):
        return self.mod_id

    @property
    def ok(self):
        return not any(f.level == "error" for f in self.findings)

    def as_dict(self):
        return {"mod_id": self.mod_id, "dungeon_id": self.dungeon_id, "ok": self.ok,
            "files": [f.as_dict(True) for f in self.files] + [{"path": p, "component": "image", "origin": "image",
                "writes": True} for p, _ in self.images],
            "findings": [f.as_dict() for f in self.findings]}


def _newline(text):
    return "\r\n" if "\r\n" in text else "\n"


def encounter_line(kind, weight, monsters, *, name="", extra=""):
    parts = [kind + ":"] + ([f".name {name}"] if name else []) + ([f".chance {weight}"] if weight else [])
    return " ".join(parts + [".types " + " ".join(monsters)] + ([extra] if extra else []))


def _replace_fields(line, weight, types):
    """Change only the weight and the types of one .darkest line; other fields keep their text."""
    def swap(text, name, value):
        pattern = re.compile(r"(\." + name + r"[ \t]+)([^.\s][^\s]*(?:[ \t]+[^.\s/][^\s]*)*)")
        return pattern.sub(lambda m: m.group(1) + value, text, count=1)
    if weight:
        line = swap(line, "chance", weight)
    return swap(line, "types", " ".join(types)) if types else line


class _Builder:
    def __init__(self, mod_id, dungeon_id, documents, known_monsters, known_props):
        self.mod_id, self.dungeon_id = mod_id, dungeon_id
        self.originals = {d.path: d for d in documents}
        self.texts, self.new, self.images, self.findings = {}, {}, {}, []
        self.monsters, self.props = set(known_monsters), set(known_props)
        self.removed, self.appended = {}, {}

    def add(self, level, code, message, path=""):
        finding = Finding(level, code, message, path)
        if finding not in self.findings:
            self.findings.append(finding)

    def text(self, path):
        if path not in self.texts:
            document = self.originals.get(path)
            if document is None:
                self.add("error", "unknown_file", say("dungeon.no_file", path=path), path)
                return None
            self.texts[path] = document.raw.decode("utf-8")      # keeps a byte order mark
        return self.texts[path]

    # -- checks shared by several edits
    def check_types(self, kind, types, path):
        if not types or any(not TOKEN.fullmatch(t) for t in types):
            self.add("error", "bad_types", say("dungeon.bad_ids"), path)
            return False
        if kind in ENCOUNTER_KINDS:
            if len(types) > MAX_SLOTS:
                self.add("error", "too_many", say("dungeon.too_many", max_slots=MAX_SLOTS), path)
            known, what = self.monsters, say("dungeon.monster")
        elif kind in PROP_POOLS:
            known, what = self.props, say("dungeon.prop")
        else:
            return True
        for t in dict.fromkeys(types):
            if t not in known:
                self.add("error", "missing_reference", say("dungeon.unknown", what=what, t=t), path)
        return True

    def check_weight(self, weight, path):
        if weight and not NUMBER.fullmatch(weight):
            self.add("error", "bad_weight", say("dungeon.bad_weight", weight=weight), path)
            return False
        return True

    # -- edits
    def add_encounter(self, e):
        kind, difficulty, weight = e.get("kind", ""), str(e.get("difficulty", "")), str(e.get("weight", ""))
        types = list(e.get("types") or ())
        path = f"dungeons/{self.dungeon_id}/{self.mod_id}.{self.dungeon_id}.{difficulty}.mash.darkest"
        if kind not in ENCOUNTER_KINDS or kind == "named":
            return self.add("error", "bad_kind", say("dungeon.pick_place"), path)
        if not difficulty.isdigit():
            return self.add("error", "bad_difficulty", say("dungeon.pick_level"), path)
        if not weight:
            return self.add("error", "bad_weight", say("dungeon.no_weight"), path)
        if self.check_weight(weight, path) and self.check_types(kind, types, path):
            self.new.setdefault(path, []).append(encounter_line(kind, weight, types))

    def add_prop(self, e):
        """Prop rows live in one file per dungeon, so adding one means a full copy at the same path."""
        pool, weight, types = e.get("kind", ""), str(e.get("weight", "")), list(e.get("types") or ())
        path = next((p for p, d in self.originals.items() if p.endswith(".props.darkest") and not d.shared), None)
        if path is None:
            return self.add("error", "no_props_file", say("dungeon.no_props"))
        if pool not in PROP_POOLS or not weight or not self.check_weight(weight, path):
            return self.add("error", "bad_prop", say("dungeon.no_prop_weight"), path)
        if self.check_types(pool, types, path):
            self.appended.setdefault(path, []).append(f"{pool}: .chance {weight} .types " + " ".join(types))

    def row(self, e):
        path, number = e.get("path", ""), e.get("line")
        text = self.text(path)
        if text is None:
            return None
        lines = text.splitlines(keepends=True)
        if type(number) is not int or not 1 <= number <= len(lines) or not lines[number - 1].strip():
            self.add("error", "unknown_row", say("dungeon.no_line", path=path, number=number), path)
            return None
        return path, number, lines

    def set_row(self, e):
        found = self.row(e)
        if found is None:
            return
        path, number, lines = found
        kind = lines[number - 1].lstrip("\ufeff").split(":", 1)[0].strip()
        weight, types = str(e.get("weight") or ""), list(e.get("types") or ())
        nodes, _ = parse_darkest(lines[number - 1].lstrip("\ufeff"))
        if types == [t.value for n in nodes for f in n.fields if f.name == "types" for t in f.values]:
            types = []      # unchanged members keep their text, even a name this index cannot find
        if not self.check_weight(weight, path) or types and not self.check_types(kind, types, path):
            return
        lines[number - 1] = _replace_fields(lines[number - 1], weight, types)
        self.texts[path] = "".join(lines)

    def remove_row(self, e):
        found = self.row(e)
        if found is not None:
            self.removed.setdefault(found[0], set()).add(found[1])

    def set_value(self, e):
        path, pointer, value = e.get("path", ""), e.get("pointer", ""), e.get("value", "")
        text = self.text(path)
        if text is None:
            return
        body = text.lstrip("\ufeff")
        old = dict(json_values(parse_json(body)))
        if pointer not in old:
            return self.add("error", "unknown_value", say("dungeon.no_value", path=path, pointer=pointer), path)
        try:
            literal = _json_literal(old[pointer], str(value))
        except ValueError:
            return self.add("error", "bad_value", say("dungeon.other_type", pointer=pointer, old=str(old[pointer])), path)
        start, end = json_spans(body)[pointer]
        self.texts[path] = text[:len(text) - len(body)] + body[:start] + literal + body[end:]
        if pointer.startswith("/plot_quests/") and pointer.endswith("/dungeon"):
            self.add("warning", "quest_moved", say("dungeon.quest_dungeon"), path)

    def image(self, e):
        path, raw, size = e.get("path", ""), e.get("png"), tuple(e.get("size") or ())
        if not re.fullmatch(r"(?:[^\\:*?\"<>|/]+/)*dungeons/(?:[^\\:*?\"<>|/]+/)+[^\\:*?\"<>|/]+\.png", path) or ".." in path.split("/"):
            return self.add("error", "unsafe_path", say("dungeon.bad_image_path", path=path), path)
        if not isinstance(raw, bytes) or not raw.startswith(PNG) or len(raw) < 24:
            return self.add("error", "not_png", say("dungeon.not_png"), path)
        new = (int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big"))
        if size and new != size:
            return self.add("error", "image_size", say("dungeon.image_size", size=size[0], size2=size[1], new=new[0], new2=new[1]), path)
        self.images[path] = raw

    def new_dungeon(self, e):
        new, index = e.get("id", ""), str(e.get("id_index", ""))
        if not ID.fullmatch(new) or new in set(e.get("existing") or ()) or new == self.dungeon_id:
            return self.add("error", "bad_dungeon_id", say("dungeon.bad_dungeon_id"))
        if not index.isdigit():
            return self.add("error", "bad_index", say("dungeon.bad_index"))
        if index in {str(x) for x in e.get("used_indexes") or ()}:
            return self.add("error", "used_index", say("dungeon.used_index", index=index))
        old = self.dungeon_id
        copied = 0
        for path, document in self.originals.items():
            match = re.search(r"(?:^|/)dungeons/" + re.escape(old) + r"/([^/]+)$", path)
            if match is None or document.shared:
                continue
            name = re.sub(r"(?<![A-Za-z0-9_])" + re.escape(old) + r"(?![A-Za-z0-9_])", new, match.group(1))
            text = document.raw.decode("utf-8")
            if name.endswith(".dungeon.json"):
                body = text.lstrip("\ufeff")
                spans = json_spans(body)
                if "/id_index" not in spans:
                    return self.add("error", "no_index", say("dungeon.no_index"), path)
                a, b = spans["/id_index"]
                text = body[:a] + index + body[b:]
            self.new[f"dungeons/{new}/{name}"] = text
            copied += 1
        if not copied:
            return self.add("error", "nothing_to_copy", say("dungeon.no_base_files"))
        names = {"english": e.get("name_en") or new, "koreana": e.get("name_ko") or e.get("name_en") or new}
        self.new[f"localization/{new}_dungeon.string_table.xml"] = '<?xml version="1.0" encoding="UTF-8"?>\n<root>\n' + "".join(
            f'  <language id="{lang}">\n    <entry id="dungeon_name_{new}"><![CDATA[{text.replace("]]>", "")}]]></entry>\n  </language>\n'
            for lang, text in names.items()) + "</root>\n"
        self.add("warning", "new_dungeon_incomplete", say("dungeon.new_incomplete", checklist=CHECKLIST))

    # -- result
    def finish(self, title):
        for path, numbers in self.removed.items():
            lines = self.texts[path].splitlines(keepends=True)
            self.texts[path] = "".join(x for i, x in enumerate(lines, 1) if i not in numbers)
        for path, rows in self.appended.items():
            text = self.text(path)
            line = _newline(text)
            self.texts[path] = text + ("" if not text or text.endswith("\n") else line) + line.join(rows) + line
        files = []
        for path, text in self.texts.items():
            if text.encode("utf-8") == self.originals[path].raw:
                continue
            self.check_text(path, text)
            files.append(PlannedFile(path, "changed", "overwrite", text))
            shared = self.originals[path].shared
            self.add("warning" if shared else "info", "shared_file" if shared else "overwrites", (
                say("dungeon.shared_file", path=path) if shared else
                say("dungeon.whole_file", path=path)), path)
        for path, content in self.new.items():
            text = content if isinstance(content, str) else "\n".join(content) + "\n"
            if path in self.originals:
                self.add("error", "file_exists", say("dungeon.same_name", path=path), path)
            self.check_text(path, text)
            files.append(PlannedFile(path, "added", "new", text))
            if path.endswith(".string_table.xml"):
                files += self.compiled(path, text)
        if not files and not self.images and not any(f.level == "error" for f in self.findings):
            self.add("error", "no_changes", say("dungeon.no_changes"))
        if files or self.images:
            files.append(PlannedFile("project.xml", "metadata", "skeleton", _project_xml(title)))
        plan = DungeonModPlan(self.mod_id, self.dungeon_id, tuple(files), tuple(self.images.items()), tuple(self.findings))
        if not files:
            return plan
        guide = PlannedFile(CHECKLIST, "guide", "guide", _checklist(plan, title))
        return DungeonModPlan(plan.mod_id, plan.dungeon_id, plan.files + (guide,), plan.images, plan.findings)

    def compiled(self, path, text):
        """The .loc2 files the shared writer builds beside this table: listed here without content,
        and built once now so a name that cannot be compiled stops the plan, not the write."""
        try:
            made = compile_string_table(path, text.encode("utf-8"))
        except ValueError as error:
            self.add("error", "loc2_failed", say("dungeon.bad_name", error=error), path)
            return []
        return [PlannedFile(p, "added", "compiled", None) for p, _ in made]

    def check_text(self, path, text):
        body = text.lstrip("\ufeff")
        if path.endswith(".darkest"):
            _, errors = parse_darkest(body)
            old = self.originals.get(path)
            before = parse_darkest(old.raw.decode("utf-8-sig"))[1] if old else ()
            if len(errors) > len(before):      # line numbers move when rows are removed
                self.add("error", "syntax", f"{path}: {errors[-1]}", path)
        elif path.endswith(".json"):
            try:
                parse_json(body)
            except ValueError as error:
                self.add("error", "syntax", f"{path}: {error}", path)


def _project_xml(title):
    return ("<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<project>\n"
        "    <PreviewIconFile>preview_icon.png</PreviewIconFile>\n"
        f"    <Title>{escape(title)}</Title>\n    <Language>english</Language>\n"
        "    <UpdateDetails></UpdateDetails>\n    <Visibility>private</Visibility>\n"
        "    <UploadMode>dont_submit</UploadMode>\n"
        "    <VersionMajor>0</VersionMajor>\n    <VersionMinor>1</VersionMinor>\n    <TargetBuild>0</TargetBuild>\n"
        "    <Tags>\n        <Tags>gameplay</Tags>\n    </Tags>\n"
        f"    <ItemDescription>{escape(title)}</ItemDescription>\n</project>\n")


def _checklist(plan, title):
    """In Korean, then the same in English."""
    def written(tell):
        line = lambda key, **fields: tell(say("dungeon.guide_" + key, **fields))
        out = ["# " + line("title", title=title), "", line("not_read"), "", "## " + line("files"), ""]
        out += [f"- {line('replaces' if f.origin == 'overwrite' else 'new_file')}: {f.path}" for f in plan.files]
        out += [f"- {line('image')}: {p}" for p, _ in plan.images]
        if plan.findings:
            out += ["", "## " + line("notes"), ""] + [f"- {tell(f.message)}" for f in plan.findings]
        out += ["", "## " + line("install"), ""] + [f"{n}. {line(f'install_{n}')}" for n in (1, 2, 3)]
        if any(f.code == "new_dungeon_incomplete" for f in plan.findings):
            out += ["", "## " + line("missing"), ""] + [f"- {line(f'missing_{n}')}" for n in (1, 2, 3, 4)]
        return "\n".join(out) + "\n"
    return written(str) + "\n---\n\n" + written(in_english)


# ---------------------------------------------------------------- service

class DungeonModService:
    """``plan`` is read only; ``write`` runs only after the user presses the make button."""

    def __init__(self, protected=lambda: ()):
        self._protected = protected

    def plan(self, *, mod_id, dungeon_id, documents, edits, title="", known_monsters=(), known_props=()):
        builder = _Builder(mod_id, dungeon_id, documents, known_monsters, known_props)
        if not ID.fullmatch(mod_id or ""):
            builder.add("error", "bad_mod_id", say("dungeon.mod_id"))
            return DungeonModPlan(mod_id or "", dungeon_id, (), (), tuple(builder.findings))
        if len(edits) > MAX_EDITS:
            builder.add("error", "too_many_edits", say("dungeon.max_edits", max_edits=MAX_EDITS))
            return DungeonModPlan(mod_id, dungeon_id, (), (), tuple(builder.findings))
        for edit in edits:
            if edit.get("op") not in OPS:
                builder.add("error", "unknown_edit", say("dungeon.unknown_edit", get=edit.get('op')))
                continue
            getattr(builder, edit["op"])(edit)
        return builder.finish(title.strip() or mod_id)

    def write(self, output, **values):
        """Create ``output/<mod_id>``. Refuses game, source, Steam and save folders and existing folders."""
        plan = self.plan(**values)
        if not plan.ok:
            return {"plan": plan, "result": None, "refused": "plan_has_errors"}
        target = Path(output or "") / plan.mod_id
        try:
            reason = refuse_reason(target, self._protected())
            if reason is None and target.exists():
                reason = "destination_not_empty"
            if reason is not None:
                return {"plan": plan, "result": None, "refused": reason}
            images = dict(plan.images)
            result = write_files(plan, target, protected_roots=self._protected(),
                borrowed=tuple((p, p, False) for p in images), read_base=images.__getitem__)
        except WriteRefused as error:
            return {"plan": plan, "result": None, "refused": error.reason}
        except OSError:
            return {"plan": plan, "result": None, "refused": "io_error"}
        return {"plan": plan, "result": result, "refused": None}


COMMANDS = {
    "dungeon.mod.plan": {"handler": lambda service, **kw: service.plan(**kw), "access": "read"},
    "dungeon.mod.write": {"handler": lambda service, **kw: service.write(**kw), "access": "approved_write"},
}
