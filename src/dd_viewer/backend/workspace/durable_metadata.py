"""I08 bounded canonical metadata codec and restart inspection candidate.

Pure bytes only: no filesystem adapter, authority, journal publication or recovery
mutation. Hashes detect corruption, not authenticity. A01/A14 gates remain closed.
Schema 1 is an isolated V1 candidate, not a deployed migration contract.
"""
import base64
import json
from hashlib import sha256
from uuid import UUID

from dd_viewer.shared.models.identity import (
    SourceRef, SourceType, SourceStatus, RecordRef, Fingerprint,
    require_uuid, require_revision, require_text,
)
from dd_viewer.shared.models.file_ref import FileRef, FileType, ReadStatus
from dd_viewer.shared.models.workspace import (
    WorkspaceRef, WorkspaceOrigin, WorkspaceFile, WorkspaceSnapshot,
)
from dd_viewer.shared.models.transaction import (
    CurrentPointer, CommitPlan, JournalEntry, JournalState, CommitReceipt,
)

SCHEMA = 1
MAX_FILES = 1000
MAX_CONTENT = 64 * 1024 * 1024
MAX_ENVELOPE = 96 * 1024 * 1024
_CONFIRMED = (JournalState.COMMITTED, JournalState.INDEX_PENDING, JournalState.COMPLETED)
_PRECOMMIT = (JournalState.PREPARING, JournalState.PREPARED, JournalState.PROMOTED,
              JournalState.ABORTED)


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                      sort_keys=True, allow_nan=False).encode("utf-8")


def _uuid(value):
    result = UUID(value)
    require_uuid(result, "metadata identity")
    return result


def _ref(value):
    if not isinstance(value, WorkspaceRef):
        raise TypeError("typed workspace ref required")
    return [str(value.workspace_id), value.revision]


def _read_ref(value):
    uid, revision = value
    return WorkspaceRef(_uuid(uid), revision)


def _origin(value):
    if value is None:
        return None
    s, f, r = value.source_ref, value.file_ref, value.record_ref
    return [[str(s.source_id), s.source_type.value, str(s.root_ref),
             s.source_revision, s.status.value, s.mod_id],
            [f.path, f.file_type.value, f.source.value, f.exists,
             str(f.source_id), f.read_status.value, f.fingerprint.digest],
            None if r is None else [r.entity_type, str(r.record_id), r.data_id,
             r.source.value, str(r.source_id), r.source_mod_id, r.record_revision]]


def _read_origin(value):
    if value is None:
        return None
    s, f, r = value
    sid, kind, root, revision, status, mod = s
    source = SourceRef(_uuid(sid), SourceType(kind), _uuid(root), revision,
                       SourceStatus(status), mod)
    path, file_type, kind, exists, sid, status, digest = f
    file = FileRef(path, file_type=FileType(file_type), source=SourceType(kind),
                   exists=exists, source_id=_uuid(sid), read_status=ReadStatus(status),
                   fingerprint=Fingerprint(digest))
    record = None
    if r is not None:
        entity, rid, data, kind, sid, mod, revision = r
        record = RecordRef(entity, _uuid(rid), data, SourceType(kind),
                           _uuid(sid), mod, revision)
    return WorkspaceOrigin(source, file, record)


def _snapshot(value):
    if not isinstance(value, WorkspaceSnapshot):
        raise TypeError("typed snapshot required")
    if len(value.files) > MAX_FILES or sum(len(f.content) for f in value.files) > MAX_CONTENT:
        raise ValueError("snapshot exceeds candidate bounds")
    return [_ref(value.ref), value.parent_revision, str(value.transaction_id),
            [[str(f.file_id), f.path, base64.b64encode(f.content).decode("ascii"),
              _origin(f.origin), f.fingerprint.digest] for f in value.files],
            value.fingerprint.digest]


