"""Performance screen over the real service and, once, through the real window and worker."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from types import SimpleNamespace
import pytest
from PySide6.QtCore import Qt
from dd_viewer.backend.services.analysis.performance_analysis import PerformanceAnalysisService
from dd_viewer.frontend.app.analysis_performance_panel import COLUMNS,AnalysisPerformancePanel
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.modules import strings
from dd_viewer.shared.models.analysis_performance import Group,MeasureState,Part
from dd_viewer.shared.models.inventory import FileKind
from tests.integration.test_analysis_relations_ui import Bridge,app,settle
from tests.unit.test_balance_analysis import fill
from tests.unit.test_performance_analysis import loaded


@pytest.fixture
def panel(loaded):
    store,sc=loaded
    service=PerformanceAnalysisService(store)
    bridge=Bridge(SimpleNamespace(read=lambda query,allowed_sources:service.read(query,allowed_sources=allowed_sources,scopes=(sc,))),(sc.ref.source_id,))
    shell=SimpleNamespace(language="ko",applied_settings=None,read_panel=None)
    shell.ui=lambda key:ui_text(shell.language,key)
    panel=AnalysisPerformancePanel(shell,bridge)
    panel.show_route("analysis.performance")
    settle()
    yield panel


def rows(panel):
    out={}
    for i in range(panel.table.topLevelItemCount()):
        group=panel.table.topLevelItem(i)
        out[group.text(0)]=[[group.child(j).text(c) for c in range(len(COLUMNS))] for j in range(group.childCount())]
    return out


def test_measure_save_and_compare(panel,tmp_path):
    panel.save_button.click()
    assert "먼저 측정" in panel.status.text() and panel.source_list.count()==1
    panel.run_button.click()
    settle()
    found=rows(panel)
    assert all(r[1]=="같거나 맞음" for r in found["결과가 그대로인지"]) and found["파일 탐색"][0][1].endswith("ms")
    assert ["그래픽 장치 사용","측정할 수 없음"]==next(r for r in found["컴퓨터 자원"] if r[0].startswith("그래픽"))[:2]
    assert "합격이나 불합격 기준은 정하지 않았어요" in panel.summary.text() and "가장 오래 걸린 단계" in panel.summary.text() and "메모리" in panel.summary.text()
    panel.save_button.click()
    assert "이름" in panel.status.text()
    panel.name_edit.setText("처음")
    panel.save_button.click()
    assert "저장했어요" in panel.status.text() and len(list((tmp_path/"app"/"analysis"/"performance").glob("*.json")))==1
    panel.result_box.setCurrentIndex(1)
    assert "같은 조건" in panel.summary.text() and rows(panel)["파일 탐색"][0][2].startswith("+0.0%")
    panel.repeat_box.setValue(1)
    panel.run_button.click()
    settle()
    assert "비교하지 않았어요. 다른 것: 반복 횟수" in panel.summary.text() and rows(panel)["파일 탐색"][0][2]==""
    panel.shell.language="en"
    panel.translate()
    assert panel.run_button.text()=="Measure" and "Repeats" in panel.summary.text()


def test_nothing_picked_and_a_changed_reading_rule(panel):
    panel.source_list.item(0).setCheckState(Qt.CheckState.Unchecked)
    panel.run_button.click()
    assert "하나 이상" in panel.status.text() and panel.report is None
    panel.source_list.item(0).setCheckState(Qt.CheckState.Checked)
    panel.repeat_box.setValue(1)
    panel.run()
    settle()
    panel.name_edit.setText("a")
    panel.save_result()
    panel.results[0]["environment"]["parser"]="0"
    panel.result_box.setCurrentIndex(1)
    assert "읽기 규칙 버전 0 / " in panel.summary.text()


def test_every_value_has_words_in_both_languages():
    names=("total.run","scan.scan","parse.parse","parse.other","index.full","index.rest","index.unchanged","search.exact","search.part","search.filter",
        "cache.parsed_files","cache.relations_first","cache.relations_again","cache.combat_first","cache.combat_again","memory.start","memory.loaded",
        "memory.released","resource.processor","resource.read","resource.graphics","storage.user_data")
    for language in ("ko","en"):
        table=strings(language)
        wanted=[*names,*("group."+g.value for g in Group),*("state."+s.value for s in MeasureState),*("part."+p.value for p in Part),
            *("column."+c for c in COLUMNS),*("env."+k for k in ("os","os_build","machine","processor","cores","memory","python","program","parser","classifier","index","measure","parts","repeats","data")),
            *("check."+c for c in ("published","same_index","same_as_loaded","search_found","filter_found")),*("error."+e for e in ("scope","query","empty","source_missing")),
            *("kind."+k.value for k in FileKind)]
        assert not [k for k in wanted if "alpha.analysis_performance."+k not in table]


def test_real_window_measure_and_stop(tmp_path):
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
    assert [r for m in modules() for r in m.route_ids if r.startswith("analysis.")][4]=="analysis.performance"
    favorites,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(factory,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=favorites,settings_service=settings)

    def wait(done):
        end=time.monotonic()+20
        while not done() and time.monotonic()<end:
            app.processEvents();time.sleep(0.005)
        assert done()
    try:
        assert window.open_address("dd1://analysis.performance").supported
        panel=window.module_panels["analysis_performance"]
        wait(lambda:panel.sources is not None and not bridge.busy)
        panel.run()
        assert panel.stop_button.isEnabled() and not panel.run_button.isEnabled()
        panel.stop()
        wait(lambda:not bridge.busy and not panel.measuring)
        assert panel.report is None and "멈췄어요" in panel.status.text() and panel.run_button.isEnabled()
        panel.run()
        wait(lambda:panel.report is not None and not bridge.busy)
        assert not panel.isHidden() and all(c.matched for c in panel.report.checks)
        assert window.route_label(nav.route("analysis.performance"))=="성능 분석 및 최적화"
    finally:
        wait(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()
