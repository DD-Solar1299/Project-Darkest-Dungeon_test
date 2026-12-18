"""I11 native coordination candidate; cooperating private fixtures only.

Reuse PR66's exact held-handle LockFileEx. Each typed collection has its own
anchor and local gate. The mutable root is never held deny-write/delete.
A trusted locator permits fixture-only operations, not product authority.
"""
from contextlib import contextmanager, ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from threading import Lock

from dd_viewer.backend.settings.durable_preferences import IsolatedPreferencesStorage
from dd_viewer.backend.settings.preferences import SessionPreferencesStorage
from dd_viewer.backend.settings.preferences_codec import KINDS
from dd_viewer.backend.settings.registration_fixture import fixture_registration_repository
from dd_viewer.backend.workspace.windows_path_guard import (
    RootObservation, ExistingPathObservation, guard_existing, hold_coordination, observe_root,
)

_OWNERS = tuple(sorted(KINDS))


def _anchor(kind):
    if kind not in _OWNERS:
        raise ValueError("unknown preference owner")
    return f"{kind}.bin"


class NativePreferencesCoordinator(SessionPreferencesStorage):
    """Existing service interface over owner-scoped fixture CAS/recovery.

    Each operation opens a fresh raw fixture while the exact owner gate is
    held. Search history stays local to this facade.
    The creator must join attachments before cleanup.
    """

    def __init__(self, defaults):
        super().__init__(defaults)
        self._store = IsolatedPreferencesStorage(defaults)
        self._raw = self._store._fixture_locator()
        self._coord = self._sentinel = None
        self._init_gates()
        try:
            self._coord = TemporaryDirectory(prefix="dd-i11-lock-")
            self._sentinel = TemporaryDirectory(prefix="dd-i11-protected-")
            root = Path(self._coord.name).resolve(strict=True)
            sentinel = Path(self._sentinel.name).resolve(strict=True)
            (sentinel / "fixture.txt").write_bytes(b"protected fixture")
            for kind in _OWNERS:
                with (root / _anchor(kind)).open("xb") as stream:
                    stream.write(b"\x00")
            self._root = observe_root(str(root))
            self._protected = (observe_root(str(sentinel)),)
            self._data = observe_root(str(self._raw[0].resolve(strict=True)))
            self._anchors = {}
            for kind in _OWNERS:
                with guard_existing(self._root, _anchor(kind), protected=self._protected) as held:
                    self._anchors[kind] = held.observation
        except BaseException:
            if self._sentinel is not None:
                self._sentinel.cleanup()
            if self._coord is not None:
                self._coord.cleanup()
            self._store.close()
            raise

    def _init_gates(self):
        self._gates = {kind: Lock() for kind in _OWNERS}
        self._closed = False

    def _fixture_locator(self):
        if self._closed:
            raise RuntimeError("coordination fixture closed")
        return (self._raw, self._root, self._protected, self._data,
                tuple((kind, self._anchors[kind]) for kind in _OWNERS))

    @classmethod
    def _attach_fixture(cls, locator):
        raw, root, protected, data, anchors = locator
        if (type(root) is not RootObservation or type(data) is not RootObservation
                or type(protected) is not tuple or len(protected) != 1
                or type(protected[0]) is not RootObservation
                or type(anchors) is not tuple or tuple(k for k, _ in anchors) != _OWNERS):
            raise ValueError("invalid preference coordination locator")
        temp = Path(gettempdir()).resolve(strict=True)
        for obs, prefix in ((root, "dd-i11-lock-"), (protected[0], "dd-i11-protected-"),
                            (data, "dd-i11-isolated-")):
            path = Path(obs.path)
            if (not path.is_absolute() or not path.name.startswith(prefix)
                    or path.parent.resolve(strict=True) != temp):
                raise ValueError("invalid preference coordination root")
        if len({root.path.casefold(), protected[0].path.casefold(), data.path.casefold()}) != 3:
            raise ValueError("coordination roots overlap")
        if str(raw[0].resolve(strict=True)).casefold() != data.path.casefold():
            raise ValueError("preference root locator changed")
        for kind, expected in anchors:
            if (type(expected) is not ExistingPathObservation or expected.root != root
                    or expected.relative != _anchor(kind) or expected.protected != protected):
                raise ValueError("preference anchor binding changed")
        obj = cls.__new__(cls)
        SessionPreferencesStorage.__init__(obj, raw[2])
        obj._raw, obj._root, obj._protected, obj._data = raw, root, protected, data
        obj._anchors = dict(anchors)
        obj._store = obj._coord = obj._sentinel = None
        obj._init_gates()
        return obj

    @contextmanager
    def _native(self, kind, *, exclusive):
        if self._closed:
            raise RuntimeError("coordination fixture closed")
        name = _anchor(kind)
        with hold_coordination(self._root, name, protected=self._protected,
                               expected=self._anchors[kind], exclusive=exclusive):
            if observe_root(str(self._raw[0].resolve(strict=True))) != self._data:
                raise ValueError("preference root identity changed")
            yield

    def _invoke(self, kind, method, *args, exclusive, **kwargs):
        _anchor(kind)
        gate = self._gates[kind]
        if not gate.acquire(blocking=False):
            raise RuntimeError("local preference owner busy")
        try:
            with self._native(kind, exclusive=exclusive):
                # Attach only after native gate; raw fixture has no shared
                # global lock across these independent owner operations.
                with IsolatedPreferencesStorage._attach_fixture(self._raw) as store:
                    return getattr(store, method)(kind, *args, **kwargs)
        finally:
            gate.release()

    def _load(self, kind):
        return self._invoke(kind, "_load", exclusive=False)

    def replace_fixture(self, kind, expected, updated, *, checkpoint=lambda _: None):
        return self._invoke(kind, "replace_fixture", expected, updated,
                            checkpoint=checkpoint, exclusive=True)

    def inspect_recovery_fixture(self, kind):
        return self._invoke(kind, "inspect_recovery_fixture", exclusive=False)

    def reconcile_fixture(self, kind, *, confirm, checkpoint=lambda _: None):
        return self._invoke(kind, "reconcile_fixture", confirm=confirm,
                            checkpoint=checkpoint, exclusive=True)

    def inspect_journal_recovery_fixture(self, kind):
        return self._invoke(kind, "inspect_journal_recovery_fixture", exclusive=False)

    def reconcile_journal_fixture(self, kind, preview, *, confirm):
        return self._invoke(kind, "reconcile_journal_fixture", preview,
                            confirm=confirm, exclusive=True)

    def retained_receipts_fixture(self, kind):
        return self._invoke(kind, "retained_receipts_fixture", exclusive=False)

    def preview_migration_fixture(self, kind, *, target_schema=2):
        return self._invoke(kind, "preview_migration_fixture", target_schema=target_schema, exclusive=False)

    def apply_migration_fixture(self, kind, preview, *, confirm, checkpoint=lambda _: None):
        return self._invoke(kind, "apply_migration_fixture", preview, confirm=confirm,
                            checkpoint=checkpoint, exclusive=True)

    def retention_status_fixture(self, kind):
        return self._invoke(kind, "retention_status_fixture", exclusive=False)

    def checkpoint_retention_fixture(self, kind, policy, *, manual=(), confirm, checkpoint=lambda _: None):
        return self._invoke(kind, "checkpoint_retention_fixture", policy, manual=manual,
                            confirm=confirm, checkpoint=checkpoint, exclusive=True)

    def settings(self):
        return self._load("settings")

    def replace_settings(self, expected, updated):
        return self.replace_fixture("settings", expected, updated)

    def favorites(self):
        return self._load("favorites")

    def replace_favorites(self, expected, updated):
        return self.replace_fixture("favorites", expected, updated)

    def build_library(self):
        return self._load("build_library")

    def replace_build_library(self, expected, updated):
        return self.replace_fixture("build_library", expected, updated)

    def registered_relations(self):
        return self._load("registered_relations")

    def replace_registered_relations(self, expected, updated):
        return self.replace_fixture("registered_relations", expected, updated)

    def comic_library(self):
        return self._load("comic_library")

    def replace_comic_library(self, expected, updated):
        return self.replace_fixture("comic_library", expected, updated)

    def registration_repository_fixture(self):
        return fixture_registration_repository(self)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        with ExitStack() as stack:
            for kind in _OWNERS:
                gate = self._gates[kind]
                if not gate.acquire(blocking=False):
                    raise RuntimeError("local preference owner busy")
                stack.callback(gate.release)
            if self._closed:
                return
            if self._store is not None:
                with ExitStack() as native:
                    for kind in _OWNERS:
                        native.enter_context(self._native(kind, exclusive=True))
                    self._store.close()
                self._sentinel.cleanup()
                self._coord.cleanup()
            self._closed = True
