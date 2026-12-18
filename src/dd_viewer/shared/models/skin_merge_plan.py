"""HS-07 hero merge draft projection, not an A16 frozen SkinPackPlan.

Read-only session inputs; no inferred effective membership or destination,
no file operations, Workspace identity, validation authority or staging.
"""
from dataclasses import dataclass
from dd_viewer.shared.models.identity import RecordRef,SourceRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinResourceCandidate,SkinScanResult,SkinPreview
from dd_viewer.shared.models.skin_palette import project_palette
from dd_viewer.shared.models.skin_slot_edit import ManualSlotState
from dd_viewer.shared.models.skin_slot_inspection import SlotInspection,inspect_manual
from dd_viewer.shared.models.skin_merge_review import MergeIntent,MergeReview,review_merge
from dd_viewer.shared.models.skin_fx import FxSelection,discover_fx
from dd_viewer.shared.models.skin_fx_priority import FxPriority,resolve_fx_priority
from dd_viewer.shared.models.skin_fx_sets import FxSetInspection,inspect_fx_sets
from dd_viewer.shared.models.skin_resource_inspection import ROLES

@dataclass(frozen=True,slots=True)
class HeroPlanInput:
    report: SkinScanResult
    selected: tuple[SkinCandidate,...]
    manual: ManualSlotState
    intents: tuple[MergeIntent,...]
    fx_selection: FxSelection
    fx_priority: FxPriority
    preview: SkinPreview|None=None

@dataclass(frozen=True,slots=True)
class PlannedCandidate:
    candidate: SkinCandidate
    original_slot: str
    requested_slot: str|None
    checked_slot: str|None # local slot check, never applied output
    locked: bool
    intent: str
    review_status: str
    slot_issues: tuple[str,...]
    review_reasons: tuple[str,...]
    requested_files: tuple
    destination_folder: str|None=None

@dataclass(frozen=True,slots=True)
class ResourcePlanObservation:
    source: SourceRef
    resource: SkinResourceCandidate
    candidate: SkinCandidate|None
    scope: str
    disposition: str="OBSERVED_ONLY"
    destination: str|None=None

@dataclass(frozen=True,slots=True)
class HeroMergeDraft:
    inputs: HeroPlanInput
    hero_ref: RecordRef
    index_revision: int
    sources: tuple[SourceRef,...]
    candidates: tuple[PlannedCandidate,...]
    slots: SlotInspection
    review: MergeReview
    fx: FxSetInspection
    observations: tuple[ResourcePlanObservation,...]
    blockers: tuple[str,...]
    status: str="DRAFT_BLOCKED"
    @property
    def staging_allowed(self):return False
    @property
    def merge_allowed(self):return False
    @property
    def export_allowed(self):return False

