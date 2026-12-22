"""Curio settings: change an existing curio or make a new one, as a new mod folder.

``plan`` is pure: it takes a ``CurioSource`` (one source block with the known ids, read by
``curio.source``) and an edit, and returns the files, the changed cells and the findings.
``write`` is the approved_write step: it writes a plan without errors into a new or empty
folder outside every registered source, the app folders, Steam libraries and save folders.

What is written
- ``curios/<prefix>_curio_type_library.csv``: the library's leading rows and this one block.
  Only edited cells differ; the text, tracker and notes columns and unknown rows stay as
  they were. The "% " columns are recalculated for a group whose weights changed.
- new curio only: ``curios/<prefix>_curio_props.csv`` with one prop row.
- ``localization/<prefix>.string_table.xml`` when a name or description is given; a new curio
  also gets the base block's own English result texts under its new keys.
- ``project.xml``.

Assumptions (from the file-name patterns in the game program and the measured same-ID rule):
a prefixed library file is read next to the original, and the mod's block for the same curio
ID wins. Both still need a run in the game, so every plan says so.
"""
import csv
from dataclasses import dataclass
import io
from pathlib import Path
import re
from xml.sax.saxutils import escape

from dd_viewer.backend.localization.loc2 import compile_string_table
from dd_viewer.backend.services.modding.hero_template import WriteRefused, write as write_files
from dd_viewer.backend.services.modding.hero_template_io import protected_roots
from dd_viewer.backend.settings.workspace_export import refuse_reason
from dd_viewer.shared.models import curio as m

ID = re.compile(r"[a-z][a-z0-9_]{0,63}")
PROP_HEADER = ("Curio Prop Name", "Sprite Reference", "Curio Type", "UI String Name", "Audio Event Name")
MAX_ITEM_ROWS = 4            # most item rows seen in one base-game block
TEXT_LANGUAGES = ("english", "koreana")
_KNOWN = {"Quirk": ("quirks", m.QUIRK_WORDS), "Disease": ("diseases", m.DISEASE_WORDS), "Effect": ("effects", ()),
    "Loot": ("loot_tables", m.LOOT_WORDS)}


@dataclass(frozen=True, slots=True)
class PlanFile:
    path: str
    content: str
    origin: str = "generated"


@dataclass(frozen=True, slots=True)
class CurioPlan:
    curio_id: str
    files: tuple[PlanFile, ...]
    changes: tuple[tuple[str, str, str], ...]        # (place, before, after)
    findings: tuple[tuple[str, str, str], ...]       # (level, code, detail)

    @property
    def ok(self):
        return not any(level == "error" for level, _, _ in self.findings)

    def as_dict(self, with_content=True):
        return {"curio_id": self.curio_id, "ok": self.ok,
            "files": [{"path": f.path, **({"content": f.content} if with_content else {})} for f in self.files],
            "changes": [list(c) for c in self.changes],
            "findings": [{"level": a, "code": b, "detail": c} for a, b, c in self.findings]}


def edit_from(source):
    """The edit that changes nothing: the starting state of the form."""
    b = source.block
    entries = lambda row: [[r, w] for r, w, _ in row.outcomes]
    return {"mode": "edit", "id": source.data_id, "prefix": f"my_{source.data_id}"[:64], "title": b.title,
        "alignment": b.alignment, "tags": list(b.tags),
        "results": [{"kind": r.kind, "weight": r.weight, "outcomes": entries(r)} for r in b.results],
        "items": [{"item": r.item, "kind": r.kind, "outcomes": entries(r)} for r in b.items],
        "names": {}, "descriptions": {}, "sprite": m.cell(source.prop, 1)}


def _set(row, column, value):
    row.extend([""] * (column + 1 - len(row)))
    if row[column].strip() != value:             # keep the original spacing of untouched cells
        row[column] = value


def _set_outcomes(row, kind, entries):
    """Write up to three (result, weight) pairs; untouched rows keep every original cell."""
    entries = [(str(r).strip(), str(w).strip()) for r, w in entries]
    before = [(r, w) for r, w, _ in m.read_outcomes(row)]
    if before == entries:
        return
    weights = [w for _, w in entries]
    for i in range(m.OUTCOME_SLOTS):
        at = m.OUTCOME + 3 * i
        result, weight = entries[i] if i < len(entries) else ("", "")
        note = m.DRAWS if kind == "Loot" else m.share_text(m.share(weight, weights)) if result else ""
        for offset, value in enumerate((result, weight, note)):
            _set(row, at + offset, value)


