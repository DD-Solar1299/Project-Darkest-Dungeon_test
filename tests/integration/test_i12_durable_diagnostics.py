"""I12 synthetic app-only diagnostic persistence, existing A19 behavior."""
from dataclasses import replace
from contextlib import closing
from uuid import uuid4
import sqlite3
import pytest

from dd_viewer.backend.runtime.durable_diagnostics import IsolatedDiagnosticService
from dd_viewer.backend.runtime.diagnostic_codec import encode_diagnostics, decode_diagnostics
from dd_viewer.backend.runtime.diagnostic_storage import SessionDiagnosticStorage
from dd_viewer.shared.contracts.task import TaskRef, TaskState, TaskEvent
from dd_viewer.shared.contracts.read_session import ReadOperation, SourceUpdate, SourceRow
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.models.identity import RevisionContext, SourceRef, SourceType, SourceStatus
from dd_viewer.shared.errors import ErrorInfo, ErrorCode, ErrorCategory, Severity
from dd_viewer.shared.models.diagnostics import DiagnosticLog


def _queued(service, source=None, revision=0):
    ref = TaskRef(uuid4(),TaskState.QUEUED,0,RevisionContext(source_revision=revision))
    event = TaskEvent(ref,0,"task.queued")
    assert service.record_task(event,ReadOperation.REFRESH,source).status is ResultStatus.OK
    return ref


def _terminal(service, ref, source, result):
    state = {ResultStatus.OK:TaskState.SUCCEEDED,ResultStatus.PARTIAL:TaskState.PARTIAL,
             ResultStatus.ERROR:TaskState.FAILED}[result.status]
    return service.record_task(TaskEvent(replace(ref,state=state),1,"task.done",
        result_ref=ref.operation_id),ReadOperation.REFRESH,source,
        replace(result,operation_id=ref.operation_id))


def _warning():
    return Result(ResultStatus.PARTIAL,warnings=(ErrorInfo(
        ErrorCode.IO_ERROR,ErrorCategory.SOURCE,Severity.WARNING,"source.refresh_not_published"),))


def test_clean_reopen_dedup_and_log_deletion_independent_of_issues():
    with IsolatedDiagnosticService() as service:
        sid = uuid4()
        for _ in range(2):
            assert _terminal(service,_queued(service,sid),sid,_warning()).status is ResultStatus.OK
        before = service.snapshot().data
        assert before.issue_count == 1 and before.issues[0].occurrences == 2
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as reopened:
            assert reopened.snapshot().data == before
            assert reopened.delete_logs(None,confirmed=False).status is ResultStatus.ERROR
            assert reopened.delete_logs(None,confirmed=True).data.logs == ()
            assert reopened.snapshot().data.issues == before.issues
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as again:
            assert again.snapshot().data.logs == ()
            assert again.snapshot().data.issue_count == 1


def test_redaction_persisted_without_raw_results_or_paths():
    with IsolatedDiagnosticService() as service:
        ref = _queued(service)
        error = ErrorInfo(ErrorCode.IO_ERROR,ErrorCategory.IO,Severity.ERROR,
                          "C:/private/secret-token",safe_context={"token":"secret-token"})
        original = Result(ResultStatus.ERROR,errors=(error,))
        assert _terminal(service,ref,None,original).status is ResultStatus.OK
        state, rev, seen, raw = service._read()
        assert b"secret-token" not in raw and b"C:/private" not in raw
        assert b"diagnostics.redacted" in raw
        assert decode_diagnostics(raw)[1:] == (rev, seen)
        assert original.errors[0] == error


def test_exact_refresh_resolution_survives_reopen():
    with IsolatedDiagnosticService() as service:
        sid = uuid4()
        _terminal(service,_queued(service,sid),sid,_warning())
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as again:
            ref = SourceRef(sid,SourceType.USER_CUSTOM,uuid4(),1,SourceStatus.CANDIDATE)
            def success(rev):
                return Result(ResultStatus.OK,SourceUpdate((SourceRow(replace(ref,source_revision=rev),
                    "private path",SourceStatus.CANDIDATE,"READY",1),),
                    message_key="source.refresh_committed"))
            _terminal(again,_queued(again,sid,1),sid,success(1))
            assert again.snapshot().data.issue_count == 1
            _terminal(again,_queued(again,sid,0),sid,success(0))
            assert again.snapshot().data.issue_count == 0
        assert service.snapshot().data.issues[0].resolved_at is not None


