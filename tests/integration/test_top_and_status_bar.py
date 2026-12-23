"""Top bar, global search and status bar (user feedback 2026-12-23), offscreen."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import time
import pytest
from PySide6.QtCore import QEvent,QPoint,QPointF,Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from dd_viewer.bootstrap import APP_ROUTES,create_diagnostics,create_preferences,create_read_session,module_routes
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.modules import modules
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_catalog import base_fixture,put

app=QApplication.instance() or QApplication([])
HEROES='''<?xml version="1.0" encoding="UTF-8"?><root><language id="koreana">
<entry id="hero_class_name_crusader"><![CDATA[성전사]]></entry>
<entry id="combat_skill_name_crusader_smite"><![CDATA[강타]]></entry></language></root>'''.encode()


def wait(window,done=lambda:True):
    end=time.monotonic()+10
    while window.bridge.busy or not done():
        app.processEvents()
        app.sendPostedEvents(None,QEvent.Type.DeferredDelete)
        time.sleep(.002)
        assert time.monotonic()<end
    app.processEvents()


@pytest.fixture
def window(tmp_path):
    root=tmp_path/"game"
    base_fixture(root)
    put(root,"heroes/crusader/crusader.info.darkest",
        b'id_index: .index 1\ncombat_skill: .id "smite" .level 0 .dmg 0%\ncombat_skill: .id "smite" .level 1 .dmg 0%\n')
    put(root,"localization/heroes.string_table.xml",HEROES)
    nav=RouteRegistry(enabled_routes=(*APP_ROUTES,*module_routes()),extensions=modules())
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    favorites,settings=create_preferences(nav,ui_language="koreana")
    window=AppShell(nav,"test",bridge,favorites=favorites,settings_service=settings)
    window.show()
    window.game=root
    try:
        yield window
    finally:
        bridge.cancel()
        wait(window)
        window.close()
        assert bridge.shutdown()


def register(window,read=True):
    panel,bridge=window.read_panel,window.bridge
    window.open_route("settings")
    panel.confirm=lambda _:True
    if not read:
        panel.submit_refresh=lambda ref:None
    panel.kind.setCurrentIndex(panel.kind.findData(SourceType.LOCAL_MOD.value))
    panel.path.setText(str(window.game))
    panel.preview.click();wait(window)
    panel.register.click();wait(window)
    if not read:
        del panel.submit_refresh
    wait(window,lambda:bool(panel.rows))
    window.open_route("home")


def search(window,text):
    panel=window.read_panel
    window.search.setText(text)
    panel.enter_search()
    wait(window,lambda:panel.current_page is not None)
    return [panel.results.item(i).text() for i in range(panel.results.count())]


def test_search_options_open_again_and_the_program_keeps_working(window):
    panel=window.read_panel
    for _ in range(2):
        window.search_options_button.click()
        assert window.search_options_popup.isVisible() and panel.field.isVisible()
        window.search_options_popup.close()
        wait(window)
    panel.match.setCurrentIndex(panel.match.findData("exact"))
    window.search.setText("crusader")
    assert window.open_route("hero.list").supported and window.open_route("home").supported


def test_search_finds_names_shown_in_the_game_and_opens_the_screen(window):
    register(window)
    panel=window.read_panel
    assert search(window,"성전사")==["성전사 (crusader) · 영웅 · 로컬 모드"]
    assert panel.search_box.mapTo(window,QPoint(0,0)).y()<window.home_card.mapTo(window,QPoint(0,0)).y()
    panel.open_hit.click();wait(window)
    assert window.state.active_route=="hero.viewer"
    assert search(window,"해골")==["해골 방패병 (skeleton_defender_A) · 몬스터 · 로컬 모드"]
    panel.activate_hit(panel.results.item(0));wait(window)
    assert window.state.active_route=="monster.list"
    assert search(window,"강타")==["강타 (smite) · 영웅 기술 · 로컬 모드"]     # two levels, one row
    panel.open_hit.click();wait(window)
    assert window.state.active_route=="codex.skill"
    assert search(window,"Ruins")==["Ruins (crypts) · 던전 · 로컬 모드"]      # English name, Korean program
    assert search(window,"없는이름")==[] and "없습니다" in panel.search_status.text()
    assert "UNVERIFIED" not in panel.search_status.text()


def test_search_says_what_it_cannot_see_and_reads_it(window):
    panel=window.read_panel
    search(window,"설정")
    assert panel.menu_results.isVisible() and panel.source_action.text()==window.ui("alpha.topbar.add_source")
    register(window,read=False)
    assert panel.unread_rows() and search(window,"성전사")==[]
    assert panel.source_action.text()==window.ui("alpha.topbar.read_now")
    panel.source_action.click()
    wait(window,lambda:panel.results.count()==1)
    assert not panel.unread_rows() and not panel.source_action.isVisible()


def test_recent_searches_open_from_the_empty_box(window):
    window.settings_service.remember_search("성전사")
    window.settings_service.remember_search("해골")
    recent=window.recent_searches
    window.activateWindow();window.search.setFocus()
    QTest.mouseClick(window.search,Qt.MouseButton.LeftButton)
    assert recent.list.isVisible() and [recent.list.item(i).text() for i in range(2)]==["해골","성전사"]
    QTest.keyClick(window.search,Qt.Key.Key_Down);QTest.keyClick(window.search,Qt.Key.Key_Down)
    QTest.keyClick(window.search,Qt.Key.Key_Return)
    assert window.search.text()=="성전사" and not recent.list.isVisible()
    wait(window)


def test_status_bar_shows_real_activity(window):
    seen=[]
    window.bridge.event.connect(lambda _:seen.append(window.task_button.text()))
    assert window.scope_button.text()=="출처 ▾" and window.task_button.text()=="작업: 대기 중"
    register(window)
    assert "작업: 출처 읽는 중" in seen and window.scope_button.text()=="출처 1개 ▾"
    search(window,"성전사")
    assert "작업: 검색 중" in seen and window.task_button.text()=="작업: 대기 중"
    window.bridge.submit(ReadCommand(R.LIST),external=True)
    wait(window)
    assert window.task_button.text()=="작업: 외부 AI·프로그램이 사용 중"
    window.external_note.stop();window.update_diagnostics()
    assert window.task_button.text()=="작업: 대기 중"


def test_sidebar_scrolls_without_a_bar_and_dropdowns_have_no_white_edge(window):
    window.resize(1000,600)
    for group in window.groups:
        if not window.state.expanded(group.group.group_id):
            window.state.toggle_group(group.group.group_id)
    window.update_sidebar();app.processEvents()
    bar=window.scroll.verticalScrollBar()
    assert bar.maximum()>0 and not bar.isVisible()
    view=window.scroll.viewport();spot=QPointF(50,50)
    QApplication.sendEvent(view,QWheelEvent(spot,view.mapToGlobal(spot),QPoint(),QPoint(0,-240),Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,Qt.ScrollPhase.NoScrollPhase,False))
    assert bar.value()>0
    window.preview_theme("dark")
    window.lang.showPopup();app.processEvents()
    image=window.lang.view().window().grab().toImage()
    edge=[image.pixelColor(x,y).lightness() for x in range(image.width()) for y in (0,1,image.height()-2,image.height()-1)]
    window.lang.hidePopup()
    assert max(edge)<140


def test_korean_names_of_the_mod_folders():
    assert [ui_text("koreana","menu.data."+k) for k in ("custom","steam","workspace")]==["사용자 모드","스팀 모드","작업 진행 모드"]
