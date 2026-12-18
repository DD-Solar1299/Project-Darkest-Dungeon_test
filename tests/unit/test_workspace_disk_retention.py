"""I08 fixture retention and post-recovery publication; no GC or product effects."""
from dataclasses import replace
from uuid import uuid4

import pytest

from dd_viewer.backend.workspace.durable_metadata import encode_metadata
from dd_viewer.backend.workspace.durable_staging import IsolatedDiskStaging
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.transaction import (
    CurrentPointer, JournalEntry, JournalState as S, CommitPlan, CommitReceipt,
)
from dd_viewer.shared.models.workspace import WorkspaceFile, WorkspaceRef, WorkspaceSnapshot


def prepared(previous=None, *, uid=None, content=b"one"):
    uid = previous.ref.workspace_id if previous else uid or uuid4()
    rev = previous.ref.revision + 1 if previous else 0
    tx = uuid4()
    snap = WorkspaceSnapshot(WorkspaceRef(uid, rev), rev - 1 if rev else None,
                             tx, (WorkspaceFile(uuid4(), "fixture.bin", content),))
    pointer = CurrentPointer(snap.ref, tx, snap.fingerprint)
    plan = CommitPlan(uuid4(), tx, uid, previous, rev, Fingerprint("a" * 64),
                      pointer, 1, "synthetic")
    return JournalEntry(plan, S.PREPARED, uuid4()), snap


def interrupt(disk, journal, snap, point):
    def fail(label):
        if label == point:
            raise OSError("injected interruption")
    with pytest.raises(OSError, match="injected"):
        disk.publish_fixture(journal, snap, checkpoint=fail)


def retained_bytes(disk):
    return {p.name: p.read_bytes() for p in disk._root.iterdir()
            if p.name != "current.json"}


@pytest.mark.parametrize("point", [
    "preparing:after_replace", "stage:after_replace", "promote:after_replace",
    "promoted:after_replace",
])
def test_final_abort_allows_fresh_transaction_keeps_artifacts(point):
    with IsolatedDiskStaging() as disk:
        initial, snap = prepared()
        old = disk.publish_fixture(initial, snap)
        j, s = prepared(old.committed, content=b"aborted")
        interrupt(disk, j, s, point)
        r = disk.reconcile_fixture(j.plan.transaction_id, confirm=lambda _: True)
        assert r.state is S.ABORTED
        prior = retained_bytes(disk)
        with pytest.raises(ValueError):
            disk.publish_fixture(j, s)
        new, data = prepared(old.committed, content=b"new")
        result = disk.publish_fixture(new, data)
        assert result.saved and result.committed.ref.revision == 1
        assert all((disk._root / name).read_bytes() == raw for name, raw in prior.items())
        later, latest = prepared(result.committed, content=b"third")
        assert disk.publish_fixture(later, latest).saved


def test_initial_aborted_attempt_allows_same_workspace_only():
    with IsolatedDiskStaging() as disk:
        j, s = prepared()
        interrupt(disk, j, s, "stage:after_replace")
        disk.reconcile_fixture(j.plan.transaction_id, confirm=lambda _: True)
        unrelated, u = prepared()
        with pytest.raises(ValueError):
            disk.publish_fixture(unrelated, u)
        new, n = prepared(uid=j.plan.workspace_id)
        assert disk.publish_fixture(new, n).committed.ref.revision == 0


@pytest.mark.parametrize("point,expected", [
    ("stage:before_replace", S.ABORTED),
    ("pointer:before_replace", S.ABORTED),
    ("committed:before_replace", S.INDEX_PENDING),
    ("receipt:before_replace", S.INDEX_PENDING),
])
def test_explicit_temporary_preservation_then_recovery_and_resume(point, expected):
    with IsolatedDiskStaging() as disk:
        first, snap = prepared()
        prior = disk.publish_fixture(first, snap)
        j, s = prepared(prior.committed)
        tx = j.plan.transaction_id
        interrupt(disk, j, s, point)
        temps = tuple(disk._root.glob("write-*.tmp"))
        assert len(temps) == 1
        raw = temps[0].read_bytes()
        with pytest.raises(PermissionError):
            disk.preserve_fixture_temporary(tx, confirm=lambda *_: False)
        assert temps[0].read_bytes() == raw
        names = disk.preserve_fixture_temporary(tx, confirm=lambda *_: True)
        assert len(names) == 1 and not temps[0].exists()
        assert (disk._root / names[0]).read_bytes() == raw
        assert disk.preserve_fixture_temporary(tx, confirm=lambda *_: True) == ()
        r = disk.reconcile_fixture(tx, confirm=lambda _: True)
        assert r.state is expected
        new, n = prepared(r.committed if r.saved else prior.committed)
        assert disk.publish_fixture(new, n).saved
        assert (disk._root / names[0]).read_bytes() == raw


