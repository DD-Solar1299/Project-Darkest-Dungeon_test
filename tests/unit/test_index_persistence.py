"""Synthetic I05 candidate storage/readback/migration; no product disk activation."""
from dataclasses import replace
import hashlib
import sqlite3
from uuid import uuid4

import pytest

from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint
from dd_viewer.backend.index.persistence import (
    APPLICATION_ID, SCHEMA_VERSION, InvalidIndexBackup, capture_index_backup,
    migrate_identity_checkpoint, restore_index_candidate, verify_index_backup,
)
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.shared.contracts.query import ResolutionKind
from dd_viewer.shared.models.identity import Fingerprint, SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.source_scope import SourceScope


def scope_at(root):
    root.mkdir()
    (root / "a.effects.darkest").write_bytes(b"effect: .name hit")
    st = root.stat()
    return SourceScope(SourceRef(uuid4(), SourceType.LOCAL_MOD, uuid4(), 0, SourceStatus.CANDIDATE),
                       root, root_identity=(st.st_dev, st.st_ino))


def refresh(store, scope, generation):
    assert IndexService(ScannerService(), ParserService(), store).refresh(
        scope, expected_revision=0, generation=generation)[1]


def arguments(backup, **overrides):
    args = dict(expected_image_fingerprint=backup.image_fingerprint, checkpoint=backup.checkpoint,
                expected_checkpoint_fingerprint=backup.checkpoint_fingerprint,
                minimum_index_revision=backup.index_revision)
    args.update(overrides)
    return args


def digest(raw):
    return Fingerprint(hashlib.sha256(raw).hexdigest())


def test_index_image_disk_readback_restore_and_rescan(tmp_path):
    scope = scope_at(tmp_path / "source")
    store = IndexStore()
    recovered = None
    try:
        refresh(store, scope, 0)
        ref = store.resolve("effect", "hit", scope.ref.source_id).exact_ref
        assert ref is not None
        raw = (scope.root / "a.effects.darkest").read_bytes()
        backup = capture_index_backup(store)
        assert backup.schema_version == SCHEMA_VERSION
        assert dict(backup.table_counts)["identity_map"] == 1
        assert dict(backup.table_counts)["records"] == 1
        # Test-only filesystem owner, disjoint from synthetic source.
        path = tmp_path / "candidate.sqlite"
        path.write_bytes(backup.image)
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as readback:
            assert readback.execute("PRAGMA application_id").fetchone()[0] == APPLICATION_ID
            assert readback.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        persisted = path.read_bytes()
        assert verify_index_backup(persisted, **arguments(backup)) == backup.table_counts
        recovered = restore_index_candidate(persisted, **arguments(backup))
        assert recovered.revision == store.revision + 1
        assert recovered.resolve("effect", "hit", scope.ref.source_id).kind is ResolutionKind.UNKNOWN
        assert recovered.get(ref).metadata["stale"]
        refresh(recovered, scope, 1)
        assert recovered.resolve("effect", "hit", scope.ref.source_id).exact_ref == ref
        assert store.revision == backup.index_revision
        assert path.read_bytes() == persisted
        assert (scope.root / "a.effects.darkest").read_bytes() == raw
    finally:
        if recovered is not None:
            recovered.close()
        store.close()


@pytest.mark.parametrize("retire", [False, True])
def test_checkpoint_schema_v1_v2_migration_preserves_identity(tmp_path, retire):
    scope = scope_at(tmp_path / "source")
    store = IndexStore()
    recovered = None
    try:
        refresh(store, scope, 0)
        ref = store.resolve("effect", "hit", scope.ref.source_id).exact_ref
        if retire:
            store.retire(scope, expected_index_revision=store.revision, expected_generation=0)
        old = store.identity_checkpoint()
        assert old.schema_version == (2 if retire else 1)
        raw, fp = encode_checkpoint(old)
        migrated = migrate_identity_checkpoint(raw, expected_checkpoint_fingerprint=fp,
                                               minimum_index_revision=old.index_revision)
        assert migrated.index_revision == old.index_revision + 1
        assert dict(migrated.table_counts)["records"] == 0
        assert dict(migrated.table_counts)["identity_map"] == len(old.entries)
        recovered = restore_index_candidate(migrated.image, **arguments(migrated))
        new = recovered.identity_checkpoint()
        assert new.entries == old.entries and new.retired_source_ids == old.retired_source_ids
        if retire:
            with pytest.raises(ValueError, match="retired"):
                recovered.prepare(scope, 0)
        else:
            refresh(recovered, scope, 0)
            assert recovered.resolve("effect", "hit", scope.ref.source_id).exact_ref == ref
    finally:
        if recovered is not None:
            recovered.close()
        store.close()


