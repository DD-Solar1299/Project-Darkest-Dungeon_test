"""HS-07-03--07 hypothetical destination inspection, never a copy plan.

Only explicit, draft-bound rule/mapping inputs; no inferred native naming,
effective files, reference rewriting, filesystem access or A14 clearance.
"""
from collections import defaultdict
from dataclasses import dataclass,replace
from dd_viewer.shared.models.identity import SourceRef
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus
from dd_viewer.shared.models.hero_skins import SkinResourceCandidate
from dd_viewer.shared.models.skin_merge_plan import HeroMergeDraft,project_hero_merge
from dd_viewer.shared.models.skin_fx_priority import FxDestination,resolve_fx_priority
from dd_viewer.shared.models.skin_fx_sets import inspect_fx_sets

@dataclass(frozen=True,slots=True)
class DestinationRule:
    draft: HeroMergeDraft
    hero_folder: str
    prefix: str
    evidence: tuple[str,...]
    preserve_slot_relative_names: bool=False

@dataclass(frozen=True,slots=True)
class ExplicitDestination:
    source: SourceRef
    resource: SkinResourceCandidate
    path: str

@dataclass(frozen=True,slots=True)
class DestinationObservation:
    source: SourceRef
    resource: SkinResourceCandidate
    path: str|None
    scope: str
    status: str

@dataclass(frozen=True,slots=True)
class DestinationCollision:
    paths: tuple[str,...]
    claims: tuple[DestinationObservation,...]
    status: str

@dataclass(frozen=True,slots=True)
class ReferenceReview:
    source: SourceRef
    file: FileRef
    destination: str
    status: str="REFERENCE_CHANGE_REVIEW_REQUIRED"

@dataclass(frozen=True,slots=True)
class DestinationInspection:
    draft: HeroMergeDraft
    rule: DestinationRule|None
    rows: tuple[DestinationObservation,...]
    collisions: tuple[DestinationCollision,...]
    references: tuple[ReferenceReview,...]
    blockers: tuple[str,...]
    status: str="DRAFT_BLOCKED"
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def _syntax(ref,path):
    replace(ref,path=path).require_exact()
    if path.lower().rsplit(".",1)[-1]!=ref.path.lower().rsplit(".",1)[-1]:
        raise ValueError("destination extension mismatch")

