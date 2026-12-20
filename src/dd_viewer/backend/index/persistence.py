"""I05 versioned SQLite backup/migration candidates, never a live storage adapter.

Only the owner thread may call these functions. No paths, filesystem writes,
registration, activation or approval grants. An independently trusted digest is
required on recovery; a digest alone is not authority or evidence of safe I/O.
"""
from dataclasses import dataclass
import hashlib
import json
import sqlite3

from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint, decode_checkpoint
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.shared.models.identity import Fingerprint, SourceType, require_revision


# Candidate image format version, not the PLAN/P03/B03 document revision.
# The legacy in-memory store is unversioned; no historical on-disk schema assumed.
SCHEMA_VERSION = 1
APPLICATION_ID = 0x44444935  # DD I5, candidate I05 namespace
MAX_IMAGE_BYTES = 128 * 1024 * 1024
TABLES = (
    "source_state", "retired_sources", "identity_map", "records", "files",
    "resource_files", "localization_files", "localization_entries",
    "search_values", "claim_targets", "index_meta",
)
SOURCE_TYPES = tuple(t.value for t in (SourceType.BASE_GAME, SourceType.LOCAL_MOD,
                                       SourceType.STEAM_MOD, SourceType.USER_CUSTOM))


class InvalidIndexBackup(ValueError):
    """Do not substitute an empty index or overwrite the old backup."""


@dataclass(frozen=True, slots=True)
class IndexBackup:
    schema_version: int
    index_revision: int
    image: bytes
    image_fingerprint: Fingerprint
    checkpoint: bytes
    checkpoint_fingerprint: Fingerprint
    table_counts: tuple[tuple[str, int], ...]


def _fingerprint(raw):
    return Fingerprint(hashlib.sha256(raw).hexdigest())


