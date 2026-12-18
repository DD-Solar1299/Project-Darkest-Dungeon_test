"""Real child-process exit/reopen on parent-owned scratch storage only."""
import multiprocessing as mp
import os
from dataclasses import replace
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
    rev = previous.ref.revision + 1 if previous else 0
    tx = uuid4()
    snap = WorkspaceSnapshot(WorkspaceRef(uid, rev), rev - 1 if rev else None,
                             tx, (WorkspaceFile(uuid4(), "fixture.bin", content),))
    pointer = CurrentPointer(snap.ref, tx, snap.fingerprint)
    plan = CommitPlan(uuid4(), tx, uid, previous, rev, Fingerprint("a" * 64),
                      pointer, 1, "synthetic")
    return JournalEntry(plan, S.PREPARED, uuid4()), snap


def _publish_child(locator, journal, snapshot, stop):
    with IsolatedDiskStaging._attach_fixture(locator) as disk:
        def checkpoint(point):
            if point == stop:
                os._exit(79)
        disk.publish_fixture(journal, snapshot, checkpoint=checkpoint)


def _recover_child(locator, tx, expected, stop=None):
    with IsolatedDiskStaging._attach_fixture(locator) as disk:
        def checkpoint(point):
            if point == stop:
                os._exit(79)
        receipt = disk.reconcile_fixture(tx, confirm=lambda _: True, checkpoint=checkpoint)
        assert receipt.state is expected
        assert disk.inspect(tx) is expected


def _run(target, args, expected=0):
    process = mp.get_context("spawn").Process(target=target, args=args)
    process.start()
    try:
        process.join(20)
        assert not process.is_alive(), "fixture child timeout"
        assert process.exitcode == expected
    finally:
        if process.is_alive():
            process.kill()
            process.join(5)
        process.close()


@pytest.mark.parametrize("stop,observed,recovered", [
    ("preparing:after_replace", S.ABORTED, S.ABORTED),
    ("stage:after_replace", S.ABORTED, S.ABORTED),
    ("promote:after_replace", S.ABORTED, S.ABORTED),
    ("promoted:after_replace", S.ABORTED, S.ABORTED),
    ("pointer:after_replace", S.RECOVERY_REQUIRED, S.INDEX_PENDING),
    ("committed:after_replace", S.INDEX_PENDING, S.INDEX_PENDING),
    ("index_pending:after_replace", S.INDEX_PENDING, S.INDEX_PENDING),
    ("receipt:after_replace", S.INDEX_PENDING, S.INDEX_PENDING),
])
def test_real_exit_reopen_and_explicit_recovery(stop, observed, recovered):
    with IsolatedDiskStaging() as disk:
        first, snap = prepared()
        previous = disk.publish_fixture(first, snap)
        old_snapshot = disk._path("snapshot", first.plan.transaction_id)
        old_journal = disk._path("journal", first.plan.transaction_id)
        before = (old_snapshot.read_bytes(), old_journal.read_bytes())
        second, changed = prepared(previous.committed, b"two")
        tx = second.plan.transaction_id
        locator = disk._fixture_locator()
        _run(_publish_child, (locator, second, changed, stop), 79)
        assert disk.inspect(tx) is observed
        current_path = disk._path("current")
        pointer_before = current_path.read_bytes()
        with pytest.raises(PermissionError):
            disk.reconcile_fixture(tx, confirm=lambda _: False)
        _run(_recover_child, (locator, tx, recovered))
        assert disk.inspect(tx) is recovered
        receipt_path = disk._path("receipt", tx)
        raw = receipt_path.read_bytes()
        result = decode_metadata(raw, CommitReceipt)
        assert result.saved == (recovered is S.INDEX_PENDING)
        assert result.plan == second.plan
        assert current_path.read_bytes() == pointer_before
        assert (old_snapshot.read_bytes(), old_journal.read_bytes()) == before
        _run(_recover_child, (locator, tx, recovered))
        assert receipt_path.read_bytes() == raw