def test_restart_historical_active_is_unknown_not_running_or_failed():
    with IsolatedDiagnosticService() as service:
        ref = _queued(service)
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as again:
            result = again.snapshot()
            assert result.status is ResultStatus.PARTIAL and result.data.issue_count is None
            assert result.data.tasks == ()
            assert again.inspect_fixture()["historical_active"] == (ref.operation_id,)
            assert again.record_task(TaskEvent(ref,0,"task.queued"),ReadOperation.REFRESH,None).status is ResultStatus.ERROR
            assert _terminal(again,ref,None,Result(ResultStatus.OK)).status is ResultStatus.ERROR


def test_overflow_and_truncation_persist_without_false_zero():
    with IsolatedDiagnosticService(log_limit=2,issue_limit=1) as service:
        for _ in range(2):
            sid = uuid4()
            _terminal(service,_queued(service,sid),sid,_warning())
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as again:
            data = again.snapshot().data
            assert data.issue_count is None and data.log_truncated and len(data.logs) == 2
            assert again.delete_logs(None,confirmed=True).data.issue_count is None


def test_evicted_task_cannot_be_replayed_as_new():
    with IsolatedDiagnosticService(task_limit=1) as service:
        ref = _queued(service)
        _terminal(service,ref,None,Result(ResultStatus.OK))
        _terminal(service,_queued(service),None,Result(ResultStatus.OK))
        assert len(service.snapshot().data.tasks) == 1
        assert service.record_task(TaskEvent(ref,0,"task.queued"),ReadOperation.REFRESH,None).status is ResultStatus.ERROR


@pytest.mark.parametrize("point", ["diagnostics:before_commit","diagnostics:after_commit"])
def test_transaction_failure_and_clean_reopen_without_recursive_log(point):
    with IsolatedDiagnosticService() as service:
        before = service.inspect_fixture()["revision"]
        def fail(label):
            if label == point:
                raise OSError("private failure text")
        service._checkpoint = fail
        result = service.lifecycle_failure()
        assert result.status is ResultStatus.ERROR and result.data is None
        assert "private failure text" not in repr(result)
        assert service.snapshot().status is ResultStatus.ERROR
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as again:
            committed = point.endswith("after_commit")
            assert again.inspect_recovery_fixture()[0] == ("COMMITTED" if committed else "GAP")
            with pytest.raises(PermissionError):
                again.reconcile_fixture(confirm=lambda _:False)
            receipt = again.reconcile_fixture(confirm=lambda _:True)
            assert receipt.revision == before + int(committed)
            assert again.snapshot().data.issue_count == (1 if committed else None)
            assert again.inspect_fixture()["durable_gaps"] == int(not committed)


@pytest.mark.parametrize("mode", ["missing","schema","envelope","sidecar"])
def test_missing_or_damaged_store_never_becomes_empty(mode):
    with IsolatedDiagnosticService() as service:
        service.lifecycle_failure()
        if mode == "missing":
            service._path.unlink()
        elif mode == "sidecar":
            (service._root/"diagnostics.sqlite3-journal").write_bytes(b"uncertain")
        else:
            with closing(sqlite3.connect(service._path)) as con:
                if mode == "schema":
                    con.execute("PRAGMA user_version=2")
                else:
                    con.execute("UPDATE diagnostic_snapshot SET envelope=?",(b"corrupt",))
                con.commit()
        assert service.snapshot().status is ResultStatus.ERROR
        assert service.lifecycle_failure().status is ResultStatus.ERROR
        if mode == "missing":
            assert not service._path.exists()


def test_codec_rejects_unapproved_message_key_and_wrong_schema():
    from datetime import datetime,timezone
    state = SessionDiagnosticStorage()
    state.logs.append(DiagnosticLog(uuid4(),datetime.now(timezone.utc).isoformat(),
                     Severity.INFO,"private raw message",None,None,None))
    with pytest.raises(ValueError):
        encode_diagnostics(state,0,())
    raw = encode_diagnostics(SessionDiagnosticStorage(),0,())
    with pytest.raises(ValueError):
        decode_diagnostics(raw+b" ")

def test_capacity_refusal_marks_same_session_incomplete_without_dropping_live_tasks():
    with IsolatedDiagnosticService(task_limit=1) as service:
        first = _queued(service)
        second = TaskRef(uuid4(),TaskState.QUEUED,0,RevisionContext())
        refused = service.record_task(TaskEvent(second,0,"task.queued"),ReadOperation.REFRESH,None)
        assert refused.status is ResultStatus.ERROR
        view = service.snapshot()
        assert view.status is ResultStatus.PARTIAL and view.data.issue_count is None
        assert tuple(row.task for row in view.data.tasks) == (first,)
        assert service.inspect_fixture()["seen_operations"] == 1
        assert service.inspect_fixture()["session_incomplete"]
        assert _terminal(service,first,None,Result(ResultStatus.OK)).status is ResultStatus.PARTIAL

