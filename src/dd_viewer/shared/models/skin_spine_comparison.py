"""HS-12 committed-inventory comparison, not effective resource resolution.

Only exact source-relative paths and recorded SHA-256 fingerprints are compared.
Source-level shared observations are never assigned to a slot candidate. No
native manifest semantics, structural compatibility, rendering or output rights.
"""
from collections import defaultdict
from dataclasses import dataclass
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus
from dd_viewer.shared.models.identity import RecordRef,SourceRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinResourceCandidate,SkinScanResult

@dataclass(frozen=True,slots=True)
class SpineFileDifference:
    path: str
    scope: str
    baseline: tuple[SkinResourceCandidate,...]
    observed: tuple[SkinResourceCandidate,...]
    status: str

@dataclass(frozen=True,slots=True)
class SpineComparison:
    hero_ref: RecordRef
    index_revision: int
    candidate: SkinCandidate
    baseline_source: SourceRef|None
    baseline_folder: str|None
    baseline_status: str
    rows: tuple[SpineFileDifference,...]
    reasons: tuple[str,...]
    observed_pattern: str
    classification: str="UNKNOWN"
    runtime_status: str="UNVERIFIED"
    verification: str="PARTIAL_INVENTORY_ONLY"
    merge_allowed: bool=False

_RESOURCE_ROLES=frozenset(("PNG","SKEL","ATLAS","FX_PNG","FX_SKEL","FX_ATLAS"))
def _scope(r,folder):
    if not r.role.startswith("SHARED_"):return "SLOT"
    if r.role.startswith("SHARED_FX_"):return "SHARED_FX"
    relative=r.ref.path[len(folder)+1:]
    return "SHARED_ANIM" if relative.startswith("anim/") else "SHARED_OTHER"

def _resources(resources,source,folder,*,shared):
    result=[]
    for r in resources:
        if not isinstance(r,SkinResourceCandidate):raise ValueError("invalid resource")
        if r.ref.source_id!=source.source_id or r.ref.source!=source.source_type or r.ref.absolute_path is not None:
            raise ValueError("resource source mismatch")
        r.ref.require_exact()
        if not r.ref.path.startswith(folder+"/"):
            if shared:continue # source can contain several hero roots
            raise ValueError("candidate file outside slot")
        if r.role in (_RESOURCE_ROLES if not shared else {"SHARED_"+v for v in _RESOURCE_ROLES}):
            result.append(r)
    return tuple(result)

def _ready(resource):
    return resource.ref.read_status is ReadStatus.PRESENT and resource.ref.fingerprint is not None

