"""HS-18 versioned, non-authorizing skin configuration document.

A plan document records intentions and observed provenance, not file operations
or validation authority. WorkspaceFile proposal/committed snapshot reading are
pure adapters to the existing A13/I08 contracts, never a new storage engine.
"""
from dataclasses import dataclass,asdict,replace
from hashlib import sha256
import json
from uuid import UUID
from dd_viewer.shared.models.identity import (SourceRef,SourceType,SourceStatus,RecordRef,Fingerprint,
    require_uuid,require_revision)
from dd_viewer.shared.models.file_ref import _relative_path
from dd_viewer.shared.models.workspace import WorkspaceDraft,WorkspaceFile,WorkspaceSnapshot,validated_files,ORIGINAL_TYPES
from dd_viewer.shared.models.hero_skins import SkinScanResult
from dd_viewer.shared.models.skin_merge_plan import project_skin_pack
from dd_viewer.shared.models.skin_fx import discover_fx
from dd_viewer.shared.models.skin_fx_priority import MAX_PRIORITY

SCHEMA_VERSION=1
MAX_DOCUMENT_BYTES=4*1024*1024 # provisional configuration bound; no native game rule

def _uuid(v):
    if not isinstance(v,str):raise ValueError("canonical UUID text required")
    result=UUID(v)
    require_uuid(result,"identity")
    if str(result)!=v:raise ValueError("noncanonical UUID")
    return result

def _text(v,limit=256):
    if not isinstance(v,str) or not v.strip() or len(v)>limit or any(ord(x)<32 for x in v):
        raise ValueError("invalid configuration text")
    v.encode("utf-8",errors="strict")
    return v

def _bool(v):
    if type(v) is not bool:raise ValueError("boolean required")
    return v

def _path(v):
    if not _relative_path(v):raise ValueError("canonical source-relative path required")
    _text(v,4096)
    return v

def _json(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False,
        default=lambda v:str(v) if isinstance(v,UUID) else _unsupported(v)).encode("utf-8",errors="strict")

def _unsupported(v):raise TypeError("unsupported configuration value")

def _stamp(value):return sha256(_json(value)).hexdigest()

def _digest(v):
    Fingerprint(v)
    return v

def _source(s):
    if not isinstance(s,SourceRef) or s.source_type not in ORIGINAL_TYPES:
        raise ValueError("original source identity required")
    if s.mod_id is not None:_text(s.mod_id)
    return s

def _record(h):
    if not isinstance(h,RecordRef) or h.entity_type!="hero_class" or h.source not in ORIGINAL_TYPES or h.record_revision is None:
        raise ValueError("exact original hero record required")
    _text(h.data_id)
    if h.source_mod_id is not None:_text(h.source_mod_id)
    return h

def _file(ref,source):
    ref.require_exact()
    if ref.absolute_path is not None or ref.source_id!=source.source_id or ref.source!=source.source_type:
        raise ValueError("redacted exact file provenance required")
    _path(ref.path)
    return [ref.path,ref.file_type.value,ref.exists,ref.read_status.value,
        ref.fingerprint.digest if ref.fingerprint else None]

def _resources(resources,source):
    rows=[[_text(r.role),_file(r.ref,source)] for r in resources]
    return sorted(rows,key=_json)

def candidate_stamp(c):
    return _stamp([str(c.candidate_id),asdict(_record(c.target_hero)),asdict(_source(c.source)),
        _path(c.hero_folder),_path(c.relative_folder),_text(c.original_slot,64),_text(c.prefix),
        _text(c.association),_resources(c.files,c.source),
        _file(c.portrait_ref,c.source) if c.portrait_ref else None,c.portrait_status,c.observed_default])

def provider_stamp(p):
    return _stamp([str(p.provider_id),asdict(_record(p.hero_ref)),asdict(_source(p.source)),_path(p.hero_folder),
        p.complete,p.inventory_status,sorted([[o.scope,str(o.candidate_id) if o.candidate_id else None,
            o.resource.role,_file(o.resource.ref,p.source)] for o in p.files],key=_json)])

def inventory_stamp(row):
    return _stamp([asdict(_source(row.source)),row.inventory_status,row.complete,
        sorted(candidate_stamp(c) for c in row.candidates),_resources(row.shared_resources,row.source)])

@dataclass(frozen=True,slots=True)
class SavedSource:
    source: SourceRef
    stamp: str
    def __post_init__(self):
        _source(self.source)
        _digest(self.stamp)

