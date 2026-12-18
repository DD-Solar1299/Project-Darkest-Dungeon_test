from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceType,SourceStatus,SourceRef,RecordRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinSourceObservation,SkinScanResult
from dd_viewer.shared.models.skin_palette import SlotPolicy,project_palette,change_slot,exchange_slots

def test_palette_projection_and_policy_gates():
    def source(mod):return SourceRef(uuid4(),SourceType.STEAM_MOD,uuid4(),1,SourceStatus.VALID,mod)
    a,b=source("12345"),source("67890")
    hero=RecordRef("hero_class",uuid4(),"alpha",a.source_type,a.source_id,record_revision=1)
    def candidate(source):
        return SkinCandidate(uuid4(),hero,source,"heroes/alpha","heroes/alpha/alpha_A","A","alpha_","HERO_ID_PATH_CANDIDATE",())
    x,y=candidate(a),candidate(b)
    def row(src,c):return SkinSourceObservation(src,"COMMITTED_INVENTORY",True,(c,))
    whole=SkinScanResult(hero,4,(row(a,x),row(b,y)),"alpha_A","SORTED_OBSERVED_ROSTER","COMMITTED_PATH_CANDIDATES_ONLY")
    unknown=project_palette(whole,(x,y))
    assert unknown.capacity is None and unknown.unassigned_count==2 and not unknown.export_allowed
    assert {r.candidate.candidate_id for r in unknown.rows}=={x.candidate_id,y.candidate_id}
    with pytest.raises(ValueError):change_slot(unknown,x.candidate_id,"A")
    with pytest.raises(ValueError):exchange_slots(unknown,x.candidate_id,y.candidate_id)
    scoped=project_palette(replace(whole,sources=(row(a,x),)),(x,y))
    assert scoped.selected_count==2 and sum(not r.current_scope for r in scoped.rows)==1
    with pytest.raises(ValueError):project_palette(whole,(replace(x,original_slot="B"),))
    other=replace(hero,record_id=uuid4())
    with pytest.raises(ValueError):project_palette(whole,(replace(x,target_hero=other),))
    with pytest.raises(ValueError):project_palette(whole,(x,),policy=SlotPolicy(hero,5))
    # Explicit synthetic policy only; not a native DD1 rule.
    policy=SlotPolicy(hero,4,("A","B","C","D"),("A",),("D",),"alpha_",("A","B","C","D"),("synthetic fixture",),"VERIFIED")
    draft=project_palette(whole,(x,y),policy=policy)
    assert draft.capacity==2 and policy.usable==("B","C")
    for invalid in ("A","D","Z"):
        with pytest.raises(ValueError):change_slot(draft,x.candidate_id,invalid)
    changed=change_slot(draft,x.candidate_id,"B")
    assert draft.unassigned_count==2 and changed.unassigned_count==1
    with pytest.raises(ValueError):change_slot(changed,y.candidate_id,"B")
    changed=change_slot(changed,y.candidate_id,"C")
    swapped=exchange_slots(changed,x.candidate_id,y.candidate_id)
    assert {r.candidate.candidate_id:r.assigned_slot for r in swapped.rows}=={x.candidate_id:"C",y.candidate_id:"B"}
    assert all(r.candidate.original_slot=="A" for r in swapped.rows) and not swapped.export_allowed
    with pytest.raises(ValueError):SlotPolicy(hero,4,("A",),order=("A",),verification="VERIFIED")
