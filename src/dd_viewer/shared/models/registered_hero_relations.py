"""HD-U02 immutable user-registered relation records, never game-derived edges."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.identity import RecordRef,require_uuid,require_revision
from dd_viewer.shared.models.build_library import exact,hero_key,label

# Provisional session cap; not a product performance acceptance threshold.
MAX_RELATIONS=1000

class RegisteredRelationKind(str,Enum):
    OFFICIAL="OFFICIAL"
    DATA="DATA"
    ANALYSIS="ANALYSIS"
    USER="USER"

def bounded_text(value,limit):
    if not isinstance(value,str) or not value.strip() or value!=value.strip() or len(value)>limit:
        raise ValueError("bounded nonempty text required")
    if any((ord(c)<32 and c!="\n") or ord(c)==127 for c in value):
        raise ValueError("invalid control character")

@dataclass(frozen=True,slots=True)
class RegisteredRelationDraft:
    first: RecordRef
    second: RecordRef
    kind: RegisteredRelationKind
    name: str
    description: str
    evidence: str
    def __post_init__(self):
        exact(self.first,"hero_class")
        exact(self.second,"hero_class")
        if hero_key(self.first)==hero_key(self.second):
            raise ValueError("distinct hero endpoints required")
        if not isinstance(self.kind,RegisteredRelationKind):
            raise ValueError("explicit registered classification required")
        label(self.name,120)
        bounded_text(self.description,2048)
        bounded_text(self.evidence,2048)
    @property
    def endpoints(self):
        return self.first,self.second
    @property
    def identity(self):
        # Preserve explicitly authored endpoint order. No inverse edge creation.
        return hero_key(self.first),hero_key(self.second),self.kind,self.name.casefold()

@dataclass(frozen=True,slots=True)
class RegisteredRelation:
    relation_id: UUID
    revision: int
    draft: RegisteredRelationDraft
    def __post_init__(self):
        require_uuid(self.relation_id,"registered relation id")
        require_revision(self.revision,"registered relation revision")
        if not isinstance(self.draft,RegisteredRelationDraft):
            raise ValueError("typed relation draft required")
    @property
    def authority(self):
        # Even OFFICIAL / DATA is a user's classification, not verified canon.
        return "USER_REGISTERED_UNVERIFIED"

@dataclass(frozen=True,slots=True)
class RegisteredRelationLibrary:
    revision: int=0
    records: tuple[RegisteredRelation,...]=()
    def __post_init__(self):
        require_revision(self.revision,"relation library revision")
        if type(self.records) is not tuple or len(self.records)>MAX_RELATIONS or any(not isinstance(r,RegisteredRelation) for r in self.records):
            raise ValueError("bounded typed relation library required")
        if len({r.relation_id for r in self.records})!=len(self.records) or len({r.draft.identity for r in self.records})!=len(self.records):
            raise ValueError("duplicate relation")

@dataclass(frozen=True,slots=True)
class RegisteredRelationItem:
    record: RegisteredRelation
    selected_endpoint: RecordRef
    other_endpoint: RecordRef
    selected_revision_status: str
    destination_status: str="RECHECK_REQUIRED"
    # No resolved navigation or proof of current destination from app storage alone.
    navigation_allowed: bool=False

@dataclass(frozen=True,slots=True)
class RegisteredRelationLookup:
    hero_ref: RecordRef
    library_revision: int
    items: tuple[RegisteredRelationItem,...]
    status: str
    storage_status: str="SESSION_ONLY"
