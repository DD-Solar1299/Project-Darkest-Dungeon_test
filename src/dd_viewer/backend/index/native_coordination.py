"""I05 Native coordination candidate for private Windows fixtures only.

PR66 holds the dedicated immutable anchor, never a deny-write handle to the
mutable data root. The creator must join children before cleanup. The caller
provides independent receipts and registration observations, not write grants.
The native receipt's domain-separated snapshot stamp is fixture-specific; no
legacy raw receipt migration, product bootstrap or registry mutation.
"""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from threading import Lock

from dd_viewer.backend.index.protected_storage import (
    IsolatedIndexStorage, StorageConflict, StorageReceipt, StorageUncertain,
    _canonical, _digest, _encode_receipt,
)
from dd_viewer.backend.workspace.windows_path_guard import (
    RootObservation, ExistingPathObservation, guard_existing, hold_coordination,
    observe_root,
)
from dd_viewer.shared.models.registration import RegistrationSnapshot

_ANCHOR = "index.bin"


def _snapshot_stamp(snapshot):
    if not isinstance(snapshot, RegistrationSnapshot):
        raise TypeError("trusted registration snapshot required")
    return _digest(_canonical(["i05-native-fixture-v1", snapshot.schema_version,
        snapshot.revision, [
            [str(s.ref.source_id), s.ref.source_type.value, str(s.ref.root_ref),
             s.ref.source_revision, s.ref.status.value, s.ref.mod_id, str(s.root),
             s.root_identity, s.exclusions, s.context] for s in snapshot.scopes],
        [str(sid) for sid in snapshot.retired_source_ids]]))


def _overlap(left, right):
    return (left.components[-1].identity in {c.identity for c in right.components}
            or right.components[-1].identity in {c.identity for c in left.components})


class _BoundStorage(IsolatedIndexStorage):
    """Reuse the raw I05 engine only inside the coordinator's held gate."""
    def __init__(self, data, protected, registration, observe, retain, fault):
        self._root = Path(data.path)
        st = self._root.lstat()
        self._identity = (st.st_dev, st.st_ino)
        self._lock = Lock()
        self._closed = False
        self._data = data
        self._protected = protected
        self._registration = registration
        self._observe = observe
        self._retain = retain
        self._fault = fault
        self._sources = None
        if registration is not None:
            self._check_registration(registration)

    def _registration_stamp(self, registration):
        return _snapshot_stamp(registration)

    def _check_registration(self, registration):
        stamp = _snapshot_stamp(registration)
        if not callable(self._observe) or _snapshot_stamp(self._observe()) != stamp:
            raise StorageConflict("registration observation changed")
        super()._disjoint(registration)
        roots = []
        for scope in registration.scopes:
            # No source files opened, no resolve() that hides reparse aliases.
            observed = observe_root(str(scope.root))
            st = scope.root.lstat()
            if scope.root_identity is not None and (st.st_dev, st.st_ino) != scope.root_identity:
                raise StorageConflict("registered source identity changed")
            if any(_overlap(observed, other) for other in (self._data, *self._protected)):
                raise StorageConflict("native scratch overlaps registered source")
            roots.append(observed)
        if self._sources is not None and tuple(roots) != self._sources:
            raise StorageConflict("registered root observation changed")
        self._sources = tuple(roots)

    def _disjoint(self, registration):
        self._check_registration(registration)

    def _before_pointer_switch(self, receipt, registration):
        # Caller retains exact candidate receipt before the pointer can switch.
        self._check_registration(registration)
        if self._retain(receipt) is not True:
            raise StorageConflict("independent candidate receipt not retained")
        self._fault("pointer_staged")
        self._check_registration(registration)

    def close(self):
        # Attachment has no cleanup authority.
        self._closed = True