def test_initial_exit_before_pointer_can_finalize_abort():
    with IsolatedDiskStaging() as disk:
        journal, snap = prepared()
        tx = journal.plan.transaction_id
        _run(_publish_child, (disk._fixture_locator(), journal, snap, "stage:after_replace"), 79)
        _run(_recover_child, (disk._fixture_locator(), tx, S.ABORTED))
        assert not disk._path("current").exists()
        assert not decode_metadata(disk._path("receipt", tx).read_bytes(), CommitReceipt).saved


def test_exit_during_recovery_can_reconstruct_receipt():
    with IsolatedDiskStaging() as disk:
        journal, snap = prepared()
        tx = journal.plan.transaction_id
        locator = disk._fixture_locator()
        _run(_publish_child, (locator, journal, snap, "pointer:after_replace"), 79)
        _run(_recover_child, (locator, tx, S.INDEX_PENDING, "reconcile_journal:after_replace"), 79)
        assert disk.inspect(tx) is S.INDEX_PENDING
        assert not disk._path("receipt", tx).exists()
        _run(_recover_child, (locator, tx, S.INDEX_PENDING))
        assert disk.inspect(tx) is S.INDEX_PENDING


def test_partial_temporary_record_and_missing_journal_block_recovery():
    with IsolatedDiskStaging() as disk:
        journal, snap = prepared()
        tx = journal.plan.transaction_id
        _run(_publish_child, (disk._fixture_locator(), journal, snap, "preparing:before_fsync"), 79)
        assert disk.inspect(tx) is S.RECOVERY_REQUIRED
        with pytest.raises(ValueError, match="temporary"):
            disk.reconcile_fixture(tx, confirm=lambda _: True)
        assert not disk._path("current").exists()


def test_changed_observation_and_corrupt_snapshot_do_not_reconcile():
    with IsolatedDiskStaging() as disk:
        journal, snap = prepared()
        tx = journal.plan.transaction_id
        _run(_publish_child, (disk._fixture_locator(), journal, snap, "pointer:after_replace"), 79)
        path = disk._path("snapshot", tx)
        original = path.read_bytes()
        def corrupt(_):
            path.write_bytes(b"corrupt")
            return True
        with pytest.raises(ValueError):
            disk.reconcile_fixture(tx, confirm=corrupt)
        assert disk.inspect(tx) is S.RECOVERY_REQUIRED
        assert not disk._path("receipt", tx).exists()
        path.write_bytes(original)
        assert disk.inspect(tx) is S.RECOVERY_REQUIRED


def test_wrong_locator_identity_rejected():
    with IsolatedDiskStaging() as disk:
        root, (dev, ino) = disk._fixture_locator()
        with pytest.raises(ValueError):
            IsolatedDiskStaging._attach_fixture((root, (dev, ino + 1)))

@pytest.mark.parametrize("kind", ["snapshot", "receipt"])
def test_prior_revision_damage_blocks_post_switch_recovery(kind):
    with IsolatedDiskStaging() as disk:
        first, snap = prepared()
        previous = disk.publish_fixture(first, snap)
        second, changed = prepared(previous.committed, b"two")
        tx = second.plan.transaction_id
        _run(_publish_child, (disk._fixture_locator(), second, changed, "pointer:after_replace"), 79)
        path = disk._path(kind, first.plan.transaction_id)
        original = path.read_bytes()
        def damage(_):
            path.write_bytes(b"corrupt")
            return True
        with pytest.raises(ValueError):
            disk.reconcile_fixture(tx, confirm=damage)
        assert not disk._path("receipt", tx).exists()
        with pytest.raises(ValueError):
            disk.reconcile_fixture(tx, confirm=lambda _: True)
        path.write_bytes(original)
        assert disk.reconcile_fixture(tx, confirm=lambda _: True).saved
