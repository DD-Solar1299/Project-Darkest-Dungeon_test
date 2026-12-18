"""HS-13 review-only selection, exclusion and slot-only force request.

This is not A14 validation or A16 plan/staging authority. No path rewriting,
common Spine overwrite, file copying, effective membership inference or export.
"""
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinScanResult,SkinPreview
from dd_viewer.shared.models.skin_resource_inspection import inspect_skin_resources,ResourceInspection,ROLES
from dd_viewer.shared.models.skin_effective_scope import assess_compatibility,StructureEvidence

@dataclass(frozen=True,slots=True)
class MergeIntent:
    report: SkinScanResult
    candidate: SkinCandidate
    mode: str
    files: tuple[FileRef,...]=()
    selection: tuple[SkinCandidate,...]=()
    risk_confirmed: bool=False

@dataclass(frozen=True,slots=True)
class MergeReviewRow:
    candidate: SkinCandidate
    intent: str
    classification: str
    review_status: str
    merge_status: str
    reasons: tuple[str,...]
    requested_files: tuple[FileRef,...]=()

@dataclass(frozen=True,slots=True)
class MergeReview:
    report: SkinScanResult
    selected: tuple[SkinCandidate,...]
    considered: tuple[SkinCandidate,...]
    rows: tuple[MergeReviewRow,...]
    inspection: ResourceInspection
    intents: tuple[MergeIntent,...]
    @property
    def merge_allowed(self):return False
    @property
    def export_allowed(self):return False

def _selected(report,selected):
    return inspect_skin_resources(report,selected).selected

def _current(report,selected,candidate):
    if candidate not in selected or sum(c==candidate for c in report.candidates)!=1:
        raise ValueError("current selected exact candidate required")

def slot_request_files(candidate):
    """Observed slot files only; not a resolved set or copy operation."""
    if not isinstance(candidate,SkinCandidate):raise ValueError("exact candidate required")
    refs=[]
    paths=set()
    for r in candidate.files:
        if r.role not in ROLES:continue
        f=r.ref
        f.require_exact()
        if (f.source_id!=candidate.source.source_id or f.source!=candidate.source.source_type or
            f.absolute_path is not None or not f.path.startswith(candidate.relative_folder+"/") or
            f.read_status is not ReadStatus.PRESENT or f.fingerprint is None):
            raise ValueError("slot resource not exact and readable")
        k=f.path.casefold()
        if k in paths:raise ValueError("ambiguous slot path")
        paths.add(k)
        refs.append(f)
    return tuple(sorted(refs,key=lambda f:f.path))

def request_exclusion(report,selected,candidate):
    current=_selected(report,selected)
    _current(report,current,candidate)
    return MergeIntent(report,candidate,"EXCLUDE")

def request_force(report,selected,candidate,files,*,confirmed=False):
    current=_selected(report,selected)
    _current(report,current,candidate)
    if confirmed is not True:raise ValueError("explicit risk confirmation required")
    allowed=slot_request_files(candidate)
    if not isinstance(files,tuple) or not files or any(not isinstance(f,FileRef) or f not in allowed for f in files):
        raise ValueError("only exact observed candidate slot files may be requested")
    if len(set(files))!=len(files):raise ValueError("duplicate requested file")
    return MergeIntent(report,candidate,"FORCE_REQUEST",tuple(sorted(files,key=lambda f:f.path)),current,True)

def reconcile_intents(report,selected,intents):
    """Drop requests on source/revision/selection changes, never rebind."""
    current=_selected(report,selected)
    kept=[]
    dropped=[]
    seen=set()
    for i in intents:
        if not isinstance(i,MergeIntent) or i.candidate.candidate_id in seen:
            raise ValueError("ambiguous intent")
        seen.add(i.candidate.candidate_id)
        if (i.report!=report or i.candidate not in current or i.candidate not in report.candidates or
            (i.mode=="FORCE_REQUEST" and i.selection!=current)):
            dropped.append(i.candidate.candidate_id)
            continue
        if i.mode=="EXCLUDE":expected=request_exclusion(report,current,i.candidate)
        elif i.mode=="FORCE_REQUEST":expected=request_force(report,current,i.candidate,i.files,confirmed=i.risk_confirmed)
        else:raise ValueError("unsupported merge intent")
        if expected!=i:raise ValueError("intent evidence mismatch")
        kept.append(i)
    return tuple(sorted(kept,key=lambda i:str(i.candidate.candidate_id))),tuple(sorted(dropped,key=str))