@dataclass(frozen=True,slots=True)
class SavedCandidate:
    candidate_id: UUID
    source: SourceRef
    folder: str
    original_slot: str
    intent_index: int
    stamp: str
    selected: bool
    requested_slot: str|None
    locked: bool
    review: str
    force_paths: tuple[str,...]=()
    def __post_init__(self):
        require_uuid(self.candidate_id,"candidate")
        _source(self.source)
        _path(self.folder)
        _text(self.original_slot,64)
        require_revision(self.intent_index,"intent index")
        _digest(self.stamp)
        _bool(self.selected)
        _bool(self.locked)
        if self.requested_slot is not None:_text(self.requested_slot,64)
        if self.review not in ("AUTO","EXCLUDE","FORCE_REQUEST"):
            raise ValueError("unknown review intent")
        if self.review!="AUTO" and not self.selected:raise ValueError("review requires selection")
        if not isinstance(self.force_paths,tuple) or bool(self.force_paths)!=(self.review=="FORCE_REQUEST"):
            raise ValueError("historical force paths required only for force intent")
        for p in self.force_paths:
            _path(p)
            if not p.startswith(self.folder+"/"):raise ValueError("force path outside saved slot")
        if len({p.casefold() for p in self.force_paths})!=len(self.force_paths):
            raise ValueError("ambiguous historical force path")

@dataclass(frozen=True,slots=True)
class SavedFx:
    provider_id: UUID
    source: SourceRef
    folder: str
    stamp: str
    enabled: bool
    priority: int|None # None preserves implicit default; not game precedence
    def __post_init__(self):
        require_uuid(self.provider_id,"provider")
        _source(self.source)
        _path(self.folder)
        _digest(self.stamp)
        _bool(self.enabled)
        if self.priority is not None and (type(self.priority) is not int or not 0<=self.priority<=MAX_PRIORITY):
            raise ValueError("invalid saved pack priority")

def _unique(rows,cls,key):
    if not isinstance(rows,tuple) or any(not isinstance(r,cls) for r in rows) or len({key(r) for r in rows})!=len(rows):
        raise ValueError("invalid or duplicate configuration rows")
    return tuple(sorted(rows,key=lambda r:str(key(r))))

@dataclass(frozen=True,slots=True)
class SavedHero:
    hero: RecordRef
    index_revision: int
    sources: tuple[SavedSource,...]
    candidates: tuple[SavedCandidate,...]
    fx: tuple[SavedFx,...]
    def __post_init__(self):
        _record(self.hero)
        require_revision(self.index_revision,"index revision")
        for name,cls,key in (("sources",SavedSource,lambda r:r.source.source_id),
            ("candidates",SavedCandidate,lambda r:r.candidate_id),("fx",SavedFx,lambda r:r.provider_id)):
            object.__setattr__(self,name,_unique(getattr(self,name),cls,key))

@dataclass(frozen=True,slots=True)
class SkinConfig:
    workspace_id: UUID
    plan_id: UUID
    base_revision: int|None
    draft_generation: int
    pack_name: str
    heroes: tuple[SavedHero,...]
    schema_version: int=SCHEMA_VERSION
    def __post_init__(self):
        require_uuid(self.workspace_id,"workspace_id")
        require_uuid(self.plan_id,"plan_id")
        if self.workspace_id==self.plan_id:raise ValueError("independent configuration identity required")
        if self.base_revision is not None:require_revision(self.base_revision,"base revision")
        require_revision(self.draft_generation,"draft generation")
        _text(self.pack_name) # display name only, not output filename validation
        if type(self.schema_version) is not int or self.schema_version!=SCHEMA_VERSION:
            raise ValueError("unsupported configuration schema")
        object.__setattr__(self,"heroes",_unique(self.heroes,SavedHero,lambda r:r.hero.record_id))
        if not self.heroes or len({h.index_revision for h in self.heroes})!=1:
            raise ValueError("nonempty same-index configuration required")
        # Exact observed source revisions across hero reports. Historical
        # candidate source revisions may differ and remain reviewable.
        sources={}
        for h in self.heroes:
            for row in h.sources:
                old=sources.setdefault(row.source.source_id,row.source)
                if old!=row.source:raise ValueError("mixed observed source revisions")
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def capture_skin_config(workspace_id,plan_id,base_revision,draft_generation,pack_name,inputs):
    pack=project_skin_pack(inputs)
    heroes=[]
    for d in pack.heroes:
        inp=d.inputs
        selected={c.candidate_id:c for c in inp.selected}
        manual={s.candidate.candidate_id:s for s in inp.manual.intents}
        if len(manual)!=len(inp.manual.intents):raise ValueError("duplicate slot intent")
        reviews={r.candidate.candidate_id:r for r in d.review.rows}
        saved=[]
        for cid in sorted(set(selected)|set(manual),key=str):
            s=manual.get(cid)
            candidate=selected.get(cid) or s.candidate
            # Do not silently choose between different snapshots of one ID.
            if s and s.candidate!=candidate:raise ValueError("selected and slot history disagree; explicit resolution required")
            if candidate.target_hero!=d.hero_ref:raise ValueError("cross-hero slot history")
            review=reviews.get(cid)
            saved.append(SavedCandidate(cid,candidate.source,candidate.relative_folder,candidate.original_slot,
                s.index_revision if s else d.index_revision,candidate_stamp(candidate),cid in selected,
                s.slot if s else None,s.locked if s else False,review.intent if review else "AUTO",
                tuple(sorted(f.path for f in review.requested_files)) if review else ()))
        priorities=dict(inp.fx_priority.values)
        fx=tuple(SavedFx(p.provider_id,p.source,p.hero_folder,provider_stamp(p),
            p.provider_id in inp.fx_selection.enabled_ids,priorities.get(p.provider_id)) for p in inp.fx_selection.catalog.providers)
        sources=tuple(SavedSource(row.source,inventory_stamp(row)) for row in inp.report.sources)
        heroes.append(SavedHero(d.hero_ref,d.index_revision,sources,tuple(saved),fx))
    return SkinConfig(workspace_id,plan_id,base_revision,draft_generation,pack_name,tuple(heroes))

