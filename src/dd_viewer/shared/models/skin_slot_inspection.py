"""HS-10 non-mutating slot claim inspection. Not A14 export validation.

Inspect actual manual intents or a computed automatic draft, never silently
repair claims while checking. Native policy and inventory completeness remain gates.
"""
from collections import defaultdict
from dataclasses import dataclass
from dd_viewer.shared.models.hero_skins import SkinCandidate
from dd_viewer.shared.models.skin_palette import PaletteDraft
from dd_viewer.shared.models.skin_slot_allocation import AllocationResult,SlotIntent,allocate_slots
from dd_viewer.shared.models.skin_slot_edit import ManualSlotState

@dataclass(frozen=True,slots=True)
class SlotClaim:
    candidate: SkinCandidate
    selected: bool
    requested_slot: str|None
    applied_slot: str|None
    locked: bool
    temporary_slot: str|None
    issues: tuple[str,...]

@dataclass(frozen=True,slots=True)
class SlotConflict:
    code: str
    slot: str|None
    candidates: tuple[SkinCandidate,...]

@dataclass(frozen=True,slots=True)
class SlotUsage:
    usable: int|None
    used: int|None
    remaining: int|None
    selected: int
    locked_selected: int
    locked_unselected: int
    unassigned_selected: int
    unresolved_selected: int
    temporary: int
    capacity_shortage: int|None

@dataclass(frozen=True,slots=True)
class SlotInspection:
    draft: PaletteDraft
    mode: str
    status: str
    rows: tuple[SlotClaim,...]
    conflicts: tuple[SlotConflict,...]
    usage: SlotUsage
    free_slots: tuple[str,...]|None
    blockers: tuple[str,...]
    @property
    def export_allowed(self):return False

def inspect_manual(state):
    if not isinstance(state,ManualSlotState):raise ValueError("manual state required")
    # Reuse the allocation input/scope gate only, not the repaired values.
    gate=allocate_slots(state.draft,state.intents,full_scope=state.full_scope)
    return _inspect(state.draft,state.intents,gate,{},"MANUAL_INTENT")

def inspect_allocation(result):
    if not isinstance(result,AllocationResult):raise ValueError("allocation result required")
    # Validate the originating prior inputs and scope; for a blocked
    # result preserve its existing blocker rather than assuming full scope.
    stale_ids={s.candidate.candidate_id for s in result.stale_intents}
    previous=tuple(SlotIntent(r.candidate,result.draft.index_revision,r.prior_slot,r.locked)
        for r in result.rows if r.candidate.candidate_id not in stale_ids)+result.stale_intents
    gate=allocate_slots(result.draft,previous,full_scope=result.free_slots is not None)
    if gate!=result:
        raise ValueError("allocation result does not match deterministic inputs")
    temporary={r.candidate.candidate_id:r.temporary_slot for r in result.rows if r.temporary_slot is not None}
    return _inspect(result.draft,result.intents,gate,temporary,"AUTOMATIC_RESULT")

def _inspect(draft,intents,gate,temporary,mode):
    known={r.candidate.candidate_id:r for r in draft.rows}
    values={p.candidate.candidate_id:p for p in intents}
    policy=draft.policy
    valid=gate.free_slots is not None
    groups=defaultdict(list)
    rows=[]
    issues_by_id=defaultdict(list)
    conflicts=[]
    def add(code,slot,candidates):
        candidates=tuple(sorted(candidates,key=lambda c:str(c.candidate_id)))
        conflicts.append(SlotConflict(code,slot,candidates))
        for c in candidates:issues_by_id[c.candidate_id].append(code)
    exact={}
    for cid,row in known.items():
        p=values.get(cid)
        if p is None:p=SlotIntent(row.candidate,draft.index_revision,row.assigned_slot)
        if p.candidate!=row.candidate:continue
        exact[cid]=p
        if row.selected and p.slot is not None:groups[p.slot].append(row.candidate)
    # Duplicate claims are directly observable even if slot rules are unknown.
    for slot,candidates in sorted(groups.items()):
        if len(candidates)>1:add("DUPLICATE_SLOT",slot,candidates)
    for p in gate.stale_intents:
        add("STALE_INTENT",p.slot,(p.candidate,))
    for cid,row in sorted(known.items(),key=lambda item:str(item[0])):
        p=exact.get(cid)
        if p is None:continue
        if not row.selected:continue
        if p.slot is None:
            add("LOCK_WITHOUT_SLOT" if p.locked else "UNASSIGNED",None,(row.candidate,))
        elif policy.verification=="VERIFIED":
            if p.slot not in policy.allowed:add("OUT_OF_RANGE",p.slot,(row.candidate,))
            else:
                if p.slot in policy.reserved:add("RESERVED_SLOT",p.slot,(row.candidate,))
                if p.slot in policy.occupied:add("OCCUPIED_SLOT",p.slot,(row.candidate,))
    for cid,row in sorted(known.items(),key=lambda item:str(item[0])):
        p=exact.get(cid)
        requested=p.slot if p else None
        locked=p.locked if p else False
        applied=requested if row.selected and valid and not issues_by_id[cid] else None
        rows.append(SlotClaim(row.candidate,row.selected,requested,applied,locked,
            temporary.get(cid) if valid and not row.selected else None,tuple(dict.fromkeys(issues_by_id[cid]))))
    selected=tuple(r for r in rows if r.selected)
    used_claims={s for s in groups if s in policy.usable} if valid else None
    free=tuple(s for s in policy.usable if s not in used_claims) if valid else None
    usage=SlotUsage(len(policy.usable) if valid else None,len(used_claims) if valid else None,
        len(free) if valid else None,len(selected),sum(r.locked for r in selected),
        sum(r.locked for r in rows if not r.selected),sum(r.requested_slot is None for r in selected),
        sum(r.applied_slot is None for r in selected),sum(r.temporary_slot is not None for r in rows),
        max(0,len(selected)-len(policy.usable)) if valid else None)
    blockers=tuple(dict.fromkeys((() if valid else (gate.status,))+tuple(c.code for c in conflicts)))
    status="VALIDATION_REQUIRED" if not valid else "CONFLICT_OR_UNASSIGNED" if conflicts else "DRAFT_SLOT_CHECK_CLEAR"
    # Clear is only a local slot check, not compatibility or export readiness.
    return SlotInspection(draft,mode,status,tuple(rows),tuple(conflicts),usage,free,blockers)
