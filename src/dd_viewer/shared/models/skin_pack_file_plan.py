"""HS-19 explicit file-operation and metadata generation review.

No authoritative effective set, no executable operations, no byte generation.
Supplied decisions and format proposals are review inputs, never permission.
"""
from collections import defaultdict
from dataclasses import dataclass
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.file_ref import ReadStatus,_relative_path
from dd_viewer.shared.models.workspace import WorkspaceOrigin
from dd_viewer.shared.models.skin_pack_preparation import PackPreparation,PackPathClaim,require_pack_preparation

@dataclass(frozen=True,slots=True)
class FileDecision:
    claim: PackPathClaim
    mode: str # COPY_UNCHANGED / OMIT
    reason: str

@dataclass(frozen=True,slots=True)
class FileOperationReview:
    claim: PackPathClaim
    decision: str
    reason: str
    origin: WorkspaceOrigin|None
    expected_digest: Fingerprint|None
    status: str

@dataclass(frozen=True,slots=True)
class RequiredCoverage:
    hero_id: object
    target: object
    status: str

@dataclass(frozen=True,slots=True)
class FilePlanReview:
    preparation: PackPreparation
    decisions: tuple[FileDecision,...]
    rows: tuple[FileOperationReview,...]
    required_coverage: tuple[RequiredCoverage,...]
    blockers: tuple[str,...]
    status: str="FILE_PLAN_BLOCKED"
    @property
    def execution_allowed(self):return False
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def _text(value):
    return isinstance(value,str) and bool(value.strip()) and not any(ord(ch)<32 for ch in value)

def review_file_plan(preparation,decisions=()):
    require_pack_preparation(preparation)
    if not isinstance(decisions,tuple):raise ValueError("explicit decision tuple required")
    known=set(preparation.claims)
    if len(known)!=len(preparation.claims):raise ValueError("ambiguous observed claims")
    by_claim={}
    for d in decisions:
        if not isinstance(d,FileDecision) or d.claim not in known or d.claim in by_claim or d.mode not in ("COPY_UNCHANGED","OMIT") or not _text(d.reason):
            raise ValueError("exact unique claim decision and reason required")
        by_claim[d.claim]=d
    blockers=list(preparation.blockers)
    blockers.extend(("EFFECTIVE_FILE_DECISION_AUTHORITY_UNVERIFIED","FILE_PLAN_NOT_FROZEN","NO_FILE_EXECUTION_AUTHORITY"))
    heroes={h.draft.hero_ref.record_id:h for h in preparation.heroes}
    local_conflicts={ (h.draft.hero_ref.record_id,row) for h in preparation.heroes for col in h.integrity.request.destinations.collisions
        if col.status!="SAME_CONTENT_DUPLICATE_CANDIDATE" for row in col.claims}
    cross_conflicts={claim for col in preparation.cross_hero_conflicts for claim in col.claims}
    rows=[]
    copied=defaultdict(list)
    for claim in preparation.claims:
        row=claim.observation
        ref=row.resource.ref
        hero=heroes[claim.hero_id]
        decision=by_claim.get(claim)
        mode=decision.mode if decision else "UNDECIDED"
        reason=decision.reason if decision else "No explicit file decision"
        origin=None
        if mode=="UNDECIDED":status="FILE_DECISION_REQUIRED"
        elif mode=="OMIT":status="OMISSION_REVIEW_REQUIRED"
        else:
            # A copy request is never inferred from observation/considered set.
            # Restrict it to exact mapped claims and exclude losing FX rows.
            if row.path is None or not _relative_path(row.path) or row.status not in ("HYPOTHETICAL_DESTINATION","FX_TENTATIVE_TOP"):
                raise ValueError("copy request requires mapped non-excluded claim")
            origin=WorkspaceOrigin(row.source,ref)
            # Slot observations must trace to a single considered candidate;
            # explicit force requests must be limited to their recorded subset.
            if row.scope=="SLOT":
                matches=[o.candidate for o in hero.draft.observations if o.scope=="SLOT" and o.source==row.source and o.resource==row.resource]
                if len(matches)!=1 or matches[0] not in hero.draft.review.considered:
                    raise ValueError("slot claim outside considered candidate")
                review=next(r for r in hero.draft.review.rows if r.candidate==matches[0])
                if review.intent=="FORCE_REQUEST" and ref not in review.requested_files:
                    raise ValueError("copy request outside explicit force subset")
            if (claim.hero_id,row) in local_conflicts or claim in cross_conflicts:
                status="COPY_DESTINATION_CONFLICT"
            else:
                # All native eligibility remains unknown, including shared/FX.
                status="COPY_REQUEST_REQUIRES_VALIDATION"
            copied[row.path.casefold()].append(claim)
        if status not in blockers:blockers.append(status)
        rows.append(FileOperationReview(claim,mode,reason,origin,ref.fingerprint if origin else None,status))
    # A repeated request is ambiguous even if its bytes match. Do not count
    # it as eligible coverage or include it in the expected staging set.
    repeated={claim for group in copied.values() if len(group)>1 for claim in group}
    if repeated:
        blockers.append("MULTIPLE_COPY_REQUESTS_SAME_DESTINATION")
        rows=[FileOperationReview(r.claim,r.decision,r.reason,r.origin,r.expected_digest,
            "COPY_DESTINATION_CONFLICT" if r.claim in repeated else r.status) for r in rows]
    if not copied:blockers.append("NO_COPY_REQUESTS")
    coverage=[]
    for h in preparation.heroes:
        uid=h.draft.hero_ref.record_id
        for target in h.integrity.request.required:
            matches=[r for r in rows if r.claim.hero_id==uid and r.claim.observation.source==target.source and r.claim.observation.resource.ref==target.file]
            requests=[r for r in matches if r.decision=="COPY_UNCHANGED"]
            state=("REQUIRED_TARGET_NOT_MAPPED" if not matches else
                "REQUIRED_COPY_DESTINATION_CONFLICT" if any(r.status=="COPY_DESTINATION_CONFLICT" for r in requests) else
                "REQUIRED_COPY_REQUEST_AMBIGUOUS" if len(requests)>1 else
                "REQUIRED_COPY_REQUESTED_RECHECK" if len(requests)==1 and requests[0].status=="COPY_REQUEST_REQUIRES_VALIDATION"
                else "REQUIRED_TARGET_WITHOUT_COPY_REQUEST")
            coverage.append(RequiredCoverage(uid,target,state))
            if state!="REQUIRED_COPY_REQUESTED_RECHECK":blockers.append(state)
    return FilePlanReview(preparation,tuple(by_claim[c] for c in preparation.claims if c in by_claim),tuple(rows),tuple(coverage),tuple(dict.fromkeys(blockers)))

