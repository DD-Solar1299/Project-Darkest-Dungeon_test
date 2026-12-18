"""Bounded append-only fixture publication journal.

Terminal records are durable receipt evidence; the registry is derived from
the verified chain, not independently rewritten. Hashes detect corruption,
not malicious rewriting/rollback. No grants, tokens, absolute paths or OS lock.
"""
import json
import os
import re
from hashlib import sha256
from uuid import UUID

from dd_viewer.shared.models.export_replacement import OutputFileStamp, _files, _manifest
from dd_viewer.shared.models.identity import Fingerprint

_LIMIT = 1024 * 1024
_MAX_RECORDS = 256
_TERMINAL = {"CONFIRMED", "ABORTED"}
_PHASES = {
    "PREPARING": {"BACKUP_VERIFIED", "PREPARED", "ABORTED"},
    "BACKUP_VERIFIED": {"PREPARED", "ABORTED"},
    "PREPARED": {"OLD_RETAINED", "CONFIRMED", "ABORTED", "RESTORE_INTENT"},
    "OLD_RETAINED": {"CONFIRMED", "RESTORE_INTENT"},
    "RESTORE_INTENT": {"ABORTED"},
}


def _json(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def _uuid(value):
    uid = UUID(value)
    if str(uid) != value:
        raise ValueError("noncanonical journal identity")
    return uid


def stamps(rows):
    if not isinstance(rows, list) or len(rows) > 1000:
        raise ValueError("journal inventory limit")
    result = _files(tuple(OutputFileStamp(path, Fingerprint(digest), size)
                          for path, digest, size in rows))
    if (_manifest(result) != rows or any(r.byte_count is None for r in result)
            or sum(r.byte_count for r in result) > 64 * 1024 * 1024):
        raise ValueError("noncanonical journal inventory")
    return result


def encode(payload):
    raw = _json([payload, sha256(_json(payload)).hexdigest()]) + b"\n"
    if len(raw) > _LIMIT:
        raise ValueError("journal record limit")
    return raw


def decode(raw):
    if not 0 < len(raw) <= _LIMIT:
        raise ValueError("journal record size")
    try:
        payload, _ = json.loads(raw)
        if encode(payload) != raw:
            raise ValueError("journal digest or encoding mismatch")
        return payload
    except (TypeError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise ValueError("invalid journal record") from exc


class ExportJournal:
    def __init__(self, staging):
        self.s = staging

    def _stage_name(self,name):
        match = re.fullmatch(r"publication-([0-9a-f-]{36})-([A-Z_]+)[.]json",name)
        if match is None or match[2] not in set(_PHASES) | _TERMINAL:
            raise ValueError("invalid unpublished export journal name")
        _uuid(match[1])

    def _read_evidence(self,path):
        before = self.s._regular(path)
        if not 0 <= before.st_size <= _LIMIT:
            raise ValueError("export journal evidence size")
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            if (opened.st_dev,opened.st_ino,opened.st_size) != (before.st_dev,before.st_ino,before.st_size):
                raise ValueError("export journal evidence changed")
            raw = stream.read(_LIMIT+1)
        after = self.s._regular(path)
        if (len(raw) != before.st_size or
                (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) !=
                (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)):
            raise ValueError("export journal evidence changed")
        return raw

    def _stages(self):
        pending = tuple(self.s._root.glob("publication-*.json.pending"))
        if len(pending) > 1:
            raise ValueError("multiple unpublished export journals")
        for path in pending:
            self._stage_name(path.name[:-8])
            self.s._absent(path.with_name(path.name[:-8]))
        return pending

    def abandoned(self):
        paths = tuple(self.s._root.glob("publication-*.json.abandoned-*"))
        if len(paths) > _MAX_RECORDS:
            raise ValueError("abandoned export journal capacity")
        for path in paths:
            name,checksum = path.name.rsplit(".abandoned-",1)
            self._stage_name(name)
            if sha256(self._read_evidence(path)).hexdigest() != checksum:
                raise ValueError("abandoned export journal changed")
        return paths

    def recovery_evidence(self):
        stages = self._stages()
        if len(stages) != 1:
            raise ValueError("no unique unpublished export journal")
        _,count,chain = self.scan(allow_pending=True)
        stage = stages[0]
        raw = self._read_evidence(stage)
        return (stage.name,len(raw),Fingerprint(sha256(raw).hexdigest()),count,chain)

    def preserve_stage(self,preview,*,confirm):
        if self.recovery_evidence() != preview or confirm(preview) is not True:
            raise PermissionError("exact export journal confirmation required")
        if self.recovery_evidence() != preview:
            raise ValueError("export journal evidence changed")
        if len(self.abandoned()) >= _MAX_RECORDS:
            raise ValueError("abandoned export journal capacity")
        stage = self.s._root / preview[0]
        dest = stage.with_name(stage.name[:-8]+".abandoned-"+preview[2].digest)
        self.s._absent(dest)
        os.replace(stage,dest)
        if sha256(self._read_evidence(dest)).hexdigest() != preview[2].digest:
            raise ValueError("abandoned export journal changed")
        self.scan()
        return preview

    def scan(self, *, allow_pending=False):
        self.s._guard()
        if self._stages() and not allow_pending:
            raise ValueError("unpublished export journal recovery required")
        self.abandoned()
        rows = []
        for path in self.s._root.glob("publication-*.json"):
            if len(rows) >= _MAX_RECORDS:
                raise ValueError("journal record count limit")
            self.s._regular(path)
            with path.open("rb") as stream:
                raw = stream.read(_LIMIT + 1)
            p = decode(raw)
            if not isinstance(p, dict) or set(p) != {
                    "schema", "sequence", "previous", "operation_id", "phase", "details"}:
                raise ValueError("invalid journal fields")
            op = _uuid(p["operation_id"])
            if (type(p["schema"]) is not int or p["schema"] != 2
                    or type(p["sequence"]) is not int
                    or p["phase"] not in set(_PHASES) | _TERMINAL
                    or path.name != f"publication-{op}-{p['phase']}.json"):
                raise ValueError("invalid journal identity")
            rows.append((p, sha256(raw).hexdigest()))
        rows.sort(key=lambda row: row[0]["sequence"])
        previous, groups, used = None, [], set()
        for number, (row, digest) in enumerate(rows, 1):
            if row["sequence"] != number or row["previous"] != previous:
                raise ValueError("journal sequence or hash chain changed")
            previous = digest
            op, phase, d = row["operation_id"], row["phase"], row["details"]
            self._details(op, d)
            if phase == "PREPARING":
                if op in used or (groups and groups[-1][-1]["phase"] not in _TERMINAL):
                    raise ValueError("overlapping or replayed journal operation")
                used.add(op)
                groups.append([row])
            else:
                if not groups or groups[-1][-1]["operation_id"] != op:
                    raise ValueError("journal phase without preparation")
                prior = groups[-1][-1]
                if phase not in _PHASES.get(prior["phase"], ()):
                    raise ValueError("invalid journal transition")
                before = prior["details"]
                if ({k:v for k,v in before.items() if k != "backup_sha256"} !=
                        {k:v for k,v in d.items() if k != "backup_sha256"}
                        or ("backup_sha256" in before and before.get("backup_sha256") != d.get("backup_sha256"))):
                    raise ValueError("journal binding changed")
                groups[-1].append(row)
            replacing = d["prior_state"] == "OBSERVED_MANAGED"
            if ((phase in ("BACKUP_VERIFIED", "OLD_RETAINED", "RESTORE_INTENT") and not replacing)
                    or (replacing and phase in ("BACKUP_VERIFIED", "PREPARED", "OLD_RETAINED",
                                                 "RESTORE_INTENT", "CONFIRMED")
                        and "backup_sha256" not in d)
                    or (replacing and phase == "PREPARED" and groups[-1][-2]["phase"] != "BACKUP_VERIFIED")
                    or (replacing and phase == "CONFIRMED" and groups[-1][-2]["phase"] != "OLD_RETAINED")
                    or (not replacing and phase == "CONFIRMED" and groups[-1][-2]["phase"] != "PREPARED")):
                raise ValueError("incomplete journal phase evidence")
        # Unattributed mutation artifacts cannot be silently adopted.
        expected = {r["details"][key] for group in groups for r in group
                    for key in ("new", "backup", "displaced") if r["details"][key] is not None}
        for path in self.s._root.iterdir():
            if path.name.startswith(("publish-", "backup-", "displaced-")) and path.name not in expected:
                raise ValueError("unattributed publication artifact")
        return groups, len(rows), previous

    def _details(self, op, d):
        fields = {"package_id","package_sha256","proposal_sha256","prior_sha256","prior_state",
            "prior_output_id","prior_observation_id","next_observation_id","output_id",
            "destination","new","backup","displaced","workspace_id","workspace_revision",
            "snapshot_sha256","index_revision","ruleset_version","prior_files","expected_files",
            "manifest_sha256"}
        if not isinstance(d, dict) or set(d) not in (fields, fields | {"backup_sha256"}):
            raise ValueError("invalid publication journal details")
        for key in ("package_id","prior_observation_id","next_observation_id","output_id","workspace_id"):
            _uuid(d[key])
        for key in ("package_sha256","proposal_sha256","prior_sha256","snapshot_sha256","manifest_sha256"):
            Fingerprint(d[key])
        if "backup_sha256" in d:
            Fingerprint(d["backup_sha256"])
        for key in ("workspace_revision","index_revision"):
            if type(d[key]) is not int or d[key] < 0:
                raise ValueError("invalid revision")
        if not isinstance(d["ruleset_version"], str) or not d["ruleset_version"]:
            raise ValueError("invalid ruleset")
        if d["destination"] != self.s.destination.folder or d["new"] != f"publish-{op}":
            raise ValueError("journal destination binding changed")
        before, after = stamps(d["prior_files"]), stamps(d["expected_files"])
        if not after:
            raise ValueError("empty package")
        if d["prior_state"] == "OBSERVED_MANAGED":
            if (not before or d["prior_output_id"] != d["output_id"]
                    or d["displaced"] != f"displaced-{op}"
                    or not isinstance(d["backup"], str) or not d["backup"].startswith("backup-")):
                raise ValueError("invalid managed output evidence")
            _uuid(d["backup"][7:])
        elif (d["prior_state"] != "OBSERVED_ABSENT" or before
                or any(d[k] is not None for k in ("prior_output_id","backup","displaced"))
                or "backup_sha256" in d):
            raise ValueError("invalid absent output evidence")

    def reserve_capacity(self, operation):
        groups, count, _ = self.scan()
        if any(group[0]["operation_id"] == str(operation) for group in groups):
            raise ValueError("publication operation already recorded")
        # Worst case replacement including recovery intent and terminal record.
        if count + 6 > _MAX_RECORDS:
            raise ValueError("insufficient journal capacity for terminal evidence")

    def append(self, operation, phase, details):
        groups, count, previous = self.scan()
        if count >= _MAX_RECORDS:
            raise ValueError("journal record count limit")
        payload = {"schema": 2, "sequence": count + 1, "previous": previous,
                   "operation_id": str(operation), "phase": phase, "details": details}
        raw = encode(payload)
        name = f"publication-{operation}-{phase}.json"
        target = self.s._root / name
        stage = target.with_name(name+".pending")
        self.s._absent(target)
        if len(self.abandoned()) >= _MAX_RECORDS:
            raise ValueError("abandoned export journal capacity")
        split = max(1,len(raw)//2)
        with stage.open("xb") as stream:
            if stream.write(raw[:split]) != split:
                raise OSError("short export journal write")
            stream.flush()
            self.s._journal_checkpoint("journal:partial:"+phase)
            if stream.write(raw[split:]) != len(raw)-split:
                raise OSError("short export journal write")
            stream.flush()
            os.fsync(stream.fileno())
        if self._read_evidence(stage) != raw:
            raise ValueError("export journal stage changed")
        self.s._journal_checkpoint("journal:staged:"+phase)
        if self._read_evidence(stage) != raw:
            raise ValueError("export journal stage changed")
        self.s._absent(target)
        os.replace(stage,target)
        self.s._journal_checkpoint("journal:published:"+phase)
        if self._read_evidence(target) != raw:
            raise ValueError("export journal publication changed")
        observed, _, _ = self.scan()
        if observed[-1][-1] != payload:
            raise ValueError("journal append readback changed")
