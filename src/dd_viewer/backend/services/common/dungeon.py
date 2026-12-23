"""Dungeon read service (SDD-V2-DUN-001): one read for viewer, build, codex, skin and settings.

Reads the committed index inventory and, on demand, the dungeon and quest files of the allowed
sources (bounded, fingerprint-checked reads). Nothing is written.

Rules kept here:
- a file belongs to the dungeon whose folder holds it (``dungeons/<id>/``); file name prefixes
  such as ``cc.`` are layers, not dungeon ids; ``dungeons/_shared/`` rows are listed as shared;
- weights, conditions and rewards are shown as written; no spawn odds or effective values;
- when several sources define the same thing every row names its source, no winner is chosen;
- a monster/prop name that resolves to nothing is reported, never guessed.
"""
import re
from collections import Counter
from dd_viewer.backend.parser.formats import parse_entry
from dd_viewer.backend.resources.hero_images import exact_png
from dd_viewer.backend.services.common.catalog import CatalogService, failure
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.catalog import CATEGORY_BY_ID, CatalogLink, CatalogSection, record_address, search_address
from dd_viewer.shared.models.dungeon import (VIEWS, IMAGE_SCOPE, ENCOUNTER_KINDS, PROP_POOLS, CURIO_POOLS,
    DungeonChoice, DungeonRow, DungeonTable, DungeonDocument, DungeonImage, DungeonPage, DungeonImageResult, dungeon_address)
from dd_viewer.shared.models.hero_images import HeroImage, MAX_IMAGE_BYTES, MAX_PAGE_BYTES
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.parsed import JsonObject, ParseStatus
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {
    "dungeon.viewer": {"access": "read", "summary": "Dungeon plan: places, spawn rows, quests, images"},
    "dungeon.build": {"access": "read", "summary": "Encounter groups, props, quests and reference check"},
    "dungeon.codex": {"access": "read", "summary": "Monsters, curios, bosses and quests of one dungeon"},
    "dungeon.skin": {"access": "read", "summary": "Dungeon images, compared with the original game"},
    "dungeon.settings": {"access": "read", "summary": "Editable values and source texts for a dungeon mod"},
    IMAGE_SCOPE: {"access": "read", "summary": "One exact dungeon image"},
}

MAX_PARSED = 512
SHARED_FOLDER = "_shared"
_FOLDER = re.compile(r"(?:^|/)dungeons/([^/]+)/(.+)$", re.IGNORECASE)
_QUEST_SUFFIXES = ("quest.plot_quests.json", "quest.generation.json", "quest.types.json", "quest_type_event_guarantees.json")
_MASH = (".mash.darkest", ".wavemash.darkest")
_MODE = re.compile(r"(?:^|/)modes/([^/]+)/")
_GROUP = re.compile(r"[.\d]*\.png$", re.IGNORECASE)


def _get(value, key, default=None):
    if isinstance(value, JsonObject):
        return next((v for k, v in value.pairs if k == key), default)
    return default


def _items(value):
    return value if isinstance(value, (list, tuple)) else ()


def _text(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, JsonObject):
        return ", ".join(f"{k}: {_text(v)}" for k, v in value.pairs)
    if isinstance(value, (list, tuple)):
        return ", ".join(_text(v) for v in value)
    return "" if value is None else str(value)


def folder_of(path):
    """(dungeon folder, rest) for a path below dungeons/, else None."""
    match = _FOLDER.search(path)
    return (match.group(1), match.group(2)) if match else None


def mash_label(path):
    """(difficulty, condition label) read from the file name around the folder id.

    crypts.3.mash → ("3", ""); cc.warrens.conditional.5.mash → ("5", "cc conditional").
    """
    folder, rest = folder_of(path)
    name = rest.rsplit("/", 1)[-1].casefold()
    wave = name.endswith(".wavemash.darkest")
    parts = name[:-len(".wavemash.darkest" if wave else ".mash.darkest")].split(".")
    numbers = [p for p in parts if p.isdigit()]
    words = [p for p in parts if p and not p.isdigit() and p != folder.casefold()] + (["wave"] if wave else [])
    if "/" in rest:
        words.insert(0, rest.rsplit("/", 1)[0])
    return (numbers[-1] if numbers else ""), " ".join(words)


