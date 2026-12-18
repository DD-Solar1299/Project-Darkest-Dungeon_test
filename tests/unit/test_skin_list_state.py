"""Pure list selection regression: source-scoped refresh and exact identity guards."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceType,SourceStatus,SourceRef,RecordRef
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinScanResult,SkinSourceObservation
from dd_viewer.frontend.app.skin_list_state import SkinListFilter,SkinListSelection

def test_skin_list_selection_exact_scope_and_revision():
    def source(mod):return SourceRef(uuid4(),SourceType.STEAM_MOD,uuid4(),1,SourceStatus.VALID,mod)
    a,b=source("12345"),source("56789")
    hero=RecordRef("hero_class",uuid4(),"alpha",a.source_type,a.source_id,record_revision=1)
    def candidate(source,slot):
        return SkinCandidate(uuid4(),hero,source,"heroes/alpha","heroes/alpha/alpha_"+slot,slot,"alpha_",
            "HERO_ID_PATH_CANDIDATE",(),portrait_status="PATH_OBSERVED")
    x,y=candidate(a,"B"),candidate(b,"A")
    def row(source,candidates,complete=True):return SkinSourceObservation(source,"COMMITTED_INVENTORY",complete,candidates)
    def report(rows):return SkinScanResult(hero,4,rows,None,"UNKNOWN","COMMITTED_PATH_CANDIDATES_ONLY")
    whole=report((row(a,(x,)),row(b,(y,))))
    state=SkinListSelection()
    assert state.accept(whole)==0
    assert state.visible(SkinListFilter(sort="slot"))==(y,x)
    assert state.visible(SkinListFilter(sort="slot",descending=True))==(x,y)
    assert state.visible(SkinListFilter(text="12345"))==(x,)
    assert set(state.visible(SkinListFilter(text="localized"),("Localized Hero",)))=={x,y}
    assert state.visible(SkinListFilter(source_id=str(b.source_id)))==(y,)
    assert state.visible(SkinListFilter(compatibility="SAFE"))==()
    state.set_selected((x.candidate_id,y.candidate_id),True)
    assert state.visible(SkinListFilter(selection="unselected"))==()
    state.suspend()
    with pytest.raises(ValueError):state.set_selected((x.candidate_id,),False)
    assert state.accept(report((row(a,(x,)),)))==0
    assert state.selected_ids=={x.candidate_id,y.candidate_id}
    with pytest.raises(ValueError):state.set_selected((y.candidate_id,),False)
    changed=replace(x,portrait_status="UNKNOWN")
    assert state.accept(report((row(a,(changed,)),)))==1
    assert state.selected_ids=={y.candidate_id}
    assert state.accept(replace(whole,index_revision=5))==1
    assert not state.selected_ids
    state.accept(report((row(a,(x,),False),row(b,(y,)))))
    assert state.visible(SkinListFilter(issue="WARNING"))==(x,)
    assert state.visible(SkinListFilter(issue="UNKNOWN"))==(y,)
    with pytest.raises(ValueError):state.set_selected((uuid4(),),True)
    assert not state.selected_ids