def compare_spine_inventory(report,candidate):
    if not isinstance(report,SkinScanResult) or not isinstance(candidate,SkinCandidate):
        raise ValueError("exact inventory and candidate required")
    if report.hero_ref.record_revision is None or type(report.index_revision) is not int or report.index_revision<0:
        raise ValueError("exact hero/index required")
    if candidate.target_hero!=report.hero_ref or not candidate.relative_folder.startswith(candidate.hero_folder+"/"):
        raise ValueError("candidate context mismatch")
    sources={s.source.source_id:s for s in report.sources}
    if len(sources)!=len(report.sources):raise ValueError("ambiguous source inventory")
    current=sources.get(candidate.source.source_id)
    if current is None or current.source!=candidate.source or sum(c==candidate for c in current.candidates)!=1 or sum(c.candidate_id==candidate.candidate_id for c in report.candidates)!=1:
        raise ValueError("candidate not in current exact inventory")
    hero=report.hero_ref
    base=sources.get(hero.source_id)
    reasons=["EFFECTIVE_MODFILES_SCOPE_UNVERIFIED","STRUCTURAL_COMPATIBILITY_UNVERIFIED","PLAYBACK_UNVERIFIED","MERGE_BLOCKED"]
    if not current.complete:reasons.append("CANDIDATE_SOURCE_PARTIAL")
    def result(status,folder=None,rows=(),pattern="UNKNOWN"):
        return SpineComparison(hero,report.index_revision,candidate,base.source if base else None,
            folder,status,tuple(rows),tuple(dict.fromkeys(reasons)),pattern)
    if base is None:
        reasons.append("BASELINE_SOURCE_OUTSIDE_SCAN")
        return result("BASELINE_NOT_IN_SCOPE")
    if base.source.source_type!=hero.source:
        raise ValueError("baseline source type mismatch")
    folders={c.hero_folder for c in base.candidates if c.association=="EXACT_HERO_CONTEXT"
        and c.target_hero==hero and c.source==base.source}
    if len(folders)!=1:
        reasons.append("EXACT_BASELINE_FOLDER_UNRESOLVED")
        return result("BASELINE_AMBIGUOUS_OR_UNOBSERVED")
    folder=next(iter(folders))
    if candidate.hero_folder!=folder:
        reasons.append("SOURCE_RELATIVE_HERO_ROOT_DIFFERS_NO_REMAP")
        return result("BASELINE_PATH_MISMATCH",folder)
    if not base.complete:reasons.append("BASELINE_SOURCE_PARTIAL")
    if candidate.source==base.source:reasons.append("SAME_SOURCE_OBSERVATION_NOT_COMPATIBILITY_PROOF")
    baseline_slots=tuple(c for c in base.candidates if c.target_hero==hero and c.source==base.source
        and c.association=="EXACT_HERO_CONTEXT" and c.relative_folder==candidate.relative_folder)
    if len(baseline_slots)>1:
        reasons.append("AMBIGUOUS_BASELINE_SLOT")
        return result("BASELINE_AMBIGUOUS_OR_UNOBSERVED",folder)
    baseline=(_resources(base.shared_resources,base.source,folder,shared=True)+
        (_resources(baseline_slots[0].files,base.source,candidate.relative_folder,shared=False) if baseline_slots else ()))
    observed=_resources(current.shared_resources,current.source,folder,shared=True)+_resources(candidate.files,current.source,candidate.relative_folder,shared=False)
    # Case variants are not silently equated on Windows.
    groups=defaultdict(lambda:[[],[]])
    for i,resources in enumerate((baseline,observed)):
        for r in resources:groups[r.ref.path.casefold()][i].append(r)
    rows=[]
    for key,(left,right) in sorted(groups.items()):
        left,right=tuple(left),tuple(right)
        paths={r.ref.path for r in (*left,*right)}
        path=min(paths)
        scopes={_scope(r,folder) for r in (*left,*right)}
        scope=next(iter(scopes)) if len(scopes)==1 else "AMBIGUOUS"
        if len(paths)!=1 or len(left)>1 or len(right)>1 or len(scopes)!=1:status="AMBIGUOUS_PATH_OR_ROLE"
        elif not all(_ready(r) for r in (*left,*right)):status="UNREADABLE_OR_UNHASHED"
        elif not left:status="NEW_OBSERVED_PATH" if base.complete else "BASELINE_COVERAGE_UNKNOWN"
        elif not right:status="NOT_OBSERVED_IN_CANDIDATE_SOURCE" if current.complete else "CANDIDATE_COVERAGE_UNKNOWN"
        else:status="SAME_SHA256" if left[0].ref.fingerprint==right[0].ref.fingerprint else "CHANGED_SHA256"
        rows.append(SpineFileDifference(path,scope,left,right,status))
    if any(r.status in ("AMBIGUOUS_PATH_OR_ROLE","UNREADABLE_OR_UNHASHED","BASELINE_COVERAGE_UNKNOWN","CANDIDATE_COVERAGE_UNKNOWN") for r in rows):
        reasons.append("COMPARISON_EVIDENCE_INCOMPLETE")
    # Observed hints are not the approved SAFE / CUSTOM_SPINE classifications.
    if any(r.scope!="SLOT" and r.scope!="AMBIGUOUS" and any(x.role=="SHARED_SKEL" for x in r.observed)
        and r.status in ("CHANGED_SHA256","NEW_OBSERVED_PATH") for r in rows):
        pattern="OBSERVED_SHARED_SKELETON_DIFFERENCE"
    elif any(r.scope=="SHARED_FX" and r.status in ("CHANGED_SHA256","NEW_OBSERVED_PATH") for r in rows):
        pattern="OBSERVED_SHARED_FX_DIFFERENCE"
    elif any(r.scope=="SLOT" and any(x.role in ("SKEL","FX_SKEL") for x in r.observed) for r in rows):
        pattern="OBSERVED_SLOT_SKELETON"
    elif candidate.files and all(r.role in ("PNG","FX_PNG") for r in candidate.files):
        pattern="OBSERVED_SLOT_PNG_ONLY"
    else:pattern="NO_CONCLUSIVE_PATTERN"
    reasons.append("ABSENT_PATH_IS_NOT_PROOF_OF_MISSING_REQUIRED_FILE")
    return result("OBSERVED_PATH_COMPARISON",folder,rows,pattern)
