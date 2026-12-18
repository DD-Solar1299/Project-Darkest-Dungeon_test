"""I12 native coordination candidate; cooperating private fixtures only.

Reuse I08 held-handle LockFileEx over a dedicated immutable anchor. The
mutable SQLite root is observed, not held deny-delete. Keep one raw service
per facade so accepted live operations never transfer to another process.
"""
from contextlib import contextmanager
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory, gettempdir
from threading import Lock

from dd_viewer.backend.runtime.durable_diagnostics import IsolatedDiagnosticService, _failure
from dd_viewer.backend.workspace.windows_path_guard import (
    RootObservation, ExistingPathObservation, guard_existing, hold_coordination, observe_root,
)
from dd_viewer.shared.contracts.result import ResultStatus

_ANCHOR = "diagnostics.bin"


class NativeDiagnosticCoordinator:
    """Existing A19 interface under native shared/exclusive fixture locking.

    Public failures remain redacted Result errors, not recursive diagnostics.
    Private inspection/recovery raises instead. No product authority, writer
    lease across calls, automatic replay or global live-task registry.
    """

    def __init__(self, **limits):
        self._store = IsolatedDiagnosticService(**limits)
        self._raw = self._store._fixture_locator()
        self._coord = self._sentinel = None
        self._owner = True
        self._init_local()
        try:
            self._coord = TemporaryDirectory(prefix="dd-i12-lock-")
            self._sentinel = TemporaryDirectory(prefix="dd-i12-protected-")
            root = Path(self._coord.name).resolve(strict=True)
            sentinel = Path(self._sentinel.name).resolve(strict=True)
            (sentinel / "fixture.txt").write_bytes(b"protected fixture")
            with (root / _ANCHOR).open("xb") as stream:
                stream.write(bytes(1))
            self._root = observe_root(str(root))
            self._protected = (observe_root(str(sentinel)),)
            self._data = observe_root(str(self._raw[0].resolve(strict=True)))
            with guard_existing(self._root,_ANCHOR,protected=self._protected) as held:
                self._expected = held.observation
        except BaseException:
            if self._sentinel is not None:
                self._sentinel.cleanup()
            if self._coord is not None:
                self._coord.cleanup()
            self._store.close()
            raise

    def _init_local(self):
        self._gate = Lock()
        self._closed = False
        self._dropped = False
        self._checkpoint = lambda _: None

    def _fixture_locator(self):
        if self._closed:
            raise RuntimeError("diagnostic coordinator closed")
        return self._raw,self._root,self._protected,self._data,self._expected

    @classmethod
    def _attach_fixture(cls,locator):
        raw,root,protected,data,expected = locator
        if (type(root) is not RootObservation or type(data) is not RootObservation
                or type(protected) is not tuple or len(protected) != 1
                or type(protected[0]) is not RootObservation
                or type(expected) is not ExistingPathObservation
                or expected.root != root or expected.relative != _ANCHOR
                or expected.protected != protected or type(raw) is not tuple or len(raw) != 4):
            raise ValueError("invalid diagnostic coordination locator")
        temp = Path(gettempdir()).resolve(strict=True)
        for obs,prefix in ((root,"dd-i12-lock-"),(protected[0],"dd-i12-protected-"),
                           (data,"dd-i12-isolated-")):
            path = Path(obs.path)
            if (not path.is_absolute() or not path.name.startswith(prefix)
                    or path.parent.resolve(strict=True) != temp):
                raise ValueError("invalid diagnostic coordination root")
        if (len({root.path.casefold(),protected[0].path.casefold(),data.path.casefold()}) != 3
                or not isinstance(raw[0],Path)
                or str(raw[0].resolve(strict=True)).casefold() != data.path.casefold()):
            raise ValueError("diagnostic coordination roots changed")
        obj = cls.__new__(cls)
        obj._raw,obj._root,obj._protected,obj._data,obj._expected = locator
        obj._coord = obj._sentinel = obj._store = None
        obj._owner = False
        obj._init_local()
        return obj

    def _check_data(self):
        if observe_root(str(self._raw[0].resolve(strict=True))) != self._data:
            raise ValueError("diagnostic data root changed")

    @contextmanager
    def _native(self, *, exclusive):
        if self._closed:
            raise RuntimeError("diagnostic coordinator closed")
        with hold_coordination(self._root,_ANCHOR,protected=self._protected,
                               expected=self._expected,exclusive=exclusive):
            self._check_data()
            yield

    def _invoke(self,method,*args,exclusive,public=False,observation=False,**kwargs):
        if not self._gate.acquire(blocking=False):
            if observation:
                self._dropped = True
            if public:
                return _failure()
            raise RuntimeError("local diagnostic coordinator busy")
        try:
            with self._native(exclusive=exclusive):
                if self._store is None:
                    self._store = IsolatedDiagnosticService._attach_fixture(self._raw)
                # Contention cannot safely write a GAP while another writer
                # owns the lock. Preserve only a session-local unknown flag.
                if self._dropped:
                    self._store._incomplete = True
                self._store._checkpoint = self._checkpoint
                value = getattr(self._store,method)(*args,**kwargs)
                self._check_data()
            return value
        except (OSError,ValueError,TypeError,RuntimeError,sqlite3.Error,OverflowError):
            if observation:
                self._dropped = True
            if public:
                return _failure()
            raise
        finally:
            self._gate.release()

    def snapshot(self):
        return self._invoke("snapshot",exclusive=False,public=True)

    def list_errors(self,source_id=None):
        return self._invoke("list_errors",source_id,exclusive=False,public=True)

    def record_task(self,event,operation,source_id,result=None):
        return self._invoke("record_task",event,operation,source_id,result,
                            exclusive=True,public=True,observation=True)

    def lifecycle_failure(self):
        return self._invoke("lifecycle_failure",exclusive=True,public=True,observation=True)

    def delete_logs(self,ids,*,confirmed):
        return self._invoke("delete_logs",ids,confirmed=confirmed,exclusive=True,public=True)

    def inspect_fixture(self):
        return self._invoke("inspect_fixture",exclusive=False)

    def inspect_recovery_fixture(self):
        return self._invoke("inspect_recovery_fixture",exclusive=False)

    def reconcile_fixture(self,*,confirm,checkpoint=lambda _:None):
        return self._invoke("reconcile_fixture",confirm=confirm,checkpoint=checkpoint,exclusive=True)

    def inspect_artifact_recovery_fixture(self):
        return self._invoke("inspect_artifact_recovery_fixture",exclusive=False)

    def reconcile_artifact_fixture(self,preview,*,confirm):
        return self._invoke("reconcile_artifact_fixture",preview,confirm=confirm,exclusive=True)

    def retained_receipts_fixture(self):
        return self._invoke("retained_receipts_fixture",exclusive=False)

    def preview_backup_fixture(self):
        return self._invoke("preview_backup_fixture",exclusive=False)

    def create_backup_fixture(self,preview,*,confirm):
        return self._invoke("create_backup_fixture",preview,confirm=confirm,exclusive=True)

    def retained_backups_fixture(self):
        return self._invoke("retained_backups_fixture",exclusive=False)

    def preview_migration_fixture(self):
        return self._invoke("preview_migration_fixture",exclusive=False)

    def preview_retention_fixture(self,log_limit):
        return self._invoke("preview_retention_fixture",log_limit,exclusive=False)

    def apply_maintenance_fixture(self,preview,*,confirm):
        return self._invoke("apply_maintenance_fixture",preview,confirm=confirm,exclusive=True,public=True)

    def retention_status_fixture(self):
        return self._invoke("retention_status_fixture",exclusive=False)

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()

    def close(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("local diagnostic coordinator busy")
        try:
            if self._closed:
                return
            if self._owner:
                # The owner must join every attachment before cleanup.
                with self._native(exclusive=True):
                    self._store.close()
                self._sentinel.cleanup()
                self._coord.cleanup()
            elif self._store is not None:
                self._store.close()
            self._closed = True
        finally:
            self._gate.release()
