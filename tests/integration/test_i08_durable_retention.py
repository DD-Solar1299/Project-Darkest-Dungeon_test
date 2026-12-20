"""Windows isolated retention and backup-policy checkpoint tests."""
import sys
from uuid import uuid4

import pytest

from dd_viewer.backend.workspace.durable_coordination import NativeFixtureCoordinator
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.recovery import BackupPolicy
from dd_viewer.shared.models.transaction import CurrentPointer, JournalEntry, JournalState as S, CommitPlan
from dd_viewer.shared.models.workspace import WorkspaceFile, WorkspaceRef, WorkspaceSnapshot

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="native Windows coordination")


def prepared(previous=None):
    uid = previous.ref.workspace_id if previous else uuid4()
    rev = previous.ref.revision + 1 if previous else 0
    tx = uuid4()
    snap = WorkspaceSnapshot(WorkspaceRef(uid, rev), rev - 1 if rev else None,
                             tx, (WorkspaceFile(uuid4(), "fixture.bin", b"fixture"),))
    pointer = CurrentPointer(snap.ref, tx, snap.fingerprint)
    plan = CommitPlan(uuid4(), tx, uid, previous, rev, Fingerprint("a" * 64),
                      pointer, 1, "synthetic")
    return JournalEntry(plan, S.PREPARED, uuid4()), snap


def test_checkpoint_append_and_backup_policy_keeps_pending_revisions():
    with NativeFixtureCoordinator() as coord:
        assert coord.verify_retention() == "CURRENT"
        j, s = prepared()
        first = coord.publish_fixture(j, s)
        assert coord.verify_retention() == "APPENDED"
        one = coord.checkpoint_retention(BackupPolicy(True, 5))
        assert one["backup_revisions"] == () and one["protected_revisions"] == (0,)
        assert coord.verify_retention() == "CURRENT"
        j2, s2 = prepared(first.committed)
        second = coord.publish_fixture(j2, s2)
        assert coord.verify_retention() == "APPENDED"
        two = coord.checkpoint_retention(BackupPolicy(True, 5))
        assert two["backup_revisions"] == (0,)
        assert two["protected_revisions"] == (0, 1)
        assert coord.verify_retention() == "CURRENT"
        with NativeFixtureCoordinator._attach_fixture(coord._fixture_locator()) as reopened:
            assert reopened.verify_retention() == "CURRENT"
            disabled = reopened.checkpoint_retention(BackupPolicy(False, 5))
            assert disabled["backup_revisions"] == ()
            assert disabled["protected_revisions"] == (0, 1)
        assert coord._disk._path("snapshot", j.plan.transaction_id).exists()
        assert coord._disk._path("snapshot", j2.plan.transaction_id).exists()


@pytest.mark.parametrize("variant", ["missing", "corrupt"])
def test_retention_checkpoint_damage_blocks_publication(variant):
    with NativeFixtureCoordinator() as coord:
        j, s = prepared()
        r = coord.publish_fixture(j, s)
        coord.checkpoint_retention()
        path = coord._retention.path
        if variant == "missing":
            path.unlink()
        else:
            path.write_bytes(b"corrupt")
        new, n = prepared(r.committed)
        with pytest.raises((ValueError, OSError)):
            coord.publish_fixture(new, n)
        assert not coord._disk._path("journal", new.plan.transaction_id).exists()


def test_checkpoint_detects_disappeared_aborted_stage_before_next_write():
    with NativeFixtureCoordinator() as coord:
        j, s = prepared()
        r = coord.publish_fixture(j, s)
        new, n = prepared(r.committed)
        def fail(point):
            if point == "stage:after_replace":
                raise OSError("injected interruption")
        with pytest.raises(OSError):
            coord.publish_fixture(new, n, checkpoint=fail)
        coord.reconcile_fixture(new.plan.transaction_id, confirm=lambda _: True)
        coord.checkpoint_retention()
        coord._disk._path("stage", new.plan.transaction_id).unlink()
        latest, data = prepared(r.committed)
        with pytest.raises((ValueError, OSError)):
            coord.publish_fixture(latest, data)
        assert not coord._disk._path("journal", latest.plan.transaction_id).exists()

@pytest.mark.parametrize("count", [5, 10, 20])
def test_backup_count_preserves_protected_beyond_limit(count):
    from dd_viewer.backend.workspace.durable_retention import select_backup_revisions
    committed = set(range(30))
    protected = {0, 1, 29}
    expected = sorted({0, 1} | set(range(29 - count, 29)))
    assert select_backup_revisions(committed, 29, protected,
                                   BackupPolicy(True, count)) == expected
    assert select_backup_revisions(committed, 29, protected,
                                   BackupPolicy(False, count)) == []


def test_unattributed_empty_catalog_not_reported_as_append():
    with NativeFixtureCoordinator() as coord:
        (coord._disk._root / "unknown.txt").write_bytes(b"unknown")
        with pytest.raises(ValueError, match="unattributed"):
            coord.verify_retention()


def test_empty_catalog_preserves_unpublished_metadata_without_inventing_transaction():
    with NativeFixtureCoordinator() as coord:
        j,s=prepared()
        def fail(point):
            if point=="preparing:empty":
                raise OSError("empty metadata stage")
        with pytest.raises(OSError,match="empty metadata"):
            coord.publish_fixture(j,s,checkpoint=fail)
        evidence=coord.inspect_metadata_recovery_fixture(j.plan.transaction_id)
        coord.preserve_metadata_recovery_fixture(evidence,confirm=lambda _:True)
        assert not coord._disk._path("journal",j.plan.transaction_id).exists()
        assert not coord._disk._path("current").exists()
        assert not coord._disk._path("receipt",j.plan.transaction_id).exists()
        assert coord.verify_retention()=="APPENDED"
        assert coord.checkpoint_retention()["artifact_count"]==1
        assert coord.verify_retention()=="CURRENT"
        unknown=coord._disk._root / "unknown.txt"
        unknown.write_bytes(b"unknown")
        with pytest.raises(ValueError,match="unattributed"):
            coord.verify_retention()
        with pytest.raises(ValueError,match="unattributed"):
            coord.checkpoint_retention()
        assert unknown.read_bytes()==b"unknown"
