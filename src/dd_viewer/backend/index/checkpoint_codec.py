"""I05 pure checkpoint codec. No file access or trust/approval grant."""
import hashlib
import json
from uuid import UUID
from dd_viewer.shared.models.identity import RecordKey, Fingerprint
from dd_viewer.shared.models.index_state import IdentityEntry, IdentityCheckpoint

MAX_BYTES = 64 * 1024 * 1024
MAX_ROWS = 250_000


def _canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate checkpoint key")
        result[key] = value
    return result


def _exact(obj, keys):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ValueError("invalid checkpoint fields")


def encode_checkpoint(checkpoint: IdentityCheckpoint):
    if not isinstance(checkpoint, IdentityCheckpoint):
        raise TypeError("typed checkpoint required")
    if len(checkpoint.entries) > MAX_ROWS:
        raise ValueError("checkpoint row limit")
    payload = {"schema_version": checkpoint.schema_version, "index_revision": checkpoint.index_revision,
        "entries": [{"source_id": str(row.key.source_id), "data_type": row.key.data_type,
            "data_id": row.key.data_id, "definition_context": row.key.definition_context,
            "record_id": str(row.record_id), "record_revision": row.record_revision,
            "payload_sha256": row.payload_fingerprint.digest, "tombstone": row.tombstone}
            for row in sorted(checkpoint.entries, key=lambda r: (str(r.key.source_id), r.key.data_type, r.key.data_id, r.key.definition_context))]}
    if checkpoint.schema_version == 2:
        if len(checkpoint.retired_source_ids) > MAX_ROWS:
            raise ValueError("retired source limit")
        payload["retired_source_ids"] = [str(sid) for sid in checkpoint.retired_source_ids]
    raw = _canonical(payload)
    if len(raw) > MAX_BYTES:
        raise ValueError("checkpoint byte limit")
    return raw, Fingerprint(hashlib.sha256(raw).hexdigest())


def decode_checkpoint(raw: bytes, *, expected_fingerprint: Fingerprint):
    """Caller must supply independently trusted digest. Digest is integrity, not authority."""
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("invalid checkpoint bytes or limit")
    if not isinstance(expected_fingerprint, Fingerprint) or hashlib.sha256(raw).hexdigest() != expected_fingerprint.digest:
        raise ValueError("checkpoint digest mismatch")
    try:
        payload = json.loads(raw.decode("utf-8"), object_pairs_hook=_object)
        if type(payload) is not dict or type(payload.get("schema_version")) is not int:
            raise ValueError("checkpoint schema missing")
        version = payload["schema_version"]
        _exact(payload, ("schema_version", "index_revision", "entries", "retired_source_ids") if version == 2 else ("schema_version", "index_revision", "entries"))
        retired = payload.get("retired_source_ids", [])
        if type(retired) is not list or len(retired) > MAX_ROWS or any(type(sid) is not str for sid in retired):
            raise ValueError("invalid retired sources")
        if type(payload["entries"]) is not list or len(payload["entries"]) > MAX_ROWS:
            raise ValueError("checkpoint row limit or type")
        rows = []
        for obj in payload["entries"]:
            _exact(obj, ("source_id", "data_type", "data_id", "definition_context", "record_id", "record_revision", "payload_sha256", "tombstone"))
            if any(type(obj[k]) is not str for k in ("source_id", "record_id", "data_type", "data_id", "definition_context", "payload_sha256")):
                raise ValueError("checkpoint string field invalid")
            source_id, record_id = UUID(obj["source_id"]), UUID(obj["record_id"])
            if str(source_id) != obj["source_id"] or str(record_id) != obj["record_id"]:
                raise ValueError("noncanonical UUID")
            rows.append(IdentityEntry(RecordKey(source_id, obj["data_type"], obj["data_id"], obj["definition_context"]),
                record_id, obj["record_revision"], Fingerprint(obj["payload_sha256"]), obj["tombstone"]))
        checkpoint = IdentityCheckpoint(tuple(rows), payload["index_revision"], version, tuple(UUID(sid) for sid in retired))
        if encode_checkpoint(checkpoint)[0] != raw:
            raise ValueError("noncanonical checkpoint")
        return checkpoint
    except (TypeError, UnicodeError, RecursionError, KeyError, AttributeError, OverflowError) as exc:
        raise ValueError("invalid checkpoint") from exc
