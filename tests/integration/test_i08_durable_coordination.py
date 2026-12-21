"""Native Windows coordination + durable fixture integration.

No actual game, mod, Save, or app storage path; no production grants.
"""
from dataclasses import replace
import multiprocessing as mp
import os
import sys
from uuid import uuid4

import pytest

from dd_viewer.backend.workspace.durable_coordination import NativeFixtureCoordinator
from dd_viewer.backend.workspace.windows_path_guard import PathSafetyError
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.transaction import (
    CurrentPointer, JournalEntry, JournalState as S, CommitPlan,
)
from dd_viewer.shared.models.workspace import WorkspaceFile, WorkspaceRef, WorkspaceSnapshot

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="native Windows coordination")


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


def _child(locator, mode, ready, release, journal, snapshot, uid):
    try:
        with NativeFixtureCoordinator._attach_fixture(locator) as coord:
            if mode == "read":
                with coord.reader(uid) as lease:
                    before = coord.read(lease)
                    assert before.ref.workspace_id == uid
                    ready.set()
                    if not release.wait(20):
                        raise RuntimeError("reader timeout")
                    assert coord.read(lease) == before
            else:
                def checkpoint(point):
                    if point == "stage:after_replace":
                        ready.set()
                        if mode == "crash":
                            os._exit(79)
                        if not release.wait(20):
                            raise RuntimeError("writer timeout")
                coord.publish_fixture(journal, snapshot, checkpoint=checkpoint)
    except PathSafetyError as exc:
        if exc.reason == "coordination_busy":
            os._exit(23)
        raise


def _process(coord, mode, *, journal=None, snapshot=None, uid=None):
    ctx = mp.get_context("spawn")
    ready, release = ctx.Event(), ctx.Event()
    proc = ctx.Process(target=_child, args=(
        coord._fixture_locator(), mode, ready, release, journal, snapshot, uid))
    proc.start()
    return proc, ready, release


def _finish(proc, release, expected):
    release.set()
    proc.join(25)
    try:
        assert not proc.is_alive(), "fixture child timeout"
        assert proc.exitcode == expected
    finally:
        if proc.is_alive():
            proc.kill()
            proc.join(5)
        proc.close()


def test_shared_reader_pins_old_revision_while_writer_publishes():
    with NativeFixtureCoordinator() as coord:
        j, snap = prepared()
        first = coord.publish_fixture(j, snap)
        uid = j.plan.workspace_id
        child, ready, release = _process(coord, "read", uid=uid)
        try:
            assert ready.wait(20)
            with coord.reader(uid) as lease:
                assert coord.read(lease) == snap
            assert coord.checkpoint_retention()["leased_revisions"] == (0,)
            new, n = prepared(first.committed)
            def checkpoint(point):
                if point == "pointer:after_replace":
                    # Child must read the old revision even before the new
                    # transaction's journal and receipt are finalized.
                    release.set()
                    child.join(20)
                    assert child.exitcode == 0
            assert coord.publish_fixture(new, n, checkpoint=checkpoint).saved
            with coord.reader(uid) as latest:
                assert coord.read(latest) == n
            assert coord.checkpoint_retention()["leased_revisions"] == ()
        finally:
            _finish(child, release, 0)


def test_exclusive_writer_blocks_other_writer_reader_and_inspection():
    with NativeFixtureCoordinator() as coord:
        j, snap = prepared()
        first = coord.publish_fixture(j, snap)
        new, n = prepared(first.committed)
        child, ready, release = _process(coord, "write", journal=new, snapshot=n)
        try:
            assert ready.wait(20)
            contender, data = prepared(first.committed)
            with pytest.raises(PathSafetyError, match="coordination_busy"):
                coord.publish_fixture(contender, data)
            with pytest.raises(PathSafetyError, match="coordination_busy"):
                with coord.reader(j.plan.workspace_id):
                    pytest.fail("reader entered during writer")
            with pytest.raises(PathSafetyError, match="coordination_busy"):
                coord.inspect(new.plan.transaction_id)
        finally:
            _finish(child, release, 0)
        # The loser must replan; acquiring lock does not validate stale base.
        with pytest.raises(ValueError, match="stale current"):
            coord.publish_fixture(contender, data)
        assert coord.inspect(new.plan.transaction_id) is S.INDEX_PENDING


