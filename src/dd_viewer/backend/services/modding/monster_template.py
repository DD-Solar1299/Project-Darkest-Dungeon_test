"""Monster Settings (requirement 1): change an existing monster or make a new one from it.

Works only on texts the read service handed over (``MonsterDraftSource``); it never opens a
game or mod file. Two kinds of package:

* ``edit``: the same monster id at the same path, so the game uses this definition instead of
  the original (id redefinition). Only the changed values differ from the source text.
* ``new``: a new id in its own folder ``monsters/<id>/<id>_<variant>/``. Nothing original is
  replaced. An optional mash file with the new id as prefix adds the monster to one dungeon.

``write`` is the approved step: a new empty folder outside every registered source, Steam
library, game and Save folder. Existing files are never overwritten.
"""
from dataclasses import dataclass
from pathlib import Path
import re
from xml.sax.saxutils import escape

from dd_viewer.backend.parser.formats import parse_darkest
from dd_viewer.backend.services.modding import hero_template as ht
from dd_viewer.backend.services.modding.hero_template import Finding, PlannedFile
from dd_viewer.backend.settings.workspace_export import refuse_reason
from dd_viewer.shared.models.monster import CORE_STATS, RESISTS, read_ranks

ADDRESS = "dd1://monster.settings"
NEW_ID = re.compile(r"[a-z][a-z0-9_]{1,31}")
MASH_SLOTS = ("hall", "room", "stall", "boss")
MAX_GROUP = 4

_NUMBER = r"-?\d+(?:\.\d+)?"
_PERCENT = re.compile(_NUMBER + "%?")
_FORMATS = {
    "hp": (re.compile(r"[1-9]\d*(?:\.\d+)?"), "0보다 큰 숫자"),
    "spd": (re.compile(_NUMBER), "숫자"),
    "dmg": (re.compile(r"\d+(?:\.\d+)? \d+(?:\.\d+)?|" + _NUMBER + "%"), "최소 최대(예: 3 6) 또는 퍼센트"),
    "move": (re.compile(r"\d \d"), "뒤로 앞으로 칸 수(예: 0 1)"),
    "number_of_turns_per_round": (re.compile(r"[0-9]"), "한 자리 숫자"),
    "size": (re.compile(r"[1-4]"), "1~4"),
    **{key: (_PERCENT, "숫자 또는 퍼센트") for key in ("def", "prot", "atk", "crit", *RESISTS)},
}
EDITABLE = {
    "stats": (*CORE_STATS, *RESISTS),
    "skill": ("atk", "dmg", "crit", "launch", "target", "move", "effect"),
    "initiative": ("number_of_turns_per_round",),
    "display": ("size",),
}


@dataclass(frozen=True, slots=True)
class Edit:
    line: str                 # stats | skill | initiative | display
    field: str
    value: str                # effect: one name per line; other fields: as it should be written
    skill: str | None = None


@dataclass(frozen=True, slots=True)
class MashEntry:
    dungeon: str
    level: str                # number in the mash file name
    slot: str
    chance: str
    monsters: tuple[str, ...]  # "" stands for the new monster


@dataclass(frozen=True, slots=True)
class MonsterPlan:
    hero_id: str              # name shared with the hero template writer: the id being made
    kind: str
    files: tuple[PlannedFile, ...]
    findings: tuple[Finding, ...]
    changes: tuple[tuple[str, str, str], ...] = ()   # (where, before, after)
    borrowed: tuple[tuple[str, str, bool], ...] = ()

    @property
    def ok(self):
        return not any(f.level == "error" for f in self.findings)

    def as_dict(self):
        return {"id": self.hero_id, "kind": self.kind, "ok": self.ok, "files": [f.as_dict() for f in self.files],
                "findings": [f.as_dict() for f in self.findings], "changes": [list(c) for c in self.changes],
                "borrowed": [b[1] for b in self.borrowed]}


def _error(code, message, path=""):
    return Finding("error", code, message, path)


def _values(node, name):
    return [f for f in node.fields if f.name == name]


def _skill_id(node):
    ids = [v.value for f in _values(node, "id") for v in f.values]
    return ids[0] if len(ids) == 1 else None


