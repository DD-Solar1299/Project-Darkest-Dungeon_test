"""I12 isolated metadata-only attempt/receipt journal; no raw log backups."""
from dataclasses import dataclass
import json
from uuid import UUID, uuid4

from dd_viewer.backend.runtime.diagnostic_codec import canonical, digest
from dd_viewer.shared.models.identity import Fingerprint, require_uuid

MAX_RECORDS = 2048
MAX_RECORD_BYTES = 4096
_PHASES = ("PREPARING", "COMMITTED", "GAP")
_KINDS = ("TASK", "LIFECYCLE", "DELETE_LOGS", "MIGRATION", "RETENTION", "BACKUP")


@dataclass(frozen=True, slots=True)
class DiagnosticReceipt:
    attempt_id: UUID
    kind: str
    outcome: str
    revision: int
    fingerprint: Fingerprint
    event_identity: tuple | None
    recovery_fingerprint: Fingerprint | None = None
    backup_fingerprint: Fingerprint | None = None


def encode(row):
    raw = canonical([row, digest(canonical(row))])
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError("diagnostic journal record limit")
    return raw


class DiagnosticJournal:
    def __init__(self, store, initial):
        self.s, self.initial = store, initial

    def scan(self):
        self.s._guard(allow_hot=True)
        rows = []
        for path in self.s._root.glob("diagnostic-attempt-*.json"):
            if len(rows) >= MAX_RECORDS:
                raise ValueError("diagnostic journal capacity")
            raw = self.s._artifact(path, MAX_RECORD_BYTES)
            row, _ = json.loads(raw)
            if (type(row) is not dict or set(row) != {"schema","sequence","previous","attempt",
                    "phase","kind","event","revision","old","new","recovery"} or encode(row) != raw
                    or type(row["schema"]) is not int or row["schema"] != 1
                    or type(row["sequence"]) is not int or type(row["revision"]) is not int
                    or not 0 <= row["revision"] < 2**63
                    or row["phase"] not in _PHASES or row["kind"] not in _KINDS
                    or path.name != self.name(row)):
                raise ValueError("invalid diagnostic journal record")
            uid = UUID(row["attempt"])
            require_uuid(uid,"attempt")
            if str(uid) != row["attempt"]:
                raise ValueError("invalid diagnostic attempt identity")
            Fingerprint(row["old"])
            Fingerprint(row["new"])
            if row["recovery"] is not None:
                if row["phase"] == "PREPARING":
                    raise ValueError("intent cannot have recovery evidence")
                Fingerprint(row["recovery"])
            event = row["event"]
            if row["kind"] == "TASK":
                if (type(event) is not list or len(event) != 3
                        or str(UUID(event[0])) != event[0]
                        or any(type(v) is not int or not 0 <= v < 2**63 for v in event[1:])):
                    raise ValueError("invalid task journal identity")
                require_uuid(UUID(event[0]),"operation")
            elif event is not None:
                raise ValueError("unexpected task journal identity")
            rows.append((row,digest(raw)))
        rows.sort(key=lambda pair:pair[0]["sequence"])
        previous, rev, current, pending = None, 0, self.initial, None
        used, receipts, accepted = set(), [], set()
        for seq,(row,checksum) in enumerate(rows,1):
            if row["sequence"] != seq or row["previous"] != previous:
                raise ValueError("diagnostic journal chain mismatch")
            previous = checksum
            if row["phase"] == "PREPARING":
                if (pending is not None or row["attempt"] in used
                        or row["revision"] != rev or row["old"] != current):
                    raise ValueError("diagnostic journal lineage mismatch")
                pending = row
                used.add(row["attempt"])
                continue
            if pending is None or any(row[k] != pending[k] for k in
                    ("attempt","kind","event","revision","old","new")):
                raise ValueError("diagnostic receipt missing exact intent")
            if row["phase"] == "COMMITTED":
                if row["new"] == row["old"]:
                    raise ValueError("commit requires new snapshot")
                if row["event"] is not None:
                    key = tuple(row["event"])
                    if key in accepted:
                        raise ValueError("duplicate accepted task event")
                    accepted.add(key)
                if row["kind"] != "BACKUP":
                    rev += 1
                    current = row["new"]
            receipts.append(DiagnosticReceipt(UUID(row["attempt"]),row["kind"],row["phase"],
                rev,Fingerprint(current),tuple(row["event"]) if row["event"] is not None else None,
                Fingerprint(row["recovery"]) if row["recovery"] is not None else None,
                Fingerprint(row["new"]) if row["kind"]=="BACKUP" and row["phase"]=="COMMITTED" else None))
            pending = None
        return pending, tuple(receipts), rev, current, previous, len(rows)

    @staticmethod
    def name(row):
        return f"diagnostic-attempt-{row['attempt']}-{row['phase']}.json"

    def _append(self,row):
        raw = encode(row)
        path = self.s._root / self.name(row)
        self.s._write_artifact(path,raw)
        if self.s._artifact(path,MAX_RECORD_BYTES) != raw:
            raise ValueError("diagnostic journal readback mismatch")

    def begin(self,kind,event,rev,old,new):
        pending,_,current_rev,current,tip,count = self.scan()
        if pending is not None or (rev,old) != (current_rev,current) or count+2 > MAX_RECORDS:
            raise ValueError("diagnostic journal unavailable or full")
        row = {"schema":1,"sequence":count+1,"previous":tip,"attempt":str(uuid4()),
               "phase":"PREPARING","kind":kind,"event":event,"revision":rev,"old":old,"new":new,"recovery":None}
        self._append(row)
        if self.scan()[0] != row:
            raise ValueError("diagnostic intent readback mismatch")
        return row

    def finish(self,intent,phase,*,recovery=None):
        pending,_,_,_,tip,count = self.scan()
        if pending != intent or phase not in ("COMMITTED","GAP") or count >= MAX_RECORDS:
            raise ValueError("invalid diagnostic terminal receipt")
        row = dict(intent,phase=phase,sequence=count+1,previous=tip,recovery=recovery)
        self._append(row)
        pending,receipts,*_ = self.scan()
        if pending is not None or receipts[-1].attempt_id != UUID(intent["attempt"]):
            raise ValueError("diagnostic terminal readback mismatch")
        return receipts[-1]