def _apply(source, edit, add):
    """Block rows with the edit applied. ``add(level, code, detail)`` collects findings."""
    base = source.block
    rows = [list(r) + [""] * (m.COLUMNS - len(r)) for r in base.rows]
    header = next((i for i, r in enumerate(rows) if m.cell(r, m.LABEL) == "ID STRING"), None)
    items_at = next((i for i, r in enumerate(rows) if m.cell(r, m.LABEL) == "Item Interactions"), None)
    if header is None or items_at is None or len(rows) <= header + 1:
        add("error", "layout_unknown", source.data_id)
        return None
    _set(rows[0], m.LABEL, edit["title"].strip())
    _set(rows[0], m.KIND, edit["alignment"].strip())
    _set(rows[header + 1], m.LABEL, edit["id"])

    # Tags fill the two label columns below "TAGS".
    if tuple(edit["tags"]) != base.tags:
        at = next((i for i, r in enumerate(rows[:items_at]) if m.cell(r, m.LABEL) == "TAGS"), None)
        slots = [(r, c) for r in range(at + 1, items_at) for c in (m.LABEL, m.LABEL2)] if at is not None else []
        if len(edit["tags"]) > len(slots):
            add("error", "too_many_tags", str(len(slots)))
        else:
            for (r, c), value in zip(slots, [*edit["tags"], *[""] * (len(slots) - len(edit["tags"]))]):
                _set(rows[r], c, value)

    # Result kinds keep their fixed rows; a kind without a row takes the first free one.
    at = {m.cell(rows[i], m.KIND): i for i in range(items_at - 1, header, -1) if m.cell(rows[i], m.KIND)}
    wanted = {r["kind"]: r for r in edit["results"]}
    old = {r.kind: r for r in base.results}
    reweighted = {k: r.weight for k, r in old.items()} != {k: r["weight"].strip() for k, r in wanted.items()}
    weights = [r["weight"].strip() for r in edit["results"] if r["weight"].strip()]
    for kind, entry in wanted.items():
        if kind not in at:
            free = next((i for i in range(header + 1, items_at) if not m.cell(rows[i], m.KIND)), None)
            if free is None:
                add("error", "no_free_result_row", kind)
                continue
            at[kind] = free
            _set(rows[free], m.KIND, kind)
        row, weight = rows[at[kind]], entry["weight"].strip()
        _set(row, m.WEIGHT, weight)
        if reweighted:
            _set(row, m.CHANCE, m.share_text(m.share(weight, weights)) if weight else "")
        _set_outcomes(row, kind, entry["outcomes"])
    for kind in set(old) - set(wanted):
        row = rows[at[kind]]
        for column in range(m.WEIGHT, m.STRING):
            _set(row, column, "")

    # Item rows: matched by item id, so texts and trackers stay with their item.
    old_items = {r.item: r.index for r in base.items}
    keep = [i["item"] for i in edit["items"]]
    for item, index in old_items.items():
        if item not in keep:
            for column in range(m.KIND, m.COLUMNS):
                _set(rows[index], column, "")
    for entry in edit["items"]:
        index = old_items.get(entry["item"])
        if index is None:
            index = next((i for i in range(items_at + 1, len(rows)) if not any(c.strip() for c in rows[i])), None)
            if index is None:
                rows.append([""] * m.COLUMNS)
                index = len(rows) - 1
            _set(rows[index], m.KIND, entry["item"])
        _set(rows[index], m.WEIGHT, entry["kind"])
        _set_outcomes(rows[index], entry["kind"], entry["outcomes"])
    return tuple(tuple(r) for r in rows)


