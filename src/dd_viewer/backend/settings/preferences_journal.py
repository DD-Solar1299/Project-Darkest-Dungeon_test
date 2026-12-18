"""I11 per-owner canonical append-only fixture journal.

The terminal chain binds exact old/new envelope digests, not authentication.
No approval token, user data body or external path is stored in this journal.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
import os
import re
from uuid import UUID

from dd_viewer.shared.models.identity import Fingerprint, require_uuid

MAX_RECORDS = 512
MAX_RECORD_BYTES = 4096
_TRANSITIONS = {"PREPARING": ("PREPARED", "ABORT_INTENT"),
                "PREPARED": ("COMMITTED", "ABORT_INTENT"),
                "ABORT_INTENT": ("ABORTED",)}
_TERMINAL = ("COMMITTED", "ABORTED")


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def encode(row):
    raw = canonical([row, digest(canonical(row))])
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError("preference journal record limit")
    return raw


def decode(raw):
    try:
        row, checksum = json.loads(raw)
        if encode(row) != raw or type(row) is not dict:
            raise ValueError("preference journal damaged")
        return row
    except (TypeError, KeyError, AttributeError, RecursionError) as exc:
        raise ValueError("invalid preference journal") from exc


@dataclass(frozen=True, slots=True)
class PreferenceReceipt:
    owner: str
    operation_id: UUID
    revision: int
    fingerprint: Fingerprint
    state: str


class PreferenceJournal:
    def __init__(self, store, kind, initial):
        self.store, self.kind, self.initial = store, kind, initial

    def _stage_name(self, name):
        pattern = re.escape(self.kind) + r"-journal-[0-9a-f-]{36}-(PREPARING|PREPARED|COMMITTED|ABORT_INTENT|ABORTED)[.]json"
        if not re.fullmatch(pattern, name):
            raise ValueError("invalid unpublished preference journal name")

    def _stages(self):
        pending = tuple(self.store._root.glob(f"{self.kind}-journal-*.json.pending"))
        if len(pending) > 1:
            raise ValueError("multiple unpublished preference journals")
        for path in pending:
            self._stage_name(path.name[:-8])
            if self.store._optional(path.with_name(path.name[:-8])) is not None:
                raise ValueError("published preference journal already exists")
        return pending

    def abandoned(self):
        paths = tuple(self.store._root.glob(f"{self.kind}-journal-*.json.abandoned-*"))
        if len(paths) > MAX_RECORDS:
            raise ValueError("abandoned preference journal capacity")
        for path in paths:
            name, checksum = path.name.rsplit(".abandoned-",1)
            self._stage_name(name)
            if digest(self.store._read(path, allow_empty=True)) != checksum:
                raise ValueError("abandoned preference journal changed")
        return paths

    def scan(self, *, allow_pending=False):
        self.store._guard()
        if self._stages() and not allow_pending:
            raise ValueError("unpublished preference journal recovery required")
        self.abandoned()
        rows = []
        for path in self.store._root.glob(f"{self.kind}-journal-*.json"):
            if len(rows) >= MAX_RECORDS:
                raise ValueError("preference journal count limit")
            raw = self.store._read(path)
            if len(raw) > MAX_RECORD_BYTES:
                raise ValueError("preference journal size")
            row = decode(raw)
            if set(row) != {"schema","owner","sequence","previous","operation",
                            "phase","revision","old","new"}:
                raise ValueError("invalid journal fields")
            op = UUID(row["operation"])
            require_uuid(op, "operation")
            if (str(op) != row["operation"] or type(row["schema"]) is not int
                    or row["schema"] != 1 or row["owner"] != self.kind
                    or type(row["sequence"]) is not int or type(row["revision"]) is not int
                    or not 0 <= row["revision"] < 128
                    or row["phase"] not in (*_TRANSITIONS, *_TERMINAL)
                    or path.name != self.name(row)):
                raise ValueError("invalid journal identity")
            Fingerprint(row["old"])
            Fingerprint(row["new"])
            rows.append((row, digest(raw)))
        rows.sort(key=lambda item: item[0]["sequence"])
        groups, used = [], set()
        previous, revision, current = None, 0, self.initial
        for seq, (row, checksum) in enumerate(rows, 1):
            if row["sequence"] != seq or row["previous"] != previous:
                raise ValueError("preference journal chain changed")
            previous = checksum
            if row["phase"] == "PREPARING":
                if (row["operation"] in used or (groups and groups[-1][-1]["phase"] not in _TERMINAL)
                        or row["revision"] != revision or row["old"] != current):
                    raise ValueError("preference journal lineage changed")
                groups.append([row])
                used.add(row["operation"])
            else:
                if not groups:
                    raise ValueError("journal missing preparation")
                before = groups[-1][-1]
                if (row["phase"] not in _TRANSITIONS.get(before["phase"], ())
                        or any(row[k] != before[k] for k in ("operation","revision","old","new"))):
                    raise ValueError("invalid preference journal transition")
                groups[-1].append(row)
            if row["phase"] == "COMMITTED":
                revision += 1
                current = row["new"]
        return groups, len(rows), previous, revision, current

    def name(self, row):
        return f"{self.kind}-journal-{row['operation']}-{row['phase']}.json"

    def append(self, operation, phase, revision, old, new):
        groups, count, chain, _, _ = self.scan()
        if count >= MAX_RECORDS:
            raise ValueError("preference journal full")
        row = {"schema": 1, "owner": self.kind, "sequence": count + 1,
               "previous": chain, "operation": str(operation), "phase": phase,
               "revision": revision, "old": old, "new": new}
        raw = encode(row)
        target = self.store._root / self.name(row)
        stage = target.with_name(target.name+".pending")
        if self.store._optional(target) is not None:
            raise ValueError("preference journal already published")
        if len(self.abandoned()) >= MAX_RECORDS:
            raise ValueError("abandoned preference journal capacity")
        split = max(1,len(raw)//2)
        with stage.open("xb") as stream:
            if stream.write(raw[:split]) != split:
                raise OSError("short preference journal write")
            stream.flush()
            self.store._journal_checkpoint("journal:partial:"+phase)
            if stream.write(raw[split:]) != len(raw)-split:
                raise OSError("short preference journal write")
            stream.flush()
            os.fsync(stream.fileno())
        if self.store._read(stage) != raw:
            raise ValueError("preference journal stage changed")
        self.store._journal_checkpoint("journal:staged:"+phase)
        if self.store._read(stage) != raw or self.store._optional(target) is not None:
            raise ValueError("preference journal stage changed")
        os.replace(stage,target)
        self.store._journal_checkpoint("journal:published:"+phase)
        if self.store._read(target) != raw or self.scan()[0][-1][-1] != row:
            raise ValueError("preference journal readback mismatch")
        return row

    def reserve(self):
        if self.scan()[1] + 4 > MAX_RECORDS:
            raise ValueError("insufficient terminal journal capacity")
