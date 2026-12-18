"""I09 isolated retention checkpoint. No deletion or product policy activation.

Reuse the typed count policy and the existing journal/inventory codec. The
count is a fixture review preference, not an approved Export GC contract.
All journal evidence is mandatory while receipt reconstruction depends on it.
A checkpoint is an integrity floor, not authentication or anti-rollback proof.
"""
import os
from hashlib import sha256
from uuid import UUID, uuid4

from dd_viewer.backend.services.common.export_journal import encode, decode, stamps
from dd_viewer.shared.models.export_replacement import OutputFileStamp, _manifest
from dd_viewer.shared.models.export_publication import compare_inventory
from dd_viewer.shared.models.file_ref import _relative_path
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.recovery import BackupPolicy

_NAME = "export-retention.json"
_LIMIT = 1024 * 1024
_MAX_ARTIFACTS = 1024


def select_backups(ordered, manual, policy):
    """Newest confirmed replacement backups plus explicit manual pins."""
    if not isinstance(policy, BackupPolicy):
        raise TypeError("typed fixture backup policy required")
    if (type(ordered) is not tuple or type(manual) is not tuple
            or any(type(x) is not UUID for x in (*ordered, *manual))
            or len(set(ordered)) != len(ordered)
            or len(set(manual)) != len(manual) or not set(manual) <= set(ordered)):
        raise ValueError("exact known backup identities required")
    selected = set(manual)
    if policy.enabled:
        selected.update([x for x in reversed(ordered) if x not in selected][:policy.count])
    return tuple(x for x in ordered if x in selected)


