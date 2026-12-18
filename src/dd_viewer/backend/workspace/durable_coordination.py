"""I08 native coordination integration on isolated Windows NTFS fixtures only.

Reuses PR66's exact held-handle LockFileEx primitive and PR86's disk protocol.
Cooperating fixture processes: a short shared catalog gate selects an exact
committed revision; a long-lived shared snapshot lock permits later publication. Not a production path,
durable root registry, authorization mechanism, or proof of safe mutations.
No runtime wiring or cleanup of transaction history.
"""
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from hashlib import sha256
import os
import re
import stat
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock, get_ident
from uuid import UUID, uuid4

from dd_viewer.backend.workspace.durable_staging import IsolatedDiskStaging
from dd_viewer.backend.workspace.windows_path_guard import (
    guard_existing, hold_coordination, observe_root,
)
from dd_viewer.shared.models.transaction import ReaderLease, JournalState, CommitReceipt
from dd_viewer.shared.models.workspace import WorkspaceRef
from dd_viewer.shared.models.identity import Fingerprint, require_uuid
from dd_viewer.backend.workspace.durable_metadata import MAX_ENVELOPE
from dd_viewer.backend.workspace.durable_retention import RetentionCheckpoint
from dd_viewer.backend.workspace.durable_backup import BackupVault
from dd_viewer.shared.models.recovery import BackupPolicy

_ANCHOR = "coordination.bin"
_REVISION_SLOTS = 128
_CONFIRMED = (JournalState.COMMITTED, JournalState.INDEX_PENDING, JournalState.COMPLETED)


@dataclass(frozen=True, slots=True)
class FixtureBackupOutcome:
    """Independent backup outcome; a saved receipt never becomes unsaved."""
    receipt: CommitReceipt
    backup_state: str
    selected_revisions: tuple[int, ...] = ()
    copied_revisions: tuple[int, ...] = ()
    error_code: str | None = None


