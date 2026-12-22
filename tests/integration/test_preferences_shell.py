"""Qt offscreen preference/service integration. No real game paths."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import time
from PySide6.QtWidgets import QApplication
from dd_viewer.frontend.components.theme import DARK,LIGHT
from PySide6.QtTest import QTest
from dd_viewer.bootstrap import create_preferences,create_read_session,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.shared.models.preferences import FavoriteKind,FavoriteTarget


def wait_for(predicate):
    deadline=time.monotonic()+8
    while time.monotonic()<deadline:
        QApplication.processEvents()
        if predicate():
            return
        time.sleep(0.01)  # QTest.qWait holds the GIL and starves the worker thread
    assert predicate(),"Qt result timeout"


def make_window():
    navigation=RouteRegistry(enabled_routes=(*READ_ROUTES,"favorites"))
    fav,settings=create_preferences(navigation,ui_language="koreana")
    bridge=TaskBridge(create_read_session)
    return bridge,AppShell(navigation,"test",bridge,favorites=fav,settings_service=settings)


def finish(bridge,window):
    bridge.cancel()
    wait_for(lambda:not bridge.busy)
    window.preference_panel.discard_draft()
    window.close()
    assert bridge.shutdown()


def test_favorites_toolbar_tabs_and_source_removal(tmp_path):
    app=QApplication.instance() or QApplication([])
    bridge,window=make_window()
    panel=window.read_panel
    prefs=window.preference_panel
    root=tmp_path/"mod"
    (root/"effects").mkdir(parents=True)
    path=root/"effects/a.effects.darkest"
    raw=b'effect: .name "alpha"'
    path.write_bytes(raw)
    try:
        window.show()
        app.processEvents()
        window.favorite.click()
        assert window.favorite.text()=="★"
        window.favorite.click()
        assert window.favorite.text()=="☆"
        window.favorite.click()
        window.open_route("settings")
        panel.path.setText(str(root))
        panel.kind.setCurrentIndex(3)
        panel.preview.click()
        wait_for(lambda:panel.candidate is not None and not bridge.busy)
        panel.confirm=lambda message:True
        panel.register.click()
        wait_for(lambda:bool(panel.rows) and panel.rows[0].scan_state=="READY" and not bridge.busy)
        window.open_route("data.custom")
        window.search.setText("alpha")
        panel.enter_search()
        wait_for(lambda:panel.current_page is not None and not bridge.busy)
        panel.results.setCurrentRow(0)
        assert panel.record_favorite.isEnabled()
        panel.record_favorite.click()
        assert len(window.favorites.list(FavoriteKind.RECORD).data)==1
        assert "★" in panel.record_favorite.text()
        window.open_route("favorites")
        assert prefs.favorite_list.count()==2
        prefs.tabs.setCurrentIndex(1)
        assert prefs.favorite_list.count()==1
        prefs.tabs.setCurrentIndex(2)
        assert prefs.favorite_list.count()==1
        window.open_route("settings")
        panel.remove.click()
        wait_for(lambda:not panel.rows and not bridge.busy)
        window.open_route("favorites")
        assert prefs.favorite_list.count()==1 and "사용 불가" in prefs.favorite_list.item(0).text()
        prefs.remove_button.click()
        assert prefs.favorite_list.count()==0
        assert path.read_bytes()==raw
    finally:
        finish(bridge,window)


def test_settings_draft_preview_apply_history_and_language():
    app=QApplication.instance() or QApplication([])
    bridge,window=make_window()
    prefs=window.preference_panel
    try:
        window.show()
        window.open_route("settings")
        assert prefs.sections.count()==9 and prefs.section_id=="CFG-02"
        prefs.sections.setCurrentIndex(0)
        assert not window.read_panel.source_box.isVisible()
        theme=prefs.controls["theme"]
        theme.setCurrentIndex(theme.findData("light"))
        assert LIGHT["bg_app"] in window.styleSheet() and window.applied_settings.theme=="dark"
        prefs.cancel_button.click()
        assert DARK["bg_app"] in window.styleSheet() and not prefs.patch().changes
        prefs.sections.setCurrentIndex(3)
        mode=prefs.controls["search_mode"]
        mode.setCurrentIndex(mode.findData("enter"))
        prefs.apply_button.click()
        assert window.applied_settings.search_mode=="enter"
        window.search.setText("alpha")
        QTest.qWait(400)
        assert not bridge.busy and window.read_panel.current_page is None
        window.read_panel.enter_search()
        wait_for(lambda:window.read_panel.current_page is not None and not bridge.busy)
        assert window.settings_service.history().data==("alpha",)
        prefs.controls["history_enabled"].setChecked(False)
        prefs.apply_button.click()
        window.search.setText("beta")
        window.read_panel.enter_search()
        wait_for(lambda:window.read_panel.current_page is not None and not bridge.busy)
        assert window.settings_service.history().data==("alpha",)
        window.lang.setCurrentIndex(1)
        assert window.language=="english" and window.applied_settings.game_language=="koreana"
        assert prefs.sections.itemText(0)=="CFG-01 General"
        prefs.confirm=lambda message:True
        prefs.reset("ALL")
        assert window.applied_settings.search_mode=="auto" and window.language=="koreana"
        assert window.settings_service.history().data==("alpha",)
        prefs.clear_history()
        assert window.settings_service.history().data==()
    finally:
        finish(bridge,window)
