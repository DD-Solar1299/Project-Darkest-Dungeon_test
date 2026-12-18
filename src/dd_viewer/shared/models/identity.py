"""Pure identity contracts. IDs are supplied by the owning adapter, not inferred."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID


class SourceType(str, Enum):
    BASE_GAME = "base_game"
    LOCAL_MOD = "local_mod"
    STEAM_MOD = "steam_mod"
    USER_CUSTOM = "user_custom"
    WORKSPACE = "workspace"
    SAVE = "save"  # separate read-only scope, not a game/mod precedence entry


class SourceStatus(str, Enum):
    UNREGISTERED = "UNREGISTERED"
    CANDIDATE = "CANDIDATE"
    VALID = "VALID"
    EMPTY = "EMPTY"
    MISSING = "MISSING"
    INVALID = "INVALID"
    INACCESSIBLE = "INACCESSIBLE"
    CONFLICT = "CONFLICT"


def require_uuid(value: UUID, name: str) -> None:
    if not isinstance(value, UUID) or value.int == 0:
        raise ValueError(f"{name} requires a nonzero UUID")


def require_text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} requires nonempty text")


def require_revision(value: int, name: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} requires a nonnegative integer")


@dataclass(frozen=True, slots=True)
class SourceRef:
    source_id: UUID
    source_type: SourceType
    root_ref: UUID
    source_revision: int
    status: SourceStatus
    mod_id: str | None = None

    def __post_init__(self):
        require_uuid(self.source_id, "source_id")
        require_uuid(self.root_ref, "root_ref")
        require_revision(self.source_revision, "source_revision")
        if not isinstance(self.source_type, SourceType) or not isinstance(self.status, SourceStatus):
            raise ValueError("typed source_type and status required")
        if self.mod_id is not None:
            require_text(self.mod_id, "mod_id")


@dataclass(frozen=True, slots=True)
class RecordRef:
    entity_type: str
    record_id: UUID
    data_id: str
    source: SourceType
    source_id: UUID
    source_mod_id: str | None = None
    record_revision: int | None = None

    def __post_init__(self):
        require_text(self.entity_type, "entity_type")
        require_uuid(self.record_id, "record_id")
        require_text(self.data_id, "data_id")
        require_uuid(self.source_id, "source_id")
        if not isinstance(self.source, SourceType):
            raise ValueError("typed source required")
        if self.source_mod_id is not None:
            require_text(self.source_mod_id, "source_mod_id")
        if self.record_revision is not None:
            require_revision(self.record_revision, "record_revision")

    @property
    def data_type(self) -> str:
        return self.entity_type


@dataclass(frozen=True, slots=True)
class RecordKey:
    """Logical persistence key. Mapping to a stable RecordID is owned by I05."""
    source_id: UUID
    data_type: str
    data_id: str
    definition_context: str

    def __post_init__(self):
        require_uuid(self.source_id, "source_id")
        for name in ("data_type", "data_id", "definition_context"):
            require_text(getattr(self, name), name)


@dataclass(frozen=True, slots=True)
class RevisionContext:
    source_revision: int | None = None
    index_revision: int | None = None
    record_revision: int | None = None
    workspace_revision: int | None = None

    def __post_init__(self):
        for name in ("source_revision", "index_revision", "record_revision", "workspace_revision"):
            value = getattr(self, name)
            if value is not None:
                require_revision(value, name)


@dataclass(frozen=True, slots=True)
class Fingerprint:
    """Content digest evidence only, never identity or proof of path safety."""
    digest: str
    algorithm: str = "sha256"

    def __post_init__(self):
        if self.algorithm != "sha256" or not isinstance(self.digest, str) or len(self.digest) != 64:
            raise ValueError("SHA-256 digest required")
        if any(c not in "0123456789abcdef" for c in self.digest):
            raise ValueError("canonical lowercase hexadecimal digest required")
