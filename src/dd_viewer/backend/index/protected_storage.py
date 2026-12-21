"""I05 isolated storage adapter candidate. No production path or activation.

Only a newly allocated private scratch directory, single process, one writer
lease. A01 must eventually supply a native protected app-data location and
lease. No registration writes or direct I11 calls; the caller supplies trusted
registration snapshots and independently retained receipts. Digests are not
authority. No directory flush/power-loss or hostile path-race guarantee.
"""
from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
from threading import Lock
from uuid import UUID, uuid4

from dd_viewer.backend.index.checkpoint_codec import MAX_BYTES as MAX_CHECKPOINT, decode_checkpoint
from dd_viewer.backend.index.persistence import (
    MAX_IMAGE_BYTES, SCHEMA_VERSION, capture_index_backup, restore_index_candidate,
    verify_index_backup,
)
from dd_viewer.backend.index.store import IndexStore, _scope_key
from dd_viewer.shared.models.identity import Fingerprint, require_revision, require_uuid
from dd_viewer.shared.models.registration import RegistrationSnapshot


class StorageConflict(ValueError):
    """Keep prior normal; registration or identity reconciliation is required."""


class StorageUncertain(RuntimeError):
    """Pointer switch may have occurred. Inspect both receipts, never blindly retry."""
    def __init__(self, previous, candidate):
        super().__init__("I05 pointer switch requires independent readback")
        self.previous, self.candidate = previous, candidate


@dataclass(frozen=True, slots=True)
class StorageReceipt:
    generation: UUID
    index_revision: int
    registration_revision: int
    registration_digest: Fingerprint
    image_digest: Fingerprint
    checkpoint_digest: Fingerprint

    def __post_init__(self):
        require_uuid(self.generation, "storage generation")
        require_revision(self.index_revision, "index revision")
        require_revision(self.registration_revision, "registration revision")
        if any(not isinstance(v, Fingerprint) for v in
               (self.registration_digest, self.image_digest, self.checkpoint_digest)):
            raise TypeError("typed storage digests required")


def _digest(raw):
    return Fingerprint(hashlib.sha256(raw).hexdigest())


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _registration_digest(snapshot):
    if not isinstance(snapshot, RegistrationSnapshot):
        raise TypeError("trusted registration snapshot required")
    return _digest(_canonical([snapshot.revision,
        sorted((str(s.ref.source_id), s.ref.source_revision, _scope_key(s)) for s in snapshot.scopes),
        sorted(str(s) for s in snapshot.retired_source_ids)]))


def reconcile_registration(store, registration, *, allow_new_retirements=False):
    """Check complete known identity/state membership and exact registered scopes.

    Only explicit registry tombstones can retire identities. Missing registration
    does not imply deletion. A newer source revision needs separate reconciliation;
    registration is never inferred from the index. No source files are opened.
    """
    _registration_digest(registration)
    if not isinstance(store, IndexStore) or store._db.in_transaction:
        raise StorageConflict("idle I05 owner required")
    cp = store.identity_checkpoint()
    active = {str(s.ref.source_id): s for s in registration.scopes}
    retired = {str(s) for s in registration.retired_source_ids}
    indexed_retired = {str(s) for s in cp.retired_source_ids}
    if not indexed_retired <= retired:
        raise StorageConflict("registry missing known retired identity")
    known = {str(e.key.source_id) for e in cp.entries}
    states = list(store._db.execute("SELECT * FROM source_state"))
    known.update(row["source_id"] for row in states)
    if not known <= active.keys() | retired:
        raise StorageConflict("index identity missing from registration")
    for row in states:
        sid = row["source_id"]
        if row["pending"]:
            raise StorageConflict("source publication pending")
        if sid in active:
            scope = active[sid]
            if (row["source_revision"] != scope.ref.source_revision
                    or row["scope_key"] != _scope_key(scope)):
                raise StorageConflict("registered source scope/revision mismatch")
    if not allow_new_retirements and indexed_retired != retired:
        raise StorageConflict("explicit retirement reconciliation required")
    if allow_new_retirements:
        store.reconcile_retired(registration.retired_source_ids, expected_index_revision=store.revision)
    return store.refresh_plan(registration.scopes)


