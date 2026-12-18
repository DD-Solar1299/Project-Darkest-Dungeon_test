"""HS-08 pure deterministic planned allocation, not game policy or write authority.

Consumes a current PaletteDraft and exact prior intents. No inferred slot range,
filesystem access, UI state, validation approval, staging or export.
"""
from collections import Counter
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.hero_skins import SkinCandidate
from dd_viewer.shared.models.skin_palette import PaletteDraft

@dataclass(frozen=True,slots=True)
class SlotIntent:
    candidate: SkinCandidate
    index_revision: int
    slot: str|None=None
    locked: bool=False
    def __post_init__(self):
        if not isinstance(self.candidate,SkinCandidate) or type(self.index_revision) is not int or self.index_revision<0 or type(self.locked) is not bool:
            raise ValueError("invalid exact slot intent")
        # Preserve even unsupported historical lock labels for diagnosis.
        if self.slot is not None and (not isinstance(self.slot,str) or len(self.slot)>64):
            raise ValueError("invalid slot intent label")

@dataclass(frozen=True,slots=True)
class AllocationRow:
    candidate: SkinCandidate
    selected: bool
    prior_slot: str|None
    locked: bool
    assigned_slot: str|None
    temporary_slot: str|None
    outcome: str
    conflicts: tuple[str,...]=()

@dataclass(frozen=True,slots=True)
class AllocationResult:
    draft: PaletteDraft
    rows: tuple[AllocationRow,...]
    status: str
    free_slots: tuple[str,...]|None
    shortage_count: int|None
    diagnostics: tuple[str,...]=()
    stale_intents: tuple[SlotIntent,...]=()
    @property
    def export_allowed(self):return False
    @property
    def intents(self):
        # Never promote temporary previews to actual capacity. Preserve
        # unselected prior intent and invalid locks for later user resolution.
        stale_ids={p.candidate.candidate_id for p in self.stale_intents}
        return tuple(SlotIntent(r.candidate,self.draft.index_revision,
            r.assigned_slot if r.selected and self.free_slots is not None else r.prior_slot,r.locked)
            for r in self.rows if r.candidate.candidate_id not in stale_ids)+self.stale_intents

def allocate_slots(draft,previous=(),*,full_scope=False):
    if not isinstance(draft,PaletteDraft) or type(full_scope) is not bool:
        raise ValueError("exact palette draft and explicit scope required")
    if (draft.hero_ref,draft.index_revision)!=(draft.policy.hero_ref,draft.policy.index_revision):
        raise ValueError("policy context mismatch")
    by_id={r.candidate.candidate_id:r for r in draft.rows}
    if len(by_id)!=len(draft.rows) or any(r.candidate.target_hero!=draft.hero_ref for r in draft.rows):
        raise ValueError("ambiguous or cross-hero palette")
    prior={}
    stale=[]
    for p in previous:
        if not isinstance(p,SlotIntent) or p.candidate.target_hero!=draft.hero_ref or p.index_revision!=draft.index_revision:
            raise ValueError("prior intent hero/index mismatch")
        cid=p.candidate.candidate_id
        if cid in prior:raise ValueError("duplicate prior intent")
        prior[cid]=p
        if cid not in by_id or by_id[cid].candidate!=p.candidate:stale.append(p)
    # Stable candidate identity is the provisional tie order, not the
    # displayed list, selection click order or game palette order.
    ordered=tuple(sorted(draft.rows,key=lambda r:str(r.candidate.candidate_id)))
    def intent(row):
        p=prior.get(row.candidate.candidate_id)
        if p is not None and p.candidate==row.candidate:return p
        return SlotIntent(row.candidate,draft.index_revision,row.assigned_slot)
    stale=tuple(sorted(stale,key=lambda p:str(p.candidate.candidate_id)))
    gate=("POLICY_UNKNOWN" if draft.policy.verification!="VERIFIED" else
        "STALE_INTENT" if stale else
        "INCOMPLETE_SCOPE" if not full_scope or draft.coverage!="COMMITTED_PATH_CANDIDATES_ONLY" or any(not r.current_scope for r in ordered) else None)
    if gate:
        rows=tuple(AllocationRow(r.candidate,r.selected,intent(r).slot,intent(r).locked,
            None,None,"BLOCKED",(gate,)) for r in ordered)
        return AllocationResult(draft,rows,gate,None,None,(gate,),stale)
    usable=draft.policy.usable
    free=set(usable)
    selected=tuple(r for r in ordered if r.selected)
    locks=Counter(intent(r).slot for r in selected if intent(r).locked and intent(r).slot is not None)
    assignments={}
    def put(r,slot,outcome,conflicts=(),temporary=None):
        p=intent(r)
        assignments[r.candidate.candidate_id]=AllocationRow(r.candidate,r.selected,p.slot,p.locked,slot,temporary,outcome,conflicts)
    # Lock claims first; duplicate/invalid claims retained exactly, not
    # silently moved or treated as a valid assignment.
    for r in selected:
        p=intent(r)
        if not p.locked:continue
        issues=[]
        if p.slot is None:issues.append("LOCK_WITHOUT_SLOT")
        elif p.slot not in draft.policy.allowed:issues.append("OUT_OF_RANGE")
        else:
            if p.slot in draft.policy.reserved:issues.append("RESERVED_SLOT")
            if p.slot in draft.policy.occupied:issues.append("OCCUPIED_SLOT")
        if p.slot is not None and locks[p.slot]>1:issues.append("DUPLICATE_LOCK")
        if p.slot in usable:free.discard(p.slot)
        put(r,p.slot,"LOCK_CONFLICT" if issues else "RETAINED_LOCK",tuple(issues))
    # Retain eligible earlier values before assigning any new value.
    for r in selected:
        if r.candidate.candidate_id in assignments:continue
        p=intent(r)
        if p.slot in free:
            free.remove(p.slot)
            put(r,p.slot,"RETAINED")
    shortage=0
    for r in selected:
        if r.candidate.candidate_id in assignments:continue
        p=intent(r)
        slot=next((s for s in usable if s in free),None)
        if slot is None:
            shortage+=1
            put(r,None,"UNASSIGNED",("NO_FREE_SLOT",))
        else:
            free.remove(slot)
            put(r,slot,"CHANGED" if p.slot is not None else "ASSIGNED")
    # Temporary slots do not consume actual remaining capacity; preview
    # distinct free labels only. Deselected locks are retained, not reserved.
    actual_free=tuple(s for s in usable if s in free)
    temp=iter(actual_free)
    for r in ordered:
        if r.selected:continue
        p=intent(r)
        if p.locked:put(r,None,"UNSELECTED_LOCK_RETAINED")
        else:
            slot=next(temp,None)
            put(r,None,"TEMPORARY" if slot is not None else "NOT_SELECTED",temporary=slot)
    rows=tuple(assignments[r.candidate.candidate_id] for r in ordered)
    issues=tuple(sorted({i for r in rows for i in r.conflicts}))
    return AllocationResult(draft,rows,"CONFLICT_OR_SHORTAGE" if issues else "DRAFT_ALLOCATED",actual_free,shortage,issues)
