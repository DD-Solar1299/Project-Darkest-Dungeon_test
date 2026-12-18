"""Synthetic protected I05 adapter; real game and product storage never touched."""
from dataclasses import replace
from uuid import uuid4

import pytest

from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint
from dd_viewer.backend.index.protected_storage import (
    IsolatedIndexStorage, StorageConflict, StorageUncertain, reconcile_registration,
)
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.shared.contracts.query import ResolutionKind
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.registration import RegistrationSnapshot
from dd_viewer.shared.models.source_scope import SourceScope


def source(root):
    root.mkdir()
    (root / "a.effects.darkest").write_bytes(b"effect: .name hit")
    st = root.stat()
    return SourceScope(SourceRef(uuid4(), SourceType.LOCAL_MOD, uuid4(), 0, SourceStatus.CANDIDATE),
                       root, root_identity=(st.st_dev, st.st_ino))


def refresh(store, scope, generation):
    assert IndexService(ScannerService(), ParserService(), store).refresh(
        scope, expected_revision=scope.ref.source_revision, generation=generation)[1]


def authority(store):
    raw, fp = encode_checkpoint(store.identity_checkpoint())
    return dict(authority_checkpoint=raw, authority_fingerprint=fp)


def test_publish_cas_and_detached_recovery(tmp_path):
    a = source(tmp_path / "source")
    registration = RegistrationSnapshot(1, (a,))
    store = IndexStore()
    try:
        refresh(store, a, 0)
        raw = (a.root / "a.effects.darkest").read_bytes()
        original = store.resolve("effect", "hit", a.ref.source_id).exact_ref
        with IsolatedIndexStorage() as disk:
            first = disk.publish(store, registration, expected_current=None)
            assert disk.inspect(first) == first
            old_image = (disk._root / (str(first.generation) + ".sqlite")).read_bytes()
            with pytest.raises(StorageConflict, match="current receipt"):
                disk.publish(store, registration, expected_current=None)
            recovered, plan = disk.recover(first, registration, **authority(store))
            try:
                assert recovered.resolve("effect", "hit", a.ref.source_id).kind is ResolutionKind.UNKNOWN
                assert plan.index_revision == recovered.revision
                refresh(recovered, a, 1)
                assert recovered.resolve("effect", "hit", a.ref.source_id).exact_ref == original
                second = disk.publish(recovered, registration, expected_current=first)
                assert disk.inspect(second) == second
                assert (disk._root / (str(first.generation) + ".sqlite")).read_bytes() == old_image
                with pytest.raises(StorageConflict, match="current receipt"):
                    disk.inspect(first)
            finally:
                recovered.close()
            assert (a.root / "a.effects.darkest").read_bytes() == raw
    finally:
        store.close()


@pytest.mark.parametrize("kind", ["missing", "scope", "revision", "retirement"])
def test_registration_conflict_does_not_publish(tmp_path, kind):
    a = source(tmp_path / "source")
    store = IndexStore()
    try:
        refresh(store, a, 0)
        with IsolatedIndexStorage() as disk:
            good = RegistrationSnapshot(1, (a,))
            first = disk.publish(store, good, expected_current=None)
            if kind == "missing":
                bad = RegistrationSnapshot(2, ())
            elif kind == "scope":
                bad = RegistrationSnapshot(2, (replace(a, context=("different",)),))
            elif kind == "revision":
                bad = RegistrationSnapshot(2, (replace(a, ref=replace(a.ref, source_revision=1)),))
            else:
                bad = RegistrationSnapshot(2, (), (a.ref.source_id,))
            with pytest.raises(StorageConflict):
                disk.publish(store, bad, expected_current=first)
            assert disk.inspect(first) == first
            assert store.resolve("effect", "hit", a.ref.source_id).exact_ref is not None
    finally:
        store.close()


def test_recover_explicit_retirement_and_new_registered_source(tmp_path):
    a, b = source(tmp_path / "a"), source(tmp_path / "b")
    store = IndexStore()
    try:
        refresh(store, a, 0)
        with IsolatedIndexStorage() as disk:
            first = disk.publish(store, RegistrationSnapshot(1, (a,)), expected_current=None)
            current = RegistrationSnapshot(2, (b,), (a.ref.source_id,))
            recovered, plan = disk.recover(first, current, **authority(store))
            try:
                assert a.ref.source_id in recovered.identity_checkpoint().retired_source_ids
                assert recovered.identity_checkpoint().entries == store.identity_checkpoint().entries
                assert recovered.list_refs(source_id=a.ref.source_id) == ()
                with pytest.raises(ValueError, match="retired"):
                    recovered.prepare(a, 1)
                refresh(recovered, b, 0)
                new = disk.publish(recovered, current, expected_current=first)
                assert disk.inspect(new) == new
            finally:
                recovered.close()
            assert not store.identity_checkpoint().retired_source_ids
    finally:
        store.close()