def _crash_diagnostic(pipe,point):
    import os
    with IsolatedDiagnosticService() as service:
        pipe.send(service._fixture_locator())
        pipe.close()
        def crash(label):
            if label == point:
                os._exit(79)
        service._checkpoint = crash
        service.lifecycle_failure()
        os._exit(80)


@pytest.mark.parametrize("point",["diagnostics:after_intent","diagnostics:before_commit","diagnostics:after_commit"])
def test_process_exit_copy_preview_and_explicit_recovery(point):
    import multiprocessing as mp
    import shutil
    ctx = mp.get_context("spawn")
    parent,child = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_crash_diagnostic,args=(child,point))
    locator = None
    proc.start()
    child.close()
    try:
        assert parent.poll(30)
        locator = parent.recv()
        proc.join(30)
        assert proc.exitcode == 79
        with IsolatedDiagnosticService._attach_fixture(locator) as again:
            before = {p.name:p.read_bytes() for p in again._root.iterdir()}
            assert again.snapshot().status is ResultStatus.ERROR
            expected = "COMMITTED" if point.endswith("after_commit") else "GAP"
            assert again.inspect_recovery_fixture()[0] == expected
            assert {p.name:p.read_bytes() for p in again._root.iterdir()} == before
            receipt = again.reconcile_fixture(confirm=lambda _:True)
            assert receipt.outcome == expected and receipt.recovery_fingerprint is not None
        with IsolatedDiagnosticService._attach_fixture(locator) as again:
            assert again.retained_receipts_fixture() == (receipt,)
            assert again.snapshot().data.issue_count == (1 if expected=="COMMITTED" else None)
    finally:
        parent.close()
        if proc.is_alive():
            proc.kill()
            proc.join(5)
        proc.close()
        if locator is not None:
            shutil.rmtree(locator[0])


def test_gap_receipt_survives_reopen_and_log_deletion():
    with IsolatedDiagnosticService(task_limit=1) as service:
        ref = _queued(service)
        second = TaskRef(uuid4(),TaskState.QUEUED,0,RevisionContext())
        assert service.record_task(TaskEvent(second,0,"task.queued"),ReadOperation.REFRESH,None).status is ResultStatus.ERROR
        _terminal(service,ref,None,Result(ResultStatus.OK))
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as again:
            assert again.inspect_fixture()["durable_gaps"] == 1
            assert again.delete_logs(None,confirmed=True).data.issue_count is None
            assert again.inspect_fixture()["durable_gaps"] == 1
            assert [r.outcome for r in again.retained_receipts_fixture()] == ["COMMITTED","GAP","COMMITTED","COMMITTED"]


@pytest.mark.parametrize("mode",["missing","corrupt"])
def test_journal_damage_blocks_normal_snapshot(mode):
    with IsolatedDiagnosticService() as service:
        service.lifecycle_failure()
        path = next(service._root.glob("diagnostic-attempt-*-PREPARING.json"))
        if mode == "missing":
            path.unlink()
        else:
            path.write_bytes(b"corrupt")
        assert service.snapshot().status is ResultStatus.ERROR


def test_recovery_confirmation_detects_changed_evidence():
    with IsolatedDiagnosticService() as service:
        def fail(point):
            if point=="diagnostics:after_intent":
                raise OSError("interrupted")
        service._checkpoint=fail
        assert service.lifecycle_failure().status is ResultStatus.ERROR
        def mutate(_):
            next(service._root.glob("diagnostic-attempt-*-PREPARING.json")).write_bytes(b"corrupt")
            return True
        with pytest.raises(ValueError):
            service.reconcile_fixture(confirm=mutate)
        assert service.snapshot().status is ResultStatus.ERROR