def inspect_destinations(draft,*,rule=None,mappings=()):
    if not isinstance(draft,HeroMergeDraft) or project_hero_merge(draft.inputs)!=draft:
        raise ValueError("exact current merge draft required")
    if not isinstance(mappings,tuple):raise ValueError("explicit mapping tuple required")
    if rule is None and mappings:raise ValueError("explicit destination rule required")
    if rule is not None:
        if (not isinstance(rule,DestinationRule) or rule.draft!=draft or
            not isinstance(rule.evidence,tuple) or not rule.evidence or
            any(not isinstance(v,str) or not v.strip() for v in rule.evidence) or
            not isinstance(rule.prefix,str) or not rule.prefix or "/" in rule.prefix or
            not isinstance(rule.hero_folder,str) or not rule.hero_folder or
            type(rule.preserve_slot_relative_names) is not bool):
            raise ValueError("exact supplied destination rule required")
        # FileRef supplies Windows lexical checks only, not actual disk identity.
        FileRef(rule.hero_folder+"/"+rule.prefix+"A/check.png",source=draft.hero_ref.source,
            source_id=draft.hero_ref.source_id).require_exact()
        if draft.slots.draft.policy.verification!="VERIFIED" or rule.prefix!=draft.slots.draft.policy.prefix:
            raise ValueError("explicit checked slot policy/prefix required")
    candidates={r.candidate:r for r in draft.candidates}
    # All observed FX membership comes only from independent enabled requests.
    # Slot/shared FX observations in the skin draft are not extra claims.
    enabled=draft.inputs.fx_selection.enabled
    members={(p.source,o.resource):(p,o) for p in enabled for o in p.files}
    if sum(len(p.files) for p in enabled)!=len(members):raise ValueError("ambiguous FX membership")
    nonfx={(o.source,o.resource):o for o in draft.observations if o.scope in ("SLOT","SHARED_OBSERVATION")}
    if sum(o.scope in ("SLOT","SHARED_OBSERVATION") for o in draft.observations)!=len(nonfx):
        raise ValueError("ambiguous skin observations")
    supplied={}
    for m in mappings:
        if not isinstance(m,ExplicitDestination):raise ValueError("exact mapping required")
        key=(m.source,m.resource)
        if key in supplied or (key not in members and (key not in nonfx or nonfx[key].scope!="SHARED_OBSERVATION")):
            raise ValueError("stale, duplicate or non-mappable observation")
        _syntax(m.resource.ref,m.path)
        if not m.path.startswith(rule.hero_folder+"/"):raise ValueError("destination outside supplied hero root")
        supplied[key]=m.path
    rows=[]
    blockers=["EFFECTIVE_MEMBERSHIP_UNVERIFIED","DESTINATION_RULE_AUTHORITY_UNVERIFIED",
        "REFERENCE_GRAPH_UNVERIFIED","FILESYSTEM_IDENTITY_UNVERIFIED","A14_VALIDATION_REQUIRED"]
    if rule is None:blockers.append("DESTINATION_RULE_UNAVAILABLE")
    def slot_path(c,ref):
        row=candidates.get(c)
        if rule is None or not rule.preserve_slot_relative_names or row is None or row.checked_slot is None or c not in draft.review.considered:
            return None
        prefix=c.relative_folder+"/"
        if not ref.path.startswith(prefix):raise ValueError("slot observation outside exact candidate")
        path=rule.hero_folder+"/"+rule.prefix+row.checked_slot+"/"+ref.path[len(prefix):]
        _syntax(ref,path)
        return path
    def add(source,resource,path,scope,status):
        ref=resource.ref
        ref.require_exact()
        if ref.source_id!=source.source_id or ref.source!=source.source_type or ref.absolute_path is not None:
            raise ValueError("exact source-bound resource required")
        if ref.read_status is not ReadStatus.PRESENT or ref.fingerprint is None:
            blockers.append("UNREADABLE_OR_UNHASHED")
            path=None
            status="UNREADABLE_OR_UNHASHED"
        if path is None:blockers.append("DESTINATION_UNRESOLVED")
        rows.append(DestinationObservation(source,resource,path,scope,status if path is not None else "DESTINATION_UNRESOLVED" if status!="UNREADABLE_OR_UNHASHED" else status))
    for key,o in nonfx.items():
        path=slot_path(o.candidate,o.resource.ref) if o.scope=="SLOT" else supplied.get(key)
        add(o.source,o.resource,path,o.scope,"HYPOTHETICAL_DESTINATION")
    # Slot-local FX must also respect the checked slot folder. Shared FX may
    # use an explicit mapping. Neither automatically follows skin selection.
    fx_dest=[]
    for key,(p,o) in members.items():
        path=supplied.get(key)
        if o.candidate_id is not None:
            candidate=next((c for c in candidates if c.candidate_id==o.candidate_id and c.source==p.source),None)
            expected=slot_path(candidate,o.resource.ref) if candidate is not None else None
            if path is not None and path!=expected:raise ValueError("slot FX mapping does not match checked slot")
            path=expected
        if path is not None:fx_dest.append(FxDestination(p,o,path))
        else:add(p.source,o.resource,None,"FX","DESTINATION_UNRESOLVED")
    if len(fx_dest)==len(members) and members:
        priority=resolve_fx_priority(draft.inputs.fx_selection,draft.inputs.fx_priority,destinations=tuple(fx_dest))
        inspection=inspect_fx_sets(priority)
        blockers.extend("FX:"+b for b in inspection.blockers)
        for result in priority.paths:
            for claim in result.claims:
                status=("FX_TENTATIVE_TOP" if claim in result.winners else
                    "FX_LOWER_DUPLICATE" if claim in result.duplicates else
                    "FX_LOWER_EXCLUDED" if claim in result.excluded else "FX_UNRESOLVED")
                add(claim.provider.source,claim.observation.resource,claim.path,"FX",status)
    else:
        for d in fx_dest:add(d.provider.source,d.observation.resource,d.path,"FX","FX_UNRESOLVED")
        if members:blockers.append("FX_DESTINATION_COVERAGE_UNVERIFIED")
    rows=tuple(sorted(rows,key=lambda r:(r.path or "",str(r.source.source_id),r.resource.ref.path,r.scope)))
    groups=defaultdict(list)
    for row in rows:
        if row.path is not None and row.status not in ("FX_LOWER_DUPLICATE","FX_LOWER_EXCLUDED"):
            groups[row.path.casefold()].append(row)
    collisions=[]
    def collision(paths,claims,status):
        collisions.append(DestinationCollision(tuple(sorted(set(paths))),tuple(claims),status))
        if status!="SAME_CONTENT_DUPLICATE_CANDIDATE":blockers.append(status)
    for key,claims in sorted(groups.items()):
        paths={c.path for c in claims}
        if len(claims)>1:
            if len(paths)>1:status="CASE_VARIANT_DESTINATION"
            elif any(c.status=="FX_UNRESOLVED" for c in claims):status="FX_DESTINATION_CONFLICT_UNRESOLVED"
            elif len({c.resource.role for c in claims})!=1:status="DESTINATION_ROLE_CONFLICT"
            elif len({c.resource.ref.fingerprint for c in claims})==1:status="SAME_CONTENT_DUPLICATE_CANDIDATE"
            else:status="DIFFERENT_CONTENT_DESTINATION_CONFLICT"
            collision(paths,claims,status)
    # Check case aliases at directory components and file-vs-directory overlap.
    directories=defaultdict(lambda:defaultdict(list))
    for key,claims in sorted(groups.items()):
        for claim in claims:
            parts=claim.path.split("/")
            for i in range(1,len(parts)):
                prefix="/".join(parts[:i])
                directories[prefix.casefold()][prefix].append(claim)
    for key,variants in sorted(directories.items()):
        claims=tuple(c for group in variants.values() for c in group)
        if len(variants)>1:collision(tuple(variants),claims,"CASE_VARIANT_DIRECTORY")
        if key in groups:collision(tuple(variants)+tuple(c.path for c in groups[key]),tuple(groups[key])+claims,"FILE_DIRECTORY_CONFLICT")
    refs=tuple(ReferenceReview(r.source,r.resource.ref,r.path) for r in rows if r.path is not None and
        r.status not in ("FX_LOWER_DUPLICATE","FX_LOWER_EXCLUDED") and r.path!=r.resource.ref.path)
    if refs:blockers.append("REFERENCE_CHANGE_REVIEW_REQUIRED")
    return DestinationInspection(draft,rule,rows,tuple(collisions),refs,tuple(dict.fromkeys(blockers)))
