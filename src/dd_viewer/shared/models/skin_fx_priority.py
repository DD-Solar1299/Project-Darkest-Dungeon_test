"""HS-15 pack-priority projection; no native ordering or write authority.

Observed original paths and explicitly supplied hypothetical destinations are
distinct modes. Neither supplies verified effective membership or set integrity.
"""
from collections import defaultdict
from dataclasses import dataclass,replace
from uuid import UUID
from dd_viewer.shared.models.skin_fx import FxCatalog,FxSelection,FxProvider,FxResourceObservation,set_fx_enabled
from dd_viewer.shared.models.file_ref import ReadStatus

MAX_PRIORITY=9999 # provisional UI bound, not a game rule

@dataclass(frozen=True,slots=True)
class FxPriority:
    catalog: FxCatalog
    values: tuple[tuple[UUID,int],...]=()

def _priorities(selection,priority):
    if not isinstance(selection,FxSelection) or not isinstance(priority,FxPriority) or priority.catalog!=selection.catalog:
        raise ValueError("exact current FX context required")
    known={p.provider_id:p for p in selection.catalog.providers}
    values=dict(priority.values)
    if len(known)!=len(selection.catalog.providers) or len(values)!=len(priority.values) or not values.keys()<=known.keys() or not selection.enabled_ids<=known.keys():
        raise ValueError("ambiguous FX context")
    if any(type(v) is not int or not 0<=v<=MAX_PRIORITY for v in values.values()):
        raise ValueError("invalid pack priority")
    for p in selection.enabled:set_fx_enabled(selection,p,True)
    return known,values

def set_priority(selection,priority,provider,value):
    known,values=_priorities(selection,priority)
    if not isinstance(provider,FxProvider) or known.get(provider.provider_id)!=provider or type(value) is not int or not 0<=value<=MAX_PRIORITY:
        raise ValueError("exact provider and bounded integer required")
    values[provider.provider_id]=value
    return FxPriority(selection.catalog,tuple(sorted(values.items(),key=lambda item:str(item[0]))))

@dataclass(frozen=True,slots=True)
class FxDestination:
    provider: FxProvider
    observation: FxResourceObservation
    path: str

@dataclass(frozen=True,slots=True)
class FxClaim:
    provider: FxProvider
    observation: FxResourceObservation
    path: str
    priority: int

@dataclass(frozen=True,slots=True)
class FxPathResult:
    path: str
    claims: tuple[FxClaim,...]
    winners: tuple[FxClaim,...]
    duplicates: tuple[FxClaim,...]
    excluded: tuple[FxClaim,...]
    status: str

@dataclass(frozen=True,slots=True)
class FxPriorityResult:
    selection: FxSelection
    priority: FxPriority
    mode: str
    paths: tuple[FxPathResult,...]
    blockers: tuple[str,...]
    @property
    def merge_allowed(self):return False
    @property
    def export_allowed(self):return False

def resolve_fx_priority(selection,priority,*,destinations=None):
    known,values=_priorities(selection,priority)
    enabled=selection.enabled
    exact={(p.provider_id,o):p for p in enabled for o in p.files}
    if sum(len(p.files) for p in enabled)!=len(exact):raise ValueError("duplicate observation")
    groups=defaultdict(list)
    def add(p,o,path):
        ref=o.resource.ref
        # Reuse canonical relative path syntax; not a filesystem safety proof.
        replace(ref,path=path).require_exact()
        if ref.source_id!=p.source.source_id or ref.source!=p.source.source_type or ref.absolute_path is not None or ref.read_status is not ReadStatus.PRESENT or ref.fingerprint is None:
            raise ValueError("exact readable FX reference required")
        if not path.lower().endswith("."+o.resource.role.rsplit("_",1)[-1].lower()):
            raise ValueError("destination extension mismatch")
        groups[path.casefold()].append(FxClaim(p,o,path,values.get(p.provider_id,0)))
    if destinations is None:
        mode="OBSERVED_ORIGINAL_PATHS"
        for p in enabled:
            for o in p.files:add(p,o,o.resource.ref.path)
    else:
        mode="SUPPLIED_DESTINATIONS_ONLY"
        if not isinstance(destinations,tuple):raise ValueError("explicit destination tuple required")
        seen=set()
        for d in destinations:
            if not isinstance(d,FxDestination):raise ValueError("invalid destination")
            key=(d.provider.provider_id,d.observation)
            if exact.get(key)!=d.provider or key in seen:raise ValueError("stale or duplicate destination claim")
            seen.add(key)
            add(d.provider,d.observation,d.path)
        # No omitted enabled observation silently treated as excluded.
        if seen!=exact.keys():raise ValueError("incomplete supplied destination coverage")
    blockers=["EFFECTIVE_FX_SCOPE_UNVERIFIED","FX_SET_REFERENCES_UNVERIFIED","A14_VALIDATION_REQUIRED"]
    if mode=="OBSERVED_ORIGINAL_PATHS":blockers.append("OUTPUT_DESTINATIONS_UNVERIFIED")
    else:blockers.append("SUPPLIED_DESTINATIONS_NOT_VERIFIED")
    if selection.catalog.coverage!="COMMITTED_PATH_CANDIDATES_ONLY":blockers.append("PARTIAL_INVENTORY")
    results=[]
    def digest(c):return c.observation.resource.ref.fingerprint
    for _,claims in sorted(groups.items()):
        claims=tuple(sorted(claims,key=lambda c:(c.priority,str(c.provider.provider_id),c.observation.resource.ref.path)))
        path=min(c.path for c in claims)
        winners=duplicates=excluded=()
        if len({c.path for c in claims})!=1:
            status="CASE_VARIANT_PATH"
        elif len({c.observation.resource.role for c in claims})!=1 or len({c.provider.provider_id for c in claims})!=len(claims):
            status="AMBIGUOUS_CLAIM"
        else:
            best=tuple(c for c in claims if c.priority==claims[0].priority)
            if len({digest(c) for c in best})!=1:
                status="TIED_DIFFERENT_CONTENT"
            else:
                # Equal top bytes: all equivalent claims retained, no arbitrary
                # unique source winner. Lower same-content claims are duplicates.
                winners=best
                duplicates=tuple(c for c in claims if c not in best and digest(c)==digest(best[0]))
                excluded=tuple(c for c in claims if c not in best and digest(c)!=digest(best[0]))
                status=("SINGLE_CLAIM" if len(claims)==1 else
                    "SAME_CONTENT" if len({digest(c) for c in claims})==1 else "PRIORITY_RESOLVED")
        if not winners:blockers.append(status)
        results.append(FxPathResult(path,claims,winners,duplicates,excluded,status))
    return FxPriorityResult(selection,priority,mode,tuple(results),tuple(dict.fromkeys(blockers)))