def test_real_writer_exit_releases_native_lock_and_recovery_resumes():
    with NativeFixtureCoordinator() as coord:
        j, snap = prepared()
        first = coord.publish_fixture(j, snap)
        new, n = prepared(first.committed)
        child, ready, release = _process(coord, "crash", journal=new, snapshot=n)
        try:
            assert ready.wait(20)
        finally:
            _finish(child, release, 79)
        assert coord.inspect(new.plan.transaction_id) is S.ABORTED
        assert coord.reconcile_fixture(new.plan.transaction_id, confirm=lambda _: True).state is S.ABORTED
        fresh, f = prepared(first.committed)
        assert coord.publish_fixture(fresh, f).saved


def test_revision_lease_exact_history_and_scope_lifetime():
    with NativeFixtureCoordinator() as coord:
        j, s = prepared()
        first = coord.publish_fixture(j, s)
        new, n = prepared(first.committed, b"two")
        second = coord.publish_fixture(new, n)
        with coord.reader(j.plan.workspace_id, ref=s.ref) as lease:
            assert lease.pointer == first.committed
            assert coord.read(lease) == s
            with pytest.raises(PermissionError):
                coord.read(replace(lease, lease_id=uuid4()))
            with pytest.raises(RuntimeError, match="busy"):
                coord.publish_fixture(new, n)
        with pytest.raises(PermissionError):
            coord.read(lease)
        with coord.reader(j.plan.workspace_id) as latest:
            assert latest.pointer == second.committed
            assert coord.read(latest) == n
        with pytest.raises(ValueError):
            with coord.reader(j.plan.workspace_id, ref=WorkspaceRef(uuid4(), 0)):
                pytest.fail("foreign revision accepted")


def test_replaced_coordination_file_rejected_not_recreated():
    with NativeFixtureCoordinator() as coord:
        path = coord._coord.name
        from pathlib import Path
        anchor = Path(path) / "coordination.bin"
        old = anchor.with_name("old.bin")
        anchor.rename(old)
        anchor.write_bytes(b"\x00")
        j, s = prepared()
        with pytest.raises(PathSafetyError, match="path_observation_changed"):
            coord.publish_fixture(j, s)
        assert list(coord._disk._root.iterdir()) == []
        assert old.read_bytes() == b"\x00"


def _metadata_crash(locator,journal,snapshot,point,ready,release):
    with NativeFixtureCoordinator._attach_fixture(locator) as coord:
        def interrupt(label):
            if label==point:
                ready.set()
                if not release.wait(20):
                    raise RuntimeError("metadata writer timeout")
                os._exit(79)
        coord.publish_fixture(journal,snapshot,checkpoint=interrupt)
    os._exit(80)


@pytest.mark.parametrize("point,saved",[("preparing:empty",False),("committed:partial",True)])
def test_native_torn_metadata_recovery_after_process_exit(point,saved):
    from dd_viewer.shared.models.recovery import BackupPolicy
    with NativeFixtureCoordinator() as coord:
        first,snap=prepared()
        prior=coord.publish_fixture(first,snap)
        journal,updated=prepared(prior.committed)
        locator=coord._fixture_locator()
        ctx=mp.get_context("spawn")
        ready,release=ctx.Event(),ctx.Event()
        process=ctx.Process(target=_metadata_crash,args=(locator,journal,updated,point,ready,release))
        process.start()
        try:
            assert ready.wait(30)
            with NativeFixtureCoordinator._attach_fixture(locator) as again:
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    again.inspect_metadata_recovery_fixture(journal.plan.transaction_id)
        finally:
            _finish(process,release,79)
        with NativeFixtureCoordinator._attach_fixture(locator) as again:
            with coord._native(exclusive=False):
                evidence=again.inspect_metadata_recovery_fixture(journal.plan.transaction_id)
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    again.preserve_metadata_recovery_fixture(evidence,confirm=lambda _:True)
            again.preserve_metadata_recovery_fixture(evidence,confirm=lambda _:True)
            if saved:
                result=again.reconcile_fixture(journal.plan.transaction_id,confirm=lambda _:True)
                assert result.saved
            else:
                assert not again._disk._path("journal",journal.plan.transaction_id).exists()
                assert not again._disk._path("receipt",journal.plan.transaction_id).exists()
            assert again.retained_receipt_fixture(first.plan.transaction_id)==prior
            again.checkpoint_retention(BackupPolicy(True,5))
            assert again.verify_retention()=="CURRENT"
            with again.reader(snap.ref.workspace_id) as lease:
                assert again.read(lease)==(updated if saved else snap)
        with NativeFixtureCoordinator._attach_fixture(locator) as reopened:
            assert reopened.verify_retention()=="CURRENT"
            marker=next(reopened._disk._root.glob("abandoned-write-*"))
            marker.unlink()
            with pytest.raises((OSError,ValueError)):
                reopened.verify_retention()