def review_merge(report,selected,intents=(),*,preview=None,structure_evidence=()):
    current=_selected(report,selected)
    accepted,dropped=reconcile_intents(report,current,intents)
    if dropped:raise ValueError("stale merge intent; explicit review required")
    by_id={i.candidate.candidate_id:i for i in accepted}
    considered=tuple(c for c in current if c.candidate_id not in by_id or by_id[c.candidate_id].mode!="EXCLUDE")
    inspection=inspect_skin_resources(report,considered,preview=preview)
    provided={}
    for ev in structure_evidence:
        if not isinstance(ev,StructureEvidence):raise ValueError("exact structural evidence required")
        c=ev.scope.comparison.candidate
        if c not in considered or c.candidate_id in provided:raise ValueError("unexpected candidate evidence")
        provided[c.candidate_id]=ev
    conflicts={cid for r in inspection.collisions if r.status!="SAME_CONTENT_OBSERVED"
        for claim in r.claims for cid in claim.candidates}
    rows=[]
    for c in current:
        i=by_id.get(c.candidate_id)
        mode=i.mode if i else "AUTO"
        if mode=="EXCLUDE":
            rows.append(MergeReviewRow(c,mode,"UNKNOWN","MANUAL_EXCLUDED","BLOCKED",("USER_EXCLUDED",)))
            continue
        ev=provided.get(c.candidate_id)
        classification="UNKNOWN"
        reasons=[]
        hard=False
        if c.candidate_id in inspection.out_of_scope:
            reasons.append("SELECTED_SOURCE_OUTSIDE_SCAN")
            hard=True
        if c.candidate_id in conflicts:
            reasons.append("POTENTIAL_PATH_CONFLICT")
            hard=True
        if inspection.preview_candidate_id==c.candidate_id and "STATIC_DEPENDENCY_ISSUE" in inspection.blockers:
            reasons.append("STATIC_DEPENDENCY_ISSUE")
            hard=True
        if ev is not None:
            assessment=assess_compatibility(report,c,scope=ev.scope,structure=ev)
            classification=assessment.classification
            reasons.extend(assessment.reasons)
            if assessment.missing_required or assessment.structure_status=="FAIL":
                reasons.append("REQUIRED_CHECK_FAILED")
                hard=True
        else:reasons.append("EFFECTIVE_SCOPE_PROVIDER_UNAVAILABLE")
        if classification=="CUSTOM_SPINE":
            reasons.append("COMMON_SPINE_OVERWRITE_PROHIBITED")
            hard=True
        if hard:state="AUTO_EXCLUDED_BLOCKED"
        elif classification=="UNKNOWN":state="AUTO_EXCLUDED_UNKNOWN"
        elif classification=="WARNING":state="AUTO_EXCLUDED_WARNING"
        elif ("PARTIAL_INVENTORY" in inspection.blockers or "SELECTED_SOURCE_PARTIAL" in inspection.blockers or inspection.out_of_scope):
            state="AUTO_EXCLUDED_UNKNOWN"
            reasons.append("FULL_SELECTION_COVERAGE_UNVERIFIED")
        else:state="AUTO_REVIEW_CANDIDATE"
        if mode=="FORCE_REQUEST":
            reasons.extend(("RISK_ACKNOWLEDGED_SLOT_ONLY","FORCE_CANNOT_BYPASS_REQUIRED_CHECKS"))
            state="FORCE_REQUEST_BLOCKED" if hard else "FORCE_REQUEST_PENDING_VALIDATION"
        reasons.extend(("DESTINATION_AND_REQUIRED_REFERENCES_UNVERIFIED","A14_VALIDATION_REQUIRED"))
        rows.append(MergeReviewRow(c,mode,classification,state,"BLOCKED",tuple(dict.fromkeys(reasons)),i.files if i else ()))
    return MergeReview(report,current,considered,tuple(rows),inspection,accepted)