class ExportRetention:
    """Called under the coordinator's native gate, never from raw product API."""
    def __init__(self, staging):
        self.s = staging
        self.path = staging._root / _NAME

    def _file(self, name):
        path = self.s._root / name
        size = self.s._regular(path).st_size
        if not 0 < size <= _LIMIT:
            raise ValueError("retention file size")
        with path.open("rb") as stream:
            raw = stream.read(_LIMIT + 1)
        if len(raw) != size:
            raise ValueError("retention file changed")
        return raw

    def _pending(self, allowed=None):
        pending = tuple(self.s._root.glob("export-retention-*.tmp"))
        if pending != (() if allowed is None else (allowed,)):
            raise ValueError("unfinished retention checkpoint")

    def _read(self, allowed=None):
        self._pending(allowed)
        payload = decode(self._file(_NAME))
        fields = {"schema", "count", "chain", "registry_sha256", "policy",
                  "manual", "eligible", "selected", "artifacts"}
        if (not isinstance(payload, dict) or set(payload) != fields
                or type(payload["schema"]) is not int or payload["schema"] != 1
                or type(payload["count"]) is not int or not 0 <= payload["count"] <= 256
                or (payload["chain"] is None) != (payload["count"] == 0)):
            raise ValueError("invalid retention manifest")
        if payload["chain"] is not None:
            Fingerprint(payload["chain"])
        Fingerprint(payload["registry_sha256"])
        policy = BackupPolicy(*payload["policy"])
        eligible, manual, selected = (tuple(UUID(x) for x in payload[key])
                                      for key in ("eligible", "manual", "selected"))
        if (list(map(str, eligible)) != payload["eligible"]
                or list(map(str, manual)) != payload["manual"]
                or list(map(str, select_backups(eligible, manual, policy))) != payload["selected"]):
            raise ValueError("retention backup selection changed")
        if not isinstance(payload["artifacts"], list) or len(payload["artifacts"]) > _MAX_ARTIFACTS:
            raise ValueError("retention inventory limit")
        seen = set()
        for name, kind, data in payload["artifacts"]:
            if (not _relative_path(name) or "/" in name or name in seen
                    or not name.startswith(("publication-", "package-", "manifest-",
                                            "backup-", "displaced-", "publish-"))):
                raise ValueError("invalid retained artifact name")
            seen.add(name)
            if kind == "file":
                size, digest = data
                if type(size) is not int or not 0 < size <= _LIMIT:
                    raise ValueError("invalid artifact size")
                Fingerprint(digest)
            elif kind == "directory":
                if not stamps(data):
                    raise ValueError("empty retained directory")
            elif kind != "absent" or data is not None:
                raise ValueError("invalid retained artifact kind")
        if [r[0] for r in payload["artifacts"]] != sorted(seen):
            raise ValueError("noncanonical retained artifacts")
        return payload

    def _observe(self, name, kind):
        if kind == "file":
            raw = self._file(name)
            return [name, kind, [len(raw), sha256(raw).hexdigest()]]
        if kind == "absent":
            self.s._absent(self.s._root / name)
            return [name, kind, None]
        return [name, kind, _manifest(self.s._inventory(self.s._root / name))]

    def verify(self, allowed=None, *, allow_journal_pending=False):
        prior = self._read(allowed)
        for name, kind, data in prior["artifacts"]:
            if self._observe(name, kind) != [name, kind, data]:
                raise ValueError("retained export artifact changed")
        groups, count, chain = self.s._publication.journal.scan(allow_pending=allow_journal_pending)
        if count < prior["count"] or (count == prior["count"] and chain != prior["chain"]):
            raise ValueError("retained journal prefix changed")
        return prior

    def _capture(self, policy, manual):
        pub = self.s._publication
        pending = pub.reload()
        if pending is not None:
            raise ValueError("retention checkpoint requires terminal publication state")
        groups, count, chain = pub.journal.scan()
        rows, eligible = {}, []
        def add(name, kind):
            if name in rows:
                raise ValueError("retained artifact identity reused")
            rows[name] = self._observe(name, kind)
        for group in groups:
            row = group[-1]
            d = row["details"]
            for phase in group:
                add(f"publication-{phase['operation_id']}-{phase['phase']}.json", "file")
            pub._package_evidence(d)
            add(f"package-{d['package_id']}", "directory")
            add(f"manifest-{d['package_id']}.json", "file")
            expected = stamps(d["expected_files"])
            old = stamps(d["prior_files"])
            for key, inventory in (("new", expected), ("backup", old), ("displaced", old)):
                name = d[key]
                if name is None:
                    continue
                exists = pub._exists(self.s._root / name)
                if exists:
                    pub._exact_inventory(self.s._root / name, inventory)
                    add(name, "directory")
                else:
                    add(name, "absent")
            if row["phase"] == "CONFIRMED" and d["backup"] is not None:
                eligible.append(UUID(d["backup"][7:]))
        selected = select_backups(tuple(eligible), manual, policy)
        if len(rows) > _MAX_ARTIFACTS:
            raise ValueError("retention inventory limit")
        return {"schema": 1, "count": count, "chain": chain,
                "registry_sha256": self.s._prior.fingerprint.digest,
                "policy": [policy.enabled, policy.count],
                "manual": sorted(map(str, manual)), "eligible": list(map(str, eligible)),
                "selected": list(map(str, selected)),
                "artifacts": [rows[k] for k in sorted(rows)]}

    def initialize(self):
        self._pending()
        value = self._capture(BackupPolicy(), ())
        raw = encode(value)
        self.s._copy_bytes(self.s._root, _NAME, raw)
        if self.verify() != value:
            raise ValueError("initial retention checkpoint changed")

    def capture(self, policy, manual, *, confirm, checkpoint=lambda _: None):
        prior = self.verify()
        value = self._capture(policy, manual)
        if confirm(Fingerprint(sha256(encode(value)).hexdigest())) is not True:
            raise PermissionError("explicit retention checkpoint confirmation required")
        if self.verify() != prior or self._capture(policy, manual) != value:
            raise ValueError("retention confirmation context changed")
        raw = encode(value)
        temp = self.s._root / f"export-retention-{uuid4()}.tmp"
        self.s._copy_bytes(self.s._root, temp.name, raw)
        self.s._read_stamp(self.s._root, OutputFileStamp(temp.name,
                           Fingerprint(sha256(raw).hexdigest()), len(raw)))
        checkpoint("retention:before_replace")
        if self.verify(temp) != prior or self._capture(policy, manual) != value:
            raise ValueError("retention checkpoint context changed")
        os.replace(temp, self.path)
        if self.verify() != value:
            raise ValueError("retention checkpoint readback mismatch")
        return self.status()

    def status(self):
        prior = self.verify()
        pub = self.s._publication
        pending = pub.reload()
        groups, count, chain = pub.journal.scan()
        state = ("RECOVERY_REQUIRED" if pending is not None else
                 "CURRENT" if (count, chain, self.s._prior.fingerprint.digest) ==
                    (prior["count"], prior["chain"], prior["registry_sha256"]) else "APPENDED")
        return {"state": state, "record_count": prior["count"],
                "backup_policy": tuple(prior["policy"]),
                "selected_backups": tuple(UUID(x) for x in prior["selected"]),
                "manual_backups": tuple(UUID(x) for x in prior["manual"]),
                "review_only_excess": tuple(UUID(x) for x in prior["eligible"]
                                            if x not in prior["selected"]),
                "protected_artifacts": tuple(row[0] for row in prior["artifacts"]
                                               if row[1] != "absent"),
                "deletion_allowed": False}
