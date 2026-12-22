"""Data relation explorer service (SDD-V3-DRE-001, P0 scope: DRE-001~004, 006, 008, 009, 011).

Reads committed index records only. Links come from references declared in the definition
files (index claims), plus three facts the parsed records already state: hero parts defined in
the hero's own file, trinket class limits and incompatible quirks. Nothing is linked because
names look alike, and no override winner or execution order is decided here.

One entry point, ``read(query, ...)``, dispatches on Query.scope:
  analysis.relations.search    text, filters type
  analysis.relations.explore   filters type, id, [source], direction, depth, [kinds], [statuses]
  analysis.relations.problems  [filters statuses]
"""
import re
from collections import Counter, deque
from dataclasses import dataclass
from weakref import WeakKeyDictionary
from dd_viewer.shared.contracts.query import ResolutionKind
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.analysis_relations import (DEFAULT_DEPTH, MAX_DEPTH, MAX_ITEMS, MAX_ROWS, MAX_TEXT,
    SCOPE_EXPLORE, SCOPE_PROBLEMS, SCOPE_SEARCH, LinkStatus, RelationKind, RelationNode, RelationProblem,
    RelationProblems, RelationRow, RelationSearch, RelationTree, RowMark)
from dd_viewer.shared.models.catalog import CATEGORY_BY_ENTITY, record_address
from dd_viewer.shared.models.identity import RevisionContext, SourceType
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {
    "analysis.relations.search": {"access": "read", "summary": "Find records to explore"},
    "analysis.relations.explore": {"access": "read", "summary": "Follow references from one record"},
    "analysis.relations.problems": {"access": "read", "summary": "List missing or ambiguous references and cycles"},
}

SKILLS = ("combat_skill", "combat_move_skill", "riposte_skill")
HERO_PARTS = frozenset((*SKILLS, "weapon", "armour", "hero_mode"))
LEVELED = HERO_PARTS | {"dungeon_mash", "dungeon_props", "upgrade_requirement"}   # several records per name are normal
K = RelationKind
_KIND = {("effect", "buff"): K.MODIFIER, ("effect", "effect"): K.TRIGGER, ("monster", "effect"): K.TRIGGER,
    ("hero_class", "effect"): K.TRIGGER, ("hero_class", "buff"): K.MODIFIER, ("trinket", "buff"): K.MODIFIER,
    ("quirk", "buff"): K.MODIFIER, ("disease", "buff"): K.MODIFIER, ("trinket", "trinket_set"): K.REFERENCE,
    ("weapon", "upgrade_requirement"): K.REQUIREMENT, ("armour", "upgrade_requirement"): K.REQUIREMENT,
    ("town_building", "upgrade_tree"): K.REFERENCE, ("party_definition", "hero_class"): K.REQUIREMENT,
    ("town_event", "hero_class"): K.REFERENCE, ("dungeon_mash", "monster"): K.REFERENCE,
    ("dungeon_props", "curio"): K.REFERENCE, ("curio_prop", "curio"): K.REFERENCE, ("curio", "item"): K.INTERACTION,
    ("monster", "monster"): K.REFERENCE, **{(s, "effect"): K.TRIGGER for s in SKILLS}}
PROBLEM_STATUSES = (LinkStatus.MISSING, LinkStatus.AMBIGUOUS, LinkStatus.CROSS_SOURCE)


@dataclass(slots=True)
class _Edge:
    origin: tuple
    target_type: str
    target_id: str
    kind: RelationKind
    file: str
    span: str
    count: int = 1
    status: LinkStatus = LinkStatus.UNKNOWN
    targets: tuple = ()


def _place(file, span):
    """Reading order of a declaration: numbers inside the span compare as numbers."""
    return file, tuple(int(x) for x in re.findall(r"[0-9]+", span)), span


class _Cancelled(Exception):
    pass


def _failure(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.RELATION, Severity.ERROR, key),))


