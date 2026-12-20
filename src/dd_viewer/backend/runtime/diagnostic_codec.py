"""I12 bounded canonical diagnostic projection; no raw results or secrets."""
from dataclasses import fields
from datetime import datetime, timezone
from hashlib import sha256
import json
from types import UnionType
from typing import get_args, get_origin
from uuid import UUID

from dd_viewer.backend.runtime.diagnostic_storage import SessionDiagnosticStorage
from dd_viewer.backend.services.common.diagnostics import SAFE_KEYS
from dd_viewer.shared.models.diagnostics import DiagnosticLog, DiagnosticIssue, TaskSummary
from dd_viewer.shared.models.identity import RevisionContext, require_uuid
from dd_viewer.shared.contracts.task import TaskRef, TaskState
from dd_viewer.shared.contracts.read_session import ReadOperation
from dd_viewer.shared.errors import Severity, ErrorCode, ErrorCategory

MAX_BYTES = 8 * 1024 * 1024
MAX_LOGS = 1000
MAX_ISSUES = 1000
MAX_TASKS = 100
MAX_SEEN = 4096
_TYPES = (DiagnosticLog, DiagnosticIssue, TaskSummary, TaskRef, RevisionContext)
_ENUMS = (Severity, ErrorCode, ErrorCategory, TaskState, ReadOperation)
_KEYS = SAFE_KEYS | {"diagnostics.redacted", "diagnostics.resolved"} | {
    "task." + state.value.lower() for state in TaskState
}


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def _uuid(value, encode):
    if encode:
        require_uuid(value, "diagnostic identity")
        return str(value)
    if type(value) is not str:
        raise ValueError("invalid diagnostic identity")
    uid = UUID(value)
    require_uuid(uid, "diagnostic identity")
    if str(uid) != value:
        raise ValueError("noncanonical diagnostic identity")
    return uid


def _stamp(value):
    if type(value) is not str or len(value) > 64:
        raise ValueError("invalid diagnostic timestamp")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() != timezone.utc.utcoffset(None) or parsed.isoformat() != value:
        raise ValueError("canonical UTC timestamp required")


def _validate(value):
    if type(value) is DiagnosticLog:
        _stamp(value.timestamp)
        if value.message_key not in _KEYS:
            raise ValueError("unapproved diagnostic key")
        if (value.code is None) != (value.category is None):
            raise ValueError("incomplete error classification")
    elif type(value) is DiagnosticIssue:
        for stamp in (value.first_at, value.last_at, value.resolved_at):
            if stamp is not None:
                _stamp(stamp)
        if (value.message_key not in SAFE_KEYS | {"diagnostics.redacted"}
                or value.occurrences < 1 or value.first_at > value.last_at
                or (value.resolved_at is not None and value.resolved_at < value.last_at)):
            raise ValueError("invalid issue projection")
    elif type(value) is TaskSummary:
        _stamp(value.updated_at)
        if value.progress is not None and not 0 <= value.progress <= 1:
            raise ValueError("invalid task progress")


def _transform(value, typ, encode):
    if get_origin(typ) is UnionType:
        args = get_args(typ)
        if value is None and type(None) in args:
            return None
        allowed = tuple(t for t in args if t is not type(None))
        if len(allowed) != 1:
            raise ValueError("unsupported diagnostic type")
        return _transform(value, allowed[0], encode)
    if typ is UUID:
        return _uuid(value, encode)
    if typ in _ENUMS:
        if encode:
            if type(value) is not typ:
                raise ValueError("typed diagnostic enum required")
            return value.value
        if type(value) is not str:
            raise ValueError("invalid diagnostic enum")
        return typ(value)
    if typ is str:
        if type(value) is not str or len(value) > 128:
            raise ValueError("invalid diagnostic string")
        return value
    if typ is int:
        if type(value) is not int or not 0 <= value < 2**63:
            raise ValueError("invalid diagnostic counter")
        return value
    if typ is float:
        if type(value) not in (float, int) or not 0 <= value <= 1:
            raise ValueError("invalid diagnostic progress")
        return value
    if typ in _TYPES:
        fs = fields(typ)
        if encode:
            if type(value) is not typ:
                raise ValueError("exact diagnostic model required")
            _validate(value)
            return [_transform(getattr(value, f.name), f.type, True) for f in fs]
        if type(value) is not list or len(value) != len(fs):
            raise ValueError("invalid diagnostic fields")
        obj = typ(*[_transform(v, f.type, False) for v, f in zip(value, fs)])
        _validate(obj)
        return obj
    raise ValueError("unsupported diagnostic field")


