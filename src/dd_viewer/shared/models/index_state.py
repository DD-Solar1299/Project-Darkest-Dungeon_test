"""Pure identity checkpoint; no persistence, path or authority in the DTO."""
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.identity import RecordKey, Fingerprint, require_uuid, require_revision


@dataclass(frozen=True, slots=True)
class IdentityEntry:
    key: RecordKey
    record_id: UUID
    record_revision: int
    payload_fingerprint: Fingerprint
    tombstone: bool

    def __post_init__(self):
        if not isinstance(self.key, RecordKey) or not isinstance(self.payload_fingerprint, Fingerprint):
            raise TypeError("typed identity key and payload fingerprint required")
        require_uuid(self.record_id, "record_id")
        require_revision(self.record_revision, "record_revision")
        if type(self.tombstone) is not bool:
            raise TypeError("typed tombstone required")


@dataclass(frozen=True, slots=True)
class IdentityCheckpoint:
    entries: tuple[IdentityEntry, ...]
    index_revision: int
    schema_version: int = 1
    retired_source_ids: tuple[UUID, ...] = ()

    def __post_init__(self):
        if type(self.schema_version) is not int or self.schema_version not in (1, 2):
            raise ValueError("unsupported identity checkpoint schema")
        require_revision(self.index_revision, "index_revision")
        rows = tuple(self.entries)
        if any(not isinstance(row, IdentityEntry) for row in rows):
            raise TypeError("typed identity entries required")
        if len({row.key for row in rows}) != len(rows) or len({row.record_id for row in rows}) != len(rows):
            raise ValueError("duplicate identity")
        retired = tuple(self.retired_source_ids)
        for sid in retired:
            require_uuid(sid, "retired_source_id")
        if len(set(retired)) != len(retired) or (retired and self.schema_version == 1):
            raise ValueError("invalid retired source identities")
        object.__setattr__(self, "retired_source_ids", tuple(sorted(retired, key=str)))
        object.__setattr__(self, "entries", rows)


from dd_viewer.shared.models.inventory import FileEntry
from dd_viewer.shared.models.parsed import ParseResult


@dataclass(frozen=True, slots=True)
class FileSnapshot:
    entry: FileEntry
    parsed: ParseResult | None
    source_revision: int
    index_revision: int
    stale: bool
