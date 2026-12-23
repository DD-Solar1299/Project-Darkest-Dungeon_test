"""Performance measurement of this program (SDD-V3-PERF-001 P0).

A run does the real scan, parse and index work again on an index of its own that is thrown away,
so the loaded index, the caches of other screens and every source file stay as they were. Work is
timed from outside through the injected scanner and parser; the numbers are what was observed on
this computer, never a target, a pass or a promise.
"""
import gc
import hashlib
from pathlib import Path
from time import perf_counter
from dd_viewer.backend.discovery.scanner import CLASSIFIER_VERSION
from dd_viewer.backend.index.store import PARSABLE, IndexStore
from dd_viewer.backend.services.analysis import process_usage as usage
from dd_viewer.backend.services.analysis.combat_simulation import index_for
from dd_viewer.backend.services.analysis.relation_explorer import _GRAPHS, _Cancelled, _failure, graph_for
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.modules import app_context
from dd_viewer.shared.contracts.query import PageRequest, Query
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.analysis_performance import (MAX_REPEATS, MEASURE_REVISION, SCOPE_RUN, SCOPE_SOURCES, Check, Group, Measure,
    MeasureState, Part, PerformanceReport, PerformanceSources, SourceLine, Unit)
from dd_viewer.shared.models.identity import RevisionContext
from dd_viewer.shared.models.inventory import ScanStatus
from dd_viewer.shared.models.parsed import ParseStatus
from dd_viewer.shared.models.refresh_plan import RefreshNeed
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {
    SCOPE_SOURCES: {"access": "read", "summary": "Sources a performance run can measure"},
    # Tier 2: a run repeats the real scan and index work and keeps the app's read worker busy meanwhile.
    SCOPE_RUN: {"access": "read", "tier": 2, "summary": 'Measure this program on chosen sources (slow; screens wait meanwhile). '
                'filters: {"sources": [source ids], "parts": ["index", "search", "cache"], "repeats": 1}'},
}
PREFIX = "alpha.analysis_performance."
SEARCHES = 10                   # ids looked up per repeat, spread evenly over the loaded records


class _TimedScanner:
    def __init__(self):
        self.inner, self.seconds = ScannerService(), 0.0

    def scan(self, *args, **kwargs):
        start = perf_counter()
        try:
            return self.inner.scan(*args, **kwargs)
        finally:
            self.seconds += perf_counter() - start


class _TimedParser:
    """Real parser; adds up time, size and outcome per file kind. ``calls`` is the cache miss count."""
    def __init__(self):
        self.inner, self.kinds, self.calls = ParserService(), {}, 0

    @property
    def cache_version(self):
        return self.inner.cache_version

    def parse(self, scope, entry):
        start = perf_counter()
        parsed = self.inner.parse(scope, entry)
        spent = perf_counter() - start
        self.calls += 1
        held = self.kinds.setdefault(entry.kind.value, {"seconds": 0.0, "files": 0, "bytes": 0, "ok": 0, "partial": 0, "failed": 0})
        held["seconds"] += spent
        held["files"] += 1
        held["bytes"] += entry.size_bytes
        held["ok" if parsed.status is ParseStatus.OK else "partial" if parsed.status is ParseStatus.PARTIAL else "failed"] += 1
        return parsed

    @property
    def seconds(self):
        return sum(k["seconds"] for k in self.kinds.values())


class _Series:
    """Collects one value per repeat for each measure, in first-seen order."""
    def __init__(self):
        self.held = {}

    def add(self, group, name, value, *, subject="", label="", unit=Unit.SECONDS, counts=(), state=None):
        if state is None:
            state = MeasureState.UNSUPPORTED if value is None else MeasureState.MEASURED
        values = () if value is None or state is not MeasureState.MEASURED else (value,)
        old = self.held.get((group, name, subject))
        if old is not None:
            values = old.values + values
            if MeasureState.FAILED in (old.state, state):
                state, values = MeasureState.FAILED, ()
        self.held[group, name, subject] = Measure(group, name, subject, label, unit, values, tuple(counts), state)

    def rows(self):
        order = list(Group)
        return tuple(sorted(self.held.values(), key=lambda m: order.index(m.group)))