class NativeIndexCoordinator:
    """Private fixture facade; shared inspect/recover, exclusive publish.

    The observe callback is trusted and must be backed by a stable caller-owned
    registration snapshot/lease for actual atomic cross-owner handoff. Rechecking
    alone cannot exclude noncooperating registry changes between check and switch.
    """
    def __init__(self):
        self._store = IsolatedIndexStorage()
        self._coord = self._sentinel = None
        self._gate = Lock()
        self._closed = False
        try:
            self._coord = TemporaryDirectory(prefix="dd-i05-lock-")
            self._sentinel = TemporaryDirectory(prefix="dd-i05-protected-")
            root = Path(self._coord.name).resolve(strict=True)
            sentinel = Path(self._sentinel.name).resolve(strict=True)
            (root / _ANCHOR).write_bytes(b"\x00")
            (sentinel / "fixture.txt").write_bytes(b"protected fixture")
            self._root = observe_root(str(root))
            self._data = observe_root(str(self._store._root.resolve(strict=True)))
            self._protected = (observe_root(str(sentinel)),)
            if any(_overlap(self._data, v) for v in (self._root, *self._protected)):
                raise StorageConflict("coordination roots overlap")
            with guard_existing(self._root, _ANCHOR, protected=self._protected) as held:
                self._anchor = held.observation
        except BaseException:
            if self._sentinel is not None:
                self._sentinel.cleanup()
            if self._coord is not None:
                self._coord.cleanup()
            self._store.close()
            raise

    def _fixture_locator(self):
        if self._closed:
            raise RuntimeError("coordination fixture closed")
        return self._data, self._root, self._protected, self._anchor

    @classmethod
    def _attach_fixture(cls, locator):
        data, root, protected, anchor = locator
        if (type(data) is not RootObservation or type(root) is not RootObservation
                or type(protected) is not tuple or len(protected) != 1
                or type(protected[0]) is not RootObservation
                or type(anchor) is not ExistingPathObservation
                or anchor.root != root or anchor.relative != _ANCHOR
                or anchor.protected != protected):
            raise StorageConflict("invalid I05 fixture locator")
        temp = Path(gettempdir()).resolve(strict=True)
        for obs, prefix in ((data, "dd-i05-isolated-"), (root, "dd-i05-lock-"),
                            (protected[0], "dd-i05-protected-")):
            p = Path(obs.path)
            if not p.is_absolute() or not p.name.startswith(prefix) or p.parent != temp:
                raise StorageConflict("invalid I05 fixture root")
        if any(_overlap(a,b) for a,b in ((data,root),(data,protected[0]),(root,protected[0]))):
            raise StorageConflict("coordination roots overlap")
        obj = cls.__new__(cls)
        obj._data, obj._root, obj._protected, obj._anchor = locator
        obj._store = obj._coord = obj._sentinel = None
        obj._gate = Lock()
        obj._closed = False
        return obj

    def _check_data(self):
        if observe_root(self._data.path) != self._data:
            raise StorageConflict("native data root identity changed")

    @contextmanager
    def _native(self, *, exclusive, cleanup=False):
        if self._closed:
            raise RuntimeError("coordination fixture closed")
        with hold_coordination(self._root, _ANCHOR, protected=self._protected,
                               expected=self._anchor, exclusive=exclusive):
            self._check_data()
            yield
            if not cleanup:
                self._check_data()

    @contextmanager
    def _operation(self, *, exclusive, registration=None, observe=None,
                   retain=None, fault=None):
        if not self._gate.acquire(blocking=False):
            raise StorageConflict("local index coordination busy")
        try:
            with self._native(exclusive=exclusive):
                with _BoundStorage(self._data,(self._root,*self._protected),
                                   registration,observe,retain,fault) as disk:
                    yield disk
        finally:
            self._gate.release()

    def publish(self, store, registration, *, expected_current,
                observe_registration, retain_candidate, fault=lambda _: None):
        if not callable(retain_candidate) or not callable(fault):
            raise TypeError("trusted fixture receipt and fault callbacks required")
        result = None
        try:
            with self._operation(exclusive=True, registration=registration,
                    observe=observe_registration, retain=retain_candidate, fault=fault) as disk:
                result = disk.publish(store, registration, expected_current=expected_current, fault=fault)
                disk._check_registration(registration)
            return result
        except Exception as exc:
            if result is not None:
                raise StorageUncertain(expected_current, result) from exc
            raise

    def inspect(self, expected_current):
        with self._operation(exclusive=False) as disk:
            return disk.inspect(expected_current)

    def inspect_interrupted_fixture(self, expected_current, candidate):
        """Verify an unpublished exact candidate, never promote or delete it."""
        with self._operation(exclusive=False) as disk:
            if disk._current() != expected_current:
                raise StorageConflict("current receipt mismatch")
            if expected_current is not None:
                disk._load_pair(expected_current)
            if not isinstance(candidate, StorageReceipt) or candidate == expected_current:
                raise StorageConflict("independent unpublished receipt required")
            path = disk._root / (str(candidate.generation) + ".pointer.tmp")
            if disk._read(path,4096) != _encode_receipt(candidate):
                raise StorageConflict("unpublished receipt mismatch")
            disk._load_pair(candidate)
            return candidate

    def recover(self, expected_current, registration, *, observe_registration,
                authority_checkpoint, authority_fingerprint):
        result = None
        try:
            with self._operation(exclusive=False, registration=registration,
                                 observe=observe_registration) as disk:
                result = disk.recover(expected_current, registration,
                    authority_checkpoint=authority_checkpoint,
                    authority_fingerprint=authority_fingerprint)
                disk._check_registration(registration)
            return result
        except BaseException:
            if result is not None:
                result[0].close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        if not self._gate.acquire(blocking=False):
            raise StorageConflict("local index coordination busy")
        try:
            if self._closed:
                return
            if self._store is not None:
                with self._native(exclusive=True, cleanup=True):
                    self._store.close()
                self._sentinel.cleanup()
                self._coord.cleanup()
            self._closed = True
        finally:
            self._gate.release()
