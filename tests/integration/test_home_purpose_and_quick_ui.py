"""SCN-HOME doors and SCN-QUICK window, Qt offscreen, no data sources."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.services.common.ui_layout import UiLayoutService
from dd_viewer.backend.settings.ui_layout_storage import FileUiLayoutStorage
from dd_viewer.bootstrap import create_preferences
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.ui_layout import QuickPin

app=QApplication.instance() or QApplication([])


def make_window(layout=None):
    nav=RouteRegistry(enabled_routes=("favorites",))
    favorites,settings=create_preferences(nav,ui_language="koreana")
    return AppShell(nav,"test",None,favorites=favorites,settings_service=settings,ui_layout=layout)


def test_home_shows_eight_doors_and_disables_unbuilt_targets():
    w=make_window()
    panel=w.home_purpose
    assert not panel.isHidden() and list(panel.cards)==list("abcdefgh")
    buttons=dict(panel.target_buttons["e"])
    assert buttons[Address("favorites")].isEnabled()
    pending=buttons[Address("hero.viewer")]
    assert not pending.isEnabled() and "—" in pending.toolTip()
    deferred=dict(panel.target_buttons["a"])[Address("monster.list")]
    assert not deferred.isEnabled()
    buttons[Address("favorites")].click()
    assert w.state.active_route=="favorites" and w.home_purpose.isHidden()
    w.go_back()
    assert w.state.active_route=="home" and not w.home_purpose.isHidden()
    w.close()


def test_door_hide_reorder_reset_persist(tmp_path):
    layout=UiLayoutService(FileUiLayoutStorage(tmp_path))
    w=make_window(layout)
    panel=w.home_purpose
    panel.toggle_edit()
    assert set(panel.visibility)==set("abcdefgh")
    panel.visibility["b"].setChecked(False)
    panel.move("h",-1)
    panel.toggle_edit()
    assert "b" not in panel.cards and list(panel.cards)[-2:]==["h","g"]
    w.close()
    again=make_window(UiLayoutService(FileUiLayoutStorage(tmp_path)))
    assert "b" not in again.home_purpose.cards and list(again.home_purpose.cards)[-1]=="g"
    again.home_purpose.toggle_edit()
    again.home_purpose.reset()
    again.home_purpose.toggle_edit()
    assert list(again.home_purpose.cards)==list("abcdefgh")
    again.close()


def test_quick_door_and_address_open_quick_window_without_navigation():
    w=make_window()
    quick=dict(w.home_purpose.target_buttons["h"])[Address("quick")]
    assert quick.isEnabled()
    quick.click()
    assert w.quick_window is not None and w.quick_window.isVisible() and w.state.active_route=="home"
    assert w.quick_window.status.text()==w.ui("alpha.quick.no_data")
    assert not w.quick_window.run_search()
    assert w.open_address("dd1://quick?query=crusader").supported
    assert w.quick_window.query.text()=="crusader"
    bad=w.open_address("dd1://quick?hero=x")
    assert not bad.supported and bad.reason=="address_params_not_supported"
    w.close()
    assert not w.quick_window.isVisible()


def test_quick_window_settings_and_pins_persist(tmp_path):
    layout=UiLayoutService(FileUiLayoutStorage(tmp_path))
    w=make_window(layout)
    window=w.show_quick_lookup()
    window.on_top.setChecked(False)
    window.opacity.setValue(70)
    window.setGeometry(50,60,420,380)
    window.save_geometry()
    layout.update(quick_pins=(QuickPin("hero_class","crusader","Crusader"),))
    window.render_pins()
    assert window.pins.count()==1 and not window.unpin_button.isEnabled()
    window.pins.setCurrentRow(0)
    assert window.unpin_button.isEnabled()
    w.close()
    stored=FileUiLayoutStorage(tmp_path).load()
    assert stored.quick_on_top is False and abs(stored.quick_opacity-0.7)<1e-9
    assert stored.quick_geometry[2:]==(420,380) and stored.quick_pins[0].data_id=="crusader"
    w2=make_window(UiLayoutService(FileUiLayoutStorage(tmp_path)))
    window2=w2.show_quick_lookup()
    assert not window2.on_top.isChecked() and window2.opacity.value()==70 and window2.pins.count()==1
    window2.pins.setCurrentRow(0)
    assert window2.unpin_selected() and window2.pins.count()==0
    w2.close()


def test_quick_search_uses_read_only_search_command_and_ignores_foreign_tasks():
    from types import SimpleNamespace
    from uuid import uuid4
    from PySide6.QtCore import QObject,Signal
    from dd_viewer.shared.contracts.read_session import ReadOperation
    from dd_viewer.shared.contracts.result import ResultStatus
    from dd_viewer.shared.models.identity import RecordRef,SourceType

    class FakeBridge(QObject):
        completed=Signal(object,object)
        def __init__(self):
            super().__init__();self.accepting=True;self.busy=False;self.commands=[]
        def shutdown(self):
            return True
        def submit(self,command):
            self.commands.append(command);return SimpleNamespace(operation_id=uuid4())

    nav=RouteRegistry(enabled_routes=("favorites",))
    favorites,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",None,favorites=favorites,settings_service=settings)
    bridge=FakeBridge()
    w.bridge=bridge  # read-only fake worker for the quick window only
    window=w.show_quick_lookup("sun")
    assert len(bridge.commands)==1
    command=bridge.commands[0]
    assert command.operation is ReadOperation.SEARCH and command.query.text=="sun" and command.query.page_request.limit==20
    ref=RecordRef("trinket",uuid4(),"sun_ring",SourceType.BASE_GAME,uuid4())
    hit=SimpleNamespace(record_ref=ref,display_name="Sun Ring",stale=False)
    page=SimpleNamespace(items=(hit,),index_revision=3)
    foreign=SimpleNamespace(task=SimpleNamespace(operation_id=uuid4()))
    bridge.completed.emit(foreign,SimpleNamespace(status=ResultStatus.OK,data=page,errors=()))
    assert window.results.count()==0  # another panel's task is not ours
    own=SimpleNamespace(task=SimpleNamespace(operation_id=window.task_id))
    bridge.completed.emit(own,SimpleNamespace(status=ResultStatus.OK,data=page,errors=()))
    assert window.results.count()==1 and "Sun Ring" in window.results.item(0).text()
    assert window.details.isEnabled() and window.pin_selected()
    assert w.ui_layout.get().data.quick_pins[0].key==("trinket","sun_ring")
    assert not window.pin_selected()  # no duplicate pin
    bridge.accepting=False
    window.pins.setCurrentRow(0)
    assert not window.use_pin() and window.pending=="sun_ring"
    w.close()