class _Graph:
    """All links of the allowed sources at one index revision."""

    def __init__(self, store, allowed, cancelled):
        self.revision = store.revision
        self.nodes = {}                 # key -> [RecordRef, ...]
        self.by_name = {}               # (type, id) -> [key, ...]
        self.out, self.into = {}, {}
        self.definitions = {}           # effect and buff refs -> snapshot, so the system explorer need not read them again
        self.incomplete = {s for s in allowed if store.resolve("buff", "\0", s).kind is ResolutionKind.UNKNOWN}
        self.has_base = False
        alias = {}                      # (type, written name) -> [key, ...]
        heroes, parts, edges = {}, [], {}

        def add(origin, target_type, target_id, kind, file, span):
            slot = (origin, target_type, target_id, kind)
            if slot in edges:
                edge = edges[slot]
                edge.count += 1
                if _place(file, span) < _place(edge.file, edge.span):       # evidence = first declaration
                    edge.file, edge.span = file, span
            else:
                edges[slot] = _Edge(origin, target_type, target_id, kind, file, span)

        count = 0
        for sid in allowed:
            for ref in store.list_refs(source_id=sid):
                count += 1
                if count % 256 == 0 and cancelled():
                    raise _Cancelled
                key = (ref.source_id, ref.entity_type, ref.data_id)
                self.has_base = self.has_base or ref.source is SourceType.BASE_GAME
                if key not in self.nodes:
                    self.by_name.setdefault(key[1:], []).append(key)
                self.nodes.setdefault(key, []).append(ref)
                snapshot = store.get(ref)
                if snapshot is None:
                    continue
                if ref.entity_type in ("effect", "buff"):
                    self.definitions[ref] = snapshot
                parsed = snapshot.parsed_data
                path = snapshot.related_files[0].path if snapshot.related_files else ""
                for claim in store.claims(ref):
                    add(key, claim.target_type, claim.target_data_id,
                        _KIND.get((ref.entity_type, claim.target_type), K.UNKNOWN), claim.evidence.file_ref.path, claim.evidence.span)
                if ref.entity_type == "hero_class":
                    heroes[(sid, path)] = key
                elif ref.entity_type in HERO_PARTS:
                    parts.append((key, path, snapshot.evidence[0].span if snapshot.evidence else "file"))
                elif ref.entity_type == "monster" and parsed.get("species") and parsed["species"] != ref.data_id:
                    alias.setdefault(("monster", parsed["species"]), []).append(key)
                elif ref.entity_type == "curio_prop":
                    alias.setdefault(("curio", ref.data_id), []).append(key)
                elif ref.entity_type == "trinket":
                    for hero in parsed.get("class_ids") or ():
                        add(key, "hero_class", hero, K.RESTRICTION, path, parsed["span"] + ".hero_class_requirements")
                elif ref.entity_type in ("quirk", "disease"):
                    for other in parsed.get("incompatible_ids") or ():
                        add(key, "quirk", other, K.RESTRICTION, path, parsed["span"] + ".incompatible_quirks")
        for key, path, span in parts:
            hero = heroes.get((key[0], path))
            if hero is not None:
                add(hero, key[1], key[2], K.OWNERSHIP, path, span)
        self.types = tuple(sorted({k[1] for k in self.nodes}))
        for edge in edges.values():
            self._resolve(edge, alias)
            self.out.setdefault(edge.origin, []).append(edge)
            for target in edge.targets:
                self.into.setdefault(target, []).append(edge)
        for links in self.out.values():
            links.sort(key=lambda e: (_place(e.file, e.span), e.target_type, e.target_id))
        for links in self.into.values():
            links.sort(key=lambda e: (e.origin[1], e.origin[2].casefold(), str(e.origin[0])))

    def _resolve(self, edge, alias):
        types = ("quirk", "disease") if edge.target_type == "quirk" else (edge.target_type,)
        if edge.target_type == "upgrade_requirement":
            return                      # a code without its tree does not identify a requirement
        named = [k for t in types for k in self.by_name.get((t, edge.target_id), ())]
        same = [k for k in named if k[0] == edge.origin[0]]
        if same:
            exact = len(same) == 1 and (len(self.nodes[same[0]]) == 1 or same[0][1] in LEVELED)
            edge.status, edge.targets = (LinkStatus.RESOLVED if exact else LinkStatus.AMBIGUOUS), tuple(same)
            return
        written = alias.get((edge.target_type, edge.target_id), [])
        own = [k for k in written if k[0] == edge.origin[0]]
        if own:
            edge.status, edge.targets = LinkStatus.ALIAS, tuple(dict.fromkeys(own))
        elif named:
            edge.status, edge.targets = LinkStatus.CROSS_SOURCE, tuple(named)
        elif written:
            edge.status, edge.targets = LinkStatus.ALIAS, tuple(dict.fromkeys(written))
        elif self.incomplete or not self.has_base or not any(t in self.types for t in types):
            # A source not fully read, no original game to look in, or no definition of this kind read at all.
            edge.status = LinkStatus.UNKNOWN
        else:
            edge.status = LinkStatus.MISSING

    def cycles(self):
        """Groups of records that reach each other through RESOLVED links (iterative Tarjan)."""
        index, low, on, stack, found = {}, {}, set(), [], []
        succ = {k: tuple(dict.fromkeys(t for e in es if e.status is LinkStatus.RESOLVED for t in e.targets))
            for k, es in self.out.items()}
        for start in succ:
            if start in index:
                continue
            work = [(start, iter(succ[start]))]
            index[start] = low[start] = len(index)
            stack.append(start)
            on.add(start)
            while work:
                node, targets = work[-1]
                for t in targets:
                    if t not in index:
                        index[t] = low[t] = len(index)
                        stack.append(t)
                        on.add(t)
                        work.append((t, iter(succ.get(t, ()))))
                        break
                    if t in on:
                        low[node] = min(low[node], index[t])
                else:
                    work.pop()
                    if work:
                        low[work[-1][0]] = min(low[work[-1][0]], low[node])
                    if low[node] == index[node]:
                        group = []
                        while True:
                            member = stack.pop()
                            on.discard(member)
                            group.append(member)
                            if member == node:
                                break
                        if len(group) > 1 or node in succ.get(node, ()):
                            found.append(tuple(reversed(group)))
        return found


