"""HS-15-06 conservative FX set reference inspection.

Consumes exact priority projection and supplied source-bound reference evidence.
No inferred same-stem binding, manifest/engine decoder, path rewrite, file IO,
runtime verification or A14 authority. Even a clear supplied check is local.
"""
from dataclasses import dataclass,replace
from dd_viewer.shared.models.skin_fx import FxCatalog,FxProvider,FxResourceObservation
from dd_viewer.shared.models.skin_fx_priority import FxPriorityResult,FxDestination,resolve_fx_priority

@dataclass(frozen=True,slots=True)
class FxPageEvidence:
    declaration: str
    texture: FxResourceObservation
    destination: str
    declared_size: tuple[int,int]
    actual_size: tuple[int,int]
    region_counts: tuple[int,int,int] # within, outside, unknown

@dataclass(frozen=True,slots=True)
class FxSetEvidence:
    catalog: FxCatalog
    provider: FxProvider
    skeleton: FxResourceObservation
    skeleton_destination: str
    atlas: FxResourceObservation
    atlas_destination: str
    pages: tuple[FxPageEvidence,...]
    reference_evidence: tuple[str,...]
    status: str="UNKNOWN" # VERIFIED_INPUT requires external reference/coverage proof

@dataclass(frozen=True,slots=True)
class FxSetIssue:
    code: str
    path: str
    provider: FxProvider
    expected: FxResourceObservation
    actual: tuple=()
    detail: str=""

@dataclass(frozen=True,slots=True)
class FxSetInspection:
    priority_result: FxPriorityResult
    status: str
    inspected_sets: int
    issues: tuple[FxSetIssue,...]
    unchecked_paths: tuple[str,...]
    blockers: tuple[str,...]
    @property
    def merge_allowed(self):return False
    @property
    def export_allowed(self):return False

def _kind(observation):
    return observation.resource.role.rsplit("_",1)[-1]

def _exact_result(result):
    if not isinstance(result,FxPriorityResult):raise ValueError("exact priority projection required")
    if result.mode=="OBSERVED_ORIGINAL_PATHS":
        expected=resolve_fx_priority(result.selection,result.priority)
    elif result.mode=="SUPPLIED_DESTINATIONS_ONLY":
        destinations=tuple(FxDestination(c.provider,c.observation,c.path) for row in result.paths for c in row.claims)
        expected=resolve_fx_priority(result.selection,result.priority,destinations=destinations)
    else:raise ValueError("unknown priority mode")
    if result!=expected:raise ValueError("priority result mismatch")