def _schema(db):
    return tuple(tuple(row) for row in db.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name"))


def _expected_schema():
    fresh = IndexStore()
    try:
        return _schema(fresh._db)
    finally:
        fresh.close()


def _idle(store):
    if not isinstance(store, IndexStore):
        raise TypeError("I05 owner store required")
    db = store._db
    if db.in_transaction or db.execute("SELECT 1 FROM source_state WHERE pending<>0 LIMIT 1").fetchone():
        raise InvalidIndexBackup("index writer or generation is pending")
    return db


def _bound(db):
    count = db.execute("PRAGMA page_count").fetchone()[0]
    size = db.execute("PRAGMA page_size").fetchone()[0]
    if count * size > MAX_IMAGE_BYTES:
        raise InvalidIndexBackup("candidate image byte limit")


def _validate(store):
    """Validate exact candidate schema before interpreting its content."""
    db = store._db
    if db.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
        raise InvalidIndexBackup("unsupported I05 image owner")
    if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
        raise InvalidIndexBackup("unsupported I05 schema version")
    if _schema(db) != _expected_schema():
        raise InvalidIndexBackup("I05 schema mismatch")
    _bound(db)
    if [row[0] for row in db.execute("PRAGMA integrity_check")] != ["ok"]:
        raise InvalidIndexBackup("SQLite integrity check failed")
    if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise InvalidIndexBackup("SQLite foreign key check failed")
    revisions = db.execute("SELECT revision FROM index_meta").fetchall()
    if len(revisions) != 1 or type(revisions[0][0]) is not int or revisions[0][0] < 0:
        raise InvalidIndexBackup("invalid index revision singleton")
    if db.execute("SELECT 1 FROM source_state WHERE pending<>0 OR stale NOT IN (0,1) "
                  "OR retired NOT IN (0,1) OR source_revision<0 OR generation<0 LIMIT 1").fetchone():
        raise InvalidIndexBackup("invalid or pending source state")
    if db.execute("SELECT 1 FROM identity_map WHERE tombstone NOT IN (0,1) OR record_revision<0 LIMIT 1").fetchone():
        raise InvalidIndexBackup("invalid identity state")
    if db.execute("SELECT 1 FROM source_state s LEFT JOIN retired_sources r USING(source_id) "
                  "WHERE s.retired<>(r.source_id IS NOT NULL) LIMIT 1").fetchone():
        raise InvalidIndexBackup("retired source mismatch")
    for table in ("records", "files"):
        if db.execute(f"SELECT 1 FROM {table} t LEFT JOIN source_state s USING(source_id) "
                      "WHERE s.source_id IS NULL OR s.retired<>0 OR t.source_type NOT IN (?,?,?,?) LIMIT 1",
                      SOURCE_TYPES).fetchone():
            raise InvalidIndexBackup("invalid derived source scope")
    # The reverse index is derived from claim occurrences in immutable payloads.
    # A valid image/checkpoint digest and FK alone cannot detect missing or
    # injected reverse targets. Compare the exact distinct target sets.
    for row in db.execute("SELECT r.*,i.source_id AS identity_source,i.data_type AS identity_type,"
                          "i.data_id AS identity_data,i.record_revision AS identity_revision,"
                          "i.last_payload_digest,i.tombstone FROM records r JOIN identity_map i USING(record_id)"):
        if (row["source_id"] != row["identity_source"] or row["data_type"] != row["identity_type"]
                or row["data_id"] != row["identity_data"] or row["record_revision"] != row["identity_revision"]
                or row["tombstone"] or _fingerprint(row["payload"].encode("utf-8")).digest != row["last_payload_digest"]):
            raise InvalidIndexBackup("record/identity payload mismatch")
        try:
            payload = json.loads(row["payload"])
            claims = payload["claims"]
            if type(claims) is not list:
                raise ValueError("claim list required")
            wanted = set()
            for claim in claims:
                target_type, target_id = claim["target_type"], claim["target_data_id"]
                if (type(target_type) is not str or not target_type.strip()
                        or type(target_id) is not str or not target_id.strip()):
                    raise ValueError("exact claim target required")
                wanted.add((target_type, target_id))
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            raise InvalidIndexBackup("invalid record claim payload") from exc
        actual = {tuple(target) for target in db.execute(
            "SELECT target_type,target_data_id FROM claim_targets WHERE record_id=?",
            (row["record_id"],))}
        if actual != wanted:
            raise InvalidIndexBackup("reverse claim index mismatch")
    for row in db.execute("SELECT fingerprint,parse_payload,raw FROM files"):
        if row["parse_payload"] is not None:
            parsed = json.loads(row["parse_payload"])
            digest = parsed["fingerprint"]
            if digest is not None and (digest != row["fingerprint"] or row["raw"] is None
                                      or _fingerprint(row["raw"]).digest != digest):
                raise InvalidIndexBackup("cached parse digest mismatch")
    # Localization entries are derived from raw, not independent authority.
    from dd_viewer.backend.localization.xml_entries import read_localization
    from dd_viewer.shared.models.localization import LocalizationStatus
    from dd_viewer.shared.models.inventory import FileKind
    expected_localization = {(row["source_id"],row["path"]) for row in db.execute(
        "SELECT source_id,path,entry_payload FROM files")
        if json.loads(row["entry_payload"])["kind"] == FileKind.LOCALIZATION.value}
    actual_localization = {tuple(row) for row in db.execute(
        "SELECT source_id,path FROM localization_files")}
    if actual_localization != expected_localization:
        raise InvalidIndexBackup("localization inventory mismatch")
    for row in db.execute("SELECT f.*,l.raw AS loc_raw,l.status AS loc_status,l.diagnostics AS loc_diagnostics "
                          "FROM localization_files l JOIN files f USING(source_id,path)"):
        if _fingerprint(row["loc_raw"]).digest != row["fingerprint"]:
            raise InvalidIndexBackup("localization digest mismatch")
        ref = store._file_entry(row).ref
        report = read_localization(ref,row["loc_raw"])
        if (report.status not in (LocalizationStatus.OK, LocalizationStatus.UNSUPPORTED)
                or report.status.value != row["loc_status"]
                or tuple(json.loads(row["loc_diagnostics"])) != report.diagnostics):
            raise InvalidIndexBackup("localization report mismatch")
        wanted = tuple((e.language_raw,e.language,e.key,e.occurrence,e.text,e.span) for e in report.entries)
        actual = tuple(tuple(e) for e in db.execute(
            "SELECT language_raw,language,entry_key,occurrence,text,span FROM localization_entries "
            "WHERE source_id=? AND path=? ORDER BY rowid",(row["source_id"],row["path"])))
        if actual != wanted:
            raise InvalidIndexBackup("localization occurrence mismatch")
    checkpoint = store.identity_checkpoint()
    counts = tuple((table, db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]) for table in TABLES)
    return checkpoint, counts


def capture_index_backup(store):
    """Consistent detached DB copy and independent identity checkpoint.

    Caller must protect both outputs (they may contain source content) and keep
    trusted digests separately. No files are opened by this operation.
    """
    source = _idle(store)
    _bound(source)
    revision = store.revision
    checkpoint, checkpoint_digest = encode_checkpoint(store.identity_checkpoint())
    candidate = IndexStore()
    try:
        source.backup(candidate._db)
        candidate._db.execute(f"PRAGMA application_id={APPLICATION_ID}")
        candidate._db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        actual, counts = _validate(candidate)
        if encode_checkpoint(actual)[0] != checkpoint or store.revision != revision:
            raise InvalidIndexBackup("backup identity/revision mismatch")
        image = candidate._db.serialize()
        if not image or len(image) > MAX_IMAGE_BYTES:
            raise InvalidIndexBackup("candidate image byte limit")
        return IndexBackup(SCHEMA_VERSION, revision, image, _fingerprint(image),
                           checkpoint, checkpoint_digest, counts)
    finally:
        candidate.close()


