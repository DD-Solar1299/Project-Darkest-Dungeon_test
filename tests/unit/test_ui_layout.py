"""SCN-HOME/SCN-QUICK layout model, storage and service. Synthetic tmp_path only."""
import json
import pytest
from dd_viewer.shared.models.home_purpose import PURPOSES,PURPOSE_KEYS,QUICK_ROUTE,purpose
from dd_viewer.shared.models.ui_layout import UiLayout,QuickPin,MAX_QUICK_PINS
from dd_viewer.backend.settings.ui_layout_storage import FileUiLayoutStorage,SessionUiLayoutStorage,FILE_NAME
from dd_viewer.backend.services.common.ui_layout import UiLayoutService
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.shared.contracts.result import ResultStatus


def test_purposes_cover_scenarios_a_to_h_with_known_routes():
    assert PURPOSE_KEYS==tuple("abcdefgh") and [p.scenario for p in PURPOSES]==list("ABCDEFGH")
    registry=RouteRegistry()
    for entry in PURPOSES:
        for address in entry.targets:
            assert address.route_id==QUICK_ROUTE or registry.route(address.route_id) is not None
    assert purpose("h").targets[0].route_id==QUICK_ROUTE and purpose("z") is None


def test_layout_validation_and_json_round_trip():
    layout=UiLayout(tuple("hgfedcba"),frozenset("ab"),(10,20,400,300),0.5,False,(QuickPin("hero_class","crusader","Crusader"),))
    assert UiLayout.from_json(json.loads(json.dumps(layout.to_json())))==layout
    for bad in (dict(home_order=("a",)),dict(home_hidden=frozenset("z")),dict(quick_opacity=0.1),
                dict(quick_geometry=(0,0,10,10)),dict(quick_on_top=1),
                dict(quick_pins=(QuickPin("x","a","a"),QuickPin("x","a","b")))):
        with pytest.raises(ValueError):
            UiLayout(**bad)
    with pytest.raises(ValueError):
        QuickPin("Bad Type","a","a")
    with pytest.raises(ValueError):
        UiLayout(quick_pins=tuple(QuickPin("x",str(i),"l") for i in range(MAX_QUICK_PINS+1)))


def test_service_rejects_invalid_and_keeps_prior():
    service=UiLayoutService()
    assert not service.persistent
    assert service.update(home_order=("a",)).status is ResultStatus.ERROR
    assert service.get().data==UiLayout()
    assert service.update(quick_opacity=0.6).data.quick_opacity==0.6


def test_file_storage_persists_atomically_and_tolerates_bad_file(tmp_path):
    root=tmp_path/"app"
    service=UiLayoutService(FileUiLayoutStorage(root))
    assert service.persistent
    assert service.update(home_hidden=frozenset("c"),quick_pins=(QuickPin("trinket","sun_ring","Sun Ring"),)).status is ResultStatus.OK
    reloaded=FileUiLayoutStorage(root).load()
    assert reloaded.home_hidden==frozenset("c") and reloaded.quick_pins[0].data_id=="sun_ring"
    assert [p.name for p in root.iterdir()]==[FILE_NAME]
    (root/FILE_NAME).write_text("{not json",encoding="utf-8")
    broken=FileUiLayoutStorage(root)
    assert broken.load_failed and broken.load()==UiLayout()
    assert (root/FILE_NAME).read_text(encoding="utf-8")=="{not json"  # untouched until next save


def test_session_storage_type_guard():
    with pytest.raises(TypeError):
        SessionUiLayoutStorage().save({})