def encode_config(config):
    if not isinstance(config,SkinConfig):raise ValueError("typed configuration required")
    data=_json(asdict(config))
    if len(data)>MAX_DOCUMENT_BYTES:raise ValueError("configuration exceeds bounded size")
    return data

def _pairs(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate JSON key")
        result[k]=v
    return result

def _keys(cls,data):
    if not isinstance(data,dict) or set(data)!=set(cls.__dataclass_fields__):
        raise ValueError("unknown or missing configuration field")
    return dict(data)

def _array(v,decode):
    if not isinstance(v,list):raise ValueError("array required")
    return tuple(decode(row) for row in v)

def _decode_source(data):
    d=_keys(SourceRef,data)
    d.update(source_id=_uuid(d["source_id"]),root_ref=_uuid(d["root_ref"]),
        source_type=SourceType(d["source_type"]),status=SourceStatus(d["status"]))
    return SourceRef(**d)

def _decode_hero(data):
    d=_keys(RecordRef,data)
    d.update(record_id=_uuid(d["record_id"]),source_id=_uuid(d["source_id"]),source=SourceType(d["source"]))
    return RecordRef(**d)

def _decode_row(cls,data):
    d=_keys(cls,data)
    d["source"]=_decode_source(d["source"])
    if cls is SavedCandidate:
        d.update(candidate_id=_uuid(d["candidate_id"]),force_paths=_array(d["force_paths"],_path))
    elif cls is SavedFx:d["provider_id"]=_uuid(d["provider_id"])
    return cls(**d)

def _decode_saved_hero(data):
    d=_keys(SavedHero,data)
    d.update(hero=_decode_hero(d["hero"]),sources=_array(d["sources"],lambda x:_decode_row(SavedSource,x)),
        candidates=_array(d["candidates"],lambda x:_decode_row(SavedCandidate,x)),
        fx=_array(d["fx"],lambda x:_decode_row(SavedFx,x)))
    return SavedHero(**d)

@dataclass(frozen=True,slots=True)
class ConfigRead:
    status: str
    config: SkinConfig|None=None
    schema_version: int|None=None

def decode_config(data):
    if type(data) is not bytes or len(data)>MAX_DOCUMENT_BYTES:return ConfigRead("INVALID_DOCUMENT")
    try:
        obj=json.loads(data.decode("utf-8",errors="strict"),object_pairs_hook=_pairs)
        if not isinstance(obj,dict) or type(obj.get("schema_version")) is not int:return ConfigRead("INVALID_DOCUMENT")
        version=obj["schema_version"]
        if version!=SCHEMA_VERSION:return ConfigRead("UNSUPPORTED_SCHEMA",schema_version=version)
        d=_keys(SkinConfig,obj)
        d.update(workspace_id=_uuid(d["workspace_id"]),plan_id=_uuid(d["plan_id"]),heroes=_array(d["heroes"],_decode_saved_hero))
        config=SkinConfig(**d)
        # Accept only exact normalized schema bytes. No implicit migration,
        # coercion, ignored extension fields or lossy load.
        if encode_config(config)!=data:return ConfigRead("INVALID_DOCUMENT",schema_version=version)
        return ConfigRead("PARSED_RECHECK_REQUIRED",config,version)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):
        return ConfigRead("INVALID_DOCUMENT")