def test_recovery_interruption_after_sqlite_reconciles_without_replaying():
    with IsolatedDiagnosticService() as service:
        def fail(point):
            if point == "diagnostics:after_commit":
                raise OSError("commit response interrupted")
        service._checkpoint = fail
        assert service.lifecycle_failure().status is ResultStatus.ERROR
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as reopened:
            def interrupt(point):
                assert point == "recovery:after_sqlite"
                raise OSError("recovery interrupted")
            with pytest.raises(OSError):
                reopened.reconcile_fixture(confirm=lambda _:True,checkpoint=interrupt)
            assert reopened.snapshot().status is ResultStatus.ERROR
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as reopened:
            receipt = reopened.reconcile_fixture(confirm=lambda _:True)
            assert receipt.outcome == "COMMITTED" and receipt.revision == 1
            assert reopened.snapshot().data.issue_count == 1
            assert reopened.retained_receipts_fixture() == (receipt,)


def _migrate(service):
    preview = service.preview_backup_fixture()
    service.create_backup_fixture(preview,confirm=lambda _:True)
    migration = service.preview_migration_fixture()
    return service.apply_maintenance_fixture(migration,confirm=lambda _:True)


def test_backup_excludes_log_rows_and_survives_log_deletion():
    import json
    with IsolatedDiagnosticService() as service:
        service.lifecycle_failure()
        before = service.snapshot().data
        preview = service.preview_backup_fixture()
        with pytest.raises(PermissionError):
            service.create_backup_fixture(preview,confirm=lambda _:False)
        assert service.create_backup_fixture(preview,confirm=lambda _:True) == preview
        path = next(service._root.glob("diagnostic-backup-*.json"))
        row,_ = json.loads(path.read_bytes())
        state,rev,seen = decode_diagnostics(row["projection"].encode("ascii"))
        assert not state.logs and len(state.issues)==len(before.issues)
        assert str(before.logs[0].log_id).encode() not in path.read_bytes()
        assert service.delete_logs(None,confirmed=True).data.logs == ()
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as again:
            assert again.retained_backups_fixture() == (preview,)
            assert again.snapshot().data.logs == ()
            assert again.snapshot().data.issues == before.issues


def test_migration_preserves_projection_and_operation_identity():
    with IsolatedDiagnosticService() as service:
        sid = uuid4()
        _terminal(service,_queued(service,sid),sid,_warning())
        before = service.snapshot().data
        preview = service.preview_migration_fixture()
        assert service.apply_maintenance_fixture(preview,confirm=lambda _:True).status is ResultStatus.ERROR
        backup = service.preview_backup_fixture()
        service.create_backup_fixture(backup,confirm=lambda _:True)
        assert service.apply_maintenance_fixture(preview,confirm=lambda _:True).data == before
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as again:
            assert again.snapshot().data == before
            assert again.retention_status_fixture()["schema"] == 2
            assert again.retained_receipts_fixture()[-1].kind == "MIGRATION"
            assert again.lifecycle_failure().status is ResultStatus.OK
            assert again.retention_status_fixture()["schema"] == 2


def test_persistent_retention_trims_only_logs_and_applies_after_reopen():
    with IsolatedDiagnosticService() as service:
        for _ in range(3):
            _terminal(service,_queued(service),None,_warning())
        assert _migrate(service).status is ResultStatus.OK
        before = service.snapshot().data
        preview = service.preview_retention_fixture(2)
        assert preview.removed_logs == len(before.logs)-2
        result = service.apply_maintenance_fixture(preview,confirm=lambda _:True)
        assert result.data.logs == before.logs[:2]
        assert result.data.issues == before.issues
        assert result.data.tasks == before.tasks
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as again:
            assert again.retention_status_fixture()["log_limit"] == 2
            again.lifecycle_failure()
            assert len(again.snapshot().data.logs) == 2
            assert again.retained_receipts_fixture()[-2].kind == "RETENTION"


@pytest.mark.parametrize("point",["diagnostics:before_commit","diagnostics:after_commit"])
def test_migration_recovers_exact_old_or_new_schema(point):
    with IsolatedDiagnosticService() as service:
        backup = service.preview_backup_fixture()
        service.create_backup_fixture(backup,confirm=lambda _:True)
        preview = service.preview_migration_fixture()
        def fail(label):
            if label == point:
                raise OSError("interrupted migration")
        service._checkpoint=fail
        assert service.apply_maintenance_fixture(preview,confirm=lambda _:True).status is ResultStatus.ERROR
        with IsolatedDiagnosticService._attach_fixture(service._fixture_locator()) as again:
            committed = point.endswith("after_commit")
            receipt = again.reconcile_fixture(confirm=lambda _:True)
            assert receipt.kind == "MIGRATION"
            assert receipt.outcome == ("COMMITTED" if committed else "GAP")
            assert again.retention_status_fixture()["schema"] == (2 if committed else 1)
            assert again.retained_backups_fixture() == (backup,)


