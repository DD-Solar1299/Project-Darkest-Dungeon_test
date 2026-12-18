"""Synthetic I05 differential publication and bounded search work, not a product SLA."""
from dataclasses import replace
from time import perf_counter
from uuid import uuid4

import pytest

from dd_viewer.backend.index.store import IndexStore, StaleCursor
from dd_viewer.backend.index.persistence import capture_index_backup, verify_index_backup
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.shared.contracts.query import Query, PageRequest, ResolutionKind
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.source_scope import SourceScope


def _scope(root):
    root.mkdir()
    st = root.stat()
    return SourceScope(SourceRef(uuid4(), SourceType.LOCAL_MOD, uuid4(), 0, SourceStatus.CANDIDATE),
                       root, root_identity=(st.st_dev, st.st_ino))


def _refresh(store, scope, generation):
    start = perf_counter()
    before = store._db.total_changes
    assert IndexService(ScannerService(), ParserService(), store).refresh(
        scope, expected_revision=0, generation=generation)[1]
    return store._db.total_changes - before, perf_counter() - start


def _rows(store, table):
    return tuple(sorted(tuple(row) for row in store._db.execute("SELECT * FROM " + table)))


def test_large_differential_refresh_and_search(tmp_path):
    scope = _scope(tmp_path / "source")
    # Independent definitions across files; full verified scan stays mandatory.
    for n in range(40):
        (scope.root / f"f{n:03}.effects.darkest").write_text(
            "".join(f"effect: .name effect_{n*50+j:05}\\n" for j in range(50)).replace("\\n", "\n"),
            encoding="utf-8")
    store = IndexStore()
    try:
        first, initial_time = _refresh(store, scope, 0)
        assert len(store.list_refs()) == 2000
        refs = {r.data_id:r for r in store.list_refs()}
        identities = store.identity_checkpoint().entries
        rows = {table:_rows(store, table) for table in ("records","files","identity_map","search_values","claim_targets")}
        same, unchanged_time = _refresh(store, scope, 1)
        assert same == 3  # prepare, source publish, revision; no derived row writes
        assert store.identity_checkpoint().entries == identities
        assert all(_rows(store, table) == value for table,value in rows.items())
        p = scope.root / "f000.effects.darkest"
        raw = p.read_text(encoding="utf-8")
        p.write_text(raw.replace("effect_00000", "effect_new00", 1), encoding="utf-8")
        changed, delta_time = _refresh(store, scope, 2)
        assert changed < first // 20
        assert store.resolve("effect","effect_00000",scope.ref.source_id).kind is ResolutionKind.MISSING
        assert store.resolve("effect","effect_new00",scope.ref.source_id).exact_ref is not None
        assert store.resolve("effect","effect_01999",scope.ref.source_id).exact_ref == refs["effect_01999"]
        assert next(e for e in store.identity_checkpoint().entries if e.record_id==refs["effect_00000"].record_id).tombstone
        q = Query("GLOBAL","english",(scope.ref.source_id,),text="effect_",page_request=PageRequest(100))
        sql = []
        store._db.set_trace_callback(sql.append)
        try:
            page, complete = store.search_page(q,allowed_sources=(scope.ref.source_id,))
        finally:
            store._db.set_trace_callback(None)
        assert complete and page.total == 2000 and len(page.items) == 100
        selects = sum(line.lstrip().upper().startswith("SELECT") for line in sql)
        assert selects <= 8
        next_page, complete = store.search_page(replace(q,page_request=PageRequest(100,page.next_cursor)),
                                                allowed_sources=(scope.ref.source_id,))
        assert complete and {x.record_ref.record_id for x in page.items}.isdisjoint(
                            {x.record_ref.record_id for x in next_page.items})
        _refresh(store, scope, 3)
        with pytest.raises(StaleCursor):
            store.search_page(replace(q,page_request=PageRequest(100,page.next_cursor)),allowed_sources=(scope.ref.source_id,))
        print(f"I05_SCALE records=2000 files=40 first_changes={first} unchanged_changes={same} "
              f"delta_changes={changed} search_selects={selects} first_s={initial_time:.6f} "
              f"unchanged_s={unchanged_time:.6f} delta_s={delta_time:.6f}")
    finally:
        store.close()


def test_localization_resource_and_relation_delta(tmp_path):
    scope = _scope(tmp_path / "source")
    effect = scope.root / "a.effects.darkest"
    effect.write_bytes(b"effect: .name hit .buff_ids buff1")
    loc = scope.root / "a.string_table.xml"
    loc.write_bytes('<root><language id="koreana"><entry id="a">시험</entry><entry id="a">둘</entry></language></root>'.encode())
    resource = scope.root / "a.atlas"
    resource.write_bytes(b"a.png\nsize: 16,8\n")
    store = IndexStore()
    try:
        _refresh(store, scope, 0)
        before = {table:_rows(store, table) for table in
                  ("localization_files","localization_entries","resource_files","claim_targets")}
        same, _ = _refresh(store, scope, 1)
        assert same == 3
        assert all(_rows(store, table)==rows for table,rows in before.items())
        old = store.resolve("effect","hit",scope.ref.source_id).exact_ref
        effect.write_bytes(b"effect: .name hit .buff_ids buff2")
        loc.write_bytes('<root><language id="koreana"><entry id="a">새 시험</entry></language></root>'.encode())
        resource.unlink()
        _refresh(store, scope, 2)
        new = store.resolve("effect","hit",scope.ref.source_id).exact_ref
        assert new.record_id == old.record_id and new.record_revision == old.record_revision + 1
        assert tuple(row[2] for row in _rows(store,"claim_targets")) == ("buff2",)
        assert len(_rows(store,"localization_entries")) == 1
        assert store.localization_snapshot(scope.ref.source_id).reports[0].entries[0].text == "새 시험"
        assert not _rows(store,"resource_files")
        backup = capture_index_backup(store)
        assert verify_index_backup(backup.image, expected_image_fingerprint=backup.image_fingerprint,
            checkpoint=backup.checkpoint, expected_checkpoint_fingerprint=backup.checkpoint_fingerprint,
            minimum_index_revision=backup.index_revision) == backup.table_counts
    finally:
        store.close()