class NativeFixtureCoordinator:
    """Owns two fresh scratch directories; children attach with exact observations.

    The coordination file is separate from the transaction ledger and remains
    unchanged. The fixture owner must join all children before closing.
    All participating processes must use this coordinator, not the raw harness.
    """

    def __init__(self):
        self._disk = IsolatedDiskStaging()
        self._coord = TemporaryDirectory(prefix="dd-i08-lock-")
        self._sentinel = TemporaryDirectory(prefix="dd-i08-protected-")
        self._backup = TemporaryDirectory(prefix="dd-i08-backup-")
        try:
            root = Path(self._coord.name).resolve(strict=True)
            self._root = observe_root(str(root))
            sentinel = Path(self._sentinel.name).resolve(strict=True)
            (sentinel / "fixture.txt").write_bytes(b"protected fixture")
            self._protected = (observe_root(str(sentinel)),)
            self._data_root = observe_root(str(self._disk._root.resolve(strict=True)))
            self._backup_root = observe_root(str(Path(self._backup.name).resolve(strict=True)))
            names = [_ANCHOR] + [self._slot_name(n) for n in range(_REVISION_SLOTS)]
            self._anchors = {}
            for name in names:
                with (root / name).open("xb") as stream:
                    stream.write(b"\x00")
                with guard_existing(self._root, name, protected=self._protected) as held:
                    self._anchors[name] = held.observation
            self._expected = self._anchors[_ANCHOR]
            self._retention = RetentionCheckpoint(Path(self._backup_root.path), self._disk)
            self._retention.initialize()
            self._vault = BackupVault(Path(self._backup_root.path), self._disk)
            self._vault.initialize()
            self._init_local()
        except BaseException:
            self._backup.cleanup()
            self._sentinel.cleanup()
            self._coord.cleanup()
            self._disk.close()
            raise

    @staticmethod
    def _slot_name(revision):
        if type(revision) is not int or not 0 <= revision < _REVISION_SLOTS:
            raise ValueError("fixture revision slot limit")
        return f"revision-{revision:03d}.bin"

    def _init_local(self):
        self._gate = Lock()
        self._active = None
        self._closed = False

    def _verify_mutable_roots(self):
        # Transient observations only. Holding mutable root handles prevents
        # rename/replace on Windows. No production mutation authority.
        if (observe_root(str(self._disk._root.resolve(strict=True))) != self._data_root
                or observe_root(self._backup_root.path) != self._backup_root):
            raise ValueError("fixture mutable root identity changed")

    def _fixture_locator(self):
        if self._closed:
            raise RuntimeError("fixture closed")
        return (self._disk._fixture_locator(), self._root, self._protected,
                self._data_root, self._backup_root, tuple(self._anchors.items()))

    @classmethod
    def _attach_fixture(cls, locator):
        disk_locator, root, protected, data_root, backup_root, anchors = locator
        result = cls.__new__(cls)
        result._disk = IsolatedDiskStaging._attach_fixture(disk_locator)
        result._coord = result._sentinel = result._backup = None
        result._root, result._protected = root, protected
        result._data_root, result._backup_root = data_root, backup_root
        result._anchors = dict(anchors)
        result._expected = result._anchors[_ANCHOR]
        result._init_local()
        if (not Path(root.path).name.startswith("dd-i08-lock-")
                or len(protected) != 1 or not Path(protected[0].path).name.startswith("dd-i08-protected-")
                or not Path(backup_root.path).name.startswith("dd-i08-backup-")
                or set(result._anchors) != {_ANCHOR, *(cls._slot_name(n) for n in range(_REVISION_SLOTS))}
                or any(obs.root != root or obs.protected != protected or obs.relative != name
                       for name, obs in result._anchors.items())):
            raise ValueError("fixture coordination identity mismatch")
        result._verify_mutable_roots()
        result._retention = RetentionCheckpoint(Path(backup_root.path), result._disk)
        result._vault = BackupVault(Path(backup_root.path), result._disk)
        return result

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("fixture lease active")
        try:
            if not self._closed:
                self._closed = True
                self._disk.close()
                if self._coord is not None:
                    self._backup.cleanup()
                    self._sentinel.cleanup()
                    self._coord.cleanup()
        finally:
            self._gate.release()

    @contextmanager
    def _local_access(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("local fixture operation busy")
        try:
            if self._closed:
                raise RuntimeError("fixture closed")
            yield
        finally:
            self._gate.release()

    def _aux_stamp(self, path, limit):
        """Exact bounded bytes of a private backup-root artifact, including empty."""
        root = Path(self._backup_root.path)
        self._verify_mutable_roots()
        if path.parent != root:
            raise ValueError("outside backup fixture")
        before = path.lstat()
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or before.st_dev != root.stat().st_dev
                or getattr(before,"st_file_attributes",0) & 0x400
                or not 0 <= before.st_size <= limit):
            raise ValueError("unsafe backup fixture artifact")
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            if (opened.st_dev,opened.st_ino,opened.st_size) != (before.st_dev,before.st_ino,before.st_size):
                raise ValueError("backup fixture artifact changed")
            raw = stream.read(limit+1)
        after = path.lstat()
        if (len(raw) != before.st_size or
                (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) !=
                (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)):
            raise ValueError("backup fixture artifact changed")
        self._verify_mutable_roots()
        return (path.name,len(raw),Fingerprint(sha256(raw).hexdigest()))

    @staticmethod
    def _aux_name(name):
        match = re.fullmatch(r"(backup|retention)-([0-9a-f-]{36})[.]tmp",name)
        if match is None or str(UUID(match[2])) != match[2]:
            raise ValueError("invalid backup fixture temporary name")
        return match[1]

    @staticmethod
    def _aux_limit(kind):
        return MAX_ENVELOPE if kind=="backup" else 1024*1024

    def _aux_inventory(self, *, allow_pending=False):
        root = Path(self._backup_root.path)
        pending, abandoned = [], []
        for path in sorted(root.iterdir()):
            if path in (self._vault.path,self._retention.path):
                continue
            if path.name.endswith(".tmp"):
                kind = self._aux_name(path.name)
                pending.append((path,kind))
            elif path.name.startswith("abandoned-"):
                name, sep, checksum = path.name[10:].rpartition(".abandoned-")
                if not sep:
                    raise ValueError("invalid abandoned backup fixture name")
                kind = self._aux_name(name)
                stamp = self._aux_stamp(path,self._aux_limit(kind))
                if stamp[2].digest != checksum:
                    raise ValueError("abandoned backup fixture evidence changed")
                abandoned.append(stamp)
            else:
                raise ValueError("unattributed backup fixture artifact")
            if len(pending)>1 or len(abandoned)>128:
                raise ValueError("backup fixture evidence capacity or ambiguity")
        if pending and not allow_pending:
            # Preserve established error wording for the two existing gates.
            raise ValueError("unresolved backup vault write" if pending[0][1]=="backup"
                             else "unresolved retention checkpoint write")
        return tuple(pending),tuple(abandoned)

    def _aux_recovery_evidence(self):
        pending, abandoned = self._aux_inventory(allow_pending=True)
        if len(pending)!=1:
            raise ValueError("no unique unpublished backup fixture artifact")
        stage,kind = pending[0]
        # Never adopt or decode the interrupted stage as an authoritative vault.
        # Both old published envelopes and the full terminal ledger must be valid.
        self._retention.verify_prior(stage if kind=="retention" else None)
        self._vault.verify(stage if kind=="backup" else None)
        current, _, _ = self._disk._observed_current()
        rows = self._disk._journals()
        if current is not None or rows:
            uid = current.ref.workspace_id if current is not None else rows[0].plan.workspace_id
            self._disk._audit_retention(rows,current,uid)
        else:
            self._retention._audit_empty_catalog()
        ledger = tuple((p.name,sha256(self._disk._artifact_bytes(p)).hexdigest())
                       for p in self._disk._inventory())
        return (kind,self._aux_stamp(stage,self._aux_limit(kind)),
                self._aux_stamp(self._vault.path,MAX_ENVELOPE),
                self._aux_stamp(self._retention.path,1024*1024),ledger,abandoned)

    @contextmanager
    def _native(self, *, exclusive, aux_recovery=False):
        with hold_coordination(self._root, _ANCHOR, protected=self._protected,
                               expected=self._expected, exclusive=exclusive):
            self._disk._guard()
            self._verify_mutable_roots()
            if aux_recovery:
                self._aux_recovery_evidence()
            else:
                self._aux_inventory()
                self._retention.verify_prior()
                self._vault.verify()
            yield

    def inspect_aux_recovery_fixture(self):
        with self._local_access(), self._native(exclusive=False,aux_recovery=True):
            return self._aux_recovery_evidence()

    def preserve_aux_recovery_fixture(self, preview, *, confirm):
        with self._local_access(), self._native(exclusive=True,aux_recovery=True):
            if self._aux_recovery_evidence()!=preview or confirm(preview) is not True:
                raise PermissionError("explicit exact auxiliary recovery confirmation required")
            if self._aux_recovery_evidence()!=preview:
                raise ValueError("auxiliary recovery evidence changed")
            if len(preview[5])>=128:
                raise ValueError("abandoned backup fixture capacity")
            kind,stamp = preview[:2]
            root = Path(self._backup_root.path)
            stage = root / stamp[0]
            dest = root / ("abandoned-"+stamp[0]+".abandoned-"+stamp[2].digest)
            try:
                dest.lstat()
            except FileNotFoundError:
                pass
            else:
                raise ValueError("abandoned backup fixture already exists")
            # Retain exactly the unpublished bytes, never overwrite prior data.
            os.replace(stage,dest)
            if self._aux_stamp(dest,self._aux_limit(kind))[1:] != stamp[1:]:
                raise ValueError("abandoned backup fixture readback changed")
            self._aux_inventory()
            self._retention.verify_prior()
            self._vault.verify()
            return preview

    @contextmanager
    def _access(self, *, exclusive):
        with self._local_access():
            with self._native(exclusive=exclusive):
                yield

    @contextmanager
    def _revision_lock(self, pointer, *, exclusive):
        name = self._slot_name(pointer.ref.revision)
        with hold_coordination(self._root, name, protected=self._protected,
                               expected=self._anchors[name], exclusive=exclusive):
            yield

    def _checkpoint_locked(self, policy):
        from dd_viewer.backend.workspace.windows_path_guard import PathSafetyError
        current, _, _ = self._disk._observed_current()
        rows = self._disk._journals()
        leased = set()
        for row in rows:
            if row.state not in _CONFIRMED:
                continue
            try:
                with self._revision_lock(row.plan.proposed, exclusive=True):
                    pass
            except PathSafetyError as exc:
                if exc.reason != "coordination_busy":
                    raise
                leased.add(row.plan.proposed.ref.revision)
        result = self._retention.capture(current, rows, policy, leased,
                                           self._vault.protected_revisions(rows))
        return current, rows, result

    def checkpoint_retention(self, policy=BackupPolicy()):
        """Explicit stable checkpoint/configuration; no automatic GC."""
        with self._access(exclusive=True):
            return self._checkpoint_locked(policy)[2]

    def _configured_policy(self, expected):
        if not isinstance(expected, BackupPolicy):
            raise TypeError("typed expected backup policy required")
        policy = BackupPolicy(*self._retention.verify_prior()[3])
        if policy != expected:
            raise ValueError("configured backup policy changed")
        return policy

    def _materialize_locked(self, receipt, policy, checkpoint):
        selected = ()
        try:
            current, rows, plan = self._checkpoint_locked(policy)
            if not receipt.saved or current != receipt.committed:
                raise ValueError("exact current saved receipt required")
            selected = plan["backup_revisions"]
            if not policy.enabled:
                return FixtureBackupOutcome(receipt, "DISABLED")
            if not selected:
                return FixtureBackupOutcome(receipt, "NO_TARGETS")
            pointers = tuple(sorted((row.plan.proposed for row in rows
                         if row.state in _CONFIRMED and row.plan.proposed.ref.revision in selected),
                         key=lambda pointer: pointer.ref.revision))
            if tuple(p.ref.revision for p in pointers) != selected:
                raise ValueError("backup selection no longer exact")
            checkpoint("backup:before_materialize")
            copied = self._vault.materialize(pointers)
            return FixtureBackupOutcome(receipt, "COMPLETE", selected, copied)
        except (OSError, ValueError):
            # Report failure independently of the already-published pointer.
            # Uncertain vault/checkpoint temporary records remain blocked;
            # there is no automatic retry, cleanup or commit replay.
            return FixtureBackupOutcome(receipt, "FAILED", selected,
                                        error_code="BACKUP_REVIEW_REQUIRED")

    def publish_with_backup_fixture(self, prepared, snapshot, *, expected_policy,
                                    confirm, checkpoint=lambda _: None,
                                    backup_checkpoint=lambda _: None):
        """Opt-in fixture path using persisted policy after confirmed commit.

        The original publish_fixture remains the raw protocol test entrypoint.
        This is not an authorization grant or automatic product persistence.
        """
        with self._access(exclusive=True):
            policy = self._configured_policy(expected_policy)
            self._slot_name(prepared.plan.proposed.ref.revision)
            if confirm(prepared.plan, policy) is not True:
                raise PermissionError("explicit fixture publication confirmation required")
            self._configured_policy(policy)
            receipt = self._disk.publish_fixture(prepared, snapshot, checkpoint=checkpoint)
            return self._materialize_locked(receipt, policy, backup_checkpoint)

    def retry_automatic_backup_fixture(self, receipt, *, expected_policy, confirm,
                                       checkpoint=lambda _: None):
        """Retry only backup under exact currently confirmed receipt and policy."""
        with self._access(exclusive=True):
            policy = self._configured_policy(expected_policy)
            current, _, _ = self._disk._observed_current()
            if (not isinstance(receipt, CommitReceipt) or not receipt.saved
                    or current != receipt.committed
                    or self._disk.retained_receipt_fixture(receipt.plan.transaction_id) != receipt):
                raise ValueError("exact current saved receipt required")
            if confirm(receipt, policy) is not True:
                raise PermissionError("explicit backup retry confirmation required")
            if (self._configured_policy(policy) != policy
                    or self._disk._observed_current()[0] != current
                    or self._disk.retained_receipt_fixture(receipt.plan.transaction_id) != receipt):
                raise ValueError("backup retry context changed")
            return self._materialize_locked(receipt, policy, checkpoint)

    def create_backup_fixture(self, ref, *, confirm):
        with self._access(exclusive=True):
            pointer = self._verified_pointer(ref.workspace_id, ref)
            return self._vault.create(pointer, confirm=confirm)

    def protect_backup_fixture(self, ref, *, confirm):
        with self._access(exclusive=True):
            pointer = self._verified_pointer(ref.workspace_id, ref)
            return self._vault.protect(pointer, confirm=confirm)

    def unprotect_backup_fixture(self, ref, *, confirm):
        """Remove only a manual backup pin; all bytes/recovery pins remain."""
        with self._access(exclusive=True):
            pointer = self._verified_pointer(ref.workspace_id, ref)
            return self._vault.set_protection(pointer, protected=False, confirm=confirm)

    def capture_recovery_fixture(self, draft, *, confirm):
        with self._access(exclusive=True):
            pointer = self._verified_pointer(draft.workspace_id)
            return self._vault.capture_recovery(draft, pointer, confirm=confirm)

    def preview_restore_fixture(self, current, *, backup_ref=None, recovery_id=None):
        with self._access(exclusive=False):
            pointer = self._verified_pointer(current.workspace_id)
            return self._vault.preview_restore(current, pointer, backup_ref=backup_ref,
                                               recovery_id=recovery_id)

    def apply_restore_fixture(self, current, preview, *, confirm, backup_ref=None, recovery_id=None):
        """Explicitly return a new draft, not a pointer mutation or commit."""
        with self._access(exclusive=True):
            pointer = self._verified_pointer(current.workspace_id)
            observed = self._vault.preview_restore(current, pointer,
                           backup_ref=backup_ref, recovery_id=recovery_id)
            if observed != preview:
                raise ValueError("restore preview changed")
            if confirm(observed) is not True:
                raise PermissionError("explicit restore confirmation required")
            if (self._verified_pointer(current.workspace_id) != pointer
                    or self._vault.preview_restore(current, pointer,
                         backup_ref=backup_ref, recovery_id=recovery_id) != observed):
                raise ValueError("restore context changed")
            return observed.result

    def list_backups_fixture(self):
        with self._access(exclusive=False):
            return self._vault.list_records()

    def verify_retention(self):
        with self._access(exclusive=False):
            return self._retention.status()

    def publish_fixture(self, prepared, snapshot, *, checkpoint=lambda _: None):
        # Under the native lock PR86 rechecks exact prior pointer, entire
        # ledger and proposed manifest before any publication.
        with self._access(exclusive=True):
            self._slot_name(prepared.plan.proposed.ref.revision)
            return self._disk.publish_fixture(prepared, snapshot, checkpoint=checkpoint)

    def reconcile_fixture(self, tx, *, confirm, checkpoint=lambda _: None):
        with self._access(exclusive=True):
            return self._disk.reconcile_fixture(tx, confirm=confirm, checkpoint=checkpoint)

    def preserve_fixture_temporary(self, tx, *, confirm, checkpoint=lambda _: None):
        with self._access(exclusive=True):
            return self._disk.preserve_fixture_temporary(tx, confirm=confirm, checkpoint=checkpoint)

    def _metadata_aux_evidence(self):
        _,abandoned = self._aux_inventory()
        self._retention.verify_prior()
        self._vault.verify()
        return (self._aux_stamp(self._vault.path,MAX_ENVELOPE),
                self._aux_stamp(self._retention.path,1024*1024),abandoned)

    def inspect_metadata_recovery_fixture(self, tx=None):
        with self._access(exclusive=False):
            return (self._disk.inspect_metadata_recovery_fixture(tx),
                    self._metadata_aux_evidence())

    def preserve_metadata_recovery_fixture(self, preview, *, confirm):
        with self._access(exclusive=True):
            raw,aux = preview
            if self._metadata_aux_evidence()!=aux:
                raise ValueError("metadata auxiliary evidence changed")
            def approved(observed):
                if observed!=raw or confirm(preview) is not True:
                    return False
                if self._metadata_aux_evidence()!=aux:
                    raise ValueError("metadata auxiliary evidence changed")
                return True
            self._disk.preserve_metadata_recovery_fixture(raw,confirm=approved)
            if self._metadata_aux_evidence()!=aux:
                raise ValueError("metadata auxiliary evidence changed")
            return preview

    def inspect(self, tx):
        with self._access(exclusive=False):
            return self._disk.inspect(tx)

    def retained_receipt_fixture(self, tx):
        with self._access(exclusive=False):
            return self._disk.retained_receipt_fixture(tx)

    def _verified_pointer(self, workspace_id, ref=None):
        require_uuid(workspace_id, "workspace_id")
        current, _, _ = self._disk._observed_current()
        if current is None or current.ref.workspace_id != workspace_id:
            raise LookupError("no current workspace")
        rows = self._disk._journals()
        self._disk._audit_retention(rows, current, workspace_id)
        if ref is None:
            return current
        if not isinstance(ref, WorkspaceRef) or ref.workspace_id != workspace_id:
            raise ValueError("exact same-workspace revision required")
        matches = tuple(row.plan.proposed for row in rows
                        if row.state in _CONFIRMED and row.plan.proposed.ref == ref)
        if len(matches) != 1:
            raise LookupError("unknown committed revision")
        return matches[0]

    @contextmanager
    def reader(self, workspace_id, *, ref=None):
        """Pin an exact immutable snapshot before releasing the catalog gate.

        A different cooperating process may publish another revision while
        this snapshot is held. Acquisition remains serialized against writes;
        read() never follows the current pointer or scans mutable journal rows.
        A single coordinator instance still serializes its own operations.
        """
        with self._local_access(), ExitStack() as pins:
            with self._native(exclusive=False):
                pointer = self._verified_pointer(workspace_id, ref)
                pins.enter_context(self._revision_lock(pointer, exclusive=False))
                evidence = self._disk._previous_evidence(pointer)
                lease = ReaderLease(uuid4(), pointer)
            self._active = (lease, get_ident(), evidence)
            try:
                yield lease
            finally:
                self._active = None

    def read(self, lease):
        active = self._active
        if (not isinstance(lease, ReaderLease) or active is None
                or active[:2] != (lease, get_ident())):
            raise PermissionError("inactive or foreign reader lease")
        evidence = self._disk._previous_evidence(lease.pointer)
        if evidence != active[2]:
            raise ValueError("leased revision evidence changed")
        return evidence[0]
