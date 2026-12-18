"""FA-08 actual app-directory restart, CAS and source service roundtrip."""
from dataclasses import replace
import sqlite3
import pytest

from dd_viewer.backend.settings.app_preferences import AppPreferencesStorage
from dd_viewer.backend.services.common.settings import SettingsService
from dd_viewer.backend.services.common.favorites import FavoriteService
from dd_viewer.shared.models.preferences import SettingsSnapshot, SettingsPatch, FavoriteTarget, FavoriteKind, Pin
from dd_viewer.shared.models.identity import RecordRef, SourceType
from dd_viewer.shared.contracts.result import ResultStatus
from uuid import uuid4


def test_restart_all_implemented_settings_and_exact_favorites(tmp_path):
    root=tmp_path/'앱 설정'
    store=AppPreferencesStorage(root,SettingsSnapshot())
    settings=SettingsService(store)
    favorites=FavoriteService(store,menu_routes=('home',))
    ref=RecordRef('hero_class',uuid4(),'alpha',SourceType.LOCAL_MOD,uuid4(),record_revision=2)
    changes=(('theme','light'),('ui_language','koreana'),('game_language','koreana'),
             ('search_mode','enter'),('history_enabled',False))
    assert settings.apply(SettingsPatch(0,changes)).status is ResultStatus.OK
    assert favorites.add(FavoriteTarget(FavoriteKind.RECORD,record_ref=ref),expected_revision=0).status is ResultStatus.OK
    assert favorites.set_pin(Pin('hero.list',ref),True,expected_revision=1).status is ResultStatus.OK
    reopened=AppPreferencesStorage(root,SettingsSnapshot())
    assert all(getattr(reopened.settings(),key)==value for key,value in changes)
    assert reopened.favorites().entries[0].target.record_ref==ref
    assert reopened.favorites().pins==(Pin('hero.list',ref),)
    assert reopened.history()==()
    assert reopened.build_library()==store.build_library()
    assert reopened.registered_relations()==store.registered_relations()
    assert reopened.comic_library()==store.comic_library()


def test_concurrent_stale_save_and_failed_write_preserve_last_good(tmp_path):
    store=AppPreferencesStorage(tmp_path/'app',SettingsSnapshot())
    other=AppPreferencesStorage(tmp_path/'app',SettingsSnapshot())
    stale=other.settings()
    store.replace_settings(stale,replace(stale,theme='light',revision=1))
    with pytest.raises(ValueError):
        other.replace_settings(stale,replace(stale,theme='dark',revision=1))
    with sqlite3.connect(store.path) as db:
        db.execute("CREATE TRIGGER fail_save BEFORE UPDATE ON collections BEGIN SELECT RAISE(ABORT, 'full'); END")
    result=SettingsService(store).apply(SettingsPatch(1,(('theme','dark'),)))
    assert result.status is ResultStatus.ERROR
    assert other.settings().theme=='light' and other.settings().revision==1


def test_corrupt_existing_database_is_not_reset(tmp_path):
    store=AppPreferencesStorage(tmp_path/'app',SettingsSnapshot())
    with sqlite3.connect(store.path) as db:
        db.execute("DELETE FROM collections WHERE kind='settings'")
    original=store.path.read_bytes()
    with pytest.raises(OSError):AppPreferencesStorage(store.root,SettingsSnapshot())
    assert store.path.read_bytes()==original


def test_missing_previously_initialized_database_is_not_recreated(tmp_path):
    store=AppPreferencesStorage(tmp_path/'app',SettingsSnapshot())
    store.path.unlink()
    with pytest.raises(OSError):AppPreferencesStorage(store.root,SettingsSnapshot())
    assert not store.path.exists()


def test_registered_source_restart_remains_read_only_and_requires_index(tmp_path):
    from dd_viewer.bootstrap import create_read_session
    from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
    from dd_viewer.shared.contracts.query import Query,PageRequest
    root=tmp_path/'mod'
    hero=root/'heroes'/'alpha';hero.mkdir(parents=True)
    info=hero/'alpha.info.darkest'
    original=b'id_index: .index 0\nresistances: .stun 0% .poison 60%\nweapon: .name alpha_weapon_0 .dmg 1 2\n'
    info.write_bytes(original)
    store=AppPreferencesStorage(tmp_path/'app',SettingsSnapshot())
    refs=[]
    for restart in (False,True):
        session=create_read_session(registration_storage=store)
        def run(c):return session.execute(c,lambda:False)
        try:
            if not restart:
                preview=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
                registered=run(ReadCommand(R.REGISTER,token=preview.token,confirmed=True)).data.refresh_ref
            else:
                registered=store.load()
                from dd_viewer.backend.settings.registration import decode_registration
                registered=decode_registration(registered).scopes[0].ref
            refs.append(registered)
            assert run(ReadCommand(R.REFRESH,source_id=registered.source_id,source_revision=registered.source_revision,confirmed=True)).status is ResultStatus.OK
            result=run(ReadCommand(R.VIEW_LIST,query=Query('hero_list','english',page_request=PageRequest(24)),source_types=(SourceType.LOCAL_MOD,)))
            # No Localization fixture: partial display coverage is explicit, not a load failure.
            assert result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and len(result.data.items)==1
            assert result.data.items[0].record_ref.source_id==refs[0].source_id
        finally:session.close()
    assert refs[0]==refs[1] and info.read_bytes()==original