def test_stale_backup_and_corrupt_backup_fail_closed():
    with IsolatedDiagnosticService() as service:
        preview = service.preview_backup_fixture()
        service.lifecycle_failure()
        with pytest.raises(ValueError,match="stale"):
            service.create_backup_fixture(preview,confirm=lambda _:True)
        service.create_backup_fixture(service.preview_backup_fixture(),confirm=lambda _:True)
        next(service._root.glob("diagnostic-backup-*.json")).write_bytes(b"corrupt")
        assert service.snapshot().status is ResultStatus.ERROR


@pytest.mark.parametrize("mode",["tail","all"])
def test_committed_backup_receipts_detect_deleted_prefix(mode):
    with IsolatedDiagnosticService() as service:
        service.lifecycle_failure()
        for _ in range(2):
            preview = service.preview_backup_fixture()
            service.create_backup_fixture(preview,confirm=lambda _:True)
        paths = sorted(service._root.glob("diagnostic-backup-*.json"))
        for path in (paths[-1:] if mode=="tail" else paths):
            path.unlink()
        assert service.snapshot().status is ResultStatus.ERROR
        with pytest.raises(ValueError,match="receipt chain"):
            service.retained_backups_fixture()


@pytest.mark.parametrize("point,committed",[
    ("artifact:partial:BACKUP",False),("artifact:staged:BACKUP",False),
    ("artifact:published:BACKUP",True),("artifact:partial:COMMITTED",True)])
def test_backup_interruption_exact_recovery(point,committed):
    with IsolatedDiagnosticService() as service:
        service.lifecycle_failure()
        before = service.snapshot().data
        locator = service._fixture_locator()
        backup = service.preview_backup_fixture()
        def fail(label):
            if label == point:
                raise OSError("interrupted backup publication")
        service._checkpoint = fail
        with pytest.raises(OSError):
            service.create_backup_fixture(backup,confirm=lambda _:True)
        with IsolatedDiagnosticService._attach_fixture(locator) as again:
            assert again.snapshot().status is ResultStatus.ERROR
            if tuple(again._root.glob("*.pending")):
                stage = again.inspect_artifact_recovery_fixture()
                with pytest.raises(PermissionError):
                    again.reconcile_artifact_fixture(stage,confirm=lambda _:False)
                assert again.reconcile_artifact_fixture(stage,confirm=lambda _:True) == stage
            receipt = again.reconcile_fixture(confirm=lambda _:True)
            assert receipt.kind == "BACKUP"
            assert receipt.outcome == ("COMMITTED" if committed else "GAP")
            assert again.retained_backups_fixture() == ((backup,) if committed else ())
            assert again.inspect_fixture()["revision"] == backup.revision
        with IsolatedDiagnosticService._attach_fixture(locator) as again:
            assert again.snapshot().data == before


@pytest.mark.parametrize("phase,committed",[("PREPARING",False),("COMMITTED",True)])
def test_unpublished_journal_stage_is_not_terminal_evidence(phase,committed):
    with IsolatedDiagnosticService() as service:
        locator = service._fixture_locator()
        def fail(label):
            if label == "artifact:partial:"+phase:
                raise OSError("interrupted journal publication")
        service._checkpoint = fail
        assert service.lifecycle_failure().status is ResultStatus.ERROR
        with IsolatedDiagnosticService._attach_fixture(locator) as again:
            assert again.snapshot().status is ResultStatus.ERROR
            stage = again.inspect_artifact_recovery_fixture()
            path = next(again._root.glob("*.pending"))
            with pytest.raises(ValueError,match="changed"):
                def mutate(_):
                    path.write_bytes(b"changed")
                    return True
                again.reconcile_artifact_fixture(stage,confirm=mutate)
            again.reconcile_artifact_fixture(again.inspect_artifact_recovery_fixture(),confirm=lambda _:True)
            if committed:
                assert again.reconcile_fixture(confirm=lambda _:True).outcome == "COMMITTED"
            assert again.inspect_fixture()["revision"] == int(committed)
        with IsolatedDiagnosticService._attach_fixture(locator) as again:
            assert again.snapshot().data.issue_count == (1 if committed else None)
            assert again.inspect_fixture()["abandoned_preparing"] == int(not committed)
            if not committed:
                abandoned = next(again._root.glob("*.abandoned-*"))
                abandoned.write_bytes(b"corrupt")
                assert again.snapshot().status is ResultStatus.ERROR
