"""I05 SQLite in-memory implementation. Persistent app DB and recovery gated.
One owning thread, SQL bindings, atomic publication and stable identity during cache rebuild.
"""
import json
import sqlite3
from collections.abc import Mapping
from uuid import UUID, uuid4

from dd_viewer.shared.models.identity import RecordRef, SourceType, Fingerprint
from dd_viewer.shared.models.file_ref import FileRef, FileType, ReadStatus
from dd_viewer.shared.models.evidence import Evidence, EvidenceType
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.inventory import ScanStatus, FileKind
from dd_viewer.shared.contracts.result import RecordSnapshot
from dd_viewer.shared.contracts.query import Resolution, ResolutionKind

SUPPORTED = frozenset((FileKind.HERO_INFO, FileKind.HERO_ART, FileKind.EFFECT, FileKind.BUFF))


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


class IndexStore:
    def __init__(self):
        self._db = sqlite3.connect(":memory:")
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys=ON")
        self._db.executescript("""
        CREATE TABLE source_state(source_id TEXT PRIMARY KEY, source_revision INTEGER NOT NULL, generation INTEGER NOT NULL, stale INTEGER NOT NULL);
        CREATE TABLE identity_map(source_id TEXT NOT NULL, data_type TEXT NOT NULL, data_id TEXT NOT NULL,
            definition_context TEXT NOT NULL, record_id TEXT UNIQUE NOT NULL, tombstone INTEGER NOT NULL DEFAULT 0,
            record_revision INTEGER NOT NULL DEFAULT 0, last_payload TEXT,
            PRIMARY KEY(source_id,data_type,data_id,definition_context));
        CREATE TABLE records(record_id TEXT PRIMARY KEY REFERENCES identity_map(record_id),
            source_id TEXT NOT NULL, data_type TEXT NOT NULL, data_id TEXT NOT NULL, source_type TEXT NOT NULL,
            record_revision INTEGER NOT NULL, payload TEXT NOT NULL);
        CREATE INDEX records_lookup ON records(source_id,data_type,data_id);
        CREATE TABLE index_meta(revision INTEGER NOT NULL);
        INSERT INTO index_meta VALUES(0);
        """)

    @property
    def revision(self):
        return self._db.execute("SELECT revision FROM index_meta").fetchone()[0]

    def close(self):
        self._db.close()

    def prepare(self, scope, generation):
        """A04 sets expected generation before dispatch; never changes record snapshot."""
        if type(generation) is not int or generation < 0:
            raise ValueError("invalid generation")
        sid = str(scope.ref.source_id)
        row = self._db.execute("SELECT * FROM source_state WHERE source_id=?", (sid,)).fetchone()
        if row and (scope.ref.source_revision < row["source_revision"] or generation <= row["generation"]):
            raise ValueError("stale refresh request")
        with self._db:
            self._db.execute("INSERT INTO source_state VALUES(?,?,?,1) ON CONFLICT(source_id) DO UPDATE SET source_revision=excluded.source_revision,generation=excluded.generation,stale=1",
                (sid, scope.ref.source_revision, generation))

    def publish(self, scope, scan_report, normalized_by_path, *, cancelled=lambda: False):
        """Publish only a complete supported-scope snapshot; failure retains last good."""
        sid = str(scope.ref.source_id)
        state = self._db.execute("SELECT * FROM source_state WHERE source_id=?", (sid,)).fetchone()
        if (not state or scan_report.source_id != scope.ref.source_id
                or scan_report.expected_source_revision != scope.ref.source_revision
                or scan_report.expected_source_revision != state["source_revision"]
                or scan_report.generation != state["generation"]):
            raise ValueError("stale source revision or generation")
        if not scan_report.complete or scan_report.status is not ScanStatus.SUCCEEDED or cancelled():
            return False
        expected = {entry.ref.path: entry for entry in scan_report.entries if entry.kind in SUPPORTED}
        if set(expected) != set(normalized_by_path) or any(not r.complete for r in normalized_by_path.values()):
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
            with self._db:
                self._db.execute("DELETE FROM records WHERE source_id=?", (sid,))
                for c in candidates:
                    if cancelled():
                        raise InterruptedError("cancelled")
                    k = c.key
                    key = (sid, k.data_type, k.data_id, k.definition_context)
                    payload = _encode(c)
                    row = self._db.execute("SELECT record_id,record_revision,last_payload,tombstone FROM identity_map WHERE source_id=? AND data_type=? AND data_id=? AND definition_context=?", key).fetchone()
                    if row and row["tombstone"]:
                        raise ValueError("tombstoned identity requires explicit reconciliation")
                    rid = row["record_id"] if row else str(uuid4())
                    rev = row["record_revision"] + (row["last_payload"] != payload) if row else 0
                    self._db.execute("INSERT INTO identity_map VALUES(?,?,?,?,?,0,?,?) ON CONFLICT(source_id,data_type,data_id,definition_context) DO UPDATE SET tombstone=0,record_revision=excluded.record_revision,last_payload=excluded.last_payload",
                        (*key, rid, rev, payload))
                    self._db.execute("INSERT INTO records VALUES(?,?,?,?,?,?,?)",
                        (rid, sid, k.data_type, k.data_id, scope.ref.source_type.value, rev, payload))
                if cancelled():
                    raise InterruptedError("cancelled")
                self._db.execute("UPDATE identity_map SET tombstone=1 WHERE source_id=? AND record_id NOT IN (SELECT record_id FROM records WHERE source_id=?)", (sid, sid))
                self._db.execute("UPDATE source_state SET stale=0 WHERE source_id=?", (sid,))
                self._db.execute("UPDATE index_meta SET revision=revision+1")
            return True
        except InterruptedError:
            return False

    def _ref(self, row):
        return RecordRef(row["data_type"], UUID(row["record_id"]), row["data_id"],
            SourceType(row["source_type"]), UUID(row["source_id"]), record_revision=row["record_revision"])

    def resolve(self, data_type, data_id, source_id=None):
        if data_type not in ('combat_skill', 'skill_art', 'effect', 'buff'):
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
        if not states or any(r["stale"] for r in states):
            return Resolution(ResolutionKind.UNKNOWN, refs)
        return Resolution(ResolutionKind.EXACT if refs else ResolutionKind.MISSING, refs)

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
        actual, data, file, evidence = self._decode(row)
        stale = bool(self._db.execute("SELECT stale FROM source_state WHERE source_id=?", (str(actual.source_id),)).fetchone()[0])
        return RecordSnapshot(actual, {"fields": data["raw"]}, data["parsed"],
            metadata={"index_revision": self.revision, "stale": stale}, related_files=(file,),
            evidence=tuple(evidence(e) for e in data["evidence"]))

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
        with self._db:
            self._db.execute("DELETE FROM records")
            self._db.execute("UPDATE source_state SET stale=1")
            self._db.execute("UPDATE index_meta SET revision=revision+1")
