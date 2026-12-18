from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.backend.settings.preferences import SessionPreferencesStorage
from dd_viewer.backend.services.common.settings import SettingsService
from dd_viewer.backend.services.common.hero_recommendations import recommendation,ROWS,UNBOUND_ROWS
from dd_viewer.shared.models.preferences import SettingsSnapshot
from dd_viewer.shared.models.identity import RecordRef,SourceType
from dd_viewer.shared.models.hero_build import BuildSelection,StatOverride
from dd_viewer.shared.models.build_library import BuildDraft,ReferenceIssue,UserHeroMetadata
from dd_viewer.shared.contracts.result import ResultStatus

def test_app_only_library_cas_partial_and_metadata():
    store=SessionPreferencesStorage(SettingsSnapshot())
    service=SettingsService(store)
    hero=RecordRef("hero_class",uuid4(),"crusader",SourceType.BASE_GAME,uuid4(),record_revision=0)
    weapon=replace(hero,entity_type="weapon",record_id=uuid4(),data_id="crusader_weapon_0")
    selection=BuildSelection(1,weapon=weapon,direct_mode=True,overrides=(StatOverride("Max HP",("99",)),))
    draft=BuildDraft("Build one",hero,selection,7,(ReferenceIssue(weapon,"MISSING"),))
    assert service.save_build(draft,expected_revision=0,confirmed=False).status is ResultStatus.ERROR
    a=service.save_build(draft,expected_revision=0,confirmed=True).data
    record=a.records[0]
    assert a.revision==1 and record.revision==0 and record.draft.dependency_status=="UNRESOLVED"
    assert record.draft.selection==selection and not record.execution_allowed
    assert service.save_build(draft,expected_revision=0,confirmed=True).status is ResultStatus.ERROR
    b=service.copy_build(record.build_id,"Copy",expected_revision=1,expected_build_revision=0,confirmed=True).data
    assert len(b.records)==2 and b.records[1].build_id!=record.build_id
    assert b.records[1].draft.issues==record.draft.issues
    update=replace(draft,name="Changed")
    c=service.save_build(update,expected_revision=2,confirmed=True,build_id=record.build_id,expected_build_revision=0).data
    assert c.records[0].revision==1 and c.records[1].draft.name=="Copy"
    assert service.delete_build(record.build_id,expected_revision=3,expected_build_revision=0,confirmed=True).status is ResultStatus.ERROR
    assert service.delete_build(record.build_id,expected_revision=3,expected_build_revision=1,confirmed=False).status is ResultStatus.ERROR
    d=service.delete_build(record.build_id,expected_revision=3,expected_build_revision=1,confirmed=True).data
    assert len(d.records)==1 and d.records[0]==c.records[1]
    meta=UserHeroMetadata(hero,("딜러",),("힐러",),(1,2),("tag","other"))
    e=service.save_hero_metadata(meta,expected_revision=4,confirmed=True).data
    assert e.metadata==(meta,) and e.records==d.records
    later=replace(meta,hero_ref=replace(hero,record_revision=1),tags=())
    g=service.save_hero_metadata(later,expected_revision=5,confirmed=True).data
    assert g.metadata==(later,)
    other=replace(meta,hero_ref=replace(hero,source_id=uuid4(),record_id=uuid4()))
    h=service.save_hero_metadata(other,expected_revision=6,confirmed=True).data
    assert h.metadata==(later,other)
    assert store.settings().revision==0 and store.favorites().revision==0
    assert SettingsService(SessionPreferencesStorage(SettingsSnapshot())).build_library().data.records==()
    with pytest.raises(ValueError):replace(meta,primary=("힐러",))
    with pytest.raises(ValueError):replace(meta,tags=("tag","TAG"))
    with pytest.raises(ValueError):replace(draft,issues=(ReferenceIssue(other.hero_ref,"MISSING"),))
    with pytest.raises(ValueError):replace(draft,name=" ")
    assert len(ROWS)+len(UNBOUND_ROWS)==17
    assert recommendation(hero)==ROWS["crusader"]
    assert recommendation(replace(hero,source=SourceType.LOCAL_MOD)) is None

def test_library_failed_storage_preserves_prior(monkeypatch):
    store=SessionPreferencesStorage(SettingsSnapshot())
    service=SettingsService(store)
    hero=RecordRef("hero_class",uuid4(),"alpha",SourceType.LOCAL_MOD,uuid4(),record_revision=0)
    draft=BuildDraft("alpha",hero,BuildSelection(0),1)
    prior=service.build_library().data
    def fail(*args):raise OSError("synthetic adapter failure")
    monkeypatch.setattr(store,"replace_build_library",fail)
    assert service.save_build(draft,expected_revision=0,confirmed=True).status is ResultStatus.ERROR
    assert service.build_library().data==prior
