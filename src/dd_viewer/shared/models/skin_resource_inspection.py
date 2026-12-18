"""HS-13 read-only observed collision and static dependency inspection.

Source paths are not output destinations. Shared observations are not effective
candidate membership. No precedence, repair, rename, dependency inference,
filesystem access, merge or A14 validation authority.
"""
from collections import defaultdict
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus
from dd_viewer.shared.models.identity import RecordRef,SourceRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinResourceCandidate,SkinScanResult,SkinPreview

ROLES=frozenset(("PNG","ATLAS","SKEL","FX_PNG","FX_ATLAS","FX_SKEL"))
UNVERIFIED_CHECKS=("ATTACHMENT_REGION","ANIMATION_DEPENDENCY","SHARED_BINDING","EXTERNAL_MOD_DEPENDENCY","ORIGINAL_SLOT_REFERENCES","REASSIGNED_PATH_REFERENCES","PLANNED_DESTINATION_COVERAGE")

@dataclass(frozen=True,slots=True)
class ResourceClaim:
    source: SourceRef
    resource: SkinResourceCandidate
    candidates: tuple[UUID,...]
    scope: str

@dataclass(frozen=True,slots=True)
class ResourceCollision:
    path: str
    claims: tuple[ResourceClaim,...]
    status: str

@dataclass(frozen=True,slots=True)
class ResourceDependency:
    kind: str
    origin: FileRef
    target: FileRef|None
    declaration: str
    status: str
    details: str=""

@dataclass(frozen=True,slots=True)
class ResourceInspection:
    hero_ref: RecordRef
    index_revision: int
    selected: tuple[SkinCandidate,...]
    out_of_scope: tuple[UUID,...]
    collisions: tuple[ResourceCollision,...]
    dependencies: tuple[ResourceDependency,...]
    preview_candidate_id: UUID|None
    preview_status: str
    blockers: tuple[str,...]
    unverified_checks: tuple[str,...]=UNVERIFIED_CHECKS
    status: str="OBSERVATION_ONLY"
    @property
    def merge_allowed(self):return False
    @property
    def export_allowed(self):return False

def _check_ref(ref,source):
    if not isinstance(ref,FileRef) or ref.source_id!=source.source_id or ref.source!=source.source_type or ref.absolute_path is not None:
        raise ValueError("exact source-bound resource required")
    ref.require_exact()

def _ready(ref):
    return ref.read_status is ReadStatus.PRESENT and ref.fingerprint is not None

def _dependencies(report,preview,known):
    if preview is None:return (),None,"NOT_INSPECTED"
    if not isinstance(preview,SkinPreview) or preview.hero_ref!=report.hero_ref or preview.index_revision!=report.index_revision:
        raise ValueError("stale preview context")
    c=known.get(preview.candidate_id)
    if c is None or c.source!=preview.source or preview.preview_kind!="ORIGINAL_CANDIDATE":
        raise ValueError("preview candidate mismatch")
    members={r.ref:r.role for r in c.files}
    if preview.file not in members:raise ValueError("preview file not in candidate")
    if preview.spine is None:return (),c.candidate_id,"NO_SPINE_INSPECTION"
    p=preview.spine
    if p.skeleton!=preview.file or members[p.skeleton] not in ("SKEL","FX_SKEL"):
        raise ValueError("skeleton evidence mismatch")
    rows=[]
    if p.atlas is not None:
        if p.atlas not in members or members[p.atlas] not in ("ATLAS","FX_ATLAS"):
            raise ValueError("atlas evidence outside candidate")
        if p.skeleton.path[:-5]+".atlas"!=p.atlas.path:
            raise ValueError("atlas evidence path mismatch")
    if p.atlas is None:
        rows.append(ResourceDependency("SKELETON_ATLAS",p.skeleton,None,"same-stem candidate-local Atlas","NOT_OBSERVED_OR_UNCHECKED",p.status))
        if p.textures:raise ValueError("texture evidence without atlas")
    else:
        rows.append(ResourceDependency("SKELETON_ATLAS",p.skeleton,p.atlas,"same-stem candidate-local Atlas",
            "PATH_OBSERVED_NOT_STRUCTURALLY_VERIFIED",p.status))
        parent=p.atlas.path.rsplit("/",1)[0]
        seen=set()
        for t in p.textures:
            if t.page in seen:raise ValueError("ambiguous page evidence")
            seen.add(t.page)
            if t.file is not None:
                if t.file not in members or members[t.file] not in ("PNG","FX_PNG") or t.file.path!=parent+"/"+t.page:
                    raise ValueError("texture evidence outside exact sibling path")
            if t.status not in ("NOT_OBSERVED","SIBLING_OBSERVED","SIZE_MATCH","SIZE_MISMATCH"):
                raise ValueError("unknown texture status")
            if (t.file is None)!=(t.status=="NOT_OBSERVED"):
                raise ValueError("texture status/reference mismatch")
            if len(t.region_counts)!=3 or any(type(n) is not int or n<0 for n in t.region_counts):
                raise ValueError("invalid region counts")
            rows.append(ResourceDependency("PAGE_TEXTURE",p.atlas,t.file,t.page,t.status,
                f"declared {t.declared_size}; actual {t.actual_size}"))
            good,bad,unknown=t.region_counts
            bounds="OUT_OF_BOUNDS" if bad else "UNVERIFIED" if unknown or not good else "OBSERVED_IN_BOUNDS"
            if t.status not in ("SIZE_MATCH","SIZE_MISMATCH"):bounds="UNVERIFIED"
            rows.append(ResourceDependency("REGION_BOUNDS",p.atlas,t.file,t.page,bounds,
                f"in {good}; out {bad}; unknown {unknown}"))
    return tuple(rows),c.candidate_id,p.status