def _check_identity_successor(old, new):
    if new.index_revision <= old.index_revision:
        raise StorageConflict("new index revision required")
    rows = {e.key: e for e in new.entries}
    for entry in old.entries:
        candidate = rows.get(entry.key)
        if (candidate is None or candidate.record_id != entry.record_id
                or candidate.record_revision < entry.record_revision
                or (candidate.record_revision == entry.record_revision
                    and candidate.payload_fingerprint != entry.payload_fingerprint)
                or (entry.tombstone and not candidate.tombstone)):
            raise StorageConflict("historical identity lost or changed")
    if not set(old.retired_source_ids) <= set(new.retired_source_ids):
        raise StorageConflict("retired identities lost")


def _encode_receipt(r):
    if not isinstance(r, StorageReceipt):
        raise TypeError("typed receipt required")
    return _canonical([SCHEMA_VERSION, str(r.generation), r.index_revision, r.registration_revision,
                       r.registration_digest.digest, r.image_digest.digest, r.checkpoint_digest.digest])


def _decode_receipt(raw):
    try:
        version, gen, rev, reg, reg_hash, image, cp = json.loads(raw)
        if type(version) is not int or version != SCHEMA_VERSION:
            raise ValueError("unsupported receipt schema")
        result = StorageReceipt(UUID(gen), rev, reg, Fingerprint(reg_hash), Fingerprint(image), Fingerprint(cp))
        if _encode_receipt(result) != raw:
            raise ValueError("noncanonical receipt")
        return result
    except (ValueError, TypeError, AttributeError, UnicodeError) as exc:
        raise StorageConflict("invalid storage receipt") from exc


