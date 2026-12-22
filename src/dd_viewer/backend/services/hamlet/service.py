"""Hamlet read service: one entry point for the six town screens, the API and MCP.

``read(Query(scope="hamlet.<screen>", filters={...}))`` without ``id`` lists records, with
``kind``/``id``/``source`` returns one record prepared for that screen. Only committed index
data is read; PNG bytes of the skin and map views go through the shared bounded reader.
Placement on the map and which dialogue belongs to which situation are derived from file
values and key names, and are marked as such by the screen.
"""
from collections.abc import Mapping
import re
from dd_viewer.backend.resources.hero_images import exact_png
from dd_viewer.backend.services.common.catalog import compare_rows, failure
from dd_viewer.backend.services.hamlet.tables import plain, read_tables
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.catalog import CatalogLink, CatalogSection, record_address
from dd_viewer.shared.models.hamlet import (KINDS_BY_SCREEN, MAX_TEXT, SCREENS, TOWN_ID, HamletDetail, HamletDocument,
    HamletImage, HamletItem, HamletList, HamletMap, MapBox, hamlet_address)
from dd_viewer.shared.models.hero_images import MAX_PAGE_BYTES, HeroImage
from dd_viewer.shared.models.identity import SourceType

COMMANDS = {
    "hamlet.list": {"access": "read", "summary": "List town buildings, districts and town events"},
    "hamlet.get": {"access": "read", "summary": "One town record prepared for a hamlet screen"},
}
IMAGES_PER_PAGE = 12
MAX_DIALOGUE = 60
MAX_COMPARE = 80
MAX_LINKS = 40
MAX_DOCUMENT_CHARS = 400_000
HERO_ACTIONS = frozenset(("bonus_recruit", "specific_recruit", "idle_resolve_level"))
BUFF_ACTIONS = frozenset(("embark_party_buff", "idle_buff"))
ACTIVITY_ACTIONS = frozenset(("activity_lock", "free_activity"))
CURRENCY_ACTIONS = frozenset(("event_cost", "bonus_currency"))
_S = "alpha.hamlet.section."
_N = "alpha.hamlet.note."


def create(store):
    return HamletService(store)


def _plain(value):
    if isinstance(value, Mapping):
        if "object_pairs" in value:
            out = {}
            for k, v in value["object_pairs"]:
                out.setdefault(k, _plain(v))
            return out
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(v) for v in value]
    return value


def _show(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, dict):
        return ", ".join(f"{k} {_show(v)}" for k, v in value.items())
    if isinstance(value, list):
        return "; ".join(_show(v) for v in value) if value else "[]"
    return "" if value is None else str(value)


def _rows(data, skip=()):
    return tuple((k, _show(v)) for k, v in data.items() if k not in skip and _show(v) != "")


def _dicts(value):
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def _step(step):
    """One upgrade step: its values, then the tree and code that unlock it."""
    tree = f"{step.get('upgrade_tree_id', '')} {step.get('upgrade_requirement_code', '')}".strip()
    values = _show({k: v for k, v in step.items() if k not in ("upgrade_tree_id", "upgrade_requirement_code")})
    return values + (f"  ← {tree}" if tree else "")


def _facility_rows(data):
    rows = []
    for key, value in data.items():
        steps = _dicts(value)
        if steps and any("upgrade_tree_id" in s for s in steps):
            rows.extend((f"{key}[{i + 1}]", _step(s)) for i, s in enumerate(steps))
        elif steps:
            rows.extend((f"{key}[{i + 1}]", _show(s)) for i, s in enumerate(steps))
        elif _show(value) != "":
            rows.append((key, _show(value)))
    return tuple(rows)


def _trees_in(value, out=None):
    """Every upgrade tree ID a definition names, in file order."""
    out = [] if out is None else out
    if isinstance(value, dict):
        for k, v in value.items():
            if k in ("upgrade_tree_id", "tree_id") and isinstance(v, str) and v and v not in out:
                out.append(v)
            else:
                _trees_in(v, out)
    elif isinstance(value, list):
        for v in value:
            _trees_in(v, out)
    return out


def _numbers(text, count):
    try:
        values = tuple(float(v) for v in (text or "").split())
    except ValueError:
        return None
    return values if len(values) == count and all(abs(v) < 1e6 for v in values) else None


def dialogue_group(key):
    """Situation of a dialogue key, judged from its name only."""
    low = key.split("+", 1)[-1].casefold()
    for group, pattern in (
            ("narration", r"^str_vo_"), ("rejection", r"_rejection|cant_place"), ("quirk", r"quirk|contagion"),
            ("upgrade", r"_upgrade(_|$)|^upgrade_tree"), ("story", r"_story"), ("idle", r"_idle"),
            ("status", r"_committed|_unlocked|_locked|_full|^str_caretaker_|_bark"),
            ("event", r"^town_event_")):
        if re.search(pattern, low):
            return group
    return "general"


DIALOGUE_GROUPS = ("general", "idle", "status", "rejection", "quirk", "story", "upgrade", "event", "narration")


