"""HS-07 synthetic draft projection; no output or native rule acceptance."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RecordRef,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinResourceCandidate,SkinSourceObservation,SkinScanResult
from dd_viewer.shared.models.skin_palette import project_palette,SlotPolicy
from dd_viewer.shared.models.skin_slot_edit import start_manual
from dd_viewer.shared.models.skin_slot_allocation import SlotIntent
from dd_viewer.shared.models.skin_merge_review import request_exclusion
from dd_viewer.shared.models.skin_fx import FxSelection,discover_fx,set_fx_enabled
from dd_viewer.shared.models.skin_fx_priority import FxPriority
from dd_viewer.shared.models.skin_merge_plan import HeroPlanInput,project_hero_merge,project_skin_pack

def fixture(data_id="alpha",revision=9,source=None):
    src=source or SourceRef(uuid4(),SourceType.BASE_GAME,uuid4(),1,SourceStatus.VALID)
    hero=RecordRef("hero_class",uuid4(),data_id,src.source_type,src.source_id,record_revision=1)
    root="heroes/"+data_id
    def resource(path,role):
        return SkinResourceCandidate(FileRef(root+"/"+path,source=src.source_type,source_id=src.source_id,exists=True,fingerprint=Fingerprint("a"*64)),role)
    c=SkinCandidate(uuid4(),hero,src,root,root+"/"+data_id+"_A","A",data_id+"_","EXACT_HERO_CONTEXT",
        (resource(data_id+"_A/body.png","PNG"),resource(data_id+"_A/fx/hit.png","FX_PNG")))
    report=SkinScanResult(hero,revision,(SkinSourceObservation(src,"COMMITTED_INVENTORY",True,(c,),
        (resource("anim/body.skel","SHARED_SKEL"),resource("fx/hit.png","SHARED_FX_PNG"))),),None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    state=FxSelection(discover_fx(report))
    state=set_fx_enabled(state,state.catalog.providers[0],True)
    return HeroPlanInput(report,(c,),start_manual(project_palette(report,(c,))),(),state,FxPriority(state.catalog))

def test_current_hero_blocked_and_independent_fx_observations():
    inp=fixture()
    plan=project_hero_merge(inp)
    assert plan.hero_ref==inp.report.hero_ref and plan.index_revision==9
    assert plan.candidates[0].original_slot=="A" and plan.candidates[0].checked_slot is None
    assert plan.candidates[0].destination_folder is None
    assert {o.scope for o in plan.observations}=={"SLOT","SLOT_FX_OBSERVATION","SHARED_OBSERVATION","SHARED_FX_OBSERVATION"}
    assert all(o.destination is None for o in plan.observations)
    assert plan.fx.priority_result.selection.enabled==inp.fx_selection.enabled
    assert "SLOT:POLICY_UNKNOWN" in plan.blockers and "NO_AUTOMATIC_SKELETON_CONVERSION" in plan.blockers
    assert not plan.staging_allowed and not plan.merge_allowed and not plan.export_allowed
    excluded=request_exclusion(inp.report,inp.selected,inp.selected[0])
    out=project_hero_merge(replace(inp,intents=(excluded,)))
    assert out.candidates[0].review_status=="MANUAL_EXCLUDED" and not out.observations
    assert out.review.selected==plan.review.selected and out.fx==plan.fx
    assert "ALL_SKINS_MANUALLY_EXCLUDED" in out.blockers

def test_slot_local_check_does_not_authorize_destination_or_copy():
    inp=fixture()
    c=inp.selected[0]
    policy=SlotPolicy(inp.report.hero_ref,9,("A","B"),(),(), "alpha_",("A","B"),("synthetic only",),"VERIFIED")
    draft=project_palette(inp.report,inp.selected,policy=policy)
    manual=start_manual(draft,(SlotIntent(c,9,"B",True),),full_scope=True)
    plan=project_hero_merge(replace(inp,manual=manual))
    assert plan.candidates[0].checked_slot=="B" and plan.candidates[0].locked
    assert plan.candidates[0].destination_folder is None and "DESTINATION_POLICY_UNVERIFIED" in plan.blockers
    assert not plan.staging_allowed and c.original_slot=="A"
    with pytest.raises(ValueError):project_hero_merge(replace(inp,selected=()))
    with pytest.raises(ValueError):project_hero_merge(replace(inp,fx_selection=replace(inp.fx_selection,catalog=replace(inp.fx_selection.catalog,index_revision=10))))

def test_multi_hero_separate_exact_current_context():
    a=fixture()
    b=fixture("beta")
    result=project_skin_pack((a,b))
    assert len(result.heroes)==2 and {d.hero_ref for d in result.heroes}=={a.report.hero_ref,b.report.hero_ref}
    assert result==project_skin_pack((b,a)) and not result.staging_allowed and not result.export_allowed
    assert all(len(d.candidates)==1 and d.candidates[0].candidate.target_hero==d.hero_ref for d in result.heroes)
    duplicate_name=project_skin_pack((a,fixture("alpha")))
    assert "HERO_DATA_ID_COLLISION_REQUIRES_DESTINATION_POLICY" in duplicate_name.blockers
    with pytest.raises(ValueError):project_skin_pack((a,a))
    with pytest.raises(ValueError):project_skin_pack((a,fixture("beta",10)))
    with pytest.raises(ValueError):project_skin_pack((a,fixture("beta",source=replace(a.report.sources[0].source,source_revision=2))))
    with pytest.raises(ValueError):project_skin_pack(())