def _load_verified(image, *, expected_image_fingerprint, checkpoint,
                   expected_checkpoint_fingerprint, minimum_index_revision):
    require_revision(minimum_index_revision, "minimum_index_revision")
    if (type(image) is not bytes or not image or len(image) > MAX_IMAGE_BYTES
            or not isinstance(expected_image_fingerprint, Fingerprint)
            or _fingerprint(image) != expected_image_fingerprint):
        raise InvalidIndexBackup("invalid image size or digest")
    expected = decode_checkpoint(checkpoint, expected_fingerprint=expected_checkpoint_fingerprint)
    if expected.index_revision < minimum_index_revision:
        raise InvalidIndexBackup("older identity authority requires reconciliation")
    candidate = IndexStore()  # installs I05 deterministic SQL functions and FK enforcement
    try:
        candidate._db.deserialize(image)
        actual, counts = _validate(candidate)
        if encode_checkpoint(actual)[0] != checkpoint:
            raise InvalidIndexBackup("independent identity checkpoint mismatch")
        return candidate, counts
    except (sqlite3.Error, ValueError, TypeError, KeyError, AttributeError, UnicodeError) as exc:
        candidate.close()
        if isinstance(exc, InvalidIndexBackup):
            raise
        raise InvalidIndexBackup("invalid or unsupported I05 image") from exc


def verify_index_backup(image, *, expected_image_fingerprint, checkpoint,
                        expected_checkpoint_fingerprint, minimum_index_revision):
    """Verify readback; return counts without changing the input or live store."""
    candidate, counts = _load_verified(image, expected_image_fingerprint=expected_image_fingerprint,
        checkpoint=checkpoint, expected_checkpoint_fingerprint=expected_checkpoint_fingerprint,
        minimum_index_revision=minimum_index_revision)
    try:
        return counts
    finally:
        candidate.close()


def restore_index_candidate(image, *, expected_image_fingerprint, checkpoint,
                            expected_checkpoint_fingerprint, minimum_index_revision,
                            authority_checkpoint=None, authority_fingerprint=None):
    """Return detached last-good cache, stale until trusted re-registration/scan.

    Never switches an active store. Caller owns closing the returned store.
    For replacement of known identity authority, supply its independently
    verified checkpoint as well as the backup pair; a revision alone does not
    identify a lineage. Omitting it is detached inspection only.
    """
    if (authority_checkpoint is None) != (authority_fingerprint is None):
        raise InvalidIndexBackup("paired current identity authority required")
    authority = (decode_checkpoint(authority_checkpoint, expected_fingerprint=authority_fingerprint)
                 if authority_checkpoint is not None else None)
    candidate, _ = _load_verified(image, expected_image_fingerprint=expected_image_fingerprint,
        checkpoint=checkpoint, expected_checkpoint_fingerprint=expected_checkpoint_fingerprint,
        minimum_index_revision=minimum_index_revision)
    try:
        if authority is not None:
            restored = candidate.identity_checkpoint()
            if (restored.index_revision < authority.index_revision
                    or restored.entries != authority.entries
                    or restored.retired_source_ids != authority.retired_source_ids):
                raise InvalidIndexBackup("current identity authority mismatch; reconciliation required")
        with candidate._write_transaction():
            candidate._db.execute("UPDATE source_state SET stale=1,pending=0")
            candidate._db.execute("UPDATE index_meta SET revision=revision+1")
        return candidate
    except BaseException:
        candidate.close()
        raise


def migrate_identity_checkpoint(checkpoint, *, expected_checkpoint_fingerprint, minimum_index_revision):
    """Supported legacy checkpoint v1/v2 -> fresh candidate SQL schema v1.

    Existing identities and retired sources are authoritative; derived rows
    must be rebuilt with the current registered scopes. No old on-disk SQLite
    schema is assumed. Unknown checkpoint/image versions stop, not downgrade.
    """
    require_revision(minimum_index_revision, "minimum_index_revision")
    old = decode_checkpoint(checkpoint, expected_fingerprint=expected_checkpoint_fingerprint)
    if old.index_revision < minimum_index_revision:
        raise InvalidIndexBackup("older identity authority requires reconciliation")
    candidate = IndexStore(checkpoint=old)
    try:
        new = candidate.identity_checkpoint()
        if (new.entries != old.entries or new.retired_source_ids != old.retired_source_ids
                or new.index_revision != old.index_revision + 1):
            raise InvalidIndexBackup("migration identity/revision mismatch")
        return capture_index_backup(candidate)
    finally:
        candidate.close()
