"""Bounded independent backup vault for I08 isolated fixtures only.

Physical snapshot copies and dirty recovery drafts in a separate envelope.
No GC, cross-volume guarantee, production authority or auto-restore.
"""
import base64
import json
import os
import stat
from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256
from uuid import UUID, uuid4

from dd_viewer.backend.workspace.durable_metadata import (
    encode_metadata, decode_metadata, MAX_ENVELOPE, MAX_CONTENT, MAX_FILES,
    _origin, _read_origin,
)
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.recovery import RecoveryDraft, RestorePreview
from dd_viewer.shared.models.transaction import CurrentPointer
from dd_viewer.shared.models.workspace import (
    WorkspaceDraft, WorkspaceFile, WorkspaceRef, WorkspaceSnapshot, files_fingerprint, _digest,
)

_LIMIT = MAX_ENVELOPE
_MAX_RECORDS = 128


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                      sort_keys=True, allow_nan=False).encode("utf-8")


def _encode(rows):
    payload = [1, rows]
    raw = _json([payload, sha256(_json(payload)).hexdigest()])
    if len(raw) > _LIMIT:
        raise ValueError("backup vault limit")
    return raw


def _draft_row(recovery):
    draft = recovery.draft
    if (draft.base_ref is None or len(draft.files) > MAX_FILES
            or sum(len(f.content) for f in draft.files) > MAX_CONTENT):
        raise ValueError("unsupported recovery draft")
    return [str(recovery.recovery_id), recovery.created_at.isoformat(),
            recovery.fingerprint.digest, str(draft.workspace_id), draft.base_ref.revision,
            draft.base_fingerprint.digest, draft.generation,
            [[str(f.file_id), f.path, base64.b64encode(f.content).decode("ascii"),
              _origin(f.origin), f.fingerprint.digest] for f in draft.files]]


