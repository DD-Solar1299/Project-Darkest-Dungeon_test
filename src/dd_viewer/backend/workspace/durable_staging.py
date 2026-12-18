"""I08 isolated disk protocol candidate, NOT a production storage adapter.

Only a newly allocated private temporary directory, one workspace, sequential
fixture processes under a trusted parent. No product path, original-file writes, runtime wiring,
native handle protection, cross-process lease, directory flush/power-loss
guarantee or actual approval. Faults leave evidence for read-only inspection.
"""
import os
import re
from hashlib import sha256
import stat
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from threading import Lock
from uuid import UUID, uuid4

from dd_viewer.backend.workspace.durable_metadata import (
    MAX_ENVELOPE, encode_metadata, decode_metadata, inspect_restart,
)
from dd_viewer.shared.models.identity import require_uuid
from dd_viewer.shared.models.transaction import (
    CurrentPointer, JournalEntry, JournalState as S, CommitReceipt,
)
from dd_viewer.shared.models.workspace import WorkspaceSnapshot

_CONFIRMED = (S.COMMITTED, S.INDEX_PENDING, S.COMPLETED)
_MAX_JOURNALS = 128
_MAX_ARTIFACTS = 1024


class IsolatedDiskStaging:
    """Synthetic protocol harness. No production path/authority input.

    A fresh object allocates its own temp directory. Inspection rereads disk,
    never a cached pointer or receipt. A trusted parent can hand the scratch
    identity to sequential child fixtures; no product restart locator or lease.
    """

    def __init__(self):
        self._temporary = TemporaryDirectory(prefix="dd-i08-isolated-")
        self._root = Path(self._temporary.name)
        st = self._root.lstat()
        self._identity = (st.st_dev, st.st_ino)
        self._lock = Lock()
        self._closed = False

    def _fixture_locator(self):
        self._guard()
        return self._root, self._identity

    @classmethod
    def _attach_fixture(cls, locator):
        """Private test handoff only; caller must ensure prior process exited.

        Not a security boundary or an authorization mechanism. No user path
        or runtime caller is accepted by the product. The parent owns cleanup.
        """
        root, identity = locator
        if (not isinstance(root, Path) or not root.is_absolute()
                or not root.name.startswith("dd-i08-isolated-")
                or root.parent.resolve() != Path(gettempdir()).resolve()
                or type(identity) is not tuple or len(identity) != 2):
            raise ValueError("invalid scratch fixture locator")
        result = cls.__new__(cls)
        result._temporary = None
        result._root, result._identity = root, identity
        result._lock = Lock()
        result._closed = False
        result._guard()
        return result

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        with self._lock:
            if not self._closed:
                self._closed = True
                if self._temporary is not None:
                    self._temporary.cleanup()

    def _guard(self):
        if self._closed:
            raise RuntimeError("isolated staging closed")
        st = self._root.lstat()
        if (not stat.S_ISDIR(st.st_mode)
                or (st.st_dev, st.st_ino) != self._identity
                or getattr(st, "st_file_attributes", 0) & 0x400):
            raise ValueError("scratch root identity changed")

    def _path(self, kind, tx=None):
        self._guard()
        if kind == "current":
            if tx is not None:
                raise ValueError("current is not transaction scoped")
            return self._root / "current.json"
        if kind not in ("journal", "stage", "snapshot", "receipt"):
            raise ValueError("unknown scratch record")
        require_uuid(tx, "transaction")
        return self._root / (kind + "-" + str(tx) + ".json")

    def _regular(self, path):
        self._guard()
        if path.parent != self._root:
            raise ValueError("scratch file required")
        st = path.lstat()
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1
                or st.st_dev != self._identity[0]
                or getattr(st, "st_file_attributes", 0) & 0x400):
            raise ValueError("unsafe scratch file")
        return st

    def _read(self, path, kind):
        self._regular(path)
        with path.open("rb") as stream:
            raw = stream.read(MAX_ENVELOPE + 1)
        return decode_metadata(raw, kind)

    def _optional(self, path, kind):
        # Only missing at lstat means absent. Failed open/decode is not absence.
        try:
            path.lstat()
        except FileNotFoundError:
            self._guard()
            return None
        return self._read(path, kind)

    def _replace(self, path, value, label, checkpoint, *, expected=None):
        """Same scratch directory, file flush, replace and exact readback.

        No directory flush on Windows here, no claim of native atomic
        durability under power loss. The private temp harness has one writer.
        """
        raw = encode_metadata(value)
        kind = type(value)
        if self._optional(path, kind) != expected:
            raise ValueError("unexpected prior metadata")
        temporary = self._root / ("write-" + str(uuid4()) + ".tmp")
        checkpoint(label + ":before_write")
        self._guard()
        with temporary.open("xb") as stream:
            checkpoint(label + ":empty")
            split = max(1,len(raw)//2)
            if stream.write(raw[:split]) != split:
                raise OSError("short metadata write")
            stream.flush()
            checkpoint(label + ":partial")
            if stream.write(raw[split:]) != len(raw)-split:
                raise OSError("short metadata write")
            stream.flush()
            checkpoint(label + ":before_fsync")
            os.fsync(stream.fileno())
        if self._read(temporary, kind) != value:
            raise ValueError("temporary readback mismatch")
        checkpoint(label + ":before_replace")
        if self._optional(path, kind) != expected or self._read(temporary,kind) != value:
            raise ValueError("prior or temporary metadata changed")
        os.replace(temporary, path)
        checkpoint(label + ":after_replace")
        if self._read(path, kind) != value:
            raise ValueError("published metadata mismatch")

    def _observed_current(self):
        pointer = self._optional(self._path("current"), CurrentPointer)
        if pointer is None:
            return None, None, None
        snap = self._read(self._path("snapshot", pointer.transaction_id), WorkspaceSnapshot)
        journal = self._read(self._path("journal", pointer.transaction_id), JournalEntry)
        if (journal.plan.proposed != pointer or journal.state not in _CONFIRMED
                or inspect_restart(journal, pointer, snap) is S.RECOVERY_REQUIRED):
            raise ValueError("current revision not confirmed")
        return pointer, snap, journal

    def _inventory(self):
        self._guard()
        paths = []
        for path in self._root.iterdir():
            if len(paths) >= _MAX_ARTIFACTS:
                raise ValueError("scratch artifact limit")
            self._regular(path)
            paths.append(path)
        return tuple(sorted(paths, key=lambda p: p.name))

    def _journals(self):
        rows = []
        for path in self._inventory():
            if not path.name.startswith("journal-") or path.suffix != ".json":
                continue
            if len(rows) >= _MAX_JOURNALS:
                raise ValueError("scratch journal limit")
            row = self._read(path, JournalEntry)
            if path != self._path("journal", row.plan.transaction_id):
                raise ValueError("journal identity mismatch")
            rows.append(row)
        return tuple(rows)

    def _snapshot_matches(self, snapshot, pointer):
        return (snapshot.ref == pointer.ref
                and snapshot.transaction_id == pointer.transaction_id
                and snapshot.fingerprint == pointer.manifest_fingerprint)

    def _artifact_bytes(self, path, *, allow_empty=False):
        before = self._regular(path)
        if not (0 if allow_empty or path.name.startswith("abandoned-write-") else 1) <= before.st_size <= MAX_ENVELOPE:
            raise ValueError("invalid retained artifact size")
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            if (opened.st_dev,opened.st_ino,opened.st_size)!=(before.st_dev,before.st_ino,before.st_size):
                raise ValueError("retained artifact changed")
            raw = stream.read(MAX_ENVELOPE+1)
        after = self._regular(path)
        if (len(raw)!=before.st_size or (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)
                !=(before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)):
            raise ValueError("retained artifact changed")
        return raw

    @staticmethod
    def _temporary_token(name):
        match = re.fullmatch(r"write-([0-9a-f-]{36})[.]tmp",name)
        if match is None or str(UUID(match[1]))!=match[1]:
            raise ValueError("noncanonical temporary name")
        return match[1]

    def _abandoned_stamp(self,path):
        name,sep,checksum = path.name[10:].rpartition(".abandoned-")
        if not sep:
            raise ValueError("invalid abandoned metadata name")
        self._temporary_token(name)
        raw = self._artifact_bytes(path,allow_empty=True)
        if sha256(raw).hexdigest()!=checksum:
            raise ValueError("abandoned metadata evidence changed")
        return (path.name,len(raw),checksum)

    def _metadata_recovery_evidence(self, tx):
        if tx is not None:
            require_uuid(tx,"transaction")
        inventory = self._inventory()
        temps = tuple(p for p in inventory if p.name.startswith("write-") and p.suffix==".tmp")
        if len(temps)!=1:
            raise ValueError("no unique unpublished metadata record")
        stage = temps[0]
        self._temporary_token(stage.name)
        rows = self._journals()
        active = next((r for r in rows if r.plan.transaction_id==tx),None)
        pointer = self._optional(self._path("current"),CurrentPointer)
        ignored = {stage}
        if active is not None:
            observation = self._observe_recovery(tx)
            journal, observed, snapshot, _, receipt = observation
            state = self._inspect_observation(observation)
            if receipt is None:
                if state not in (*_CONFIRMED,S.ABORTED) and not (
                        journal.state is S.PROMOTED and journal.validation_report_id is not None
                        and observed==journal.plan.proposed and snapshot is not None
                        and self._snapshot_matches(snapshot,observed)):
                    raise ValueError("metadata recovery evidence insufficient")
                self._previous_evidence(journal.plan.previous)
                ignored.add(self._path("journal",tx))
                for kind in ("stage","snapshot"):
                    path = self._path(kind,tx)
                    value = self._optional(path,WorkspaceSnapshot)
                    if value is not None:
                        if not self._snapshot_matches(value,journal.plan.proposed):
                            raise ValueError("metadata recovery snapshot mismatch")
                        ignored.add(path)
                if all(self._path(k,tx) in ignored for k in ("stage","snapshot")):
                    raise ValueError("ambiguous metadata recovery snapshot")
                if pointer==journal.plan.proposed:
                    ignored.add(self._path("current"))
                for path in inventory:
                    if path.name.startswith(f"retained-{tx}-") and path.suffix==".json":
                        token = UUID(path.name[46:-5])
                        if path!=self._retained_path(tx,token):
                            raise ValueError("invalid retained metadata")
                        self._temporary_matches(self._artifact_bytes(path),journal)
                        ignored.add(path)
                rows = tuple(r for r in rows if r!=active)
                pointer = journal.plan.previous
        # With no published journal, never infer an operation or create receipt.
        uid = active.plan.workspace_id if active is not None else (
            pointer.ref.workspace_id if pointer is not None else (
                rows[0].plan.workspace_id if rows else tx))
        self._audit_retention(rows,pointer,uid,ignored=ignored)
        evidence = []
        for path in inventory:
            raw = self._artifact_bytes(path,allow_empty=path==stage)
            evidence.append((path.name,len(raw),sha256(raw).hexdigest()))
        return (tx, next(row for row in evidence if row[0]==stage.name),tuple(evidence))

    def inspect_metadata_recovery_fixture(self, tx=None):
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("scratch writer busy")
        try:
            return self._metadata_recovery_evidence(tx)
        finally:
            self._lock.release()

    def preserve_metadata_recovery_fixture(self, preview, *, confirm):
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("scratch writer busy")
        try:
            tx,stamp,_ = preview
            if self._metadata_recovery_evidence(tx)!=preview or confirm(preview) is not True:
                raise PermissionError("explicit exact metadata recovery confirmation required")
            if self._metadata_recovery_evidence(tx)!=preview:
                raise ValueError("metadata recovery evidence changed")
            stage = self._root / stamp[0]
            dest = self._root / ("abandoned-"+stamp[0]+".abandoned-"+stamp[2])
            self._require_absent(dest)
            os.replace(stage,dest)
            if self._abandoned_stamp(dest)[1:]!=stamp[1:]:
                raise ValueError("abandoned metadata readback changed")
            return preview
        finally:
            self._lock.release()

    def _temporary_matches(self, raw, journal):
        """Only canonical typed records bound to a known exact transaction.

        A preserved temporary is evidence, not authority to publish its value.
        A partial/corrupt/unknown record cannot be attributed by guessing.
        """
        for kind in (WorkspaceSnapshot, CurrentPointer, JournalEntry, CommitReceipt):
            try:
                value = decode_metadata(raw, kind)
            except ValueError:
                continue
            if kind is WorkspaceSnapshot:
                matches = self._snapshot_matches(value, journal.plan.proposed)
            elif kind is CurrentPointer:
                matches = value == journal.plan.proposed
            else:
                matches = value.plan == journal.plan
                if kind is JournalEntry and journal.validation_report_id is not None:
                    matches = matches and value.validation_report_id in (
                        None, journal.validation_report_id)
            if matches:
                return
            break
        raise ValueError("unattributed or invalid temporary record")

    def _require_absent(self, path):
        self._guard()
        try:
            path.lstat()
        except FileNotFoundError:
            return
        raise ValueError("retention destination exists")

    def _retained_path(self, tx, token):
        require_uuid(tx, "transaction")
        require_uuid(token, "artifact token")
        self._guard()
        return self._root / f"retained-{tx}-{token}.json"

    def _audit_retention(self, rows, current, workspace_id, *, ignored=()):
        """Read-only full scratch ledger audit. Retain every terminal record.

        Only a single contiguous committed chain is authoritative. ABORTED
        attempts are non-authoritative, must have a matching receipt and a
        base on that chain (or the initial empty base). Their verified stage
        or promoted orphan is kept, never treated as a committed revision.
        """
        chain = {}
        operations = set()
        by_tx = {}
        allowed = set()
        if current is not None:
            allowed.add(self._path("current"))
        for row in rows:
            plan = row.plan
            tx = plan.transaction_id
            if (plan.workspace_id != workspace_id or tx in by_tx
                    or plan.operation_id in operations):
                raise ValueError("duplicate or unrelated transaction history")
            by_tx[tx] = row
            operations.add(plan.operation_id)
            receipt_path = self._path("receipt", tx)
            receipt = self._optional(receipt_path, CommitReceipt)
            if receipt is None:
                raise ValueError("missing terminal history receipt")
            allowed.update((self._path("journal", tx), receipt_path))
            if (receipt.plan != plan or receipt.state != row.state
                    or receipt.reason != row.reason):
                raise ValueError("unconfirmed history receipt")
            stage_path = self._path("stage", tx)
            snapshot_path = self._path("snapshot", tx)
            stage = self._optional(stage_path, WorkspaceSnapshot)
            snap = self._optional(snapshot_path, WorkspaceSnapshot)
            if row.state in _CONFIRMED:
                if (not receipt.saved or receipt.committed != plan.proposed
                        or snap is None or not self._snapshot_matches(snap, plan.proposed)
                        or stage is not None or plan.proposed.ref.revision in chain):
                    raise ValueError("invalid committed history")
                chain[plan.proposed.ref.revision] = row
                allowed.add(snapshot_path)
            elif row.state is S.ABORTED:
                if receipt.saved or receipt.committed is not None or (
                        stage is not None and snap is not None):
                    raise ValueError("invalid aborted history")
                for path, value in ((stage_path, stage), (snapshot_path, snap)):
                    if value is not None:
                        if not self._snapshot_matches(value, plan.proposed):
                            raise ValueError("aborted artifact mismatch")
                        allowed.add(path)
            else:
                raise ValueError("unresolved transaction history")
        if current is None:
            if chain:
                raise ValueError("committed history without current pointer")
        else:
            if (len(chain) != current.ref.revision + 1
                    or chain.get(current.ref.revision) is None
                    or chain[current.ref.revision].plan.proposed != current):
                raise ValueError("incomplete committed chain")
        for row in rows:
            old = row.plan.previous
            if old is not None and (
                    chain.get(old.ref.revision) is None
                    or chain[old.ref.revision].plan.proposed != old):
                raise ValueError("unknown prior revision")
        for path in self._inventory():
            if path in allowed or path in ignored:
                continue
            if path.name.startswith("abandoned-write-"):
                self._abandoned_stamp(path)
                continue
            if path.name.startswith("retained-") and path.suffix == ".json":
                try:
                    tx = UUID(path.name[9:45])
                    token = UUID(path.name[46:-5])
                    row = by_tx[tx]
                except (ValueError, KeyError) as exc:
                    raise ValueError("unattributed retained record") from exc
                if path != self._retained_path(tx, token):
                    raise ValueError("noncanonical retained record")
                self._temporary_matches(self._artifact_bytes(path), row)
            else:
                raise ValueError("unresolved scratch artifact")

    def preserve_fixture_temporary(self, tx, *, confirm, checkpoint=lambda _: None):
        """Explicitly retain complete, attributable unpublished temp bytes.

        Never install them as authoritative records, delete evidence, or infer
        a missing journal. Parent fixture guarantees exclusive process access.
        Partial/corrupt/unattributable bytes remain in place and block writes.
        """
        require_uuid(tx, "transaction")
        if not callable(confirm) or not callable(checkpoint):
            raise TypeError("trusted fixture callbacks required")
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("scratch writer busy")
        try:
            observation = self._observe_recovery(tx)
            journal, pointer, snapshot, previous, receipt = observation
            prior = self._previous_evidence(journal.plan.previous)
            state = self._inspect_observation(observation)
            if state not in (*_CONFIRMED, S.ABORTED) and not (
                    journal.state is S.PROMOTED and journal.validation_report_id is not None
                    and pointer == journal.plan.proposed and snapshot is not None
                    and self._snapshot_matches(snapshot, pointer) and receipt is None):
                raise ValueError("temporary record recovery evidence insufficient")
            records = []
            for path in self._inventory():
                if path.name.startswith("write-") and path.suffix == ".tmp":
                    token = UUID(path.name[6:-4])
                    if path.name != f"write-{token}.tmp":
                        raise ValueError("noncanonical temporary name")
                    raw = self._artifact_bytes(path)
                    self._temporary_matches(raw, journal)
                    dest = self._retained_path(tx, token)
                    self._require_absent(dest)
                    records.append((path, dest, raw))
            if not records:
                return ()
            if confirm(observation, tuple((p.name, raw) for p, _, raw in records)) is not True:
                raise PermissionError("explicit retention confirmation required")
            if (self._observe_recovery(tx) != observation
                    or self._previous_evidence(journal.plan.previous) != prior):
                raise ValueError("retention evidence changed")
            if tuple(p for p in self._inventory()
                     if p.name.startswith("write-") and p.suffix == ".tmp") != tuple(
                         p for p, _, _ in records):
                raise ValueError("temporary inventory changed")
            for path, dest, raw in records:
                if self._artifact_bytes(path) != raw:
                    raise ValueError("temporary record changed")
                self._require_absent(dest)
            for path, dest, raw in records:
                checkpoint("retain:before_replace")
                if self._artifact_bytes(path) != raw:
                    raise ValueError("temporary record changed")
                self._require_absent(dest)
                os.replace(path, dest)
                checkpoint("retain:after_replace")
                if self._artifact_bytes(dest) != raw:
                    raise ValueError("retained record readback mismatch")
            return tuple(dest.name for _, dest, _ in records)
        finally:
            self._lock.release()

    def retained_receipt_fixture(self, tx):
        """Read only a terminal historical receipt after full ledger validation.

        Unlike inspect/reconcile (most recent attempt), this does not compare
        a historical transaction to today's pointer as if it were current.
        """
        require_uuid(tx, "transaction")
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("scratch writer busy")
        try:
            rows = self._journals()
            selected = next((row for row in rows if row.plan.transaction_id == tx), None)
            if selected is None:
                raise ValueError("unknown transaction")
            current, _, _ = self._observed_current()
            self._audit_retention(rows, current, selected.plan.workspace_id)
            return self._read(self._path("receipt", tx), CommitReceipt)
        finally:
            self._lock.release()

    def _preflight(self, prepared, snapshot):
        if not isinstance(prepared, JournalEntry) or prepared.state is not S.PREPARED:
            raise ValueError("synthetic prepared journal required")
        encode_metadata(prepared)
        encode_metadata(snapshot)
        plan = prepared.plan
        if (not isinstance(snapshot, WorkspaceSnapshot)
                or snapshot.ref != plan.proposed.ref
                or snapshot.transaction_id != plan.transaction_id
                or snapshot.fingerprint != plan.proposed.manifest_fingerprint):
            raise ValueError("proposed snapshot mismatch")
        current, _, _ = self._observed_current()
        if current != plan.previous:
            raise ValueError("stale current pointer")
        # A confirmed pointer is not a complete operation record. A missing
        # receipt may be recoverable, but cannot authorize the next write.
        # Unpublished temporary records likewise require separate review.
        if current is not None:
            journal = self._read(self._path("journal", current.transaction_id), JournalEntry)
            receipt = self._optional(self._path("receipt", current.transaction_id), CommitReceipt)
            if (receipt is None or receipt.plan != journal.plan
                    or receipt.state != journal.state or receipt.committed != current
                    or receipt.reason != journal.reason or not receipt.saved):
                raise ValueError("current receipt not confirmed")
        if any(self._root.glob("write-*.tmp")):
            raise ValueError("unresolved temporary record")
        rows = self._journals()
        if len(rows) >= _MAX_JOURNALS:
            raise ValueError("scratch journal limit")
        self._audit_retention(rows, current, plan.workspace_id)
        for row in rows:
            if (row.plan.operation_id == plan.operation_id
                    or row.plan.transaction_id == plan.transaction_id):
                raise ValueError("operation or transaction already recorded")
        for kind in ("stage", "snapshot", "receipt"):
            path = self._path(kind, plan.transaction_id)
            try:
                path.lstat()
            except FileNotFoundError:
                continue
            raise ValueError("unexpected transaction artifact")
        return current

    def publish_fixture(self, prepared, snapshot, *, checkpoint=lambda _: None):
        """Exercise the physical protocol with trusted synthetic test records.

        PREPARED input is not a grant or validated product request. No refresh
        is performed; confirmed storage reports INDEX_PENDING, never COMPLETED.
        Exceptions propagate, no speculative rollback or blind retry.
        """
        if not callable(checkpoint):
            raise TypeError("fault injection callback required")
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("scratch writer busy")
        try:
            old = self._preflight(prepared, snapshot)
            plan = prepared.plan
            tx = plan.transaction_id
            journal_path = self._path("journal", tx)
            starting = replace(prepared, state=S.PREPARING, validation_report_id=None)
            self._replace(journal_path, starting, "preparing", checkpoint)
            stage = self._path("stage", tx)
            self._replace(stage, snapshot, "stage", checkpoint)
            self._replace(journal_path, prepared, "prepared", checkpoint, expected=starting)
            promoted_path = self._path("snapshot", tx)
            checkpoint("promote:before_replace")
            if (self._optional(promoted_path, WorkspaceSnapshot) is not None
                    or self._read(stage, WorkspaceSnapshot) != snapshot):
                raise ValueError("staged snapshot changed or destination exists")
            os.replace(stage, promoted_path)
            checkpoint("promote:after_replace")
            if self._read(promoted_path, WorkspaceSnapshot) != snapshot:
                raise ValueError("promoted snapshot mismatch")
            promoted = replace(prepared, state=S.PROMOTED)
            self._replace(journal_path, promoted, "promoted", checkpoint, expected=prepared)
            # Recheck exact old pointer and immutable proposed snapshot before switch.
            if (self._observed_current()[0] != old
                    or self._read(promoted_path, WorkspaceSnapshot) != snapshot):
                raise ValueError("publication context changed")
            self._replace(self._path("current"), plan.proposed, "pointer", checkpoint,
                          expected=old)
            if self._read(promoted_path, WorkspaceSnapshot) != snapshot:
                raise ValueError("post-switch manifest mismatch")
            committed = replace(prepared, state=S.COMMITTED)
            self._replace(journal_path, committed, "committed", checkpoint, expected=promoted)
            pending = replace(committed, state=S.INDEX_PENDING, reason="index_refresh_pending")
            self._replace(journal_path, pending, "index_pending", checkpoint, expected=committed)
            receipt = CommitReceipt(plan, S.INDEX_PENDING, plan.proposed, pending.reason)
            self._replace(self._path("receipt", tx), receipt, "receipt", checkpoint)
            return receipt
        finally:
            self._lock.release()

    def _observe_recovery(self, tx):
        journal = self._read(self._path("journal", tx), JournalEntry)
        if journal.plan.transaction_id != tx:
            raise ValueError("journal identity mismatch")
        pointer = self._optional(self._path("current"), CurrentPointer)
        snapshot = (None if pointer is None else
                    self._read(self._path("snapshot", pointer.transaction_id),
                               WorkspaceSnapshot))
        previous = (self._read(self._path("journal", pointer.transaction_id), JournalEntry)
                    if pointer is not None and pointer == journal.plan.previous else None)
        receipt = self._optional(self._path("receipt", tx), CommitReceipt)
        return journal, pointer, snapshot, previous, receipt

    def _inspect_observation(self, observation):
        journal, pointer, snapshot, previous, receipt = observation
        state = inspect_restart(journal, pointer, snapshot, previous_journal=previous)
        if receipt is not None and (
                receipt.plan != journal.plan or receipt.state != journal.state
                or receipt.committed != (None if state is S.ABORTED else pointer)
                or receipt.reason != journal.reason
                or state not in (*_CONFIRMED, S.ABORTED)):
            return S.RECOVERY_REQUIRED
        return state

    def inspect(self, tx):
        """Read-only evidence classification for most recent attempted tx."""
        require_uuid(tx, "transaction")
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("scratch writer busy")
        try:
            try:
                return self._inspect_observation(self._observe_recovery(tx))
            except (OSError, ValueError, TypeError, RuntimeError):
                return S.RECOVERY_REQUIRED
        finally:
            self._lock.release()

    def _previous_evidence(self, pointer):
        if pointer is None:
            return None
        snap = self._read(self._path("snapshot", pointer.transaction_id), WorkspaceSnapshot)
        journal = self._read(self._path("journal", pointer.transaction_id), JournalEntry)
        receipt = self._read(self._path("receipt", pointer.transaction_id), CommitReceipt)
        if (journal.plan.proposed != pointer or journal.state not in _CONFIRMED
                or inspect_restart(journal, pointer, snap) is S.RECOVERY_REQUIRED
                or not receipt.saved or receipt.plan != journal.plan
                or receipt.state != journal.state or receipt.reason != journal.reason
                or receipt.committed != pointer):
            raise ValueError("previous revision evidence not confirmed")
        return snap, journal, receipt

    def reconcile_fixture(self, tx, *, confirm, checkpoint=lambda _: None):
        """Explicit, bounded scratch recovery; never switches current pointer.

        A prior-pointer abort is finalized only with exact prior confirmation.
        An already-published proposed pointer can be confirmed only with the
        validated PROMOTED journal and matching snapshot, or a confirmed journal.
        An absent receipt is reconstructed; inconsistent records are preserved
        and blocked. Unpublished temporary files require separate adjudication.
        This is not product authority, automatic recovery or a durable OS lease.
        """
        require_uuid(tx, "transaction")
        if not callable(confirm) or not callable(checkpoint):
            raise TypeError("trusted fixture callbacks required")
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("scratch writer busy")
        try:
            if any(self._root.glob("write-*.tmp")):
                raise ValueError("unresolved temporary record")
            observation = self._observe_recovery(tx)
            journal, pointer, snapshot, previous, receipt = observation
            state = self._inspect_observation(observation)
            prior_evidence = self._previous_evidence(journal.plan.previous)
            if receipt is not None:
                if state not in (*_CONFIRMED, S.ABORTED):
                    raise ValueError("receipt not confirmed")
                if (confirm(observation) is not True or self._observe_recovery(tx) != observation
                        or self._previous_evidence(journal.plan.previous) != prior_evidence):
                    raise PermissionError("recovery confirmation changed")
                return receipt

            if state is S.ABORTED:
                target = replace(journal, state=S.ABORTED,
                                 reason=journal.reason if journal.state is S.ABORTED else "reconciled_precommit_abort")
                committed = None
            elif (state in _CONFIRMED or (
                    journal.state is S.PROMOTED and journal.validation_report_id is not None
                    and pointer == journal.plan.proposed and snapshot is not None
                    and snapshot.ref == pointer.ref
                    and snapshot.transaction_id == pointer.transaction_id
                    and snapshot.fingerprint == pointer.manifest_fingerprint)):
                # A matching PROMOTED record proves only the fixture protocol
                # reached staging and pointer publication, not product safety.
                target = (journal if journal.state in (S.INDEX_PENDING, S.COMPLETED)
                          else replace(journal, state=S.INDEX_PENDING, reason="reconciled_index_pending"))
                committed = pointer
            else:
                raise ValueError("recovery evidence insufficient")
            if confirm(observation) is not True:
                raise PermissionError("explicit recovery confirmation required")
            if (self._observe_recovery(tx) != observation
                    or self._previous_evidence(journal.plan.previous) != prior_evidence
                    or any(self._root.glob("write-*.tmp"))):
                raise ValueError("recovery evidence changed")
            # Prior evidence, snapshot, current pointer are never changed here.
            if target != journal:
                self._replace(self._path("journal", tx), target, "reconcile_journal",
                              checkpoint, expected=journal)
            expected = (target, pointer, snapshot, previous, None)
            if self._observe_recovery(tx) != expected:
                raise ValueError("recovery readback changed")
            result = CommitReceipt(target.plan, target.state, committed, target.reason)
            self._replace(self._path("receipt", tx), result, "reconcile_receipt", checkpoint)
            if self._observe_recovery(tx) != (target, pointer, snapshot, previous, result):
                raise ValueError("recovery receipt readback changed")
            return result
        finally:
            self._lock.release()
