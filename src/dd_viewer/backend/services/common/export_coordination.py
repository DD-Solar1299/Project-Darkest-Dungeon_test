"""I09 native coordination integration, private Windows fixtures only.

Reuse I08's held-handle LockFileEx, not a second OS lock implementation.
Separate lock-only and protected sentinel roots from the mutable output.
Only cooperating fixture processes using this facade are coordinated.
No restored publication authority, product path registration or native mutation
safety. The owner must join all attached processes before fixture cleanup.
"""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from threading import Lock

from dd_viewer.backend.workspace.windows_path_guard import (
    RootObservation, ExistingPathObservation, guard_existing,
    hold_coordination, observe_root,
)
from dd_viewer.backend.services.common.export_staging import IsolatedExportStaging
from dd_viewer.backend.services.common.export_retention import ExportRetention

_ANCHOR = "destination.bin"
_SHARED = frozenset({
    "prior_observation", "publication_status_fixture", "inspect_recovery_fixture",
    "retained_publication_receipts", "verify_stage", "verify_package_fixture",
    "preview_package_fixture", "retention_status_fixture", "inspect_journal_recovery_fixture",
})
_EXCLUSIVE = frozenset({
    "stage_fixture", "materialize_package_fixture", "publish_package_fixture",
    "reconcile_publication_fixture", "checkpoint_retention_fixture", "reconcile_journal_fixture",
})
_RECOVERY = frozenset({
    "prior_observation", "publication_status_fixture", "inspect_recovery_fixture",
    "retained_publication_receipts", "reconcile_publication_fixture",
    "retention_status_fixture", "checkpoint_retention_fixture",
    "inspect_journal_recovery_fixture", "reconcile_journal_fixture",
})