def inspect_skin_resources(report,selected,*,preview=None):
    if not isinstance(report,SkinScanResult) or report.hero_ref.record_revision is None or type(report.index_revision) is not int or report.index_revision<0:
        raise ValueError("exact current scan required")
    sources={r.source.source_id:r for r in report.sources}
    known={c.candidate_id:c for c in report.candidates}
    if len(sources)!=len(report.sources) or len(known)!=len(report.candidates):
        raise ValueError("ambiguous current inventory")
    selected=tuple(sorted(selected,key=lambda c:str(c.candidate_id)))
    if len({c.candidate_id for c in selected})!=len(selected):raise ValueError("duplicate selected identity")
    blockers=["EFFECTIVE_SCOPE_UNVERIFIED","DESTINATION_PLAN_UNVERIFIED","DEPENDENCIES_INCOMPLETE","A14_VALIDATION_REQUIRED"]
    if report.coverage!="COMMITTED_PATH_CANDIDATES_ONLY":blockers.append("PARTIAL_INVENTORY")
    outside=[]
    groups=defaultdict(list)
    shared_contexts=defaultdict(list)
    for c in selected:
        if c.target_hero!=report.hero_ref:raise ValueError("cross-hero selection")
        row=sources.get(c.source.source_id)
        if row is None:
            outside.append(c.candidate_id)
            continue
        if row.source!=c.source or known.get(c.candidate_id)!=c:
            raise ValueError("stale selected candidate")
        if not row.complete: blockers.append("SELECTED_SOURCE_PARTIAL")
        if not c.relative_folder.startswith(c.hero_folder+"/"):raise ValueError("invalid slot context")
        shared_contexts[(c.source.source_id,c.hero_folder)].append(c.candidate_id)
        for r in c.files:
            _check_ref(r.ref,c.source)
            if not r.ref.path.startswith(c.relative_folder+"/"):raise ValueError("file outside candidate slot")
            if r.role in ROLES:groups[r.ref.path.casefold()].append(ResourceClaim(c.source,r,(c.candidate_id,),"SLOT"))
    # Shared observations are grouped once per source and exact hero root.
    for (sid,folder),ids in shared_contexts.items():
        row=sources[sid]
        for r in row.shared_resources:
            _check_ref(r.ref,row.source)
            if r.role.startswith("SHARED_") and r.role[7:] in ROLES and r.ref.path.startswith(folder+"/"):
                groups[r.ref.path.casefold()].append(ResourceClaim(row.source,r,tuple(ids),"SHARED_OBSERVATION"))
    if outside:blockers.append("SELECTED_SOURCE_OUTSIDE_SCAN")
    collisions=[]
    for _,claims in sorted(groups.items()):
        if len(claims)<2:continue
        claims=tuple(sorted(claims,key=lambda c:(str(c.source.source_id),c.resource.ref.path,c.resource.role,tuple(map(str,c.candidates)))))
        paths={c.resource.ref.path for c in claims}
        scopes={(c.scope,c.resource.role) for c in claims}
        distinct={c.source.source_id for c in claims}
        if len(paths)!=1:status="CASE_VARIANT_PATH"
        elif len(scopes)!=1 or len(distinct)!=len(claims):status="AMBIGUOUS_RESOURCE_CLAIM"
        elif not all(_ready(c.resource.ref) for c in claims):status="UNHASHED_RESOURCE_CLAIM"
        elif len({c.resource.ref.fingerprint for c in claims})==1:status="SAME_CONTENT_OBSERVED"
        else:status="DIFFERENT_CONTENT_OBSERVED"
        collisions.append(ResourceCollision(min(paths),claims,status))
        if status!="SAME_CONTENT_OBSERVED":blockers.append("POTENTIAL_PATH_CONFLICT")
    dependencies,cid,preview_status=_dependencies(report,preview,known)
    if any(d.status in ("SIZE_MISMATCH","OUT_OF_BOUNDS","NOT_OBSERVED") for d in dependencies):
        blockers.append("STATIC_DEPENDENCY_ISSUE")
    return ResourceInspection(report.hero_ref,report.index_revision,selected,tuple(outside),tuple(collisions),
        dependencies,cid,preview_status,tuple(dict.fromkeys(blockers)))
