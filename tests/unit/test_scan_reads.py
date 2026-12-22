"""Scanning reads several files at once and hands resource bytes on instead of reading them twice."""
import threading
import pytest
from dd_viewer.backend.discovery import scanner
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.resources.metadata import observe_bytes, observe_entry
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.resource_browser import ResourceBrowserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.inventory import ScanStatus
from tests.unit.test_catalog import put, scope
from tests.unit.test_resource_browser import atlas, fill_base, png, skel


@pytest.fixture
def source(tmp_path):
    made = scope(tmp_path / "base", SourceType.BASE_GAME)
    fill_base(made.root)
    return made


def test_observed_bytes_match_a_second_read_and_order_is_kept(source):
    seen = {}
    report = scanner.scan(source, generation=0, observe=lambda entry, raw: seen.update({entry.ref.path: observe_bytes(entry.ref, raw)}))
    assert report.status is ScanStatus.SUCCEEDED and report.entries == scanner.scan(source, generation=0).entries
    resources = [e for e in report.entries if e.kind is scanner.FileKind.RESOURCE]
    assert resources and set(seen) == {e.ref.path for e in resources}
    assert all(seen[e.ref.path] == observe_entry(source, e) for e in resources)


def test_index_opens_a_resource_once(source, monkeypatch):
    opened, real = [], scanner.digest_checked
    monkeypatch.setattr(scanner, "digest_checked", lambda root, path, **k: opened.append(path) or real(root, path, **k))
    monkeypatch.setattr("dd_viewer.backend.services.common.index.observe_entry", lambda *_: pytest.fail("read twice"))
    store = IndexStore()
    try:
        assert IndexService(ScannerService(), ParserService(), store).refresh(source, expected_revision=0, generation=0)[1]
        assert len(opened) == len(set(opened)) == len(store.list_inventory(source.ref.source_id))
    finally:
        store.close()


def test_cancel_and_unreadable_file(source, monkeypatch):
    stop = threading.Event()
    real = scanner.digest_checked

    def slow(root, path, **kwargs):
        stop.set()
        return real(root, path, **kwargs)

    monkeypatch.setattr(scanner, "digest_checked", slow)
    assert scanner.scan(source, generation=0, cancelled=stop.is_set).status is ScanStatus.CANCELLED

    def broken(root, path, **kwargs):
        if path == "readme":
            raise PermissionError(path)
        return real(root, path, **kwargs)

    monkeypatch.setattr(scanner, "digest_checked", broken)
    report = scanner.scan(source, generation=0)
    assert report.status is ScanStatus.PARTIAL and report.diagnostics == ("entry unavailable:readme",)
    assert not [t for t in threading.enumerate() if t.name.startswith("scan")]


def test_other_spine_2_1_builds_are_not_flagged(source):
    put(source.root, "monsters/m/fx/m.skel", skel(b"2.1.08"))
    put(source.root, "monsters/m/fx/m.atlas", atlas("m.png"))
    put(source.root, "monsters/m/fx/m.png", png(8, 8, 2))
    store = IndexStore()
    try:
        assert IndexService(ScannerService(), ParserService(), store).refresh(source, expected_revision=0, generation=0)[1]
        page = ResourceBrowserService(store).list(Query("resource.list", "english"), sources=((source.ref.source_id, "game"),)).data
        issues = {r.path: r.issue for r in page.rows}
        assert issues["monsters/m/fx/m.skel"] is None and issues["fx/old/old.skel"] == "UNSUPPORTED_VERSION"
    finally:
        store.close()
