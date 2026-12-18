"""Disk protocol on private temporary storage: no actual game data or grants."""
from dataclasses import replace
import errno
from uuid import uuid4

import pytest

from dd_viewer.backend.workspace.durable_metadata import decode_metadata
from dd_viewer.backend.workspace.durable_staging import IsolatedDiskStaging
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.transaction import (
    CurrentPointer, JournalEntry, JournalState as S, CommitPlan, CommitReceipt,
)
from dd_viewer.shared.models.workspace import WorkspaceFile, WorkspaceRef, WorkspaceSnapshot


def prepared(previous=None, content=b"one"):
    uid = previous.ref.workspace_id if previous else uuid4()
    revision = previous.ref.revision + 1 if previous else 0
    tx = uuid4()
    snap = WorkspaceSnapshot(WorkspaceRef(uid, revision), revision - 1 if revision else None,
                             tx, (WorkspaceFile(uuid4(), "fixture.bin", content),))
    pointer = CurrentPointer(snap.ref, tx, snap.fingerprint)
    plan = CommitPlan(uuid4(), tx, uid, previous, revision, Fingerprint("a" * 64),
                      pointer, 1, "synthetic")
    return JournalEntry(plan, S.PREPARED, uuid4()), snap


def test_disk_publish_two_revisions_readback_and_no_replay():
    with IsolatedDiskStaging() as disk:
        j, snap = prepared()
        receipt = disk.publish_fixture(j, snap)
        old = disk._path("snapshot", j.plan.transaction_id)
        old_bytes = old.read_bytes()
        assert receipt.saved and receipt.state is S.INDEX_PENDING
        assert disk.inspect(j.plan.transaction_id) is S.INDEX_PENDING
        assert decode_metadata(disk._path("receipt", j.plan.transaction_id).read_bytes(),
                               CommitReceipt) == receipt
        assert decode_metadata(disk._path("current").read_bytes(), CurrentPointer) == receipt.committed
        with pytest.raises(ValueError):
            disk.publish_fixture(j, snap)
        j2, snap2 = prepared(receipt.committed, b"two")
        r2 = disk.publish_fixture(j2, snap2)
        assert r2.saved and r2.committed.ref.revision == 1
        assert disk.inspect(j2.plan.transaction_id) is S.INDEX_PENDING
        assert old.read_bytes() == old_bytes
        assert decode_metadata(old_bytes, WorkspaceSnapshot) == snap


@pytest.mark.parametrize("point,expected", [
    ("preparing:before_write", S.RECOVERY_REQUIRED),
    ("preparing:before_fsync", S.RECOVERY_REQUIRED),
    ("preparing:after_replace", S.ABORTED),
    ("stage:before_fsync", S.ABORTED),
    ("stage:after_replace", S.ABORTED),
    ("prepared:after_replace", S.ABORTED),
    ("promote:before_replace", S.ABORTED),
    ("promote:after_replace", S.ABORTED),
    ("promoted:after_replace", S.ABORTED),
    ("pointer:before_replace", S.ABORTED),
    ("pointer:after_replace", S.RECOVERY_REQUIRED),
    ("committed:before_fsync", S.RECOVERY_REQUIRED),
    ("committed:after_replace", S.INDEX_PENDING),
    ("index_pending:after_replace", S.INDEX_PENDING),
    ("receipt:before_replace", S.INDEX_PENDING),
    ("receipt:after_replace", S.INDEX_PENDING),
])
def test_fault_after_existing_revision_preserves_evidence(point, expected):
    with IsolatedDiskStaging() as disk:
        j, first = prepared()
        r = disk.publish_fixture(j, first)
        old = disk._path("snapshot", j.plan.transaction_id)
        original = old.read_bytes()
        old_journal = disk._path("journal", j.plan.transaction_id).read_bytes()
        j2, second = prepared(r.committed, b"two")
        calls = []

        def fault(stage):
            calls.append(stage)
            if stage == point:
                raise OSError(errno.ENOSPC, "injected scratch failure")

        with pytest.raises(OSError, match="injected"):
            disk.publish_fixture(j2, second, checkpoint=fault)
        assert calls[-1] == point
        assert disk.inspect(j2.plan.transaction_id) is expected
        assert old.read_bytes() == original
        assert disk._path("journal", j.plan.transaction_id).read_bytes() == old_journal
        p = decode_metadata(disk._path("current").read_bytes(), CurrentPointer)
        switch = calls.index("pointer:after_replace") if "pointer:after_replace" in calls else -1
        assert p == (j2.plan.proposed if switch >= 0 else r.committed)
        if expected is S.RECOVERY_REQUIRED and switch >= 0:
            with pytest.raises(ValueError):
                disk.publish_fixture(j2, second)


def test_initial_precommit_absence_not_empty_after_switch():
    with IsolatedDiskStaging() as disk:
        j, snap = prepared()

        def fault(point):
            if point == "promote:after_replace":
                raise PermissionError("injected ACL failure")

        with pytest.raises(PermissionError):
            disk.publish_fixture(j, snap, checkpoint=fault)
        assert not disk._path("current").exists()
        assert disk.inspect(j.plan.transaction_id) is S.ABORTED
        with pytest.raises(ValueError):
            disk.publish_fixture(j, snap)


@pytest.mark.parametrize("kind", ["current", "snapshot", "journal", "receipt"])
def test_corrupt_published_record_is_not_success(kind):
    with IsolatedDiskStaging() as disk:
        j, snap = prepared()
        disk.publish_fixture(j, snap)
        path = disk._path(kind, None if kind == "current" else j.plan.transaction_id)
        path.write_bytes(b"invalid")
        assert disk.inspect(j.plan.transaction_id) is S.RECOVERY_REQUIRED