def inspect_fx_sets(result,evidence=()):
    _exact_result(result)
    catalog=result.selection.catalog
    enabled={p.provider_id:p for p in result.selection.enabled}
    if not isinstance(evidence,tuple):raise ValueError("explicit evidence tuple required")
    claims={(c.provider.provider_id,c.observation):c for row in result.paths for c in row.claims}
    paths={row.path.casefold():row for row in result.paths}
    top=tuple(c for row in result.paths for c in row.winners)
    top_skeletons={(c.provider.provider_id,c.observation):c for c in top if _kind(c.observation)=="SKEL"}
    issues=[]
    covered=set()
    checked=0
    seen=set()
    def issue(code,path,provider,expected,actual=(),detail=""):
        issues.append(FxSetIssue(code,path,provider,expected,tuple(actual),detail))
    def member(ev,obs,kind,destination):
        if not isinstance(obs,FxResourceObservation) or _kind(obs)!=kind or obs not in ev.provider.files:
            raise ValueError("exact set member/role required")
        replace(obs.resource.ref,path=destination).require_exact()
        return claims.get((ev.provider.provider_id,obs))
    def dimensions(size):
        return isinstance(size,tuple) and len(size)==2 and all(type(n) is int and n>0 for n in size)
    def verify_target(ev,obs,path,claim):
        row=paths.get(path.casefold())
        if claim is None or claim.path!=path:
            issue("REFERENCE_DESTINATION_MISMATCH",path,ev.provider,obs,row.winners if row else ())
            return
        if row is None or row.path!=path:
            issue("REFERENCE_PATH_MISSING_OR_CASE_MISMATCH",path,ev.provider,obs,row.winners if row else ())
            return
        if not row.winners:
            issue("REFERENCE_WINNER_UNRESOLVED",path,ev.provider,obs,row.claims)
            return
        # Byte identity and exact role/path, not provider identity, are
        # necessary here. Cross-provider identical content is not a break.
        if any(w.observation.resource.role!=obs.resource.role or w.observation.resource.ref.fingerprint!=obs.resource.ref.fingerprint for w in row.winners):
            issue("REFERENCE_CONTENT_MISMATCH",path,ev.provider,obs,row.winners)
            return
        covered.update((w.provider.provider_id,w.observation) for w in row.winners)
    for ev in evidence:
        if not isinstance(ev,FxSetEvidence) or ev.catalog!=catalog or enabled.get(ev.provider.provider_id)!=ev.provider:
            raise ValueError("stale or mismatched FX set evidence")
        if ev.status not in ("UNKNOWN","VERIFIED_INPUT"):raise ValueError("invalid set evidence state")
        skel=member(ev,ev.skeleton,"SKEL",ev.skeleton_destination)
        atlas=member(ev,ev.atlas,"ATLAS",ev.atlas_destination)
        key=(ev.provider.provider_id,ev.skeleton)
        if key in seen:raise ValueError("duplicate skeleton evidence")
        seen.add(key)
        # Validate source evidence even if this skeleton is currently excluded.
        if not isinstance(ev.pages,tuple):raise ValueError("explicit page tuple required")
        page_names=set()
        page_claims=[]
        for page in ev.pages:
            if not isinstance(page,FxPageEvidence) or not isinstance(page.declaration,str) or not page.declaration.strip() or page.declaration in page_names:
                raise ValueError("ambiguous page declaration")
            page_names.add(page.declaration)
            texture=member(ev,page.texture,"PNG",page.destination)
            if not dimensions(page.declared_size) or not dimensions(page.actual_size) or not isinstance(page.region_counts,tuple) or len(page.region_counts)!=3 or any(type(n) is not int or n<0 for n in page.region_counts):
                raise ValueError("invalid texture evidence")
            page_claims.append((page,texture))
        if key not in top_skeletons:continue
        if ev.status!="VERIFIED_INPUT" or not ev.pages or not isinstance(ev.reference_evidence,tuple) or not ev.reference_evidence or any(not isinstance(x,str) or not x.strip() for x in ev.reference_evidence):
            issue("SET_EVIDENCE_INCOMPLETE",ev.skeleton_destination,ev.provider,ev.skeleton)
            continue
        checked+=1
        verify_target(ev,ev.skeleton,ev.skeleton_destination,skel)
        verify_target(ev,ev.atlas,ev.atlas_destination,atlas)
        for page,texture in page_claims:
            verify_target(ev,page.texture,page.destination,texture)
            if page.actual_size!=page.declared_size:
                issue("TEXTURE_SIZE_MISMATCH",page.destination,ev.provider,page.texture,detail=page.declaration)
            within,outside,unknown=page.region_counts
            if outside:issue("REGION_OUT_OF_BOUNDS",page.destination,ev.provider,page.texture,detail=f"{outside} outside")
            if unknown or not (within+outside):issue("REGION_BOUNDS_UNVERIFIED",page.destination,ev.provider,page.texture)
    # Require every winning skeleton's own evidence, even for equivalent top
    # claims; a missing reference graph cannot be inferred from byte equality.
    for key,c in top_skeletons.items():
        if key not in seen:issue("SKELETON_EVIDENCE_MISSING",c.path,c.provider,c.observation)
    unchecked=tuple(sorted({row.path for row in result.paths if not row.winners or any((w.provider.provider_id,w.observation) not in covered for w in row.winners)}))
    hard={"REFERENCE_DESTINATION_MISMATCH","REFERENCE_PATH_MISSING_OR_CASE_MISMATCH","REFERENCE_WINNER_UNRESOLVED","REFERENCE_CONTENT_MISMATCH","TEXTURE_SIZE_MISMATCH","REGION_OUT_OF_BOUNDS"}
    conflict=any(i.code in hard for i in issues) or any(not row.winners for row in result.paths)
    status=("CONFLICT" if conflict else "UNVERIFIED" if unchecked or issues or not checked else "SUPPLIED_SET_CHECK_CLEAR")
    blockers=tuple(dict.fromkeys((*result.blockers,*(i.code for i in issues),*(("FX_SET_COVERAGE_UNVERIFIED",) if unchecked or not checked else ()), "A14_VALIDATION_REQUIRED")))
    return FxSetInspection(result,status,checked,tuple(issues),unchecked,blockers)
