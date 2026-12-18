"""I12 Windows native coordination; only synthetic diagnostics."""
from dataclasses import replace
import multiprocessing as mp
import os
from pathlib import Path
import sys
from threading import Event, Thread
from uuid import uuid4

import pytest

from dd_viewer.backend.runtime.diagnostic_coordination import NativeDiagnosticCoordinator
from dd_viewer.backend.workspace.windows_path_guard import PathSafetyError
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.contracts.task import TaskRef,TaskState,TaskEvent
from dd_viewer.shared.contracts.read_session import ReadOperation
from dd_viewer.shared.models.identity import RevisionContext

pytestmark = pytest.mark.skipif(sys.platform != "win32",reason="Windows native coordination")


def _writer(locator,ready,release,point,crash):
    with NativeDiagnosticCoordinator._attach_fixture(locator) as service:
        def checkpoint(label):
            if label == point:
                ready.set()
                if not release.wait(30):
                    raise RuntimeError("writer timeout")
                if crash:
                    os._exit(79)
        service._checkpoint = checkpoint
        assert service.lifecycle_failure().status is ResultStatus.OK


def _recovery(locator,ready,release,crash):
    with NativeDiagnosticCoordinator._attach_fixture(locator) as service:
        def checkpoint(label):
            if label == "recovery:after_sqlite":
                ready.set()
                if not release.wait(30):
                    raise RuntimeError("recovery timeout")
                if crash:
                    os._exit(81)
        assert service.reconcile_fixture(confirm=lambda _:True,checkpoint=checkpoint).outcome == "GAP"


def _reader(locator,ready,release):
    with NativeDiagnosticCoordinator._attach_fixture(locator) as service:
        with service._native(exclusive=False):
            ready.set()
            if not release.wait(30):
                raise RuntimeError("reader timeout")


def _finish(proc,release,expected):
    release.set()
    proc.join(40)
    try:
        assert not proc.is_alive() and proc.exitcode == expected
    finally:
        if proc.is_alive():
            proc.kill()
            proc.join(5)
        proc.close()


@pytest.mark.parametrize("point,crash",[("diagnostics:before_commit",False),
    ("diagnostics:before_commit",True),("diagnostics:after_commit",True)])
def test_writer_excludes_reads_writes_delete_recovery_until_process_exit(point,crash):
    with NativeDiagnosticCoordinator() as service:
        ctx = mp.get_context("spawn")
        ready,release = ctx.Event(),ctx.Event()
        proc = ctx.Process(target=_writer,args=(service._fixture_locator(),ready,release,point,crash))
        proc.start()
        try:
            assert ready.wait(30)
            with NativeDiagnosticCoordinator._attach_fixture(service._fixture_locator()) as contender:
                assert contender.snapshot().status is ResultStatus.ERROR
                assert contender.list_errors().status is ResultStatus.ERROR
                assert contender.lifecycle_failure().status is ResultStatus.ERROR
                assert contender.delete_logs(None,confirmed=True).status is ResultStatus.ERROR
                for call in (contender.inspect_fixture,contender.inspect_recovery_fixture,
                             contender.retained_receipts_fixture,
                             lambda:contender.reconcile_fixture(confirm=lambda _:True)):
                    with pytest.raises(PathSafetyError,match="coordination_busy"):
                        call()
            with pytest.raises(PathSafetyError,match="coordination_busy"):
                service.close()
        finally:
            _finish(proc,release,79 if crash else 0)
        expected = "GAP" if crash and point.endswith("before_commit") else "COMMITTED"
        if crash:
            assert service.snapshot().status is ResultStatus.ERROR
            assert service.inspect_recovery_fixture()[0] == expected
            assert service.reconcile_fixture(confirm=lambda _:True).outcome == expected
        assert service.retained_receipts_fixture()[0].outcome == expected
        assert service.snapshot().data.issue_count == (None if expected=="GAP" else 1)


