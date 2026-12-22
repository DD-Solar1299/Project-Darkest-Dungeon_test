"""Balance analysis screen over the real service, with a synchronous stand-in for the worker."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from types import SimpleNamespace
import pytest
from PySide6.QtCore import Qt
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.analysis.balance_analysis import BalanceAnalysisService
from dd_viewer.backend.services.analysis.combat_simulation import CombatSimulationService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.frontend.app.analysis_balance_panel import AnalysisBalancePanel
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.modules import AppContext,app_context,set_app_context,strings
from dd_viewer.shared.models.analysis_balance import CASE_KEYS,METRICS,Area,Unit
from tests.integration.test_analysis_relations_ui import Bridge,app,settle
from tests.unit.test_balance_analysis import fill
from tests.unit.test_catalog import scope


class Both:
    """Sends each scope to its service, as the read session does."""
    def __init__(self,store):
        self.combat,self.balance=CombatSimulationService(store),BalanceAnalysisService(store)

    def read(self,query,**options):
        return (self.combat if query.scope.startswith("analysis_combat.") else self.balance).read(query,**options)


@pytest.fixture
def panel(tmp_path):
    held=app_context()
    set_app_context(AppContext(tmp_path/"app"))
    store,sc=IndexStore(),scope(tmp_path/"base")
    fill(sc.root)
    assert IndexService(ScannerService(),ParserService(),store).refresh(sc,expected_revision=0,generation=0)[1]
    shell=SimpleNamespace(language="ko",applied_settings=None,read_panel=None)
    shell.ui=lambda key:ui_text(shell.language,key)
    panel=AnalysisBalancePanel(shell,Bridge(Both(store),(sc.ref.source_id,)))
    panel.show_route("analysis.balance")
    settle()
    yield panel
    set_app_context(held)


def run(panel):
    panel.run_button.click()
    settle()


def table(panel):
    head=[panel.table.headerItem().text(i) for i in range(panel.table.columnCount())]
    return {(item:=panel.table.topLevelItem(r)).text(0):dict(zip(head[1:],(item.text(i) for i in range(1,len(head))))) for r in range(panel.table.topLevelItemCount())}


def test_skills_roles_and_sorting(panel):
    run(panel)
    assert "하나 이상" in panel.status.text() and panel.report is None
    panel.hero_buttons[0].click()
    run(panel)
    rows=table(panel)
    assert rows["crusader · battle_heal"]["평균 피해 (전체)"]=="-" and rows["crusader · battle_heal"]["평균 회복"]=="2.5"
    assert rows["crusader · holy_lance"]["닿는 대상 수"]=="3" and "출혈 걸기" not in rows["crusader · smite"]
    assert "실제 게임 시험: 하지 않음" in panel.summary.text()
    panel.table.sortByColumn(1,Qt.SortOrder.DescendingOrder)
    assert panel.table.topLevelItem(0).text(0)=="crusader · holy_lance" and panel.table.topLevelItem(4).text(1)=="-"
    panel.table.sortByColumn(1,Qt.SortOrder.AscendingOrder)
    assert panel.table.topLevelItem(4).text(1)=="-"
    panel.role_box.setCurrentIndex(panel.role_box.findData(Area.HEAL))
    assert list(table(panel))==["crusader · battle_heal"]
    assert any("종합 점수" in panel.detail.topLevelItem(i).child(j).text(0) for i in range(panel.detail.topLevelItemCount()) for j in range(panel.detail.topLevelItem(i).childCount()))


def test_compare_conditions(panel):
    panel.hero_buttons[0].click()
    panel.case_titles["after"].setChecked(True)
    panel.cases["after"]["torch"].setValue(10)
    run(panel)
    assert table(panel)["crusader · smite"]["치명타"]=="+2%" and "여러 가지" not in panel.summary.text()
    panel.cases["after"]["step"].setValue(1)
    assert "바꾸기 전 결과" in panel.status.text()
    run(panel)
    assert "횃불, 무기 단계" in panel.summary.text() and "바꾸기 전" not in panel.status.text()
    panel.view_box.setCurrentIndex(1)
    run(panel)
    assert "crusader · 1단계" in table(panel)


def test_trinkets_from_an_address(panel):
    assert panel.open_params("analysis.balance",{"type":"trinket","id":"sun"}) and not panel.open_params("analysis.balance",{"type":"buff","id":"x"})
    panel.trinket_buttons[0].click()
    panel._pick(panel.skill_box,"stunning_blow")
    run(panel)
    rows=table(panel)
    assert rows["sun"]["가격"]=="7,500" and rows["curse"]["가격"]=="계산 불가" and rows["세트: pair"]["가격"]=="10,000"
    assert rows["ring"]["따로 볼 것"]=="2" and rows["sun"]["따로 볼 것"]==""
    assert rows["curse"]["최대 HP"]=="-3.3" and rows["moon"]["명중"]=="=" and "이 영웅은 못 낌" in panel.summary.text()


def test_saved_analysis_is_recalculated_and_kept(panel,tmp_path):
    panel.save_profile()
    assert "먼저 분석" in panel.status.text()
    panel.hero_buttons[0].click()
    panel.cases["before"]["torch"].setValue(10)
    run(panel)
    panel.save_button.click()
    assert "이름" in panel.status.text()
    panel.name_edit.setText("첫 분석")
    panel.save_button.click()
    panel.save_button.click()
    assert [p["revision"] for p in panel.profiles]==[2,1] and len(list((tmp_path/"app").rglob("*.json")))==2
    panel.cases["before"]["torch"].setValue(90)
    panel.hero_buttons[1].click()
    panel.open_button.click()
    settle()
    assert panel.cases["before"]["torch"].value()==10 and "저장한 결과와 같아요" in panel.summary.text()
    panel.checked_against=dict(panel.checked_against,rows={})
    panel._render()
    assert "5줄이 달라요" in panel.summary.text()
    panel.checked_against=dict(panel.checked_against,metric_revision=0)
    panel._render()
    assert "지표의 뜻이 바뀌어서" in panel.summary.text()
    panel.profiles=(dict(panel.profiles[0],filters=dict(panel.profiles[0]["filters"],heroes=["gone"])),)
    panel._fill_profiles()
    panel.profile_box.setCurrentIndex(1)
    panel.open_button.click()
    assert "저장한 결과는 바뀌지 않았어요" in panel.status.text()
    panel.shell.language="en"
    panel.translate()
    assert panel.run_button.text()=="Analyse"


def test_every_value_has_words_in_both_languages():
    for language in ("ko","en"):
        table=strings(language)
        wanted=[*("area."+a.value.casefold() for a in Area),*("unit."+u.value.casefold() for u in Unit),*("factor."+k for k in CASE_KEYS),
            *("reason."+r for r in ("missing","level","class","set","definition")),
            *("error."+e for e in ("scope","query","changed","empty","target_missing","source_missing","hero_missing","skill_missing","level_missing"))]
        assert not [k for k in wanted if "alpha.analysis_balance."+k not in table]
        assert not [m.key for group in METRICS.values() for m in group if "alpha.analysis_balance.metric."+m.key not in table and "alpha.analysis_combat.stat."+m.key not in table]


def test_real_window_menu_address_and_worker(tmp_path):
    """The shipped registration, through the real window and worker session."""
    import time
    from dd_viewer.bootstrap import APP_ROUTES,create_diagnostics,create_preferences,create_read_session,module_routes
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    from dd_viewer.modules import modules
    from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
    from dd_viewer.shared.models.identity import SourceType
    fill(tmp_path/"game")

    def factory():
        session=create_read_session(app_root=tmp_path/"app")
        run=lambda c:session.execute(c,lambda:False)
        token=run(ReadCommand(R.PREVIEW,path=str(tmp_path/"game"),source_type=SourceType.LOCAL_MOD)).data.token
        ref=run(ReadCommand(R.REGISTER,token=token,confirmed=True)).data.refresh_ref
        run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True))
        return session

    nav=RouteRegistry(enabled_routes=(*APP_ROUTES,*module_routes()),extensions=modules())
    assert [r for m in modules() for r in m.route_ids if r.startswith("analysis.")][3]=="analysis.balance"
    favorites,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(factory,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=favorites,settings_service=settings)

    def wait(done):
        end=time.monotonic()+20
        while not done() and time.monotonic()<end:
            app.processEvents();time.sleep(0.01)
        assert done()
    try:
        assert window.open_address("dd1://analysis.balance?type=hero_class&id=crusader").supported
        panel=window.module_panels["analysis_balance"]
        wait(lambda:panel.roster is not None and not bridge.busy)
        assert panel._checked(panel.hero_list)==("crusader",) and panel.report is None
        panel.run()
        wait(lambda:panel.report is not None and not bridge.busy)
        assert not panel.isHidden() and len(panel.report.rows)==5
        assert window.route_label(nav.route("analysis.balance"))=="밸런스 분석"
    finally:
        wait(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()