@dataclass(frozen=True,slots=True)
class MetadataFormatProposal:
    filename: str
    ruleset_version: str
    required_fields: tuple[str,...]
    evidence: tuple[str,...]

@dataclass(frozen=True,slots=True)
class MetadataRequirement:
    filename: str
    purpose: str
    supplied_format: MetadataFormatProposal|None
    status: str

@dataclass(frozen=True,slots=True)
class MetadataGenerationReview:
    file_plan: FilePlanReview
    requirements: tuple[MetadataRequirement,...]
    blockers: tuple[str,...]
    status: str="GENERATION_BLOCKED"
    @property
    def generation_allowed(self):return False
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def review_metadata_generation(file_plan,formats=()):
    if not isinstance(file_plan,FilePlanReview) or review_file_plan(file_plan.preparation,file_plan.decisions)!=file_plan:
        raise ValueError("exact current file plan review required")
    if not isinstance(formats,tuple):raise ValueError("explicit format proposals required")
    supplied={}
    for fmt in formats:
        if (not isinstance(fmt,MetadataFormatProposal) or fmt.filename not in ("project.xml","modfiles.txt") or
            fmt.filename in supplied or not _text(fmt.ruleset_version) or not isinstance(fmt.required_fields,tuple) or
            any(not _text(v) for v in fmt.required_fields) or len(set(fmt.required_fields))!=len(fmt.required_fields) or
            not isinstance(fmt.evidence,tuple) or not fmt.evidence or any(not _text(v) for v in fmt.evidence)):
            raise ValueError("explicit unique supplied metadata format required")
        supplied[fmt.filename]=fmt
    blockers=list(file_plan.blockers)
    blockers.extend(("METADATA_SCHEMA_AUTHORITY_UNVERIFIED","NATIVE_MOD_RECOGNITION_UNVERIFIED","METADATA_BYTES_NOT_GENERATED",
        "MANIFEST_LOG_GENERATION_CONTRACT_REQUIRED"))
    purposes={"project.xml":"Custom Mod metadata reference format","modfiles.txt":"Mod file-list reference format",
        "manifest.json":"Configuration restoration reference format","build_log.txt":"Build operation log reference format"}
    requirements=[]
    # Reference filenames are provisional, not approved output destinations.
    for filename in file_plan.preparation.reference_formats:
        fmt=supplied.get(filename)
        status="SUPPLIED_FORMAT_UNVERIFIED" if fmt else "FORMAT_RULES_UNAVAILABLE"
        if any(r.claim.observation.path is not None and
            (r.claim.observation.path.casefold()==filename.casefold() or r.claim.observation.path.casefold().startswith(filename.casefold()+"/"))
            for r in file_plan.rows):
            blockers.append("REFERENCE_METADATA_PATH_OVERLAP:"+filename)
        requirements.append(MetadataRequirement(filename,purposes[filename],fmt,status))
    return MetadataGenerationReview(file_plan,tuple(requirements),tuple(dict.fromkeys(blockers)))
