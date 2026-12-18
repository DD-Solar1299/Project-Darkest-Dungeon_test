"""HS-07 synthetic destination rules only; no native path acceptance."""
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


from dd_viewer.shared.models.skin_merge_destinations import DestinationRule,ExplicitDestination,inspect_destinations

def configured():
    inp=fixture()
    c=inp.selected[0]
    policy=SlotPolicy(inp.report.hero_ref,9,("A","B"),(),(),"alpha_",("A","B"),("synthetic policy",),"VERIFIED")
    manual=start_manual(project_palette(inp.report,inp.selected,policy=policy),(SlotIntent(c,9,"B"),),full_scope=True)
    draft=project_hero_merge(replace(inp,manual=manual))
    rule=DestinationRule(draft,"heroes/alpha","alpha_",("synthetic preserve child path",),True)
    return draft,rule

def test_slot_destination_requires_explicit_rule_and_reference_review():
    draft,rule=configured()
    unknown=inspect_destinations(draft)
    assert all(r.path is None for r in unknown.rows) and "DESTINATION_RULE_UNAVAILABLE" in unknown.blockers
    result=inspect_destinations(draft,rule=rule)
    assert any(r.path=="heroes/alpha/alpha_B/body.png" for r in result.rows)
    assert any(r.path=="heroes/alpha/alpha_B/fx/hit.png" for r in result.rows)
    assert any(r.destination=="heroes/alpha/alpha_B/body.png" for r in result.references)
    assert not result.staging_allowed and not result.export_allowed
    assert "REFERENCE_CHANGE_REVIEW_REQUIRED" in result.blockers
    with pytest.raises(ValueError):inspect_destinations(draft,rule=replace(rule,prefix="other_"))
    with pytest.raises(ValueError):inspect_destinations(project_hero_merge(fixture()),rule=rule)

def test_explicit_shared_destinations_and_windows_path_checks():
    draft,rule=configured()
    shared=next(o for o in draft.observations if o.scope=="SHARED_OBSERVATION")
    fx=next(o for o in draft.observations if o.scope=="SHARED_FX_OBSERVATION")
    mappings=(ExplicitDestination(shared.source,shared.resource,"heroes/alpha/anim/body.skel"),
        ExplicitDestination(fx.source,fx.resource,"heroes/alpha/fx/hit.png"))
    result=inspect_destinations(draft,rule=rule,mappings=mappings)
    assert all(r.path is not None for r in result.rows)
    assert any(r.status=="FX_TENTATIVE_TOP" for r in result.rows)
    assert "A14_VALIDATION_REQUIRED" in result.blockers and not result.export_allowed
    for bad in ("../body.skel","heroes/alpha/CON.skel","heroes/alpha/body.skel.","heroes/beta/body.skel","heroes/alpha/body.png"):
        with pytest.raises(ValueError):inspect_destinations(draft,rule=rule,mappings=(replace(mappings[0],path=bad),))
    with pytest.raises(ValueError):inspect_destinations(draft,rule=rule,mappings=(mappings[0],mappings[0]))

def test_destination_collision_duplicate_and_directory_alias():
    inp=fixture()
    c=inp.selected[0]
    src=SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),1,SourceStatus.VALID)
    shared=inp.report.sources[0].shared_resources[0]
    other=replace(shared,ref=replace(shared.ref,source=src.source_type,source_id=src.source_id))
    other_skin=replace(c,candidate_id=uuid4(),source=src,files=(),association="HERO_ID_PATH_CANDIDATE")
    def run(other_resource,dest):
        report=replace(inp.report,sources=inp.report.sources+(SkinSourceObservation(src,"COMMITTED_INVENTORY",True,(other_skin,),(other_resource,)),))
        chosen=(c,other_skin)
        policy=SlotPolicy(report.hero_ref,9,("A","B"),(),(),"alpha_",("A","B"),("fixture",),"VERIFIED")
        manual=start_manual(project_palette(report,chosen,policy=policy),(SlotIntent(c,9,"A"),SlotIntent(other_skin,9,"B")),full_scope=True)
        cat=discover_fx(report)
        draft=project_hero_merge(HeroPlanInput(report,chosen,manual,(),FxSelection(cat),FxPriority(cat)))
        rule=DestinationRule(draft,"heroes/alpha","alpha_",("fixture",),True)
        mappings=(ExplicitDestination(c.source,shared,"heroes/alpha/anim/body.skel"),ExplicitDestination(src,other_resource,dest))
        return inspect_destinations(draft,rule=rule,mappings=mappings)
    same=run(other,"heroes/alpha/anim/body.skel")
    assert any(x.status=="SAME_CONTENT_DUPLICATE_CANDIDATE" for x in same.collisions)
    changed=replace(other,ref=replace(other.ref,fingerprint=Fingerprint("b"*64)))
    assert "DIFFERENT_CONTENT_DESTINATION_CONFLICT" in run(changed,"heroes/alpha/anim/body.skel").blockers
    assert "CASE_VARIANT_DIRECTORY" in run(changed,"heroes/alpha/Anim/other.skel").blockers
    assert "FILE_DIRECTORY_CONFLICT" in run(changed,"heroes/alpha/anim/body.skel/other.skel").blockers
