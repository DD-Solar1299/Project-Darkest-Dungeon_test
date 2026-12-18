"""I11 per-owner canonical append-only fixture journal.

The terminal chain binds exact old/new envelope digests, not authentication.
No approval token, user data body or external path is stored in this journal.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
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

    def scan(self):
        self.store._guard()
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
        self.store._write(self.store._root / self.name(row), raw)
        if self.scan()[0][-1][-1] != row:
            raise ValueError("preference journal readback mismatch")
        return row

    def reserve(self):
        if self.scan()[1] + 4 > MAX_RECORDS:
            raise ValueError("insufficient terminal journal capacity")