class NativeExportCoordinator:
    """Private owner or recovery-only attachment; no arbitrary path input."""

    def __init__(self, staging):
        if (type(staging) is not IsolatedExportStaging
                or staging._temporary is None or staging._recovery_only):
            raise TypeError("owned export fixture required")
        if not staging._lock.acquire(blocking=False):
            raise RuntimeError("fixture busy")
        try:
            staging._guard()
            if getattr(staging, "_native_coordination_claimed", False):
                raise ValueError("fixture coordination already owned")
            # One provisioning per owned raw fixture. Do not recreate anchors
            # or silently fall back if native provisioning fails.
            staging._native_coordination_claimed = True
        finally:
            staging._lock.release()
        self._staging = staging
        self._locator = staging._fixture_locator()
        self._coord = TemporaryDirectory(prefix="dd-i09-lock-")
        self._sentinel = TemporaryDirectory(prefix="dd-i09-protected-")
        self._gate = Lock()
        self._closed = False
        try:
            root = Path(self._coord.name).resolve(strict=True)
            protected = Path(self._sentinel.name).resolve(strict=True)
            (root / _ANCHOR).write_bytes(b"\x00")
            (protected / "fixture.txt").write_bytes(b"protected fixture")
            self._root = observe_root(str(root))
            self._protected = (observe_root(str(protected)),)
            self._data = observe_root(str(staging._root.resolve(strict=True)))
            with guard_existing(self._root, _ANCHOR, protected=self._protected) as held:
                self._expected = held.observation
            with self._native(exclusive=True):
                ExportRetention(staging).initialize()
        except BaseException:
            self._sentinel.cleanup()
            self._coord.cleanup()
            raise

    def _fixture_locator(self):
        if self._closed:
            raise RuntimeError("coordination fixture closed")
        return (self._locator, self._root, self._protected, self._data, self._expected)

    @classmethod
    def _attach_fixture(cls, locator):
        raw, root, protected, data, expected = locator
        if (type(root) is not RootObservation or type(data) is not RootObservation
                or type(protected) is not tuple or len(protected) != 1
                or type(protected[0]) is not RootObservation
                or type(expected) is not ExistingPathObservation
                or expected.root != root or expected.protected != protected
                or expected.relative != _ANCHOR):
            raise ValueError("coordination locator binding changed")
        temp = Path(gettempdir()).resolve(strict=True)
        for obs, prefix in ((root, "dd-i09-lock-"), (protected[0], "dd-i09-protected-"),
                            (data, "dd-i09-isolated-")):
            path = Path(obs.path)
            if (not path.is_absolute() or not path.name.startswith(prefix)
                    or path.parent.resolve(strict=True) != temp):
                raise ValueError("invalid coordination root")
        if len({root.path.casefold(), protected[0].path.casefold(), data.path.casefold()}) != 3:
            raise ValueError("coordination roots overlap")
        if str(raw[0].resolve(strict=True)).casefold() != data.path.casefold():
            raise ValueError("output locator changed")
        obj = cls.__new__(cls)
        obj._locator, obj._root, obj._protected, obj._data, obj._expected = locator
        obj._staging = obj._coord = obj._sentinel = None
        obj._gate = Lock()
        obj._closed = False
        # Do not scan journal or mutable output until the OS gate is held.
        return obj

    @contextmanager
    def _native(self, *, exclusive):
        if self._closed:
            raise RuntimeError("coordination fixture closed")
        with hold_coordination(self._root, _ANCHOR, protected=self._protected,
                               expected=self._expected, exclusive=exclusive):
            # Transient exact observation, not a mutation-authorizing handle.
            # Never hold deny-write/delete handles to the mutable data root.
            if observe_root(str(self._locator[0].resolve(strict=True))) != self._data:
                raise ValueError("output root identity changed")
            yield

    def _invoke(self, name, *args, **kwargs):
        if name not in _SHARED | _EXCLUSIVE:
            raise ValueError("unknown fixture operation")
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("local coordination busy")
        try:
            if self._staging is None and name not in _RECOVERY:
                raise PermissionError("recovery attachment cannot publish")
            with self._native(exclusive=name in _EXCLUSIVE):
                if self._staging is not None:
                    # Refresh cached pending/receipt state after another
                    # cooperating process has performed recovery.
                    return self._dispatch(self._staging, name, args, kwargs)
                with IsolatedExportStaging._attach_recovery_fixture(
                        self._locator,allow_pending_journal=name in
                        ("inspect_journal_recovery_fixture","reconcile_journal_fixture")) as attached:
                    return self._dispatch(attached, name, args, kwargs)
        finally:
            self._gate.release()

    @staticmethod
    def _dispatch(staging, name, args, kwargs):
        retention = ExportRetention(staging)
        if name in ("inspect_journal_recovery_fixture","reconcile_journal_fixture"):
            retention.verify(allow_journal_pending=True)
            result = getattr(staging,name)(*args,**kwargs)
            if name == "reconcile_journal_fixture":
                retention.verify()
            return result
        retention.verify()
        staging._publication.reload()
        if name == "retention_status_fixture":
            return retention.status()
        if name == "checkpoint_retention_fixture":
            return retention.capture(*args, **kwargs)
        return getattr(staging, name)(*args, **kwargs)

    def retention_status_fixture(self):
        return self._invoke("retention_status_fixture")

    def checkpoint_retention_fixture(self, policy, *, manual=(), confirm, checkpoint=lambda _: None):
        return self._invoke("checkpoint_retention_fixture", policy, manual,
                            confirm=confirm, checkpoint=checkpoint)

    def stage_fixture(self, *args, **kwargs):
        return self._invoke("stage_fixture", *args, **kwargs)

    def preview_package_fixture(self, *args, **kwargs):
        return self._invoke("preview_package_fixture", *args, **kwargs)

    def materialize_package_fixture(self, *args, **kwargs):
        return self._invoke("materialize_package_fixture", *args, **kwargs)

    def publish_package_fixture(self, *args, **kwargs):
        return self._invoke("publish_package_fixture", *args, **kwargs)

    def prior_observation(self):
        return self._invoke("prior_observation")

    def inspect_recovery_fixture(self):
        return self._invoke("inspect_recovery_fixture")

    def reconcile_publication_fixture(self, **kwargs):
        return self._invoke("reconcile_publication_fixture", **kwargs)

    def inspect_journal_recovery_fixture(self):
        return self._invoke("inspect_journal_recovery_fixture")

    def reconcile_journal_fixture(self,preview,*,confirm):
        return self._invoke("reconcile_journal_fixture",preview,confirm=confirm)

    def retained_publication_receipts(self):
        return self._invoke("retained_publication_receipts")

    def publication_status_fixture(self):
        return self._invoke("publication_status_fixture")

    def verify_stage(self, observation):
        return self._invoke("verify_stage", observation)

    def verify_package_fixture(self, result):
        return self._invoke("verify_package_fixture", result)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("local coordination busy")
        try:
            if self._closed:
                return
            if self._staging is not None:
                with self._native(exclusive=True):
                    self._staging.close()
                # Trusted owner joins all children before cleanup.
                self._sentinel.cleanup()
                self._coord.cleanup()
            self._closed = True
        finally:
            self._gate.release()