def _issue_key(issue, target):
    if (target not in (issue.source_id, issue.last_operation_id)
            or target is None or (issue.message_key == "diagnostics.redacted"
                                  and target != issue.last_operation_id)):
        raise ValueError("invalid issue identity target")
    return (issue.operation, issue.code, issue.category, issue.message_key,
            target, issue.source_revision)


def _rows(value, maximum):
    if type(value) is not list or len(value) > maximum:
        raise ValueError("diagnostic collection limit")
    return value


def encode_diagnostics(storage, revision, seen, *, log_limit=None):
    if type(revision) is not int or not 0 <= revision < 2**63:
        raise ValueError("invalid diagnostic revision")
    if (type(storage.issue_overflow) is not bool or type(storage.log_truncated) is not bool
            or len(storage.logs) > MAX_LOGS or len(storage.issues) > MAX_ISSUES
            or len(storage.tasks) > MAX_TASKS or type(seen) is not tuple or len(seen) > MAX_SEEN
            or len(set(seen)) != len(seen)):
        raise ValueError("diagnostic capacity or flags")
    if len({r.log_id for r in storage.logs}) != len(storage.logs):
        raise ValueError("duplicate diagnostic log identity")
    issues = []
    for key, issue in storage.issues.items():
        if type(key) is not tuple or len(key) != 6 or key != _issue_key(issue, key[4]):
            raise ValueError("diagnostic issue key mismatch")
        issues.append([_uuid(key[4], True), _transform(issue, DiagnosticIssue, True)])
    if len({v.issue_id for v in storage.issues.values()}) != len(issues):
        raise ValueError("duplicate diagnostic issue identity")
    tasks = []
    for key, task in storage.tasks.items():
        if key != task.task.operation_id or key not in seen:
            raise ValueError("diagnostic task identity mismatch")
        tasks.append(_transform(task, TaskSummary, True))
    payload = [1, revision, [_transform(row, DiagnosticLog, True) for row in storage.logs],
               issues, tasks, storage.issue_overflow, storage.log_truncated,
               [_uuid(x, True) for x in seen]]
    if log_limit is not None:
        if type(log_limit) is not int or not 1 <= log_limit <= MAX_LOGS or len(storage.logs) > log_limit:
            raise ValueError("invalid persistent log limit")
        payload = [2, log_limit, payload]
    raw = canonical([payload, digest(canonical(payload))])
    if len(raw) > MAX_BYTES:
        raise ValueError("diagnostic envelope limit")
    return raw


def decode_diagnostics(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("diagnostic envelope size")
    try:
        payload, checksum = json.loads(raw)
        log_limit = None
        if type(payload) is list and len(payload) == 3 and type(payload[0]) is int and payload[0] == 2:
            _, log_limit, payload = payload
            if type(log_limit) is not int or not 1 <= log_limit <= MAX_LOGS:
                raise ValueError("invalid persistent log limit")
        schema, rev, logs, issues, tasks, overflow, truncated, seen = payload
        if type(schema) is not int or schema != 1:
            raise ValueError("unsupported diagnostic schema")
        storage = SessionDiagnosticStorage()
        storage.logs = [_transform(v, DiagnosticLog, False) for v in _rows(logs, MAX_LOGS)]
        for target, row in _rows(issues, MAX_ISSUES):
            issue = _transform(row, DiagnosticIssue, False)
            key = _issue_key(issue, _uuid(target, False))
            if key in storage.issues:
                raise ValueError("duplicate diagnostic issue key")
            storage.issues[key] = issue
        for row in _rows(tasks, MAX_TASKS):
            task = _transform(row, TaskSummary, False)
            if task.task.operation_id in storage.tasks:
                raise ValueError("duplicate diagnostic task key")
            storage.tasks[task.task.operation_id] = task
        storage.issue_overflow, storage.log_truncated = overflow, truncated
        ids = tuple(_uuid(v, False) for v in _rows(seen, MAX_SEEN))
        if encode_diagnostics(storage, rev, ids, log_limit=log_limit) != raw:
            raise ValueError("damaged or noncanonical diagnostic envelope")
        return storage, rev, ids
    except (TypeError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise ValueError("invalid diagnostic envelope") from exc


def diagnostic_format(raw):
    """Validated envelope schema and persisted count policy."""
    decode_diagnostics(raw)
    payload = json.loads(raw)[0]
    return (2,payload[1]) if payload[0] == 2 else (1,None)