class _Context:
    """Per-request lookups: names and exact links, each resolved once."""

    def __init__(self, service, allowed, language):
        self.service, self.allowed, self.language = service, allowed, language
        self.catalog, self.store = service._catalog, service._store
        self._index = {}
        self._species = None
        self._names = {}
        self._props = None

    def _refs(self, category_id):
        if category_id not in self._index:
            out = {}
            for r in self.catalog._refs(CATEGORY_BY_ID[category_id], self.allowed):
                out.setdefault(r.data_id, []).append(r)
            self._index[category_id] = out
        return self._index[category_id]

    def prepare(self, category_id, ids):
        refs = [r for i in set(ids) for r in self._refs(category_id).get(i, ())[:1]]
        for (_, data_id), (name, _) in self.catalog._names(CATEGORY_BY_ID[category_id], refs, self.language, self.allowed).items():
            self._names[(category_id, data_id)] = name

    def name(self, category_id, data_id):
        key = (category_id, data_id)
        if key not in self._names:
            self.prepare(category_id, (data_id,))
            self._names.setdefault(key, data_id)
        return self._names[key]

    def label(self, category_id, data_id):
        name = self.name(category_id, data_id)
        return name if name == data_id else f"{name} ({data_id})"

    def link(self, category_id, data_id, source_id=None):
        refs = self._refs(category_id).get(data_id)
        if not refs:
            return None
        ref = next((r for r in refs if r.source_id == source_id), refs[0])
        return CatalogLink(self.name(category_id, data_id), record_address(category_id, data_id, ref.source_id), category_id, data_id)

    @property
    def species(self):
        if self._species is None:
            found = set()
            for refs in self._refs("monster").values():
                for r in refs:
                    snap = self.store.get(r)
                    if snap is not None and snap.parsed_data.get("species"):
                        found.add(snap.parsed_data["species"])
            self._species = found
        return self._species

    def monster(self, type_id, source_id=None):
        """Exact variant link, or a search link when the row names a species; None = not found."""
        link = self.link("monster", type_id, source_id)
        if link is None and type_id in self.species:
            link = CatalogLink(type_id, search_address("monster", type_id), "monster", None)
        return link

    @property
    def props(self):
        if self._props is None:
            self._props = self.catalog._curio_props(self.allowed)
        return self._props

    def prop(self, name, source_id=None):
        return self.link("curio", self.props.get(name, name), source_id)

    def prop_label(self, name):
        curio = self.props.get(name, name)
        text = self.name("curio", curio)
        return name if text == curio else f"{text} ({name})"


