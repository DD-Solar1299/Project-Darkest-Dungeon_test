"""HS-09 transactions under synthetic policy only."""
from dataclasses import replace
from uuid import UUID,uuid4
import pytest
from dd_viewer.shared.models.identity import SourceType,SourceStatus,SourceRef,RecordRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinSourceObservation,SkinScanResult
from dd_viewer.shared.models.skin_palette import SlotPolicy,project_palette
from dd_viewer.shared.models.skin_slot_allocation import SlotIntent,allocate_slots
from dd_viewer.shared.models.skin_slot_edit import ManualEdit,start_manual,slot_options,prepare_manual,apply_manual,cancel_manual

def setup():
    src=SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),1,SourceStatus.VALID)
    hero=RecordRef("hero_class",uuid4(),"alpha",src.source_type,src.source_id,record_revision=1)
    cs=tuple(SkinCandidate(UUID(int=i+1),hero,src,"heroes/alpha","heroes/alpha/skin_"+str(i),"A","skin_","EXACT_HERO_CONTEXT",()) for i in range(4))
    report=SkinScanResult(hero,9,(SkinSourceObservation(src,"COMMITTED_INVENTORY",True,cs),),None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    policy=SlotPolicy(hero,9,("A","B","C","D","E"),("A",),("E",),"alpha_",("D","C","B","A","E"),("synthetic fixture",),"VERIFIED")
    return cs,report,project_palette(report,cs[:3],policy=policy)

def test_manual_assign_lock_confirm_cancel_and_auto():
    cs,report,draft=setup()
    a,b,c,d=(x.candidate_id for x in cs)
    initial=start_manual(draft,(SlotIntent(cs[0],9,"B"),SlotIntent(cs[1],9,"C")),full_scope=True)
    assert [(v.slot,v.status) for v in slot_options(initial)]==[("D","AVAILABLE"),("C","ASSIGNED"),("B","ASSIGNED"),("A","RESERVED"),("E","OCCUPIED")]
    for bad in ("A","E","Z","C"):
        with pytest.raises(ValueError):prepare_manual(initial,ManualEdit("ASSIGN",a,bad))
    with pytest.raises(ValueError):prepare_manual(initial,ManualEdit("ASSIGN",d,"D"))
    locked=apply_manual(initial,prepare_manual(initial,ManualEdit("LOCK",a)))
    assert next(v for v in slot_options(locked) if v.slot=="B").locked==(a,)
    change=prepare_manual(locked,ManualEdit("ASSIGN",a,"D"))
    assert change.confirmation_required and cancel_manual(locked,change)==locked
    with pytest.raises(ValueError):apply_manual(locked,change)
    moved=apply_manual(locked,change,confirmed=True)
    assert moved.intents[0].slot=="D" and moved.intents[0].locked
    assert allocate_slots(draft,moved.intents,full_scope=True).rows[0].assigned_slot=="D"
    assert moved.intents[2].slot is None # no implicit auto assign
    unlocked=apply_manual(moved,prepare_manual(moved,ManualEdit("UNLOCK",a)))
    assert not unlocked.intents[0].locked and unlocked.intents[0].slot=="D"
    with pytest.raises(ValueError):apply_manual(unlocked,change,confirmed=True)
    assert not moved.export_allowed and all(p.candidate.original_slot=="A" for p in moved.intents)

def test_manual_swap_reset_and_confirmation():
    cs,_,draft=setup()
    a,b,c,d=(x.candidate_id for x in cs)
    state=start_manual(draft,(SlotIntent(cs[0],9,"B",True),SlotIntent(cs[1],9,"C"),SlotIntent(cs[3],9,"E",True)),full_scope=True)
    swap=prepare_manual(state,ManualEdit("SWAP",a,other=b))
    assert swap.confirmation_required
    assert cancel_manual(state,swap)==state
    swapped=apply_manual(state,swap,confirmed=True)
    assert [(p.slot,p.locked) for p in swapped.intents[:2]]==[("C",True),("B",False)]
    reset=prepare_manual(swapped,ManualEdit("RESET_ONE",a))
    with pytest.raises(ValueError):apply_manual(swapped,reset)
    cleared=apply_manual(swapped,reset,confirmed=True)
    assert cleared.intents[0].slot is None and not cleared.intents[0].locked
    assert cleared.intents[1]==swapped.intents[1]
    reset_all=prepare_manual(cleared,ManualEdit("RESET_ALL"))
    with pytest.raises(ValueError):apply_manual(cleared,reset_all)
    result=apply_manual(cleared,reset_all,confirmed=True)
    assert all(p.slot is None and not p.locked for p in result.intents)
    assert result.draft==state.draft and result.generation==3
    with pytest.raises(ValueError):apply_manual(cleared,replace(reset_all,after=state),confirmed=True)

def test_manual_conflicting_lock_resolution_and_scope():
    cs,report,draft=setup()
    a,b,c,d=(x.candidate_id for x in cs)
    state=start_manual(draft,(SlotIntent(cs[0],9,"B",True),SlotIntent(cs[1],9,"B",True),SlotIntent(cs[2],9,"Z",True)),full_scope=True)
    option=next(o for o in slot_options(state) if o.slot=="B")
    assert option.status=="CONFLICT" and option.occupants==option.locked==(a,b)
    changed=apply_manual(state,prepare_manual(state,ManualEdit("ASSIGN",b,"C")),confirmed=True)
    assert changed.intents[0]==state.intents[0] and changed.intents[2]==state.intents[2]
    fixed=apply_manual(changed,prepare_manual(changed,ManualEdit("ASSIGN",c,"D")),confirmed=True)
    assert allocate_slots(draft,fixed.intents,full_scope=True).status=="DRAFT_ALLOCATED"
    unknown=start_manual(project_palette(report,cs[:3]),full_scope=True)
    partial=start_manual(draft)
    stale=start_manual(draft,(SlotIntent(replace(cs[0],original_slot="B"),9,"B",True),),full_scope=True)
    for value,gate in ((unknown,"POLICY_UNKNOWN"),(partial,"INCOMPLETE_SCOPE"),(stale,"STALE_INTENT")):
        assert value.gate==gate and slot_options(value)==()
        with pytest.raises(ValueError):prepare_manual(value,ManualEdit("ASSIGN",a,"B"))
    with pytest.raises(ValueError):start_manual(draft,(SlotIntent(cs[0],8,"B",True),),full_scope=True)
