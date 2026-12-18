"""Pure preference service tests, no game or filesystem."""
from dataclasses import replace
from uuid import uuid4
from dd_viewer.backend.settings.preferences import SessionPreferencesStorage
from dd_viewer.backend.services.common.favorites import FavoriteService
from dd_viewer.backend.services.common.settings import SettingsService
from dd_viewer.shared.models.preferences import FavoriteKind,FavoriteTarget,Pin,SettingsSnapshot,SettingsPatch
from dd_viewer.shared.models.identity import RecordRef,SourceType
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.frontend.app.pin_projection import partition_pins


def ref():
    return RecordRef("combat_skill",uuid4(),"same",SourceType.USER_CUSTOM,uuid4(),record_revision=0)


def setup():
    store=SessionPreferencesStorage(SettingsSnapshot(ui_language="koreana",game_language="koreana"))
    return store,FavoriteService(store,menu_routes=("home","settings")),SettingsService(store)


def test_favorite_exact_identity_idempotence_and_kind_filter():
    store,service,settings=setup()
    one,two=ref(),ref()
    a=FavoriteTarget(FavoriteKind.RECORD,record_ref=one)
    b=FavoriteTarget(FavoriteKind.RECORD,record_ref=two)
    menu=FavoriteTarget(FavoriteKind.MENU_ROUTE,route_id="home")
    assert service.add(a,expected_revision=0).data.revision==1
    later=FavoriteTarget(FavoriteKind.RECORD,record_ref=replace(one,record_revision=1))
    assert service.add(later,expected_revision=1).data.revision==1
    assert service.add(b,expected_revision=1).data.revision==2
    assert service.add(menu,expected_revision=2).data.revision==3
    assert len(service.list(FavoriteKind.RECORD).data)==2
    assert len(service.list(FavoriteKind.MENU_ROUTE).data)==1
    assert service.remove(a,expected_revision=0).errors[0].code is ErrorCode.STALE_REVISION
    assert service.remove(later,expected_revision=3).data.revision==4
    assert service.list(FavoriteKind.RECORD).data[0].target==b
    assert service.remove(a,expected_revision=4).data.revision==4
    assert settings.get().data.revision==0


def test_pin_independent_view_filtered_projection():
    store,service,settings=setup()
    one,two,three=ref(),ref(),ref()
    a=FavoriteTarget(FavoriteKind.RECORD,record_ref=one)
    assert service.add(a,expected_revision=0).status is ResultStatus.OK
    assert service.set_pin(Pin("hero.list",two),True,expected_revision=1).status is ResultStatus.OK
    assert service.set_pin(Pin("hero.list",one),True,expected_revision=2).status is ResultStatus.OK
    assert service.set_pin(Pin("hero.viewer",three),True,expected_revision=3).status is ResultStatus.OK
    pins=service.list_pins("hero.list").data
    pinned,ordinary=partition_pins((three,one,two),pins,"hero.list",record_ref=lambda r:r)
    assert pinned==(one,two) and ordinary==(three,)
    assert partition_pins((three,),pins,"hero.list",record_ref=lambda r:r)==((),(three,))
    assert service.remove(a,expected_revision=4).data.entries==()
    assert service.list_pins("hero.list").data==pins
    assert service.set_pin(Pin("hero.list",two),False,expected_revision=5).status is ResultStatus.OK
    assert service.list_pins("hero.viewer").data==(Pin("hero.viewer",three),)


def test_setting_preview_validation_apply_stale_and_reset():
    store,favorites,service=setup()
    original=service.get().data
    patch=SettingsPatch(0,(("theme","light"),("search_mode","enter")))
    preview=service.validate(patch)
    assert preview.data.theme=="light" and service.get().data==original
    bad=service.apply(SettingsPatch(0,(("theme","invalid"),)))
    assert bad.status is ResultStatus.ERROR and service.get().data==original
    assert service.apply(patch).data.revision==1
    assert service.apply(patch).errors[0].code is ErrorCode.STALE_REVISION
    assert service.reset("CFG-01",expected_revision=1,confirmed=False).status is ResultStatus.ERROR
    updated=service.reset("CFG-01",expected_revision=1,confirmed=True).data
    assert updated.theme=="dark" and updated.search_mode=="enter"
    assert service.apply(SettingsPatch(updated.revision,(("ui_language","english"),))).data.game_language=="koreana"
    assert service.apply(SettingsPatch(3,(("mcp_enabled",True),))).errors[0].code is ErrorCode.UNSUPPORTED
    assert service.reset("ALL",expected_revision=3,confirmed=True).data.ui_language=="koreana"


def test_storage_rejection_preserves_settings_and_favorites(monkeypatch):
    store,favorites,service=setup()
    def refuse(*args):
        raise OSError("private path")
    monkeypatch.setattr(store,"replace_favorites",refuse)
    monkeypatch.setattr(store,"replace_settings",refuse)
    menu=FavoriteTarget(FavoriteKind.MENU_ROUTE,route_id="home")
    assert favorites.add(menu,expected_revision=0).status is ResultStatus.ERROR
    assert not favorites.snapshot().data.entries
    result=service.apply(SettingsPatch(0,(("theme","light"),)))
    assert result.status is ResultStatus.ERROR and "private path" not in repr(result)
    assert service.get().data.theme=="dark" and service.get().data.revision==0


def test_recent_history_limit_dedup_off_and_explicit_delete():
    store,favorites,service=setup()
    for i in range(23):
        assert service.remember_search(f"query {i}").status is ResultStatus.OK
    assert len(service.history().data)==20 and service.history().data[0]=="query 22"
    assert service.remember_search(" QUERY 10 ").data[0]=="QUERY 10"
    assert len(service.history().data)==20
    service.apply(SettingsPatch(0,(("history_enabled",False),)))
    before=service.history().data
    assert service.remember_search("new").data==before
    assert service.remove_history("QUERY 10").data==before[1:]
    assert service.clear_history(confirmed=False).status is ResultStatus.ERROR
    assert service.clear_history(confirmed=True).data==()