def editable_values(info_text):
    """((line, skill, field, value), …) of every value the screen can change, as written."""
    nodes, _ = parse_darkest(info_text)
    rows, seen = [], set()
    for node in nodes:
        skill = _skill_id(node) if node.name == "skill" else None
        for field in EDITABLE.get(node.name, ()):
            for found in _values(node, field):
                key = (node.name, skill, field)
                if key not in seen:
                    seen.add(key)
                    rows.append((*key, ("\n" if field == "effect" else " ").join(v.value for v in found.values)))
    return tuple(rows)


def _check_value(edit):
    value = edit.value.strip()
    where = " ".join(x for x in (edit.line, edit.skill, edit.field) if x)
    if edit.field not in EDITABLE.get(edit.line, ()):
        return _error("not_editable", f"{where}: 이 화면에서 바꾸는 값이 아니다.")
    if edit.field == "effect":
        bad = [n for n in value.splitlines() if '"' in n or not n.strip() or "//" in n]
        return _error("bad_effect", f"{where}: 효과 이름에 쓸 수 없는 글자가 있다.") if bad else None
    if edit.field in ("launch", "target"):
        return None if read_ranks(value).readable else _error("bad_value", f"{where}: 1~4 자리 번호와 앞의 ~, @ 표시만 쓴다.")
    pattern, hint = _FORMATS[edit.field]
    return None if pattern.fullmatch(value) else _error("bad_value", f"{where}: '{value}'는 쓸 수 없다. {hint}로 적는다.")


def apply_edits(info_text, edits):
    """(new text, changes, findings). Only the edited values change; everything else is kept."""
    nodes, _ = parse_darkest(info_text)
    lines = info_text.splitlines(keepends=True)
    findings, changes, splices = [], [], []
    for edit in edits:
        problem = _check_value(edit)
        if problem:
            findings.append(problem)
            continue
        where = " ".join(x for x in (edit.line, edit.skill, edit.field) if x)
        targets = [n for n in nodes if n.name == edit.line and (edit.line != "skill" or _skill_id(n) == edit.skill)]
        holding = [(n, f) for n in targets for f in _values(n, edit.field)]
        if not targets or len(holding) > 1 or (not holding and len(targets) > 1):
            findings.append(_error("ambiguous_line" if targets else "missing_line",
                f"{where}: 같은 줄이 여러 개라 어느 것을 바꿀지 정할 수 없다." if targets else f"{where}: 원본에 이 줄이 없다."))
            continue
        value = edit.value.strip()
        words = [n.strip() for n in value.splitlines()] if edit.field == "effect" else value.split()
        text = " ".join(f'"{w}"' for w in words) if edit.field == "effect" else " ".join(words)
        if holding:
            node, found = holding[0]
            before = [v.value for v in found.values]
            if before == words:
                continue
            start = found.column - 1 + len(edit.field) + 1
            end = max((v.column - 1 + len(v.raw) for v in found.values), default=start)
            splices.append((node.line, start, end, " " + text if text else ""))
            if words and before and before[0].endswith("%") != words[0].endswith("%"):
                findings.append(Finding("warning", "unit_changed", f"{where}: 원본은 '{' '.join(before)}'인데 % 표시가 달라졌다."))
        else:
            if not text:
                continue
            node, before = targets[0], []
            last = max((v.column - 1 + len(v.raw) for f in node.fields for v in f.values), default=0)
            last = max(last, max((f.column + len(f.name) for f in node.fields), default=len(node.name) + 1))
            splices.append((node.line, last, last, f" .{edit.field} {text}"))
        changes.append((where, " ".join(before) or "(없음)", " ".join(words) or "(없음)"))
    for line, start, end, text in sorted(splices, reverse=True):
        lines[line - 1] = lines[line - 1][:start] + text + lines[line - 1][end:]
    return "".join(lines), tuple(changes), tuple(findings)


def _rename_ids(text, mapping):
    """Replace whole values that equal an old id; other names that merely contain it stay."""
    nodes, _ = parse_darkest(text)
    lines = text.splitlines(keepends=True)
    tokens = [v for n in nodes for f in n.fields if f.name not in ("anim", "effect") for v in f.values if v.value in mapping]
    for token in sorted(tokens, key=lambda t: (t.line, t.column), reverse=True):
        start = token.column - 1
        raw = f'"{mapping[token.value]}"' if token.quoted else mapping[token.value]
        line = lines[token.line - 1]
        lines[token.line - 1] = line[:start] + raw + line[start + len(token.raw):]
    return "".join(lines)