def _read_snapshot(value):
    ref, parent, tx, rows, digest = value
    if not isinstance(rows, list) or len(rows) > MAX_FILES:
        raise ValueError("snapshot file limit")
    files = []
    total = 0
    for fid, path, encoded, origin, file_digest in rows:
        if not isinstance(encoded, str) or len(encoded) > 4 * ((MAX_CONTENT + 2) // 3):
            raise ValueError("encoded file limit")
        content = base64.b64decode(encoded, validate=True)
        total += len(content)
        if total > MAX_CONTENT:
            raise ValueError("snapshot byte limit")
        file = WorkspaceFile(_uuid(fid), path, content, _read_origin(origin))
        if file.fingerprint != Fingerprint(file_digest):
            raise ValueError("file digest mismatch")
        files.append(file)
    snap = WorkspaceSnapshot(_read_ref(ref), parent, _uuid(tx), tuple(files))
    if snap.fingerprint != Fingerprint(digest):
        raise ValueError("snapshot digest mismatch")
    return snap


def _pointer(value):
    if not isinstance(value, CurrentPointer):
        raise TypeError("typed pointer required")
    require_uuid(value.transaction_id, "transaction")
    if not isinstance(value.manifest_fingerprint, Fingerprint):
        raise TypeError("typed manifest fingerprint required")
    return [_ref(value.ref), str(value.transaction_id), value.manifest_fingerprint.digest]


def _read_pointer(value):
    ref, tx, digest = value
    return CurrentPointer(_read_ref(ref), _uuid(tx), Fingerprint(digest))


def _plan(value):
    if not isinstance(value, CommitPlan):
        raise TypeError("typed plan required")
    for uid in (value.operation_id, value.transaction_id, value.workspace_id):
        require_uuid(uid, "plan identity")
    require_revision(value.generation, "generation")
    require_revision(value.index_revision, "index revision")
    require_text(value.ruleset_version, "ruleset")
    if not isinstance(value.draft_fingerprint, Fingerprint):
        raise TypeError("typed draft fingerprint required")
    proposed = _pointer(value.proposed)
    old = None if value.previous is None else _pointer(value.previous)
    if (value.proposed.ref.workspace_id != value.workspace_id
            or value.proposed.transaction_id != value.transaction_id
            or (value.previous is None and value.proposed.ref.revision != 0)
            or (value.previous is not None and (
                value.previous.ref.workspace_id != value.workspace_id
                or value.previous.ref.revision + 1 != value.proposed.ref.revision
                or value.previous.transaction_id == value.transaction_id))):
        raise ValueError("plan lineage mismatch")
    return [str(value.operation_id), str(value.transaction_id), str(value.workspace_id),
            old, value.generation, value.draft_fingerprint.digest, proposed,
            value.index_revision, value.ruleset_version]


def _read_plan(value):
    op, tx, uid, old, gen, digest, proposed, rev, rules = value
    return CommitPlan(_uuid(op), _uuid(tx), _uuid(uid),
                      None if old is None else _read_pointer(old),
                      gen, Fingerprint(digest), _read_pointer(proposed), rev, rules)


def _journal(value):
    if not isinstance(value, JournalEntry) or not isinstance(value.state, JournalState):
        raise TypeError("typed journal required")
    if value.validation_report_id is not None:
        require_uuid(value.validation_report_id, "validation report")
    elif value.state not in (JournalState.PREPARING, JournalState.ABORTED):
        raise ValueError("missing validation report")
    if value.reason is not None:
        require_text(value.reason, "journal reason")
    return [_plan(value.plan), value.state.value,
            str(value.validation_report_id) if value.validation_report_id else None,
            value.reason]


def _read_journal(value):
    plan, state, report, reason = value
    return JournalEntry(_read_plan(plan), JournalState(state),
                        None if report is None else _uuid(report), reason)


def _receipt(value):
    if not isinstance(value, CommitReceipt) or value.state not in (
            *_CONFIRMED, JournalState.ABORTED, JournalState.RECOVERY_REQUIRED):
        raise ValueError("terminal receipt required")
    if not isinstance(value.state, JournalState):
        raise TypeError("typed receipt state required")
    if ((value.state in _CONFIRMED and value.committed != value.plan.proposed)
            or (value.state not in _CONFIRMED and value.committed is not None)):
        raise ValueError("receipt pointer mismatch")
    if value.reason is not None:
        require_text(value.reason, "receipt reason")
    return [_plan(value.plan), value.state.value,
            None if value.committed is None else _pointer(value.committed), value.reason]


def _read_receipt(value):
    plan, state, pointer, reason = value
    return CommitReceipt(_read_plan(plan), JournalState(state),
                         None if pointer is None else _read_pointer(pointer), reason)


_CODECS = {
    WorkspaceSnapshot: ("snapshot", _snapshot, _read_snapshot),
    CurrentPointer: ("pointer", _pointer, _read_pointer),
    JournalEntry: ("journal", _journal, _read_journal),
    CommitReceipt: ("receipt", _receipt, _read_receipt),
}


def encode_metadata(value):
    """Encode only explicit I08 models; no sessions, grants or arbitrary objects."""
    kind, encode, _ = _CODECS[type(value)]
    payload = [SCHEMA, kind, encode(value)]
    result = _json([payload, sha256(_json(payload)).hexdigest()])
    if len(result) > MAX_ENVELOPE:
        raise ValueError("metadata envelope limit")
    return result


def decode_metadata(raw, expected_type):
    """Reject malformed, unknown-schema, noncanonical or corrupt bytes; never empty."""
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_ENVELOPE:
        raise ValueError("invalid metadata envelope size")
    try:
        kind, _, decode = _CODECS[expected_type]
        payload, digest = json.loads(raw)
        schema, actual_kind, body = payload
        if type(schema) is not int or schema != SCHEMA or actual_kind != kind:
            raise ValueError("unsupported metadata schema or kind")
        if sha256(_json(payload)).hexdigest() != digest:
            raise ValueError("metadata digest mismatch")
        result = decode(body)
        if encode_metadata(result) != raw:
            raise ValueError("noncanonical metadata")
        return result
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
        raise ValueError("invalid or unsupported I08 metadata") from exc


def inspect_restart(journal, pointer, snapshot, *, previous_journal=None):
    """Classify independently observed records, not execute recovery.

    None pointer/snapshot means *confirmed absent*, never a failed read. A caller
    with unknown observation must stop before invoking this pure classifier.
    Prior pointer requires its independently confirmed journal and exact snapshot.
    No automatic pointer repair, receipt publication, approval or replay.
    """
    _journal(journal)
    if pointer is not None:
        _pointer(pointer)
    if snapshot is not None:
        _snapshot(snapshot)
    plan = journal.plan
    if pointer is None:
        if snapshot is None and plan.previous is None and journal.state in _PRECOMMIT:
            return JournalState.ABORTED
        return JournalState.RECOVERY_REQUIRED
    if (snapshot is None or snapshot.ref != pointer.ref
            or snapshot.transaction_id != pointer.transaction_id
            or snapshot.fingerprint != pointer.manifest_fingerprint):
        return JournalState.RECOVERY_REQUIRED
    if pointer == plan.previous and journal.state in _PRECOMMIT:
        if previous_journal is not None:
            _journal(previous_journal)
            if (previous_journal.plan.proposed == pointer
                    and previous_journal.state in _CONFIRMED):
                return JournalState.ABORTED
    if pointer == plan.proposed and journal.state in _CONFIRMED:
        return (JournalState.COMPLETED if journal.state is JournalState.COMPLETED
                else JournalState.INDEX_PENDING)
    return JournalState.RECOVERY_REQUIRED