def _records(store, source_id):
    """Every indexed record of one source without the index's own numbering."""
    digest = hashlib.sha256()
    for row in store._db.execute("SELECT data_type,data_id,payload FROM records WHERE source_id=? ORDER BY data_type,data_id,payload", (str(source_id),)):
        digest.update(repr(tuple(row)).encode())
    return digest.hexdigest()


def _name(ref):
    """Same words as the other analysis screens use for a source."""
    return ref.source_type.value + (" · " + ref.mod_id if ref.mod_id else "") + " · " + str(ref.source_id)[:8]


def _files(entries):
    digest = hashlib.sha256()
    for e in sorted(entries, key=lambda e: e.ref.path):
        digest.update(repr((e.ref.path, e.size_bytes, e.ref.fingerprint.digest if e.ref.fingerprint else None)).encode())
    return digest.hexdigest()


class PerformanceAnalysisService:
    def __init__(self, store):
        self._store = store

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        revision = RevisionContext(index_revision=self._store.revision)
        scopes = tuple(s for s in scopes if s.ref.source_id in allowed_sources)
        try:
            if query.scope == SCOPE_SOURCES:
                data = self._sources(scopes)
            elif query.scope == SCOPE_RUN:
                data = self._run(query, scopes, cancelled)
            else:
                return _failure(ErrorCode.INVALID_INPUT, PREFIX + "error.scope")
        except _Cancelled:
            return Result(ResultStatus.CANCELLED)
        except (TypeError, ValueError):
            return _failure(ErrorCode.INVALID_INPUT, PREFIX + "error.query")
        except LookupError:
            return _failure(ErrorCode.NOT_FOUND, PREFIX + "error.source_missing")
        return Result(ResultStatus.OK, data, verification=Verification.UNVERIFIED, revision=revision)

    def _ready(self, scope):
        return self._store.refresh_plan((scope,)).items[0].need is RefreshNeed.READY

    def _sources(self, scopes):
        out = []
        for s in scopes:
            entries = self._store.list_inventory(s.ref.source_id)
            out.append(SourceLine(str(s.ref.source_id), _name(s.ref), len(entries), sum(e.size_bytes for e in entries), self._ready(s)))
        return PerformanceSources(tuple(out))

    def _run(self, query, scopes, cancelled):
        filters = query.filters
        if set(filters) - {"sources", "parts", "repeats"}:
            raise ValueError("unknown filter")
        parts = tuple(p for p in Part if p.value in set(filters.get("parts") or ()))
        repeats = filters.get("repeats", 1)
        if not parts or set(filters["parts"]) - {p.value for p in Part} or type(repeats) is not int or not 1 <= repeats <= MAX_REPEATS:
            raise ValueError("parts and repeats required")
        wanted = tuple(filters.get("sources") or ())
        chosen = tuple(s for s in scopes if str(s.ref.source_id) in wanted)
        if not wanted or len(chosen) != len(set(wanted)):
            raise LookupError("source")
        series, checks, data = _Series(), [], []
        start_memory, start_read, start_cpu, start = usage.memory_bytes(), usage.read_bytes(), usage.cpu_seconds(), perf_counter()
        series.add(Group.MEMORY, "start", start_memory, unit=Unit.BYTES)
        for number in range(repeats):
            begin = perf_counter()
            if Part.INDEX in parts:
                found = self._index(chosen, series, cancelled)
                if number == 0:
                    data, more = found
                    checks += more
                gc.collect()
                series.add(Group.MEMORY, "released", usage.memory_bytes(), unit=Unit.BYTES)
            if Part.SEARCH in parts:
                more = self._search(chosen, series, query.language, cancelled)
                checks += more if number == 0 else ()
            if Part.CACHE in parts:
                self._cache(chosen, series, cancelled)
            series.add(Group.TOTAL, "run", perf_counter() - begin)
        wall = perf_counter() - start
        cpu = usage.cpu_seconds() - start_cpu
        series.add(Group.RESOURCE, "processor", cpu / wall if wall else None, unit=Unit.RATIO, counts=(("milliseconds", round(cpu * 1000)),))
        read = usage.read_bytes()
        series.add(Group.RESOURCE, "read", None if read is None or start_read is None else read - start_read, unit=Unit.BYTES)
        series.add(Group.RESOURCE, "graphics", None, unit=Unit.RATIO)
        self._storage(series)
        if not data:
            for s in chosen:
                entries = self._store.list_inventory(s.ref.source_id)
                data.append((str(s.ref.source_id), _name(s.ref), len(entries), sum(e.size_bytes for e in entries), _files(entries)))
        environment = usage.environment()
        environment.update(parser=str(ParserService().cache_version), classifier=str(CLASSIFIER_VERSION), index=str(self._store.revision))
        # The program, parser and index versions may differ: seeing what a new version changed is the point.
        conditions = {k: environment[k] for k in ("os", "os_build", "machine", "processor", "cores", "memory", "python")}
        conditions.update(measure=str(MEASURE_REVISION), parts=",".join(p.value for p in parts), repeats=str(repeats),
            data=hashlib.sha256(repr(sorted((d[0], d[4]) for d in data)).encode()).hexdigest())
        return PerformanceReport(tuple(environment.items()), tuple(conditions.items()), tuple(data), series.rows(), tuple(checks), repeats)

    # -- scan, parse, index (PERF-004, 005, 006, 008, 009, 012) ---------------------
    def _index(self, scopes, series, cancelled):
        store, data, checks = IndexStore(), [], []
        kinds, others = {}, {}
        try:
            for scope in scopes:
                source, label = str(scope.ref.source_id), _name(scope.ref)
                scanner, parser = _TimedScanner(), _TimedParser()
                service = IndexService(scanner, parser, store)
                begin = perf_counter()
                report, published = service.refresh(scope, expected_revision=scope.ref.source_revision, generation=0, cancelled=cancelled)
                spent = perf_counter() - begin
                if cancelled():
                    raise _Cancelled
                size = sum(e.size_bytes for e in report.entries)
                scanned = report.status is ScanStatus.SUCCEEDED
                counts = (("files", len(report.entries)), ("bytes", size), ("unreadable", len(report.diagnostics)), ("excluded", len(scope.exclusions)))
                series.add(Group.SCAN, "scan", scanner.seconds, subject=source, label=label, counts=counts,
                    state=None if scanned else MeasureState.FAILED)
                data.append((source, label, len(report.entries), size, _files(report.entries) if scanned else ""))
                for kind, held in parser.kinds.items():
                    total = kinds.setdefault(kind, dict.fromkeys(held, 0))
                    for k, v in held.items():
                        total[k] += v
                for e in report.entries:
                    if e.kind not in PARSABLE:
                        held = others.setdefault(e.kind.value, [0, 0])
                        held[0] += 1
                        held[1] += e.size_bytes
                parsable = sum(e.kind in PARSABLE for e in report.entries)
                failed = None if published else MeasureState.FAILED
                series.add(Group.INDEX, "full", spent, subject=source, label=label, state=failed,
                    counts=(("files", len(report.entries)), ("bytes", size), ("records", len(store.list_refs(source_id=scope.ref.source_id)))))
                if not published:
                    checks.append(Check("published", False, label))
                    continue
                series.add(Group.INDEX, "rest", max(0.0, spent - scanner.seconds - parser.seconds), subject=source, label=label)
                first = _records(store, scope.ref.source_id)
                again = _TimedParser()
                begin = perf_counter()
                _, published = IndexService(ScannerService(), again, store).refresh(scope, expected_revision=scope.ref.source_revision,
                    generation=1, cancelled=cancelled)
                spent = perf_counter() - begin
                if cancelled():
                    raise _Cancelled
                series.add(Group.INDEX, "unchanged", spent, subject=source, label=label, state=None if published else MeasureState.FAILED,
                    counts=(("files", len(report.entries)), ("parsed_again", again.calls)))
                series.add(Group.CACHE, "parsed_files", (parsable - again.calls) / parsable if parsable else None, subject=source, label=label, unit=Unit.RATIO,
                    counts=(("hit", parsable - again.calls), ("miss", again.calls), ("asked", parsable)), state=None if parsable else MeasureState.NO_DATA)
                checks.append(Check("same_index", first == _records(store, scope.ref.source_id) if published else None, label))
                if self._ready(scope):
                    # A file changed on disk since the last refresh also shows up here.
                    checks.append(Check("same_as_loaded", first == _records(self._store, scope.ref.source_id), label))
                if cancelled():
                    raise _Cancelled
            for kind, held in kinds.items():
                series.add(Group.PARSE, "parse", held["seconds"], subject=kind, counts=tuple((k, held[k]) for k in ("files", "bytes", "ok", "partial", "failed")))
            for kind, (files, size) in others.items():
                series.add(Group.PARSE, "other", None, subject=kind, counts=(("files", files), ("bytes", size)), state=MeasureState.NO_DATA)
            series.add(Group.MEMORY, "loaded", usage.memory_bytes(), unit=Unit.BYTES)
        finally:
            store.close()
        return data, checks

    # -- search and filter on the loaded index (PERF-007) ------------------------------
    def _search(self, scopes, series, language, cancelled):
        ready = tuple(s.ref.source_id for s in scopes if self._ready(s))
        refs = [r for s in ready for r in self._store.list_refs(source_id=s)]
        if not refs:
            for name in ("exact", "part", "filter"):
                series.add(Group.SEARCH, name, None, state=MeasureState.NO_DATA)
            return ()
        picked = [refs[i * len(refs) // SEARCHES] for i in range(SEARCHES)] if len(refs) > SEARCHES else refs
        service, checks = IndexService(ScannerService(), ParserService(), self._store), []

        def timed(name, queries, call):
            spent, results = 0.0, []
            for q in queries:
                if cancelled():
                    raise _Cancelled
                begin = perf_counter()
                results.append(call(q))
                spent += perf_counter() - begin
            series.add(Group.SEARCH, name, spent / len(queries), counts=(("asked", len(queries)), ("records", len(refs))))
            return results
        ask = lambda text, mode: Query("GLOBAL", language, text=text, filters={"field": "data_id", "match_mode": mode}, page_request=PageRequest(100))
        find = lambda q: service.search(q, allowed_sources=ready)
        exact = timed("exact", [ask(r.data_id, "exact") for r in picked], find)
        folded = [r.data_id.casefold() for r in refs]
        wrong = sum(1 for r, held in zip(picked, exact) if held.data is None or
            len(held.data.items) != min(100, folded.count(r.data_id.casefold())))
        checks.append(Check("search_found", wrong == 0, f"{len(picked) - wrong}/{len(picked)}"))
        timed("part", [ask(r.data_id[:3], "contains") for r in picked], find)
        kinds = sorted({r.entity_type for r in refs})
        pages = timed("filter", [Query(k, language, source_filter=ready, page_request=PageRequest(500)) for k in kinds], service.query)
        have = {k: sum(r.entity_type == k for r in refs) for k in kinds}
        wrong = sum(1 for k, held in zip(kinds, pages) if held.data is None or len(held.data.items) != min(500, have[k]))
        checks.append(Check("filter_found", wrong == 0, f"{len(kinds) - wrong}/{len(kinds)}"))
        return checks

    # -- the screens' shared results: built once, then reused (PERF-008) -------------------
    def _cache(self, scopes, series, cancelled):
        ready = tuple(s.ref.source_id for s in scopes if self._ready(s))
        if not ready:
            for name in ("relations", "combat"):
                series.add(Group.CACHE, name + "_first", None, state=MeasureState.NO_DATA)
            return
        view = _View(self._store)       # own key, so the graph other screens hold is neither used nor dropped
        try:
            for name, build in (("relations", lambda: graph_for(view, ready, cancelled)),
                    ("combat", lambda: index_for(view, graph_for(view, ready, cancelled), cancelled))):
                for step in ("first", "again"):
                    begin = perf_counter()
                    build()
                    series.add(Group.CACHE, f"{name}_{step}", perf_counter() - begin)
        finally:
            _GRAPHS.pop(view, None)

    # -- app data folder: what is kept and what can be made again (PERF-008) ------------------
    def _storage(self, series):
        root = app_context().app_root
        if root is None or not Path(root).is_dir():
            series.add(Group.STORAGE, "user_data", None, unit=Unit.BYTES, state=MeasureState.NO_DATA)
            return
        try:
            sizes = [p.lstat().st_size for p in Path(root).rglob("*") if p.is_file() and not p.is_symlink()]
        except OSError:
            series.add(Group.STORAGE, "user_data", None, unit=Unit.BYTES, state=MeasureState.FAILED)
            return
        series.add(Group.STORAGE, "user_data", sum(sizes), unit=Unit.BYTES, counts=(("files", len(sizes)),))


class _View:
    """The loaded index under another identity: same reads, separate derived results."""
    def __init__(self, store):
        self._store = store

    def __getattr__(self, name):
        return getattr(self._store, name)
