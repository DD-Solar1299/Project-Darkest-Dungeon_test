"""FA-08 round2 reproductions; owner implementation unchanged.

Strict xfails record unfixed owner defects, never product acceptance.
All fixtures are synthetic; actual game inputs remain local/read-only.
"""
from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

import pytest

from dd_viewer.backend.discovery import scanner
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.normalization.normalize import normalize
from dd_viewer.backend.parser.formats import parse_bytes
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.inventory import FileKind, ScanStatus, DeltaKind
from dd_viewer.shared.models.source_scope import SourceScope


def scope(root):
    return SourceScope(SourceRef(uuid4(), SourceType.LOCAL_MOD, uuid4(), 0,
                                SourceStatus.VALID), root)


@pytest.mark.xfail(strict=True, reason="FA08 scanner uses unstable Windows directory st_size; Data owner fix pending")
def test_directory_size_only_change_with_identical_names_is_not_content_change(tmp_path, monkeypatch):
    (tmp_path / 'plain.txt').write_bytes(b'synthetic')
    original = scanner.signature
    calls = 0

    def directory_observation(st):
        nonlocal calls
        calls += 1
        dev, ino, size, stamp = original(st)
        # scanner.signature is used only for enumerated directories here.
        # Actual read-only observation: identity/mtime/names stable, size 0 -> 4096.
        return dev, ino, 0 if calls == 1 else 4096, stamp

    monkeypatch.setattr(scanner, 'signature', directory_observation)
    result = scanner.scan(scope(tmp_path), generation=0)
    assert result.complete and result.status is ScanStatus.SUCCEEDED


@pytest.mark.parametrize('path,kind', [
    ('monsters/sample/sample.info.darkest', FileKind.DARKEST),
    ('scripts/starting_save/persist.upgrades.json', FileKind.JSON),
])
@pytest.mark.xfail(strict=True, reason="FA08 suffix-only classifier applies unrelated record schema; Data owner fix pending")
def test_nonhero_and_starting_save_do_not_use_hero_or_upgrade_definition_schema(path, kind):
    assert scanner.classify(path)[0] is kind


def test_observed_directory_identity_change_still_prevents_publication(tmp_path, monkeypatch):
    (tmp_path / 'plain.txt').write_bytes(b'synthetic')
    original = scanner.signature
    calls = 0

    def changed_identity(st):
        nonlocal calls
        calls += 1
        dev, ino, size, stamp = original(st)
        return dev, ino + (calls > 1), size, stamp

    monkeypatch.setattr(scanner, 'signature', changed_identity)
    result = scanner.scan(scope(tmp_path), generation=0)
    assert not result.complete and result.status is ScanStatus.PARTIAL
    assert any(d.startswith('directory changed:') for d in result.diagnostics)


@pytest.mark.parametrize('raw,kind', [
    (b'{"buffs":[{"id":"same","amount":1},{"id":"same","amount":2}]}', FileKind.BUFF),
    (b'effect: .name "one".target "target"', FileKind.EFFECT),
    (b'\xff\x8e\x00synthetic-opaque', FileKind.TRINKET),
])
def test_incomplete_normalization_is_not_silently_accepted(raw, kind):
    ref = FileRef('test.bin', source=SourceType.LOCAL_MOD, source_id=uuid4(), exists=True)
    parsed = parse_bytes(ref, kind, raw)
    report = normalize(parsed)
    assert not report.complete and not report.candidates and report.diagnostics


def test_scan_partial_stops_before_parser_and_store_publication(tmp_path):
    source = scope(tmp_path)
    complete = scanner.scan(source, generation=0)
    partial = replace(complete, status=ScanStatus.PARTIAL, complete=False,
                      diagnostics=('directory changed:synthetic',))
    events = []
    scan_adapter = SimpleNamespace(scan=lambda *a, **k: partial)
    parser = SimpleNamespace(parse=lambda *a, **k: events.append('parse'))
    store = IndexStore()
    original = store.publish
    store.publish = lambda *a, **k: (events.append('publish'), original(*a, **k))[1]
    try:
        report, published = IndexService(scan_adapter, parser, store).refresh(
            source, expected_revision=0, generation=0)
        assert report is partial and not published and not events
        assert store.revision == 0
    finally:
        store.close()


def test_complete_scan_with_duplicate_buff_retains_last_good_index(tmp_path):
    path = tmp_path / 'sample.buffs.json'
    path.write_bytes(b'{"buffs":[{"id":"one","amount":1}]}')
    source = scope(tmp_path)
    store = IndexStore()
    service = IndexService(ScannerService(), ParserService(), store)
    try:
        report, published = service.refresh(source, expected_revision=0, generation=0)
        assert report.complete and published
        revision = store.revision
        inventory = store.list_inventory(source.ref.source_id)
        path.write_bytes(b'{"buffs":[{"id":"same","amount":1},{"id":"same","amount":2}]}')
        report, published = service.refresh(source, expected_revision=0, generation=1)
        assert report.complete and not published
        assert store.revision == revision
        assert store.list_inventory(source.ref.source_id) == inventory
    finally:
        store.close()
