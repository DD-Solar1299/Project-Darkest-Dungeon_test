"""HS-15 synthetic pack policy, never actual game load order."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RecordRef,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_skins import SkinResourceCandidate,SkinSourceObservation,SkinScanResult
from dd_viewer.shared.models.skin_fx import FxSelection,discover_fx,set_fx_enabled
from dd_viewer.shared.models.skin_fx_priority import FxPriority,FxDestination,set_priority,resolve_fx_priority

def fixture():
    a,b,c=(SourceRef(uuid4(),kind,uuid4(),1,SourceStatus.VALID) for kind in (SourceType.BASE_GAME,SourceType.LOCAL_MOD,SourceType.STEAM_MOD))
    hero=RecordRef("hero_class",uuid4(),"alpha",a.source_type,a.source_id,record_revision=1)
    def res(s,name,digest):return SkinResourceCandidate(FileRef("heroes/alpha/fx/"+name,source=s.source_type,source_id=s.source_id,exists=True,fingerprint=Fingerprint(digest*64)),"SHARED_FX_PNG")
    rows=tuple(SkinSourceObservation(s,"COMMITTED_INVENTORY",True,(),(res(s,"hit.png",digest),res(s,"same.png","c"))) for s,digest in ((a,"a"),(b,"b"),(c,"b")))
    report=SkinScanResult(hero,2,rows,None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    cat=discover_fx(report)
    state=FxSelection(cat)
    for p in cat.providers:state=set_fx_enabled(state,p,True)
    return state,FxPriority(cat),tuple(next(p for p in cat.providers if p.source==s) for s in (a,b,c))

def test_ties_identical_duplicates_and_priority_changes():
    s,p,(a,b,c)=fixture()
    def hit(r):return next(x for x in r.paths if x.path.endswith("/hit.png"))
    r=resolve_fx_priority(s,p)
    assert hit(r).status=="TIED_DIFFERENT_CONTENT" and not hit(r).winners
    same=next(x for x in r.paths if x.path.endswith("/same.png"))
    assert same.status=="SAME_CONTENT" and len(same.winners)==3
    p=set_priority(s,p,a,2)
    r=resolve_fx_priority(s,p)
    assert hit(r).status=="PRIORITY_RESOLVED" and {x.provider for x in hit(r).winners}=={b,c}
    assert hit(r).excluded[0].provider==a
    p=set_priority(s,p,b,1)
    r=resolve_fx_priority(s,p)
    assert hit(r).winners[0].provider==c and hit(r).duplicates[0].provider==b
    s2=set_fx_enabled(s,c,False)
    assert hit(resolve_fx_priority(s2,p)).winners[0].provider==b
    assert not r.merge_allowed and not r.export_allowed
    assert "FX_SET_REFERENCES_UNVERIFIED" in r.blockers

def test_explicit_destinations_and_case_variants():
    s,p,(a,b,c)=fixture()
    d=tuple(FxDestination(provider,o,o.resource.ref.path) for provider in s.enabled for o in provider.files)
    r=resolve_fx_priority(s,p,destinations=d)
    assert r.mode=="SUPPLIED_DESTINATIONS_ONLY" and "SUPPLIED_DESTINATIONS_NOT_VERIFIED" in r.blockers
    assert not r.export_allowed
    changed=(replace(d[0],path=d[0].path.upper()),)+d[1:]
    assert any(x.status=="CASE_VARIANT_PATH" and not x.winners for x in resolve_fx_priority(s,p,destinations=changed).paths)
    for bad in (d[:-1],d+(d[0],),(replace(d[0],path="../hit.png"),)+d[1:],
        (replace(d[0],path="heroes/alpha/fx/hit.skel"),)+d[1:]):
        with pytest.raises(ValueError):resolve_fx_priority(s,p,destinations=bad)

def test_exact_context_and_disabled_provider_priority():
    s,p,(a,b,c)=fixture()
    with pytest.raises(ValueError):set_priority(s,p,replace(a,source=replace(a.source,source_revision=2)),1)
    for invalid in (-1,10000,True,1.5):
        with pytest.raises(ValueError):set_priority(s,p,a,invalid)
    with pytest.raises(ValueError):resolve_fx_priority(s,replace(p,values=((a.provider_id,1),(a.provider_id,2))))
    with pytest.raises(ValueError):resolve_fx_priority(s,replace(p,catalog=replace(p.catalog,index_revision=3)))
    s2=set_fx_enabled(s,a,False)
    p=set_priority(s2,p,a,4)
    s2=set_fx_enabled(s2,a,True)
    assert dict(p.values)[a.provider_id]==4
    assert not resolve_fx_priority(s2,p).export_allowed
