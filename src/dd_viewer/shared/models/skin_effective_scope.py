"""HS-12 explicit effective-resource and classification contracts.

Pure projection of externally verified evidence; no native manifest parser,
resolver, structural decoder or authority provider is implemented here.
Production supplies no verified evidence. A14 must independently validate.
"""
from dataclasses import dataclass
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus
from dd_viewer.shared.models.identity import SourceRef,SourceType
from dd_viewer.shared.models.hero_skins import SkinResourceCandidate
from dd_viewer.shared.models.skin_spine_comparison import SpineComparison,compare_spine_inventory

CHECKS=("BONE_IK_SLOT","ATTACHMENT","MESH_WEIGHTED_MESH","ANIMATION_TIMELINE_EVENT",
        "ATLAS_PAGE_REGION","RESOURCE_REFERENCES","PARSER_VERSION")
CLASSIFICATION_PRIORITY=("CUSTOM_SPINE","WARNING","SAFE_CUSTOM_FX","SAFE")

@dataclass(frozen=True,slots=True)
class ManifestObservation:
    source: SourceRef
    file: FileRef|None
    declared_paths: tuple[str,...]=()
    status: str="UNKNOWN" # VERIFIED_ABSENT requires external rule/absence evidence
    def __post_init__(self):
        if not isinstance(self.source,SourceRef) or self.status not in ("UNKNOWN","OBSERVED","VERIFIED_RULE_INPUT","VERIFIED_ABSENT"):
            raise ValueError("exact manifest observation required")
        if self.file is None:
            if self.status not in ("UNKNOWN","VERIFIED_ABSENT") or self.declared_paths:raise ValueError("manifest reference required")
        else:
            if self.status=="VERIFIED_ABSENT":raise ValueError("absence cannot carry a manifest")
            self.file.require_exact()
            if (self.file.source_id!=self.source.source_id or self.file.source!=self.source.source_type
                or self.file.path!="modfiles.txt" or self.file.absolute_path is not None):
                raise ValueError("exact root manifest required")
            if self.status=="VERIFIED_RULE_INPUT" and (self.file.read_status is not ReadStatus.PRESENT or self.file.fingerprint is None):
                raise ValueError("verified manifest fingerprint required")
        if not isinstance(self.declared_paths,tuple) or any(not isinstance(p,str) or not p for p in self.declared_paths):
            raise ValueError("manifest observations must be text")
        # Raw declarations are evidence, never used as paths or allowlists here.

@dataclass(frozen=True,slots=True)
class EffectiveScopeEvidence:
    comparison: SpineComparison
    baseline_files: tuple[SkinResourceCandidate,...]
    resolved_files: tuple[SkinResourceCandidate,...]
    required_files: tuple[SkinResourceCandidate,...]
    manifests: tuple[ManifestObservation,...]=()
    rule_evidence: tuple[str,...]=()
    status: str="UNKNOWN" # VERIFIED means supplied by a future verified resolver, not by this model.

@dataclass(frozen=True,slots=True)
class StructureEvidence:
    scope: EffectiveScopeEvidence
    checks: tuple[tuple[str,str],...]
    evidence: tuple[str,...]=()

@dataclass(frozen=True,slots=True)
class EffectiveDifference:
    path: str
    scope: str
    baseline: SkinResourceCandidate|None
    resolved: SkinResourceCandidate|None
    status: str

@dataclass(frozen=True,slots=True)
class CompatibilityAssessment:
    comparison: SpineComparison
    scope_status: str
    structure_status: str
    classification: str
    reasons: tuple[str,...]
    differences: tuple[EffectiveDifference,...]=()
    missing_required: tuple[SkinResourceCandidate,...]=()
    runtime_status: str="UNVERIFIED"
    visual_correctness: str="UNVERIFIED"
    merge_allowed: bool=False
    verification: str="UNVERIFIED"
    @property
    def export_allowed(self):return False

def _notes(values):
    return isinstance(values,tuple) and bool(values) and all(isinstance(v,str) and v.strip() for v in values)

def _ready(r):
    return r.ref.read_status is ReadStatus.PRESENT and r.ref.fingerprint is not None

def _validated_files(files,allowed,*,nonempty=False):
    if not isinstance(files,tuple) or (nonempty and not files):raise ValueError("explicit resource set required")
    paths={}
    for r in files:
        if not isinstance(r,SkinResourceCandidate) or r not in allowed or not _ready(r):
            raise ValueError("resource not in exact current observed set")
        key=r.ref.path.casefold()
        if key in paths:raise ValueError("duplicate or case-colliding effective path")
        paths[key]=r
    return paths