class HamletService:
    def __init__(self, store):
        self._store = store
        self._revision = None
        self._tables, self._trees = {}, None

    # -- input --------------------------------------------------------
    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        head, _, screen = query.scope.partition(".")
        if head != "hamlet" or screen not in SCREENS:
            return failure(ErrorCode.INVALID_INPUT, "alpha.hamlet.error.screen")
        text = (query.text or "").strip()
        if len(text) > MAX_TEXT:
            return failure(ErrorCode.INVALID_INPUT, "alpha.catalog.query_too_long")
        allowed = [s for s in allowed_sources if query.source_filter is None or s in query.source_filter]
        if self._revision != self._store.revision:
            self._revision, self._tables, self._trees = self._store.revision, {}, None
        ctx = _Read(self, screen, query, tuple(allowed), {s.ref.source_id: s for s in scopes}, cancelled)
        if cancelled():
            return Result(ResultStatus.CANCELLED)
        return ctx.detail() if query.filters.get("id") else ctx.list(text)

    def tables(self, source_id, cancelled):
        if source_id not in self._tables:
            tables = read_tables(self._store, source_id, cancelled)
            if cancelled():
                return tables
            self._tables[source_id] = tables
        return self._tables[source_id]

    def trees(self):
        """Upgrade tree ID → exact records."""
        if self._trees is None:
            self._trees = {}
            for ref in self._store.list_refs(data_type="upgrade_tree"):
                self._trees.setdefault(ref.data_id, []).append(ref)
        return self._trees


