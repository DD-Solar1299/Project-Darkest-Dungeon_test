"""Synthetic FX discovery and session intent only."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RecordRef,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinResourceCandidate,SkinSourceObservation,SkinScanResult
from dd_viewer.shared.models.skin_fx import FxSelection,discover_fx,set_fx_enabled

def fixture():
    def src(kind):return SourceRef(uuid4(),kind,uuid4(),1,SourceStatus.VALID)
    a,b,c,d=src(SourceType.BASE_GAME),src(SourceType.LOCAL_MOD),src(SourceType.STEAM_MOD),src(SourceType.USER_CUSTOM)
    hero=RecordRef("hero_class",uuid4(),"alpha",a.source_type,a.source_id,record_revision=1)
    folder="heroes/alpha"
    def res(s,path,role):
        return SkinResourceCandidate(FileRef(path,source=s.source_type,source_id=s.source_id,exists=True,fingerprint=Fingerprint("a"*64)),role)
    skin=SkinCandidate(uuid4(),hero,a,folder,folder+"/alpha_A","A","alpha_","EXACT_HERO_CONTEXT",
        (res(a,folder+"/alpha_A/fx/hit.png","FX_PNG"),res(a,folder+"/alpha_A/body.png","PNG")))
    rows=(SkinSourceObservation(a,"COMMITTED_INVENTORY",True,(skin,),(res(a,folder+"/fx/hit.skel","SHARED_FX_SKEL"),)),
        SkinSourceObservation(b,"COMMITTED_INVENTORY",True,(),(res(b,folder+"/fx/hit.skel","SHARED_FX_SKEL"),res(b,"dlc/"+folder+"/fx/hit.png","SHARED_FX_PNG"))),
        SkinSourceObservation(c,"COMMITTED_INVENTORY",True),SkinSourceObservation(d,"SOURCE_NOT_CURRENT",False))
    return SkinScanResult(hero,4,rows,None,"UNKNOWN","PARTIAL_INVENTORY"),skin

def test_fx_provider_observations_include_shared_only_and_separate_roots():
    report,skin=fixture()
    cat=discover_fx(report)
    assert len(cat.providers)==3 and len({p.provider_id for p in cat.providers})==3
    base=next(p for p in cat.providers if p.origin=="BASE_GAME_SOURCE")
    assert base.candidate_ids==(skin.candidate_id,)
    assert {o.scope for o in base.files}=={"SLOT","SHARED_OBSERVATION"}
    assert all(p.effective_status==p.required_status=="UNKNOWN" and p.binding_status=="UNVERIFIED" for p in cat.providers)
    assert all(not p.candidate_ids for p in cat.providers if p.origin=="OTHER_SOURCE")
    assert {s.status for s in cat.sources}=={"OBSERVED","NOT_OBSERVED","UNKNOWN"}
    assert discover_fx(replace(report,sources=tuple(reversed(report.sources))))==cat

def test_fx_intent_exact_and_independent():
    report,skin=fixture()
    cat=discover_fx(report)
    state=FxSelection(cat)
    p=next(p for p in cat.providers if p.origin=="OTHER_SOURCE")
    enabled=set_fx_enabled(state,p,True)
    assert enabled.enabled==(p,) and not state.enabled and not enabled.merge_allowed and not enabled.export_allowed
    assert not set_fx_enabled(enabled,p,False).enabled
    assert report.candidates==(skin,)
    changed=replace(p,source=replace(p.source,source_revision=2))
    with pytest.raises(ValueError):set_fx_enabled(state,changed,True)
    scoped=FxSelection(discover_fx(replace(report,sources=(report.sources[0],))))
    with pytest.raises(ValueError):set_fx_enabled(scoped,p,True)

def test_fx_invalid_references_and_incomplete_providers():
    report,skin=fixture()
    row=report.sources[0]
    partial=replace(row,complete=False,inventory_status="PARTIAL_INVENTORY")
    cat=discover_fx(replace(report,sources=(partial,)))
    assert "SOURCE_INCOMPLETE" in cat.providers[0].issues
    with pytest.raises(ValueError):set_fx_enabled(FxSelection(cat),cat.providers[0],True)
    duplicate=replace(row,shared_resources=row.shared_resources*2)
    cat=discover_fx(replace(report,sources=(duplicate,)))
    assert "AMBIGUOUS_FX_PATH" in cat.providers[0].issues
    with pytest.raises(ValueError):set_fx_enabled(FxSelection(cat),cat.providers[0],True)
    resource=row.shared_resources[0]
    bad=replace(row,shared_resources=(replace(resource,ref=replace(resource.ref,path="heroes/beta/fx/hit.skel")),))
    with pytest.raises(ValueError):discover_fx(replace(report,sources=(bad,)))
    bad=replace(row,shared_resources=(replace(resource,ref=replace(resource.ref,source_id=report.sources[1].source.source_id)),))
    with pytest.raises(ValueError):discover_fx(replace(report,sources=(bad,)))
