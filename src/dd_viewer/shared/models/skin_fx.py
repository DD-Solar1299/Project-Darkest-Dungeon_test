"""HS-14 exact FX provider observations and independent session intent.

No effective membership, skill/action binding, precedence, renderer, file IO,
or export authority. Source+hero root grouping is an observation convention.
"""
from dataclasses import dataclass,replace
from uuid import UUID,NAMESPACE_URL,uuid5
from dd_viewer.shared.models.identity import RecordRef,SourceRef,SourceType
from dd_viewer.shared.models.file_ref import ReadStatus
from dd_viewer.shared.models.hero_skins import SkinResourceCandidate,SkinScanResult

FX_ROLES=frozenset(("FX_SKEL","FX_ATLAS","FX_PNG"))
SHARED_FX_ROLES=frozenset("SHARED_"+r for r in FX_ROLES)

@dataclass(frozen=True,slots=True)
class FxResourceObservation:
    resource: SkinResourceCandidate
    scope: str
    candidate_id: UUID|None=None

@dataclass(frozen=True,slots=True)
class FxProvider:
    provider_id: UUID
    hero_ref: RecordRef
    source: SourceRef
    hero_folder: str
    candidate_ids: tuple[UUID,...]
    files: tuple[FxResourceObservation,...]
    origin: str
    inventory_status: str
    complete: bool
    issues: tuple[str,...]
    effective_status: str="UNKNOWN"
    binding_status: str="UNVERIFIED"
    runtime_status: str="BLOCKED_A03"
    required_status: str="UNKNOWN"

@dataclass(frozen=True,slots=True)
class FxSourceCoverage:
    source: SourceRef
    inventory_status: str
    complete: bool
    provider_count: int
    status: str

@dataclass(frozen=True,slots=True)
class FxCatalog:
    hero_ref: RecordRef
    index_revision: int
    providers: tuple[FxProvider,...]
    sources: tuple[FxSourceCoverage,...]
    coverage: str

@dataclass(frozen=True,slots=True)
class FxSelection:
    catalog: FxCatalog
    enabled_ids: frozenset[UUID]=frozenset()
    @property
    def enabled(self):
        return tuple(p for p in self.catalog.providers if p.provider_id in self.enabled_ids)
    @property
    def merge_allowed(self):return False
    @property
    def export_allowed(self):return False

def _check(resource,source,folder):
    if not isinstance(resource,SkinResourceCandidate):raise ValueError("resource required")
    ref=resource.ref
    ref.require_exact()
    if ref.source_id!=source.source_id or ref.source!=source.source_type or ref.absolute_path is not None or not ref.path.startswith(folder+"/"):
        raise ValueError("FX source or folder mismatch")
    relative=ref.path[len(folder)+1:]
    if "fx" not in relative.lower().split("/")[:-1]:
        raise ValueError("FX role/path mismatch")
    suffix={"SKEL":".skel","ATLAS":".atlas","PNG":".png"}[resource.role.rsplit("_",1)[-1]]
    if not ref.path.lower().endswith(suffix):raise ValueError("FX extension mismatch")

def _root(path,hero_id):
    marker="/heroes/"+hero_id+"/"
    canonical="/"+path
    if canonical.count(marker)!=1:raise ValueError("ambiguous FX hero folder")
    before,_,_=canonical.partition(marker)
    return (before+marker).strip("/")

