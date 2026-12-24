"""I05 SQLite implementation: in memory, or in the app data folder (``saved_store``) so that what was read
is still there after a restart. The file is a cache: it is thrown away whenever it cannot be trusted.
One owning thread, SQL bindings, atomic publication and stable identity during cache rebuild.
"""
import json
import hashlib
import logging
from pathlib import Path
import sqlite3
from contextlib import contextmanager
from collections.abc import Mapping
from uuid import UUID, uuid4

from dd_viewer.shared.models.identity import RecordRef, SourceType, Fingerprint, RecordKey, require_revision
from dd_viewer.shared.models.file_ref import FileRef, FileType, ReadStatus
from dd_viewer.shared.models.evidence import Evidence, EvidenceType
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.inventory import ScanStatus, FileKind, HashStatus, FileEntry
from dd_viewer.shared.contracts.result import RecordSnapshot
from dd_viewer.shared.contracts.query import Resolution, ResolutionKind, Query, Page, PageCursor
from dd_viewer.shared.models.index_state import IdentityEntry, IdentityCheckpoint, FileSnapshot
from dd_viewer.shared.models.hero_list import HeroFileCandidate
from dd_viewer.shared.models.parsed import ParseResult, ParseStatus, JsonObject, Node, Field, Token
from dd_viewer.backend.localization.loc2 import Loc2Error, key_hash, plain_text, read_loc2
from dd_viewer.shared.models.localization import LocalizationStatus, LocalizationEntry, LocalizationReport, LocalizationSnapshot, LocalizationSearch
from dd_viewer.shared.models.resource_metadata import ResourceFileObservation, MetadataStatus

SUPPORTED = frozenset((FileKind.HERO_INFO, FileKind.HERO_ART, FileKind.EFFECT, FileKind.BUFF, FileKind.UPGRADE, FileKind.TRINKET, FileKind.TRINKET_SET, FileKind.QUIRK_LIBRARY, FileKind.PARTY_LIBRARY, FileKind.TOWN_EVENT,
    FileKind.MONSTER_INFO, FileKind.MONSTER_ART, FileKind.DUNGEON, FileKind.DUNGEON_MASH, FileKind.DUNGEON_PROPS, FileKind.TOWN_BUILDING,
    FileKind.CURIO_LIBRARY, FileKind.CURIO_PROPS))
PARSABLE = SUPPORTED | frozenset((FileKind.DARKEST, FileKind.JSON, FileKind.MOD_METADATA, FileKind.XML))
ENTITY_TYPES = frozenset(("combat_skill", "combat_move_skill", "skill_art", "move_skill_art", "effect", "buff", "upgrade_tree", "upgrade_requirement", "weapon", "armour", "weapon_art", "armour_art", "riposte_skill", "riposte_skill_art", "hero_mode", "hero_class", "trinket", "trinket_set", "quirk", "disease", "party_definition", "town_event",
    "monster", "monster_art", "dungeon", "dungeon_mash", "dungeon_props", "town_building", "curio", "curio_prop"))


class StaleCursor(ValueError):
    pass


def _digest(value):
    return Fingerprint(hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest())


def _scope_key(scope):
    return _digest([str(scope.root), scope.root_identity, scope.exclusions, scope.context,
        str(scope.ref.root_ref), scope.ref.source_type.value, scope.ref.mod_id]).digest