def _draft_decode(row):
    rid, created, digest, uid, rev, base, gen, files = row
    if not isinstance(files, list) or len(files) > MAX_FILES:
        raise ValueError("recovery file limit")
    result, total = [], 0
    for fid, path, raw, origin, expected in files:
        if not isinstance(raw, str) or len(raw) > 4 * ((MAX_CONTENT + 2) // 3):
            raise ValueError("recovery content limit")
        content = base64.b64decode(raw, validate=True)
        total += len(content)
        if total > MAX_CONTENT:
            raise ValueError("recovery content limit")
        file = WorkspaceFile(UUID(fid), path, content, _read_origin(origin))
        if file.fingerprint != Fingerprint(expected):
            raise ValueError("recovery file digest mismatch")
        result.append(file)
    draft = WorkspaceDraft(UUID(uid), WorkspaceRef(UUID(uid), rev), Fingerprint(base),
                           gen, tuple(result))
    value = RecoveryDraft(UUID(rid), draft, datetime.fromisoformat(created), Fingerprint(digest))
    if _draft_row(value) != row:
        raise ValueError("noncanonical recovery draft")
    return value


def _decode(raw):
    try:
        payload, digest = json.loads(raw)
        schema, rows = payload
        if (type(schema) is not int or schema != 1 or not isinstance(rows, list)
                or len(rows) > _MAX_RECORDS or _encode(rows) != raw):
            raise ValueError("invalid backup vault")
        seen = set()
        for kind, key, protected, body in rows:
            if type(protected) is not bool:
                raise ValueError("invalid protection state")
            if kind == "backup":
                pointer_raw, snapshot_raw = body
                pointer = decode_metadata(pointer_raw.encode("utf-8"), CurrentPointer)
                snapshot = decode_metadata(snapshot_raw.encode("utf-8"), WorkspaceSnapshot)
                if (key != str(pointer.transaction_id) or snapshot.ref != pointer.ref
                        or snapshot.transaction_id != pointer.transaction_id
                        or snapshot.fingerprint != pointer.manifest_fingerprint):
                    raise ValueError("backup identity mismatch")
            elif kind == "recovery":
                recovery = _draft_decode(body)
                if key != str(recovery.recovery_id) or not protected:
                    raise ValueError("recovery identity mismatch")
            else:
                raise ValueError("unknown backup record")
            if (kind, key) in seen:
                raise ValueError("duplicate backup record")
            seen.add((kind, key))
        return rows
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
        raise ValueError("invalid backup vault") from exc


class BackupVault:
    def __init__(self, root, disk):
        self.root, self.disk = root, disk
        self.path = root / "backup-vault.json"

    def _read_file(self, path):
        st = path.lstat()
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1
                or getattr(st, "st_file_attributes", 0) & 0x400):
            raise ValueError("unsafe backup vault")
        with path.open("rb") as stream:
            raw = stream.read(_LIMIT + 1)
        if not 0 < len(raw) <= _LIMIT:
            raise ValueError("backup vault size")
        return _decode(raw)

    def verify(self, allowed_temp=None):
        temps = tuple(self.root.glob("backup-*.tmp"))
        if temps != (() if allowed_temp is None else (allowed_temp,)):
            raise ValueError("unresolved backup vault write")
        return self._read_file(self.path)

    def _checkpoint(self, point):
        """Synthetic fault injection only."""
        pass

    def _write(self, path, rows):
        raw = _encode(rows)
        with path.open("xb") as stream:
            if path.suffix == ".tmp":
                self._checkpoint("backup:empty")
                split = max(1,len(raw)//2)
                if stream.write(raw[:split]) != split:
                    raise OSError("short backup write")
                stream.flush()
                self._checkpoint("backup:partial")
                if stream.write(raw[split:]) != len(raw)-split:
                    raise OSError("short backup write")
            elif stream.write(raw) != len(raw):
                raise OSError("short backup write")
            stream.flush()
            os.fsync(stream.fileno())
        if self._read_file(path) != rows:
            raise ValueError("backup readback mismatch")

    def initialize(self):
        self._write(self.path, [])

    def _publish(self, prior, rows):
        if len(rows) > _MAX_RECORDS:
            raise ValueError("backup record limit")
        temp = self.root / f"backup-{uuid4()}.tmp"
        self._write(temp, rows)
        self._checkpoint("backup:staged")
        if self.verify(temp) != prior or self._read_file(temp) != rows:
            raise ValueError("backup vault changed")
        os.replace(temp, self.path)
        self._checkpoint("backup:published")
        if self.verify() != rows:
            raise ValueError("backup publication mismatch")

    def _snapshot(self, row):
        return decode_metadata(row[3][1].encode("utf-8"), WorkspaceSnapshot)

    def _backup(self, rows, ref):
        matches = [r for r in rows if r[0] == "backup" and self._snapshot(r).ref == ref]
        if len(matches) != 1:
            raise ValueError("unknown or ambiguous backup revision")
        return matches[0]

    def create(self, pointer, *, confirm):
        prior = self.verify()
        evidence = self.disk._previous_evidence(pointer)
        snapshot = evidence[0]
        key = str(pointer.transaction_id)
        body = [encode_metadata(pointer).decode("utf-8"), encode_metadata(snapshot).decode("utf-8")]
        existing = next((r for r in prior if r[:2] == ["backup", key]), None)
        if confirm(pointer, snapshot.fingerprint) is not True:
            raise PermissionError("explicit backup confirmation required")
        if self.verify() != prior or self.disk._previous_evidence(pointer) != evidence:
            raise ValueError("backup evidence changed")
        if existing is not None:
            if existing[3] != body:
                raise ValueError("backup identity conflict")
            return snapshot.ref
        self._publish(prior, prior + [["backup", key, False, body]])
        return snapshot.ref

    def materialize(self, pointers):
        """Copy exact selected revisions in one bounded vault publication.

        Called only under the coordinator's exclusive gate and explicit
        configured-policy confirmation. Existing exact records are reused.
        No eviction, unpin, deletion or mutation of the source snapshots.
        """
        prior = self.verify()
        rows = list(prior)
        observations = []
        copied = []
        seen = set()
        for pointer in pointers:
            if pointer.ref in seen:
                raise ValueError("duplicate backup selection")
            seen.add(pointer.ref)
            evidence = self.disk._previous_evidence(pointer)
            observations.append((pointer, evidence))
            snapshot = evidence[0]
            key = str(pointer.transaction_id)
            body = [encode_metadata(pointer).decode("utf-8"),
                    encode_metadata(snapshot).decode("utf-8")]
            existing = next((r for r in rows if r[:2] == ["backup", key]), None)
            if existing is not None:
                if existing[3] != body:
                    raise ValueError("backup identity conflict")
                continue
            if any(r[0] == "backup" and self._snapshot(r).ref == pointer.ref for r in rows):
                raise ValueError("ambiguous backup revision")
            rows.append(["backup", key, False, body])
            copied.append(pointer.ref.revision)
        if (self.verify() != prior or any(self.disk._previous_evidence(p) != e
                                          for p, e in observations)):
            raise ValueError("backup evidence changed")
        if rows != prior:
            self._publish(prior, rows)
        return tuple(copied)

    def protect(self, pointer, *, confirm):
        return self.set_protection(pointer, protected=True, confirm=confirm)

    def set_protection(self, pointer, *, protected, confirm):
        if type(protected) is not bool:
            raise TypeError("exact manual protection state required")
        prior = self.verify()
        row = self._backup(prior, pointer.ref)
        evidence = self.disk._previous_evidence(pointer)
        if decode_metadata(row[3][0].encode("utf-8"), CurrentPointer) != pointer:
            raise ValueError("backup pointer mismatch")
        if confirm(pointer) is not True or self.verify() != prior:
            raise PermissionError("protection not confirmed")
        if self.disk._previous_evidence(pointer) != evidence:
            raise ValueError("protection evidence changed")
        if row[2] != protected:
            self._publish(prior, [[r[0], r[1], protected, r[3]] if r == row else r for r in prior])
        return pointer.ref

    def _valid_current(self, draft, pointer):
        if not isinstance(draft, WorkspaceDraft) or draft.base_ref != pointer.ref:
            raise ValueError("current committed base required")
        snap = self.disk._previous_evidence(pointer)[0]
        if draft.base_fingerprint != files_fingerprint(snap.files):
            raise ValueError("current base fingerprint mismatch")
        if self.disk._observed_current()[0] != pointer:
            raise ValueError("current pointer changed")

    def capture_recovery(self, draft, pointer, *, confirm):
        self._valid_current(draft, pointer)
        if not draft.dirty:
            raise ValueError("dirty draft required")
        prior = self.verify()
        if confirm(draft.fingerprint) is not True or self.verify() != prior:
            raise PermissionError("recovery capture not confirmed")
        self._valid_current(draft, pointer)
        for row in prior:
            if row[0] == "recovery":
                old = _draft_decode(row[3])
                if old.draft.fingerprint == draft.fingerprint:
                    return old
        rid, now = uuid4(), datetime.now(timezone.utc)
        record = RecoveryDraft(rid, draft, now,
                               _digest([str(rid), draft.fingerprint.digest, now.isoformat()]))
        self._publish(prior, prior + [["recovery", str(rid), True, _draft_row(record)]])
        return record

    def protected_revisions(self, journals):
        from dd_viewer.shared.models.transaction import JournalState as S
        chain = {row.plan.proposed.ref: row.plan.proposed for row in journals
                 if row.state in (S.COMMITTED, S.INDEX_PENDING, S.COMPLETED)}
        protected = set()
        for row in self.verify():
            if not row[2]:
                continue
            if row[0] == "backup":
                pointer = decode_metadata(row[3][0].encode("utf-8"), CurrentPointer)
                if chain.get(pointer.ref) != pointer:
                    raise ValueError("manual protection not on committed lineage")
                ref = pointer.ref
            else:
                draft = _draft_decode(row[3]).draft
                ref = draft.base_ref
                if ref not in chain:
                    raise ValueError("recovery base not on committed lineage")
                snapshot = self.disk._previous_evidence(chain[ref])[0]
                if files_fingerprint(snapshot.files) != draft.base_fingerprint:
                    raise ValueError("recovery base fingerprint mismatch")
            protected.add(ref.revision)
        return protected

    def list_records(self):
        return tuple((r[0], r[1], r[2]) for r in self.verify())

    def preview_restore(self, current, pointer, *, backup_ref=None, recovery_id=None):
        self._valid_current(current, pointer)
        if (backup_ref is None) == (recovery_id is None):
            raise ValueError("one exact restore target required")
        rows = self.verify()
        recoveries = [_draft_decode(r[3]) for r in rows if r[0] == "recovery"]
        if current.dirty and not any(r.draft.fingerprint == current.fingerprint for r in recoveries):
            raise ValueError("protect current dirty draft first")
        if backup_ref is not None:
            snap = self._snapshot(self._backup(rows, backup_ref))
            if snap.ref.workspace_id != current.workspace_id:
                raise ValueError("foreign backup")
            files, digest, stale = snap.files, snap.fingerprint, False
        else:
            recovery = next((r for r in recoveries if r.recovery_id == recovery_id), None)
            if recovery is None or recovery.draft.workspace_id != current.workspace_id:
                raise ValueError("unknown recovery draft")
            files, digest = recovery.draft.files, recovery.fingerprint
            stale = recovery.draft.base_ref != current.base_ref
        result = replace(current, generation=current.generation + 1, files=files)
        return RestorePreview(current.workspace_id, current.base_ref, current.fingerprint,
                              digest, result, stale)