def discover_fx(report):
    if not isinstance(report,SkinScanResult) or report.hero_ref.entity_type!="hero_class" or report.hero_ref.record_revision is None or type(report.index_revision) is not int or report.index_revision<0:
        raise ValueError("exact current hero scan required")
    hero=report.hero_ref
    if "/" in hero.data_id or "\\" in hero.data_id:raise ValueError("invalid hero ID")
    if len({s.source.source_id for s in report.sources})!=len(report.sources) or len({c.candidate_id for c in report.candidates})!=len(report.candidates):
        raise ValueError("ambiguous inventory")
    providers=[]
    coverage=[]
    for row in report.sources:
        groups={}
        for c in row.candidates:
            if c.target_hero!=hero or c.source!=row.source or not c.relative_folder.startswith(c.hero_folder+"/") or _root(c.relative_folder+"/x",hero.data_id)!=c.hero_folder:
                raise ValueError("candidate context mismatch")
            for r in c.files:
                if r.role not in FX_ROLES:continue
                _check(r,row.source,c.relative_folder)
                groups.setdefault(c.hero_folder,[]).append(FxResourceObservation(r,"SLOT",c.candidate_id))
        # Shared-only providers are discoverable even without a slot candidate.
        for r in row.shared_resources:
            if r.role not in SHARED_FX_ROLES:continue
            folder=_root(r.ref.path,hero.data_id)
            _check(r,row.source,folder)
            groups.setdefault(folder,[]).append(FxResourceObservation(r,"SHARED_OBSERVATION"))
        for folder,observations in sorted(groups.items()):
            files=tuple(sorted(observations,key=lambda o:(o.resource.ref.path,o.resource.role,str(o.candidate_id))))
            seen=set()
            issues=["EFFECTIVE_FILES_UNVERIFIED","SKILL_ACTION_BINDING_UNVERIFIED","REQUIRED_FX_UNVERIFIED","RUNTIME_BLOCKED_A03"]
            if not row.complete or row.inventory_status!="COMMITTED_INVENTORY":issues.append("SOURCE_INCOMPLETE")
            for o in files:
                ref=o.resource.ref
                key=ref.path.casefold()
                if key in seen:issues.append("AMBIGUOUS_FX_PATH")
                seen.add(key)
                if ref.read_status is not ReadStatus.PRESENT or ref.fingerprint is None:issues.append("UNREADABLE_OR_UNHASHED")
            # Source identity is provenance, not proof of default/custom behavior.
            origin=("BASE_GAME_SOURCE" if row.source.source_type is SourceType.BASE_GAME else
                    "HERO_SOURCE" if row.source.source_id==hero.source_id else "OTHER_SOURCE")
            provider_id=uuid5(NAMESPACE_URL,f"dd-viewer:fx:{hero.record_id}:{row.source.source_id}:{folder}")
            ids=tuple(sorted({o.candidate_id for o in files if o.candidate_id is not None},key=str))
            providers.append(FxProvider(provider_id,hero,row.source,folder,ids,files,origin,row.inventory_status,row.complete,tuple(dict.fromkeys(issues))))
        complete=row.complete and row.inventory_status=="COMMITTED_INVENTORY"
        coverage.append(FxSourceCoverage(row.source,row.inventory_status,complete,len(groups),
            "OBSERVED" if groups else "NOT_OBSERVED" if complete else "UNKNOWN"))
    return FxCatalog(hero,report.index_revision,tuple(sorted(providers,key=lambda p:(p.source.source_type.value,str(p.source.source_id),p.hero_folder))),
        tuple(sorted(coverage,key=lambda s:str(s.source.source_id))),report.coverage)

def set_fx_enabled(selection,provider,enabled):
    if not isinstance(selection,FxSelection) or type(enabled) is not bool or not isinstance(provider,FxProvider):
        raise ValueError("exact FX selection required")
    known={p.provider_id:p for p in selection.catalog.providers}
    if len(known)!=len(selection.catalog.providers) or known.get(provider.provider_id)!=provider or not selection.enabled_ids<=known.keys():
        raise ValueError("stale or ambiguous FX provider")
    if enabled and (not provider.complete or provider.inventory_status!="COMMITTED_INVENTORY" or any(i in provider.issues for i in ("AMBIGUOUS_FX_PATH","UNREADABLE_OR_UNHASHED"))):
        raise ValueError("incomplete or ambiguous provider")
    return replace(selection,enabled_ids=selection.enabled_ids|{provider.provider_id} if enabled else selection.enabled_ids-{provider.provider_id})