@pytest.mark.parametrize("crash",[False,True])
def test_recovery_excludes_other_recovery_and_writer(crash):
    with NativeDiagnosticCoordinator() as service:
        def interrupt(label):
            if label == "diagnostics:before_commit":
                raise OSError("interrupted")
        service._checkpoint = interrupt
        assert service.lifecycle_failure().status is ResultStatus.ERROR
        service._checkpoint = lambda _:None
        ctx = mp.get_context("spawn")
        ready,release = ctx.Event(),ctx.Event()
        proc = ctx.Process(target=_recovery,args=(service._fixture_locator(),ready,release,crash))
        proc.start()
        try:
            assert ready.wait(30)
            with pytest.raises(PathSafetyError,match="coordination_busy"):
                service.reconcile_fixture(confirm=lambda _:True)
            assert service.snapshot().status is ResultStatus.ERROR
            assert service.lifecycle_failure().status is ResultStatus.ERROR
        finally:
            _finish(proc,release,81 if crash else 0)
        if crash:
            assert service.reconcile_fixture(confirm=lambda _:True).outcome == "GAP"
        assert len(service.retained_receipts_fixture()) == 1
        assert service.snapshot().data.issue_count is None


def test_shared_readers_block_writer_without_false_complete_after_dropped_observation():
    with NativeDiagnosticCoordinator() as service:
        ctx = mp.get_context("spawn")
        ready,release = ctx.Event(),ctx.Event()
        proc = ctx.Process(target=_reader,args=(service._fixture_locator(),ready,release))
        proc.start()
        try:
            assert ready.wait(30)
            assert service.snapshot().data.issue_count == 0
            assert service.lifecycle_failure().status is ResultStatus.ERROR
            assert service.snapshot().status is ResultStatus.PARTIAL
            assert service.snapshot().data.issue_count is None
            assert service.retained_receipts_fixture() == ()
        finally:
            _finish(proc,release,0)
        assert service.lifecycle_failure().status is ResultStatus.PARTIAL
        assert service.snapshot().data.issue_count is None
        assert service.inspect_fixture()["durable_gaps"] == 0
        # The contention gap is session-local, not a durable GAP receipt.
        with NativeDiagnosticCoordinator._attach_fixture(service._fixture_locator()) as again:
            assert again.snapshot().data.issue_count == 1


def test_same_facade_thread_contention_preserves_redacted_failure():
    with NativeDiagnosticCoordinator() as service:
        ready,release = Event(),Event()
        results = []
        def checkpoint(label):
            if label == "diagnostics:before_commit":
                ready.set()
                if not release.wait(20):
                    raise RuntimeError("thread timeout")
        service._checkpoint = checkpoint
        thread = Thread(target=lambda:results.append(service.lifecycle_failure()))
        thread.start()
        try:
            assert ready.wait(20)
            assert service.snapshot().status is ResultStatus.ERROR
            failure = service.lifecycle_failure()
            assert failure.status is ResultStatus.ERROR
            assert failure.errors[0].message_key == "diagnostics.storage_unavailable"
        finally:
            release.set()
            thread.join(25)
        assert not thread.is_alive() and len(results)==1
        assert results[0].status is ResultStatus.OK
        assert service.snapshot().data.issue_count is None
        assert len(service.retained_receipts_fixture()) == 1


def test_replaced_anchor_fails_closed():
    with NativeDiagnosticCoordinator() as service:
        anchor = Path(service._root.path)/"diagnostics.bin"
        old = anchor.with_suffix(".old")
        anchor.rename(old)
        anchor.write_bytes(bytes(1))
        try:
            with pytest.raises(PathSafetyError,match="path_observation_changed"):
                service.inspect_fixture()
            assert service.snapshot().status is ResultStatus.ERROR
            assert service.lifecycle_failure().status is ResultStatus.ERROR
        finally:
            anchor.unlink()
            old.rename(anchor)
        assert service.retained_receipts_fixture() == ()


def test_live_task_membership_is_facade_local_and_terminal_identity_is_durable():
    with NativeDiagnosticCoordinator() as service:
        ref = TaskRef(uuid4(),TaskState.QUEUED,0,RevisionContext())
        event = TaskEvent(ref,0,"task.queued")
        assert service.record_task(event,ReadOperation.REFRESH,None).status is ResultStatus.OK
        terminal = TaskEvent(replace(ref,state=TaskState.SUCCEEDED),1,"task.end",
                             result_ref=ref.operation_id)
        result = Result(ResultStatus.OK,operation_id=ref.operation_id)
        with NativeDiagnosticCoordinator._attach_fixture(service._fixture_locator()) as again:
            assert again.snapshot().status is ResultStatus.PARTIAL
            assert again.snapshot().data.tasks == ()
            assert again.record_task(terminal,ReadOperation.REFRESH,None,result).status is ResultStatus.ERROR
            assert service.record_task(terminal,ReadOperation.REFRESH,None,result).status is ResultStatus.OK
            assert again.snapshot().data.tasks[0].task.state is TaskState.SUCCEEDED
            assert again.record_task(event,ReadOperation.REFRESH,None).status is ResultStatus.ERROR
        assert len(service.retained_receipts_fixture()) == 2


