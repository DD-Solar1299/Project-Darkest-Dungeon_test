"""HS-19 read-only pack preparation, not a validated frozen SkinPackPlan.

Reuse HS07/16/18 projections. No file operations, native metadata schema,
dependency inference, approval, A14 authority, materialization or Export.
"""
from collections import defaultdict
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.identity import SourceRef,SourceType
from dd_viewer.shared.models.file_ref import _relative_path
from dd_viewer.shared.models.workspace import WorkspaceDraft
from dd_viewer.shared.models.skin_config import SkinConfig,capture_skin_config
from dd_viewer.shared.models.skin_merge_plan import SkinPackDraft,HeroMergeDraft,project_skin_pack
from dd_viewer.shared.models.skin_integrity import IntegrityRequest,IntegrityInspection,ResourceProbe,make_integrity_request,inspect_integrity
from dd_viewer.shared.models.skin_reference_changes import ReferenceEvidence,ReferenceChangeInspection,inspect_reference_changes
from dd_viewer.shared.models.skin_merge_destinations import DestinationObservation

@dataclass(frozen=True,slots=True)
class PackNameCheck:
    name: str
    issues: tuple[str,...]
    status: str

def inspect_pack_name(name):
    if not isinstance(name,str):raise ValueError("pack name text required")
    issues=[]
    if not name.strip():issues.append("PACK_NAME_REQUIRED")
    if len(name)>256:issues.append("PACK_NAME_LENGTH_LIMIT")
    if name!=name.strip():issues.append("PACK_NAME_OUTER_WHITESPACE")
    if not _relative_path(name) or "/" in name:issues.append("PACK_NAME_UNSAFE_COMPONENT")
    try:name.encode("utf-8",errors="strict")
    except UnicodeError:issues.append("PACK_NAME_INVALID_UNICODE")
    return PackNameCheck(name,tuple(issues),"INVALID" if issues else "LOCAL_NAME_CHECK_ONLY")

@dataclass(frozen=True,slots=True)
class HeroBuildEvidence:
    request: IntegrityRequest
    probes: tuple[ResourceProbe,...]=()
    references: tuple[ReferenceEvidence,...]=()

@dataclass(frozen=True,slots=True)
class HeroBuildReview:
    draft: HeroMergeDraft
    integrity: IntegrityInspection
    references: ReferenceChangeInspection

@dataclass(frozen=True,slots=True)
class SourceObservation:
    source: SourceRef
    hero_ids: tuple[UUID,...]
    uses: tuple[str,...]
    dependency_status: str="REQUIRED_DEPENDENCY_UNVERIFIED"

@dataclass(frozen=True,slots=True)
class PackPathClaim:
    hero_id: UUID
    observation: DestinationObservation

@dataclass(frozen=True,slots=True)
class CrossHeroConflict:
    path: str
    claims: tuple[PackPathClaim,...]
    code: str