def test_backup_rejects_pending_writer_corruption_and_old_revision(tmp_path):
    scope = scope_at(tmp_path / "source")
    store = IndexStore()
    try:
        refresh(store, scope, 0)
        backup = capture_index_backup(store)
        store.prepare(scope, 1)
        with pytest.raises(InvalidIndexBackup, match="pending"):
            capture_index_backup(store)
        store.abort(scope, 1)
        for image, args in (
            (backup.image + b"x", arguments(backup)),
            (backup.image, arguments(backup, minimum_index_revision=backup.index_revision + 1)),
        ):
            with pytest.raises(InvalidIndexBackup):
                restore_index_candidate(image, **args)
        different = IndexStore()
        try:
            other = capture_index_backup(different)
            with pytest.raises(InvalidIndexBackup, match="checkpoint mismatch"):
                restore_index_candidate(backup.image, **arguments(backup, checkpoint=other.checkpoint,
                    expected_checkpoint_fingerprint=other.checkpoint_fingerprint, minimum_index_revision=0))
        finally:
            different.close()
        assert store.revision == backup.index_revision
    finally:
        store.close()


@pytest.mark.parametrize("mutation", [
    "PRAGMA user_version=99",
    "CREATE TABLE unexpected(value TEXT)",
    "UPDATE records SET payload='{}'",
    "INSERT INTO index_meta VALUES(99)",
    "UPDATE identity_map SET tombstone=1",
])
def test_verified_digest_does_not_bypass_schema_content_validation(tmp_path, mutation):
    scope = scope_at(tmp_path / "source")
    store = IndexStore()
    modified = IndexStore()
    try:
        refresh(store, scope, 0)
        backup = capture_index_backup(store)
        modified._db.deserialize(backup.image)
        modified._db.execute(mutation)
        modified._db.commit()
        changed = modified._db.serialize()
        with pytest.raises(InvalidIndexBackup):
            verify_index_backup(changed, **arguments(backup, expected_image_fingerprint=digest(changed)))
        assert verify_index_backup(backup.image, **arguments(backup)) == backup.table_counts
    finally:
        modified.close()
        store.close()


def _snapshot_rows(store):
    """All derived and identity rows, excluding the intentionally stale source state."""
    return tuple((name, tuple(tuple(row) for row in store._db.execute("SELECT * FROM " + name + " ORDER BY rowid")))
                 for name in ("records", "files", "identity_map", "retired_sources", "localization_files",
                              "localization_entries", "resource_files", "search_values", "claim_targets", "index_meta"))


def test_late_sql_failure_rolls_back_all_publication_rows(tmp_path):
    scope = scope_at(tmp_path / "source")
    store = IndexStore()
    try:
        refresh(store, scope, 0)
        before = _snapshot_rows(store)
        original = store.identity_checkpoint()
        changed = b"effect: .name hit\neffect: .name extra"
        (scope.root / "a.effects.darkest").write_bytes(changed)
        # Fault after record/identity/search/file writes, just before revision publication.
        store._db.execute("CREATE TEMP TRIGGER fail_revision BEFORE UPDATE ON index_meta "
                          "BEGIN SELECT RAISE(ABORT, 'synthetic late failure'); END")
        with pytest.raises(sqlite3.IntegrityError, match="synthetic late failure"):
            refresh(store, scope, 1)
        assert _snapshot_rows(store) == before
        assert store.identity_checkpoint() == original
        assert tuple(store._db.execute("SELECT stale,pending FROM source_state").fetchone()) == (1, 0)
        store._db.execute("DROP TRIGGER fail_revision")
        assert capture_index_backup(store).index_revision == original.index_revision
        refresh(store, scope, 2)
        assert store.revision == original.index_revision + 1
        assert store.resolve("effect", "extra", scope.ref.source_id).exact_ref is not None
        assert (scope.root / "a.effects.darkest").read_bytes() == changed
    finally:
        store.close()


@pytest.mark.parametrize("reenter", [False, True])
def test_cancel_or_reentrant_write_after_transaction_started(tmp_path, reenter):
    scope = scope_at(tmp_path / "source")
    store = IndexStore()
    try:
        refresh(store, scope, 0)
        before = _snapshot_rows(store)
        (scope.root / "a.effects.darkest").write_bytes(b"effect: .name hit\neffect: .name extra")
        called = False
        def cancel():
            nonlocal called
            if store._db.in_transaction:
                called = True
                if reenter:
                    store.clear_derived()
                return True
            return False
        service = IndexService(ScannerService(), ParserService(), store)
        if reenter:
            with pytest.raises(RuntimeError, match="nested index write"):
                service.refresh(scope, expected_revision=0, generation=1, cancelled=cancel)
        else:
            assert not service.refresh(scope, expected_revision=0, generation=1, cancelled=cancel)[1]
        assert called
        assert _snapshot_rows(store) == before
        assert tuple(store._db.execute("SELECT stale,pending FROM source_state").fetchone()) == (1, 0)
        refresh(store, scope, 2)
    finally:
        store.close()