def test_backup_migration_and_retention_respect_native_gate():
    with NativeDiagnosticCoordinator() as service:
        assert service.lifecycle_failure().status is ResultStatus.OK
        backup = service.preview_backup_fixture()
        migration = service.preview_migration_fixture()
        with NativeDiagnosticCoordinator._attach_fixture(service._fixture_locator()) as again:
            with service._native(exclusive=False):
                assert again.preview_backup_fixture() == backup
                assert again.preview_migration_fixture() == migration
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    again.create_backup_fixture(backup,confirm=lambda _:True)
                assert again.apply_maintenance_fixture(migration,confirm=lambda _:True).status is ResultStatus.ERROR
            assert again.create_backup_fixture(backup,confirm=lambda _:True) == backup
            assert again.apply_maintenance_fixture(migration,confirm=lambda _:True).status is ResultStatus.OK
            retention = again.preview_retention_fixture(1)
            with service._native(exclusive=False):
                assert again.apply_maintenance_fixture(retention,confirm=lambda _:True).status is ResultStatus.ERROR
            assert again.apply_maintenance_fixture(retention,confirm=lambda _:True).status is ResultStatus.OK
        assert service.retained_backups_fixture() == (backup,)
        assert service.retention_status_fixture()["log_limit"] == 1
        assert service.snapshot().data.issue_count == 1


def _artifact_crash(locator,ready,release,point):
    with NativeDiagnosticCoordinator._attach_fixture(locator) as service:
        backup = service.preview_backup_fixture()
        def checkpoint(label):
            if label == point:
                ready.set()
                if not release.wait(30):
                    raise RuntimeError("artifact writer timeout")
                os._exit(79)
        service._checkpoint = checkpoint
        service.create_backup_fixture(backup,confirm=lambda _:True)
        os._exit(80)


@pytest.mark.parametrize("point,committed",[
    ("artifact:partial:BACKUP",False),
    ("artifact:published:BACKUP",True),
    ("artifact:partial:COMMITTED",True)])
def test_process_exit_during_backup_artifact_publication(point,committed):
    with NativeDiagnosticCoordinator() as service:
        assert service.lifecycle_failure().status is ResultStatus.OK
        before = service.snapshot().data
        backup = service.preview_backup_fixture()
        locator = service._fixture_locator()
        ctx = mp.get_context("spawn")
        ready,release = ctx.Event(),ctx.Event()
        proc = ctx.Process(target=_artifact_crash,args=(locator,ready,release,point))
        proc.start()
        try:
            assert ready.wait(30)
            with NativeDiagnosticCoordinator._attach_fixture(locator) as again:
                assert again.snapshot().status is ResultStatus.ERROR
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    again.inspect_artifact_recovery_fixture()
        finally:
            _finish(proc,release,79)
        assert service.snapshot().status is ResultStatus.ERROR
        with NativeDiagnosticCoordinator._attach_fixture(locator) as again:
            if point != "artifact:published:BACKUP":
                stage = again.inspect_artifact_recovery_fixture()
                with service._native(exclusive=False):
                    assert again.inspect_artifact_recovery_fixture() == stage
                    with pytest.raises(PathSafetyError,match="coordination_busy"):
                        again.reconcile_artifact_fixture(stage,confirm=lambda _:True)
                again.reconcile_artifact_fixture(stage,confirm=lambda _:True)
            assert again.reconcile_fixture(confirm=lambda _:True).outcome == ("COMMITTED" if committed else "GAP")
            assert again.retained_backups_fixture() == ((backup,) if committed else ())
        with NativeDiagnosticCoordinator._attach_fixture(locator) as again:
            assert again.snapshot().data == before
            assert again.inspect_fixture()["revision"] == backup.revision