class DungeonService:
    def __init__(self, store):
        self._store = store
        self._catalog = CatalogService(store)
        self._entries = {}        # source_id -> (revision, dungeon/quest entries)
        self._parsed = {}         # fingerprint+path -> ParseResult

    # -- committed files ------------------------------------------------
    def _inventory(self, source_id):
        revision = self._store.revision
        cached = self._entries.get(source_id)
        if cached is None or cached[0] != revision:
            entries = tuple(e for e in self._store.list_inventory(source_id)
                if folder_of(e.ref.path) or e.ref.path.casefold().endswith(_QUEST_SUFFIXES))
            self._entries[source_id] = cached = (revision, entries)
        return cached[1]

    def _parse(self, scope, entry, problems):
        key = (entry.ref.source_id, entry.ref.path, entry.ref.fingerprint)
        result = self._parsed.get(key)
        if result is None:
            if len(self._parsed) >= MAX_PARSED:
                self._parsed.clear()
            result = self._parsed[key] = parse_entry(scope, entry)
        if result.status is not ParseStatus.OK:
            problems.append(entry.ref.path + ": " + "; ".join(result.diagnostics[:3]))
        return result

    def _choices(self, scopes, allowed, language):
        counts, refs = Counter(), {}
        for scope in scopes:
            for e in self._inventory(scope.ref.source_id):
                found = folder_of(e.ref.path)
                if found and found[0] != SHARED_FOLDER and not found[0].startswith("."):
                    counts[(found[0], scope.ref.source_id)] += 1
        defined = {(r.data_id, r.source_id): r for r in self._catalog._refs(CATEGORY_BY_ID["dungeon"], allowed)}
        category = CATEGORY_BY_ID["dungeon"]
        names = {}
        for (dungeon_id, sid), _ in counts.items():
            if dungeon_id not in names:
                names[dungeon_id] = self._catalog._one_text(sid, language, category.name_for(dungeon_id), allowed)
        for (dungeon_id, sid) in counts:
            ref = defined.get((dungeon_id, sid))
            refs[(dungeon_id, sid)] = self._catalog._source_label(ref) if ref else None
        labels = {s.ref.source_id: s.ref.source_type.value for s in scopes}
        base = {s.ref.source_id for s in scopes if s.ref.source_type is SourceType.BASE_GAME}
        out = [DungeonChoice(d, names[d] or d, sid, refs[(d, sid)] or labels[sid], n) for (d, sid), n in counts.items()]
        out.sort(key=lambda c: (c.dungeon_id == "town", c.source_id not in base, c.name.casefold(), c.dungeon_id, str(c.source_id)))
        return tuple(out), names

    # -- read -----------------------------------------------------------
    def read(self, query, *, allowed_sources, scopes, cancelled=lambda: False):
        view = query.scope.partition(".")[2]
        if query.scope == IMAGE_SCOPE:
            return self._image(query, scopes)
        if view not in VIEWS:
            return failure(ErrorCode.INVALID_INPUT, "alpha.dungeon.unknown_view")
        revision = self._store.revision
        allowed = tuple(allowed_sources)
        choices, names = self._choices(scopes, allowed, query.language)
        wanted, source = query.filters.get("id"), query.filters.get("source")
        if wanted is not None and not isinstance(wanted, str) or source is not None and not isinstance(source, str):
            return failure(ErrorCode.INVALID_INPUT, "alpha.dungeon.not_found")
        found = [c for c in choices if (wanted is None or c.dungeon_id == wanted) and (source is None or str(c.source_id) == source)]
        if not found:
            if wanted is None and source is None:
                return Result(ResultStatus.OK, DungeonPage(view, revision, choices), verification=Verification.UNVERIFIED)
            return failure(ErrorCode.NOT_FOUND, "alpha.dungeon.not_found")
        choice = found[0]
        ctx = _Context(self, allowed, query.language)
        page = self._page(view, choice, choices, names, scopes, ctx, revision, cancelled)
        if page is None:
            return Result(ResultStatus.CANCELLED)
        if self._store.revision != revision:
            return failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        return Result(ResultStatus.OK, page, verification=Verification.UNVERIFIED)

    def _page(self, view, choice, choices, names, scopes, ctx, revision, cancelled):
        did, sid = choice.dungeon_id, choice.source_id
        by_id = {s.ref.source_id: s for s in scopes}
        scope = by_id[sid]
        is_base = scope.ref.source_type is SourceType.BASE_GAME
        base = None if is_base else next((s for s in scopes if s.ref.source_type is SourceType.BASE_GAME), None)
        entries = [e for e in self._inventory(sid) if (folder_of(e.ref.path) or ("",))[0] == did]
        labels = {c.source_id: c.source_label for c in choices}
        for s in scopes:
            labels.setdefault(s.ref.source_id, s.ref.source_type.value)
        problems, tables, images, documents = [], [], (), []
        known_monsters = known_props = ()
        if view in ("viewer", "build", "codex", "settings"):
            mash = self._mash_rows(entries, scope, ctx, problems)
            shared = self._mash_rows([e for e in self._inventory(sid) if (folder_of(e.ref.path) or ("",))[0] == SHARED_FOLDER],
                scope, ctx, problems)
            if cancelled():
                return None
            props = self._prop_rows(entries, scope, ctx, problems)
            quests = self._quests(did, scopes, sid, labels, ctx, problems)
            encounter_columns = ("kind", "difficulty", "condition", "weight", "monsters", "name", "extra")
            basic = self._basic(entries, scope, problems)
            if view != "codex":
                tables += [basic, DungeonTable("encounters", encounter_columns, mash, "as_written"),
                    DungeonTable("props", ("pool", "weight", "prop"), props, "as_written")]
            if view in ("build", "settings") and shared:
                tables.append(DungeonTable("shared_encounters", encounter_columns, shared, "shared_rows"))
            if view == "build":
                tables.append(self._weights(mash))
                tables.append(self._unresolved(mash, props, ctx, sid))
                if base is not None:
                    tables.append(self._compare(did, entries, scope, base, problems))
            if view == "codex":
                tables += [basic, self._monsters(mash, ctx), self._curios(props, ctx, sid), self._bosses(mash, quests, ctx)]
            tables += [t for t in quests if t.rows]
            if view == "settings":
                documents = self._documents(entries, scope, quests, by_id, problems)
                tables.append(self._values(did, documents))
                ctx.prepare("monster", ctx._refs("monster"))
                ctx.prepare("curio", ctx._refs("curio"))
                known_monsters = tuple((m, ctx.label("monster", m)) for m in sorted(set(ctx._refs("monster")) | ctx.species))
                known_props = tuple((p, ctx.prop_label(p)) for p in
                    sorted(set(ctx.props) | set(ctx._refs("curio")) | self._written_props(scopes, problems)))
        if view in ("viewer", "skin", "settings"):
            images = self._images(entries, scope, base, scopes, labels, load=view != "settings", limit=6 if view == "viewer" else None)
        others = tuple(CatalogLink(c.source_label, dungeon_address(view, did, c.source_id), "dungeon", did)
            for c in choices if c.dungeon_id == did and c.source_id != sid)
        if cancelled():
            return None
        status = "OK" if names.get(did) else "MISSING"
        return DungeonPage(view, revision, choices, did, choice.name, status, sid, choice.source_label, is_base, tuple(tables),
            images, tuple(documents), others, tuple(e.ref.path for e in entries), tuple(dict.fromkeys(problems)),
            known_monsters, known_props, self._used_indexes(scopes, problems) if view == "settings" else (),
            tuple(str(s.root) for s in scopes) if view == "settings" else ())

    # -- rows -----------------------------------------------------------
    def _basic(self, entries, scope, problems):
        rows = []
        for e in entries:
            if e.ref.path.casefold().endswith(".dungeon.json"):
                result = self._parse(scope, e, problems)
                if isinstance(result.structured, JsonObject):
                    rows += [DungeonRow((k, _text(v)), path=e.ref.path, key="/" + k) for k, v in result.structured.pairs]
        return DungeonTable("basic", ("field", "value"), tuple(rows))

    def _mash_rows(self, entries, scope, ctx, problems):
        parsed = []
        for e in entries:
            if e.ref.path.casefold().endswith(_MASH):
                parsed.append((e, self._parse(scope, e, problems)))
        ctx.prepare("monster", [t.value for _, r in parsed for n in r.nodes for f in n.fields if f.name == "types" for t in f.values])
        rows = []
        for e, result in parsed:
            difficulty, condition = mash_label(e.ref.path)
            for node in result.nodes:
                fields = {}
                for f in node.fields:
                    fields.setdefault(f.name, []).extend(t.value for t in f.values)
                types = [t for t in fields.pop("types", ()) if t.strip()]
                links = tuple(x for x in (ctx.monster(t, scope.ref.source_id) for t in dict.fromkeys(types)) if x)
                extra = " · ".join(f"{k} {' '.join(v)}" for k, v in fields.items() if k not in ("chance", "name"))
                rows.append(DungeonRow((node.name, difficulty, condition, " ".join(fields.get("chance", ())),
                    " + ".join(ctx.name("monster", t) for t in types), " ".join(fields.get("name", ())), extra), links,
                    e.ref.path, node.line, " ".join(types)))
        order = {k: i for i, k in enumerate(ENCOUNTER_KINDS)}
        rows.sort(key=lambda r: (r.cells[2] != "", r.cells[1].zfill(3), order.get(r.cells[0], 9), r.path, r.line))
        return tuple(rows)

    def _prop_rows(self, entries, scope, ctx, problems):
        rows = []
        for e in entries:
            if not e.ref.path.casefold().endswith(".props.darkest"):
                continue
            result = self._parse(scope, e, problems)
            names = [(n, [t.value for f in n.fields if f.name == "types" for t in f.values]) for n in result.nodes]
            ctx.prepare("curio", [ctx.props.get(t, t) for _, types in names for t in types])
            for node, types in names:
                chance = " ".join(t.value for f in node.fields if f.name == "chance" for t in f.values)
                links = tuple(x for x in (ctx.prop(t, scope.ref.source_id) for t in types) if x) if node.name in CURIO_POOLS else ()
                rows.append(DungeonRow((node.name, chance, " + ".join(ctx.prop_label(t) if node.name in CURIO_POOLS else t
                    for t in types)), links, e.ref.path, node.line, " ".join(types)))
        order = {k: i for i, k in enumerate(PROP_POOLS)}
        rows.sort(key=lambda r: (order.get(r.cells[0], 9), r.path, r.line))
        return tuple(rows)

    @staticmethod
    def _weights(rows):
        """Rows and written weight sum per file and kind (a sum of what is written, not odds)."""
        out = {}
        for r in rows:
            key = (r.cells[1], r.cells[2], r.cells[0], r.path)
            count, total = out.get(key, (0, 0.0))
            try:
                total += float(r.cells[3])
            except ValueError:
                pass
            out[key] = (count + 1, total)
        return DungeonTable("weights", ("difficulty", "condition", "kind", "count", "weight_sum"), tuple(
            DungeonRow((k[0], k[1], k[2], str(c), f"{t:g}"), path=k[3]) for k, (c, t) in out.items()), "weights_note")

    @staticmethod
    def _unresolved(mash, props, ctx, sid):
        rows = []
        for r in mash:
            for t in dict.fromkeys(r.key.split()):
                if ctx.monster(t, sid) is None:
                    rows.append(DungeonRow(("monster", t, f"{r.path}:{r.line}"), path=r.path, line=r.line))
        for r in props:
            if r.cells[0] in CURIO_POOLS:
                rows += [DungeonRow(("curio", t, f"{r.path}:{r.line}"), path=r.path, line=r.line)
                    for t in r.key.split() if ctx.prop(t, sid) is None]
        return DungeonTable("unresolved", ("target", "id", "place"), tuple(rows), "unresolved_note" if rows else "unresolved_none")

    def _compare(self, did, entries, scope, base, problems):
        """Rows added or removed against the original file at the same path; files only here are new."""
        originals = {e.ref.path: e for e in self._inventory(base.ref.source_id)}
        rows = []

        def lines(result):
            return Counter(n.name + ": " + " ".join("." + f.name + " " + " ".join(t.raw for t in f.values) for f in n.fields)
                for n in result.nodes)

        for e in entries:
            if not e.ref.path.casefold().endswith(_MASH + (".props.darkest",)):
                continue
            old = originals.get(e.ref.path)
            if old is None:
                rows.append(DungeonRow(("new_file", e.ref.path, ""), path=e.ref.path))
                continue
            if old.ref.fingerprint == e.ref.fingerprint:
                continue
            a, b = lines(self._parse(base, old, problems)), lines(self._parse(scope, e, problems))
            rows += [DungeonRow(("removed", e.ref.path, x), path=e.ref.path) for x in (a - b).elements()]
            rows += [DungeonRow(("added", e.ref.path, x), path=e.ref.path) for x in (b - a).elements()]
        return DungeonTable("compare", ("change", "file", "row"), tuple(rows), "compare_note" if rows else "compare_none")

    @staticmethod
    def _monsters(mash, ctx):
        found = {}
        for r in mash:
            for t in dict.fromkeys(r.key.split()):
                levels, places = found.setdefault(t, (set(), {}))
                levels.add(r.cells[1])
                places[r.cells[0]] = None
        rows = []
        for t, (levels, places) in found.items():
            link = ctx.monster(t)
            rows.append(DungeonRow((ctx.name("monster", t), t, ", ".join(sorted(x for x in levels if x)),
                ", ".join(sorted(places, key=lambda p: ENCOUNTER_KINDS.index(p) if p in ENCOUNTER_KINDS else 9))),
                (link,) if link else ()))
        rows.sort(key=lambda r: (r.cells[0].casefold(), r.cells[1]))
        return DungeonTable("monsters", ("name", "id", "difficulty", "kind"), tuple(rows))

    @staticmethod
    def _curios(props, ctx, sid):
        found = {}
        for r in props:
            if r.cells[0] in CURIO_POOLS:
                for t in r.key.split():
                    found.setdefault(t, {})[r.cells[0]] = r.cells[1]
        rows = []
        for t, pools in found.items():
            curio, link = ctx.props.get(t, t), ctx.prop(t, sid)
            rows.append(DungeonRow((ctx.name("curio", curio), t, ", ".join(pools)), (link,) if link else ()))
        rows.sort(key=lambda r: r.cells[0].casefold())
        return DungeonTable("curios", ("name", "id", "pool"), tuple(rows))

    @staticmethod
    def _bosses(mash, quests, ctx):
        """Monsters named by a boss row or by a kill goal of this dungeon's quests."""
        found = {}
        for r in mash:
            if r.cells[0] == "boss":
                for t in dict.fromkeys(r.key.split()):
                    found.setdefault(t, set()).add("boss " + r.cells[1])
        goals = next((t for t in quests if t.table_id == "goals"), None)
        for r in goals.rows if goals else ():
            for link in r.links:
                if link.category_id == "monster" and link.data_id:
                    found.setdefault(link.data_id, set()).add(r.cells[0])
        rows = []
        for t, where in found.items():
            link = ctx.monster(t)
            rows.append(DungeonRow((ctx.name("monster", t), t, ", ".join(sorted(where))), (link,) if link else ()))
        rows.sort(key=lambda r: r.cells[0].casefold())
        return DungeonTable("bosses", ("name", "id", "place"), tuple(rows))

    # -- quests ---------------------------------------------------------
    def _quests(self, did, scopes, sid, labels, ctx, problems):
        plot, generated, goal_rows, unlock = [], [], [], []
        goals, used, goal_lists = {}, {}, []
        ordered = sorted(scopes, key=lambda s: s.ref.source_id != sid)
        for scope in ordered:
            for e in self._inventory(scope.ref.source_id):
                path = e.ref.path
                if not path.casefold().endswith(_QUEST_SUFFIXES):
                    continue
                mode = _MODE.search(path)
                label = labels[scope.ref.source_id] + (f" · {mode.group(1)}" if mode else "")
                data = self._parse(scope, e, problems).structured
                lower = path.casefold()
                if lower.endswith("quest.plot_quests.json"):
                    for i, item in enumerate(_items(_get(data, "plot_quests"))):
                        quest = _get(item, "quest")
                        if _get(quest, "dungeon") != did:
                            continue
                        qid, pointer = _text(_get(item, "id")), f"/plot_quests/{i}"
                        ids = [_text(g) for g in _items(_get(quest, "goal_ids"))]
                        for g in ids:
                            used.setdefault(g, []).append(qid)
                        plot.append(DungeonRow((qid, _text(_get(quest, "type")), _text(_get(quest, "difficulty")),
                            _text(_get(quest, "length")), ", ".join(ids), self._reward(item, quest),
                            _text(_get(quest, "map_name")), label), path=path, key=pointer))
                        need = _text(_get(item, "plot_quest_dependency"))
                        if need or _get(item, "dungeon_level") is not None:
                            unlock.append(DungeonRow((qid, need, _text(_get(item, "dungeon_level")), label), path=path, key=pointer))
                elif lower.endswith("quest.generation.json"):
                    generated += self._generation(did, _get(data, "generation"), path, label, unlock)
                elif lower.endswith("quest.types.json"):
                    for i, g in enumerate(_items(_get(data, "goals"))):
                        goals.setdefault(_text(_get(g, "id")), (g, path, f"/goals/{i}", label, scope.ref.source_id))
                    for i, t in enumerate(_items(_get(data, "types"))):
                        for j, entry in enumerate(_items(_get(t, "goal_lists"))):
                            if _get(entry, "dungeon") in (did, "all"):
                                for group in _items(_get(entry, "goals")):
                                    goal_lists.append((_text(_get(t, "id")), [_text(x) for x in _items(group)]))
                else:
                    for i, item in enumerate(_items(_get(data, "quest_type_event_guarantees"))):
                        if _get(item, "dungeon_type") == did:
                            unlock.append(DungeonRow((_text(_get(item, "quest_type")), "event " + _text(_get(item, "event_id")), "", label),
                                path=path, key=f"/quest_type_event_guarantees/{i}"))
        types = {r.cells[1] for r in generated}
        for kind, ids in goal_lists:
            if kind in types:
                for g in ids:
                    used.setdefault(g, []).append(kind)
        for gid, by in used.items():
            found = goals.get(gid)
            if found is None:
                goal_rows.append(DungeonRow((", ".join(dict.fromkeys(by)), gid, "?", "", "")))
                continue
            goal, path, pointer, label, source_id = found
            data = _get(goal, "data")
            links = [ctx.monster(_text(m), source_id) for m in _items(_get(data, "monster_class_ids"))]
            if isinstance(_get(data, "curio_name"), str):
                links.append(ctx.prop(_get(data, "curio_name"), source_id))
            goal_rows.append(DungeonRow((", ".join(dict.fromkeys(by)), gid, _text(_get(goal, "type")), _text(data), label),
                tuple(x for x in links if x), path, 0, pointer))
        return (DungeonTable("plot_quests", ("quest", "quest_type", "difficulty", "length", "goals", "reward", "map", "source"), tuple(plot)),
            DungeonTable("generated_quests", ("dungeon_level", "quest_type", "weight", "length", "source"), tuple(generated), "generated_note"),
            DungeonTable("goals", ("used_by", "id", "goal_type", "detail", "source"), tuple(goal_rows), "shared_rows"),
            DungeonTable("unlock", ("quest", "needs", "dungeon_level", "source"), tuple(unlock)))

    @staticmethod
    def _reward(item, quest):
        reward = _get(quest, "completion_reward")
        parts = [f"XP {_text(_get(reward, 'resolve_xp'))}"] if _get(reward, "resolve_xp") is not None else []
        items = _get(_get(reward, "items_definition"), "items")
        for _, x in items.pairs if isinstance(items, JsonObject) else ():
            name = _text(_get(x, "id")) or _text(_get(x, "type"))
            parts.append(f"{name} ×{_text(_get(x, 'amount'))}")
        for t in _items(_get(item, "additional_trinket_completion_rewards")):
            parts.append(f"trinket {_text(_get(t, 'rarity'))} ×{_text(_get(t, 'amount'))}")
        return ", ".join(parts)

    @staticmethod
    def _generation(did, generation, path, label, unlock):
        rows = []
        for i, d in enumerate(_items(_get(_get(generation, "dungeon"), "generated_dungeons"))):
            if _get(d, "id") == did:
                need = " · ".join(f"{k} {_text(v)}" for k, v in d.pairs if k != "id")
                unlock.append(DungeonRow(("generated", need, "", label), path=path, key=f"/generation/dungeon/generated_dungeons/{i}"))
        tables = _items(_get(_get(generation, "type"), "available_quests_table"))
        for i, table in enumerate(tables):
            if _get(table, "dungeon") != did:
                continue
            for level, cells in enumerate(_items(_get(table, "generated_quest_table"))):
                for j, cell in enumerate(_items(cells)):
                    rows.append(DungeonRow((str(level), _text(_get(cell, "type")), _text(_get(cell, "chance")),
                        _text(_get(cell, "length")), label), path=path,
                        key=f"/generation/type/available_quests_table/{i}/generated_quest_table/{level}/{j}"))
        return rows

    # -- settings -------------------------------------------------------
    def _written_props(self, scopes, problems):
        """Prop ids written in any allowed dungeon (traps, obstacles and doors have no curio record)."""
        return {t.value for s in scopes for e in self._inventory(s.ref.source_id) if e.ref.path.casefold().endswith(".props.darkest")
            for n in self._parse(s, e, problems).nodes for f in n.fields if f.name == "types" for t in f.values}

    def _used_indexes(self, scopes, problems):
        return tuple(sorted({_text(_get(self._parse(s, e, problems).structured, "id_index")) for s in scopes
            for e in self._inventory(s.ref.source_id) if e.ref.path.casefold().endswith(".dungeon.json")} - {""}))

    def _documents(self, entries, scope, quests, by_id, problems):
        out = []
        for e in entries:
            if e.ref.path.casefold().endswith(_MASH + (".props.darkest", ".dungeon.json")):
                raw = self._parse(scope, e, problems).raw
                if raw:
                    out.append(DungeonDocument(e.ref.path, raw))
        wanted = {r.path for t in quests for r in t.rows}
        for e in self._inventory(scope.ref.source_id):
            shared = (folder_of(e.ref.path) or ("",))[0] == SHARED_FOLDER and e.ref.path.casefold().endswith(_MASH)
            if e.ref.path in wanted or shared:
                raw = self._parse(scope, e, problems).raw
                if raw:
                    out.append(DungeonDocument(e.ref.path, raw, True))
        return tuple(out)

    def _values(self, did, documents):
        """Every scalar of dungeon.json and of this dungeon's quest records, with its JSON pointer."""
        from dd_viewer.backend.services.modding.dungeon_mod import json_values, load_json
        rows = []
        for doc in documents:
            if not doc.path.casefold().endswith(".json"):
                continue
            data = load_json(doc.raw)
            roots = [""] if not doc.shared else []
            if doc.shared:
                for i, q in enumerate(_items(_get(data, "plot_quests"))):
                    if _get(_get(q, "quest"), "dungeon") == did:
                        roots.append(f"/plot_quests/{i}")
                generation = _get(data, "generation")
                roots += [f"/generation/dungeon/generated_dungeons/{i}" for i, d in
                    enumerate(_items(_get(_get(generation, "dungeon"), "generated_dungeons"))) if _get(d, "id") == did]
                roots += [f"/generation/type/available_quests_table/{i}" for i, d in
                    enumerate(_items(_get(_get(generation, "type"), "available_quests_table"))) if _get(d, "dungeon") == did]
            for pointer, value in json_values(data):
                root = next((r for r in roots if r == "" or pointer.startswith(r + "/")), None)
                if root is None:
                    continue
                owner = ""
                if root.startswith("/plot_quests/"):
                    owner = _text(_get(_items(_get(data, "plot_quests"))[int(root.rsplit("/", 1)[1])], "id"))
                rows.append(DungeonRow((owner or doc.path.rsplit("/", 1)[-1], pointer[len(root):].lstrip("/").replace("/", " › "),
                    _text(value)), path=doc.path, key=pointer))
        return DungeonTable("values", ("record", "field", "value"), tuple(rows), "values_note")

    # -- images ---------------------------------------------------------
    def _images(self, entries, scope, base, scopes, labels, *, load, limit=None):
        budget = [MAX_PAGE_BYTES]
        base_entries = {e.ref.path: e for e in self._inventory(base.ref.source_id)} if base else {}
        others = {}
        for s in scopes:
            if s.ref.source_id != scope.ref.source_id and s is not base:
                for e in self._inventory(s.ref.source_id):
                    others.setdefault(e.ref.path, []).append(labels[s.ref.source_id])
        out = []
        if limit is not None:           # the viewer shows a few: colour tables are not pictures of the place
            entries = sorted(entries, key=lambda e: "colour_grade" in e.ref.path.casefold())
        for e in entries:
            if not e.ref.path.casefold().endswith(".png"):
                continue
            rest = folder_of(e.ref.path)[1]
            name = rest.rsplit("/", 1)[-1]
            group = _GROUP.sub("", name)
            group = group.split(".", 1)[1] if "." in group else group
            old = base_entries.get(e.ref.path)
            state = "" if base is None else "added" if old is None else "same" if old.ref.fingerprint == e.ref.fingerprint else "changed"
            wanted = load and (limit is None or len(out) < limit)
            image = self._png(scope, e, budget, wanted)
            before = self._png(base, old, budget, wanted) if state == "changed" else None
            out.append(DungeonImage(e.ref.path, group, image, state, before, tuple(others.get(e.ref.path, ()))))
        return tuple(out)

    def _png(self, scope, entry, budget, load):
        found = self._store.resource_entry(entry.ref.source_id, entry.ref.path)
        if found is None:
            return HeroImage("DUNGEON", "UNAVAILABLE", entry.ref, reason="metadata unavailable")
        committed, observed = found
        return exact_png(scope, committed.ref, observed, role="DUNGEON", load=load, budget=budget, size_bytes=committed.size_bytes)

    def _image(self, query, scopes):
        path, source = query.filters.get("path"), query.filters.get("source")
        scope = next((s for s in scopes if str(s.ref.source_id) == source), None)
        entry = next((e for e in self._inventory(scope.ref.source_id) if e.ref.path == path), None) if scope else None
        if entry is None or folder_of(entry.ref.path) is None or not entry.ref.path.casefold().endswith(".png"):
            return failure(ErrorCode.NOT_FOUND, "alpha.dungeon.image_missing")
        return Result(ResultStatus.OK, DungeonImageResult(path, self._png(scope, entry, [MAX_IMAGE_BYTES], True)),
            verification=Verification.UNVERIFIED)


def create(store):
    return DungeonService(store)


def catalog_sections(category_id, ref, snapshot, allowed, language, store):
    """Buttons from the dungeon list to the five dungeon screens (SDD-V2-DUN-LIST-001)."""
    if category_id != "dungeon":
        return ()
    ko = language.casefold() == "koreana"
    labels = {"viewer": ("뷰어", "Viewer"), "build": ("구성", "Build"), "codex": ("도감", "Codex"),
        "skin": ("스킨", "Skins"), "settings": ("설정", "Settings")}
    return (CatalogSection("alpha.dungeon.open_in", (), tuple(CatalogLink(labels[v][0 if ko else 1],
        dungeon_address(v, ref.data_id, ref.source_id), "dungeon", ref.data_id) for v in VIEWS)),)
