"""HS-13 synthetic source observations and bounded static inspection evidence."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RecordRef,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinResourceCandidate,SkinSourceObservation,SkinScanResult,SkinPreview,SkinSpineInspection,SkinTextureCheck
from dd_viewer.shared.models.skin_resource_inspection import inspect_skin_resources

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

def test_observed_claims_shared_once_distinct_sources_no_winner():
    report,x,y,z=fixture()
    result=inspect_skin_resources(report,(x,y,z))
    assert len(result.collisions)==6 and not result.merge_allowed and not result.export_allowed
    shared=[r for r in result.collisions if "/anim/" in r.path]
    assert len(shared)==3 and all(r.status=="DIFFERENT_CONTENT_OBSERVED" for r in shared)
    assert all(len(r.claims)==2 for r in shared)
    assert all(set(next(c.candidates for c in r.claims if c.source==y.source))=={y.candidate_id,z.candidate_id} for r in shared)
    assert all(r.status=="SAME_CONTENT_OBSERVED" for r in result.collisions if "/alpha_A/" in r.path)
    assert "POTENTIAL_PATH_CONFLICT" in result.blockers
    assert inspect_skin_resources(report,(z,y,x))==result
    assert not inspect_skin_resources(report,(y,z)).collisions
    assert not inspect_skin_resources(report,()).collisions
    scoped=inspect_skin_resources(replace(report,sources=(report.sources[1],)),(x,y))
    assert scoped.out_of_scope==(x.candidate_id,) and "SELECTED_SOURCE_OUTSIDE_SCAN" in scoped.blockers
    with pytest.raises(ValueError):inspect_skin_resources(report,(replace(y,original_slot="Z"),))

def test_case_variant_unhashed_and_partial_sources():
    report,x,y,z=fixture()
    left,right=report.sources
    case=replace(y.files[0],ref=replace(y.files[0].ref,path=y.relative_folder+"/Body.skel"))
    unhashed=replace(y.files[1],ref=replace(y.files[1].ref,fingerprint=None))
    y2=replace(y,files=(case,unhashed,y.files[2]))
    r=inspect_skin_resources(replace(report,sources=(left,replace(right,candidates=(y2,z),complete=False))), (x,y2))
    assert {c.status for c in r.collisions}>={"CASE_VARIANT_PATH","UNHASHED_RESOURCE_CLAIM","DIFFERENT_CONTENT_OBSERVED"}
    assert "SELECTED_SOURCE_PARTIAL" in r.blockers
    bad=replace(y,files=(x.files[0],))
    with pytest.raises(ValueError):inspect_skin_resources(replace(report,sources=(left,replace(right,candidates=(bad,z)))),(bad,))

def test_static_dependency_evidence_exact_current_and_no_structural_claim():
    report,x,y,z=fixture()
    skel,atlas,png=(r.ref for r in y.files)
    texture=SkinTextureCheck("body.png",png,(2,2),(1,1),"SIZE_MISMATCH",(0,1,0))
    inspection=SkinSpineInspection(skel,"2.1.27",atlas,(texture,),"INCOMPLETE")
    preview=SkinPreview(report.hero_ref,7,y.candidate_id,y.source,skel,"INCOMPLETE",spine=inspection)
    r=inspect_skin_resources(report,(x,),preview=preview)
    assert r.preview_candidate_id==y.candidate_id and r.selected==(x,)
    assert [d.status for d in r.dependencies]==["PATH_OBSERVED_NOT_STRUCTURALLY_VERIFIED","SIZE_MISMATCH","OUT_OF_BOUNDS"]
    assert "STATIC_DEPENDENCY_ISSUE" in r.blockers and "ATTACHMENT_REGION" in r.unverified_checks
    missing=replace(preview,spine=replace(inspection,textures=(SkinTextureCheck("missing.png",None,(1,1)),)))
    assert inspect_skin_resources(report,(y,),preview=missing).dependencies[1].status=="NOT_OBSERVED"
    assert not inspect_skin_resources(report,(y,)).dependencies
    for bad in (replace(preview,index_revision=8),replace(preview,source=x.source),
        replace(preview,spine=replace(inspection,textures=(replace(texture,file=x.files[2].ref),)))):
        with pytest.raises(ValueError):inspect_skin_resources(report,(y,),preview=bad)