class _Read:
    """One request: allowed sources, language and helpers."""

    def __init__(self, service, screen, query, allowed, scopes, cancelled):
        self.service, self.store, self.screen, self.query = service, service._store, screen, query
        self.scopes, self.cancelled, self.language = scopes, cancelled, query.language
        base = [s for s in allowed if self._type(s) is SourceType.BASE_GAME]
        self.base = set(base)
        self.sources = (*base, *(s for s in allowed if s not in self.base))   # base game first

    def _type(self, source_id):
        scope = self.scopes.get(source_id)
        return scope.ref.source_type if scope else None

    def label(self, source_id):
        scope = self.scopes.get(source_id)
        if scope is None:
            return str(source_id)[:8]
        kind = scope.ref.source_type
        return kind.value if kind is SourceType.BASE_GAME else f"{kind.value} · {scope.root.name}"

    def tables(self, source_id):
        return self.service.tables(source_id, self.cancelled)

    def entries(self, kind):
        """(source, entry) of every allowed source, base game first."""
        name = {"building": "buildings", "district": "districts", "event": "events"}[kind]
        return [(s, e) for s in self.sources for e in getattr(self.tables(s), name)]

    # -- texts --------------------------------------------------------
    def languages(self):
        return tuple(dict.fromkeys(x.casefold() for x in (self.language, "english") if x))

    def texts(self, source_id, keys):
        """{key: (text, status)}: own source first, then the others; requested language, then English."""
        found = {}
        for other in (source_id, *(s for s in self.sources if s != source_id)):
            for lang in self.languages():
                missing = [k for k in keys if k not in found]
                if not missing:
                    return found
                for key, values in self.store.localization_texts(other, lang, missing).items():
                    if values and values[0].strip():
                        found[key] = (values[0], "OK" if other == source_id else "FALLBACK_SOURCE")
        return found

    @staticmethod
    def name_key(kind, data_id):
        return {"building": "town_name_{}", "district": "str_{}_title", "event": "town_event_title_{}"}[kind].format(data_id)

    # -- list ---------------------------------------------------------
    def item(self, source_id, entry, names):
        name, status = names.get(self.name_key(entry.kind, entry.data_id), (entry.data_id, "MISSING"))
        return HamletItem(entry.kind, entry.data_id, str(source_id), self.label(source_id), name, status,
                          entry.context, self.summary(entry), entry.path)

    @staticmethod
    def summary(entry):
        d = entry.data
        if entry.kind == "building":
            need = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
            data = d.get("data") if isinstance(d.get("data"), dict) else {}
            ids = [a["id"] for a in _dicts(data.get("activities")) + _dicts(data.get("stores")) if isinstance(a.get("id"), str)]
            return _rows(need) + ((("activities", ", ".join(ids)),) if ids else ())
        if entry.kind == "district":
            return tuple((str(c.get("type")), _show(c.get("amount"))) for c in _dicts(d.get("currency_cost")))
        types = dict.fromkeys(str(a.get("type")) for a in _dicts(d.get("data")))
        return tuple((k, _show(d[k])) for k in ("base_chance", "tone") if k in d) + ((("data", ", ".join(types)),) if types else ())

    def town_item(self, source_id):
        t = self.tables(source_id)
        counts = (("building", len(t.buildings)), ("district", len(t.districts)), ("event", len(t.events)), ("image", len(t.images)))
        return HamletItem("town", TOWN_ID, str(source_id), self.label(source_id), self.label(source_id), "OK", "",
                          tuple((k, str(n)) for k, n in counts if n), "campaign/town")

    def list(self, text):
        kinds = KINDS_BY_SCREEN[self.screen]
        wanted = self.query.filters.get("kind")
        if wanted:
            kinds = tuple(k for k in kinds if k == wanted)
        folded, items, total = text.casefold(), [], 0
        for kind in kinds:
            if kind == "town":
                rows = [self.town_item(s) for s in self.sources if self.tables(s).present]
            else:
                rows = []
                for sid in self.sources:
                    entries = [e for s, e in self.entries(kind) if s == sid]
                    names = self.texts(sid, [self.name_key(kind, e.data_id) for e in entries]) if entries else {}
                    rows.extend(self.item(sid, e, names) for e in entries)
                rows.sort(key=lambda i: (i.name.casefold(), i.data_id.casefold()))
            total += len(rows)
            items.extend(i for i in rows if not folded or folded in " ".join(
                (i.name, i.data_id, i.source_label, i.path, *(v for _, v in i.summary))).casefold())
        if self.cancelled():
            return Result(ResultStatus.CANCELLED)
        return Result(ResultStatus.OK, HamletList(self.screen, tuple(items), total, self.store.revision))

    # -- detail -------------------------------------------------------
    def find(self, kind, data_id, source):
        """Exact record; an older address may carry the file-name ID ("com.nomad_wagon")."""
        rows = [(s, e) for s, e in self.entries(kind) if source is None or str(s) == source]
        match = [r for r in rows if r[1].data_id == data_id]
        if not match and kind == "building":
            match = [r for r in rows if r[1].path.casefold().endswith(f"/{data_id.casefold()}.building.json")]
        path = self.query.filters.get("path")
        return [r for r in match if path is None or r[1].path == path]

    def detail(self):
        f = self.query.filters
        kind, data_id, source = f.get("kind") or "building", f["id"], f.get("source")
        if kind not in (*KINDS_BY_SCREEN[self.screen], "town" if self.screen == "list" else "") or not isinstance(data_id, str):
            return failure(ErrorCode.INVALID_INPUT, "alpha.hamlet.error.kind")
        if kind == "town":
            sid = next((s for s in self.sources if (source is None or str(s) == source) and self.tables(s).present), None)
            if sid is None:
                return failure(ErrorCode.NOT_FOUND, "alpha.hamlet.error.missing")
            return self.finish(sid, None, self.town_item(sid), ())
        rows = self.find(kind, data_id, source)
        if not rows:
            return failure(ErrorCode.NOT_FOUND, "alpha.hamlet.error.missing")
        sid, entry = rows[0]
        names = self.texts(sid, [self.name_key(kind, entry.data_id)])
        others = [(s, e) for s, e in self.entries(kind) if e.data_id == entry.data_id and (s, e.path) != (sid, entry.path)]
        return self.finish(sid, entry, self.item(sid, entry, names), others)

    def finish(self, sid, entry, item, others):
        kind = item.kind
        extra = {}
        screen = "viewer" if self.screen == "list" else self.screen
        sections = [s for s in getattr(self, f"{screen}_{kind}")(sid, entry, extra) if s is not None]
        if entry is not None and screen in ("viewer", "build"):
            sections.append(self.compare(sid, entry, others))
        warnings = tuple(entry.warnings) if entry else tuple(("alpha.hamlet.warn.unreadable", p) for p in self.tables(sid).broken)
        if self.screen == "list":
            extra["town_map"] = self.town_map(sid)
        detail = HamletDetail(self.screen, item, self.description(sid, entry), tuple(s for s in sections if s is not None),
            tuple(dict.fromkeys((*((entry.path,) if entry else ()), *extra.pop("files", ())))), warnings, self.store.revision,
            links=tuple(CatalogLink("alpha.hamlet.go." + s, hamlet_address(s, kind, item.data_id, sid))
                for s in SCREENS if s not in (self.screen, "list") and kind in KINDS_BY_SCREEN[s]),
            other_sources=tuple(CatalogLink(self.label(s) + (f" · {e.context}" if e.context else ""),
                hamlet_address(self.screen, kind, e.data_id, s, path=e.path if s == sid else None)) for s, e in others),
            **extra)
        return Result(ResultStatus.CANCELLED) if self.cancelled() else Result(ResultStatus.OK, detail)

    def description(self, sid, entry):
        if entry is None:
            return None
        i = entry.data_id
        keys = {"building": (f"building_verbose_{i}", f"str_{i}_summary", f"str_{i.replace('_', '')}_summary"),
                "district": (f"str_{i}_description",), "event": (f"town_event_description_{i}", f"town_event_info_{i}")}[entry.kind]
        found = self.texts(sid, keys)
        return "\n".join(dict.fromkeys(found[k][0] for k in keys if k in found)) or None

    def compare(self, sid, entry, others):
        base = next((e for s, e in others if s in self.base and s != sid), None)
        if base is None:
            return None
        rows = compare_rows(base.data, entry.data)
        note = "same_as_base" if not rows else "compare_cut" if len(rows) > MAX_COMPARE else "as_written"
        return CatalogSection(_S + "compare", tuple(rows[:MAX_COMPARE]), note_key=_N + note)

    # -- links --------------------------------------------------------
    def record_links(self, kind, ids, screen=None):
        out = []
        for data_id in dict.fromkeys(ids):
            hit = next(((s, e) for s, e in self.entries(kind) if e.data_id == data_id), None)
            if hit and len(out) < MAX_LINKS:
                key = self.name_key(kind, data_id)
                name = self.texts(hit[0], [key]).get(key, (data_id,))[0]
                out.append(CatalogLink(name if name == data_id else f"{name} ({data_id})",
                    hamlet_address(screen or ("viewer" if self.screen == "list" else self.screen), kind, data_id, hit[0])))
        return tuple(out)

    @staticmethod
    def hero_links(ids):
        return tuple(CatalogLink(i, Address("hero.list", (("q", i),)).format()) for i in dict.fromkeys(ids) if i)

    def buff_links(self, ids):
        out = []
        for buff in list(dict.fromkeys(i for i in ids if i))[:MAX_LINKS]:
            ref = next((r for r in self.store.list_refs(data_type="buff") if r.data_id == buff and r.source_id in self.sources), None)
            if ref is not None:
                out.append(CatalogLink(buff, record_address("buff", buff, ref.source_id)))
        return tuple(out)

    def buildings_for(self, activities):
        wanted = set(activities)
        return [e.data_id for _, e in self.entries("building") if wanted & set(self.activities(e))]

    @staticmethod
    def activities(entry):
        data = entry.data.get("data") if isinstance(entry.data.get("data"), dict) else {}
        return [a["id"] for a in _dicts(data.get("activities")) if isinstance(a.get("id"), str)]

    def events_about(self, building):
        """Events that name the building or one of its activities."""
        acts, out = set(self.activities(building)), []
        for _, e in self.entries("event"):
            need = e.data.get("requirements") if isinstance(e.data.get("requirements"), dict) else {}
            named = need.get("building_unlocked")
            if building.data_id == e.data.get("sprite_attachment") or building.data_id == named or \
                    (isinstance(named, list) and building.data_id in named) or \
                    any(a.get("type") in ACTIVITY_ACTIONS and a.get("string_data") in acts for a in _dicts(e.data.get("data"))):
                out.append(e.data_id)
        return out

    def tree_refs(self, sid, tree_id):
        refs = [r for r in self.service.trees().get(tree_id, ()) if r.source_id in self.sources]
        order = {s: i for i, s in enumerate((sid, *(s for s in self.sources if s != sid)))}
        return sorted(refs, key=lambda r: order[r.source_id])

    def tree_section(self, sid, tree_id, files):
        refs = self.tree_refs(sid, tree_id)
        if not refs:
            return CatalogSection(_S + "tree", (("id", tree_id),), note_key=_N + "tree_missing")
        snapshot = self.store.get(refs[0])
        definition = _plain(snapshot.parsed_data.get("definition")) if snapshot else {}
        files.extend(f.path for f in snapshot.related_files)
        rows = [("id", tree_id), ("source", self.label(refs[0].source_id))]
        for need in _dicts(definition.get("requirements")):
            cost = ", ".join(f"{c.get('type')} {_show(c.get('amount'))}" for c in _dicts(need.get("currency_cost")))
            before = ", ".join(f"{p.get('tree_id')} {p.get('requirement_code')}" for p in _dicts(need.get("prerequisite_requirements")))
            level = need.get("prerequisite_resolve_level")
            rows.append((f"code {need.get('code')}", cost + (f"  ← {before}" if before else "") +
                (f"  (resolve {level})" if level not in (None, 0) else "")))
        return CatalogSection(_S + "tree", tuple(rows))

    # -- viewer -------------------------------------------------------
    def viewer_building(self, sid, entry, extra):
        d = entry.data
        data = d.get("data") if isinstance(d.get("data"), dict) else {}
        need = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
        yield CatalogSection(_S + "unlock", _rows(need) + _rows(d, ("requirements", "data")))
        for group in ("activities", "stores"):
            for a in _dicts(data.get(group)):
                inner = a.get("data") if isinstance(a.get("data"), dict) else {}
                yield CatalogSection(_S + "facility", (("id", _show(a.get("id"))),) + _facility_rows(inner))
        yield CatalogSection(_S + "building_values", _facility_rows({k: v for k, v in data.items() if k not in ("activities", "stores")}))
        files = extra["files"] = []
        for tree in _trees_in(d):
            yield self.tree_section(sid, tree, files)
        links = self.record_links("event", self.events_about(entry))
        yield CatalogSection(_S + "events", (), links) if links else None
        extra["documents"] = self.documents(sid, entry)

    def viewer_district(self, sid, entry, extra):
        d = entry.data
        yield CatalogSection(_S + "cost", tuple((str(c.get("type")), _show(c.get("amount"))) for c in _dicts(d.get("currency_cost"))))
        for buff in _dicts(d.get("buff_list")):
            ids = [b for b in buff.get("buff_list", ()) if isinstance(b, str)] if isinstance(buff.get("buff_list"), list) else []
            text_key = f"str_{entry.data_id}_buff_{buff.get('name')}"
            text = self.texts(sid, (text_key,)).get(text_key)
            yield CatalogSection(_S + "district_effect", ((("text", text[0]),) if text else ()) + _rows(buff), self.buff_links(ids))
        yield CatalogSection(_S + "other_values", _rows(d, ("name", "currency_cost", "buff_list", "render_data")))
        extra["documents"] = self.documents(sid, entry)

    def viewer_event(self, sid, entry, extra):
        d = entry.data
        need = d.get("requirements") if isinstance(d.get("requirements"), dict) else {}
        yield CatalogSection(_S + "chance", tuple((k, _show(d[k])) for k in ("base_chance", "per_not_rolled_additional_chance",
            "cooldown", "is_unique", "priority", "tone") if k in d), note_key=_N + "chance")
        yield CatalogSection(_S + "conditions", _rows(need), self.record_links("building",
            [n for n in (need.get("building_unlocked") if isinstance(need.get("building_unlocked"), list) else [need.get("building_unlocked")])
             if isinstance(n, str)]))
        actions = _dicts(d.get("data"))
        named = lambda types: [a["string_data"] for a in actions if a.get("type") in types and isinstance(a.get("string_data"), str)]
        yield CatalogSection(_S + "actions", tuple((str(a.get("type")), " · ".join(x for x in (_show(a.get("string_data")),
            _show(a.get("number_data"))) if x)) for a in actions), self.hero_links(named(HERO_ACTIONS)) + self.buff_links(named(BUFF_ACTIONS)) +
            self.record_links("building", self.buildings_for(named(ACTIVITY_ACTIONS))))
        sure = []
        for s in self.sources:
            for _, data in self.tables(s).guarantees:
                sure.extend(g for v in data.values() for g in _dicts(v) if g.get("event_id") == entry.data_id)
        if sure:
            yield CatalogSection(_S + "guaranteed", tuple((str(g.get("dungeon_type")), str(g.get("quest_type"))) for g in sure))
        done = ("id", "base_chance", "per_not_rolled_additional_chance", "cooldown", "is_unique", "priority", "tone", "requirements", "data")
        yield CatalogSection(_S + "other_values", _rows(d, done))
        extra["documents"] = self.documents(sid, entry)

    def viewer_town(self, sid, entry, extra):
        t = self.tables(sid)
        files = extra["files"] = []
        for path, data in (*t.estate, *t.guarantees):
            files.append(path)
            for key, value in data.items():
                rows = tuple((str(i + 1), _show(v)) for i, v in enumerate(value)) if isinstance(value, list) else ((key, _show(value)),)
                yield CatalogSection(_S + "town_table", (("name", key), *rows[:MAX_COMPARE]))
        for kind in ("building", "district", "event"):
            own = [e.data_id for s, e in self.entries(kind) if s == sid]
            if own:
                yield CatalogSection(_S + kind + "s", (("count", str(len(own))),), self.record_links(kind, own))

    # -- build --------------------------------------------------------
    def layout_for(self, sid, name):
        """(source, path, fields) of a layout block: own files, then the base game, then other mods."""
        for s in (sid, *(o for o in self.sources if o != sid)):
            for path, blocks in reversed(self.tables(s).layouts):
                if name in blocks:
                    return s, path, blocks[name]
        return None

    def build_building(self, sid, entry, extra):
        found = self.layout_for(sid, entry.data_id + "_layout")
        if found:
            extra["files"] = [found[1]]
            yield CatalogSection(_S + "placement", (("source", self.label(found[0])), *found[2].items()), note_key=_N + "placement")
        else:
            yield CatalogSection(_S + "placement", note_key=_N + "no_layout")
        fx = self.town_fx(sid, entry.data_id)
        yield CatalogSection(_S + "looks", tuple(("file", p) for p in fx), note_key=None if fx else _N + "no_looks")
        acts = self.activities(entry)
        yield CatalogSection(_S + "links", (("activities", ", ".join(acts) or "-"), ("trees", ", ".join(_trees_in(entry.data)) or "-")),
                             self.record_links("event", self.events_about(entry)))
        extra["town_map"] = self.town_map(sid)

    def town_fx(self, sid, building):
        pattern = re.compile(rf"(^|/)fx/town_{re.escape(building)}(_level\d+|_locked)?/", re.I)
        t = self.tables(sid)
        return sorted(p for p in (*t.fx, *t.images) if pattern.search(p) and not p.casefold().endswith(".png"))

    def build_district(self, sid, entry, extra):
        render = entry.data.get("render_data") if isinstance(entry.data.get("render_data"), dict) else {}
        yield CatalogSection(_S + "placement", _rows(render, ("sprite_paths",)), note_key=_N + "district_placement")
        yield self.file_check(sid, [p for p in render.get("sprite_paths") or () if isinstance(p, str)])

    def build_event(self, sid, entry, extra):
        d = entry.data
        place = d.get("sprite_attachment")
        yield CatalogSection(_S + "placement", tuple((k, _show(d[k])) for k in ("sprite", "sprite_attachment",
            "town_ambience_paramater_ids", "custom_frame_id") if k in d), self.record_links("building", [place] if isinstance(place, str) else ()))
        if isinstance(d.get("sprite"), str) and d["sprite"]:
            yield self.file_check(sid, [f"fx/{d['sprite']}/{d['sprite']}.sprite.skel"])

    def file_check(self, sid, paths):
        """Does each named file exist in this source or the base game?"""
        rows = []
        for path in paths:
            where = next((s for s in (sid, *self.base) if any(path.casefold() in (p.casefold(), "/".join(p.casefold().split("/")[1:]))
                or p.casefold().endswith("/" + path.casefold()) for p in self.tables(s).fx)), None)
            rows.append((path, self.label(where) if where is not None else "✕"))
        return CatalogSection(_S + "looks", tuple(rows), note_key=_N + "file_check") if rows else None

    def build_town(self, sid, entry, extra):
        t = self.tables(sid)
        extra["town_map"] = self.town_map(sid)
        extra["files"] = [p for p, _ in (*t.layouts, *t.render)]
        for path, data in t.render:
            for state in _dicts(data.get("display_states")):
                yield CatalogSection(_S + "town_state", _rows(state))
        blocks = {}
        for path, layout in t.layouts:
            blocks.update(layout)
        yield CatalogSection(_S + "placements", tuple((name.removesuffix("_layout"), "  ".join(f"{k} {v}" for k, v in fields.items()))
            for name, fields in blocks.items()), note_key=_N + ("placement" if blocks else "no_layout"))
        own = {e.data_id for _, e in self.entries("building")}
        missing = sorted(i for i in own if self.layout_for(sid, i + "_layout") is None)
        if missing:
            yield CatalogSection(_S + "unplaced", tuple(("building", i) for i in missing))

    def town_map(self, sid):
        """Perspective estimate: the camera sits on the z axis of camera_position and the z = 0
        plane is drawn 1:1; bbox_offset is the lower-left corner with y pointing up."""
        screen = self.layout_for(sid, "town_screen_layout")
        camera = _numbers(screen[2].get("camera_position"), 3) if screen else None
        if camera is None or camera[2] >= 0:
            return None
        blocks = {}
        for s in dict.fromkeys((*(b for b in self.sources if b in self.base and b != sid), screen[0], sid)):
            for _, layout in self.tables(s).layouts:
                for name, fields in layout.items():
                    if name.endswith("_layout") and "bbox_size" in fields and "pos3d" in fields:
                        blocks[name.removesuffix("_layout")] = fields
        known = {e.data_id for _, e in self.entries("building")} | {"statue"}
        names = self.texts(sid, [f"town_name_{b}" for b in blocks])
        boxes = []
        for building, fields in blocks.items():
            pos, offset, size = _numbers(fields["pos3d"], 3), _numbers(fields.get("bbox_offset"), 2) or (0, 0), _numbers(fields["bbox_size"], 2)
            if pos is None or size is None or min(size) <= 0 or pos[2] - camera[2] <= 1:
                continue
            k = -camera[2] / (pos[2] - camera[2])
            x = 960 + (pos[0] + offset[0] - camera[0]) * k
            top = 540 - (pos[1] + offset[1] + size[1] - camera[1]) * k
            boxes.append(MapBox(building, names.get(f"town_name_{building}", (building,))[0], x, top, size[0] * k, size[1] * k, building in known))
        image, path, owner = self.background(sid, screen[0])
        return HamletMap(tuple(boxes), image, path or "", screen[1], self.label(screen[0]),
                         borrowed=screen[0] != sid or owner not in (None, sid))

    def background(self, sid, placed):
        """Own picture first, then the one that goes with the placement file, then the base game."""
        for s in dict.fromkeys((sid, placed, *(b for b in self.sources if b in self.base))):
            for wanted in ("town_bg.png", "town_backdrop.png"):
                path = next((p for p in self.tables(s).images if p.casefold().endswith("campaign/town/" + wanted)), None)
                if path:
                    return self.png(s, path, [MAX_PAGE_BYTES]), path, s
        return None, None, None

    # -- codex --------------------------------------------------------
    def codex(self, sid, match):
        """Dialogue rows whose key satisfies ``match``: this source and the base game; when neither
        has any (a mod without its own texts), the other read sources such as a translation mod."""
        text = (self.query.text or "").strip().casefold()
        lang = self.languages()[0]
        groups, seen = {}, set()
        near = (sid, *(b for b in self.sources if b in self.base and b != sid))
        for s in (*near, *(o for o in self.sources if o not in near)):
            if groups and s not in near:
                break
            rows = self.store.localization_rows(s, (lang,)) or self.store.localization_rows(s, ("english",))
            for _, _, key, value in rows:
                if (key, value) in seen or not value.strip() or not match(key.split("+", 1)[-1]):
                    continue
                if text and text not in key.casefold() and text not in value.casefold():
                    continue
                seen.add((key, value))
                groups.setdefault(dialogue_group(key), []).append((key, value))
        for group in DIALOGUE_GROUPS:
            rows = groups.get(group)
            if rows:
                cut = len(rows) > MAX_DIALOGUE
                yield CatalogSection("alpha.hamlet.dialogue." + group, tuple(rows[:MAX_DIALOGUE]),
                                     note_key=_N + ("dialogue_cut" if cut else "dialogue"))
        if not groups:
            yield CatalogSection("alpha.hamlet.dialogue.general", note_key=_N + "no_dialogue")

    @staticmethod
    def word(ids):
        """Key names one of the IDs as whole words ("bar" is not "barbarian")."""
        ids = sorted({i for i in ids if i}, key=len, reverse=True)
        return re.compile(r"(?:^|[_.+])(?:" + "|".join(re.escape(i) for i in ids) + r")(?=$|[_.+])", re.I)

    def codex_building(self, sid, entry, extra):
        own = self.word((entry.data_id, entry.data_id.replace("_", "")))
        acts = self.activities(entry)
        activity = re.compile(r"^(?:town_activity_\w+?_|str_caretaker_|str_(?:\w+_)?)(?:" + "|".join(map(re.escape, acts)) +
            r")(?:_(?:committed|rejection|activity_lock|add_|remove_|full|lock|idle|description|name)|$)|_quirk_(?:" +
            "|".join(map(re.escape, acts)) + r")$|^str_roster_list_(?:" + "|".join(map(re.escape, acts)) + ")_", re.I) if acts else None
        yield from self.codex(sid, lambda k: not k.startswith("town_event_") and "town_event" not in k and
            (own.search(k) is not None or (activity is not None and activity.search(k) is not None)))
        links = self.record_links("event", self.events_about(entry))
        if links:
            yield CatalogSection(_S + "events", (), links)

    def codex_district(self, sid, entry, extra):
        prefix = f"str_{entry.data_id}_".casefold()
        yield from self.codex(sid, lambda k: k.casefold().startswith(prefix) or k.casefold() == f"town_name_{entry.data_id}".casefold())

    def codex_event(self, sid, entry, extra):
        pattern = re.compile(rf"town_event_(?:title_|description_|info_)?{re.escape(entry.data_id)}(?:_\d+)?$", re.I)
        yield from self.codex(sid, lambda k: pattern.search(k) is not None)
        yield CatalogSection(_S + "conditions", _rows(entry.data.get("requirements") or {}) if isinstance(entry.data.get("requirements"), dict) else ())

    def codex_town(self, sid, entry, extra):
        pattern = re.compile(r"^(?:str_vo_town_(?!event)|str_help_town_|town_activity_|str_caretaker_|str_\w*_idle$)", re.I)
        yield from self.codex(sid, lambda k: pattern.search(k) is not None)

    # -- skin ---------------------------------------------------------
    def png(self, source_id, path, budget):
        scope, found = self.scopes.get(source_id), self.store.resource_entry(source_id, path)
        if scope is None or found is None:
            return HeroImage("ICON", "MISSING", reason="not in this source")
        entry, observation = found
        return exact_png(scope, entry.ref, observation, role="ICON", budget=budget, size_bytes=entry.size_bytes)

    def gallery(self, sid, groups, extra):
        """``groups``: (UI key, predicate on the lower-case path). Loads one page of images."""
        rows, taken = [], set()
        for key, wanted in groups:
            for path in sorted(self.tables(sid).images):
                if path not in taken and wanted(path.casefold()):
                    taken.add(path)
                    rows.append((key, path))
        page = self.query.filters.get("page")
        start = (int(page) if isinstance(page, str) and page.isdigit() else 0) * IMAGES_PER_PAGE
        budget, images = [MAX_PAGE_BYTES], []
        for key, path in rows[start:start + IMAGES_PER_PAGE]:
            state, base_image = "", None
            for b in (b for b in self.sources if b in self.base and b != sid):
                twin, own = self.store.resource_entry(b, path), self.store.resource_entry(sid, path)
                if twin and own:
                    same = twin[0].ref.fingerprint == own[0].ref.fingerprint
                    state = "same" if same else "changed"
                    base_image = None if same else self.png(b, path, budget)
                    break
            images.append(HamletImage("alpha.hamlet.image." + key, path, self.label(sid), self.png(sid, path, budget), state, base_image))
        extra["images"], extra["images_total"] = tuple(images), len(rows)
        if not rows:
            yield CatalogSection(_S + "looks", note_key=_N + "no_images")
        elif any("/fx/" in "/" + p.casefold() for _, p in rows):
            yield CatalogSection(_S + "looks", note_key=_N + "sprite_sheet")

    def skin_building(self, sid, entry, extra):
        b = entry.data_id.casefold()
        level = re.compile(rf"(^|/)fx/town_{re.escape(b)}(_level\d+|_locked)?/")
        yield from self.gallery(sid, (("town_look", lambda p: level.search(p) is not None),
            ("inside", lambda p: f"/buildings/{b}/" in p)), extra)

    def skin_district(self, sid, entry, extra):
        render = entry.data.get("render_data") if isinstance(entry.data.get("render_data"), dict) else {}
        folders = {p.casefold().rsplit("/", 1)[0] + "/" for p in render.get("sprite_paths") or () if isinstance(p, str) and "/" in p}
        yield from self.gallery(sid, (("town_look", lambda p: any(f in p for f in folders)),
            ("inside", lambda p: f"/districts/{entry.data_id.casefold()}" in p or f"/district/{entry.data_id.casefold()}" in p)), extra)

    def skin_event(self, sid, entry, extra):
        i, sprite = entry.data_id.casefold(), str(entry.data.get("sprite") or "").casefold()
        yield from self.gallery(sid, (("event", lambda p: p.endswith(f"/town_event.image_{i}.png")),
            ("town_look", lambda p: bool(sprite) and f"/fx/{sprite}/" in "/" + p)), extra)

    def skin_town(self, sid, entry, extra):
        yield from self.gallery(sid, (("background", lambda p: re.search(r"campaign/town/[^/]+\.png$", p) is not None),
            ("sky", lambda p: "campaign/town/sky/" in p), ("tint", lambda p: "colours/town_screen" in p),
            ("event", lambda p: "/town_event/" in p), ("inside", lambda p: "campaign/town/" in p),
            ("town_look", lambda p: "fx/town_" in p)), extra)

    # -- settings -----------------------------------------------------
    def documents(self, sid, entry):
        files = {e.ref.path: e for e in self.store.list_inventory(sid)}
        snapshot = self.store.file_snapshot(files[entry.path].ref) if entry.path in files else None
        if snapshot is None or snapshot.parsed is None:
            return ()
        text = _exact_text(snapshot)
        return (HamletDocument(entry.path, text, entry.pointer, self.label(sid)),) if text is not None else ()

    def tree_documents(self, sid, entry):
        """Upgrade files that hold the trees this building names, once per tree."""
        out = []
        for tree in _trees_in(entry.data):
            refs = self.tree_refs(sid, tree)
            snapshot = self.store.get(refs[0]) if refs else None
            if snapshot is None:
                continue
            file = self.store.file_snapshot(snapshot.related_files[0])
            trees = _structured(file).get("trees") if file and file.parsed else None
            index = next((i for i, t in enumerate(trees or ()) if isinstance(t, dict) and t.get("id") == tree), None)
            if index is None:
                continue
            text = _exact_text(file)
            if text is not None:
                out.append(HamletDocument(snapshot.related_files[0].path, text, ("trees", index), self.label(refs[0].source_id)))
        return tuple(out)

    def known(self):
        ids = lambda data_type: tuple(sorted({r.data_id for r in self.store.list_refs(data_type=data_type) if r.source_id in self.sources}))
        currencies = {str(c.get("type") or c.get("id")) for s in self.sources for p, d in self.tables(s).estate
                      for c in _dicts(d.get("currencies")) if c.get("type") or c.get("id")}
        return (("base", ("yes",) if self.base else ()),
                ("building", tuple(sorted({e.data_id for _, e in self.entries("building")}))),
                ("district", tuple(sorted({e.data_id for _, e in self.entries("district")}))),
                ("event", tuple(sorted({e.data_id for _, e in self.entries("event")}))),
                ("activity", tuple(sorted({a for _, e in self.entries("building") for a in self.activities(e)}))),
                ("currency", tuple(sorted(currencies))), ("hero", ids("hero_class")), ("buff", ids("buff")),
                ("tree", tuple(sorted(self.service.trees()))))

    def _settings(self, sid, entry, extra):
        extra["documents"] = self.documents(sid, entry) + (self.tree_documents(sid, entry) if entry.kind == "building" else ())
        extra["known"] = self.known()
        same_file = [e.data_id for _, e in self.entries(entry.kind) if _ == sid and e.path == entry.path and e.data_id != entry.data_id]
        if same_file:
            yield CatalogSection(_S + "same_file", (("count", str(len(same_file))), ("id", ", ".join(same_file[:MAX_LINKS]))),
                                 note_key=_N + "same_file")
        users = {}
        for tree in _trees_in(entry.data):
            others = [e.data_id for _, e in self.entries("building") if e.data_id != entry.data_id and tree in _trees_in(e.data)]
            if others:
                users[tree] = ", ".join(dict.fromkeys(others))
        if users:
            yield CatalogSection(_S + "shared_tree", tuple(users.items()), note_key=_N + "shared_tree")

    settings_building = settings_district = settings_event = _settings


def _exact_text(snapshot):
    """File text that encodes back to the same bytes, or None (too large or not UTF-8)."""
    try:
        text = snapshot.parsed.raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return text if len(text) <= MAX_DOCUMENT_CHARS else None


def _structured(snapshot):
    value = plain(snapshot.parsed.structured)
    return value if isinstance(value, dict) else {}