_GRAPHS = WeakKeyDictionary()           # store -> (stamp, graph); the analysis screens share the newest one


def graph_for(store, allowed, cancelled=lambda: False):
    stamp = (store.revision, allowed)
    held = _GRAPHS.get(store)
    if held is None or held[0] != stamp:
        _GRAPHS.pop(store, None)            # free the old graph before building the next
        held = _GRAPHS[store] = (stamp, _Graph(store, allowed, cancelled))
    return held[1]


class RelationExplorerService:
    scope_prefix = "analysis.relations"

    def __init__(self, store):
        self._store = store

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        handler = {SCOPE_SEARCH: self._search, SCOPE_EXPLORE: self._explore,
            SCOPE_PROBLEMS: self._problems}.get(getattr(query, "scope", None))
        if handler is None:
            return _failure(ErrorCode.UNSUPPORTED, "alpha.analysis.error.scope")
        if len(query.text or "") > MAX_TEXT:
            return _failure(ErrorCode.INVALID_INPUT, "alpha.analysis.error.query")
        allowed = tuple(dict.fromkeys(allowed_sources))
        if query.source_filter is not None:
            allowed = tuple(s for s in allowed if s in set(query.source_filter))
        try:
            graph = graph_for(self._store, allowed, cancelled)
            result = handler(graph, query, allowed)
        except _Cancelled:
            return Result(ResultStatus.CANCELLED)
        except (TypeError, ValueError):
            return _failure(ErrorCode.INVALID_INPUT, "alpha.analysis.error.query")
        if self._store.revision != graph.revision:
            return _failure(ErrorCode.STALE_REVISION, "alpha.analysis.error.changed")
        return result

    def _ok(self, data):
        return Result(ResultStatus.OK, data, verification=Verification.UNVERIFIED,
            revision=RevisionContext(index_revision=data.index_revision))

    # -- names and nodes ------------------------------------------------
    def _names(self, keys, language, allowed):
        patterns = {}
        for key in keys:
            category = CATEGORY_BY_ENTITY.get(key[1])
            pattern = category.name_for(key[2]) if category else "hero_class_name_" + key[2] if key[1] == "hero_class" else None
            if pattern:
                patterns[key] = pattern
        out = {}
        languages = tuple(dict.fromkeys(x.casefold() for x in (language, "english")))
        for sid in allowed:
            for lang in languages:
                texts = self._store.localization_texts(sid, lang, patterns.values())
                for key, pattern in patterns.items():
                    values = texts.get(pattern, ())
                    if len(values) == 1 and values[0].strip():
                        rank = (key[0] != sid, languages.index(lang))
                        if key not in out or rank < out[key][0]:
                            out[key] = (rank, values[0].strip())
        return {k: v[1] for k, v in out.items()}

    @staticmethod
    def _label(ref):
        return ref.source.value + (" · " + ref.source_mod_id if ref.source_mod_id else "") + " · " + str(ref.source_id)[:8]

    def _node(self, graph, key, names):
        refs = graph.nodes[key]
        category = CATEGORY_BY_ENTITY.get(key[1])
        address = record_address(category.category_id, key[2], key[0]) if category else \
            Address("hero.list").format() if key[1] == "hero_class" else None
        others = tuple(self._label(graph.nodes[k][0]) for k in graph.by_name[key[1:]] if k != key)
        return RelationNode(key[1], key[2], names.get(key, key[2]), refs[0], self._label(refs[0]), address, others)

    def _incomplete(self, graph):
        return tuple(sorted(str(s)[:8] for s in graph.incomplete))

    # -- search (DRE-011) -----------------------------------------------
    def _search(self, graph, query, allowed):
        wanted = query.filters.get("type")
        text = (query.text or "").strip().casefold()
        keys = [k for k in graph.nodes if wanted is None or k[1] == wanted]
        names = self._names(keys, query.language, allowed)
        found = [k for k in keys if not text or text in k[2].casefold() or text in names.get(k, "").casefold()]
        found.sort(key=lambda k: (text not in (k[2].casefold(), names.get(k, "").casefold()), names.get(k, k[2]).casefold(), k[1], str(k[0])))
        return self._ok(RelationSearch(tuple(self._node(graph, k, names) for k in found[:MAX_ITEMS]), len(found),
            graph.types, graph.revision))

    # -- explore (DRE-002~004, 006, 008) --------------------------------
    @staticmethod
    def _choice(filters, name, cls):
        """None = every value; an empty selection stays empty and matches nothing."""
        value = filters.get(name)
        return None if value is None else frozenset(cls(v) for v in value)

    def _explore(self, graph, query, allowed):
        f = query.filters
        direction = f.get("direction", "both")
        depth = f.get("depth", DEFAULT_DEPTH)
        if direction not in ("out", "in", "both") or type(depth) is not int or not 1 <= depth <= MAX_DEPTH:
            raise ValueError("direction or depth")
        kinds, statuses = self._choice(f, "kinds", RelationKind), self._choice(f, "statuses", LinkStatus)
        keys = [k for k in graph.by_name.get((f.get("type"), f.get("id")), ()) if f.get("source") in (None, str(k[0]))]
        if not keys:
            return _failure(ErrorCode.NOT_FOUND, "alpha.analysis.error.record_missing")
        keys.sort(key=lambda k: (graph.nodes[k][0].source is not SourceType.BASE_GAME, str(k[0])))
        root = keys[0]
        raw, limited = [], False
        for incoming in ((False,) if direction == "out" else (True,) if direction == "in" else (False, True)):
            part, hit = self._walk(graph, root, incoming, depth, MAX_ROWS - len(raw))
            offset = len(raw)
            raw.extend((p + offset if p >= 0 else -1, *rest) for p, *rest in part)
            limited = limited or hit
        keep, matches = set(), set()
        for i, row in enumerate(raw):
            edge = row[4]
            if (kinds is None or edge.kind in kinds) and (statuses is None or edge.status in statuses):
                matches.add(i)
                while i >= 0 and i not in keep:
                    keep.add(i)
                    i = raw[i][0]
        names = self._names({row[3] for i, row in enumerate(raw) if i in keep and row[3]} | {root}, query.language, allowed)
        index, rows = {-1: -1}, []
        for i, (parent, level, incoming, key, edge, mark, confirmed) in enumerate(raw):
            if i not in keep:
                continue
            index[i] = len(rows)
            node = self._node(graph, key, names) if key else RelationNode(edge.target_type, edge.target_id, edge.target_id)
            rows.append(RelationRow(index[parent], level, incoming, node, edge.kind, edge.status, mark, confirmed,
                i in matches, edge.file, edge.span, edge.count))
        shown = [r for r in rows if r.matches]
        unlinked = sum(r.node.ref is None for r in shown)
        # Count records, not rows: one record can be reached through several references.
        level, sure = {}, set()
        for r in shown:
            if r.node.ref is not None:
                key = (r.incoming, r.node.ref.source_id, r.node.entity_type, r.node.data_id)
                level[key] = min(level.get(key, r.depth), r.depth)
                if r.confirmed:
                    sure.add(key)
        return self._ok(RelationTree(self._node(graph, root, names), tuple(rows), depth,
            sum(v == 1 for v in level.values()), sum(v > 1 for v in level.values()), len(level) - len(sure),
            unlinked, len(raw) - len(rows), sum(row[5] is RowMark.DEPTH_LIMIT for row in raw), limited,
            self._incomplete(graph), not graph.has_base, graph.revision))

    @staticmethod
    def _links(graph, key, incoming):
        """(edge, neighbour key or None) pairs of one record."""
        if incoming:
            return [(e, e.origin) for e in graph.into.get(key, ())]
        return [(e, t) for e in graph.out.get(key, ()) for t in (e.targets or (None,))]

    def _walk(self, graph, root, incoming, depth, room):
        """Breadth-first so each record is opened at its shortest distance; returned in tree order."""
        rows, children, queue, opened, limited = [], {}, deque([(-1, root, 0, True)]), {root}, False
        while queue and not limited:
            parent, key, level, confirmed = queue.popleft()
            for edge, other in self._links(graph, key, incoming):
                if len(rows) >= room:
                    limited = True
                    break
                sure = confirmed and edge.status is LinkStatus.RESOLVED
                mark = RowMark.NONE
                if other is not None:
                    step, on_path = parent, other == root
                    while step >= 0 and not on_path:
                        on_path, step = rows[step][3] == other, rows[step][0]
                    if on_path:
                        mark = RowMark.CYCLE
                    elif other in opened:
                        mark = RowMark.SEEN
                    elif level + 1 >= depth:
                        mark = RowMark.DEPTH_LIMIT if self._links(graph, other, incoming) else RowMark.NONE
                    else:
                        opened.add(other)
                        queue.append((len(rows), other, level + 1, sure))
                children.setdefault(parent, []).append(len(rows))
                rows.append((parent, level + 1, incoming, other, edge, mark, sure))
        order, stack = [], list(reversed(children.get(-1, ())))
        while stack:
            i = stack.pop()
            order.append(i)
            stack.extend(reversed(children.get(i, ())))
        place = {old: new for new, old in enumerate(order)}
        return [(place.get(rows[i][0], -1), *rows[i][1:]) for i in order], limited

    # -- problems (DRE-009) ---------------------------------------------
    def _problems(self, graph, query, allowed):
        statuses = self._choice(query.filters, "statuses", LinkStatus)
        edges = [e for es in graph.out.values() for e in es if e.status in PROBLEM_STATUSES]
        counts = Counter(e.status for e in edges)
        text = (query.text or "").strip().casefold()
        edges = [e for e in edges if (statuses is None or e.status in statuses)
            and (not text or text in e.target_id.casefold() or text in e.origin[2].casefold())]
        edges.sort(key=lambda e: (PROBLEM_STATUSES.index(e.status), e.target_type, e.target_id.casefold(), e.origin[1], e.origin[2]))
        cycles = graph.cycles()
        shown, loops = edges[:MAX_ITEMS], cycles[:MAX_ITEMS]
        names = self._names({e.origin for e in shown} | {k for c in loops for k in c}, query.language, allowed)
        items = tuple(RelationProblem(self._node(graph, e.origin, names), e.target_type, e.target_id, e.kind, e.status,
            e.file, e.span, tuple(self._label(r) for t in e.targets for r in graph.nodes[t])) for e in shown)
        return self._ok(RelationProblems(items, len(edges), tuple((s, counts[s]) for s in PROBLEM_STATUSES),
            tuple(tuple(self._node(graph, k, names) for k in c) for c in loops), len(cycles),
            self._incomplete(graph), not graph.has_base, graph.revision))