def _json(value):
    if isinstance(value, Mapping):
        return {k: _json(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json(v) for v in value]
    return value


def _evidence_row(e):
    return {"span": e.span, "raw_value": _json(e.raw_value), "type": e.evidence_type.value,
        "verification": e.verification.value, "parser_version": e.parser_version,
        "confidence": e.confidence}


def _encode(candidate):
    return json.dumps({"raw": _json(candidate.raw_data), "parsed": _json(candidate.parsed_data),
        "path": candidate.file_ref.path, "file_type": candidate.file_ref.file_type.value,
        "fingerprint": candidate.file_ref.fingerprint.digest if candidate.file_ref.fingerprint else None,
        "evidence": [_evidence_row(e) for e in candidate.evidence],
        "claims": [{"target_type": c.target_type, "target_data_id": c.target_data_id,
                    "evidence": _evidence_row(c.evidence)} for c in candidate.claims]},
        ensure_ascii=False, sort_keys=True, allow_nan=False)


def _pack(value):
    if isinstance(value, JsonObject):
        return ["object", [[k, _pack(v)] for k, v in value.pairs]]
    if isinstance(value, Mapping):
        return ["map", [[k, _pack(v)] for k, v in value.items()]]
    if isinstance(value, (tuple, list)):
        return ["sequence", [_pack(v) for v in value]]
    return ["scalar", value]


def _unpack(value):
    kind, payload = value
    if kind == "object":
        return JsonObject(tuple((k, _unpack(v)) for k, v in payload))
    if kind == "map":
        return {k: _unpack(v) for k, v in payload}
    if kind == "sequence":
        return tuple(_unpack(v) for v in payload)
    if kind == "scalar":
        return payload
    raise ValueError("invalid parse cache type")


def _entry_json(entry):
    return json.dumps({"file_type": entry.ref.file_type.value, "kind": entry.kind.value,
        "context": entry.context, "size": entry.size_bytes, "mtime": entry.mtime_ns,
        "identity": entry.file_identity, "hash_status": entry.hash_status.value,
        "classifier": entry.classifier_version}, ensure_ascii=False, allow_nan=False)


def _parse_json(parsed):
    return json.dumps({"kind": parsed.kind.value, "fingerprint": parsed.fingerprint.digest if parsed.fingerprint else None,
        "version": parsed.parser_version, "status": parsed.status.value, "diagnostics": parsed.diagnostics,
        "nodes": [[node.name, node.line, [[field.name, field.line, field.column,
            [[t.raw, t.value, t.line, t.column, t.quoted] for t in field.values]] for field in node.fields]]
            for node in parsed.nodes], "structured": _pack(parsed.structured)}, ensure_ascii=False, allow_nan=False)


class SavedIndexOutdated(ValueError):
    """The saved index was made by another version of the program and is read again from the originals."""


def _remove(path):
    for name in (path, Path(str(path) + "-wal"), Path(str(path) + "-shm")):
        Path(name).unlink(missing_ok=True)


def saved_store(folder, cache_key):
    """The index kept in ``folder``. A file of another version or a damaged one is replaced by an empty index;
    when the folder cannot be used (read-only, or in use by a second window) the index lives in memory."""
    path = Path(folder) / "index.sqlite"
    log = logging.getLogger("dd_viewer")
    for _ in range(2):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            return IndexStore(path=path, cache_key=cache_key)
        except (sqlite3.OperationalError, OSError):
            log.warning("The saved index cannot be used; this run keeps it in memory", exc_info=True)
            break
        except (sqlite3.DatabaseError, SavedIndexOutdated) as error:
            log.info("The saved index is made again: %s", error)
            try:
                _remove(path)
            except OSError:
                break
    return IndexStore()


class IndexStore:
    def __init__(self, *, checkpoint: IdentityCheckpoint | None = None, path=None, cache_key=""):
        """``path``: file kept between runs (see ``saved_store``); its content is used only under the same key."""
        if checkpoint is not None and path is not None:
            raise ValueError("a saved store has its own identities")
        if checkpoint is not None and not isinstance(checkpoint, IdentityCheckpoint):
            raise TypeError("trusted internal identity checkpoint required")
        self._instance_id = uuid4()
        self._compiled = (None, {})     # (change stamp, {(source id, language): .loc2 tables})
        self._path = path
        self._discard = False
        self._db = sqlite3.connect(":memory:" if path is None else str(path), timeout=0)
        try:
            self._open(checkpoint, cache_key)
        except BaseException:
            self._db.close()
            raise

    def _open(self, checkpoint, cache_key):
        self._db.row_factory = sqlite3.Row
        self._db.create_function("dd_casefold", 1, str.casefold, deterministic=True)
        self._db.create_function("dd_hero_candidate",1,lambda path:path.rsplit("/",1)[-1][:-len(".info.darkest")],deterministic=True)
        self._db.execute("PRAGMA foreign_keys=ON")
        if self._path is not None and self._saved(cache_key):
            return
        self._db.executescript("""
        CREATE TABLE source_state(source_id TEXT PRIMARY KEY, source_revision INTEGER NOT NULL, generation INTEGER NOT NULL, stale INTEGER NOT NULL, pending INTEGER NOT NULL, scope_key TEXT NOT NULL, retired INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE retired_sources(source_id TEXT PRIMARY KEY);
        CREATE TABLE identity_map(source_id TEXT NOT NULL, data_type TEXT NOT NULL, data_id TEXT NOT NULL,
            definition_context TEXT NOT NULL, record_id TEXT UNIQUE NOT NULL, tombstone INTEGER NOT NULL DEFAULT 0,
            record_revision INTEGER NOT NULL DEFAULT 0, last_payload_digest TEXT NOT NULL,
            PRIMARY KEY(source_id,data_type,data_id,definition_context));
        CREATE TABLE records(record_id TEXT PRIMARY KEY REFERENCES identity_map(record_id),
            source_id TEXT NOT NULL, data_type TEXT NOT NULL, data_id TEXT NOT NULL, source_type TEXT NOT NULL, source_mod_id TEXT,
            record_revision INTEGER NOT NULL, payload TEXT NOT NULL);
        CREATE INDEX records_lookup ON records(source_id,data_type,data_id);
        CREATE INDEX records_page_order ON records(dd_casefold(data_id),data_id,data_type,source_id,record_id);
        CREATE TABLE files(source_id TEXT NOT NULL, path TEXT NOT NULL, source_type TEXT NOT NULL,
            source_revision INTEGER NOT NULL, fingerprint TEXT NOT NULL, entry_payload TEXT NOT NULL,
            parse_payload TEXT, raw BLOB, PRIMARY KEY(source_id,path));
        CREATE TABLE resource_files(source_id TEXT NOT NULL,path TEXT NOT NULL,status TEXT NOT NULL,metadata TEXT NOT NULL,diagnostics TEXT NOT NULL,
            PRIMARY KEY(source_id,path), FOREIGN KEY(source_id,path) REFERENCES files(source_id,path) ON DELETE CASCADE);
        CREATE TABLE localization_files(source_id TEXT NOT NULL,path TEXT NOT NULL,status TEXT NOT NULL,
            raw BLOB NOT NULL, diagnostics TEXT NOT NULL,
            PRIMARY KEY(source_id,path), FOREIGN KEY(source_id,path) REFERENCES files(source_id,path) ON DELETE CASCADE);
        CREATE TABLE localization_entries(source_id TEXT NOT NULL,path TEXT NOT NULL,language_raw TEXT NOT NULL,
            language TEXT NOT NULL, entry_key TEXT NOT NULL, occurrence INTEGER NOT NULL, text TEXT NOT NULL,span TEXT NOT NULL,
            PRIMARY KEY(source_id,path,language,entry_key,occurrence),
            FOREIGN KEY(source_id,path) REFERENCES localization_files(source_id,path) ON DELETE CASCADE);
        CREATE INDEX localization_lookup ON localization_entries(source_id,language,entry_key);
        CREATE TABLE search_values(record_id TEXT NOT NULL REFERENCES records(record_id) ON DELETE CASCADE,
            ordinal INTEGER NOT NULL,field_name TEXT NOT NULL,value TEXT NOT NULL,raw TEXT NOT NULL,span TEXT NOT NULL,
            PRIMARY KEY(record_id,ordinal));
        CREATE INDEX search_values_record ON search_values(record_id,field_name);
        CREATE TABLE claim_targets(record_id TEXT NOT NULL REFERENCES records(record_id) ON DELETE CASCADE,
            target_type TEXT NOT NULL, target_data_id TEXT NOT NULL,
            PRIMARY KEY(record_id,target_type,target_data_id));
        CREATE INDEX claims_lookup ON claim_targets(target_type,target_data_id,record_id);
        CREATE TABLE partial_files(source_id TEXT NOT NULL,path TEXT NOT NULL,diagnostics TEXT NOT NULL,
            PRIMARY KEY(source_id,path), FOREIGN KEY(source_id,path) REFERENCES files(source_id,path) ON DELETE CASCADE);
        CREATE TABLE index_meta(revision INTEGER NOT NULL);
        INSERT INTO index_meta VALUES(0);
        """)
        if self._path is not None:
            with self._db:
                self._db.execute("CREATE TABLE saved_key(value TEXT NOT NULL)")
                self._db.execute("INSERT INTO saved_key VALUES(?)", (cache_key,))
        if checkpoint is not None:
            with self._db:
                self._db.executemany("INSERT INTO identity_map VALUES(?,?,?,?,?,?,?,?)", (
                    (str(row.key.source_id), row.key.data_type, row.key.data_id, row.key.definition_context,
                     str(row.record_id), int(row.tombstone), row.record_revision, row.payload_fingerprint.digest)
                    for row in checkpoint.entries))
                self._db.executemany("INSERT INTO retired_sources VALUES(?)", ((str(sid),) for sid in checkpoint.retired_source_ids))
                self._db.execute("UPDATE index_meta SET revision=?", (checkpoint.index_revision + 1,))

    def identity_checkpoint(self):
        """Return identity mapping only; caller-owned protected persistence is still gated."""
        rows = self._db.execute("SELECT * FROM identity_map ORDER BY source_id,data_type,data_id,definition_context")
        return IdentityCheckpoint(tuple(IdentityEntry(
            RecordKey(UUID(row["source_id"]), row["data_type"], row["data_id"], row["definition_context"]),
            UUID(row["record_id"]), row["record_revision"], Fingerprint(row["last_payload_digest"]),
            bool(row["tombstone"])) for row in rows), self.revision,
            2 if self._db.execute("SELECT 1 FROM retired_sources LIMIT 1").fetchone() else 1,
            tuple(UUID(row[0]) for row in self._db.execute("SELECT source_id FROM retired_sources ORDER BY source_id")))

    @property
    def revision(self):
        return self._db.execute("SELECT revision FROM index_meta").fetchone()[0]

    @property
    def change_stamp(self):
        """Changes whenever this store is written (revision alone can repeat after a checkpoint restore)."""
        return (self.revision, self._db.total_changes)

    def _saved(self, cache_key):
        """Take over the file. True: it holds an index made by the same program; False: it is new."""
        self._db.execute("PRAGMA locking_mode=EXCLUSIVE")     # a second window of the program keeps its own in memory
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=NORMAL")
        self._db.execute("PRAGMA cache_size=-262144")
        self._db.execute("PRAGMA temp_store=MEMORY")
        self._db.execute("BEGIN IMMEDIATE")
        self._db.execute("COMMIT")
        tables = {r[0] for r in self._db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not tables:
            return False
        if "saved_key" not in tables or [r[0] for r in self._db.execute("SELECT value FROM saved_key")] != [cache_key]:
            raise SavedIndexOutdated("made by another version")
        with self._db:                       # the program ended while a source was being read: the last good rows stay
            self._db.execute("UPDATE source_state SET pending=0 WHERE pending<>0")
        return True

    def saved_sources(self):
        """{source id: (source revision, generation, stale, files)} of the sources with content in the store."""
        return {UUID(r[0]): (r[1], r[2], bool(r[3]), r[4]) for r in self._db.execute(
            "SELECT source_id,source_revision,generation,stale,(SELECT count(*) FROM files f WHERE f.source_id=s.source_id) AS n "
            "FROM source_state s WHERE retired=0") if r[4] or not r[3]}

    def distrust(self):
        """The database reported damage: do not keep the file for the next start."""
        self._discard = self._path is not None

    def close(self):
        self._db.close()
        if self._discard:
            _remove(self._path)

    @contextmanager
    def _write_transaction(self):
        """One owning connection, one transaction; never implicitly commit a nested write."""
        if self._db.in_transaction:
            raise RuntimeError("nested index write forbidden")
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            yield

    def prepare(self, scope, generation):
        """A04 sets expected generation before dispatch; never changes record snapshot."""
        if type(generation) is not int or generation < 0:
            raise ValueError("invalid generation")
        sid = str(scope.ref.source_id)
        if self._db.execute("SELECT 1 FROM retired_sources WHERE source_id=?", (sid,)).fetchone():
            raise ValueError("retired source identity")
        row = self._db.execute("SELECT * FROM source_state WHERE source_id=?", (sid,)).fetchone()
        if row and (row["retired"] or scope.ref.source_revision < row["source_revision"] or generation <= row["generation"]):
            raise ValueError("stale refresh request")
        key = _scope_key(scope)
        if row and row["source_revision"] == scope.ref.source_revision and row["scope_key"] != key:
            raise ValueError("source scope changed without revision")
        with self._write_transaction():
            self._db.execute("INSERT INTO source_state(source_id,source_revision,generation,stale,pending,scope_key) VALUES(?,?,?,1,1,?) ON CONFLICT(source_id) DO UPDATE SET source_revision=excluded.source_revision,generation=excluded.generation,stale=1,pending=1,scope_key=excluded.scope_key",
                (sid, scope.ref.source_revision, generation, key))

    def retire(self, scope, *, expected_index_revision, expected_generation):
        """Remove derived views of a deregistered scope, not original files or identity map.
        Caller must independently coordinate registration and permissions; no automatic reactivation.
        """
        require_revision(expected_index_revision, "expected_index_revision")
        require_revision(expected_generation, "expected_generation")
        sid = str(scope.ref.source_id)
        state = self._db.execute("SELECT * FROM source_state WHERE source_id=?", (sid,)).fetchone()
        if (self.revision != expected_index_revision or not state or state["retired"] or state["pending"]
            or state["generation"] != expected_generation or state["source_revision"] != scope.ref.source_revision
            or state["scope_key"] != _scope_key(scope)):
            raise ValueError("stale or busy source retirement")
        with self._write_transaction():
            self._db.execute("DELETE FROM records WHERE source_id=?", (sid,))
            self._db.execute("DELETE FROM files WHERE source_id=?", (sid,))
            self._db.execute("INSERT INTO retired_sources VALUES(?)", (sid,))
            self._db.execute("UPDATE source_state SET retired=1,stale=1,pending=0 WHERE source_id=?", (sid,))
            self._db.execute("UPDATE index_meta SET revision=revision+1")
        return self.revision

    def reconcile_retired(self, retired_source_ids, *, expected_index_revision):
        """Apply only explicit registry tombstones from a trusted caller; no A01/I11 call.
        Works even when registry changed before the first scan or after restart.
        """
        from dd_viewer.shared.models.identity import require_uuid
        require_revision(expected_index_revision, "expected_index_revision")
        if self.revision != expected_index_revision:
            raise ValueError("stale index revision")
        ids = tuple(retired_source_ids)
        for sid in ids:
            require_uuid(sid, "retired_source_id")
        new = sorted({str(sid) for sid in ids} - {r[0] for r in self._db.execute("SELECT source_id FROM retired_sources")})
        for sid in new:
            state = self._db.execute("SELECT pending FROM source_state WHERE source_id=?", (sid,)).fetchone()
            if state and state["pending"]:
                raise ValueError("source refresh pending")
        if not new:
            return self.revision
        with self._write_transaction():
            for sid in new:
                self._db.execute("DELETE FROM records WHERE source_id=?", (sid,))
                self._db.execute("DELETE FROM files WHERE source_id=?", (sid,))
                self._db.execute("INSERT INTO retired_sources VALUES(?)", (sid,))
                self._db.execute("UPDATE source_state SET retired=1,stale=1,pending=0 WHERE source_id=?", (sid,))
            self._db.execute("UPDATE index_meta SET revision=revision+1")
        return self.revision

    def abort(self, scope, generation):
        """Discard only the matching pending generation; last good rows remain stale."""
        with self._write_transaction():
            self._db.execute("UPDATE source_state SET pending=0 WHERE source_id=? AND source_revision=? AND generation=? AND scope_key=? AND pending=1",
                (str(scope.ref.source_id), scope.ref.source_revision, generation, _scope_key(scope)))

    def has_partial_files(self, source_id):
        """True when a published source still has files read only in part."""
        return self._db.execute("SELECT 1 FROM partial_files WHERE source_id=? LIMIT 1", (str(source_id),)).fetchone() is not None

    def partial_files(self, source_id):
        """Files of a published source that were read only in part: ((path, diagnostics), ...)."""
        return tuple((r[0], tuple(json.loads(r[1]))) for r in self._db.execute(
            "SELECT path,diagnostics FROM partial_files WHERE source_id=? ORDER BY path", (str(source_id),)))

    def publish(self, scope, scan_report, normalized_by_path, *, parsed_by_path=None, localization_by_path=None, resources_by_path=None, cancelled=lambda: False):
        """Publish only a complete supported-scope snapshot; failure retains last good."""
        sid = str(scope.ref.source_id)
        state = self._db.execute("SELECT * FROM source_state WHERE source_id=?", (sid,)).fetchone()
        if (not state or not state["pending"] or state["scope_key"] != _scope_key(scope) or scan_report.source_id != scope.ref.source_id
                or scan_report.expected_source_revision != scope.ref.source_revision
                or scan_report.expected_source_revision != state["source_revision"]
                or scan_report.generation != state["generation"]):
            raise ValueError("stale source revision or generation")
        expected_revision = self.revision
        if not scan_report.complete or scan_report.status is not ScanStatus.SUCCEEDED or cancelled():
            self.abort(scope, scan_report.generation)
            return False
        entries = scan_report.entries
        if len({e.ref.path.casefold() for e in entries}) != len(entries):
            raise ValueError("duplicate inventory path")
        for entry in entries:
            entry.ref.require_exact()
            if (entry.ref.source_id != scope.ref.source_id or entry.ref.source != scope.ref.source_type
                    or entry.ref.exists is not True or entry.ref.fingerprint is None
                    or entry.hash_status is not HashStatus.VERIFIED):
                raise ValueError("inventory not verified for this source")
            p = entry.ref.path.casefold()
            if any(p == x or p.startswith(x + "/") for x in scope.read_exclusions):
                raise ValueError("excluded inventory path")
        expected = {entry.ref.path: entry for entry in scan_report.entries if entry.kind in SUPPORTED}
        if set(expected) != set(normalized_by_path):
            self.abort(scope, scan_report.generation)
            return False
        # One unreadable file (or line) must not hide a whole source: publish what was read and
        # remember which files were read only in part, with their diagnostics (user decision pending, see docs).
        partial = {path: tuple(r.diagnostics) or ("incomplete",) for path, r in normalized_by_path.items() if not r.complete}
        parse_expected = {entry.ref.path: entry for entry in entries if entry.kind in PARSABLE}
        if parsed_by_path is None or set(parsed_by_path) != set(parse_expected):
            self.abort(scope, scan_report.generation)
            return False
        for path, parsed in parsed_by_path.items():
            entry = parse_expected[path]
            if not isinstance(parsed, ParseResult) or parsed.ref != entry.ref or parsed.kind != entry.kind:
                raise ValueError("parse provenance mismatch")
            if parsed.status is ParseStatus.STALE:
                self.abort(scope, scan_report.generation)
                return False
            if parsed.fingerprint is not None:
                if parsed.fingerprint != entry.ref.fingerprint or hashlib.sha256(parsed.raw).hexdigest() != parsed.fingerprint.digest:
                    self.abort(scope, scan_report.generation)
                    return False
            elif parsed.status is not ParseStatus.ERROR or parsed.raw or entry.kind in SUPPORTED:
                self.abort(scope, scan_report.generation)
                return False
        loc_expected = {entry.ref.path: entry for entry in entries if entry.kind is FileKind.LOCALIZATION}
        localization_by_path = {} if localization_by_path is None else localization_by_path
        if set(loc_expected) != set(localization_by_path):
            self.abort(scope, scan_report.generation)
            return False
        for path, report in localization_by_path.items():
            entry = loc_expected[path]
            if not isinstance(report, LocalizationReport) or report.file_ref != entry.ref:
                raise ValueError("localization provenance mismatch")
            if report.status is LocalizationStatus.STALE:
                self.abort(scope, scan_report.generation)
                return False
            if report.status not in (LocalizationStatus.OK, LocalizationStatus.UNSUPPORTED):
                # Kept as a file without entries; listed as read in part.
                partial[path] = ("localization " + report.status.value, *tuple(report.diagnostics))
            if hashlib.sha256(report.raw).hexdigest() != entry.ref.fingerprint.digest:
                self.abort(scope, scan_report.generation)
                return False
            if report.status is LocalizationStatus.UNSUPPORTED and report.entries:
                raise ValueError("unsupported localization cannot supply entries")
            if any(e.file_ref != entry.ref or e.fingerprint != entry.ref.fingerprint for e in report.entries):
                raise ValueError("localization entry provenance mismatch")
        resource_expected = {entry.ref.path: entry for entry in entries if entry.kind is FileKind.RESOURCE}
        resources_by_path = {} if resources_by_path is None else resources_by_path
        if set(resource_expected) != set(resources_by_path):
            self.abort(scope, scan_report.generation)
            return False
        for path, observed in resources_by_path.items():
            if not isinstance(observed, ResourceFileObservation) or observed.ref != resource_expected[path].ref:
                raise ValueError("resource provenance mismatch")
            if observed.status in (MetadataStatus.STALE, MetadataStatus.UNKNOWN):
                self.abort(scope, scan_report.generation)
                return False
        candidates = []
        for path, report in normalized_by_path.items():
            for c in report.candidates:
                if c.file_ref != expected[path].ref or c.key.source_id != scope.ref.source_id:
                    raise ValueError("candidate provenance mismatch")
                candidates.append(c)
        if len({c.key for c in candidates}) != len(candidates):
            raise ValueError("duplicate identity key")
        try:
            with self._write_transaction():
                # Validate again after acquiring the writer, before any destructive SQL.
                current = self._db.execute("SELECT * FROM source_state WHERE source_id=?", (sid,)).fetchone()
                if self.revision != expected_revision or current is None or tuple(current) != tuple(state):
                    raise ValueError("index publication state changed")
                # Complete verified inventory only. Keep unchanged rows; a changed
                # parser projection, provenance or search token is still a change.
                old_paths = {row[0] for row in self._db.execute(
                    "SELECT path FROM files WHERE source_id=?", (sid,))}
                new_paths = {entry.ref.path for entry in entries}
                self._db.executemany("DELETE FROM files WHERE source_id=? AND path=?",
                    ((sid, path) for path in sorted(old_paths - new_paths)))
                for entry in entries:
                    if cancelled():
                        raise InterruptedError("cancelled")
                    parsed = parsed_by_path.get(entry.ref.path)
                    self._db.execute("""INSERT INTO files VALUES(?,?,?,?,?,?,?,?)
                        ON CONFLICT(source_id,path) DO UPDATE SET
                        source_type=excluded.source_type, source_revision=excluded.source_revision,
                        fingerprint=excluded.fingerprint, entry_payload=excluded.entry_payload,
                        parse_payload=excluded.parse_payload, raw=excluded.raw
                        WHERE files.source_type IS NOT excluded.source_type
                           OR files.source_revision IS NOT excluded.source_revision
                           OR files.fingerprint IS NOT excluded.fingerprint
                           OR files.entry_payload IS NOT excluded.entry_payload
                           OR files.parse_payload IS NOT excluded.parse_payload
                           OR files.raw IS NOT excluded.raw""",
                        (sid, entry.ref.path, scope.ref.source_type.value, scope.ref.source_revision,
                         entry.ref.fingerprint.digest, _entry_json(entry),
                         _parse_json(parsed) if parsed is not None else None, parsed.raw if parsed is not None else None))
                # A file may change classification while retaining its path.
                for table, incoming in (("resource_files", resources_by_path),
                                        ("localization_files", localization_by_path)):
                    obsolete = {r[0] for r in self._db.execute(
                        f"SELECT path FROM {table} WHERE source_id=?", (sid,))} - incoming.keys()
                    self._db.executemany(f"DELETE FROM {table} WHERE source_id=? AND path=?",
                        ((sid, path) for path in sorted(obsolete)))
                for path, observed in resources_by_path.items():
                    if cancelled():
                        raise InterruptedError("cancelled")
                    self._db.execute("""INSERT INTO resource_files VALUES(?,?,?,?,?)
                        ON CONFLICT(source_id,path) DO UPDATE SET status=excluded.status,
                        metadata=excluded.metadata, diagnostics=excluded.diagnostics
                        WHERE resource_files.status IS NOT excluded.status
                           OR resource_files.metadata IS NOT excluded.metadata
                           OR resource_files.diagnostics IS NOT excluded.diagnostics""",
                        (sid, path, observed.status.value, json.dumps(_json(observed.metadata), ensure_ascii=False, allow_nan=False),
                         json.dumps(observed.diagnostics)))
                for path, report in localization_by_path.items():
                    if cancelled():
                        raise InterruptedError("cancelled")
                    self._db.execute("""INSERT INTO localization_files VALUES(?,?,?,?,?)
                        ON CONFLICT(source_id,path) DO UPDATE SET status=excluded.status,
                        raw=excluded.raw, diagnostics=excluded.diagnostics
                        WHERE localization_files.status IS NOT excluded.status
                           OR localization_files.raw IS NOT excluded.raw
                           OR localization_files.diagnostics IS NOT excluded.diagnostics""",
                        (sid, path, report.status.value, report.raw, json.dumps(report.diagnostics)))
                    wanted = tuple((sid, path, e.language_raw, e.language, e.key, e.occurrence, e.text, e.span)
                                   for e in report.entries) if report.status is LocalizationStatus.OK else ()
                    existing = tuple(tuple(r) for r in self._db.execute(
                        "SELECT * FROM localization_entries WHERE source_id=? AND path=? ORDER BY rowid", (sid, path)))
                    if existing != wanted:
                        self._db.execute("DELETE FROM localization_entries WHERE source_id=? AND path=?", (sid, path))
                        self._db.executemany("INSERT INTO localization_entries VALUES(?,?,?,?,?,?,?,?)", wanted)
                self._db.execute("DELETE FROM partial_files WHERE source_id=?", (sid,))
                self._db.executemany("INSERT INTO partial_files VALUES(?,?,?)",
                    ((sid, path, json.dumps(list(diag), ensure_ascii=False)) for path, diag in sorted(partial.items())))
                nodes_by_path = {path: {node.line: node for node in parsed.nodes} for path, parsed in parsed_by_path.items()}
                old_ids = {r[0] for r in self._db.execute("SELECT record_id FROM records WHERE source_id=?", (sid,))}
                retained = set()
                for c in candidates:
                    if cancelled():
                        raise InterruptedError("cancelled")
                    k = c.key
                    key = (sid, k.data_type, k.data_id, k.definition_context)
                    payload = _encode(c)
                    payload_digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
                    row = self._db.execute("SELECT record_id,record_revision,last_payload_digest,tombstone FROM identity_map WHERE source_id=? AND data_type=? AND data_id=? AND definition_context=?", key).fetchone()
                    if row and row["tombstone"]:
                        raise ValueError("tombstoned identity requires explicit reconciliation")
                    rid = row["record_id"] if row else str(uuid4())
                    rev = row["record_revision"] + (row["last_payload_digest"] != payload_digest) if row else 0
                    retained.add(rid)
                    if row is None or row["last_payload_digest"] != payload_digest:
                        self._db.execute("INSERT INTO identity_map VALUES(?,?,?,?,?,0,?,?) ON CONFLICT(source_id,data_type,data_id,definition_context) DO UPDATE SET tombstone=0,record_revision=excluded.record_revision,last_payload_digest=excluded.last_payload_digest",
                            (*key, rid, rev, payload_digest))
                    self._db.execute("""INSERT INTO records VALUES(?,?,?,?,?,?,?,?)
                        ON CONFLICT(record_id) DO UPDATE SET source_id=excluded.source_id,
                        data_type=excluded.data_type,data_id=excluded.data_id,source_type=excluded.source_type,
                        source_mod_id=excluded.source_mod_id,record_revision=excluded.record_revision,payload=excluded.payload
                        WHERE records.source_id IS NOT excluded.source_id
                           OR records.data_type IS NOT excluded.data_type OR records.data_id IS NOT excluded.data_id
                           OR records.source_type IS NOT excluded.source_type OR records.source_mod_id IS NOT excluded.source_mod_id
                           OR records.record_revision IS NOT excluded.record_revision OR records.payload IS NOT excluded.payload""",
                        (rid, sid, k.data_type, k.data_id, scope.ref.source_type.value, scope.ref.mod_id, rev, payload))
                    values = [(rid,0,"data_id",k.data_id,c.evidence[0].raw_value if isinstance(c.evidence[0].raw_value,str) else k.data_id,c.evidence[0].span)]
                    span = c.evidence[0].span.split(":")
                    if len(span) == 4 and span[0] == "line" and span[1].isdecimal():
                        node = nodes_by_path.get(c.file_ref.path, {}).get(int(span[1]))
                        if node is not None:
                            for field in node.fields:
                                for token in field.values:
                                    values.append((rid,len(values),"raw:" + field.name,token.value,token.raw,
                                        f"line:{token.line}:col:{token.column}"))
                    old_values = tuple(tuple(r) for r in self._db.execute(
                        "SELECT * FROM search_values WHERE record_id=? ORDER BY ordinal", (rid,)))
                    if old_values != tuple(values):
                        self._db.execute("DELETE FROM search_values WHERE record_id=?", (rid,))
                        self._db.executemany("INSERT INTO search_values VALUES(?,?,?,?,?,?)", values)
                    wanted_claims = {(rid, claim.target_type, claim.target_data_id) for claim in c.claims}
                    old_claims = {tuple(r) for r in self._db.execute(
                        "SELECT * FROM claim_targets WHERE record_id=?", (rid,))}
                    self._db.executemany("DELETE FROM claim_targets WHERE record_id=? AND target_type=? AND target_data_id=?",
                        sorted(old_claims - wanted_claims))
                    self._db.executemany("INSERT INTO claim_targets VALUES(?,?,?)", sorted(wanted_claims - old_claims))
                if cancelled():
                    raise InterruptedError("cancelled")
                # A file read only in part keeps the records it had last time (last good per file),
                # unless this read supplied them again. Its identities are never tombstoned for it.
                for path in partial:
                    retained.update(r[0] for r in self._db.execute(
                        "SELECT record_id FROM identity_map WHERE source_id=? AND tombstone=0 AND (definition_context=? OR substr(definition_context,1,?)=?)",
                        (sid, path, len(path) + 1, path + "#")) if r[0] in old_ids)
                self._db.executemany("DELETE FROM records WHERE record_id=?", ((rid,) for rid in sorted(old_ids - retained)))
                self._db.execute("UPDATE identity_map SET tombstone=1 WHERE source_id=? AND tombstone=0 AND record_id NOT IN (SELECT record_id FROM records WHERE source_id=?)", (sid, sid))
                self._db.execute("UPDATE source_state SET stale=0,pending=0 WHERE source_id=?", (sid,))
                self._db.execute("UPDATE index_meta SET revision=revision+1")
            return True
        except InterruptedError:
            self.abort(scope, scan_report.generation)
            return False
        except Exception as exc:
            # The write context has rolled back. Clear only this failed generation;
            # do not mask the original error if the abort itself cannot be saved.
            if not self._db.in_transaction:
                try:
                    self.abort(scope, scan_report.generation)
                except Exception as abort_error:
                    exc.add_note("index abort also failed: " + type(abort_error).__name__)
            raise

    def _ref(self, row):
        return RecordRef(row["data_type"], UUID(row["record_id"]), row["data_id"],
            SourceType(row["source_type"]), UUID(row["source_id"]), source_mod_id=row["source_mod_id"], record_revision=row["record_revision"])

    def resolve(self, data_type, data_id, source_id=None):
        if data_type not in ENTITY_TYPES:
            return Resolution(ResolutionKind.UNKNOWN)
        sql = "SELECT * FROM records WHERE data_type=? AND data_id=?"
        params = [data_type, data_id]
        if source_id is not None:
            sql += " AND source_id=?"
            params.append(str(source_id))
        rows = self._db.execute(sql + " ORDER BY source_id,record_id", params).fetchall()
        refs = tuple(self._ref(r) for r in rows)
        if len(refs) > 1:
            return Resolution(ResolutionKind.AMBIGUOUS, refs)
        states = self._db.execute("SELECT stale FROM source_state" + (" WHERE source_id=?" if source_id is not None else ""), (str(source_id),) if source_id is not None else ()).fetchall()
        if source_id is None or not states or any(r["stale"] for r in states):
            return Resolution(ResolutionKind.UNKNOWN, refs)
        if not refs and self.has_partial_files(source_id):
            # The name may live in a file that was read only in part: "can't tell", not "missing".
            return Resolution(ResolutionKind.UNKNOWN, refs)
        return Resolution(ResolutionKind.EXACT if refs else ResolutionKind.MISSING, refs)

    def resolve_hero_mode(self, skill, mode_id, *, expected_index_revision):
        """Internal, declared same-definition candidate only; not a generic graph edge.

        A valid_modes name is local to the hero definition file. Do not resolve
        it using global mode names or invent a mode-specific activation rule.
        """
        require_revision(expected_index_revision, "expected_index_revision")
        if self.revision != expected_index_revision:
            raise StaleCursor("relation index revision changed")
        if (not isinstance(skill, RecordRef) or skill.entity_type not in
                ("combat_skill", "combat_move_skill", "riposte_skill")
                or skill.record_revision is None or not isinstance(mode_id, str) or not mode_id.strip()):
            raise ValueError("exact skill and mode ID required")
        state, snapshot = self.exact_record_state(skill)
        if state != "EXACT" or snapshot.metadata["stale"]:
            return Resolution(ResolutionKind.UNKNOWN)
        fields = [values for name, values in snapshot.parsed_data.get("fields", ()) if name == "valid_modes"]
        if len(fields) != 1 or any(not v.strip() for v in fields[0]) or mode_id not in fields[0]:
            return Resolution(ResolutionKind.UNKNOWN)
        context = snapshot.related_files[0].path
        rows = self._db.execute(
            "SELECT r.* FROM records r JOIN identity_map i USING(record_id) "
            "WHERE r.source_id=? AND r.data_type='hero_mode' AND r.data_id=? "
            "AND i.definition_context=? ORDER BY r.record_id",
            (str(skill.source_id), mode_id, context)).fetchall()
        refs = tuple(self._ref(r) for r in rows)
        if not refs and self.has_partial_files(skill.source_id):
            return Resolution(ResolutionKind.UNKNOWN, refs)
        return Resolution(ResolutionKind.AMBIGUOUS if len(refs) > 1 else
                          ResolutionKind.EXACT if refs else ResolutionKind.MISSING, refs)

    def resolve_trinket_class(self, origin, class_id, *, expected_index_revision):
        """Internal declared class candidate; preserve existing Codex classification.

        hero_class_requirements are conditions, not generic outgoing edges.
        The existing raw declaration and exact origin are the evidence.
        """
        require_revision(expected_index_revision, "expected_index_revision")
        if self.revision != expected_index_revision:
            raise StaleCursor("relation index revision changed")
        if (not isinstance(origin, RecordRef) or origin.entity_type != "trinket"
                or origin.record_revision is None or not isinstance(class_id, str) or not class_id.strip()):
            raise ValueError("exact trinket and class ID required")
        state, snapshot = self.exact_record_state(origin)
        if state != "EXACT" or snapshot.metadata["stale"]:
            return Resolution(ResolutionKind.UNKNOWN)
        declared = snapshot.parsed_data.get("class_ids")
        if not isinstance(declared, tuple) or class_id not in declared:
            return Resolution(ResolutionKind.UNKNOWN)
        return self.resolve("hero_class", class_id, origin.source_id)

    def resolve_quirk_exclusion(self, origin, target_id, *, expected_index_revision):
        """Internal candidate lookup for the shared quirk/disease ID namespace.

        The declaration does not itself specify the target's is_disease flag.
        Do not guess its type or assert reciprocal/exclusive runtime behavior.
        """
        require_revision(expected_index_revision, "expected_index_revision")
        if self.revision != expected_index_revision:
            raise StaleCursor("relation index revision changed")
        if (not isinstance(origin, RecordRef) or origin.entity_type not in ("quirk", "disease")
                or origin.record_revision is None or not isinstance(target_id, str) or not target_id.strip()):
            raise ValueError("exact modifier and target ID required")
        state, snapshot = self.exact_record_state(origin)
        if state != "EXACT" or snapshot.metadata["stale"]:
            return Resolution(ResolutionKind.UNKNOWN)
        declared = snapshot.parsed_data.get("incompatible_ids")
        if not isinstance(declared, tuple) or target_id not in declared:
            return Resolution(ResolutionKind.UNKNOWN)
        rows = self._db.execute(
            "SELECT * FROM records WHERE source_id=? AND data_type IN ('quirk','disease') "
            "AND data_id=? ORDER BY data_type,record_id", (str(origin.source_id), target_id)).fetchall()
        refs = tuple(self._ref(row) for row in rows)
        return Resolution(ResolutionKind.AMBIGUOUS if len(refs) > 1 else
                          ResolutionKind.EXACT if refs else ResolutionKind.MISSING, refs)

    def _row(self, ref):
        row = self._db.execute("SELECT * FROM records WHERE record_id=?", (str(ref.record_id),)).fetchone()
        if not row:
            return None
        actual = self._ref(row)
        if (actual.record_id, actual.source_id, actual.source, actual.entity_type, actual.data_id) != (ref.record_id, ref.source_id, ref.source, ref.entity_type, ref.data_id):
            return None
        if ref.source_mod_id != actual.source_mod_id:
            return None
        if ref.record_revision is not None and actual.record_revision != ref.record_revision:
            return None
        return row

    def _decode(self, row):
        ref = self._ref(row)
        data = json.loads(row["payload"])
        fp = Fingerprint(data["fingerprint"]) if data["fingerprint"] else None
        f = FileRef(data["path"], file_type=FileType(data["file_type"]), source=ref.source,
            source_id=ref.source_id, exists=True, read_status=ReadStatus.PRESENT, fingerprint=fp)
        def evidence(e):
            return Evidence(ref.source_id, f, e["span"], e["raw_value"], EvidenceType(e["type"]),
                Verification(e["verification"]), e["parser_version"], e["confidence"], fp)
        return ref, data, f, evidence

    def get(self, ref):
        row = self._row(ref)
        if row is None:
            return None
        stale = bool(self._db.execute("SELECT stale FROM source_state WHERE source_id=?", (row["source_id"],)).fetchone()[0])
        return self._snapshot_from_row(row, self.revision, stale)

    def _snapshot_from_row(self, row, revision, stale):
        actual, data, file, evidence = self._decode(row)
        return RecordSnapshot(actual, {"fields": data["raw"]}, data["parsed"],
            metadata={"index_revision": revision, "stale": stale}, related_files=(file,),
            evidence=tuple(evidence(e) for e in data["evidence"]))

    def exact_record_state(self, ref):
        """Distinguish exact old snapshot, changed revision and known absence.
        No DataID fallback or source-identity substitution.
        """
        if not isinstance(ref,RecordRef) or ref.record_revision is None:
            raise ValueError("record revision required")
        row=self._db.execute("SELECT * FROM records WHERE record_id=?", (str(ref.record_id),)).fetchone()
        if row is not None:
            actual=self._ref(row)
            if (actual.entity_type,actual.data_id,actual.source,actual.source_id,actual.source_mod_id)!=(
                ref.entity_type,ref.data_id,ref.source,ref.source_id,ref.source_mod_id):
                return "MISMATCH",None
            if actual.record_revision!=ref.record_revision:
                return "STALE_REVISION",None
            return "EXACT",self.get(ref)
        state=self._db.execute("SELECT stale,pending FROM source_state WHERE source_id=?",(str(ref.source_id),)).fetchone()
        return ("MISSING" if state is not None and not state["stale"] and not state["pending"] else "UNKNOWN"),None

    def claims(self, ref):
        from dd_viewer.shared.models.normalized import ReferenceClaim
        row = self._row(ref)
        if row is None:
            return ()
        _, data, _, evidence = self._decode(row)
        return tuple(ReferenceClaim(c["target_type"], c["target_data_id"], evidence(c["evidence"])) for c in data["claims"])

    def list_refs(self, *, source_id=None, data_type=None):
        sql, params = "SELECT * FROM records WHERE 1=1", []
        for column, value in (("source_id", source_id), ("data_type", data_type)):
            if value is not None:
                sql += " AND " + column + "=?"
                params.append(str(value))
        return tuple(self._ref(row) for row in self._db.execute(sql + " ORDER BY data_type,data_id,source_id,record_id", params))

    def clear_derived(self):
        """Synthetic rebuild: preserve identity map; old cache is marked stale."""
        with self._write_transaction():
            self._db.execute("DELETE FROM records")
            self._db.execute("DELETE FROM files")
            self._db.execute("UPDATE source_state SET stale=1,pending=0")
            self._db.execute("UPDATE index_meta SET revision=revision+1")


    def claim_origins(self, target):
        """Indexed reverse candidate lookup; A08 applies the same edge policy."""
        return tuple(self._ref(row) for row in self._db.execute(
            "SELECT r.* FROM records r JOIN claim_targets c ON r.record_id=c.record_id "
            "WHERE r.source_id=? AND c.target_type=? AND c.target_data_id=? ORDER BY r.data_type,r.data_id,r.record_id",
            (str(target.source_id), target.entity_type, target.data_id)))

    def page(self, query: Query):
        """Bounded internal DataID search, not full localized search or authorization."""
        if not isinstance(query, Query):
            raise TypeError("typed Query required")
        if query.scope not in ENTITY_TYPES and query.scope != "all":
            raise ValueError("unsupported query scope")
        if set(query.filters) - {"data_id", "source_type"}:
            raise ValueError("unsupported filter")
        if any(not isinstance(v, str) for v in query.filters.values()):
            raise ValueError("filter must be text")
        if "source_type" in query.filters:
            SourceType(query.filters["source_type"])
        if query.sort not in ((), ("data_id",), ("-data_id",), ("source_type",), ("-source_type",)):
            raise ValueError("unsupported sort")
        limit = query.page_request.limit if query.page_request else 50
        if limit > 500:
            raise ValueError("page limit exceeds initial bound")
        states = {r["source_id"]: (r["source_revision"], r["generation"], r["stale"], r["pending"])
            for r in self._db.execute("SELECT * FROM source_state")}
        selected = None if query.source_filter is None else {str(s) for s in query.source_filter}
        complete = selected is not None and all(s in states and not states[s][2] for s in selected)
        scope_states = sorted((sid, states.get(sid)) for sid in (states if selected is None else selected))
        fingerprint = _digest({"instance": str(self._instance_id), "scope": query.scope, "language": query.language,
            "sources": None if selected is None else sorted(selected), "text": query.text, "filters": dict(query.filters),
            "sort": query.sort, "limit": limit, "states": scope_states})
        revision = self.revision
        cursor = query.page_request.cursor if query.page_request else None
        if cursor is not None and not cursor.matches(revision, fingerprint):
            raise StaleCursor("stale or mismatched cursor")
        # SQL literal substring and keyset page. Do not materialize all refs/payloads.
        needle = (query.text or "").casefold()
        conditions, params = (["instr(dd_casefold(data_id),?) > 0"], [needle]) if needle else (["1=1"], [])
        if query.scope != "all":
            conditions.append("data_type=?")
            params.append(query.scope)
        if selected is not None:
            if selected:
                if len(selected) > self._db.getlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER) - 16:
                    raise ValueError("source filter exceeds SQLite binding limit")
                conditions.append("source_id IN (" + ",".join("?" for _ in selected) + ")")
                params.extend(sorted(selected))
            else:
                conditions.append("1=0")
        for field in ("data_id", "source_type"):
            if field in query.filters:
                conditions.append(field + "=?")
                params.append(query.filters[field])
        where = " AND ".join(conditions)
        total = self._db.execute("SELECT COUNT(*) FROM records WHERE " + where, params).fetchone()[0] if complete else None
        source_sort=query.sort in (("source_type",),("-source_type",))
        columns = ("source_type," if source_sort else "")+"dd_casefold(data_id),data_id,data_type,source_id,record_id"
        descending = query.sort in (("-data_id",),("-source_type",))
        if cursor is not None:
            anchor = self._db.execute("SELECT * FROM records WHERE " + where + " AND record_id=?", (*params, cursor.token)).fetchone()
            if anchor is None:
                raise StaleCursor("unknown cursor position")
            where += " AND (" + columns + ") " + ("<" if descending else ">") + " ("+",".join("?" for _ in columns.split(","))+")"
            if source_sort:
                params.append(anchor["source_type"])
            params.extend((anchor["data_id"].casefold(), anchor["data_id"], anchor["data_type"], anchor["source_id"], anchor["record_id"]))
        order = ",".join(c + (" DESC" if descending else " ASC") for c in columns.split(","))
        rows = self._db.execute("SELECT * FROM records WHERE " + where + " ORDER BY " + order + " LIMIT ?", (*params, limit + 1)).fetchall()
        current = rows[:limit]
        next_cursor = PageCursor(current[-1]["record_id"], revision, fingerprint) if len(rows) > limit else None
        return Page(tuple(self._snapshot_from_row(r, revision, bool(states[r["source_id"]][2]))
                          for r in current), revision, total, next_cursor), complete



    def hero_component_record(self,file_ref,kind,data_id,context,raw_fields):
        file_ref.require_exact()
        if kind not in ("combat_skill","combat_move_skill","riposte_skill","weapon","armour","hero_mode"):
            return None
        rows=self._db.execute("SELECT r.* FROM records r JOIN identity_map m ON r.record_id=m.record_id "
            "WHERE r.source_id=? AND r.data_type=? AND r.data_id=? AND m.definition_context=?",
            (str(file_ref.source_id),kind,data_id,context)).fetchall()
        if len(rows)!=1:
            return None
        record=self.get(self._ref(rows[0]))
        if (record is None or record.metadata["stale"] or record.related_files!=(file_ref,)
                or record.raw_data.get("fields")!=raw_fields):
            return None
        return record.ref

    def hero_skill_record(self,file_ref,kind,data_id,context,raw_fields):
        if kind not in ('combat_skill','combat_move_skill','riposte_skill'):return None
        return self.hero_component_record(file_ref,kind,data_id,context,raw_fields)

    def hero_class_for_file(self,ref):
        ref.require_exact()
        rows=self._db.execute("SELECT r.* FROM records r JOIN identity_map m ON r.record_id=m.record_id "
            "WHERE r.source_id=? AND r.data_type='hero_class' AND m.definition_context=?",
            (str(ref.source_id),ref.path)).fetchall()
        if len(rows)!=1:
            return None
        record=self.get(self._ref(rows[0]))
        if record is None or record.related_files!=(ref,) or record.metadata["stale"]:
            return None
        return record

    def hero_candidate_page(self,query):
        """Bounded source-specific inventory candidates, no class identity fabrication.
        Sort and filter globally before keyset paging. Scope state binds cursor.
        """
        if not isinstance(query,Query) or query.scope!="hero_candidates" or set(query.filters)-{"reference_language"} or ("reference_language" in query.filters and (not isinstance(query.filters["reference_language"],str) or not query.filters["reference_language"].strip())) or query.source_filter is None or query.sort not in ((),("candidate_name",),("-candidate_name",)):
            raise ValueError("unsupported hero candidate query")
        limit=query.page_request.limit if query.page_request else 24
        if limit>100:
            raise ValueError("candidate page limit")
        selected=tuple(sorted(str(s) for s in query.source_filter))
        if len(selected)>self._db.getlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER)-16:
            raise ValueError("source limit")
        states={r["source_id"]:(r["source_revision"],r["generation"],r["stale"],r["pending"],r["retired"])
            for r in self._db.execute("SELECT * FROM source_state")}
        complete=all(s in states and not any(states[s][2:]) for s in selected)
        rev=self.revision
        fp=_digest({"instance":str(self._instance_id),"scope":"hero_candidates","sources":[(s,states.get(s)) for s in selected],
            "language":query.language,"filters":dict(query.filters),"text":query.text,"sort":query.sort,"limit":limit})
        cursor=query.page_request.cursor if query.page_request else None
        if cursor is not None and not cursor.matches(rev,fp):
            raise StaleCursor("stale hero candidate cursor")
        where="json_extract(entry_payload,'$.kind')='HERO_INFO' AND instr('/'||dd_casefold(path),'/heroes/')>0 AND instr(dd_casefold(path),?)>0"
        params=[(query.text or "").casefold()]
        where+=" AND source_id IN ("+",".join("?" for _ in selected)+")" if selected else " AND 1=0"
        params.extend(selected)
        total=self._db.execute("SELECT COUNT(*) FROM files WHERE "+where,params).fetchone()[0] if complete else None
        desc=query.sort==("-candidate_name",)
        # Reverse primary only; exact source/path tie-break stays ascending.
        key="dd_casefold(dd_hero_candidate(path))"
        if cursor is not None:
            try:
                source,path=json.loads(cursor.token)
                if not isinstance(source,str) or not isinstance(path,str):
                    raise ValueError("invalid anchor")
            except (ValueError,TypeError):
                raise StaleCursor("invalid candidate cursor")
            anchor=self._db.execute("SELECT path FROM files WHERE "+where+" AND source_id=? AND path=?",(*params,source,path)).fetchone()
            if anchor is None:
                raise StaleCursor("missing candidate anchor")
            label=path.rsplit("/",1)[-1][:-len(".info.darkest")].casefold()
            where+=" AND ("+key+(" < ?" if desc else " > ?")+" OR ("+key+" = ? AND (source_id,path)>(?,?)))"
            params.extend((label,label,source,path))
        rows=self._db.execute("SELECT source_id,path,source_type,source_revision,fingerprint,entry_payload FROM files WHERE "+where+
            " ORDER BY "+key+(" DESC" if desc else " ASC")+",source_id ASC,path ASC LIMIT ?",(*params,limit+1)).fetchall()
        current=rows[:limit]
        items=tuple(HeroFileCandidate(self._file_entry(row).ref,row["source_revision"],
            row["path"].rsplit("/",1)[-1][:-len(".info.darkest")],bool(states[row["source_id"]][2])) for row in current)
        next_cursor=PageCursor(json.dumps([current[-1]["source_id"],current[-1]["path"]]),rev,fp) if len(rows)>limit else None
        return Page(items,rev,total,next_cursor),complete

    def _file_entry(self, row):
        payload = json.loads(row["entry_payload"])
        ref = FileRef(row["path"], file_type=FileType(payload["file_type"]), source=SourceType(row["source_type"]),
            source_id=UUID(row["source_id"]), exists=True, read_status=ReadStatus.PRESENT,
            fingerprint=Fingerprint(row["fingerprint"]))
        return FileEntry(ref, FileKind(payload["kind"]), tuple(payload["context"]), payload["size"],
            payload["mtime"], tuple(payload["identity"]), HashStatus(payload["hash_status"]), payload["classifier"])

    def list_inventory(self, source_id):
        return tuple(self._file_entry(row) for row in self._db.execute(
            "SELECT source_id,path,source_type,fingerprint,entry_payload FROM files WHERE source_id=? ORDER BY path", (str(source_id),)))

    def inventory_children(self, scope, *, expected_index_revision, directory="", limit=100, cursor=None):
        """Immediate children of a trusted committed source, without filesystem I/O.

        Folder nodes are derived from indexed file paths, not physical directory
        observations. Empty/excluded folders are not represented.
        """
        from dd_viewer.shared.models.file_ref import _relative_path
        from dd_viewer.shared.models.source_scope import SourceScope
        from dd_viewer.backend.index.inventory_tree import (
            InventoryChild, InventoryTreeCursor, InventoryTreePage, InventoryTreeStatus,
        )

        if not isinstance(scope, SourceScope):
            raise TypeError("trusted internal source scope required")
        require_revision(expected_index_revision, "expected_index_revision")
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("invalid inventory page limit")
        if directory != "" and not _relative_path(directory):
            raise ValueError("canonical source-relative directory required")
        revision = self.revision
        if revision != expected_index_revision:
            raise StaleCursor("inventory index revision changed")
        after = ""
        if cursor is not None:
            if (not isinstance(cursor, InventoryTreeCursor)
                    or cursor.instance_id != self._instance_id
                    or cursor.source != scope.ref or cursor.index_revision != revision
                    or cursor.directory != directory):
                raise StaleCursor("inventory cursor scope or revision changed")
            if not _relative_path(cursor.after_name) or "/" in cursor.after_name:
                raise ValueError("invalid inventory cursor name")
            after = cursor.after_name

        def page(status, children=(), next_cursor=None):
            return InventoryTreePage(scope.ref, revision, directory, status, children, next_cursor)

        sid = str(scope.ref.source_id)
        state = self._db.execute("SELECT * FROM source_state WHERE source_id=?", (sid,)).fetchone()
        if state is None or state["retired"]:
            return page(InventoryTreeStatus.UNAVAILABLE)
        if state["scope_key"] != _scope_key(scope) or state["source_revision"] != scope.ref.source_revision:
            return page(InventoryTreeStatus.UNAVAILABLE)
        if state["stale"] or state["pending"]:
            return page(InventoryTreeStatus.STALE)
        prefix = directory + "/" if directory else ""
        # Binary prefix range, not LIKE: '%' and '_' are literal.
        bounds = ""
        params = [sid]
        if prefix:
            bounds = " AND path>=? AND path<?"
            params.extend((prefix, prefix[:-1] + "0"))
            if not self._db.execute("SELECT 1 FROM files WHERE source_id=?" + bounds + " LIMIT 1", params).fetchone():
                return page(InventoryTreeStatus.NOT_INDEXED)

        sql = """
            WITH tails AS (
                SELECT substr(path, ?) AS tail FROM files WHERE source_id=? """ + bounds + """
            ), names AS (
                SELECT CASE WHEN instr(tail,'/')=0 THEN tail
                            ELSE substr(tail,1,instr(tail,'/')-1) END AS name,
                       CASE WHEN instr(tail,'/')=0 THEN 0 ELSE 1 END AS is_dir
                FROM tails
            ), children AS (
                SELECT name, min(is_dir) AS low, max(is_dir) AS high
                FROM names WHERE name COLLATE BINARY > ?
                GROUP BY name ORDER BY name COLLATE BINARY LIMIT ?
            )
            SELECT c.name,c.low,c.high,f.source_id,f.path,f.source_type,f.fingerprint,f.entry_payload
            FROM children c LEFT JOIN files f
              ON c.high=0 AND f.source_id=? AND f.path=?||c.name
            ORDER BY c.name COLLATE BINARY
        """
        rows = self._db.execute(sql, (len(prefix)+1, *params, after, limit+1, sid, prefix)).fetchall()
        if any(row["low"] != row["high"] for row in rows):
            raise ValueError("ambiguous inventory file/directory collision")
        children = tuple(InventoryChild(row["name"], prefix + row["name"], bool(row["high"]),
                         None if row["high"] else self._file_entry(row)) for row in rows[:limit])
        next_cursor = (InventoryTreeCursor(self._instance_id, scope.ref, revision, directory, children[-1].name)
                       if len(rows) > limit else None)
        return page(InventoryTreeStatus.CURRENT, children, next_cursor)

    def file_snapshot(self, ref):
        ref.require_exact()
        row = self._db.execute("SELECT * FROM files WHERE source_id=? AND path=?", (str(ref.source_id), ref.path)).fetchone()
        if row is None:
            return None
        entry = self._file_entry(row)
        if ref.source != entry.ref.source or ref.fingerprint != entry.ref.fingerprint:
            return None
        parsed = None
        if row["parse_payload"] is not None:
            payload = json.loads(row["parse_payload"])
            nodes = tuple(Node(name, tuple(Field(field_name, tuple(Token(*token) for token in tokens),
                line, col) for field_name, line, col, tokens in fields), node_line)
                for name, node_line, fields in payload["nodes"])
            parsed = ParseResult(entry.ref, FileKind(payload["kind"]),
                Fingerprint(payload["fingerprint"]) if payload["fingerprint"] else None,
                payload["version"], ParseStatus(payload["status"]), row["raw"], nodes,
                _unpack(payload["structured"]), tuple(payload["diagnostics"]))
        state = self._db.execute("SELECT stale FROM source_state WHERE source_id=?", (row["source_id"],)).fetchone()
        return FileSnapshot(entry, parsed, row["source_revision"], self.revision, bool(state["stale"]))


    def audit_record_localization(self, origin, *, languages, expected_index_revision,
                                  explicit_key=None, hero=None, limit=100):
        """I06 exact source/key/language observations; not a public service.

        Bound returned occurrences, not scan cost. Full counts describe only
        observed entries; unsupported files make negative/unique results unknown.
        """
        from dd_viewer.backend.localization.key_lookup import (
            RecordKeyAudit, LanguageKeyObservation, key_candidate,
            requested_languages, observed_status,
        )
        require_revision(expected_index_revision, "expected_index_revision")
        if expected_index_revision != self.revision:
            raise StaleCursor("localization index revision changed")
        if not isinstance(origin, RecordRef) or origin.record_revision is None:
            raise ValueError("exact origin required")
        languages = requested_languages(languages)
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("occurrence limit must be 1..100")
        state, record = self.exact_record_state(origin)
        def unavailable(status, key=None, association="UNVERIFIED"):
            return RecordKeyAudit(origin, self.revision, key, association, False,
                tuple(LanguageKeyObservation(lang, status, None, None, None, None) for lang in languages))
        if state != "EXACT" or record.metadata["stale"]:
            return unavailable("STALE" if state == "STALE_REVISION" or state == "EXACT" else "UNKNOWN")
        hero_record = None
        if hero is not None:
            if not isinstance(hero, RecordRef) or hero.record_revision is None or hero.source_id != origin.source_id:
                raise ValueError("exact same-source hero required")
            hero_state, hero_record = self.exact_record_state(hero)
            if hero_state != "EXACT" or hero_record.metadata["stale"]:
                return unavailable("STALE")
        key, association = key_candidate(record, hero=hero_record, explicit_key=explicit_key)
        if key is None:
            return unavailable("UNSUPPORTED", association=association)
        sid = str(origin.source_id)
        # Inventory coverage uses committed metadata only, not source paths or raw BLOBs.
        expected = {e.ref.path for e in self.list_inventory(origin.source_id) if e.kind is FileKind.LOCALIZATION}
        reports = {row["path"]: row["status"] for row in self._db.execute(
            "SELECT path,status FROM localization_files WHERE source_id=?", (sid,))}
        complete = expected == reports.keys() and all(v == LocalizationStatus.OK.value for v in reports.values())
        results = []
        for lang in languages:
            observed = self._db.execute(
                "SELECT 1 FROM localization_entries WHERE source_id=? AND language=? LIMIT 1", (sid, lang)).fetchone() is not None
            rows = self._db.execute(
                "SELECT e.language_raw,e.language,e.entry_key,e.occurrence,e.text,e.span,"
                "f.source_id,f.path,f.source_type,f.fingerprint,f.entry_payload "
                "FROM localization_entries e JOIN files f USING(source_id,path) "
                "WHERE e.source_id=? AND e.language=? AND e.entry_key=? "
                "ORDER BY e.path,e.occurrence LIMIT ?", (sid, lang, key, limit)).fetchall()
            # Counts are exact for indexed observations, even when samples are truncated.
            count, files = self._db.execute(
                "SELECT count(*),count(DISTINCT path) FROM localization_entries "
                "WHERE source_id=? AND language=? AND entry_key=?", (sid, lang, key)).fetchone()
            empty = sum(not row[0].strip() for row in self._db.execute(
                "SELECT text FROM localization_entries WHERE source_id=? AND language=? AND entry_key=?", (sid, lang, key)))
            entries = tuple(LocalizationEntry(self._file_entry(row).ref,row["language_raw"],row["language"],
                row["entry_key"],row["occurrence"],row["text"],row["span"],Fingerprint(row["fingerprint"])) for row in rows)
            status = observed_status(count=count, files=files, empty=empty, complete=complete, language_observed=observed)
            results.append(LanguageKeyObservation(lang,status,count,empty,files,observed,entries,count>limit))
        return RecordKeyAudit(origin,self.revision,key,association,complete,tuple(results))

    def localization_texts(self, source_id, language, keys):
        """Catalog name lookup: exact committed entries for given keys in one language.

        Returns {key: (text, ...)} with every distinct text observed (several = ambiguous).
        No fallback language, no key inference; the caller owns the key convention. Keys without an
        XML entry are looked up in the source's .loc2 files, which are what the game itself reads:
        mods often ship them alone, or next to an XML table that is broken or out of date.
        """
        keys = tuple(dict.fromkeys(k for k in keys if isinstance(k, str) and k))
        out = {}
        for i in range(0, len(keys), 500):
            chunk = keys[i:i + 500]
            # "+path": without it SQLite picks the primary key for ORDER BY and scans the whole source.
            rows = self._db.execute("SELECT entry_key,text FROM localization_entries WHERE source_id=? AND language=? AND entry_key IN ("
                + ",".join("?" * len(chunk)) + ") ORDER BY +path,rowid", (str(source_id), language.casefold(), *chunk)).fetchall()
            for row in rows:
                texts = out.setdefault(row["entry_key"], ())
                if row["text"] not in texts:
                    out[row["entry_key"]] = texts + (row["text"],)
        missing = [k for k in keys if k not in out]
        compiled = self._compiled_texts(str(source_id), language.casefold()) if missing else ()
        for key in missing:
            for table in compiled:
                for found in table.get(key_hash(key), ()):
                    text = plain_text(found.raw)
                    if text not in out.get(key, ()):
                        out[key] = out.get(key, ()) + (text,)
        return out

    def _compiled_texts(self, sid, language):
        """Readable .loc2 tables of one source and language, kept until the index changes."""
        stamp = self.change_stamp
        if self._compiled[0] != stamp:
            self._compiled = (stamp, {})
        cache = self._compiled[1]
        if (sid, language) not in cache:
            tables = []
            for row in self._db.execute("SELECT path,raw FROM localization_files WHERE source_id=? AND status=? ORDER BY path",
                    (sid, LocalizationStatus.UNSUPPORTED.value)):
                name = row["path"].rsplit("/", 1)[-1].casefold()
                if name != language + ".loc2" and not name.endswith("_" + language + ".loc2"):
                    continue
                try:
                    tables.append(read_loc2(row["raw"]))
                except Loc2Error:
                    continue
            cache[(sid, language)] = tuple(tables)
        return cache[(sid, language)]

    def localization_rows(self, source_id, languages):
        """Translation table input: committed entries of one source in the given languages,
        in file/document order: (path, language, key, text)."""
        langs = tuple(dict.fromkeys(l.casefold() for l in languages if isinstance(l, str) and l))
        if not langs:
            return ()
        rows = self._db.execute("SELECT path,language,entry_key,text FROM localization_entries WHERE source_id=? AND language IN ("
            + ",".join("?" * len(langs)) + ") ORDER BY path,rowid", (str(source_id), *langs)).fetchall()
        return tuple((r["path"], r["language"], r["entry_key"], r["text"]) for r in rows)

    def localization_languages(self, source_id):
        return tuple(r[0] for r in self._db.execute(
            "SELECT DISTINCT language FROM localization_entries WHERE source_id=? ORDER BY language", (str(source_id),)))

    def localization_keys(self, source_id, language=None):
        """Every distinct entry key of one source, or of one language in it."""
        where, values = ("", ()) if language is None else (" AND language=?", (language.casefold(),))
        return {r[0] for r in self._db.execute(
            "SELECT DISTINCT entry_key FROM localization_entries WHERE source_id=?" + where, (str(source_id), *values))}

    def localization_error_paths(self, source_id):
        """Localization tables of one source that could not be read."""
        return tuple(r[0] for r in self._db.execute(
            "SELECT path FROM localization_files WHERE source_id=? AND status=? ORDER BY path",
            (str(source_id), LocalizationStatus.ERROR.value)))

    def localization_snapshot(self, source_id):
        """Read exact committed localization revision, not a fresh filesystem lookup."""
        sid = str(source_id)
        state = self._db.execute("SELECT stale FROM source_state WHERE source_id=?", (sid,)).fetchone()
        if state is None:
            return LocalizationSnapshot(source_id, self.revision, (), False, True)
        reports = []
        rows = self._db.execute("SELECT f.*, l.status AS loc_status, l.raw AS loc_raw, l.diagnostics AS loc_diagnostics "
            "FROM files f JOIN localization_files l ON f.source_id=l.source_id AND f.path=l.path "
            "WHERE f.source_id=? ORDER BY f.path", (sid,)).fetchall()
        for row in rows:
            ref = self._file_entry(row).ref
            entries = tuple(LocalizationEntry(ref, e["language_raw"], e["language"], e["entry_key"],
                e["occurrence"], e["text"], e["span"], ref.fingerprint)
                for e in self._db.execute("SELECT * FROM localization_entries WHERE source_id=? AND path=? ORDER BY rowid", (sid, row["path"])))
            reports.append(LocalizationReport(ref, LocalizationStatus(row["loc_status"]), entries, row["loc_raw"], tuple(json.loads(row["loc_diagnostics"]))))
        expected = sum(e.kind is FileKind.LOCALIZATION for e in self.list_inventory(source_id))
        stale = bool(state["stale"])
        complete = not stale and expected == len(reports) and all(r.status is LocalizationStatus.OK for r in reports)
        return LocalizationSnapshot(source_id, self.revision, tuple(reports), complete, stale)

    def search_localization(self, source_id, *, language, text="", limit=100):
        """Literal Unicode casefold lookup within one committed source/language.
        No inferred record association, FTS ranking, or complete result claim on truncation.
        """
        if not isinstance(language, str) or not language.strip() or not isinstance(text, str):
            raise ValueError("invalid localization search")
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("invalid search limit")
        snapshot = self.localization_snapshot(source_id)
        needle = text.casefold()
        found = []
        for report in snapshot.reports:
            for entry in report.entries:
                if entry.language == language.casefold() and (needle in entry.key.casefold() or needle in entry.text.casefold()):
                    found.append(entry)
                    if len(found) > limit:
                        return LocalizationSearch(tuple(found[:limit]), snapshot.index_revision, snapshot.coverage_complete, True)
        return LocalizationSearch(tuple(found), snapshot.index_revision, snapshot.coverage_complete, False)


    def audit_hero_skill_resources(self, hero, skill, *, slot, expected_index_revision):
        """Read-only internal exact art/slot/FX metadata candidates, not playback."""
        import re
        from dd_viewer.backend.resources.hero_binding import HeroResourceAudit, resource_candidates
        require_revision(expected_index_revision,"expected_index_revision")
        if self.revision != expected_index_revision:
            raise StaleCursor("resource index revision changed")
        if (not isinstance(hero,RecordRef) or hero.entity_type!="hero_class" or hero.record_revision is None
                or not isinstance(skill,RecordRef) or skill.entity_type not in ("combat_skill","combat_move_skill","riposte_skill")
                or skill.record_revision is None or skill.source_id!=hero.source_id
                or not isinstance(slot,str) or not re.fullmatch(r"[A-Z]",slot)):
            raise ValueError("exact same-source hero/skill and explicit observed slot name required")
        def result(status,art_ref=None,candidates=()):
            return HeroResourceAudit(hero,skill,self.revision,slot,art_ref,status,candidates)
        hs,h=self.exact_record_state(hero)
        ss,k=self.exact_record_state(skill)
        if hs!="EXACT" or ss!="EXACT" or h.metadata["stale"] or k.metadata["stale"]:
            return result("STALE_OR_UNKNOWN")
        if h.related_files!=k.related_files or h.parsed_data.get("class_identity")!="DOCUMENTED_PATH_WITH_INDEX":
            return result("CONTEXT_MISMATCH")
        info=h.related_files[0]
        art_path=info.path[:-len(".info.darkest")]+".art.darkest"
        sid=str(hero.source_id)
        def entry(path):
            row=self._db.execute(
                "SELECT source_id,path,source_type,fingerprint,entry_payload FROM files WHERE source_id=? AND path=?",
                (sid,path)).fetchone()
            return self._file_entry(row) if row is not None else None
        art=entry(art_path)
        if art is None:
            return result("ART_NOT_OBSERVED")
        if art.kind is not FileKind.HERO_ART:
            return result("ART_UNAVAILABLE",art.ref)
        snapshot=self.file_snapshot(art.ref)
        if snapshot is None or snapshot.stale or snapshot.parsed is None or snapshot.parsed.status is not ParseStatus.OK:
            return result("ART_UNAVAILABLE",art.ref)
        nodes=[]
        names=("combat_skill","skill") if skill.entity_type=="combat_skill" else (skill.entity_type,)
        for node in snapshot.parsed.nodes:
            if node.name not in names:
                continue
            ids=[f for f in node.fields if f.name=="id"]
            if any(t.value==skill.data_id for f in ids for t in f.values):
                if len(ids)!=1 or len(ids[0].values)!=1:
                    return result("AMBIGUOUS_ART",art.ref)
                nodes.append(node)
        if len(nodes)!=1:
            return result("AMBIGUOUS_ART" if nodes else "ART_ID_NOT_OBSERVED",art.ref)
        count=sum(len(f.values) for f in nodes[0].fields if f.name in ("anim","fx","targfx","targheadfx","targchestfx"))
        if count>128:
            return result("LIMIT",art.ref)
        cache={}
        def lookup(path):
            if path not in cache:
                e=entry(path)
                observed=self.resource_observation(e.ref) if e is not None and e.kind is FileKind.RESOURCE else None
                cache[path]=observed[0] if observed is not None and observed[1]==self.revision and not observed[2] else None
            return cache[path]
        candidates=resource_candidates(root=info.path.rsplit("/",1)[0],hero_id=hero.data_id,
            slot=slot,node=nodes[0],lookup=lookup)
        return result("CANDIDATES_OBSERVED" if candidates else "NO_SUPPORTED_DECLARATION",art.ref,candidates)

    def hero_definition_inventory(self,info_ref):
        """Exact sibling art and bounded same-context inventory, not dependency closure."""
        info_ref.require_exact()
        sid=str(info_ref.source_id)
        state=self._db.execute("SELECT * FROM source_state WHERE source_id=?",(sid,)).fetchone()
        row=self._db.execute("SELECT * FROM files WHERE source_id=? AND path=?",(sid,info_ref.path)).fetchone()
        if state is None or any(state[k] for k in ("stale","pending","retired")) or row is None or self._file_entry(row).ref!=info_ref:
            return None,(),False
        prefix=info_ref.path.rsplit("/",1)[0]+"/"
        art_path=info_ref.path[:-len(".info.darkest")]+".art.darkest"
        art=self._db.execute("SELECT * FROM files WHERE source_id=? AND path=?",(sid,art_path)).fetchone()
        refs=self._db.execute("SELECT * FROM files WHERE source_id=? AND substr(path,1,?)=? ORDER BY path LIMIT 513",(sid,len(prefix),prefix)).fetchall()
        return self._file_entry(art) if art is not None else None,tuple(self._file_entry(row).ref for row in refs[:512]),len(refs)<=512

    def hero_skin_inventory(self,source,hero_id,limit):
        """Bounded committed source-relative inventory; path observations only."""
        if type(limit) is not int or not 1<=limit<=4096 or not isinstance(hero_id,str) or not hero_id or "/" in hero_id or "\\" in hero_id:
            raise ValueError("invalid skin inventory scope")
        sid=str(source.source_id)
        state=self._db.execute("SELECT * FROM source_state WHERE source_id=?",(sid,)).fetchone()
        if state is None or any(state[k] for k in ("stale","pending","retired")) or state["source_revision"]!=source.source_revision:
            return (),False,"SOURCE_NOT_CURRENT"
        marker="/heroes/"+hero_id+"/"
        rows=self._db.execute("SELECT * FROM files WHERE source_id=? AND instr('/'||path,?)>0 ORDER BY path LIMIT ?",
            (sid,marker,limit+1)).fetchall()
        complete=len(rows)<=limit
        return tuple(self._file_entry(row).ref for row in rows[:limit]),complete,"COMMITTED_INVENTORY" if complete else "INVENTORY_LIMIT"

    def hero_image_inventory(self,info_ref):
        info_ref.require_exact()
        sid=str(info_ref.source_id)
        state=self._db.execute("SELECT * FROM source_state WHERE source_id=?",(sid,)).fetchone()
        if state is None or any(state[k] for k in ("stale","pending","retired")):
            return (),False
        row=self._db.execute("SELECT * FROM files WHERE source_id=? AND path=?",(sid,info_ref.path)).fetchone()
        if row is None or self._file_entry(row).ref!=info_ref:
            return (),False
        parent=info_ref.path.rsplit("/",1)[0]
        key=parent.rsplit("/",1)[-1]
        paths=(parent+"/"+key+"_standing.png",parent+"/"+key+"_guild_header.png",
            *(parent+"/"+key+"_"+letter+"/"+key+"_portrait_roster.png" for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
            *(parent+"/"+folder+"anim/"+key+".sprite."+pose+suffix for pose in ("idle","combat")
                for folder in ("",*(key+"_"+letter+"/" for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
                for suffix in (".skel",".atlas",".png")))
        rows=self._db.execute("SELECT * FROM files WHERE source_id=? AND path IN ("+
            ",".join("?" for _ in paths)+") ORDER BY path",(sid,*paths)).fetchall()
        items=[]
        for row in rows:
            entry=self._file_entry(row)
            if entry.kind is not FileKind.RESOURCE:
                continue
            observed=self.resource_observation(entry.ref)
            items.append((entry,observed[0] if observed is not None and not observed[2] else None))
        return tuple(items),True

    def hero_info_file(self, source_id, hero_id):
        """The one ``heroes/<id>/<id>.info.darkest`` of a source, also below a DLC folder; None when it has none."""
        tail="heroes/"+hero_id+"/"+hero_id+".info.darkest"
        rows=self._db.execute("SELECT * FROM files WHERE source_id=? AND (path=? OR substr(path,?)=?)",
            (str(source_id),tail,-len(tail)-1,"/"+tail)).fetchall()
        # The installed DLC folders are there twice (dlc/<id> and dlc/dlc/<id>): take the outer one.
        rows=sorted(rows,key=lambda row:(row["path"].count("/"),row["path"]))
        return self._file_entry(rows[0]).ref if rows else None

    def resource_entry(self, source_id, path):
        """Committed RESOURCE file at an exact source-relative path: (entry, observation|None) or None."""
        row = self._db.execute("SELECT * FROM files WHERE source_id=? AND path=?", (str(source_id), path)).fetchone()
        if row is None:
            return None
        entry = self._file_entry(row)
        if entry.kind is not FileKind.RESOURCE:
            return None
        observed = self.resource_observation(entry.ref)
        return entry, (observed[0] if observed is not None and not observed[2] else None)

    def resource_observations(self, source_id):
        """Every committed static resource observation of one source (resource browser)."""
        out = []
        for row in self._db.execute("SELECT f.source_id,f.path,f.source_type,f.fingerprint,f.entry_payload,r.status,"
                "r.metadata,r.diagnostics FROM files f JOIN resource_files r ON f.source_id=r.source_id AND f.path=r.path "
                "WHERE f.source_id=?", (str(source_id),)):
            out.append(ResourceFileObservation(self._file_entry(row).ref, MetadataStatus(row["status"]),
                json.loads(row["metadata"]), tuple(json.loads(row["diagnostics"]))))
        return tuple(out)

    def records_for_file(self, source_id, path):
        """Records parsed from one committed file, by the definition path in their payload."""
        return tuple(self._ref(row) for row in self._db.execute(
            "SELECT * FROM records WHERE source_id=? AND json_extract(payload,'$.path')=? ORDER BY data_type,data_id,record_id",
            (str(source_id), path)))

    def resource_observation(self, ref):
        ref.require_exact()
        row = self._db.execute("SELECT f.*,r.status AS resource_status,r.metadata AS resource_metadata,r.diagnostics AS resource_diagnostics "
            "FROM files f JOIN resource_files r ON f.source_id=r.source_id AND f.path=r.path WHERE f.source_id=? AND f.path=?",
            (str(ref.source_id), ref.path)).fetchone()
        if row is None:
            return None
        entry = self._file_entry(row)
        if ref.source != entry.ref.source or ref.fingerprint != entry.ref.fingerprint:
            return None
        state = self._db.execute("SELECT stale FROM source_state WHERE source_id=?", (row["source_id"],)).fetchone()
        observation = ResourceFileObservation(entry.ref, MetadataStatus(row["resource_status"]),
            json.loads(row["resource_metadata"]), tuple(json.loads(row["resource_diagnostics"])))
        return observation, self.revision, bool(state["stale"])


    def tree_requirement_page(self, tree, code=None):
        """Exact tree path/context, optional authored code; no engine binding."""
        if not isinstance(tree,RecordRef) or tree.entity_type!="upgrade_tree" or tree.record_revision is None:
            raise ValueError("exact tree required")
        state,snapshot=self.exact_record_state(tree)
        if state!="EXACT" or snapshot.metadata["stale"]:return (),False
        context=snapshot.related_files[0].path+"#tree:"+tree.data_id
        sql=("SELECT r.* FROM records r JOIN identity_map i ON r.record_id=i.record_id "
             "WHERE r.source_id=? AND r.data_type='upgrade_requirement' AND i.definition_context=?")
        args=[str(tree.source_id),context]
        if code is not None:
            sql+=" AND r.data_id=?"
            args.append(code)
        rows=self._db.execute(sql+" ORDER BY r.data_id,r.record_id LIMIT 101",args).fetchall()
        return tuple(self.get(self._ref(row)) for row in rows[:100]),len(rows)<=100

    def upgrade_requirement_candidates(self, origin, tree):
        """Exact selected tree context only. A selected candidate is not an approved game edge."""
        origin_row, tree_row = self._row(origin), self._row(tree)
        if origin_row is None or tree_row is None:
            return Resolution(ResolutionKind.UNKNOWN)
        actual_origin, actual_tree = self._ref(origin_row), self._ref(tree_row)
        if actual_origin.entity_type not in ("weapon", "armour") or actual_tree.entity_type != "upgrade_tree" or actual_origin.source_id != actual_tree.source_id:
            raise ValueError("same-source equipment and exact tree required")
        state = self._db.execute("SELECT stale FROM source_state WHERE source_id=?", (str(actual_origin.source_id),)).fetchone()
        if state is None or state["stale"]:
            return Resolution(ResolutionKind.UNKNOWN)
        claims = [c for c in self.claims(actual_origin) if c.target_type == "upgrade_requirement"]
        if len(claims) != 1:
            return Resolution(ResolutionKind.UNKNOWN)
        tree_path = json.loads(tree_row["payload"])["path"]
        context = tree_path + "#tree:" + actual_tree.data_id
        rows = self._db.execute("SELECT r.* FROM records r JOIN identity_map i ON r.record_id=i.record_id "
            "WHERE r.source_id=? AND r.data_type='upgrade_requirement' AND r.data_id=? AND i.definition_context=? ORDER BY r.record_id",
            (str(actual_tree.source_id), claims[0].target_data_id, context)).fetchall()
        candidates = tuple(self._ref(row) for row in rows)
        # Even a unique code inside a user-selected tree does not prove the equipment uses that tree.
        return Resolution(ResolutionKind.AMBIGUOUS if len(candidates) > 1 else ResolutionKind.UNKNOWN, candidates)


    def search_page(self, query, *, allowed_sources):
        """A04 query implementation; allowed_sources is a trusted caller's explicit snapshot."""
        from dd_viewer.backend.index.search import search_page
        return search_page(self, query, allowed_sources=allowed_sources)


    def refresh_plan(self, scopes):
        """Plan explicit refresh candidates after registration/restart.
        Does not access registration settings, reserve generations, publish or dispatch.
        Caller must revalidate plan/instance and active registration before submission.
        """
        from dd_viewer.shared.models.source_scope import SourceScope
        from dd_viewer.shared.models.refresh_plan import RefreshPlan, RefreshPlanItem, RefreshNeed
        scopes = tuple(scopes)
        if any(not isinstance(s,SourceScope) for s in scopes) or len({s.ref.source_id for s in scopes}) != len(scopes):
            raise ValueError("unique explicit source scopes required")
        items=[]
        for scope in scopes:
            sid = str(scope.ref.source_id)
            row = self._db.execute("SELECT * FROM source_state WHERE source_id=?", (sid,)).fetchone()
            generation = None
            if self._db.execute("SELECT 1 FROM retired_sources WHERE source_id=?", (sid,)).fetchone():
                need = RefreshNeed.RETIRED
            elif row is None:
                need,generation = RefreshNeed.NEEDS_REFRESH,0
            elif row["pending"]:
                need = RefreshNeed.BUSY
            elif scope.ref.source_revision < row["source_revision"] or (
                scope.ref.source_revision == row["source_revision"] and row["scope_key"] != _scope_key(scope)):
                need = RefreshNeed.CONFLICT
            elif row["stale"] or scope.ref.source_revision > row["source_revision"]:
                need,generation = RefreshNeed.NEEDS_REFRESH,row["generation"]+1
            else:
                need = RefreshNeed.READY
            items.append(RefreshPlanItem(scope.ref.source_id,scope.ref.source_revision,need,generation))
        return RefreshPlan(self._instance_id,self.revision,tuple(items))