def test_stale_plan_and_mismatched_manifest_rejected_before_writes():
    with IsolatedDiskStaging() as disk:
        j, snap = prepared()
        with pytest.raises(ValueError):
            disk.publish_fixture(j, replace(snap, files=()))
        assert list(disk._root.iterdir()) == []
        r = disk.publish_fixture(j, snap)
        j2, snap2 = prepared()
        with pytest.raises(ValueError):
            disk.publish_fixture(j2, snap2)
        assert disk.inspect(r.plan.transaction_id) is S.INDEX_PENDING


def test_single_writer_and_no_reentrant_inspection():
    with IsolatedDiskStaging() as disk:
        j, snap = prepared()

        def callback(point):
            if point == "stage:before_write":
                with pytest.raises(RuntimeError, match="busy"):
                    disk.publish_fixture(j, snap)
                with pytest.raises(RuntimeError, match="busy"):
                    disk.inspect(j.plan.transaction_id)

        assert disk.publish_fixture(j, snap, checkpoint=callback).saved

@pytest.mark.parametrize("variant", ["missing", "corrupt"])
def test_unconfirmed_receipt_blocks_next_write(variant):
    with IsolatedDiskStaging() as disk:
        j, snap = prepared()
        receipt = disk.publish_fixture(j, snap)
        path = disk._path("receipt", j.plan.transaction_id)
        if variant == "missing":
            path.unlink()
        else:
            path.write_bytes(b"invalid")
        j2, snap2 = prepared(receipt.committed, b"two")
        with pytest.raises(ValueError):
            disk.publish_fixture(j2, snap2)
        assert not disk._path("journal", j2.plan.transaction_id).exists()
        assert disk.inspect(j.plan.transaction_id) is (
            S.INDEX_PENDING if variant == "missing" else S.RECOVERY_REQUIRED)


def test_unpublished_temporary_record_blocks_retry():
    with IsolatedDiskStaging() as disk:
        j, snap = prepared()

        def fault(point):
            if point == "preparing:before_fsync":
                raise OSError("injected flush interruption")

        with pytest.raises(OSError):
            disk.publish_fixture(j, snap, checkpoint=fault)
        assert disk.inspect(j.plan.transaction_id) is S.RECOVERY_REQUIRED
        assert not disk._path("current").exists()
        j2, snap2 = prepared()
        with pytest.raises(ValueError, match="unresolved temporary"):
            disk.publish_fixture(j2, snap2)


@pytest.mark.parametrize("label,point,has_prior",[
    ("preparing","empty",False),("preparing","partial",True),
    ("stage","partial",True),("prepared","partial",True),
    ("promoted","partial",True),("pointer","partial",True),
    ("committed","partial",True),("index_pending","partial",True),
    ("receipt","partial",True)])
def test_torn_metadata_preserve_then_exact_reconcile(label,point,has_prior):
    with IsolatedDiskStaging() as disk:
        prior = None
        if has_prior:
            j0,s0 = prepared()
            prior = disk.publish_fixture(j0,s0)
        j,s = prepared(prior.committed if prior else None,b"new")
        def fail(p):
            if p==label+":"+point:
                raise OSError("torn metadata")
        with pytest.raises(OSError,match="torn metadata"):
            disk.publish_fixture(j,s,checkpoint=fail)
        stage = next(disk._root.glob("write-*.tmp"))
        assert (stage.stat().st_size==0)==(point=="empty")
        with IsolatedDiskStaging._attach_fixture(disk._fixture_locator()) as again:
            evidence = again.inspect_metadata_recovery_fixture(j.plan.transaction_id)
            with pytest.raises(PermissionError):
                again.preserve_metadata_recovery_fixture(evidence,confirm=lambda _:False)
            def mutate(_):
                stage.write_bytes(b"changed")
                return True
            with pytest.raises(ValueError,match="changed"):
                again.preserve_metadata_recovery_fixture(evidence,confirm=mutate)
            evidence = again.inspect_metadata_recovery_fixture(j.plan.transaction_id)
            again.preserve_metadata_recovery_fixture(evidence,confirm=lambda _:True)
            assert not stage.exists()
            if label=="preparing":
                assert not again._path("journal",j.plan.transaction_id).exists()
                assert not again._path("receipt",j.plan.transaction_id).exists()
                current = prior.committed if prior else None
            else:
                receipt = again.reconcile_fixture(j.plan.transaction_id,confirm=lambda _:True)
                assert receipt.saved==(label in ("committed","index_pending","receipt"))
                current = receipt.committed if receipt.saved else prior.committed
            j2,s2 = prepared(current)
            assert again.publish_fixture(j2,s2).saved
            abandoned = next(again._root.glob("abandoned-write-*"))
            abandoned.write_bytes(b"corrupt")
            with pytest.raises(ValueError,match="abandoned"):
                again.retained_receipt_fixture(j2.plan.transaction_id)


def test_metadata_recovery_does_not_ignore_unrelated_published_damage():
    with IsolatedDiskStaging() as disk:
        j,s = prepared()
        prior = disk.publish_fixture(j,s)
        nxt,data = prepared(prior.committed)
        def fail(p):
            if p=="preparing:partial":
                raise OSError("torn metadata")
        with pytest.raises(OSError):
            disk.publish_fixture(nxt,data,checkpoint=fail)
        disk._path("receipt",j.plan.transaction_id).write_bytes(b"bad")
        with pytest.raises(ValueError):
            disk.inspect_metadata_recovery_fixture(nxt.plan.transaction_id)
        assert tuple(disk._root.glob("write-*.tmp"))
