"""Synthetic slot policies only; not evidence of native game slots."""
from dataclasses import replace
from uuid import UUID,uuid4
import pytest
from dd_viewer.shared.models.identity import SourceType,SourceStatus,SourceRef,RecordRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinSourceObservation,SkinScanResult
from dd_viewer.shared.models.skin_palette import SlotPolicy,project_palette
from dd_viewer.shared.models.skin_slot_allocation import SlotIntent,allocate_slots

def fixture(count=6):
    src=SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),1,SourceStatus.VALID)
    hero=RecordRef("hero_class",uuid4(),"alpha",src.source_type,src.source_id,record_revision=1)
    cs=tuple(SkinCandidate(UUID(int=i+1),hero,src,"heroes/alpha","heroes/alpha/skin_"+str(i),"A","skin_","EXACT_HERO_CONTEXT",()) for i in range(count))
    report=SkinScanResult(hero,9,(SkinSourceObservation(src,"COMMITTED_INVENTORY",True,cs),),None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    p=SlotPolicy(hero,9,("A","B","C","D","E"),("A",),("E",),"alpha_",("D","C","B","A","E"),("synthetic policy only",),"VERIFIED")
    return cs,report,p

def test_auto_priority_retention_temporary_and_stability():
    cs,report,p=fixture()
    d=project_palette(report,cs[:2],policy=p)
    previous=(SlotIntent(cs[1],9,"B",True),SlotIntent(cs[0],9,"C"))
    r=allocate_slots(d,previous,full_scope=True)
    assert r.status=="DRAFT_ALLOCATED" and r.free_slots==("D",) and r.shortage_count==0
    a,b,c,*rest=r.rows
    assert (a.assigned_slot,a.outcome)==("C","RETAINED")
    assert (b.assigned_slot,b.outcome,b.locked)==("B","RETAINED_LOCK",True)
    assert c.temporary_slot=="D" and c.assigned_slot is None
    assert all(x.temporary_slot is None for x in rest)
    assert all(x.candidate.original_slot=="A" for x in r.rows) and not r.export_allowed
    reverse=replace(d,rows=tuple(reversed(d.rows)))
    assert allocate_slots(reverse,tuple(reversed(previous)),full_scope=True).rows==r.rows
    # Select temporary candidate, then deselect prior locked candidate.
    d2=project_palette(report,(cs[0],cs[2],cs[3]),policy=p)
    next_r=allocate_slots(d2,r.intents,full_scope=True)
    assert next_r.rows[0].assigned_slot=="C"
    assert next_r.rows[1].outcome=="UNSELECTED_LOCK_RETAINED"
    assert next_r.rows[1].assigned_slot is None and next_r.rows[1].prior_slot=="B"
    assert next_r.rows[2].assigned_slot=="D" and next_r.rows[3].assigned_slot=="B"
    assert next_r.free_slots==() and next_r.shortage_count==0
    assert next_r.intents[1].slot=="B" and next_r.intents[1].locked

def test_auto_lock_conflicts_and_shortage_are_not_repaired():
    cs,report,p=fixture()
    d=project_palette(report,cs,policy=p)
    previous=(SlotIntent(cs[0],9,"B",True),SlotIntent(cs[1],9,"B",True),
        SlotIntent(cs[2],9,"A",True),SlotIntent(cs[3],9,"Z",True),SlotIntent(cs[4],9,"E",True))
    r=allocate_slots(d,previous,full_scope=True)
    assert r.status=="CONFLICT_OR_SHORTAGE" and not r.export_allowed
    assert [x.assigned_slot for x in r.rows[:5]]==["B","B","A","Z","E"]
    assert r.rows[0].conflicts==r.rows[1].conflicts==("DUPLICATE_LOCK",)
    assert r.rows[2].conflicts==("RESERVED_SLOT",) and r.rows[3].conflicts==("OUT_OF_RANGE",)
    assert r.rows[4].conflicts==("OCCUPIED_SLOT",)
    assert r.rows[5].assigned_slot=="D" and r.free_slots==("C",)
    # Unlocked invalid or competing previous values are changed deterministically.
    previous=(SlotIntent(cs[0],9,"Z"),SlotIntent(cs[1],9,"C"),SlotIntent(cs[2],9,"C"))
    r=allocate_slots(d,previous,full_scope=True)
    assert [(x.assigned_slot,x.outcome) for x in r.rows[:3]]==[("D","CHANGED"),("C","RETAINED"),("B","CHANGED")]
    assert r.shortage_count==3 and r.free_slots==()
    assert all(x.outcome=="UNASSIGNED" for x in r.rows[3:])

def test_auto_unknown_stale_scope_and_hero_isolation():
    cs,report,p=fixture()
    old=SlotIntent(cs[0],9,"Z",True)
    d=project_palette(report,cs[:1])
    result=allocate_slots(d,(old,),full_scope=True)
    assert result.status=="POLICY_UNKNOWN" and result.free_slots is None and result.shortage_count is None
    assert result.rows[0].assigned_slot is None and result.intents[0]==old and not result.export_allowed
    d=project_palette(report,cs[:1],policy=p)
    assert allocate_slots(d).status=="INCOMPLETE_SCOPE"
    assert allocate_slots(replace(d,coverage="PARTIAL_INVENTORY"),full_scope=True).status=="INCOMPLETE_SCOPE"
    stale=SlotIntent(replace(cs[0],original_slot="B"),9,"B",True)
    result=allocate_slots(d,(stale,),full_scope=True)
    assert result.status=="STALE_INTENT" and result.stale_intents==(stale,) and result.rows[0].assigned_slot is None
    assert allocate_slots(d,result.intents,full_scope=True).stale_intents==(stale,)
    with pytest.raises(ValueError):allocate_slots(d,(replace(old,index_revision=8),),full_scope=True)
    with pytest.raises(ValueError):allocate_slots(d,(old,old),full_scope=True)
    others,other_report,other_policy=fixture()
    other=project_palette(other_report,others[:1],policy=other_policy)
    with pytest.raises(ValueError):allocate_slots(other,(old,),full_scope=True)
    assert allocate_slots(other,full_scope=True).rows[0].assigned_slot=="D"
    assert allocate_slots(d,full_scope=True).rows[0].assigned_slot=="D"