class IsolatedIndexStorage:
    """Real temporary disk I/O, no external root or production locator.

    Immutable DB/checkpoint generations plus CAS current receipt. Old generations
    are never overwritten or automatically removed. Lifecycle is test-only.
    """
    def __init__(self):
        self._temporary = TemporaryDirectory(prefix="dd-i05-isolated-")
        self._root = Path(self._temporary.name)
        st = self._root.lstat()
        self._identity = (st.st_dev, st.st_ino)
        self._lock = Lock()
        self._closed = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        with self._lease():
            self._closed = True
            self._temporary.cleanup()

    @contextmanager
    def _lease(self):
        if not self._lock.acquire(blocking=False):
            raise StorageConflict("isolated writer lease busy")
        try:
            self._guard()
            yield
        finally:
            self._lock.release()

    def _guard(self):
        if self._closed:
            raise RuntimeError("isolated storage closed")
        st = self._root.lstat()
        if (not stat.S_ISDIR(st.st_mode) or (st.st_dev, st.st_ino) != self._identity
                or getattr(st, "st_file_attributes", 0) & 0x400):
            raise StorageConflict("scratch root changed")

    def _disjoint(self, registration):
        _registration_digest(registration)
        for scope in registration.scopes:
            if (self._root == scope.root or self._root.is_relative_to(scope.root)
                    or scope.root.is_relative_to(self._root)):
                raise StorageConflict("scratch overlaps registered source")

    def _read(self, path, limit):
        self._guard()
        if path.parent != self._root:
            raise StorageConflict("outside scratch")
        st = path.lstat()
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_dev != self._identity[0]
                or getattr(st, "st_file_attributes", 0) & 0x400 or st.st_size > limit):
            raise StorageConflict("unsafe scratch record")
        with path.open("rb") as f:
            observed = os.fstat(f.fileno())
            if (observed.st_dev, observed.st_ino) != (st.st_dev, st.st_ino):
                raise StorageConflict("scratch record changed")
            raw = f.read(limit + 1)
        if len(raw) > limit:
            raise StorageConflict("scratch record exceeds limit")
        return raw

    def _write_new(self, path, raw):
        self._guard()
        if path.parent != self._root:
            raise StorageConflict("outside scratch")
        with path.open("xb") as f:
            if f.write(raw) != len(raw):
                raise OSError("short storage write")
            f.flush()
            os.fsync(f.fileno())
        if self._read(path, len(raw)) != raw:
            raise StorageConflict("storage readback mismatch")

    def _current(self):
        path = self._root / "current.json"
        self._guard()
        try:
            path.lstat()
        except FileNotFoundError:
            return None
        return _decode_receipt(self._read(path, 4096))

    def _load_pair(self, receipt):
        _encode_receipt(receipt)
        prefix = str(receipt.generation)
        image = self._read(self._root / (prefix + ".sqlite"), MAX_IMAGE_BYTES)
        checkpoint = self._read(self._root / (prefix + ".identity"), MAX_CHECKPOINT)
        verify_index_backup(image, expected_image_fingerprint=receipt.image_digest,
            checkpoint=checkpoint, expected_checkpoint_fingerprint=receipt.checkpoint_digest,
            minimum_index_revision=receipt.index_revision)
        cp = decode_checkpoint(checkpoint, expected_fingerprint=receipt.checkpoint_digest)
        if cp.index_revision != receipt.index_revision:
            raise StorageConflict("receipt revision mismatch")
        return image, checkpoint, cp

    def _registration_stamp(self, registration):
        return _registration_digest(registration)

    def _before_pointer_switch(self, receipt, registration):
        """Internal extension point for a separately protected fixture."""
        pass

    def publish(self, store, registration, *, expected_current, fault=lambda phase: None):
        """Compare-and-swap scratch pointer; caller retains the returned receipt.

        Fault hooks are for synthetic tests. Failed stages remain evidence.
        No automatic retry, cleanup or fallback to an empty store.
        """
        with self._lease():
            self._disjoint(registration)
            old = self._current()
            if old != expected_current:
                raise StorageConflict("current receipt mismatch")
            if old is None and any(self._root.iterdir()):
                raise StorageConflict("missing pointer with existing storage evidence")
            reconcile_registration(store, registration)
            stamp = self._registration_stamp(registration)
            backup = capture_index_backup(store)
            new = decode_checkpoint(backup.checkpoint, expected_fingerprint=backup.checkpoint_fingerprint)
            if old is not None:
                _, _, prior = self._load_pair(old)
                if (registration.revision < old.registration_revision
                        or (registration.revision == old.registration_revision
                            and stamp != old.registration_digest)):
                    raise StorageConflict("registration stamp regressed or changed without revision")
                _check_identity_successor(prior, new)
            receipt = StorageReceipt(uuid4(), backup.index_revision, registration.revision,
                                     stamp, backup.image_fingerprint, backup.checkpoint_fingerprint)
            prefix = str(receipt.generation)
            self._write_new(self._root / (prefix + ".sqlite"), backup.image)
            fault("after_image")
            self._write_new(self._root / (prefix + ".identity"), backup.checkpoint)
            self._load_pair(receipt)
            fault("before_pointer")
            temp = self._root / (prefix + ".pointer.tmp")
            self._write_new(temp, _encode_receipt(receipt))
            self._before_pointer_switch(receipt, registration)
            # Do not publish a pair changed during the explicit receipt handoff.
            self._load_pair(receipt)
            if old is not None:
                self._load_pair(old)
            if self._read(temp, 4096) != _encode_receipt(receipt):
                raise StorageConflict("staged receipt changed")
            if self._current() != expected_current:
                raise StorageConflict("current receipt changed")
            # From the switch attempt onward, an exception is uncertain.
            try:
                os.replace(temp, self._root / "current.json")
                fault("after_pointer")
                if self._current() != receipt:
                    raise StorageConflict("pointer readback mismatch")
                self._load_pair(receipt)
            except Exception as exc:
                raise StorageUncertain(old, receipt) from exc
            return receipt

    def inspect(self, expected_current):
        """Independently retained receipt required; never guess the current generation."""
        with self._lease():
            if not isinstance(expected_current, StorageReceipt) or self._current() != expected_current:
                raise StorageConflict("current receipt mismatch")
            self._load_pair(expected_current)
            return expected_current

    def recover(self, expected_current, registration, *, authority_checkpoint, authority_fingerprint):
        """Detached stale candidate; explicit current authority, never activates."""
        with self._lease():
            self._disjoint(registration)
            if not isinstance(expected_current, StorageReceipt) or self._current() != expected_current:
                raise StorageConflict("current receipt mismatch")
            if (registration.revision < expected_current.registration_revision
                    or (registration.revision == expected_current.registration_revision
                        and self._registration_stamp(registration) != expected_current.registration_digest)):
                raise StorageConflict("registration stamp mismatch")
            if authority_checkpoint is None or authority_fingerprint is None:
                raise StorageConflict("current identity authority required")
            image, cp, _ = self._load_pair(expected_current)
            store = restore_index_candidate(image,
                expected_image_fingerprint=expected_current.image_digest, checkpoint=cp,
                expected_checkpoint_fingerprint=expected_current.checkpoint_digest,
                minimum_index_revision=expected_current.index_revision,
                authority_checkpoint=authority_checkpoint, authority_fingerprint=authority_fingerprint)
            try:
                plan = reconcile_registration(store, registration, allow_new_retirements=True)
                return store, plan
            except BaseException:
                store.close()
                raise