def config_path(plan_id):
    require_uuid(plan_id,"plan_id")
    return f"skin-plans/{plan_id}.json" # candidate Workspace-relative namespace only

def prepare_config_file(draft,config,file_id,*,expected_existing=None):
    """Propose a WorkspaceFile, not append/commit/registry or physical IO."""
    if not isinstance(draft,WorkspaceDraft) or not isinstance(config,SkinConfig) or (
        config.workspace_id,config.base_revision,config.draft_generation)!=(
        draft.workspace_id,draft.base_ref.revision if draft.base_ref else None,draft.generation):
        raise ValueError("exact Workspace draft binding required")
    require_uuid(file_id,"copy file id")
    if file_id in (config.workspace_id,config.plan_id):raise ValueError("independent file identity required")
    path=config_path(config.plan_id)
    current=next((f for f in draft.files if f.path.casefold()==path.casefold()),None)
    if current is None:
        if expected_existing is not None:raise ValueError("configuration disappeared")
    else:
        old=decode_config(current.content)
        if (current.path!=path or current.origin is not None or current.file_id!=file_id or
            not isinstance(expected_existing,Fingerprint) or expected_existing!=current.fingerprint or
            old.config is None or old.config.workspace_id!=config.workspace_id or old.config.plan_id!=config.plan_id):
            raise ValueError("existing configuration requires exact identity and fingerprint")
    proposed=WorkspaceFile(file_id,path,encode_config(config))
    validated_files(tuple(f for f in draft.files if f is not current)+(proposed,))
    return proposed

def read_committed_config(snapshot,plan_id):
    """Read immutable in-memory committed projection; no disk or registration."""
    if not isinstance(snapshot,WorkspaceSnapshot):raise ValueError("committed Workspace snapshot required")
    path=config_path(plan_id)
    current=next((f for f in snapshot.files if f.path.casefold()==path.casefold()),None)
    if current is None:return ConfigRead("NOT_FOUND")
    if current.path!=path or current.origin is not None:return ConfigRead("INVALID_DOCUMENT")
    result=decode_config(current.content)
    if result.config is not None and (result.config.workspace_id!=snapshot.ref.workspace_id or result.config.plan_id!=plan_id or
        (result.config.base_revision is not None and result.config.base_revision>=snapshot.ref.revision)):
        return ConfigRead("WORKSPACE_CONTEXT_MISMATCH")
    return result

def config_dirty(current,saved):
    if not isinstance(current,SkinConfig):raise ValueError("current configuration required")
    if saved is None:return True
    if not isinstance(saved,SkinConfig) or (current.workspace_id,current.plan_id)!=(saved.workspace_id,saved.plan_id):
        raise ValueError("same configuration baseline required")
    # Envelope advances on commit even if semantic content is unchanged.
    return replace(current,base_revision=None,draft_generation=0)!=replace(saved,base_revision=None,draft_generation=0)

@dataclass(frozen=True,slots=True)
class RestoreFinding:
    hero_id: UUID
    item_id: UUID
    kind: str
    status: str

