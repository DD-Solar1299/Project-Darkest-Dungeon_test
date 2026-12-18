"""HS-15-06 supplied synthetic references only; not native decoder evidence."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RecordRef,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_skins import SkinResourceCandidate,SkinSourceObservation,SkinScanResult
from dd_viewer.shared.models.skin_fx import FxSelection,discover_fx,set_fx_enabled
from dd_viewer.shared.models.skin_fx_priority import FxPriority,FxDestination,set_priority,resolve_fx_priority
from dd_viewer.shared.models.skin_fx_sets import FxPageEvidence,FxSetEvidence,inspect_fx_sets

def fixture(same=False):
    a,b=(SourceRef(uuid4(),kind,uuid4(),1,SourceStatus.VALID) for kind in (SourceType.BASE_GAME,SourceType.LOCAL_MOD))
    hero=RecordRef("hero_class",uuid4(),"alpha",a.source_type,a.source_id,record_revision=1)
    def res(s,name,role,digest):
        return SkinResourceCandidate(FileRef("heroes/alpha/fx/"+name,source=s.source_type,source_id=s.source_id,exists=True,fingerprint=Fingerprint(digest*64)),role)
    left=(res(a,"hit.skel","SHARED_FX_SKEL","a"),res(a,"hit.atlas","SHARED_FX_ATLAS","b"),res(a,"hit.png","SHARED_FX_PNG","c"))
    # B supplies only texture; higher priority may break A's set.
    right=(res(b,"hit.png","SHARED_FX_PNG","c" if same else "d"),)
    report=SkinScanResult(hero,2,(SkinSourceObservation(a,"COMMITTED_INVENTORY",True,(),left),
        SkinSourceObservation(b,"COMMITTED_INVENTORY",True,(),right)),None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    cat=discover_fx(report)
    s=FxSelection(cat)
    for p in cat.providers:s=set_fx_enabled(s,p,True)
    pa=next(p for p in cat.providers if p.source==a)
    pb=next(p for p in cat.providers if p.source==b)
    skel,atlas,png=(next(o for o in pa.files if o.resource.role.endswith("_"+kind)) for kind in ("SKEL","ATLAS","PNG"))
    page=FxPageEvidence("hit.png",png,png.resource.ref.path,(2,2),(2,2),(1,0,0))
    ev=FxSetEvidence(cat,pa,skel,skel.resource.ref.path,atlas,atlas.resource.ref.path,(page,),("synthetic exact reference and page coverage",),"VERIFIED_INPUT")
    return s,FxPriority(cat),pa,pb,ev

def test_mixed_winners_break_reference_and_priority_recalculation():
    s,p,a,b,ev=fixture()
    tied=resolve_fx_priority(s,p)
    assert inspect_fx_sets(tied,(ev,)).status=="CONFLICT"
    p=set_priority(s,p,a,1)
    result=resolve_fx_priority(s,p)
    check=inspect_fx_sets(result,(ev,))
    assert check.status=="CONFLICT" and check.inspected_sets==1
    mismatch=next(i for i in check.issues if i.code=="REFERENCE_CONTENT_MISMATCH")
    assert mismatch.expected==ev.pages[0].texture and mismatch.actual[0].provider==b
    assert not check.merge_allowed and not check.export_allowed
    p=set_priority(s,p,b,2)
    clear=inspect_fx_sets(resolve_fx_priority(s,p),(ev,))
    assert clear.status=="SUPPLIED_SET_CHECK_CLEAR" and not clear.export_allowed and not clear.unchecked_paths
    assert "FX_SET_REFERENCES_UNVERIFIED" in clear.blockers

def test_equal_bytes_cross_provider_and_incomplete_evidence():
    s,p,a,b,ev=fixture(same=True)
    p=set_priority(s,p,a,1)
    result=resolve_fx_priority(s,p)
    assert inspect_fx_sets(result,(ev,)).status=="SUPPLIED_SET_CHECK_CLEAR"
    unknown=inspect_fx_sets(result)
    assert unknown.status=="UNVERIFIED" and "SKELETON_EVIDENCE_MISSING" in unknown.blockers and unknown.unchecked_paths
    assert inspect_fx_sets(result,(replace(ev,status="UNKNOWN"),)).status=="UNVERIFIED"
    bad=replace(ev,pages=(replace(ev.pages[0],actual_size=(1,1),region_counts=(0,1,0)),))
    check=inspect_fx_sets(result,(bad,))
    assert check.status=="CONFLICT" and {"TEXTURE_SIZE_MISMATCH","REGION_OUT_OF_BOUNDS"}<=set(check.blockers)
    unknown_bounds=replace(ev,pages=(replace(ev.pages[0],region_counts=(0,0,1)),))
    assert inspect_fx_sets(result,(unknown_bounds,)).status=="UNVERIFIED"

def test_stale_tampered_and_destination_reference_mismatch():
    s,p,a,b,ev=fixture()
    p=set_priority(s,p,b,1)
    result=resolve_fx_priority(s,p)
    with pytest.raises(ValueError):inspect_fx_sets(replace(result,paths=()),(ev,))
    with pytest.raises(ValueError):inspect_fx_sets(result,(replace(ev,catalog=replace(ev.catalog,index_revision=3)),))
    with pytest.raises(ValueError):inspect_fx_sets(result,(ev,ev))
    with pytest.raises(ValueError):inspect_fx_sets(result,(replace(ev,atlas=ev.skeleton),))
    with pytest.raises(ValueError):inspect_fx_sets(result,(replace(ev,pages=(replace(ev.pages[0],destination="../hit.png"),)),))
    d=tuple(FxDestination(q,o,o.resource.ref.path) for q in s.enabled for o in q.files)
    moved=tuple(replace(x,path="heroes/alpha/fx/moved.atlas") if x.observation==ev.atlas else x for x in d)
    check=inspect_fx_sets(resolve_fx_priority(s,p,destinations=moved),(ev,))
    assert check.status=="CONFLICT" and "REFERENCE_DESTINATION_MISMATCH" in check.blockers
    s2=set_fx_enabled(s,a,False)
    with pytest.raises(ValueError):inspect_fx_sets(resolve_fx_priority(s2,p),(ev,))
