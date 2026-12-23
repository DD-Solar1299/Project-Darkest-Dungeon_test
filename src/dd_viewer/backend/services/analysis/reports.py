"""Reports over the loaded data (SDD-V2-RPT-001): state, comparison of two sources, relations, checks.

Links and problems come from the relation explorer's graph, so a report and that screen cannot
disagree. Values are compared as written; which source the game would use is not decided here.
"""
from collections import Counter
from collections.abc import Mapping
from datetime import datetime, timezone
import re
from dd_viewer.backend.services.analysis.relation_explorer import (HERO_PARTS, LEVELED, PROBLEM_STATUSES, RelationExplorerService, _Cancelled,
    _failure, graph_for)
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.analysis_relations import LinkStatus
from dd_viewer.shared.models.analysis_reports import (MAX_ROWS, SAVE_KINDS, SCOPE_BUILD, SCOPE_SOURCES, Report, ReportKind, ReportRow, ReportSection,
    ReportSource, ReportSources, Size, Word)
from dd_viewer.shared.models.identity import RevisionContext
from dd_viewer.shared.models.refresh_plan import RefreshNeed
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {
    SCOPE_SOURCES: {"access": "read", "summary": "Sources a report can be made from"},
    SCOPE_BUILD: {"access": "read", "summary": 'Make one report. filters: {"kind": "status" | "compare" | "relations" | "checks"}; '
                  'compare also needs "base" and "other" (source ids from analysis_reports.sources)'},
}
PREFIX = "alpha.analysis_reports."
IN_HERO_FILE = HERO_PARTS | {"skill_art", "move_skill_art", "riposte_skill_art", "weapon_art", "armour_art"}
SEPARATE = {"upgrade_requirement"}      # numbered inside its tree, so the bare number names nothing across sources
USED_BY_OTHERS = ("effect", "buff", "trinket_set")      # kinds that normally act only through another definition


def _name(ref):
    return ref.source_type.value + (" · " + ref.mod_id if ref.mod_id else "") + " · " + str(ref.source_id)[:8]


def _clean(name):
    """Drops the game's colour marks such as {colour_start|...}."""
    return re.sub(r"\{colour_(start\|[^{}]*|end)\}", "", name)


def _section(name, columns, rows, bar=None):
    rows = tuple(rows)
    return ReportSection(name, columns, rows[:MAX_ROWS], len(rows), bar)


def _plain(value):
    """As written, without the quotes that .darkest files may or may not have."""
    if isinstance(value, Mapping):
        return tuple((k, _plain(v)) for k, v in value.items())
    if isinstance(value, tuple):
        return tuple(_plain(v) for v in value)
    return value[1:-1] if isinstance(value, str) and len(value) > 1 and value[0] == value[-1] == '"' else value


def _fields(snapshot):
    """{item name: values as written} of one definition."""
    raw = snapshot.raw_data.get("fields")
    if isinstance(raw, Mapping) and "object_pairs" in raw:
        raw = raw["object_pairs"]
    out = {}
    if isinstance(raw, tuple) and all(isinstance(f, tuple) and len(f) > 1 and isinstance(f[0], str) for f in raw):
        for f in raw:
            out.setdefault(f[0], []).append(_plain(f[1:]))
        return out
    return {"": [_plain(raw)]}


