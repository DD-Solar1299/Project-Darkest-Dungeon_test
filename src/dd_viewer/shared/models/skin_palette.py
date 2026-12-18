"""HS-06 exact-context palette projection and pure, non-authorizing draft operations.

No game policy is inferred from observed folder suffixes. A verified policy
fixture can exercise draft changes, but production has no verified provider.
No file operations, Workspace persistence, or export authorization.
"""
from dataclasses import dataclass,replace
from uuid import UUID
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinScanResult

@dataclass(frozen=True,slots=True)
class SlotPolicy:
    hero_ref: RecordRef
    index_revision: int
    allowed: tuple[str,...]=()
    reserved: tuple[str,...]=()
    occupied: tuple[str,...]=()
    prefix: str|None=None
    order: tuple[str,...]=()
    evidence: tuple[str,...]=()
    verification: str="UNKNOWN"
    def __post_init__(self):
        if self.hero_ref.entity_type!="hero_class" or self.hero_ref.record_revision is None or type(self.index_revision) is not int or self.index_revision<0:
            raise ValueError("exact hero/index required")
        if self.verification not in ("UNKNOWN","VERIFIED"):raise ValueError("invalid policy status")
        for slots in (self.allowed,self.reserved,self.occupied,self.order):
            if not isinstance(slots,tuple) or any(not isinstance(s,str) or len(s)!=1 or not s.isascii() or not s.isalpha() for s in slots) or len(set(slots))!=len(slots):
                raise ValueError("invalid explicit slot labels")
        if self.verification=="VERIFIED":
            if not self.allowed or not self.evidence or any(not isinstance(v,str) or not v.strip() for v in self.evidence) or not self.prefix:
                raise ValueError("verified policy requires explicit evidence and prefix")
            if set(self.order)!=set(self.allowed) or not set(self.reserved+self.occupied)<=set(self.allowed):
                raise ValueError("inconsistent slot policy")
    @property
    def usable(self):
        return tuple(s for s in self.order if s not in self.reserved and s not in self.occupied) if self.verification=="VERIFIED" else ()

@dataclass(frozen=True,slots=True)
class PaletteRow:
    candidate: SkinCandidate
    selected: bool
    current_scope: bool
    assigned_slot: str|None=None
    @property
    def assignment_status(self):
        if not self.current_scope:return "OUTSIDE_CURRENT_SCOPE"
        if not self.selected:return "NOT_SELECTED"
        return "DRAFT_ASSIGNED" if self.assigned_slot is not None else "UNASSIGNED"

@dataclass(frozen=True,slots=True)
class PaletteDraft:
    hero_ref: RecordRef
    index_revision: int
    policy: SlotPolicy
    rows: tuple[PaletteRow,...]
    observed_default: str|None
    default_reason: str
    coverage: str
    @property
    def selected_count(self):return sum(r.selected for r in self.rows)
    @property
    def unassigned_count(self):return sum(r.selected and r.assigned_slot is None for r in self.rows)
    @property
    def capacity(self):return len(self.policy.usable) if self.policy.verification=="VERIFIED" else None
    @property
    def export_allowed(self):return False

def project_palette(report,selected,*,policy=None):
    if not isinstance(report,SkinScanResult):raise ValueError("current scan required")
    context=(report.hero_ref,report.index_revision)
    policy=policy if policy is not None else SlotPolicy(*context)
    if (policy.hero_ref,policy.index_revision)!=context:raise ValueError("policy context mismatch")
    known={c.candidate_id:c for c in report.candidates}
    if len(known)!=len(report.candidates):raise ValueError("ambiguous candidate ID")
    selected=tuple(selected)
    chosen={c.candidate_id:c for c in selected}
    if len(chosen)!=len(selected):raise ValueError("duplicate selection")
    sources={s.source.source_id:s.source for s in report.sources}
    for c in (*known.values(),*chosen.values()):
        if c.target_hero!=report.hero_ref:raise ValueError("cross-hero candidate")
        if c.source.source_id in sources and c.source!=sources[c.source.source_id]:
            raise ValueError("source revision mismatch")
    for cid,c in chosen.items():
        if c.source.source_id in sources and known.get(cid)!=c:
            raise ValueError("stale selected candidate")
    all_rows={**chosen,**known}
    rows=tuple(PaletteRow(c,cid in chosen,cid in known) for cid,c in sorted(all_rows.items(),
        key=lambda item:(item[1].original_slot.casefold(),item[1].source.source_type.value,str(item[1].source.source_id),str(item[0]))))
    return PaletteDraft(*context,policy,rows,report.default_skin_id,report.default_reason,report.coverage)

def change_slot(draft,candidate_id,slot):
    """Pure planned change; no actual output. Only explicit verified policy."""
    if draft.policy.verification!="VERIFIED" or slot not in draft.policy.usable:raise ValueError("slot policy unavailable or slot not usable")
    row=next((r for r in draft.rows if r.candidate.candidate_id==candidate_id),None)
    if row is None or not row.selected or not row.current_scope:raise ValueError("current selected candidate required")
    if any(r.candidate.candidate_id!=candidate_id and r.assigned_slot==slot for r in draft.rows):
        raise ValueError("slot already assigned")
    return replace(draft,rows=tuple(replace(r,assigned_slot=slot) if r==row else r for r in draft.rows))

def exchange_slots(draft,first,second):
    if draft.policy.verification!="VERIFIED" or first==second:raise ValueError("verified policy and distinct candidates required")
    a=next((r for r in draft.rows if r.candidate.candidate_id==first),None)
    b=next((r for r in draft.rows if r.candidate.candidate_id==second),None)
    if any(r is None or not r.selected or not r.current_scope or r.assigned_slot not in draft.policy.usable for r in (a,b)):
        raise ValueError("two current assigned candidates required")
    if a.assigned_slot==b.assigned_slot:raise ValueError("duplicate assignments")
    return replace(draft,rows=tuple(replace(r,assigned_slot=b.assigned_slot) if r==a else replace(r,assigned_slot=a.assigned_slot) if r==b else r for r in draft.rows))
