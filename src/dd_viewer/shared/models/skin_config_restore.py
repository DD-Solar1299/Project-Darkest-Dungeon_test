"""HS-18 non-authorizing restoration of exactly matched historical intent.

No persisted validation, policy, force consent, automatic substitutes or writes.
All-or-nothing proposal: unresolved historical rows remain in the document.
"""
from dataclasses import dataclass
from dd_viewer.shared.models.skin_config import LoadProposal,RestoreReview,accept_load
from dd_viewer.shared.models.skin_merge_plan import HeroPlanInput,SkinPackDraft,project_skin_pack
from dd_viewer.shared.models.skin_palette import project_palette
from dd_viewer.shared.models.skin_slot_allocation import SlotIntent
from dd_viewer.shared.models.skin_slot_edit import start_manual
from dd_viewer.shared.models.skin_merge_review import request_exclusion
from dd_viewer.shared.models.skin_fx import FxSelection,discover_fx,set_fx_enabled
from dd_viewer.shared.models.skin_fx_priority import FxPriority,set_priority

@dataclass(frozen=True,slots=True)
class RestoreProjection:
    review: RestoreReview
    draft: SkinPackDraft|None
    blockers: tuple[str,...]
    status: str
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def project_restored_intents(proposal,current,saved,reports,*,confirmed=False):
    if not isinstance(proposal,LoadProposal):raise ValueError("exact load proposal required")
    review=accept_load(proposal,current,saved,reports,confirmed=confirmed)
    benign={"INVENTORY_MATCH_AT_SCAN","EXACT_OBSERVATION_MATCH_RECHECK","LOCK_RECHECK_REQUIRED"}
    unresolved=tuple(dict.fromkeys(f.status for f in review.findings if f.status not in benign))
    blockers=(*review.blockers,*unresolved)
    if unresolved:
        return RestoreProjection(review,None,blockers,"HISTORICAL_ONLY")
    by_hero={r.hero_ref.record_id:r for r in reports}
    inputs=[]
    for h in review.config.heroes:
        report=by_hero[h.hero.record_id]
        # A complete-looking inventory cannot establish native rules; no
        # restored policy or full-scope flag is considered authoritative.
        if report.coverage!="COMMITTED_PATH_CANDIDATES_ONLY":
            return RestoreProjection(review,None,(*blockers,"INCOMPLETE_SCAN"),"HISTORICAL_ONLY")
        candidates={c.candidate_id:c for c in report.candidates}
        selected=tuple(candidates[r.candidate_id] for r in h.candidates if r.selected)
        prior=tuple(SlotIntent(candidates[r.candidate_id],report.index_revision,r.requested_slot,r.locked) for r in h.candidates)
        manual=start_manual(project_palette(report,selected),prior,full_scope=False)
        intents=tuple(request_exclusion(report,selected,candidates[r.candidate_id]) for r in h.candidates if r.review=="EXCLUDE")
        catalog=discover_fx(report)
        providers={p.provider_id:p for p in catalog.providers}
        selection=FxSelection(catalog)
        priority=FxPriority(catalog)
        try:
            for row in h.fx:
                p=providers[row.provider_id]
                if row.enabled:selection=set_fx_enabled(selection,p,True)
                if row.priority is not None:priority=set_priority(selection,priority,p,row.priority)
        except ValueError:
            return RestoreProjection(review,None,(*blockers,"FX_INTENT_RECHECK_FAILED"),"HISTORICAL_ONLY")
        inputs.append(HeroPlanInput(report,selected,manual,intents,selection,priority))
    draft=project_skin_pack(tuple(inputs))
    return RestoreProjection(review,draft,(*blockers,"FRESH_VALIDATION_REQUIRED"),"SESSION_DRAFT_RECHECK_REQUIRED")
