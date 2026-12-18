"""Synthetic A11/I11 relation lifecycle, source isolation, and classification safety."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import RecordRef,SourceType
from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationKind as K,RegisteredRelationDraft
from dd_viewer.backend.settings.registered_hero_relations import SessionRegisteredRelationStorage
from dd_viewer.backend.services.common.registered_hero_relations import RegisteredHeroRelationService
from dd_viewer.shared.contracts.result import ResultStatus

def hero(data_id="alpha",source=SourceType.LOCAL_MOD):
    return RecordRef("hero_class",uuid4(),data_id,source,uuid4(),record_revision=1)

def make(a,b,kind=K.USER,name="Connection"):
    return RegisteredRelationDraft(a,b,kind,name,"User explanation","User-provided evidence")

def test_registered_relation_lifecycle():
    store=SessionRegisteredRelationStorage()
    service=RegisteredHeroRelationService(store)
    a,b=hero(),hero("beta",SourceType.BASE_GAME)
    draft=make(a,b,K.OFFICIAL)
    assert service.relation_lookup(a).data.status=="NOT_REGISTERED"
    assert service.save_relation(a,draft,expected_revision=0,confirmed=False).status is ResultStatus.ERROR
    created=service.save_relation(a,draft,expected_revision=0,confirmed=True)
    assert created.status is ResultStatus.PARTIAL
    row=created.data.items[0]
    r=row.record
    assert r.authority=="USER_REGISTERED_UNVERIFIED" and not row.navigation_allowed
    assert r.draft.kind is K.OFFICIAL and row.other_endpoint==b
    inverse=service.relation_lookup(b).data.items[0]
    assert inverse.record==r and inverse.other_endpoint==a and inverse.selected_endpoint==b
    assert len(store.registered_relations().records)==1
    assert service.relation_lookup(hero()).data.status=="NOT_REGISTERED"
    stale=replace(a,record_revision=2)
    assert service.relation_lookup(stale).data.status=="REVISION_MISMATCH"
    assert service.save_relation(a,draft,expected_revision=1,confirmed=True).status is ResultStatus.ERROR
    assert service.save_relation(a,draft,expected_revision=0,confirmed=True).status is ResultStatus.ERROR
    assert service.save_relation(a,make(a,hero()),expected_revision=1,confirmed=True,relation_id=r.relation_id,expected_relation_revision=0).status is ResultStatus.ERROR
    changed=replace(draft,kind=K.ANALYSIS,description="Revised explanation")
    edit=service.save_relation(b,changed,expected_revision=1,confirmed=True,relation_id=r.relation_id,expected_relation_revision=0)
    assert edit.data.items[0].record.revision==1
    assert edit.data.items[0].record.draft==changed
    second=service.save_relation(a,make(a,b,K.DATA,"Another claim"),expected_revision=2,confirmed=True)
    assert len(second.data.items)==2
    assert service.delete_relation(stale,r.relation_id,expected_revision=3,expected_relation_revision=1,confirmed=True).status is ResultStatus.ERROR
    assert service.delete_relation(a,r.relation_id,expected_revision=3,expected_relation_revision=0,confirmed=True).status is ResultStatus.ERROR
    assert service.delete_relation(a,r.relation_id,expected_revision=3,expected_relation_revision=1,confirmed=False).status is ResultStatus.ERROR
    deleted=service.delete_relation(a,r.relation_id,expected_revision=3,expected_relation_revision=1,confirmed=True)
    assert len(deleted.data.items)==1
    other=deleted.data.items[0].record
    last=service.delete_relation(b,other.relation_id,expected_revision=4,expected_relation_revision=0,confirmed=True)
    assert last.data.status=="NOT_REGISTERED" and service.relation_lookup(a).data.items==()
    assert RegisteredHeroRelationService(SessionRegisteredRelationStorage()).relation_lookup(a).data.status=="NOT_REGISTERED"

def test_registered_relation_rejects_invalid_claims():
    a,b=hero(),hero("beta")
    with pytest.raises(ValueError):make(a,a)
    with pytest.raises(ValueError):make(a,replace(a,record_revision=2))
    with pytest.raises(ValueError):make(replace(a,record_revision=None),b)
    with pytest.raises(ValueError):make(replace(a,entity_type="trinket"),b)
    with pytest.raises(ValueError):make(a,b,"OFFICIAL")
    with pytest.raises(ValueError):replace(make(a,b),evidence="")
    with pytest.raises(ValueError):replace(make(a,b),description="x"*2049)
    with pytest.raises(ValueError):replace(make(a,b),name="x\x00")
    service=RegisteredHeroRelationService(SessionRegisteredRelationStorage())
    assert service.save_relation(hero(),make(a,b),expected_revision=0,confirmed=True).status is ResultStatus.ERROR