def assess_compatibility(report,candidate,*,scope=None,structure=None):
    comparison=compare_spine_inventory(report,candidate)
    def blocked(reason,scope_status="UNKNOWN",differences=(),missing=()):
        return CompatibilityAssessment(comparison,scope_status,"UNVERIFIED","UNKNOWN",
            (reason,"RUNTIME_UNVERIFIED","MERGE_BLOCKED"),differences,missing)
    if scope is None:
        if structure is not None:raise ValueError("structure evidence requires scope")
        return blocked("EFFECTIVE_SCOPE_PROVIDER_UNAVAILABLE")
    if not isinstance(scope,EffectiveScopeEvidence) or scope.comparison!=comparison:
        raise ValueError("stale or mismatched effective evidence")
    if scope.status not in ("UNKNOWN","OBSERVED","VERIFIED"):raise ValueError("invalid scope state")
    sources={s.source.source_id:s for s in report.sources}
    expected_sources={candidate.source.source_id:candidate.source}
    if comparison.baseline_source is not None:expected_sources[comparison.baseline_source.source_id]=comparison.baseline_source
    seen=set()
    for m in scope.manifests:
        if not isinstance(m,ManifestObservation) or expected_sources.get(m.source.source_id)!=m.source or m.source.source_id in seen:
            raise ValueError("manifest source/revision mismatch")
        seen.add(m.source.source_id)
    if scope.status!="VERIFIED":
        if structure is not None:raise ValueError("unverified effective scope")
        return blocked("MANIFEST_OR_RULE_SCOPE_UNVERIFIED",scope.status)
    if not _notes(scope.rule_evidence):raise ValueError("explicit effective rule evidence required")
    manifest_states={m.source.source_id:m.status for m in scope.manifests}
    if (any(m.status not in ("VERIFIED_RULE_INPUT","VERIFIED_ABSENT") for m in scope.manifests)
        or any(source.source_type is not SourceType.BASE_GAME and manifest_states.get(sid) not in ("VERIFIED_RULE_INPUT","VERIFIED_ABSENT") for sid,source in expected_sources.items())):
        return blocked("MANIFEST_RULE_OR_ABSENCE_UNVERIFIED")
    if (comparison.baseline_status!="OBSERVED_PATH_COMPARISON" or comparison.baseline_source is None
        or not all(sources[sid].complete and sources[sid].inventory_status=="COMMITTED_INVENTORY" for sid in expected_sources)
        or any(r.status in ("AMBIGUOUS_PATH_OR_ROLE","UNREADABLE_OR_UNHASHED","BASELINE_COVERAGE_UNKNOWN","CANDIDATE_COVERAGE_UNKNOWN") for r in comparison.rows)):
        return blocked("OBSERVED_SCOPE_INCOMPLETE")
    # Only the comparison's exact observed resources can be bound. A resolved
    # set can explicitly inherit baseline resources; never infer inheritance
    # from absent manifest entries. Other-source resolution is not yet supported.
    left=frozenset(x for row in comparison.rows for x in row.baseline)
    right=frozenset(x for row in comparison.rows for x in row.observed)
    base=_validated_files(scope.baseline_files,left,nonempty=True)
    effective=_validated_files(scope.resolved_files,left|right)
    required=_validated_files(scope.required_files,left|right,nonempty=True)
    by_path={row.path.casefold():row.scope for row in comparison.rows}
    missing=tuple(r for k,r in sorted(required.items()) if k not in effective)
    differences=[]
    for k in sorted(base.keys()|effective.keys()):
        a,b=base.get(k),effective.get(k)
        if a is not None and b is not None and (a.ref.path!=b.ref.path or a.role!=b.role):
            return blocked("EFFECTIVE_PATH_OR_ROLE_AMBIGUOUS")
        status=("ADDED" if a is None else "REMOVED" if b is None else
            "SAME_SHA256" if a.ref.fingerprint==b.ref.fingerprint else "CHANGED_SHA256")
        differences.append(EffectiveDifference((a or b).ref.path,by_path[k],a,b,status))
    differences=tuple(differences)
    if structure is None:return blocked("STRUCTURE_EVIDENCE_UNAVAILABLE","VERIFIED_INPUT",differences,missing)
    if not isinstance(structure,StructureEvidence) or structure.scope!=scope:
        raise ValueError("stale or mismatched structural evidence")
    checks=dict(structure.checks)
    if (len(checks)!=len(structure.checks) or not set(checks)<=set(CHECKS)
        or any(v not in ("PASS","FAIL","UNKNOWN","NOT_RUN") for v in checks.values())):
        raise ValueError("invalid structure checks")
    if not _notes(structure.evidence) or set(checks)!=set(CHECKS) or any(v in ("UNKNOWN","NOT_RUN") for v in checks.values()):
        return blocked("STRUCTURE_CHECKS_INCOMPLETE","VERIFIED_INPUT",differences,missing)
    changed=tuple(d for d in differences if d.status!="SAME_SHA256")
    custom=any(d.scope in ("SHARED_ANIM","SHARED_OTHER") and (d.baseline or d.resolved).role=="SHARED_SKEL" for d in changed)
    warning=bool(missing) or any(v=="FAIL" for v in checks.values()) or any(d.scope in ("SHARED_ANIM","SHARED_OTHER") for d in changed) or any(d.scope=="SLOT" and (d.baseline or d.resolved).role in ("SKEL","ATLAS","FX_SKEL","FX_ATLAS") for d in changed)
    fx=any(d.scope=="SHARED_FX" for d in changed)
    classification=next(label for label,matched in zip(CLASSIFICATION_PRIORITY,(custom,warning,fx,True)) if matched)
    reasons=tuple(code for code,match in (
        ("SHARED_SKELETON_CHANGED",custom),("REQUIRED_RESOURCE_MISSING",bool(missing)),
        ("STRUCTURE_CHECK_FAILED",any(v=="FAIL" for v in checks.values())),
        ("ADDITIONAL_REVIEW_REQUIRED",warning),("SHARED_FX_CHANGED",fx),
        ("NO_SHARED_CHANGE_OBSERVED_IN_VERIFIED_INPUT",not any(d.scope!="SLOT" for d in changed))) if match)
    return CompatibilityAssessment(comparison,"VERIFIED_INPUT","FAIL" if any(v=="FAIL" for v in checks.values()) else "PASS",
        classification,reasons+("RUNTIME_UNVERIFIED","MERGE_BLOCKED"),differences,missing,verification="SUPPLIED_EVIDENCE_ONLY")