@dataclass(frozen=True,slots=True)
class SkinPackDraft:
    index_revision: int
    heroes: tuple[HeroMergeDraft,...]
    blockers: tuple[str,...]
    status: str="DRAFT_BLOCKED"
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def project_hero_merge(inputs):
    if not isinstance(inputs,HeroPlanInput) or not isinstance(inputs.report,SkinScanResult) or not isinstance(inputs.manual,ManualSlotState):
        raise ValueError("exact current hero inputs required")
    report=inputs.report
    if not isinstance(inputs.selected,tuple) or not isinstance(inputs.intents,tuple):
        raise ValueError("explicit immutable selection and intents required")
    if report.hero_ref.entity_type!="hero_class" or report.hero_ref.record_revision is None or type(report.index_revision) is not int or report.index_revision<0:
        raise ValueError("exact hero and index required")
    # A projection must be reproducible from the current scan and selection.
    expected=project_palette(report,inputs.selected,policy=inputs.manual.draft.policy)
    if inputs.manual.draft!=expected:raise ValueError("palette does not match current selection")
    slots=inspect_manual(inputs.manual)
    review=review_merge(report,inputs.selected,inputs.intents,preview=inputs.preview)
    if not isinstance(inputs.fx_selection,FxSelection) or inputs.fx_selection.catalog!=discover_fx(report):
        raise ValueError("FX catalog does not match current scan")
    fx=inspect_fx_sets(resolve_fx_priority(inputs.fx_selection,inputs.fx_priority))
    claims={r.candidate.candidate_id:r for r in slots.rows if r.selected}
    rows=[]
    observations=[]
    current=set(report.candidates)
    considered=set(review.considered)
    roots=set()
    for r in review.rows:
        c=r.candidate
        claim=claims[c.candidate_id]
        rows.append(PlannedCandidate(c,c.original_slot,claim.requested_slot,claim.applied_slot,claim.locked,r.intent,r.review_status,claim.issues,r.reasons,r.requested_files))
        if c not in current or c not in considered:continue
        roots.add((c.source.source_id,c.hero_folder))
        for resource in c.files:
            if resource.role not in ROLES:continue
            scope="SLOT_FX_OBSERVATION" if resource.role.startswith("FX_") else "SLOT"
            observations.append(ResourcePlanObservation(c.source,resource,c,scope))
    for s in report.sources:
        folders=tuple(folder for sid,folder in roots if sid==s.source.source_id)
        for resource in s.shared_resources:
            if resource.role.startswith("SHARED_") and resource.role[7:] in ROLES and any(resource.ref.path.startswith(folder+"/") for folder in folders):
                observations.append(ResourcePlanObservation(s.source,resource,None,
                    "SHARED_FX_OBSERVATION" if resource.role.startswith("SHARED_FX_") else "SHARED_OBSERVATION"))
    # FX intent is independent. Its priority result retains full exact claims;
    # shared/slot observations above are not extra copy operations.
    blockers=["EFFECTIVE_RESOURCE_MEMBERSHIP_UNVERIFIED","DESTINATION_POLICY_UNVERIFIED",
        "FULL_DEPENDENCY_VALIDATION_REQUIRED","NO_AUTOMATIC_SKELETON_CONVERSION",
        "WORKSPACE_STAGING_NOT_IMPLEMENTED","A14_VALIDATION_REQUIRED"]
    if not review.selected and not inputs.fx_selection.enabled_ids:blockers.append("NO_SELECTION")
    if review.selected and not review.considered:blockers.append("ALL_SKINS_MANUALLY_EXCLUDED")
    if review.selected and any(r.review_status!="AUTO_REVIEW_CANDIDATE" for r in review.rows if r.intent!="EXCLUDE"):
        blockers.append("SKIN_REVIEW_UNRESOLVED")
    # Prefix domain-specific blockers so an observed path conflict cannot be
    # mistaken for a validated output collision.
    blockers.extend("SLOT:"+b for b in slots.blockers)
    blockers.extend("RESOURCE:"+b for b in review.inspection.blockers)
    blockers.extend("FX:"+b for b in fx.blockers)
    return HeroMergeDraft(inputs,report.hero_ref,report.index_revision,tuple(sorted((s.source for s in report.sources),key=lambda s:str(s.source_id))),
        tuple(rows),slots,review,fx,tuple(sorted(observations,key=lambda o:(str(o.source.source_id),o.resource.ref.path,o.resource.role,str(o.candidate.candidate_id) if o.candidate else ""))),
        tuple(dict.fromkeys(blockers)))

def project_skin_pack(inputs):
    """Aggregate explicit per-hero inputs, never merge their selections."""
    if not isinstance(inputs,tuple) or not inputs:raise ValueError("nonempty hero input tuple required")
    drafts=tuple(project_hero_merge(item) for item in inputs)
    if len({d.hero_ref.record_id for d in drafts})!=len(drafts):raise ValueError("duplicate hero record")
    if len({d.index_revision for d in drafts})!=1:raise ValueError("mixed index revisions")
    sources={}
    for d in drafts:
        for source in d.sources:
            if source.source_id in sources and sources[source.source_id]!=source:raise ValueError("mixed source revisions")
            sources[source.source_id]=source
    blockers=["MULTI_HERO_DESTINATION_VALIDATION_REQUIRED","A14_VALIDATION_REQUIRED"]
    if len({d.hero_ref.data_id.casefold() for d in drafts})!=len(drafts):blockers.append("HERO_DATA_ID_COLLISION_REQUIRES_DESTINATION_POLICY")
    return SkinPackDraft(drafts[0].index_revision,tuple(sorted(drafts,key=lambda d:str(d.hero_ref.record_id))),tuple(blockers))
