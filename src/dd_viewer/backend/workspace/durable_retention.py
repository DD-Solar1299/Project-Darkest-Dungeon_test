"""I08 isolated retention checkpoint, not a product manifest or deletion grant.

Stores a bounded canonical inventory of terminal ledger artifacts. The prior
checkpoint remains a floor for append-only history until explicit recapture.
No anti-rollback/authenticity proof, physical backup copies, GC or restore.
"""
import json
import os
import stat
from hashlib import sha256
from uuid import uuid4

from dd_viewer.backend.workspace.durable_metadata import (
    MAX_ENVELOPE, encode_metadata, decode_metadata,
)
from dd_viewer.shared.models.file_ref import _relative_path
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.recovery import BackupPolicy
from dd_viewer.shared.models.transaction import CurrentPointer, JournalState as S

_LIMIT = 1024 * 1024
_MAX_ROWS = 1024
_CONFIRMED = (S.COMMITTED, S.INDEX_PENDING, S.COMPLETED)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _encode(payload):
    raw = _canonical(payload)
    result = _canonical([payload, sha256(raw).hexdigest()])
    if len(result) > _LIMIT:
        raise ValueError("retention checkpoint limit")
    return result


def _decode(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= _LIMIT:
        raise ValueError("invalid retention checkpoint size")
    try:
        payload, digest = json.loads(raw)
        schema, pointer, rows, policy, backups, protected = payload
        if type(schema) is not int or schema != 1 or _encode(payload) != raw:
            raise ValueError("retention schema or digest mismatch")
        if pointer is not None:
            decode_metadata(pointer.encode("utf-8"), CurrentPointer)
        BackupPolicy(*policy)
        if not isinstance(rows, list) or len(rows) > _MAX_ROWS:
            raise ValueError("retention rows limit")
        names = []
        for name, size, digest in rows:
            if (not _relative_path(name) or "/" in name or name == "current.json"
                    or type(size) is not int
                    or not (0 if name.startswith("abandoned-write-") else 1) <= size <= MAX_ENVELOPE):
                raise ValueError("invalid retained row")
            Fingerprint(digest)
            names.append(name)
        if names != sorted(set(names)):
            raise ValueError("noncanonical retained inventory")
        for values in (backups, protected):
            if (not isinstance(values, list) or any(type(v) is not int or v < 0 for v in values)
                    or values != sorted(set(values))):
                raise ValueError("invalid revision selection")
        return payload
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
        raise ValueError("invalid retention checkpoint") from exc


def select_backup_revisions(committed, current, protected, policy):
    """Pure count policy; protected references are never eviction candidates."""
    if not isinstance(policy, BackupPolicy):
        raise TypeError("typed backup policy required")
    committed, protected = set(committed), set(protected)
    if (not protected <= committed
            or (current is None and committed)
            or (current is not None and current not in protected)):
        raise ValueError("invalid protected revision")
    eligible = committed - ({current} if current is not None else set())
    return (sorted((eligible & protected) |
                   set(sorted(eligible - protected, reverse=True)[:policy.count]))
            if policy.enabled else [])


class RetentionCheckpoint:
    """Owned private fixture only; caller holds native catalog lock."""
    def __init__(self, root, disk):
        self.root, self.disk = root, disk
        self.path = root / "retention.json"

    def _read(self, allowed_temp=None):
        pending = tuple(self.root.glob("retention-*.tmp"))
        if pending != (() if allowed_temp is None else (allowed_temp,)):
            raise ValueError("unresolved retention checkpoint write")
        st = self.path.lstat()
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1
                or getattr(st, "st_file_attributes", 0) & 0x400):
            raise ValueError("unsafe retention checkpoint")
        with self.path.open("rb") as stream:
            raw = stream.read(_LIMIT + 1)
        return _decode(raw)

    def initialize(self):
        raw = _encode([1, None, [], [False, 10], [], []])
        with self.path.open("xb") as stream:
            if stream.write(raw) != len(raw):
                raise OSError("short retention checkpoint write")
            stream.flush()
            os.fsync(stream.fileno())
        self._read()

    def _row(self, path):
        raw = self.disk._artifact_bytes(path)
        return [path.name, len(raw), sha256(raw).hexdigest()]

    def verify_prior(self, allowed_temp=None):
        payload = self._read(allowed_temp)
        for name, size, digest in payload[2]:
            if self._row(self.disk._root / name) != [name, size, digest]:
                raise ValueError("retained artifact changed")
        if payload[1] is not None:
            pointer = decode_metadata(payload[1].encode("utf-8"), CurrentPointer)
            self.disk._previous_evidence(pointer)
        return payload

    def _inventory(self):
        return [self._row(path) for path in self.disk._inventory()
                if path.name != "current.json"]

    def _audit_empty_catalog(self):
        # Preserve the established empty-catalog error classification while
        # permitting only explicitly preserved, digest-verified metadata.
        if any(not p.name.startswith("abandoned-write-") for p in self.disk._inventory()):
            raise ValueError("unattributed fixture artifacts")
        self.disk._audit_retention((),None,None)

    def status(self):
        prior = self.verify_prior()
        current, _, _ = self.disk._observed_current()
        rows = self.disk._journals()
        if current is not None or rows:
            uid = current.ref.workspace_id if current is not None else rows[0].plan.workspace_id
            self.disk._audit_retention(rows, current, uid)
        else:
            self._audit_empty_catalog()
        pointer = None if current is None else encode_metadata(current).decode("utf-8")
        return "CURRENT" if prior[1:3] == [pointer, self._inventory()] else "APPENDED"

    def _checkpoint(self, point):
        """Synthetic fault injection only."""
        pass

    def capture(self, current, rows, policy, leased, manual=()):
        if not isinstance(policy, BackupPolicy):
            raise TypeError("typed backup policy required")
        prior = self.verify_prior()
        if current is not None or rows:
            uid = current.ref.workspace_id if current is not None else rows[0].plan.workspace_id
            self.disk._audit_retention(rows, current, uid)
        else:
            self._audit_empty_catalog()
        committed = {row.plan.proposed.ref.revision for row in rows if row.state in _CONFIRMED}
        protected = set(leased) | set(manual)
        if current is not None:
            protected.add(current.ref.revision)
        for row in rows:
            if row.state is S.INDEX_PENDING:
                protected.add(row.plan.proposed.ref.revision)
                if row.plan.previous is not None:
                    protected.add(row.plan.previous.ref.revision)
        backups = select_backup_revisions(committed,
                    None if current is None else current.ref.revision, protected, policy)
        pointer = None if current is None else encode_metadata(current).decode("utf-8")
        payload = [1, pointer, self._inventory(), [policy.enabled, policy.count],
                   backups, sorted(protected)]
        raw = _encode(payload)
        temporary = self.root / ("retention-" + str(uuid4()) + ".tmp")
        with temporary.open("xb") as stream:
            self._checkpoint("retention:empty")
            split = max(1,len(raw)//2)
            if stream.write(raw[:split]) != split:
                raise OSError("short retention checkpoint write")
            stream.flush()
            self._checkpoint("retention:partial")
            if stream.write(raw[split:]) != len(raw)-split:
                raise OSError("short retention checkpoint write")
            stream.flush()
            os.fsync(stream.fileno())
        with temporary.open("rb") as stream:
            if _decode(stream.read(_LIMIT + 1)) != payload:
                raise ValueError("retention checkpoint readback mismatch")
        # Recheck exact prior checkpoint and observed inventory before replace.
        # The private catalog lock prevents cooperating writers during capture.
        self._checkpoint("retention:staged")
        with temporary.open("rb") as stream:
            if _decode(stream.read(_LIMIT + 1)) != payload:
                raise ValueError("retention checkpoint stage changed")
        if (self.verify_prior(temporary) != prior
                or self.disk._observed_current()[0] != current
                or self._inventory() != payload[2]):
            raise ValueError("retention context changed")
        os.replace(temporary, self.path)
        self._checkpoint("retention:published")
        if self.verify_prior() != payload:
            raise ValueError("published retention checkpoint mismatch")
        return {"backup_revisions": tuple(backups),
                "protected_revisions": tuple(sorted(protected)),
                "leased_revisions": tuple(sorted(leased)),
                "artifact_count": len(payload[2])}
