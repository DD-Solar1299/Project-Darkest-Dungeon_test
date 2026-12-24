"""Top bar, global search and status bar (user feedback 2026-12-23), offscreen."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import time
import tomllib
from pathlib import Path
import pytest
from PySide6.QtCore import QEvent,QPoint,QPointF,Qt
from PySide6.QtGui import QInputMethodEvent,QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from dd_viewer.bootstrap import APP_ROUTES,create_diagnostics,create_preferences,create_read_session,module_routes
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.top_search import ENTRY,emphasis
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


def focus(window):
    window.activateWindow();window.search.setFocus();app.processEvents()
    return window.search_dropdown


def rows(dropdown,kind=None):
    entries=[dropdown.list.item(i).data(ENTRY) for i in range(dropdown.list.count())]
    return [e.text for e in entries if kind in (None,e.kind)]


def click(dropdown,text,right=False):
    item=next(dropdown.list.item(i) for i in range(dropdown.list.count()) if dropdown.list.item(i).text()==text)
    area=dropdown.list.visualItemRect(item)
    spot=QPoint(area.right()-15,area.center().y()) if right else area.center()
    QTest.mouseClick(dropdown.list.viewport(),Qt.MouseButton.LeftButton,pos=spot)


def test_recent_searches_open_from_the_empty_box(window):
    for text in ("없앨 것","성전사","해골"):
        window.settings_service.remember_search(text)
    dropdown=focus(window)
    QTest.mouseClick(window.search,Qt.MouseButton.LeftButton)
    assert dropdown.list.isVisible() and rows(dropdown)==["최근 검색","해골","성전사","없앨 것"]
    field=window.search.mapTo(window,QPoint(0,window.search.height()))
    shown=dropdown.list.mapTo(window,QPoint(0,0))
    assert (shown.x(),shown.y())==(field.x(),field.y()-1) and dropdown.list.width()==window.search.width()
    click(dropdown,"없앨 것",right=True)
    assert rows(dropdown,"recent")==["해골","성전사"] and window.settings_service.history().data==("해골","성전사")
    QTest.keyClick(window.search,Qt.Key.Key_Down);QTest.keyClick(window.search,Qt.Key.Key_Down)
    QTest.keyClick(window.search,Qt.Key.Key_Return)
    assert window.search.text()=="성전사" and not dropdown.list.isVisible() and not window.search.property("joined")
    wait(window)


def test_typing_lists_menus_and_results_under_the_box(window):
    register(window)
    window.settings_service.remember_search("성전사")
    panel,dropdown=window.read_panel,focus(window)
    QTest.keyClicks(window.search,"crus")
    assert dropdown.list.isVisible() and window.search.property("joined")
    wait(window,lambda:panel.current_page is not None)
    assert rows(dropdown)[0]=="‘crus’ 검색" and "성전사 (crusader)" in rows(dropdown,"hit")
    assert not panel.search_box.isVisible()                               # the page does not move while typing
    assert window.settings_service.history().data==("성전사",)            # half-typed words are not kept
    click(dropdown,"성전사 (crusader)");wait(window)
    assert window.state.active_route=="hero.viewer" and window.settings_service.history().data==("crus","성전사")
    window.search.setText("영웅");focus(window).show()
    assert "영웅 목록" in rows(dropdown,"menu") and not [t for t in rows(dropdown,"menu") if "구현 대기" in t]
    window.search.setText("설정");dropdown.show()
    assert "설정" in rows(dropdown,"menu")
    click(dropdown,"설정");wait(window)
    assert window.state.active_route=="settings"
    window.search.setText("성전");dropdown.show()
    assert rows(dropdown,"recent")==["성전사"]
    QTest.keyClick(window.search,Qt.Key.Key_Escape)
    assert not dropdown.list.isVisible() and window.search.text()=="성전"
    QTest.keyClick(window.search,Qt.Key.Key_Return)
    wait(window,lambda:panel.current_page is not None)
    assert panel.search_box.isVisible() and panel.results.count()==1 and not dropdown.list.isVisible()


def test_a_syllable_still_being_written_already_gives_suggestions(window):
    register(window)
    dropdown=focus(window)
    window.search.setText("성전");window.search.setCursorPosition(2)
    app.sendEvent(window.search,QInputMethodEvent("사",[]))
    wait(window,lambda:"성전사 (crusader)" in rows(dropdown,"hit"))
    assert window.search.text()=="성전" and rows(dropdown)[0]=="‘성전사’ 검색"
    assert window.settings_service.history().data==()
    app.sendEvent(window.search,QInputMethodEvent("",[]))


def test_the_list_offers_to_read_sources_the_search_cannot_see(window):
    dropdown=focus(window)
    QTest.keyClicks(window.search,"zz")
    assert rows(dropdown,"action")==["게임 폴더 등록하기"]
    window.search.clear()
    register(window,read=False)
    focus(window);QTest.keyClicks(window.search,"crus")
    click(dropdown,"지금 읽기")
    wait(window,lambda:"성전사 (crusader)" in rows(dropdown,"hit"))
    assert dropdown.list.isVisible() and not rows(dropdown,"action")


def test_the_part_not_typed_yet_is_bold():
    assert emphasis("드롭다운 메뉴","드롭다운")==(("드롭다운",False),(" 메뉴",True))
    assert emphasis("Crusader","sad")==(("Cru",True),("sad",False),("er",True))
    assert emphasis("성전사 (crusader)","zz")==(("성전사 (crusader)",False),)


def test_program_information_says_alpha_and_keeps_the_number(window):
    window.version="0.3.0";window.retranslate()
    assert window.version_label.text()=="알파" and "0.3.0" in window.version_label.toolTip()


def test_the_version_history_starts_with_the_number_of_this_program():
    root=Path(__file__).resolve().parents[2]
    number=tomllib.loads((root/"pyproject.toml").read_text("utf-8"))["project"]["version"]
    for language,stage in (("ko","알파"),("en","Alpha")):
        text=(root/f"src/dd_viewer/modules/help_text/changes.{language}.md").read_text("utf-8")
        assert next(line for line in text.splitlines() if line.startswith("## "))==f"## {number} {stage}"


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