def test_recovery_requires_matching_current_identity_authority(tmp_path):
    a, b = scope_at(tmp_path / "a"), scope_at(tmp_path / "b")
    one, two = IndexStore(), IndexStore()
    try:
        refresh(one, a, 0)
        refresh(two, b, 0)
        first, foreign = capture_index_backup(one), capture_index_backup(two)
        assert first.index_revision == foreign.index_revision
        args = dict(authority_checkpoint=first.checkpoint, authority_fingerprint=first.checkpoint_fingerprint)
        with pytest.raises(InvalidIndexBackup, match="authority mismatch"):
            restore_index_candidate(foreign.image, **arguments(foreign), **args)
        with pytest.raises(InvalidIndexBackup, match="paired"):
            restore_index_candidate(first.image, **arguments(first), authority_checkpoint=first.checkpoint)
        recovered = restore_index_candidate(first.image, **arguments(first), **args)
        try:
            assert recovered.identity_checkpoint().entries == one.identity_checkpoint().entries
        finally:
            recovered.close()
        assert capture_index_backup(one).checkpoint == first.checkpoint
    finally:
        one.close()
        two.close()


def _disk_fixture(store, path, mode):
    """Test-only connection replacement; never a product path adapter."""
    db = sqlite3.connect(path, timeout=0)
    db.row_factory = sqlite3.Row
    db.create_function("dd_casefold", 1, str.casefold, deterministic=True)
    db.create_function("dd_hero_candidate", 1, lambda path: path.rsplit("/", 1)[-1][:-len(".info.darkest")], deterministic=True)
    db.execute("PRAGMA foreign_keys=ON")
    store._db.backup(db)
    assert db.execute("PRAGMA journal_mode=" + mode).fetchone()[0].upper() == mode
    store._db.close()
    store._db = db


@pytest.mark.parametrize("mode", ["DELETE", "WAL"])
def test_disk_writer_busy_and_reader_snapshot(tmp_path, mode):
    scope = scope_at(tmp_path / "source")
    store = IndexStore()
    peer = None
    try:
        refresh(store, scope, 0)
        path = tmp_path / "synthetic-index.sqlite"
        _disk_fixture(store, path, mode)
        before = _snapshot_rows(store)
        peer = sqlite3.connect(path, timeout=0)
        peer.execute("BEGIN IMMEDIATE")
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            store.prepare(scope, 1)
        peer.rollback()
        assert not store._db.in_transaction and _snapshot_rows(store) == before
        peer.execute("BEGIN")
        assert peer.execute("SELECT revision FROM index_meta").fetchone()[0] == 1
        (scope.root / "a.effects.darkest").write_bytes(b"effect: .name hit\neffect: .name extra")
        if mode == "DELETE":
            # Held reader prevents committing the writer. No partial state.
            with pytest.raises(sqlite3.OperationalError, match="locked"):
                refresh(store, scope, 1)
            assert _snapshot_rows(store) == before
            peer.rollback()
            refresh(store, scope, 1)
        else:
            refresh(store, scope, 1)
            assert peer.execute("SELECT revision FROM index_meta").fetchone()[0] == 1
            assert peer.execute("SELECT count(*) FROM records").fetchone()[0] == 1
            peer.rollback()
        assert peer.execute("SELECT revision FROM index_meta").fetchone()[0] == 2
        assert peer.execute("SELECT count(*) FROM records").fetchone()[0] == 2
        assert capture_index_backup(store).index_revision == 2
    finally:
        if peer is not None:
            peer.close()
        store.close()


@pytest.mark.parametrize("mode", ["DELETE", "WAL"])
def test_sqlite_process_exit_before_commit_keeps_previous_snapshot(tmp_path, mode):
    # A separate Python process uses raw SQLite, not product activation.
    import subprocess
    import sys
    scope = scope_at(tmp_path / "source")
    store = IndexStore()
    path = tmp_path / "crash.sqlite"
    try:
        refresh(store, scope, 0)
        backup = capture_index_backup(store)
        _disk_fixture(store, path, mode)
        before = _snapshot_rows(store)
    finally:
        store.close()
    command = """
import os, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.create_function('dd_casefold', 1, str.casefold, deterministic=True)
db.execute('PRAGMA foreign_keys=ON')
db.execute('BEGIN IMMEDIATE')
db.execute('DELETE FROM records')
db.execute('DELETE FROM files')
db.execute('DELETE FROM identity_map')
db.execute('UPDATE index_meta SET revision=revision+100')
os._exit(17)
"""
    child = subprocess.run([sys.executable, "-c", command, str(path)], timeout=20)
    assert child.returncode == 17
    reopened = sqlite3.connect(path)
    reopened.create_function("dd_casefold", 1, str.casefold, deterministic=True)
    try:
        assert tuple(reopened.execute("PRAGMA integrity_check")) == (("ok",),)
        assert reopened.execute("SELECT revision FROM index_meta").fetchone()[0] == backup.index_revision
        assert reopened.execute("SELECT count(*) FROM records").fetchone()[0] == 1
        assert reopened.execute("SELECT count(*) FROM identity_map").fetchone()[0] == 1
        actual = tuple((name, tuple(tuple(row) for row in reopened.execute("SELECT * FROM " + name + " ORDER BY rowid")))
                       for name, _ in before)
        assert actual == before
    finally:
        reopened.close()
