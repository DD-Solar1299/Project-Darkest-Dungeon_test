"""I12 private SQLite snapshot candidate over existing A19 semantics.

One trusted fixture owner at a time. No actual app path, native lock,
external log export, product authority or implicit retry.
Logical log deletion is not a secure erase claim.
"""
from dataclasses import dataclass, replace
import os
import re
from uuid import UUID
from pathlib import Path
import sqlite3
import stat
from tempfile import TemporaryDirectory, gettempdir
from threading import Lock

from dd_viewer.backend.runtime.diagnostic_storage import SessionDiagnosticStorage
from dd_viewer.backend.runtime.diagnostic_codec import (
    MAX_BYTES, MAX_LOGS, MAX_TASKS, MAX_ISSUES, MAX_SEEN,
    encode_diagnostics, decode_diagnostics, digest, canonical, diagnostic_format,
)
from dd_viewer.backend.services.common.diagnostics import DiagnosticService, rejected
from dd_viewer.shared.contracts.task import TaskEvent, TaskState
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorInfo, ErrorCode, ErrorCategory, Severity
from dd_viewer.shared.models.identity import require_uuid, Fingerprint
from dd_viewer.backend.runtime.diagnostic_journal import DiagnosticJournal, MAX_RECORD_BYTES, MAX_RECORDS
from dd_viewer.backend.runtime.diagnostic_backup import DiagnosticBackupStore, MAX_BACKUP_BYTES

_APP_ID = 0x44443132
_DB_LIMIT = 32 * 1024 * 1024
_DDL = """CREATE TABLE diagnostic_snapshot (
    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
    revision INTEGER NOT NULL CHECK(revision>=0),
    envelope BLOB NOT NULL CHECK(length(envelope)>0)
)"""


def _failure():
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(
        ErrorCode.IO_ERROR, ErrorCategory.IO, Severity.ERROR,
        "diagnostics.storage_unavailable"),))


def _unknown(data):
    return Result(ResultStatus.PARTIAL, data, warnings=(ErrorInfo(
        ErrorCode.IO_ERROR, ErrorCategory.TASK, Severity.WARNING,
        "diagnostics.historical_state_unknown"),))


@dataclass(frozen=True, slots=True)
class DiagnosticMaintenancePreview:
    kind: str
    revision: int
    source_schema: int
    target_schema: int
    log_limit: int
    removed_logs: int
    source_fingerprint: Fingerprint
    proposed_fingerprint: Fingerprint