class ReportService:
    def __init__(self, store):
        self._store = store
        self._relations = RelationExplorerService(store)

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        revision = RevisionContext(index_revision=self._store.revision)
        scopes = tuple(s for s in scopes if s.ref.source_id in allowed_sources)
        try:
            if query.scope == SCOPE_SOURCES:
                data = ReportSources(tuple(ReportSource(str(s.ref.source_id), _name(s.ref), self._need(s) is RefreshNeed.READY) for s in scopes))
            elif query.scope == SCOPE_BUILD:
                data = self._build(query, tuple(allowed_sources), scopes, cancelled)
            else:
                return _failure(ErrorCode.INVALID_INPUT, PREFIX + "error.scope")
        except _Cancelled:
            return Result(ResultStatus.CANCELLED)
        except LookupError:
            return _failure(ErrorCode.NOT_FOUND, PREFIX + "error.source_missing")
        except (TypeError, ValueError):
            return _failure(ErrorCode.INVALID_INPUT, PREFIX + "error.query")
        return Result(ResultStatus.OK, data, verification=Verification.UNVERIFIED, revision=revision)

    def _need(self, scope):
        return self._store.refresh_plan((scope,)).items[0].need

    def _build(self, query, allowed, scopes, cancelled):
        filters = query.filters
        if set(filters) - {"kind", "base", "other"}:
            raise ValueError("unknown filter")
        kind = ReportKind(filters.get("kind"))
        if kind in SAVE_KINDS:
            raise ValueError("save reports are made from save folders")
        graph = graph_for(self._store, allowed, cancelled)
        used = scopes
        if kind is ReportKind.COMPARE:
            used = tuple(s for wanted in (filters.get("base"), filters.get("other")) for s in scopes if str(s.ref.source_id) == wanted)
            if len(used) != 2 or used[0] is used[1]:
                raise LookupError("two different sources required")
            if any(not self._store.list_refs(source_id=s.ref.source_id) for s in used):
                raise LookupError("a source without loaded data")
            sections = self._compare(graph, used, query.language, allowed, cancelled)
        elif kind is ReportKind.STATUS:
            sections = self._status(graph, scopes)
        elif kind is ReportKind.RELATIONS:
            sections = self._links(graph, query.language, allowed)
        else:
            sections = self._checks(graph, scopes, query.language, allowed)
        return Report(kind, sections, tuple(_name(s.ref) for s in used), self._store.revision,
            datetime.now(timezone.utc).isoformat(timespec="seconds"), self._relations._incomplete(graph), not graph.has_base)

    # -- current state -------------------------------------------------------------
    def _status(self, graph, scopes):
        sources, kinds, sizes = [], Counter(), Counter()
        for s in scopes:
            entries = self._store.list_inventory(s.ref.source_id)
            need = self._need(s)
            state = "ready" if need is RefreshNeed.READY else "old" if entries else "none"
            sources.append(ReportRow((_name(s.ref), len(entries), Size(sum(e.size_bytes for e in entries)),
                len(self._store.list_refs(source_id=s.ref.source_id)), Word("state." + state))))
            for e in entries:
                kinds[e.kind.value] += 1
                sizes[e.kind.value] += e.size_bytes
        records, names, shared = Counter(), Counter(), Counter()
        for key, refs in graph.nodes.items():
            records[key[1]] += len(refs)
        for (kind, _), keys in graph.by_name.items():
            names[kind] += 1
            shared[kind] += len(keys) > 1
        return (_section("sources", ("source", "files", "size", "records", "state"), sources),
            _section("types", ("type", "records", "names", "shared"),
                (ReportRow((Word("type." + k), n, names[k], shared[k])) for k, n in records.most_common()), 1),
            _section("files", ("kind", "files", "size"), (ReportRow((Word("kind." + k), n, Size(sizes[k]))) for k, n in kinds.most_common()), 1))

    # -- two sources -----------------------------------------------------------------
    def _compare(self, graph, scopes, language, allowed, cancelled):
        sides = []
        for s in scopes:
            side = {}
            for n, ref in enumerate(self._store.list_refs(source_id=s.ref.source_id)):
                if n % 256 == 0 and cancelled():
                    raise _Cancelled
                if ref.entity_type in SEPARATE:
                    continue
                snapshot = self._store.get(ref)
                # These ids are only unique inside their hero file.
                place = snapshot.related_files[0].path if ref.entity_type in IN_HERO_FILE and snapshot.related_files else ""
                side.setdefault((ref.entity_type, ref.data_id, place), []).append((ref, _fields(snapshot)))
            sides.append(side)
        base, other = sides
        counts, changed, added = {}, [], []
        for key in sorted({*base, *other}, key=lambda k: (k[0], k[1].casefold(), k)):
            held = counts.setdefault(key[0], [0, 0, 0, 0])      # different, only base, only other, same
            if key not in other:
                held[1] += 1
            elif key not in base:
                held[2] += 1
                added.append((key, other[key][0][0]))
            else:
                a, b = (sorted((f for _, f in side[key]), key=lambda f: repr(sorted(f.items(), key=repr))) for side in sides)
                if a == b:
                    held[3] += 1
                else:
                    held[0] += 1
                    fields = [k for k in dict.fromkeys(k for f in (*a, *b) for k in f) if [f.get(k) for f in a] != [f.get(k) for f in b]]
                    changed.append((key, other[key][0][0], fields))
        node = self._namer(graph, [r for _, r, *_ in (*changed[:MAX_ROWS], *added[:MAX_ROWS])], language, allowed)

        def line(key, ref, *more):
            found = node(ref) if ref in shown else None
            place = key[2].rsplit("/", 1)[-1].split(".")[0] if key[2] else ""
            return ReportRow((Word("type." + key[0]), (place + " · " if place else "") + (_clean(found.name) if found else key[1]), key[1], *more),
                (found.address or found.explore_address) if found else None)
        shown = {r for _, r, *_ in (*changed[:MAX_ROWS], *added[:MAX_ROWS])}
        return (_section("differences", ("type", "different", "only_base", "only_other", "same"),
                (ReportRow((Word("type." + k), *v)) for k, v in sorted(counts.items(), key=lambda x: (-x[1][0], x[0]))), 1),
            _section("changed", ("type", "name", "id", "fields"),
                (line(k, r, ", ".join(f for f in fields if f) or Word("whole")) for k, r, fields in changed)),
            _section("added", ("type", "name", "id"), (line(k, r) for k, r in added)))

    def _namer(self, graph, refs, language, allowed):
        keys = {(r.source_id, r.entity_type, r.data_id) for r in refs}
        names = self._relations._names(keys, language, allowed)
        return lambda ref: self._relations._node(graph, (ref.source_id, ref.entity_type, ref.data_id), names)

    # -- relations -------------------------------------------------------------------
    def _links(self, graph, language, allowed):
        edges = [e for es in graph.out.values() for e in es]
        statuses, kinds = Counter(e.status for e in edges), Counter(e.kind for e in edges)
        users = Counter({k: len({e.origin for e in es}) for k, es in graph.into.items()})
        top = [k for k, _ in sorted(users.items(), key=lambda x: (-x[1], x[0][1], x[0][2], str(x[0][0])))]
        names = self._relations._names(set(top[:MAX_ROWS]), language, allowed)
        rows = []
        for key in top[:MAX_ROWS]:
            found = self._relations._node(graph, key, names)
            rows.append(ReportRow((_clean(found.name), Word("type." + key[1]), users[key], found.source_label), found.explore_address))
        idle = Counter(k[1] for k in graph.nodes if k[1] in USED_BY_OTHERS and k not in graph.into)
        every = Counter(k[1] for k in graph.nodes)
        return (_section("link_status", ("status", "links"), (ReportRow((Word("status." + s.value.casefold()), n)) for s, n in statuses.most_common()), 1),
            _section("link_kinds", ("relation", "links"), (ReportRow((Word("kind_of." + k.value.casefold()), n)) for k, n in kinds.most_common()), 1),
            ReportSection("most_used", ("name", "type", "users", "source"), tuple(rows), len(top), 2),
            _section("unused", ("type", "unused", "names"), (ReportRow((Word("type." + t), idle[t], every[t])) for t in USED_BY_OTHERS if every[t]), 1))

    # -- checks ----------------------------------------------------------------------
    def _checks(self, graph, scopes, language, allowed):
        edges = [e for es in graph.out.values() for e in es if e.status in PROBLEM_STATUSES]
        counts, targets = Counter(e.status for e in edges), {}
        for e in edges:
            if e.status is LinkStatus.MISSING:
                targets.setdefault((e.target_type, e.target_id), []).append(e)
        order = sorted(targets.items(), key=lambda x: (-len(x[1]), x[0]))
        first = {es[0].origin for _, es in order[:MAX_ROWS]}
        names = self._relations._names(first, language, allowed)
        missing = []
        for (kind, data_id), es in order[:MAX_ROWS]:
            origin = self._relations._node(graph, es[0].origin, names)
            missing.append(ReportRow((data_id, Word("type." + kind), len(es), _clean(origin.name), es[0].file), origin.explore_address))
        twice = [(k, refs) for k, refs in graph.nodes.items() if len(refs) > 1 and k[1] not in LEVELED | IN_HERO_FILE]
        twice.sort(key=lambda x: (-len(x[1]), x[0][1], x[0][2]))
        names = self._relations._names({k for k, _ in twice[:MAX_ROWS]}, language, allowed)
        repeated = []
        for key, refs in twice[:MAX_ROWS]:
            found = self._relations._node(graph, key, names)
            repeated.append(ReportRow((_clean(found.name), Word("type." + key[1]), len(refs), found.source_label), found.explore_address))
        files = []
        for s in scopes:
            for path, state in self._store._db.execute("SELECT path,json_extract(parse_payload,'$.status') FROM files "
                    "WHERE source_id=? AND parse_payload IS NOT NULL AND json_extract(parse_payload,'$.status')!='OK' ORDER BY path", (str(s.ref.source_id),)):
                files.append(ReportRow((path, Word("read." + state.casefold()), _name(s.ref))))
        return (_section("problems", ("status", "links"), (ReportRow((Word("status." + s.value.casefold()), counts[s])) for s in PROBLEM_STATUSES), 1),
            ReportSection("missing", ("id", "type", "places", "first", "file"), tuple(missing), len(order), 2),
            ReportSection("repeated", ("name", "type", "definitions", "source"), tuple(repeated), len(twice), 2),
            _section("unread", ("file", "read", "source"), files))