@dataclass(frozen=True,slots=True)
class PackPreparation:
    name: PackNameCheck
    draft: SkinPackDraft
    heroes: tuple[HeroBuildReview,...]
    config: SkinConfig|None
    workspace: WorkspaceDraft|None
    sources: tuple[SourceObservation,...]
    claims: tuple[PackPathClaim,...]
    cross_hero_conflicts: tuple[CrossHeroConflict,...]
    reference_formats: tuple[str,...]
    blockers: tuple[str,...]
    evidence: tuple[HeroBuildEvidence,...]
    status: str="BUILD_BLOCKED"
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def prepare_pack(name,inputs,*,config=None,workspace=None,evidence=()):
    name_check=inspect_pack_name(name)
    draft=project_skin_pack(inputs)
    if (config is None)!=(workspace is None):raise ValueError("configuration and Workspace binding required together")
    if config is not None:
        if not isinstance(config,SkinConfig) or not isinstance(workspace,WorkspaceDraft):
            raise ValueError("typed configuration and Workspace required")
        base=workspace.base_ref.revision if workspace.base_ref else None
        expected=capture_skin_config(workspace.workspace_id,config.plan_id,base,workspace.generation,name,inputs)
        if expected!=config:raise ValueError("configuration does not match current pack inputs")
    if not isinstance(evidence,tuple):raise ValueError("explicit evidence tuple required")
    by_id={}
    current={d.hero_ref.record_id:d for d in draft.heroes}
    for item in evidence:
        if not isinstance(item,HeroBuildEvidence) or not isinstance(item.request,IntegrityRequest):
            raise ValueError("typed hero evidence required")
        d=item.request.draft
        uid=d.hero_ref.record_id
        if uid in by_id or current.get(uid)!=d:raise ValueError("stale or duplicate hero evidence")
        by_id[uid]=item
    blockers=["EFFECTIVE_COPY_MEMBERSHIP_UNVERIFIED","REQUIRED_MOD_DEPENDENCIES_UNVERIFIED",
        "NATIVE_PACK_METADATA_RULES_UNVERIFIED","MANIFEST_LOG_FORMAT_UNVERIFIED",
        "FROZEN_FILE_OPERATIONS_UNAVAILABLE","INDEPENDENT_A14_VALIDATION_REQUIRED",
        "EXPLICIT_STAGING_APPROVAL_REQUIRED","A01_WORKSPACE_WRITE_GATE","A16_A13_I08_STAGING_UNAVAILABLE",
        "PREVIOUS_PACK_COMPARISON_UNAVAILABLE"]
    blockers.extend(name_check.issues)
    blockers.extend(draft.blockers)
    if config is None:blockers.append("WORKSPACE_CONFIGURATION_UNBOUND")
    reviews=[]
    accepted_evidence=[]
    claims=[]
    sources={}
    def note(s,uid,use):
        key=(s,uid)
        sources.setdefault(key,set()).add(use)
    for d in draft.heroes:
        uid=d.hero_ref.record_id
        ev=by_id.get(uid)
        if ev is None:ev=HeroBuildEvidence(make_integrity_request(d))
        accepted_evidence.append(ev)
        integrity=inspect_integrity(ev.request,ev.probes)
        references=inspect_reference_changes(ev.request,ev.references)
        reviews.append(HeroBuildReview(d,integrity,references))
        blockers.extend("HERO:"+str(uid)+":"+b for b in (*d.blockers,*integrity.blockers,*references.blockers))
        for row in d.candidates:
            note(row.candidate.source,uid,"SELECTED_SKIN_"+row.review_status)
        for p in d.inputs.fx_selection.enabled:note(p.source,uid,"ENABLED_FX_REQUEST")
        for row in ev.request.destinations.rows:
            claims.append(PackPathClaim(uid,row))
            note(row.source,uid,"OBSERVED_RESOURCE")
        for t in ev.request.required:note(t.source,uid,"SUPPLIED_REQUIRED_RESOURCE")
        # A mod hero definition may be a dependency, not proof of necessity.
        for s in d.sources:
            if s.source_id==d.hero_ref.source_id:note(s,uid,"HERO_DEFINITION_SOURCE")
    combined={}
    for (source,uid),uses in sources.items():
        ids,labels=combined.setdefault(source,(set(),set()))
        ids.add(uid)
        labels.update(uses)
    provenance=tuple(SourceObservation(s,tuple(sorted(ids,key=str)),tuple(sorted(uses)),
        "BASE_GAME_SOURCE_ONLY" if s.source_type is SourceType.BASE_GAME else "REQUIRED_DEPENDENCY_UNVERIFIED")
        for s,(ids,uses) in sorted(combined.items(),key=lambda x:(str(x[0].source_id),x[0].source_revision)))
    # Any cross-hero destination overlap requires review, even equal content.
    # These paths remain hypothetical; do not deduplicate or pick a winner.
    paths=defaultdict(list)
    dirs=defaultdict(list)
    for claim in claims:
        row=claim.observation
        if row.path is None or row.status in ("FX_LOWER_DUPLICATE","FX_LOWER_EXCLUDED"):continue
        path=row.path
        paths[path.casefold()].append(claim)
        parts=path.split("/")
        for i in range(1,len(parts)):
            prefix="/".join(parts[:i])
            dirs[prefix.casefold()].append((prefix,claim))
    conflicts=[]
    def conflict(path,group,code):
        if len({c.hero_id for c in group})>1:
            conflicts.append(CrossHeroConflict(path,tuple(group),code))
            blockers.append(code)
    for path,group in sorted(paths.items()):
        conflict(path,group,"CROSS_HERO_DESTINATION_OVERLAP")
        if path in dirs:conflict(path,group+[c for _,c in dirs[path]],"CROSS_HERO_FILE_DIRECTORY_OVERLAP")
    for path,group in sorted(dirs.items()):
        if len({prefix for prefix,_ in group})>1:
            conflict(path,[c for _,c in group],"CROSS_HERO_DIRECTORY_CASE_ALIAS")
    return PackPreparation(name_check,draft,tuple(reviews),config,workspace,provenance,tuple(claims),tuple(conflicts),
        ("project.xml","modfiles.txt","manifest.json","build_log.txt"),tuple(dict.fromkeys(blockers)),tuple(accepted_evidence))

def require_pack_preparation(pack):
    if not isinstance(pack,PackPreparation) or prepare_pack(pack.name.name,tuple(d.inputs for d in pack.draft.heroes),
        config=pack.config,workspace=pack.workspace,evidence=pack.evidence)!=pack:
        raise ValueError("exact current pack preparation required")