def _project(title, description):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<project>\n'
            "    <PreviewIconFile>preview_icon.png</PreviewIconFile>\n"
            f"    <Title>{escape(title)}</Title>\n    <Language>english</Language>\n"
            "    <UpdateDetails></UpdateDetails>\n    <Visibility>private</Visibility>\n"
            "    <UploadMode>dont_submit</UploadMode>\n    <VersionMajor>0</VersionMajor>\n"
            "    <VersionMinor>1</VersionMinor>\n    <TargetBuild>0</TargetBuild>\n    <Tags></Tags>\n"
            f"    <ItemDescription>{escape(description)}</ItemDescription>\n</project>\n")


def _names_xml(monster_id, name):
    text = name.replace("]]>", "]] >")
    rows = "".join(f'  <language id="{lang}">\n    <entry id="str_monstername_{monster_id}"><![CDATA[{text}]]></entry>\n'
                   "  </language>\n" for lang in ("english", "koreana"))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<root>\n{rows}</root>\n'


def _check_syntax(before, after, path):
    old, new = parse_darkest(before)[1], parse_darkest(after)[1]
    return (_error("syntax", "바꾼 뒤 문법 검사에 통과하지 못했다: " + new[0], path),) if len(new) > len(old) else ()


def _mash_file(entry, new_id, variant_id, source):
    findings = []
    names = tuple(variant_id if not m else m for m in entry.monsters)
    if entry.dungeon not in source.dungeons:
        findings.append(_error("unknown_dungeon", f"등장 던전 '{entry.dungeon}'를 등록된 자료에서 찾지 못했다."))
    if not re.fullmatch(r"\d{1,2}", entry.level):
        findings.append(_error("bad_level", "등장 난이도는 원본 mash 파일 이름의 번호(예: 1, 3, 5)로 적는다."))
    if entry.slot not in MASH_SLOTS:
        findings.append(_error("bad_slot", "등장 위치는 " + ", ".join(MASH_SLOTS) + " 중에서 고른다."))
    if not re.fullmatch(r"\d+(?:\.\d+)?", entry.chance):
        findings.append(_error("bad_chance", "등장 비중은 0 이상의 숫자로 적는다."))
    if not 1 <= len(names) <= MAX_GROUP:
        findings.append(_error("bad_group", "한 묶음에는 몬스터를 1~4마리 넣는다."))
    if variant_id not in names:
        findings.append(_error("bad_group", "등장 묶음에 새 몬스터가 들어 있지 않다."))
    unknown = [n for n in names if n != variant_id and n not in source.known_ids]
    if unknown:
        findings.append(_error("unknown_monster", "등록된 자료에 없는 몬스터: " + ", ".join(unknown)))
    if findings:
        return None, findings
    path = f"dungeons/{entry.dungeon}/{new_id}.{entry.dungeon}.{entry.level}.mash.darkest"
    findings.append(Finding("warning", "mash_unverified", "이름 앞에 새 id를 붙인 추가형 mash 파일이다. "
        "공식 DLC 조건 파일에서 본 이름 형식을 따랐고, 게임에서 실제로 나오는지는 확인하지 않았다.", path))
    return PlannedFile(path, "mash", "new", f"{entry.slot}: .chance {entry.chance} .types {' '.join(names)}\n"), findings


