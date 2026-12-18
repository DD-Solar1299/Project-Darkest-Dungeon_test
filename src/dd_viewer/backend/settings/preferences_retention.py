"""Owner-local evidence floor, never a deletion or product policy."""
import json
import os
from uuid import uuid4
from dd_viewer.backend.settings.preferences_journal import canonical, digest
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.recovery import BackupPolicy

_LIMIT = 1024 * 1024
_MAX_ARTIFACTS = 1024


def select_revisions(eligible, manual, policy):
    if (type(policy) is not BackupPolicy or type(eligible) is not tuple
            or type(manual) is not tuple
            or any(type(x) is not int or x < 0 for x in (*eligible, *manual))
            or tuple(sorted(set(eligible))) != eligible
            or len(set(manual)) != len(manual) or not set(manual) <= set(eligible)):
        raise ValueError("exact known backup revisions required")
    pins = set(manual)
    if policy.enabled:
        pins.update([x for x in reversed(eligible) if x not in pins][:policy.count])
    return tuple(x for x in eligible if x in pins)


def _encode(payload):
    raw = canonical([payload, digest(canonical(payload))])
    if len(raw) > _LIMIT:
        raise ValueError("retention manifest limit")
    return raw


class PreferenceRetention:
    def __init__(self, store, kind):
        self.s, self.kind = store, kind
        store._current(kind)
        self.path = store._root / f"{kind}.retention.json"

    def _pending(self, allowed=None):
        pending = tuple(self.s._root.glob(f"{self.kind}.retention-*.tmp"))
        if pending != (() if allowed is None else (allowed,)):
            raise ValueError("unfinished preference retention checkpoint")

    def _stamp(self, path):
        raw = self.s._read(path)
        return [path.name, len(raw), digest(raw)]

    def verify(self, allowed=None):
        self._pending(allowed)
        raw = self.s._read(self.path)
        if len(raw) > _LIMIT:
            raise ValueError("retention manifest limit")
        value, _ = json.loads(raw)
        if (type(value) is not dict or set(value) != {"schema","owner","count","tip",
                "revision","current","policy","eligible","manual","selected","artifacts"}
                or _encode(value) != raw or type(value["schema"]) is not int
                or value["schema"] != 1 or value["owner"] != self.kind
                or type(value["count"]) is not int or not 0 <= value["count"] <= 512
                or (value["tip"] is None) != (value["count"] == 0)
                or type(value["revision"]) is not int or not 0 <= value["revision"] <= 128):
            raise ValueError("invalid preference retention manifest")
        Fingerprint(value["current"])
        if value["tip"] is not None:
            Fingerprint(value["tip"])
        policy = BackupPolicy(*value["policy"])
        if (value["eligible"] != list(range(value["revision"]))
                or list(select_revisions(tuple(value["eligible"]), tuple(value["manual"]), policy)) != value["selected"]):
            raise ValueError("retention selection mismatch")
        rows = value["artifacts"]
        if type(rows) is not list or len(rows) > _MAX_ARTIFACTS:
            raise ValueError("retention artifact count")
        names = []
        for name, size, checksum in rows:
            if (type(name) is not str or "/" in name or "\\" in name or ":" in name
                    or not name.startswith(self.kind + "-") or not name.endswith(".json")
                    or type(size) is not int or size <= 0):
                raise ValueError("invalid retention artifact")
            Fingerprint(checksum)
            names.append(name)
            if self._stamp(self.s._root / name) != [name,size,checksum]:
                raise ValueError("retained preference artifact changed")
        if names != sorted(set(names)):
            raise ValueError("retention artifact order")
        return value

    def verify_chain(self, value, groups, count, tip, revision, current):
        if count < value["count"]:
            raise ValueError("retained journal prefix missing")
        if value["count"]:
            row = [r for group in groups for r in group][value["count"]-1]
            name = self.s._journal(self.kind).name(row)
            if self._stamp(self.s._root / name)[2] != value["tip"]:
                raise ValueError("retained journal prefix changed")
        if count == value["count"] and (tip, revision, current) != (
                value["tip"], value["revision"], value["current"]):
            raise ValueError("retained current lineage changed")

    def initialize(self):
        self._pending()
        value = {"schema":1,"owner":self.kind,"count":0,"tip":None,"revision":0,
                 "current":digest(self.s._read(self.s._current(self.kind))),
                 "policy":[True,10],"eligible":[],"manual":[],"selected":[],"artifacts":[]}
        self.s._write(self.path, _encode(value))
        self.verify()

    def _capture(self, policy, manual, allowed=None):
        pending, raw, _, _ = self.s._audit(self.kind, retention_allowed=allowed)
        if pending is not None:
            raise ValueError("retention requires terminal preference state")
        groups, count, tip, rev, current = self.s._journal(self.kind).scan()
        rows = sorted((self._stamp(p) for p in self.s._root.glob(f"{self.kind}-*.json")),
                      key=lambda row:row[0])
        if len(rows) > _MAX_ARTIFACTS:
            raise ValueError("retention artifact limit")
        eligible = tuple(range(rev))
        selected = select_revisions(eligible,manual,policy)
        return {"schema":1,"owner":self.kind,"count":count,"tip":tip,"revision":rev,
                "current":current,"policy":[policy.enabled,policy.count],
                "eligible":list(eligible),"manual":sorted(manual),
                "selected":list(selected),"artifacts":rows}

    def status(self):
        prior = self.verify()
        pending, _, _, _ = self.s._audit(self.kind)
        count = self.s._journal(self.kind).scan()[1]
        return {"state":"RECOVERY_REQUIRED" if pending else "CURRENT" if count == prior["count"] else "APPENDED",
                "selected_revisions":tuple(prior["selected"]), "manual_revisions":tuple(prior["manual"]),
                "review_only_excess":tuple(x for x in prior["eligible"] if x not in prior["selected"]),
                "protected_artifacts":tuple(row[0] for row in prior["artifacts"]),
                "deletion_allowed":False}

    def capture(self, policy, manual, *, confirm, checkpoint):
        prior = self.verify()
        value = self._capture(policy,manual)
        raw = _encode(value)
        if confirm(Fingerprint(digest(raw))) is not True:
            raise PermissionError("explicit retention confirmation required")
        if self.verify() != prior or self._capture(policy,manual) != value:
            raise ValueError("retention evidence changed")
        temp = self.s._root / f"{self.kind}.retention-{uuid4()}.tmp"
        self.s._write(temp,raw)
        checkpoint("retention:before_replace")
        if (self.verify(temp) != prior or self._capture(policy,manual,temp) != value
                or self.s._read(temp) != raw):
            raise ValueError("retention checkpoint changed")
        os.replace(temp,self.path)
        if self.verify() != value:
            raise ValueError("retention readback mismatch")
        return self.status()
