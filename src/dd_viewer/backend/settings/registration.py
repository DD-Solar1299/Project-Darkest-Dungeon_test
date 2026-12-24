"""I11 registration codec and injected compare-and-swap byte storage.
No filesystem operations, no implicit initialization after missing/corrupt data.
"""
from dataclasses import dataclass, field, replace as dc_replace
import hashlib
import json
from pathlib import Path
import os
from typing import Protocol
from uuid import UUID
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus, Fingerprint
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.registration import RegistrationSnapshot

MAX_BYTES = 8 * 1024 * 1024
MAX_SCOPES = 4096
MAX_RETIRED = 250_000


def _exact(obj, keys):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ValueError("invalid registration fields")


def _pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate registration key")
        obj[key] = value
    return obj


@dataclass(frozen=True, slots=True)
class RegistrationBytes:
    raw: bytes = field(repr=False)
    fingerprint: Fingerprint

    def __post_init__(self):
        if not isinstance(self.raw, bytes) or len(self.raw) > MAX_BYTES or not isinstance(self.fingerprint, Fingerprint):
            raise ValueError("invalid registration bytes")
        if hashlib.sha256(self.raw).hexdigest() != self.fingerprint.digest:
            raise ValueError("registration digest mismatch")


class RegistrationStorage(Protocol):
    def load(self) -> RegistrationBytes: ...
    def compare_and_swap(self, expected: Fingerprint, updated: RegistrationBytes) -> None:
        """Atomic replacement or raise, old bytes preserved on failure."""


def encode_registration(snapshot):
    if not isinstance(snapshot, RegistrationSnapshot):
        raise TypeError("typed registration snapshot required")
    if len(snapshot.scopes) > MAX_SCOPES or len(snapshot.retired_source_ids) > MAX_RETIRED:
        raise ValueError("registration limit")
    payload = {"schema_version": snapshot.schema_version, "platform": os.name, "revision": snapshot.revision,
        "retired_source_ids": [str(sid) for sid in snapshot.retired_source_ids], "scopes": [
            {"source_id": str(s.ref.source_id), "root_ref": str(s.ref.root_ref), "source_type": s.ref.source_type.value,
             "source_revision": s.ref.source_revision, "status": s.ref.status.value, "mod_id": s.ref.mod_id,
             "root": str(s.root), "exclusions": list(s.exclusions), "context": list(s.context),
             "root_identity": list(s.root_identity) if s.root_identity is not None else None} for s in snapshot.scopes]}
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return RegistrationBytes(raw, Fingerprint(hashlib.sha256(raw).hexdigest()))


def decode_registration(envelope):
    if not isinstance(envelope, RegistrationBytes):
        raise TypeError("trusted storage envelope required")
    try:
        payload = json.loads(envelope.raw.decode("utf-8"), object_pairs_hook=_pairs)
        _exact(payload, ("schema_version","platform","revision","retired_source_ids","scopes"))
        if payload["platform"] != os.name:
            raise ValueError("registration paths require explicit migration on another platform")
        rows, retired = payload["scopes"], payload["retired_source_ids"]
        if type(rows) is not list or len(rows) > MAX_SCOPES or type(retired) is not list or len(retired) > MAX_RETIRED:
            raise ValueError("registration limit")
        scopes = []
        for row in rows:
            _exact(row, ("source_id","root_ref","source_type","source_revision","status","mod_id","root","exclusions","context","root_identity"))
            for key in ("source_id","root_ref","source_type","status","root"):
                if type(row[key]) is not str:
                    raise ValueError("registration text required")
            for key in ("exclusions","context"):
                if type(row[key]) is not list or any(type(x) is not str for x in row[key]):
                    raise ValueError("invalid scope fields")
            physical = row["root_identity"]
            if physical is not None and type(physical) is not list:
                raise ValueError("invalid root identity")
            ref = SourceRef(UUID(row["source_id"]),SourceType(row["source_type"]),UUID(row["root_ref"]),
                row["source_revision"],SourceStatus(row["status"]),row["mod_id"])
            scopes.append(SourceScope(ref,Path(row["root"]),tuple(row["exclusions"]),tuple(row["context"]),
                tuple(physical) if physical is not None else None))
        if any(type(sid) is not str for sid in retired):
            raise ValueError("invalid retired source")
        snapshot = RegistrationSnapshot(payload["revision"],tuple(scopes),tuple(UUID(sid) for sid in retired),payload["schema_version"])
        if encode_registration(snapshot).raw != envelope.raw:
            raise ValueError("noncanonical registration")
        return snapshot
    except (TypeError, UnicodeError, AttributeError, RecursionError, OverflowError, KeyError) as exc:
        raise ValueError("invalid registration") from exc


class RegistrationRepository:
    """Implements A01's injected registration store. Trusted storage remains external."""
    def __init__(self, storage: RegistrationStorage):
        self._storage = storage

    def snapshot(self):
        return decode_registration(self._storage.load())

    def list_scopes(self):
        return self.snapshot().scopes

    def replace(self, expected, updated, *, moved=()):
        """``moved``: sources whose folder the user pointed to again. They keep their identity, one revision up."""
        prior_bytes = self._storage.load()
        prior = decode_registration(prior_bytes)
        if tuple(expected) != prior.scopes:
            raise ValueError("stale registration")
        updated = tuple(updated)
        if any(not isinstance(s,SourceScope) for s in updated):
            raise TypeError("typed source scopes required")
        if updated == prior.scopes:
            return
        old = {s.ref.source_id: s for s in prior.scopes}
        new = {s.ref.source_id: s for s in updated}
        for sid, scope in new.items():
            if sid in old and scope != old[sid]:
                if sid in moved and scope.ref == dc_replace(old[sid].ref, source_revision=old[sid].ref.source_revision + 1,
                                                            status=scope.ref.status):
                    continue
                # A01 same-identity relocation is not implemented; no arbitrary scope rewrite.
                raise ValueError("same-identity scope change requires verified reconciliation")
            if sid not in old and scope.ref.source_revision != 0:
                raise ValueError("new source must start at revision zero")
        removed = set(old) - set(new)
        snapshot = RegistrationSnapshot(prior.revision+1,updated,tuple(set(prior.retired_source_ids)|removed))
        self._storage.compare_and_swap(prior_bytes.fingerprint,encode_registration(snapshot))
