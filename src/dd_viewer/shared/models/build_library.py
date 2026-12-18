"""A11/I11 app-only session library. No paths, game saves or calculated values."""
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.identity import RecordRef,require_uuid,require_revision
from dd_viewer.shared.models.preferences import SOURCE_TYPES
from dd_viewer.shared.models.hero_build import BuildSelection,BuildSnapshot

ROLES=("딜러","탱커(보호)","힐러","스트레스 힐러","서포터")

def label(value,max_length):
    if not isinstance(value,str) or not value.strip() or value!=value.strip() or len(value)>max_length or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("invalid bounded label")

def exact(ref,kind=None):
    if not isinstance(ref,RecordRef) or ref.record_revision is None or ref.source not in SOURCE_TYPES or (kind and ref.entity_type!=kind):
        raise ValueError("exact registered game/mod reference required")

def hero_key(ref):
    return (ref.source_id,ref.record_id,ref.entity_type,ref.data_id,ref.source,ref.source_mod_id)

@dataclass(frozen=True,slots=True)
class UserHeroMetadata:
    hero_ref: RecordRef
    primary: tuple[str,...]=()
    secondary: tuple[str,...]=()
    recommended_ranks: tuple[int,...]=()
    tags: tuple[str,...]=()

    def __post_init__(self):
        exact(self.hero_ref,"hero_class")
        for roles in (self.primary,self.secondary):
            if type(roles) is not tuple or any(not isinstance(r,str) or r not in ROLES for r in roles) or len(set(roles))!=len(roles):
                raise ValueError("known distinct roles required")
        if set(self.primary)&set(self.secondary):raise ValueError("role cannot be primary and secondary")
        if type(self.recommended_ranks) is not tuple or any(type(n) is not int or not 1<=n<=4 for n in self.recommended_ranks) or len(set(self.recommended_ranks))!=len(self.recommended_ranks):
            raise ValueError("distinct user ranks 1..4 required")
        if type(self.tags) is not tuple or len(self.tags)>64:raise ValueError("bounded tags required")
        for tag in self.tags:label(tag,64)
        if len({t.casefold() for t in self.tags})!=len(self.tags):raise ValueError("duplicate tags")

@dataclass(frozen=True,slots=True)
class ReferenceIssue:
    ref: RecordRef
    reason: str

    def __post_init__(self):
        exact(self.ref)
        label(self.reason,128)

@dataclass(frozen=True,slots=True)
class BuildDraft:
    name: str
    hero_ref: RecordRef
    selection: BuildSelection
    observed_index_revision: int
    issues: tuple[ReferenceIssue,...]=()

    def __post_init__(self):
        label(self.name,120)
        exact(self.hero_ref,"hero_class")
        require_revision(self.observed_index_revision,"observed index revision")
        if not isinstance(self.selection,BuildSelection):raise ValueError("typed build selection required")
        for ref in self.references:exact(ref)
        for ref in (self.selection.weapon,self.selection.armour,*self.selection.skill_refs,self.selection.mechanic_mode):
            if ref is not None and ref.source_id!=self.hero_ref.source_id:raise ValueError("component source mismatch")
        if type(self.issues) is not tuple or len(self.issues)>260 or any(not isinstance(i,ReferenceIssue) or i.ref not in self.references for i in self.issues):
            raise ValueError("issues must preserve selected reference")
        if len({i.ref for i in self.issues})!=len(self.issues):raise ValueError("duplicate issue")

    @property
    def references(self):
        s=self.selection
        return tuple(r for r in (self.hero_ref,s.weapon,s.armour,*s.skill_refs,*s.modifiers,s.mechanic_mode) if r is not None)

    @property
    def dependency_status(self):
        return "UNRESOLVED" if self.issues else "RECHECK_REQUIRED"

@dataclass(frozen=True,slots=True)
class BuildRecord:
    build_id: UUID
    revision: int
    draft: BuildDraft
    created_at: str
    updated_at: str
    storage_status: str="SESSION_PARTIAL"
    execution_allowed: bool=False

@dataclass(frozen=True,slots=True)
class BuildLibrary:
    revision: int=0
    records: tuple[BuildRecord,...]=()
    metadata: tuple[UserHeroMetadata,...]=()

@dataclass(frozen=True,slots=True)
class BuildReferenceCheck:
    hero_ref: RecordRef
    selection: BuildSelection
    index_revision: int
    issues: tuple[ReferenceIssue,...]
    snapshot: BuildSnapshot|None=None
    execution_allowed: bool=False