def _check(source, edit, add):
    # Official files hold outcomes without a weight (Crimson Court egg_cluster_1); untouched ones stay as they are.
    original = {(r.item, r.kind, result, weight) for r in (*source.block.results, *source.block.items)
        for result, weight, _ in r.outcomes}
    for r in (*edit["results"], *edit["items"]):
        place = f"{r['item']} · {r['kind']}" if "item" in r else r["kind"]
        if r["kind"] not in m.RESULT_KINDS:
            add("error", "unknown_kind", place)
        if "item" in r:
            if not r["item"].strip():
                add("error", "item_missing", place)
            elif r["item"] not in source.items:
                add("warning", "item_not_seen", r["item"])
        elif r["weight"].strip() and m.number(r["weight"]) is None:
            add("error", "bad_weight", f"{place}: {r['weight']}")
        elif not r["weight"].strip():
            add("warning", "no_weight", place)
        outcomes = r["outcomes"]
        if len(outcomes) > m.OUTCOME_SLOTS:
            add("error", "too_many_outcomes", place)
        if not outcomes and r["kind"] in ("Loot", "Quirk", "Effect", "Disease", "Summon"):
            add("error", "outcome_missing", place)
        known, words = _KNOWN.get(r["kind"], (None, ()))
        for result, weight in outcomes:
            result, weight = str(result).strip(), str(weight).strip()
            if not result:
                add("error", "outcome_missing", place)
                continue
            if m.number(weight) is None and (r.get("item"), r["kind"], result, weight) not in original:
                add("error", "bad_weight", f"{place} · {result}: {weight or '-'}")
            if known and result not in words and result not in getattr(source, known):
                # The game program has its own "Invalid quirk result" error, so quirks must be exact.
                certain = r["kind"] == "Quirk" and source.quirks and result not in source.diseases
                add("error" if certain else "warning", "result_not_found", f"{place} · {result}")
        if r["kind"] != "Loot" and outcomes and all(m.number(w) == 0 for _, w in outcomes):
            add("error", "zero_total", place)
    for name, values in (("kind", [r["kind"] for r in edit["results"]]), ("item", [r["item"] for r in edit["items"]]),
            ("tag", edit["tags"])):
        for value in sorted({v for v in values if values.count(v) > 1}):
            add("error", "duplicate_" + name, value)
    weights = [m.number(r["weight"]) for r in edit["results"] if r["weight"].strip()]
    if not edit["results"] or (weights and None not in weights and sum(weights) <= 0):
        add("error", "zero_total", "")
    if len(edit["items"]) > max(MAX_ITEM_ROWS, len(source.block.items)):
        add("warning", "many_items", str(MAX_ITEM_ROWS))
    for tag in edit["tags"]:
        if tag not in source.tags:
            add("warning", "tag_not_seen", tag)


def _changes(before, after):
    """(place, before, after) for every differing cell; derived % cells are left out."""
    columns = {m.NUMBER: "number", m.LABEL: "label", m.LABEL2: "label", m.KIND: "kind", m.WEIGHT: "weight", m.TRACKER: "tracker",
        m.STRING: "text", m.NOTES: "notes"}
    for i in range(m.OUTCOME_SLOTS):
        columns[m.OUTCOME + 3 * i], columns[m.OUTCOME + 3 * i + 1] = f"result {i + 1}", f"weight {i + 1}"
    out = []
    for index in range(max(len(before), len(after))):
        old, new = before[index] if index < len(before) else (), after[index] if index < len(after) else ()
        anchor = m.cell(new, m.KIND) or m.cell(old, m.KIND)
        for column, name in columns.items():
            a, b = m.cell(old, column), m.cell(new, column)
            if a != b:
                where = "" if column in (m.LABEL, m.LABEL2) or not anchor else f"{anchor} · "
                out.append((f"{where}{name}", a, b))
    return tuple(out)


def _csv(rows):
    text = io.StringIO(newline="")
    csv.writer(text, lineterminator="\r\n").writerows(rows)
    return text.getvalue()


def _result_texts(curio_id, rows):
    """English entries for a new curio's result texts, under the observed base-game keys."""
    block, out = m.read_block(rows), []
    for row in (*block.results, *block.items):
        if row.text:
            word = "scout" if row.kind == "Scouting" else row.kind.casefold()
            out.append((f"str_curio_{curio_id}_" + (f"{row.item}_" if row.item else "") + word, row.text))
    return tuple(dict(out).items())


def _strings(curio_id, names, descriptions, extra=()):
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<root>"]
    for language in TEXT_LANGUAGES:
        entries = [(key, table[language].strip()) for key, table in ((f"str_curio_title_{curio_id}", names),
            (f"str_curio_content_{curio_id}", descriptions)) if (table.get(language) or "").strip()]
        entries.extend(extra if language == "english" else ())
        if entries:
            lines.append(f'  <language id="{language}">')
            lines.extend(f'    <entry id="{k}"><![CDATA[{v.replace("]]>", "]] >")}]]></entry>' for k, v in entries)
            lines.append("  </language>")
    return "\n".join((*lines, "</root>", ""))