@pytest.mark.parametrize("case", ["corrupt", "unrelated", "changed"])
def test_unattributed_or_changed_temporary_stays_blocked(case):
    with IsolatedDiskStaging() as disk:
        j, s = prepared()
        interrupt(disk, j, s, "stage:before_replace")
        path = next(disk._root.glob("write-*.tmp"))
        if case == "corrupt":
            path.write_bytes(b"partial")
        elif case == "unrelated":
            _, other = prepared()
            path.write_bytes(encode_metadata(other))
        def confirm(*_):
            if case == "changed":
                path.write_bytes(b"changed")
            return True
        with pytest.raises(ValueError):
            disk.preserve_fixture_temporary(j.plan.transaction_id, confirm=confirm)
        assert path.exists()
        with pytest.raises(ValueError):
            disk.reconcile_fixture(j.plan.transaction_id, confirm=lambda _: True)


@pytest.mark.parametrize("kind", ["receipt", "snapshot", "journal"])
def test_historical_chain_damage_blocks_new_write(kind):
    with IsolatedDiskStaging() as disk:
        first, s = prepared()
        r = disk.publish_fixture(first, s)
        second, s2 = prepared(r.committed)
        r2 = disk.publish_fixture(second, s2)
        disk._path(kind, first.plan.transaction_id).write_bytes(b"corrupt")
        new, n = prepared(r2.committed)
        with pytest.raises(ValueError):
            disk.publish_fixture(new, n)
        assert not disk._path("journal", new.plan.transaction_id).exists()


def test_aborted_artifact_damage_blocks_resume():
    with IsolatedDiskStaging() as disk:
        j, s = prepared()
        interrupt(disk, j, s, "stage:after_replace")
        disk.reconcile_fixture(j.plan.transaction_id, confirm=lambda _: True)
        disk._path("stage", j.plan.transaction_id).write_bytes(b"corrupt")
        new, n = prepared(uid=j.plan.workspace_id)
        with pytest.raises(ValueError):
            disk.publish_fixture(new, n)


def test_retained_temporary_damage_blocks_resume():
    with IsolatedDiskStaging() as disk:
        j, s = prepared()
        interrupt(disk, j, s, "stage:before_replace")
        names = disk.preserve_fixture_temporary(j.plan.transaction_id, confirm=lambda *_: True)
        disk.reconcile_fixture(j.plan.transaction_id, confirm=lambda _: True)
        (disk._root / names[0]).write_bytes(b"corrupt")
        new, n = prepared(uid=j.plan.workspace_id)
        with pytest.raises(ValueError):
            disk.publish_fixture(new, n)


def test_retention_limit_blocks_without_evicting(monkeypatch):
    import dd_viewer.backend.workspace.durable_staging as module
    monkeypatch.setattr(module, "_MAX_JOURNALS", 1)
    with IsolatedDiskStaging() as disk:
        j, s = prepared()
        r = disk.publish_fixture(j, s)
        before = retained_bytes(disk)
        new, n = prepared(r.committed)
        with pytest.raises(ValueError, match="journal limit"):
            disk.publish_fixture(new, n)
        assert retained_bytes(disk) == before

def test_historical_receipt_lookup_is_read_only_after_resume():
    with IsolatedDiskStaging() as disk:
        first, s = prepared()
        old = disk.publish_fixture(first, s)
        j, data = prepared(old.committed)
        interrupt(disk, j, data, "stage:after_replace")
        aborted = disk.reconcile_fixture(j.plan.transaction_id, confirm=lambda _: True)
        new, n = prepared(old.committed)
        latest = disk.publish_fixture(new, n)
        before = retained_bytes(disk)
        assert disk.retained_receipt_fixture(first.plan.transaction_id) == old
        assert disk.retained_receipt_fixture(j.plan.transaction_id) == aborted
        assert disk.retained_receipt_fixture(new.plan.transaction_id) == latest
        assert retained_bytes(disk) == before


def test_missing_terminal_receipt_does_not_allow_new_transaction():
    with IsolatedDiskStaging() as disk:
        j, s = prepared()
        interrupt(disk, j, s, "stage:after_replace")
        new, n = prepared(uid=j.plan.workspace_id)
        with pytest.raises(ValueError, match="missing terminal"):
            disk.publish_fixture(new, n)
        assert not disk._path("journal", new.plan.transaction_id).exists()


def test_missing_committed_revision_or_unrecognized_artifact_blocks_resume():
    with IsolatedDiskStaging() as disk:
        first, s = prepared()
        old = disk.publish_fixture(first, s)
        new, n = prepared(old.committed)
        extra = disk._root / "unknown.txt"
        extra.write_bytes(b"unknown")
        with pytest.raises(ValueError, match="unresolved scratch artifact"):
            disk.publish_fixture(new, n)
        extra.unlink()
        disk._path("snapshot", first.plan.transaction_id).unlink()
        with pytest.raises((ValueError, OSError)):
            disk.publish_fixture(new, n)
