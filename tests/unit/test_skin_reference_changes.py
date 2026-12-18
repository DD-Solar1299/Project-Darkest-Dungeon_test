"""HS-07-07 synthetic reference contracts; never native rewrite rules."""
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
        (resource(data_id+"_A/body.png","PNG"),resource(data_id+"_A/body.atlas","ATLAS"),resource(data_id+"_A/fx/hit.png","FX_PNG")))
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


from dd_viewer.shared.models.skin_integrity import IntegrityTarget,make_integrity_request
from dd_viewer.shared.models.skin_reference_changes import ReferenceEvidence,inspect_reference_changes

def mapped_request():
    draft,rule=configured()
    shared=next(o for o in draft.observations if o.scope=="SHARED_OBSERVATION")
    fx=next(o for o in draft.observations if o.scope=="SHARED_FX_OBSERVATION")
    mappings=(ExplicitDestination(shared.source,shared.resource,"heroes/alpha/anim/body.skel"),
        ExplicitDestination(fx.source,fx.resource,"heroes/alpha/fx/hit.png"))
    return make_integrity_request(draft,rule=rule,mappings=mappings)

def target(request,suffix):
    return next(t for t in request.targets if t.file.path.endswith(suffix))

def test_co_moved_owner_relative_and_stationary_owner_changed_target():
    req=mapped_request()
    atlas=target(req,"/body.atlas")
    png=target(req,"/alpha_A/body.png")
    skel=target(req,"/body.skel")
    local=ReferenceEvidence(req,atlas,png,"body.png","OWNER_RELATIVE",("synthetic declaration binding",))
    root=ReferenceEvidence(req,skel,png,png.file.path,"SOURCE_RELATIVE",("synthetic root-relative binding",))
    result=inspect_reference_changes(req,(local,root))
    a,b=result.impacts
    assert a.status=="SUPPLIED_LEXICAL_REFERENCE_UNCHANGED"
    assert a.unchanged_resolution==a.target_destination=="heroes/alpha/alpha_B/body.png"
    assert b.owner_destination==skel.file.path and b.status=="REFERENCE_CHANGE_REQUIRED"
    assert b.unchanged_resolution==png.file.path and b.target_destination!=b.unchanged_resolution
    assert result.moved_files and not result.automatic_rewrite_allowed and not result.export_allowed
    assert "REFERENCE_COVERAGE_UNVERIFIED" in result.blockers

def test_unmapped_required_and_unknown_syntax_remain_unverified():
    req=mapped_request()
    source=req.draft.sources[0]
    absent=IntegrityTarget(source,FileRef("heroes/alpha/required.png",source=source.source_type,source_id=source.source_id,exists=False),True)
    req=make_integrity_request(req.draft,rule=req.destinations.rule,mappings=req.mappings,required=(absent,))
    atlas=target(req,"/body.atlas")
    missing=ReferenceEvidence(req,atlas,absent,absent.file.path,"SOURCE_RELATIVE",("synthetic required reference",))
    result=inspect_reference_changes(req,(missing,))
    assert result.impacts[0].status=="REFERENCE_SOURCE_UNVERIFIED"
    assert not result.staging_allowed
    png=target(req,"/alpha_A/body.png")
    opaque=ReferenceEvidence(req,atlas,png,"opaque:slot-token","UNKNOWN",("unverified syntax",))
    result=inspect_reference_changes(req,(opaque,))
    assert result.impacts[0].status=="REFERENCE_RESOLUTION_UNKNOWN"
    assert result.impacts[0].unchanged_resolution is None
    assert "REFERENCE_EVIDENCE_PROVIDER_UNAVAILABLE" in inspect_reference_changes(req).blockers

def test_reject_stale_ambiguous_unsafe_or_forged_binding():
    req=mapped_request()
    atlas=target(req,"/body.atlas")
    png=target(req,"/alpha_A/body.png")
    ev=ReferenceEvidence(req,atlas,png,"body.png","OWNER_RELATIVE",("synthetic",))
    for bad in (replace(ev,declaration="../body.png"),replace(ev,declaration="other.png"),
        replace(ev,evidence=()),replace(ev,target=replace(png,required=True))):
        with pytest.raises(ValueError):inspect_reference_changes(req,(bad,))
    with pytest.raises(ValueError):inspect_reference_changes(req,(ev,ev))
    with pytest.raises(ValueError):inspect_reference_changes(replace(req,targets=()),())
    with pytest.raises(ValueError):inspect_reference_changes(make_integrity_request(req.draft),(ev,))
    unverified=make_integrity_request(req.draft)
    ev=ReferenceEvidence(unverified,target(unverified,"/body.atlas"),target(unverified,"/alpha_A/body.png"),"body.png","OWNER_RELATIVE",("synthetic",))
    assert inspect_reference_changes(unverified,(ev,)).impacts[0].status=="REFERENCE_DESTINATION_UNRESOLVED"
