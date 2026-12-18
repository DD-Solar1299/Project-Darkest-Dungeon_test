"""HS-09 exact, non-authorizing manual slot edit transactions.

Pure session intent only. Explicit verified policy and complete current
inventory are required. No filesystem, persistence or staging authority.
"""
from dataclasses import dataclass,replace
from uuid import UUID
from dd_viewer.shared.models.skin_palette import PaletteDraft
from dd_viewer.shared.models.skin_slot_allocation import SlotIntent,allocate_slots

@dataclass(frozen=True,slots=True)
class SlotOption:
    slot: str
    status: str
    occupants: tuple[UUID,...]=()
    locked: tuple[UUID,...]=()

@dataclass(frozen=True,slots=True)
class ManualSlotState:
    draft: PaletteDraft
    intents: tuple[SlotIntent,...]
    full_scope: bool
    generation: int=0
    @property
    def gate(self):
        result=allocate_slots(self.draft,self.intents,full_scope=self.full_scope)
        return result.status if result.free_slots is None else "EDITABLE_DRAFT"
    @property
    def export_allowed(self):return False

@dataclass(frozen=True,slots=True)
class ManualEdit:
    operation: str
    target: UUID|None=None
    slot: str|None=None
    other: UUID|None=None
    def __post_init__(self):
        if self.operation not in ("ASSIGN","SWAP","LOCK","UNLOCK","RESET_ONE","RESET_ALL"):
            raise ValueError("unsupported manual edit")
        if self.operation=="RESET_ALL":
            if any(v is not None for v in (self.target,self.slot,self.other)):raise ValueError("unexpected reset target")
        elif not isinstance(self.target,UUID):raise ValueError("exact candidate required")
        if self.operation=="ASSIGN":
            if not isinstance(self.slot,str) or not self.slot or self.other is not None:raise ValueError("exact slot required")
        elif self.slot is not None:raise ValueError("unexpected slot")
        if self.operation=="SWAP":
            if not isinstance(self.other,UUID) or self.other==self.target:raise ValueError("distinct candidate required")
        elif self.other is not None:raise ValueError("unexpected second candidate")

@dataclass(frozen=True,slots=True)
class ManualProposal:
    before: ManualSlotState
    edit: ManualEdit
    after: ManualSlotState
    confirmation_required: bool
    changed_ids: tuple[UUID,...]

def start_manual(draft,previous=(),*,full_scope=False):
    # Allocate only to validate the exact input and gate. Do not consume
    # automatic assignments here: manual edits never silently reallocate.
    prior=tuple(previous)
    allocate_slots(draft,prior,full_scope=full_scope)
    by_id={p.candidate.candidate_id:p for p in prior}
    for row in draft.rows:
        c=row.candidate
        if c.candidate_id not in by_id:
            by_id[c.candidate_id]=SlotIntent(c,draft.index_revision,row.assigned_slot)
    return ManualSlotState(draft,tuple(sorted(by_id.values(),key=lambda p:str(p.candidate.candidate_id))),full_scope)

def _rows(state):
    return {r.candidate.candidate_id:r for r in state.draft.rows}

def _selected_claims(state,slot,exclude=()):
    rows=_rows(state)
    return tuple(p for p in state.intents if p.slot==slot and p.candidate.candidate_id not in exclude
        and (r:=rows.get(p.candidate.candidate_id)) is not None and r.selected and r.current_scope and r.candidate==p.candidate)

def slot_options(state):
    if state.gate!="EDITABLE_DRAFT":return ()
    result=[]
    policy=state.draft.policy
    for slot in policy.order:
        claims=_selected_claims(state,slot)
        ids=tuple(p.candidate.candidate_id for p in claims)
        locks=tuple(p.candidate.candidate_id for p in claims if p.locked)
        status=("RESERVED" if slot in policy.reserved else
                "OCCUPIED" if slot in policy.occupied else
                "CONFLICT" if len(ids)>1 else "ASSIGNED" if ids else "AVAILABLE")
        result.append(SlotOption(slot,status,ids,locks))
    return tuple(result)

def prepare_manual(state,edit):
    if not isinstance(state,ManualSlotState) or not isinstance(edit,ManualEdit):raise ValueError("manual state and edit required")
    if state.gate!="EDITABLE_DRAFT":raise ValueError("manual editing blocked by policy, scope or stale intent")
    rows=_rows(state)
    values={p.candidate.candidate_id:p for p in state.intents}
    changes={}
    require_confirm=False
    def exact(cid,*,selected=False):
        row=rows.get(cid)
        p=values.get(cid)
        if row is None or p is None or row.candidate!=p.candidate or not row.current_scope or (selected and not row.selected):
            raise ValueError("current exact candidate required")
        return p
    def usable(slot,exclude):
        if slot not in state.draft.policy.usable:raise ValueError("reserved, occupied or unsupported slot")
        if _selected_claims(state,slot,exclude):raise ValueError("slot claimed by another selected candidate")
    op=edit.operation
    if op=="RESET_ALL":
        for cid in values:
            p=exact(cid)
            changes[cid]=replace(p,slot=None,locked=False)
        require_confirm=True
    else:
        p=exact(edit.target,selected=op in ("ASSIGN","SWAP","LOCK"))
        if op=="ASSIGN":
            usable(edit.slot,(edit.target,))
            changes[edit.target]=replace(p,slot=edit.slot)
            require_confirm=p.locked and p.slot!=edit.slot
        elif op=="SWAP":
            q=exact(edit.other,selected=True)
            if p.slot==q.slot:raise ValueError("two distinct assigned slots required")
            usable(p.slot,(edit.target,edit.other))
            usable(q.slot,(edit.target,edit.other))
            changes[edit.target]=replace(p,slot=q.slot)
            changes[edit.other]=replace(q,slot=p.slot)
            require_confirm=p.locked or q.locked
        elif op=="LOCK":
            usable(p.slot,(edit.target,))
            changes[edit.target]=replace(p,locked=True)
        elif op=="UNLOCK":
            changes[edit.target]=replace(p,locked=False)
        elif op=="RESET_ONE":
            changes[edit.target]=replace(p,slot=None,locked=False)
            require_confirm=True
    changes={cid:p for cid,p in changes.items() if p!=values[cid]}
    if not changes:raise ValueError("no manual change")
    after=replace(state,intents=tuple(changes.get(p.candidate.candidate_id,p) for p in state.intents),generation=state.generation+1)
    return ManualProposal(state,edit,after,require_confirm,tuple(sorted(changes,key=str)))

def apply_manual(current,proposal,*,confirmed=False):
    if type(confirmed) is not bool or not isinstance(proposal,ManualProposal) or current!=proposal.before:
        raise ValueError("stale or invalid manual proposal")
    # Recompute rather than trusting a caller-supplied proposed result.
    if prepare_manual(current,proposal.edit)!=proposal:raise ValueError("manual proposal mismatch")
    if proposal.confirmation_required and not confirmed:raise ValueError("explicit confirmation required")
    return proposal.after

def cancel_manual(current,proposal):
    if not isinstance(proposal,ManualProposal) or current!=proposal.before:raise ValueError("stale manual proposal")
    return current