class IsolatedDiagnosticService:
    """Existing Diagnostics protocol plus private fixture inspection."""

    def __init__(self, *, log_limit=MAX_LOGS, task_limit=MAX_TASKS, issue_limit=MAX_ISSUES):
        self._limits = self._check_limits(log_limit, task_limit, issue_limit)
        self._temporary = TemporaryDirectory(prefix="dd-i12-isolated-")
        self._root = Path(self._temporary.name)
        root = self._root.lstat()
        self._root_id = (root.st_dev, root.st_ino)
        self._init_local()
        try:
            with self._path.open("xb"):
                pass
            st = self._path.lstat()
            self._db_id = (st.st_dev, st.st_ino)
            con = self._connect()
            try:
                con.execute("PRAGMA journal_mode=DELETE")
                con.execute("PRAGMA synchronous=FULL")
                con.execute("PRAGMA secure_delete=ON")
                con.execute("BEGIN IMMEDIATE")
                con.execute(f"PRAGMA application_id={_APP_ID}")
                con.execute("PRAGMA user_version=1")
                con.execute(_DDL)
                con.execute("INSERT INTO diagnostic_snapshot VALUES(1,0,?)",
                            (encode_diagnostics(SessionDiagnosticStorage(), 0, ()),))
                con.commit()
            finally:
                con.close()
            self._read()
        except BaseException:
            self._temporary.cleanup()
            raise

    @staticmethod
    def _check_limits(log, task, issue):
        if any(type(n) is not int or not 1 <= n <= cap
               for n, cap in ((log, MAX_LOGS), (task, MAX_TASKS), (issue, MAX_ISSUES))):
            raise ValueError("bounded diagnostic limits required")
        return {"log_limit":log,"task_limit":task,"issue_limit":issue}

    def _init_local(self):
        self._gate = Lock()
        self._closed = False
        self._uncertain = False
        self._incomplete = False
        self._live = set()
        self._checkpoint = lambda _: None

    @property
    def _path(self):
        return self._root / "diagnostics.sqlite3"

    def _fixture_locator(self):
        self._guard()
        return self._root, self._root_id, self._db_id, tuple(self._limits.values())

    @classmethod
    def _attach_fixture(cls, locator):
        root, root_id, db_id, limits = locator
        if (not isinstance(root, Path) or not root.is_absolute()
                or not root.name.startswith("dd-i12-isolated-")
                or root.parent.resolve(strict=True) != Path(gettempdir()).resolve(strict=True)):
            raise ValueError("invalid diagnostic fixture locator")
        obj = cls.__new__(cls)
        obj._root, obj._root_id, obj._db_id, obj._temporary = root, root_id, db_id, None
        obj._limits = cls._check_limits(*limits)
        obj._init_local()
        obj._guard(allow_hot=True, allow_stage=True)
        return obj

    def _guard(self, *, allow_hot=False, allow_stage=False):
        if self._closed:
            raise RuntimeError("diagnostic fixture closed")
        root = self._root.lstat()
        st = self._path.lstat()
        if (not stat.S_ISDIR(root.st_mode) or (root.st_dev,root.st_ino) != self._root_id
                or getattr(root,"st_file_attributes",0) & 0x400
                or not stat.S_ISREG(st.st_mode) or st.st_nlink != 1
                or (st.st_dev,st.st_ino) != self._db_id or st.st_dev != root.st_dev
                or getattr(st,"st_file_attributes",0) & 0x400 or st.st_size > _DB_LIMIT):
            raise ValueError("unsafe diagnostic fixture path")
        stages = abandoned = 0
        for path in self._root.iterdir():
            if path == self._path:
                continue
            staged = path.name.endswith(".pending")
            name = path.name[:-8] if staged else path.name
            journal = re.fullmatch(r"diagnostic-attempt-[0-9a-f-]{36}-(PREPARING|COMMITTED|GAP)[.]json",name)
            backup = re.fullmatch(r"diagnostic-backup-[0-9]{4}-[0-9a-f]{64}[.]json",name)
            lost = re.fullmatch(r"diagnostic-attempt-[0-9a-f-]{36}-PREPARING[.]json[.]abandoned-[0-9a-f]{64}",name)
            if lost:
                abandoned += 1
                if abandoned > MAX_RECORDS:
                    raise ValueError("diagnostic abandoned evidence capacity")
            if staged:
                stages += 1
                if not allow_stage or stages != 1 or not (journal or backup):
                    raise ValueError("diagnostic artifact recovery required")
            if not journal and not backup and not lost and not (allow_hot and path.name == self._path.name+"-journal"):
                raise ValueError("diagnostic recovery required")
            obs = path.lstat()
            if (not stat.S_ISREG(obs.st_mode) or obs.st_nlink != 1 or obs.st_dev != root.st_dev
                    or getattr(obs,"st_file_attributes",0) & 0x400
                    or obs.st_size > (MAX_RECORD_BYTES if journal or lost else MAX_BACKUP_BYTES if backup else _DB_LIMIT)):
                raise ValueError("unsafe diagnostic evidence")

    def _artifact(self,path,limit,*,allow_stage=False):
        self._guard(allow_hot=True, allow_stage=allow_stage)
        before = path.lstat()
        if not 0 <= before.st_size <= limit or not stat.S_ISREG(before.st_mode):
            raise ValueError("invalid diagnostic evidence size")
        with path.open("rb") as stream:
            observed = os.fstat(stream.fileno())
            if (observed.st_dev,observed.st_ino,observed.st_size) != (before.st_dev,before.st_ino,before.st_size):
                raise ValueError("diagnostic evidence identity changed")
            raw = stream.read(limit+1)
        after = path.lstat()
        if len(raw) != before.st_size or (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) != (
                before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns):
            raise ValueError("diagnostic evidence changed")
        return raw

    def _write_artifact(self,path,raw):
        # Cooperative exclusive owner only. A final name is never used for
        # partial bytes; an interrupted unpublished stage needs explicit review.
        self._guard(allow_hot=True)
        if path.parent != self._root or path.exists():
            raise ValueError("diagnostic artifact target exists or is invalid")
        kind = "BACKUP" if path.name.startswith("diagnostic-backup-") else path.stem.rsplit("-",1)[-1]
        stage = path.with_name(path.name+".pending")
        split = max(1,len(raw)//2)
        with stage.open("xb") as stream:
            if stream.write(raw[:split]) != split:
                raise OSError("short diagnostic evidence write")
            stream.flush()
            self._checkpoint("artifact:partial:"+kind)
            if stream.write(raw[split:]) != len(raw)-split:
                raise OSError("short diagnostic evidence write")
            stream.flush()
            os.fsync(stream.fileno())
        limit = MAX_BACKUP_BYTES if kind == "BACKUP" else MAX_RECORD_BYTES
        if self._artifact(stage,limit,allow_stage=True) != raw:
            raise ValueError("diagnostic staged artifact readback mismatch")
        self._checkpoint("artifact:staged:"+kind)
        if self._artifact(stage,limit,allow_stage=True) != raw or path.exists():
            raise ValueError("diagnostic staged artifact changed")
        # Same-directory atomic publication, guarded by the fixture owner or
        # the native exclusive coordinator. No directory-fsync/power-loss claim.
        os.replace(stage,path)
        self._checkpoint("artifact:published:"+kind)
        if self._artifact(path,limit) != raw:
            raise ValueError("diagnostic published artifact readback mismatch")

    def _artifact_recovery_evidence(self):
        self._guard(allow_hot=True,allow_stage=True)
        stages = tuple(self._root.glob("*.pending"))
        if len(stages) != 1:
            raise ValueError("no unique unpublished diagnostic artifact")
        stage = stages[0]
        target = stage.with_name(stage.name[:-8])
        if target.exists():
            raise ValueError("diagnostic stage target already exists")
        raw = self._artifact(stage,MAX_BACKUP_BYTES,allow_stage=True)
        db = self._artifact(self._path,_DB_LIMIT,allow_stage=True)
        # Do not expose or persist the raw bytes in an approval projection.
        return (target.name,len(raw),Fingerprint(digest(raw)),Fingerprint(digest(db)))

    def inspect_artifact_recovery_fixture(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            return self._artifact_recovery_evidence()
        finally:
            self._gate.release()

    def reconcile_artifact_fixture(self,preview,*,confirm):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            if self._artifact_recovery_evidence() != preview or confirm(preview) is not True:
                raise PermissionError("explicit exact artifact recovery confirmation required")
            if self._artifact_recovery_evidence() != preview:
                raise ValueError("diagnostic artifact recovery evidence changed")
            # A partial PREPARING can be the only evidence of a lost
            # observation. Preserve it under an immutable digest-bound name
            # in one rename rather than creating a false clean restart.
            stage = self._root / (preview[0]+".pending")
            if preview[0].endswith("-PREPARING.json"):
                abandoned = self._root / (preview[0]+".abandoned-"+preview[2].digest)
                if abandoned.exists():
                    raise ValueError("diagnostic abandoned evidence already exists")
                os.replace(stage,abandoned)
                if digest(self._artifact(abandoned,MAX_RECORD_BYTES)) != preview[2].digest:
                    raise ValueError("diagnostic abandoned evidence changed")
            else:
                # The published PREPARING remains; normal reconciliation
                # checks exact DB/backup state. Never remove published files.
                stage.unlink()
            self._guard(allow_hot=True)
            self._incomplete = True
            return preview
        finally:
            self._gate.release()

    def _abandoned_preparing(self):
        paths = tuple(self._root.glob("diagnostic-attempt-*-PREPARING.json.abandoned-*"))
        for path in paths:
            if digest(self._artifact(path,MAX_RECORD_BYTES)) != path.name.rsplit("-",1)[-1]:
                raise ValueError("diagnostic abandoned evidence changed")
        return paths

    def _journal(self):
        initial = digest(encode_diagnostics(SessionDiagnosticStorage(),0,()))
        return DiagnosticJournal(self,initial)

    def _audit(self,observed):
        pending,receipts,rev,current,*_ = self._journal().scan()
        if pending is not None:
            raise ValueError("diagnostic recovery required")
        if (observed[1],digest(observed[3])) != (rev,current):
            raise ValueError("diagnostic snapshot lineage changed")
        DiagnosticBackupStore(self).scan()
        if self._abandoned_preparing() or any(r.outcome == "GAP" and r.kind != "BACKUP" for r in receipts):
            self._incomplete = True
        return receipts

    def _connect(self, *, allow_hot=False):
        self._guard(allow_hot=allow_hot)
        return sqlite3.connect(self._path.as_uri()+"?mode=rw", uri=True,
                               timeout=0,isolation_level=None)

    def _observe(self, con):
        if (con.execute("PRAGMA application_id").fetchone() != (_APP_ID,)
                or con.execute("PRAGMA user_version").fetchone() != (1,)
                or con.execute("PRAGMA journal_mode").fetchone() != ("delete",)
                or con.execute("PRAGMA quick_check").fetchall() != [("ok",)]
                or con.execute("SELECT type,name,sql FROM sqlite_master").fetchall()
                   != [("table","diagnostic_snapshot",_DDL)]):
            raise ValueError("diagnostic database schema or integrity mismatch")
        rows = con.execute("SELECT singleton,revision,length(envelope) FROM diagnostic_snapshot").fetchall()
        if (len(rows) != 1 or rows[0][0] != 1 or type(rows[0][1]) is not int
                or not 0 < rows[0][2] <= MAX_BYTES):
            raise ValueError("invalid diagnostic snapshot row")
        raw = con.execute("SELECT envelope FROM diagnostic_snapshot WHERE singleton=1").fetchone()[0]
        state, rev, seen = decode_diagnostics(raw)
        if rev != rows[0][1]:
            raise ValueError("diagnostic revision mismatch")
        return state, rev, seen, raw

    def _read(self):
        con = self._connect()
        try:
            con.execute("BEGIN")
            value = self._observe(con)
            con.rollback()
        finally:
            con.close()
        self._guard()
        return value

    def _projection(self, state):
        data = DiagnosticService(state, **self._limits).snapshot().data
        interrupted = any(not row.task.state.terminal and row.task.operation_id not in self._live
                          for row in data.tasks)
        if interrupted or state.issue_overflow or self._incomplete:
            # Never present historical RUNNING as a live worker or as failure.
            data = replace(data, tasks=tuple(row for row in data.tasks if row.task.state.terminal
                                              or row.task.operation_id in self._live),
                           issue_count=None)
            return _unknown(data)
        return Result(ResultStatus.OK, data)

    def _storage_failure(self):
        # A dropped observation can invalidate the completeness of the last
        # confirmed view. Session-local only; no durable gap receipt yet.
        self._incomplete = True
        return _failure()

    def _transaction(self, action, *, event=None, kind, maintenance=None):
        if not self._gate.acquire(blocking=False):
            return self._storage_failure()
        try:
            if self._uncertain:
                return self._storage_failure()
            con = self._connect()
            attempted = False
            try:
                con.execute("PRAGMA synchronous=FULL")
                con.execute("PRAGMA secure_delete=ON")
                con.execute("BEGIN IMMEDIATE")
                state, rev, seen, raw = self._observe(con)
                self._audit((state,rev,seen,raw))
                journal = self._journal()
                event_id = [str(event.task.operation_id),event.task.generation,event.sequence] if event is not None else None
                if event is not None:
                    op = event.task.operation_id
                    if event.task.state is TaskState.QUEUED:
                        if op in seen:
                            return rejected()
                        if len(seen) >= MAX_SEEN:
                            intent = journal.begin(kind,event_id,rev,digest(raw),digest(raw))
                            journal.finish(intent,"GAP")
                            return self._storage_failure()
                    elif op not in self._live:
                        return rejected()
                schema,limit = diagnostic_format(raw)
                if maintenance is not None:
                    try:
                        state,limit = maintenance((state,rev,seen,raw))
                    except PermissionError:
                        return rejected()
                    result = Result(ResultStatus.OK)
                else:
                    limits = dict(self._limits)
                    if limit is not None:
                        limits["log_limit"] = limit
                    service = DiagnosticService(state, **limits)
                    result = action(service)
                if result.status is not ResultStatus.OK:
                    return result
                if event is not None and event.task.state is TaskState.QUEUED:
                    seen = (*seen, op)
                if len(state.tasks) > self._limits["task_limit"]:
                    intent = journal.begin(kind,event_id,rev,digest(raw),digest(raw))
                    journal.finish(intent,"GAP")
                    return self._storage_failure()
                proposed = encode_diagnostics(state, rev+1, seen, log_limit=limit)
                intent = journal.begin(kind,event_id,rev,digest(raw),digest(proposed))
                self._checkpoint("diagnostics:after_intent")
                if con.execute("UPDATE diagnostic_snapshot SET revision=?,envelope=? "
                               "WHERE singleton=1 AND revision=? AND envelope=?",
                               (rev+1, proposed, rev, raw)).rowcount != 1:
                    raise ValueError("stale diagnostic snapshot")
                if self._observe(con)[3] != proposed:
                    raise ValueError("diagnostic transaction readback mismatch")
                self._checkpoint("diagnostics:before_commit")
                attempted = True
                con.commit()
                self._checkpoint("diagnostics:after_commit")
            except BaseException:
                if attempted:
                    self._uncertain = True
                raise
            finally:
                if con.in_transaction:
                    con.rollback()
                con.close()
            try:
                confirmed = self._read()
                if confirmed[3] != proposed:
                    raise ValueError("diagnostic commit readback changed")
                journal.finish(intent,"COMMITTED")
                self._audit(confirmed)
            except BaseException:
                self._uncertain = True
                raise
            if event is not None:
                if event.task.state.terminal:
                    self._live.discard(op)
                elif event.task.state is TaskState.QUEUED:
                    self._live.add(op)
            return self._projection(confirmed[0])
        except (OSError, ValueError, TypeError, RuntimeError, sqlite3.Error, OverflowError):
            # Do not recursively log a diagnostic storage failure or alter
            # the business result that supplied the original observation.
            return self._storage_failure()
        finally:
            self._gate.release()

    def snapshot(self):
        if not self._gate.acquire(blocking=False):
            return _failure()
        try:
            if self._uncertain:
                return _failure()
            observed = self._read()
            self._audit(observed)
            return self._projection(observed[0])
        except (OSError, ValueError, TypeError, RuntimeError, sqlite3.Error):
            return _failure()
        finally:
            self._gate.release()

    def list_errors(self, source_id=None):
        if source_id is not None:
            require_uuid(source_id, "source_id")
        result = self.snapshot()
        if result.status is ResultStatus.ERROR:
            return result
        return replace(result, data=tuple(i for i in result.data.issues if i.resolved_at is None
                       and (source_id is None or i.source_id == source_id)))

    def record_task(self, event, operation, source_id, result=None):
        if not isinstance(event, TaskEvent):
            return rejected()
        return self._transaction(lambda service: service.record_task(event,operation,source_id,result),
                                 event=event,kind="TASK")

    def lifecycle_failure(self):
        return self._transaction(lambda service: service.lifecycle_failure(),kind="LIFECYCLE")

    def delete_logs(self, ids, *, confirmed):
        return self._transaction(lambda service: service.delete_logs(ids,confirmed=confirmed),kind="DELETE_LOGS")

    def inspect_fixture(self):
        """Read-only observation, not authority or a recovery grant."""
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            observed = self._read()
            receipts = self._audit(observed)
            state, rev, seen, raw = observed
            return {"revision":rev, "historical_active":tuple(row.task.operation_id
                     for row in state.tasks.values() if not row.task.state.terminal
                     and row.task.operation_id not in self._live),
                    "seen_operations":len(seen), "uncertain":self._uncertain,
                    "session_incomplete":self._incomplete,
                    "durable_gaps":sum(r.outcome=="GAP" and r.kind!="BACKUP" for r in receipts),
                    "abandoned_preparing":len(self._abandoned_preparing())}
        finally:
            self._gate.release()

    def _recovery_evidence(self):
        self._guard(allow_hot=True)
        pending,_,rev,current,tip,_ = self._journal().scan()
        if pending is None:
            raise ValueError("no pending diagnostic attempt")
        db = self._artifact(self._path,_DB_LIMIT)
        sidecar = self._root / (self._path.name+"-journal")
        hot = self._artifact(sidecar,_DB_LIMIT) if sidecar.exists() else None
        # SQLite may recover the rollback journal in a disposable copy only.
        # Do not keep raw historical logs in an additional durable backup.
        with TemporaryDirectory(prefix="dd-i12-recovery-preview-") as tmp:
            path = Path(tmp)/self._path.name
            path.write_bytes(db)
            if hot is not None:
                (path.parent/sidecar.name).write_bytes(hot)
            con = sqlite3.connect(path.as_uri()+"?mode=rw",uri=True,timeout=0,isolation_level=None)
            try:
                observed = self._observe(con)
            finally:
                con.close()
        if self._artifact(self._path,_DB_LIMIT) != db or (
                self._artifact(sidecar,_DB_LIMIT) if sidecar.exists() else None) != hot:
            raise ValueError("diagnostic recovery evidence changed")
        actual = (observed[1],digest(observed[3]))
        backups = DiagnosticBackupStore(self).scan(allow_pending=True)
        if pending["kind"] == "BACKUP":
            if actual != (rev,current) or hot is not None:
                raise ValueError("diagnostic backup recovery snapshot changed")
            action = ("COMMITTED" if backups and backups[-1].fingerprint.digest == pending["new"]
                      else "GAP")
        elif actual == (rev,current):
            action = "GAP"
        elif actual == (rev+1,pending["new"]) and pending["new"] != current:
            action = "COMMITTED"
        else:
            raise ValueError("diagnostic recovery outcome unknown")
        binding = Fingerprint(digest(canonical([tip,action,digest(db),
                                                 digest(hot) if hot is not None else None,
                                                 [item.fingerprint.digest for item in backups]])))
        return (action,UUID(pending["attempt"]),binding),pending,actual

    def inspect_recovery_fixture(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            return self._recovery_evidence()[0]
        finally:
            self._gate.release()

    def reconcile_fixture(self, *, confirm, checkpoint=lambda _: None):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            evidence = self._recovery_evidence()
            observation,pending,actual = evidence
            if confirm(observation) is not True:
                raise PermissionError("explicit diagnostic recovery confirmation required")
            if self._recovery_evidence() != evidence:
                raise ValueError("diagnostic recovery evidence changed")
            sidecar = self._root / (self._path.name+"-journal")
            prior_sidecar = self._artifact(sidecar,_DB_LIMIT) if sidecar.exists() else None
            con = self._connect(allow_hot=True)
            try:
                # SQLite applies its own rollback protocol after explicit
                # confirmation of the exact copy-derived observation.
                state,rev,seen,raw = self._observe(con)
                if (rev,digest(raw)) != actual:
                    raise ValueError("diagnostic recovery readback changed")
            finally:
                con.close()
            # SQLite can leave a non-hot journal with a zeroed header after
            # a process exits before commit. Only remove unchanged residual
            # evidence under an explicitly confirmed GAP with exact old DB.
            if sidecar.exists():
                residual = self._artifact(sidecar,_DB_LIMIT)
                if (observation[0] != "GAP" or residual != prior_sidecar
                        or len(residual) < 8 or residual[:8] != bytes(8)):
                    raise ValueError("unclassified diagnostic rollback journal")
                sidecar.unlink()
            self._guard()
            checked = self._read()
            if (checked[1],digest(checked[3])) != actual:
                raise ValueError("diagnostic recovered snapshot changed")
            checkpoint("recovery:after_sqlite")
            if self._read()[3] != checked[3]:
                raise ValueError("diagnostic recovery evidence changed")
            receipt = self._journal().finish(pending,observation[0],recovery=observation[2].digest)
            self._uncertain = False
            self._audit(self._read())
            return receipt
        finally:
            self._gate.release()

    def retained_receipts_fixture(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            return self._audit(self._read())
        finally:
            self._gate.release()

    def preview_backup_fixture(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            observed = self._read()
            self._audit(observed)
            return DiagnosticBackupStore(self).prepare(observed)[0]
        finally:
            self._gate.release()

    def create_backup_fixture(self,preview,*,confirm):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            observed = self._read()
            self._audit(observed)
            store = DiagnosticBackupStore(self)
            if store.prepare(observed)[0] != preview:
                raise ValueError("stale diagnostic backup preview")
            return store.create(observed,confirm=confirm)
        finally:
            self._gate.release()

    def retained_backups_fixture(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            self._audit(self._read())
            return DiagnosticBackupStore(self).scan()
        finally:
            self._gate.release()

    def _maintenance_plan(self,observed,kind,limit):
        state,rev,seen,raw = observed
        schema,persisted = diagnostic_format(raw)
        if kind == "MIGRATION":
            if schema != 1 or limit is not None:
                raise ValueError("unsupported diagnostic migration")
            limit = self._limits["log_limit"]
        elif kind != "RETENTION" or schema != 2:
            raise ValueError("retention requires migrated envelope")
        if type(limit) is not int or not 1 <= limit <= MAX_LOGS:
            raise ValueError("invalid diagnostic retention limit")
        copy,_,_ = decode_diagnostics(raw)
        removed = max(0,len(copy.logs)-limit)
        if kind == "MIGRATION" and removed:
            raise ValueError("migration must preserve every log")
        if removed:
            del copy.logs[:removed]
            copy.log_truncated = True
        proposed = encode_diagnostics(copy,rev+1,seen,log_limit=limit)
        check,new_rev,new_seen = decode_diagnostics(proposed)
        if (new_rev != rev+1 or new_seen != seen or check.issues != state.issues
                or check.tasks != state.tasks or check.issue_overflow != state.issue_overflow
                or check.logs != state.logs[removed:]):
            raise ValueError("diagnostic transform changed protected data")
        preview = DiagnosticMaintenancePreview(kind,rev,schema,2,limit,removed,
                    Fingerprint(digest(raw)),Fingerprint(digest(proposed)))
        return preview,copy,limit

    def _preview_maintenance(self,kind,limit):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            observed = self._read()
            self._audit(observed)
            return self._maintenance_plan(observed,kind,limit)[0]
        finally:
            self._gate.release()

    def preview_migration_fixture(self):
        return self._preview_maintenance("MIGRATION",None)

    def preview_retention_fixture(self,log_limit):
        return self._preview_maintenance("RETENTION",log_limit)

    def apply_maintenance_fixture(self,preview,*,confirm):
        if type(preview) is not DiagnosticMaintenancePreview or preview.kind not in ("MIGRATION","RETENTION"):
            return rejected()
        def prepare(observed):
            limit = None if preview.kind == "MIGRATION" else preview.log_limit
            exact,copy,new_limit = self._maintenance_plan(observed,preview.kind,limit)
            if exact != preview or confirm(exact) is not True:
                raise PermissionError("stale or unconfirmed diagnostic maintenance")
            # Migration requires a pre-existing review backup of the exact
            # old revision. It intentionally excludes all log rows.
            if preview.kind == "MIGRATION" and not any(
                    item.revision == preview.revision and item.source_fingerprint == preview.source_fingerprint
                    for item in DiagnosticBackupStore(self).scan()):
                raise PermissionError("exact diagnostic backup required")
            if self._maintenance_plan(observed,preview.kind,limit)[0] != exact:
                raise ValueError("diagnostic maintenance changed")
            return copy,new_limit
        return self._transaction(None,kind=preview.kind,maintenance=prepare)

    def retention_status_fixture(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            observed = self._read()
            self._audit(observed)
            schema,limit = diagnostic_format(observed[3])
            return {"schema":schema,"log_limit":limit if limit is not None else self._limits["log_limit"],
                    "persistent":schema==2,"log_count":len(observed[0].logs),
                    "automatic_backup_deletion":False,"restore_allowed":False}
        finally:
            self._gate.release()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("diagnostic fixture busy")
        try:
            if not self._closed:
                self._closed = True
                if self._temporary is not None:
                    self._temporary.cleanup()
        finally:
            self._gate.release()