@dataclass(frozen=True,slots=True)
class RestoreReview:
    config: SkinConfig
    reports: tuple[SkinScanResult,...]
    findings: tuple[RestoreFinding,...]
    blockers: tuple[str,...]
    status: str="RESTORE_RECHECK_REQUIRED"
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def inspect_restore(config,workspace_id,reports):
    if not isinstance(config,SkinConfig) or workspace_id!=config.workspace_id or not isinstance(reports,tuple) or any(not isinstance(r,SkinScanResult) for r in reports):
        raise ValueError("exact Workspace and explicit current scans required")
    by_hero={r.hero_ref.record_id:r for r in reports}
    if len(by_hero)!=len(reports) or len({r.index_revision for r in reports})>1:
        raise ValueError("duplicate hero or mixed index")
    findings=[]
    def add(h,item,kind,status):findings.append(RestoreFinding(h.hero.record_id,item,kind,status))
    for h in config.heroes:
        report=by_hero.get(h.hero.record_id)
        if report is None or report.hero_ref!=h.hero:
            add(h,h.hero.record_id,"HERO","HERO_NOT_IN_SCAN" if report is None else "HERO_CHANGED")
            # Preserve every saved row, never substitute by data_id.
            for item in h.candidates:add(h,item.candidate_id,"CANDIDATE","HERO_RECHECK_REQUIRED")
            for item in h.fx:add(h,item.provider_id,"FX","HERO_RECHECK_REQUIRED")
            continue
        if report.index_revision!=h.index_revision:add(h,h.hero.record_id,"HERO","INDEX_CHANGED")
        observed={r.source.source_id:r for r in report.sources}
        if len(observed)!=len(report.sources):raise ValueError("ambiguous source inventory")
        saved_sources={s.source.source_id:s for s in h.sources}
        stamps={sid:inventory_stamp(row) for sid,row in observed.items()}
        for sid in sorted(observed.keys()-saved_sources.keys(),key=str):
            add(h,sid,"SOURCE","NEW_SOURCE_RECHECK_REQUIRED")
        for s in h.sources:
            row=observed.get(s.source.source_id)
            add(h,s.source.source_id,"SOURCE","SOURCE_NOT_IN_SCAN" if row is None else
                "SOURCE_CHANGED" if row.source!=s.source or stamps[s.source.source_id]!=s.stamp else
                "INVENTORY_MATCH_AT_SCAN" if row.complete and row.inventory_status=="COMMITTED_INVENTORY" else "SOURCE_PARTIAL")
        candidates={c.candidate_id:c for c in report.candidates}
        if len(candidates)!=len(report.candidates):raise ValueError("ambiguous candidate identity")
        providers={p.provider_id:p for p in discover_fx(report).providers}
        def compare(saved,current,stamp):
            source=observed.get(saved.source.source_id)
            if source is None:return "SOURCE_NOT_IN_SCAN"
            if source.source!=saved.source:return "SOURCE_CHANGED"
            if not source.complete or source.inventory_status!="COMMITTED_INVENTORY":return "SOURCE_PARTIAL"
            if current is None:return "NOT_OBSERVED_IN_COMPLETE_SCAN"
            if current.source!=saved.source or stamp(current)!=saved.stamp:return "OBSERVATION_CHANGED"
            if saved.source.source_id not in saved_sources or stamps[saved.source.source_id]!=saved_sources[saved.source.source_id].stamp:
                return "SOURCE_INVENTORY_CHANGED"
            return "EXACT_OBSERVATION_MATCH_RECHECK"
        claims={}
        for row in h.candidates:
            current=candidates.get(row.candidate_id)
            state=compare(row,current,candidate_stamp)
            if state=="EXACT_OBSERVATION_MATCH_RECHECK" and (current.relative_folder!=row.folder or current.original_slot!=row.original_slot):
                state="SAVED_IDENTITY_MISMATCH"
            add(h,row.candidate_id,"CANDIDATE",state)
            if row.intent_index!=report.index_revision:add(h,row.candidate_id,"SLOT","INTENT_REVISION_CHANGED")
            if row.locked:add(h,row.candidate_id,"SLOT","LOCK_RECHECK_REQUIRED")
            if row.selected and row.requested_slot is not None:claims.setdefault(row.requested_slot.casefold(),[]).append(row)
            if row.review=="FORCE_REQUEST":add(h,row.candidate_id,"REVIEW","FORCE_RECONFIRM_REQUIRED")
        for group in claims.values():
            if len(group)>1:
                for row in group:add(h,row.candidate_id,"SLOT","SAVED_SLOT_CONFLICT")
        for row in h.fx:
            current=providers.get(row.provider_id)
            state=compare(row,current,provider_stamp)
            if state=="EXACT_OBSERVATION_MATCH_RECHECK" and current.hero_folder!=row.folder:
                state="SAVED_IDENTITY_MISMATCH"
            add(h,row.provider_id,"FX",state)
    return RestoreReview(config,reports,tuple(findings),("CURRENT_RULES_AND_REQUIRED_FILES_UNVERIFIED",
        "A14_REVALIDATION_REQUIRED","NO_AUTOMATIC_SUBSTITUTION","NO_FORCE_CONSENT_RESTORE"))

@dataclass(frozen=True,slots=True)
class LoadProposal:
    current: SkinConfig
    saved: SkinConfig|None
    review: RestoreReview
    confirmation_required: bool

def prepare_load(current,saved,target,reports):
    dirty=config_dirty(current,saved)
    review=inspect_restore(target,current.workspace_id,reports)
    return LoadProposal(current,saved,review,dirty)

def accept_load(proposal,current,saved,reports,*,confirmed=False):
    """Return historical configuration for review only, not live UI intents."""
    if not isinstance(proposal,LoadProposal) or type(confirmed) is not bool or prepare_load(current,saved,proposal.review.config,reports)!=proposal:
        raise ValueError("load context changed; review again")
    if proposal.confirmation_required and not confirmed:raise ValueError("discard confirmation required")
    return proposal.review
