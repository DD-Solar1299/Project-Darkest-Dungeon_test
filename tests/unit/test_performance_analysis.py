"""Performance measurement over real files: what is counted, what stays untouched, what is comparable."""
from dataclasses import replace
import json
import shutil
import pytest
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.analysis import process_usage
from dd_viewer.backend.services.analysis.performance_analysis import PerformanceAnalysisService
from dd_viewer.backend.services.analysis.relation_explorer import _GRAPHS
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.settings.performance_history_storage import PerformanceHistoryStorage
from dd_viewer.modules import AppContext, app_context, set_app_context
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_performance import SCOPE_RUN, SCOPE_SOURCES, MeasureState, Part, compare
from tests.unit.test_balance_analysis import fill
from tests.unit.test_catalog import put, scope


@pytest.fixture
def loaded(tmp_path):
    held = app_context()
    set_app_context(AppContext(tmp_path / "app"))
    store, sc = IndexStore(), scope(tmp_path / "base")
    fill(sc.root)
    assert IndexService(ScannerService(), ParserService(), store).refresh(sc, expected_revision=0, generation=0)[1]
    yield store, sc
    set_app_context(held)


def measure(store, scopes, parts=tuple(p.value for p in Part), repeats=1, cancelled=lambda: False, **more):
    filters = {"sources": tuple(str(s.ref.source_id) for s in scopes), "parts": parts, "repeats": repeats, **more}
    return PerformanceAnalysisService(store).read(Query(SCOPE_RUN, "english", filters=filters),
        allowed_sources=tuple(s.ref.source_id for s in scopes), scopes=scopes, cancelled=cancelled)


def by_name(report):
    return {(m.group.value, m.name, m.subject): m for m in report.measures}


def test_counts_and_results_match_the_real_files(loaded):
    store, sc = loaded
    before, revision = {p: p.read_bytes() for p in sc.root.rglob("*") if p.is_file()}, store.revision
    report = measure(store, (sc,), repeats=3).data
    found, source = by_name(report), str(sc.ref.source_id)
    scan = found["scan", "scan", source]
    assert len(scan.values) == 3 and dict(scan.counts)["files"] == len(before) and dict(scan.counts)["bytes"] == sum(map(len, before.values()))
    parsed = [m for m in report.measures if m.name == "parse"]
    assert sum(dict(m.counts)["files"] for m in parsed) == dict(found["cache", "parsed_files", source].counts)["asked"]
    assert found["cache", "parsed_files", source].values == (1.0,) * 3 and dict(found["index", "unchanged", source].counts)["parsed_again"] == 0
    assert [c.matched for c in report.checks] == [True] * len(report.checks)
    assert {c.name for c in report.checks} == {"same_index", "same_as_loaded", "search_found", "filter_found"}
    assert found["resource", "graphics", ""].state is MeasureState.UNSUPPORTED and not found["resource", "graphics", ""].values
    # nothing the user has is touched
    assert store.revision == revision and _GRAPHS.get(store) is None and not [k for k in _GRAPHS if k is not store and getattr(k, "_store", None) is store]
    assert before == {p: p.read_bytes() for p in sc.root.rglob("*") if p.is_file()}


def test_changed_file_shows_as_not_the_loaded_index(loaded):
    store, sc = loaded
    file = next(sc.root.rglob("*.buffs.json"))
    body = json.loads(file.read_text())
    body["buffs"].append({**body["buffs"][0], "id": "added_later"})
    file.write_text(json.dumps(body))
    checks = {c.name: c.matched for c in measure(store, (sc,), ("index",)).data.checks}
    assert checks == {"same_index": True, "same_as_loaded": False}


def test_an_index_that_fails_has_no_time(loaded, tmp_path):
    store, _ = loaded
    bad = scope(tmp_path / "bad")
    put(bad.root, "shared/buffs/a.buffs.json", b'{"buffs":[]}').unlink()
    shutil.rmtree(bad.root)                     # the folder went away after it was registered
    report = measure(store, (bad,)).data
    found, source = by_name(report), str(bad.ref.source_id)
    assert found["index", "full", source].state is MeasureState.FAILED and not found["index", "full", source].values
    assert ("published", False) in [(c.name, c.matched) for c in report.checks]
    assert found["search", "exact", ""].state is MeasureState.NO_DATA and found["cache", "relations_first", ""].state is MeasureState.NO_DATA


def test_stop_and_wrong_requests(loaded):
    store, sc = loaded
    assert measure(store, (sc,), cancelled=lambda: True).status is ResultStatus.CANCELLED
    left = iter(range(40))
    assert measure(store, (sc,), cancelled=lambda: next(left, None) is None).status is ResultStatus.CANCELLED
    for bad in (dict(parts=()), dict(parts=("game",)), dict(repeats=0), dict(repeats=6), dict(target=1)):
        assert measure(store, (sc,), **bad).status is ResultStatus.ERROR
    assert measure(store, ()).errors[0].message_key.endswith("source_missing")
    line = PerformanceAnalysisService(store).read(Query(SCOPE_SOURCES, "english"), allowed_sources=(sc.ref.source_id,), scopes=(sc,)).data.sources[0]
    assert line.ready and line.files and str(sc.root) not in repr(line)


def test_numbers_of_this_process():
    values = process_usage.memory_bytes(), process_usage.total_memory(), process_usage.read_bytes()
    assert all(v is None or v > 0 for v in values)
    import sys
    if sys.platform == "win32" or sys.platform.startswith("linux"):
        assert None not in values and values[0] < values[1]


def test_history_and_comparison(tmp_path):
    storage = PerformanceHistoryStorage(tmp_path)
    body = {"environment": {"program": "1"}, "conditions": {"os": "x", "data": "1"}, "data": [], "checks": [],
        "measures": {"a": [1.0, 3.0, 2.0], "b": [1.0], "gone": [1.0]}}
    old = storage.save(" first  run ", body)
    storage.save("first run", body)
    assert [r["name"] for r in storage.list()] == ["first run"] * 2 and storage.load_errors == 0
    new = {**body, "measures": {"a": [2.5, 5.0, 4.0], "b": [2.0], "new": [1.0]}}
    blocked, found = compare(old, new)
    found = {d.key: d for d in found}
    assert not blocked and found["a"].ratio == 1.0 and found["a"].overlap and not found["b"].overlap and found["gone"].ratio is None
    assert compare(old, {**new, "conditions": {"os": "y", "data": "1"}}) == (("os",), ())
    assert compare({**old, "conditions": {"os": ""}}, {**new, "conditions": {"os": ""}})[0] == ("os",)     # unknown is not "equal"
    file = next((tmp_path / "analysis" / "performance").glob("*.json"))
    file.write_bytes(file.read_bytes().replace(b"1.0", b"9.0"))
    assert len(storage.list()) == 1 and storage.load_errors == 1 and file.exists()
    with pytest.raises(ValueError):
        storage.save(" ", body)