@pytest.mark.parametrize("phase", ["after_image", "before_pointer", "after_pointer"])
def test_fault_preserves_old_generation_or_reports_uncertain(tmp_path, phase):
    a = source(tmp_path / "source")
    store = IndexStore()
    registration = RegistrationSnapshot(1, (a,))
    try:
        refresh(store, a, 0)
        with IsolatedIndexStorage() as disk:
            first = disk.publish(store, registration, expected_current=None)
            old = (disk._root / (str(first.generation) + ".sqlite")).read_bytes()
            refresh(store, a, 1)
            def fail(point):
                if point == phase:
                    raise OSError("synthetic storage failure")
            if phase == "after_pointer":
                with pytest.raises(StorageUncertain) as caught:
                    disk.publish(store, registration, expected_current=first, fault=fail)
                assert caught.value.previous == first
                with pytest.raises(StorageConflict):
                    disk.inspect(first)
                assert disk.inspect(caught.value.candidate) == caught.value.candidate
            else:
                with pytest.raises(OSError, match="synthetic"):
                    disk.publish(store, registration, expected_current=first, fault=fail)
                assert disk.inspect(first) == first
            assert (disk._root / (str(first.generation) + ".sqlite")).read_bytes() == old
    finally:
        store.close()


def test_busy_lease_and_corrupt_pointer_or_pair(tmp_path):
    a = source(tmp_path / "source")
    store = IndexStore()
    try:
        refresh(store, a, 0)
        registration = RegistrationSnapshot(1, (a,))
        with IsolatedIndexStorage() as disk:
            with disk._lease():
                with pytest.raises(StorageConflict, match="lease busy"):
                    disk.publish(store, registration, expected_current=None)
            first = disk.publish(store, registration, expected_current=None)
            path = disk._root / (str(first.generation) + ".identity")
            raw = path.read_bytes()
            path.write_bytes(raw + b"x")
            with pytest.raises(ValueError):
                disk.inspect(first)
            path.write_bytes(raw)
            assert disk.inspect(first) == first
            (disk._root / "current.json").write_bytes(b"broken")
            with pytest.raises(StorageConflict, match="invalid storage receipt"):
                disk.publish(store, registration, expected_current=None)
    finally:
        store.close()


def test_reject_lost_identity_and_overlapping_scratch(tmp_path):
    a = source(tmp_path / "source")
    store, foreign = IndexStore(), IndexStore()
    try:
        refresh(store, a, 0)
        registration = RegistrationSnapshot(1, (a,))
        with IsolatedIndexStorage() as disk:
            first = disk.publish(store, registration, expected_current=None)
            # A different index on the same registered source may mint another ID.
            refresh(foreign, a, 0)
            refresh(foreign, a, 1)
            with pytest.raises(StorageConflict, match="historical identity"):
                disk.publish(foreign, registration, expected_current=first)
            with pytest.raises(StorageConflict, match="overlaps"):
                disk.publish(store, RegistrationSnapshot(2, (replace(a, root=disk._root),)),
                             expected_current=first)
            assert disk.inspect(first) == first
    finally:
        store.close()


def test_missing_current_pointer_with_existing_generation_is_not_empty(tmp_path):
    a = source(tmp_path / "source")
    store = IndexStore()
    try:
        refresh(store, a, 0)
        registration = RegistrationSnapshot(1, (a,))
        with IsolatedIndexStorage() as disk:
            first = disk.publish(store, registration, expected_current=None)
            (disk._root / "current.json").unlink()
            old_paths = {p.name: p.read_bytes() for p in disk._root.iterdir()}
            with pytest.raises(StorageConflict, match="missing pointer"):
                disk.publish(store, registration, expected_current=None)
            with pytest.raises(StorageConflict, match="current receipt"):
                disk.inspect(first)
            assert {p.name: p.read_bytes() for p in disk._root.iterdir()} == old_paths
    finally:
        store.close()
