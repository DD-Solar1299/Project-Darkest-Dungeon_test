"""Bounded review-only diagnostic backup without any log rows.

This is not a restorable DB or a physical erase guarantee. The independent
backup chain binds retained projections to committed snapshot receipts.
No automatic deletion or restoration.
"""
from dataclasses import dataclass
import json

from dd_viewer.backend.runtime.diagnostic_codec import (
    canonical, digest, decode_diagnostics, encode_diagnostics, MAX_BYTES,
)
from dd_viewer.shared.models.identity import Fingerprint

MAX_BACKUPS = 20
MAX_BACKUP_BYTES = 2 * MAX_BYTES + 4096


@dataclass(frozen=True, slots=True)
class DiagnosticBackup:
    sequence: int
    revision: int
    source_fingerprint: Fingerprint
    fingerprint: Fingerprint
    issue_count: int
    task_count: int
    seen_count: int


class DiagnosticBackupStore:
    def __init__(self,store):
        self.s = store

    def scan(self,*,allow_pending=False):
        rows = []
        for path in self.s._root.glob("diagnostic-backup-*.json"):
            if len(rows) >= MAX_BACKUPS:
                raise ValueError("diagnostic backup capacity")
            raw = self.s._artifact(path,MAX_BACKUP_BYTES)
            row,checksum = json.loads(raw)
            if (type(row) is not dict or set(row) != {"schema","sequence","previous","revision","source","projection"}
                    or type(row["schema"]) is not int or row["schema"] != 1
                    or type(row["sequence"]) is not int or not 1 <= row["sequence"] <= MAX_BACKUPS
                    or type(row["revision"]) is not int or row["revision"] < 0
                    or canonical([row,digest(canonical(row))]) != raw
                    or path.name != f"diagnostic-backup-{row['sequence']:04d}-{digest(raw)}.json"):
                raise ValueError("invalid diagnostic backup")
            Fingerprint(row["source"])
            projection = row["projection"].encode("ascii")
            state,rev,seen = decode_diagnostics(projection)
            if state.logs or rev != row["revision"]:
                raise ValueError("backup must exclude log rows")
            rows.append((row,digest(raw),state,seen))
        rows.sort(key=lambda v:v[0]["sequence"])
        previous = None
        pending,receipts,_,_,_,_ = self.s._journal().scan()
        lineage = {0:self.s._journal().initial}
        lineage.update({r.revision:r.fingerprint.digest for r in receipts if r.outcome=="COMMITTED"})
        result = []
        for seq,(row,checksum,state,seen) in enumerate(rows,1):
            if (row["sequence"] != seq or row["previous"] != previous
                    or lineage.get(row["revision"]) != row["source"]):
                raise ValueError("diagnostic backup lineage changed")
            previous = checksum
            result.append(DiagnosticBackup(seq,row["revision"],Fingerprint(row["source"]),
                Fingerprint(checksum),len(state.issues),len(state.tasks),len(seen)))
        # Committed BACKUP receipts anchor the exact ordered backup chain.
        # A valid shorter prefix is not a complete backup inventory.
        expected = tuple(r.backup_fingerprint for r in receipts if r.backup_fingerprint is not None)
        actual = tuple(item.fingerprint for item in result)
        if actual != expected:
            if not (allow_pending and pending is not None and pending["kind"]=="BACKUP"
                    and actual == (*expected,Fingerprint(pending["new"]))):
                raise ValueError("diagnostic backup receipt chain mismatch")
        return tuple(result)

    def prepare(self,observed):
        state,rev,seen,raw = observed
        prior = self.scan()
        if len(prior) >= MAX_BACKUPS:
            raise ValueError("diagnostic backup capacity")
        # Decode a separate copy; never change current or preserve deleted logs.
        copy,_,_ = decode_diagnostics(raw)
        copy.logs.clear()
        projection = encode_diagnostics(copy,rev,seen)
        row = {"schema":1,"sequence":len(prior)+1,
               "previous":prior[-1].fingerprint.digest if prior else None,
               "revision":rev,"source":digest(raw),"projection":projection.decode("ascii")}
        data = canonical([row,digest(canonical(row))])
        if len(data) > MAX_BACKUP_BYTES:
            raise ValueError("diagnostic backup size")
        preview = DiagnosticBackup(row["sequence"],rev,Fingerprint(row["source"]),
            Fingerprint(digest(data)),len(copy.issues),len(copy.tasks),len(seen))
        return preview,data

    def create(self,observed,*,confirm):
        preview,raw = self.prepare(observed)
        if confirm(preview) is not True:
            raise PermissionError("explicit diagnostic backup confirmation required")
        fresh = self.s._read()
        self.s._audit(fresh)
        if self.prepare(fresh) != (preview,raw):
            raise ValueError("diagnostic backup evidence changed")
        path = self.s._root / f"diagnostic-backup-{preview.sequence:04d}-{preview.fingerprint.digest}.json"
        journal = self.s._journal()
        intent = journal.begin("BACKUP",None,preview.revision,
                               preview.source_fingerprint.digest,preview.fingerprint.digest)
        self.s._checkpoint("backup:after_intent")
        self.s._write_artifact(path,raw)
        if self.s._artifact(path,MAX_BACKUP_BYTES) != raw or self.scan(allow_pending=True)[-1] != preview:
            raise ValueError("diagnostic backup readback mismatch")
        journal.finish(intent,"COMMITTED")
        self.s._audit(self.s._read())
        return preview