def plan(source, *, kind, edits=(), new_id="", name="", mash=None):
    """MonsterPlan for ``source`` (MonsterDraftSource)."""
    text, changes, found = apply_edits(source.info_text, edits)
    findings = list(found)
    old_id = source.row.data_id
    if kind == "edit":
        if not changes and not findings:
            findings.append(_error("no_change", "바뀐 값이 없다. 원본과 같은 사본은 만들지 않는다."))
        findings += _check_syntax(source.info_text, text, source.info_path)
        findings.append(Finding("info", "redefines", f"'{old_id}'를 같은 id로 다시 정의한다. 같은 몬스터를 고친 다른 모드와 "
            "함께 켜면 게임의 모드 목록에서 위에 있는 모드의 값이 쓰인다.", source.info_path))
        files = (PlannedFile("project.xml", "project", "new", _project(f"Monster edit - {old_id}", f"Changes monster {old_id}")),
                 PlannedFile(source.info_path, "info", "source", text))
        return MonsterPlan(old_id, kind, files, tuple(findings), changes)
    if kind != "new":
        raise ValueError("kind is edit or new")
    if not NEW_ID.fullmatch(new_id):
        findings.append(_error("invalid_id", "새 몬스터 id는 영문 소문자로 시작하고 소문자·숫자·밑줄만 2~32자로 쓴다."))
        return MonsterPlan(new_id, kind, (), tuple(findings), changes)
    species = source.row.species or old_id
    suffix = old_id[len(species):] if old_id.startswith(species + "_") else "_A"
    variant = new_id + suffix
    known = {k.casefold() for k in source.known_ids}
    if new_id in known or variant.casefold() in known:
        findings.append(_error("used_id", f"'{new_id}'는 등록된 자료에 이미 있는 몬스터 id다."))
    mapping = {old_id: variant, species: new_id}
    text = _rename_ids(text, mapping)
    folder = f"monsters/{new_id}/{variant}"
    info_path = f"{folder}/{variant}.info.darkest"
    findings += _check_syntax(source.info_text, text, info_path)
    files = [PlannedFile("project.xml", "project", "new", _project(f"New monster - {new_id}", f"Adds monster {variant}")),
             PlannedFile(info_path, "info", "source", text)]
    if source.art_text:
        art_path = f"{folder}/{variant}.art.darkest"
        art = _rename_ids(source.art_text, mapping)
        findings += _check_syntax(source.art_text, art, art_path)
        files.append(PlannedFile(art_path, "art", "source", art))
    else:
        findings.append(Finding("warning", "no_art", "원본에서 art.darkest를 찾지 못했다. 직접 준비해야 한다."))
    files.append(PlannedFile(f"localization/{new_id}.string_table.xml", "loc", "new", _names_xml(variant, name.strip() or variant)))
    findings.append(Finding("info", "loc_build", "이름은 string_table.xml로 만든다. 게임이 읽는 .loc2는 게임 폴더의 localization.exe로 빌드한다."))
    if mash is not None:
        planned, more = _mash_file(mash, new_id, variant, source)
        findings += more
        if planned:
            files.append(planned)
    else:
        findings.append(Finding("info", "no_mash", "등장 던전을 정하지 않아 던전에 나오지 않는다."))
    borrowed = []
    base = source.info_path.rsplit("/", 2)[0] + "/"
    for resource in source.resources:
        inner = resource.path[len(base):] if resource.path.startswith(base) else resource.path.rsplit("/", 1)[-1]
        renamed = ht._rename(inner, species, new_id)
        borrowed.append((resource.path, f"monsters/{new_id}/{renamed}", resource.path.casefold().endswith(".atlas")))
    if borrowed:
        findings.append(Finding("warning", "borrowed_art", "원본 그림을 이름만 바꿔 복사한다. 내 컴퓨터에서 시험할 때만 쓰고 배포하지 않는다."))
    else:
        if source.resource_note:
            findings.append(Finding("warning", "art_" + source.resource_note, "원본 그림이 너무 크거나 읽을 수 없어 복사하지 못한다."))
        files.append(PlannedFile(f"{folder}/", "resource", "resource"))
        findings.append(Finding("warning", "needs_art", "그림(Spine skel·atlas·png)은 만들지 않는다. 직접 넣어야 게임에 보인다."))
    findings.append(Finding("info", "not_game_tested", "만든 파일은 형식 검사만 했다. 게임에서 확인해야 한다."))
    return MonsterPlan(new_id, kind, tuple(files), tuple(findings), changes, tuple(borrowed))


class MonsterTemplateService:
    """Monster Settings commands. ``write`` runs only after the user presses the button."""

    def __init__(self, extra_protected=()):
        self.extra_protected = tuple(extra_protected)

    editable = staticmethod(editable_values)
    plan = staticmethod(plan)

    def refuse(self, source, folder):
        return refuse_reason(folder, (*self.extra_protected, *source.source_roots))

    def write(self, source, monster_plan, folder):
        """{"refused": reason} or {"result": written paths}."""
        reason = self.refuse(source, folder)
        if reason:
            return {"refused": reason}
        data = {r.path: r.data for r in source.resources}
        try:
            result = ht.write(monster_plan, Path(folder), protected_roots=(*self.extra_protected, *source.source_roots),
                borrowed=monster_plan.borrowed, read_base=data.__getitem__, base_id=source.row.species or source.row.data_id)
        except ht.WriteRefused as error:
            return {"refused": error.reason}
        return {"result": result}


COMMANDS = {
    "mod.monster_template.plan": {"access": "read"},
    "mod.monster_template.write": {"access": "approved_write"},
}
