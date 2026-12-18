"""Synthetic merge review contracts. No output or actual game acceptance."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RecordRef,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinResourceCandidate,SkinSourceObservation,SkinScanResult,SkinPreview,SkinSpineInspection,SkinTextureCheck
from dd_viewer.shared.models.skin_merge_review import (request_exclusion,request_force,slot_request_files,reconcile_intents,review_merge)
from dd_viewer.shared.models.skin_spine_comparison import compare_spine_inventory
from dd_viewer.shared.models.skin_effective_scope import EffectiveScopeEvidence,StructureEvidence,ManifestObservation,CHECKS

def fixture():
    a=SourceRef(uuid4(),SourceType.BASE_GAME,uuid4(),1,SourceStatus.VALID)
    b=SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),2,SourceStatus.VALID)
    hero=RecordRef("hero_class",uuid4(),"alpha",a.source_type,a.source_id,record_revision=1)
    root="heroes/alpha"
    def res(src,path,role,digest):
        return SkinResourceCandidate(FileRef(root+"/"+path,source=src.source_type,source_id=src.source_id,exists=True,fingerprint=Fingerprint(digest*64)),role)
    def skin(src,slot):
        folder="alpha_"+slot
        files=tuple(res(src,folder+"/"+name,role,"a") for name,role in (("body.skel","SKEL"),("body.atlas","ATLAS"),("body.png","PNG")))
        return SkinCandidate(uuid4(),hero,src,root,root+"/"+folder,slot,"alpha_","EXACT_HERO_CONTEXT" if src==a else "HERO_ID_PATH_CANDIDATE",files)
    x,y,z=skin(a,"A"),skin(b,"A"),skin(b,"B")
    def shared(src,digest):return (res(src,"anim/body.skel","SHARED_SKEL",digest),res(src,"anim/body.atlas","SHARED_ATLAS",digest),res(src,"anim/body.png","SHARED_PNG",digest))
    report=SkinScanResult(hero,7,(SkinSourceObservation(a,"COMMITTED_INVENTORY",True,(x,),shared(a,"a")),
        SkinSourceObservation(b,"COMMITTED_INVENTORY",True,(y,z),shared(b,"b"))),None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    return report,x,y,z


def test_exclusion_keeps_selection_and_rechecks_conflicts():
    report,x,y,z=fixture()
    current=(x,y)
    initial=review_merge(report,current)
    assert all(r.review_status=="AUTO_EXCLUDED_BLOCKED" for r in initial.rows)
    excluded=request_exclusion(report,current,y)
    result=review_merge(report,current,(excluded,))
    assert set(result.selected)=={x,y} and result.considered==(x,)
    assert not result.inspection.collisions
    assert next(r for r in result.rows if r.candidate==y).review_status=="MANUAL_EXCLUDED"
    assert next(r for r in result.rows if r.candidate==x).review_status=="AUTO_EXCLUDED_UNKNOWN"
    assert not result.merge_allowed and not result.export_allowed
    assert review_merge(report,current).inspection.collisions==initial.inspection.collisions
    assert reconcile_intents(report,(x,),(excluded,))[0]==()
    with pytest.raises(ValueError):review_merge(report,(x,),(excluded,))

def test_force_is_exact_slot_request_not_override():
    report,x,y,z=fixture()
    current=(x,y)
    files=slot_request_files(y)
    assert len(files)==3
    with pytest.raises(ValueError):request_force(report,current,y,files)
    with pytest.raises(ValueError):request_force(report,current,y,(report.sources[1].shared_resources[0].ref,),confirmed=True)
    with pytest.raises(ValueError):request_force(report,current,y,(x.files[0].ref,),confirmed=True)
    with pytest.raises(ValueError):request_force(report,current,y,(files[0],files[0]),confirmed=True)
    force=request_force(report,current,y,files,confirmed=True)
    row=next(r for r in review_merge(report,current,(force,)).rows if r.candidate==y)
    assert row.review_status=="FORCE_REQUEST_BLOCKED" and row.requested_files==files
    assert row.merge_status=="BLOCKED" and "FORCE_CANNOT_BYPASS_REQUIRED_CHECKS" in row.reasons
    assert reconcile_intents(report,(y,),(force,))[0]==()
    with pytest.raises(ValueError):review_merge(report,(y,),(force,))
    with pytest.raises(ValueError):review_merge(report,current,(replace(force,risk_confirmed=False),))
    pending=request_force(report,(y,),y,files,confirmed=True)
    assert review_merge(report,(y,),(pending,)).rows[0].review_status=="FORCE_REQUEST_PENDING_VALIDATION"
    assert reconcile_intents(replace(report,index_revision=8),(y,),(pending,))[0]==()
    skel,atlas,png=(r.ref for r in y.files)
    preview=SkinPreview(report.hero_ref,7,y.candidate_id,y.source,skel,"INCOMPLETE",spine=SkinSpineInspection(skel,"2.1.27",atlas,(SkinTextureCheck("body.png",png,(2,2),(1,1),"SIZE_MISMATCH",(0,1,0)),),"INCOMPLETE"))
    row=review_merge(report,(y,),(pending,),preview=preview).rows[0]
    assert row.review_status=="FORCE_REQUEST_BLOCKED" and "STATIC_DEPENDENCY_ISSUE" in row.reasons

def test_supplied_evidence_review_candidate_never_authorizes_merge():
    report,x,y,z=fixture()
    comparison=compare_spine_inventory(report,y)
    base=tuple(r for row in comparison.rows for r in row.baseline)
    resolved=tuple(r for row in comparison.rows for r in row.observed)
    manifest=ManifestObservation(y.source,None,status="VERIFIED_ABSENT")
    scope=EffectiveScopeEvidence(comparison,base,base,(base[0],),(manifest,),("synthetic rules",),"VERIFIED")
    def evidence(s,failed=False):
        return StructureEvidence(s,tuple((k,"FAIL" if failed and k=="RESOURCE_REFERENCES" else "PASS") for k in CHECKS),("synthetic structure",))
    result=review_merge(report,(y,),structure_evidence=(evidence(scope),))
    assert result.rows[0].classification=="SAFE" and result.rows[0].review_status=="AUTO_REVIEW_CANDIDATE"
    assert not result.merge_allowed and not result.export_allowed
    custom=replace(scope,resolved_files=resolved)
    force=request_force(report,(y,),y,slot_request_files(y),confirmed=True)
    result=review_merge(report,(y,),(force,),structure_evidence=(evidence(custom),))
    assert result.rows[0].classification=="CUSTOM_SPINE" and result.rows[0].review_status=="FORCE_REQUEST_BLOCKED"
    assert "COMMON_SPINE_OVERWRITE_PROHIBITED" in result.rows[0].reasons
    result=review_merge(report,(y,),(force,),structure_evidence=(evidence(scope,True),))
    assert result.rows[0].review_status=="FORCE_REQUEST_BLOCKED" and "REQUIRED_CHECK_FAILED" in result.rows[0].reasons
    with pytest.raises(ValueError):review_merge(report,(x,),structure_evidence=(evidence(scope),))