def _project_xml(title):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<project>\n    <PreviewIconFile>preview_icon.png</PreviewIconFile>\n'
        f"    <Title>{escape(title)}</Title>\n    <Language>english</Language>\n    <UpdateDetails></UpdateDetails>\n"
        "    <Visibility>private</Visibility>\n    <UploadMode>dont_submit</UploadMode>\n    <VersionMajor>0</VersionMajor>\n"
        "    <VersionMinor>1</VersionMinor>\n    <TargetBuild>0</TargetBuild>\n    <Tags></Tags>\n"
        f"    <ItemDescription>{escape(title)}</ItemDescription>\n</project>\n")


def plan(source, edit):
    """CurioSource + edit → CurioPlan. Never reads or writes a file."""
    findings = []

    def add(level, code, detail=""):
        if (level, code, detail) not in findings:
            findings.append((level, code, detail))

    edit = {**edit_from(source), **edit}
    new, curio_id, prefix = edit["mode"] == "new", edit["id"].strip(), edit["prefix"].strip()
    edit["id"] = curio_id
    if not ID.fullmatch(prefix):
        add("error", "bad_prefix", prefix)
    if new:
        if not ID.fullmatch(curio_id):
            add("error", "bad_id", curio_id)
        elif curio_id in source.curio_ids or curio_id in source.prop_ids:
            add("error", "id_exists", curio_id)
        if not edit["title"].strip():
            add("error", "title_missing")
        if not edit["sprite"].strip():
            add("error", "sprite_missing")
        elif edit["sprite"] not in source.sprites:
            add("warning", "sprite_not_seen", edit["sprite"])
    elif curio_id != source.data_id:
        add("error", "id_changed", curio_id)
    _check(source, edit, add)
    rows = _apply(source, edit, add)
    if rows is None:
        return CurioPlan(curio_id, (), (), tuple(findings))
    changes = _changes(source.block.rows, rows)
    has_text = any((v or "").strip() for table in (edit["names"], edit["descriptions"]) for v in table.values())
    files = []
    if changes:
        files.append(PlanFile(f"curios/{prefix}_curio_type_library.csv", _csv((*source.prologue, *rows))))
        add("info", "game_check")
    if new:
        audio = m.cell(source.prop, 4) or source.data_id
        files.append(PlanFile(f"curios/{prefix}_curio_props.csv",
            _csv((source.prop_header or PROP_HEADER, (curio_id, edit["sprite"].strip(), curio_id, curio_id, audio)))))
        add("info", "place_in_dungeon", curio_id)
        if not any((v or "").strip() for v in edit["names"].values()):
            add("warning", "name_missing", f"str_curio_title_{curio_id}")
    extra = _result_texts(curio_id, rows) if new else ()
    if has_text or extra:
        path, text = f"localization/{prefix}.string_table.xml", _strings(curio_id, edit["names"], edit["descriptions"], extra)
        files.append(PlanFile(path, text))
        try:                       # a text that cannot be compiled must stop the plan, not half of the write
            compile_string_table(path, text.encode("utf-8"))
            add("info", "build_loc2")
        except ValueError as error:
            add("error", "loc2_failed", str(error))
    if not files:
        add("error", "nothing_changed")
    else:
        files.append(PlanFile("project.xml", _project_xml(edit["title"].strip() or curio_id)))
    return CurioPlan(curio_id, tuple(files), changes, tuple(findings))


class CurioModService:
    """The curio mod commands. ``extra_protected``: app and program folders."""

    def __init__(self, extra_protected=()):
        self.extra_protected = tuple(extra_protected)

    def start(self, source):
        return edit_from(source)

    def plan(self, source, edit):
        return plan(source, edit)

    def write(self, source, edit, output):
        """approved_write: run only after the user presses the button. → result dict."""
        planned = plan(source, edit)
        if not planned.ok:
            return {"plan": planned, "result": None, "refused": "plan_has_errors"}
        roots = {p for root in source.protected for p in protected_roots(root)} | {Path(p) for p in self.extra_protected}
        reason = refuse_reason(output, roots)
        if reason:
            return {"plan": planned, "result": None, "refused": reason}
        try:
            return {"plan": planned, "result": write_files(planned, output, protected_roots=roots), "refused": None}
        except WriteRefused as error:
            return {"plan": planned, "result": None, "refused": error.reason}


def create(extra_protected=()):
    return CurioModService(extra_protected)


# Command names for the shared address/command layer.
COMMANDS = {
    "mod.curio.start": {"handler": lambda service, **kw: service.start(**kw), "access": "read"},
    "mod.curio.plan": {"handler": lambda service, **kw: service.plan(**kw), "access": "read"},
    "mod.curio.write": {"handler": lambda service, **kw: service.write(**kw), "access": "approved_write"},
}
