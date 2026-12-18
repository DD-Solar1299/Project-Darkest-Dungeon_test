"""Synthetic exact inventory; SHA evidence is not compatibility acceptance."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RecordRef,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinResourceCandidate,SkinSourceObservation,SkinScanResult
from dd_viewer.shared.models.skin_spine_comparison import compare_spine_inventory

def fixture():
    a=SourceRef(uuid4(),SourceType.BASE_GAME,uuid4(),1,SourceStatus.VALID)
    b=SourceRef(uuid4(),SourceType.STEAM_MOD,uuid4(),2,SourceStatus.VALID,"123")
    hero=RecordRef("hero_class",uuid4(),"alpha",a.source_type,a.source_id,record_revision=1)
    root="heroes/alpha"
    def res(src,path,role,digest):
        return SkinResourceCandidate(FileRef(root+"/"+path,source=src.source_type,source_id=src.source_id,exists=True,fingerprint=Fingerprint(digest*64)),role)
    def skin(src,association,files):
        return SkinCandidate(uuid4(),hero,src,root,root+"/alpha_A","A","alpha_",association,files)
    x=skin(a,"EXACT_HERO_CONTEXT",(res(a,"alpha_A/portrait.png","PNG","a"),res(a,"alpha_A/base.png","PNG","b")))
    y=skin(b,"HERO_ID_PATH_CANDIDATE",(res(b,"alpha_A/portrait.png","PNG","a"),res(b,"alpha_A/new.png","PNG","c")))
    left=SkinSourceObservation(a,"COMMITTED_INVENTORY",True,(x,),(res(a,"anim/body.skel","SHARED_SKEL","a"),res(a,"fx/hit.png","SHARED_FX_PNG","a")))
    right=SkinSourceObservation(b,"COMMITTED_INVENTORY",True,(y,),(res(b,"anim/body.skel","SHARED_SKEL","b"),res(b,"fx/hit.png","SHARED_FX_PNG","b")))
    report=SkinScanResult(hero,7,(left,right),None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    return report,x,y

def test_exact_paths_and_independent_unknown_classification():
    report,x,y=fixture()
    result=compare_spine_inventory(report,y)
    assert result.baseline_source==x.source and result.baseline_folder==x.hero_folder
    assert result.index_revision==7 and result.candidate==y
    rows={r.path.rsplit("/",1)[-1]:r for r in result.rows}
    assert rows["portrait.png"].status=="SAME_SHA256"
    assert rows["body.skel"].status=="CHANGED_SHA256" and rows["body.skel"].scope=="SHARED_ANIM"
    assert rows["hit.png"].scope=="SHARED_FX" and rows["hit.png"].status=="CHANGED_SHA256"
    assert rows["new.png"].status=="NEW_OBSERVED_PATH"
    assert rows["base.png"].status=="NOT_OBSERVED_IN_CANDIDATE_SOURCE"
    assert rows["body.skel"].baseline[0].ref.source_id==x.source.source_id
    assert result.observed_pattern=="OBSERVED_SHARED_SKELETON_DIFFERENCE"
    assert result.classification=="UNKNOWN" and not result.merge_allowed and result.runtime_status=="UNVERIFIED"
    same=compare_spine_inventory(report,x)
    assert all(r.status=="SAME_SHA256" for r in same.rows)
    assert "SAME_SOURCE_OBSERVATION_NOT_COMPATIBILITY_PROOF" in same.reasons and same.classification=="UNKNOWN"

def test_scope_and_case_collision_without_guessed_baseline():
    report,x,y=fixture()
    left,right=report.sources
    scoped=compare_spine_inventory(replace(report,sources=(right,)),y)
    assert scoped.baseline_status=="BASELINE_NOT_IN_SCOPE" and not scoped.rows
    incomplete=compare_spine_inventory(replace(report,sources=(replace(left,complete=False),replace(right,complete=False))),y)
    statuses={r.path.rsplit("/",1)[-1]:r.status for r in incomplete.rows}
    assert statuses["base.png"]=="CANDIDATE_COVERAGE_UNKNOWN" and statuses["new.png"]=="BASELINE_COVERAGE_UNKNOWN"
    case=replace(y.files[0],ref=replace(y.files[0].ref,path=y.relative_folder+"/Portrait.png"))
    changed=replace(y,files=(case,y.files[1]))
    compare=compare_spine_inventory(replace(report,sources=(left,replace(right,candidates=(changed,)))),changed)
    assert any(r.status=="AMBIGUOUS_PATH_OR_ROLE" for r in compare.rows)
    assert compare.classification=="UNKNOWN"
    moved=replace(y,hero_folder="dlc/heroes/alpha",relative_folder="dlc/heroes/alpha/alpha_A")
    assert compare_spine_inventory(replace(report,sources=(left,replace(right,candidates=(moved,)))),moved).baseline_status=="BASELINE_PATH_MISMATCH"
    with pytest.raises(ValueError):compare_spine_inventory(report,changed)

def test_stale_unhashed_cross_source_and_ambiguous_hero():
    report,x,y=fixture()
    left,right=report.sources
    unreadable=replace(y.files[0],ref=replace(y.files[0].ref,fingerprint=None))
    new=replace(y,files=(unreadable,))
    result=compare_spine_inventory(replace(report,sources=(left,replace(right,candidates=(new,)))),new)
    assert any(r.status=="UNREADABLE_OR_UNHASHED" for r in result.rows)
    another=replace(x,candidate_id=uuid4(),hero_folder="dlc/heroes/alpha",relative_folder="dlc/heroes/alpha/alpha_A")
    result=compare_spine_inventory(replace(report,sources=(replace(left,candidates=(x,another)),right)),y)
    assert result.baseline_status=="BASELINE_AMBIGUOUS_OR_UNOBSERVED"
    bad=replace(y,files=(x.files[0],))
    with pytest.raises(ValueError):compare_spine_inventory(replace(report,sources=(left,replace(right,candidates=(bad,)))),bad)
