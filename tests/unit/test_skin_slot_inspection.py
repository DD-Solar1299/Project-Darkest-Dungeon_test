"""HS-10: synthetic exact policies, not native game acceptance."""
from dataclasses import replace
from uuid import UUID,uuid4
import pytest
from dd_viewer.shared.models.identity import SourceType,SourceStatus,SourceRef,RecordRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinSourceObservation,SkinScanResult
from dd_viewer.shared.models.skin_palette import SlotPolicy,project_palette
from dd_viewer.shared.models.skin_slot_allocation import SlotIntent,allocate_slots
from dd_viewer.shared.models.skin_slot_edit import ManualEdit,start_manual,prepare_manual,apply_manual
from dd_viewer.shared.models.skin_slot_inspection import inspect_manual,inspect_allocation

def fixture():
    a=SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),1,SourceStatus.VALID)
    b=SourceRef(uuid4(),SourceType.STEAM_MOD,uuid4(),1,SourceStatus.VALID,"12345")
    hero=RecordRef("hero_class",uuid4(),"alpha",a.source_type,a.source_id,record_revision=1)
    cs=tuple(SkinCandidate(UUID(int=i+1),hero,src,"heroes/alpha","heroes/alpha/skin_"+str(i),"A","skin_","HERO_ID_PATH_CANDIDATE",()) for i,src in enumerate((a,b,a,b,a,b)))
    report=SkinScanResult(hero,9,tuple(SkinSourceObservation(src,"COMMITTED_INVENTORY",True,tuple(c for c in cs if c.source==src)) for src in (a,b)),None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    policy=SlotPolicy(hero,9,("A","B","C","D","E"),("A",),("E",),"alpha_",("D","C","B","A","E"),("synthetic only",),"VERIFIED")
    return cs,report,policy

def test_manual_conflicts_do_not_auto_repair_and_usage_distinct():
    cs,report,p=fixture()
    draft=project_palette(report,cs[:5],policy=p)
    prior=(SlotIntent(cs[0],9,"B",True),SlotIntent(cs[1],9,"B",True),SlotIntent(cs[2],9,"A"),
        SlotIntent(cs[3],9,"Z"),SlotIntent(cs[5],9,"C",True))
    state=start_manual(draft,prior,full_scope=True)
    result=inspect_manual(state)
    assert result.status=="CONFLICT_OR_UNASSIGNED" and not result.export_allowed
    assert {c.code for c in result.conflicts}=={"DUPLICATE_SLOT","RESERVED_SLOT","OUT_OF_RANGE","UNASSIGNED"}
    duplicate=next(c for c in result.conflicts if c.code=="DUPLICATE_SLOT")
    assert duplicate.slot=="B" and duplicate.candidates==cs[:2] and duplicate.candidates[0].source!=duplicate.candidates[1].source
    assert result.rows[0].locked and result.rows[0].requested_slot=="B" and result.rows[0].applied_slot is None
    u=result.usage
    assert (u.usable,u.used,u.remaining,u.selected,u.locked_selected,u.locked_unselected,u.unassigned_selected,u.unresolved_selected,u.capacity_shortage)==(3,1,2,5,2,1,1,5,2)
    assert result.free_slots==("D","C") and state.intents[1].slot=="B"
    moved=apply_manual(state,prepare_manual(state,ManualEdit("ASSIGN",cs[1].candidate_id,"C")),confirmed=True)
    after=inspect_manual(moved)
    assert "DUPLICATE_SLOT" not in after.blockers and after.usage.used==2 and after.usage.unresolved_selected==3
    assert after.rows[0].applied_slot=="B" and after.rows[1].applied_slot=="C"
    assert after.rows[4].requested_slot is None # no auto repair
    assert all(c.original_slot=="A" for c in cs)

def test_auto_temp_and_manual_distinction_and_tamper_rejection():
    cs,report,p=fixture()
    draft=project_palette(report,cs[:2],policy=p)
    prior=(SlotIntent(cs[0],9,"B"),SlotIntent(cs[1],9,"C"))
    auto=allocate_slots(draft,prior,full_scope=True)
    result=inspect_allocation(auto)
    assert result.status=="DRAFT_SLOT_CHECK_CLEAR" and result.mode=="AUTOMATIC_RESULT"
    assert (result.usage.used,result.usage.remaining,result.usage.temporary)==(2,1,1)
    assert result.free_slots==("D",) and not result.export_allowed
    assert inspect_manual(start_manual(draft,prior,full_scope=True)).usage.temporary==0
    with pytest.raises(ValueError):inspect_allocation(replace(auto,free_slots=()))
    conflict=allocate_slots(draft,(SlotIntent(cs[0],9,"E",True),SlotIntent(cs[1],9,"E",True)),full_scope=True)
    check=inspect_allocation(conflict)
    assert {c.code for c in check.conflicts}=={"DUPLICATE_SLOT","OCCUPIED_SLOT"}
    assert check.usage.used==0 and check.usage.unresolved_selected==2

def test_unknown_incomplete_stale_and_unlocked_claims():
    cs,report,p=fixture()
    draft=project_palette(report,cs[:2])
    prior=(SlotIntent(cs[0],9,"B"),SlotIntent(cs[1],9,"B"))
    unknown=inspect_manual(start_manual(draft,prior,full_scope=True))
    assert unknown.status=="VALIDATION_REQUIRED" and unknown.usage.usable is None and unknown.usage.used is None and unknown.free_slots is None
    assert "DUPLICATE_SLOT" in unknown.blockers and "POLICY_UNKNOWN" in unknown.blockers
    assert all(r.applied_slot is None for r in unknown.rows)
    assert inspect_allocation(allocate_slots(draft,prior,full_scope=True)).status=="VALIDATION_REQUIRED"
    draft=project_palette(report,cs[:2],policy=p)
    partial=inspect_manual(start_manual(draft,prior))
    assert partial.usage.remaining is None and "INCOMPLETE_SCOPE" in partial.blockers
    stale=SlotIntent(replace(cs[0],original_slot="Z"),9,"B",True)
    result=inspect_manual(start_manual(draft,(stale,),full_scope=True))
    assert "STALE_INTENT" in result.blockers and result.conflicts[0].candidates==(stale.candidate,)
    assert result.rows[0].applied_slot is None and not result.export_allowed
    cleared=inspect_allocation(allocate_slots(draft,full_scope=True))
    assert cleared.status=="DRAFT_SLOT_CHECK_CLEAR"
    assert not cleared.export_allowed
