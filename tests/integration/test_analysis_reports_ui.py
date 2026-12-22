"""Reports screen over the real service and, once, through the real window and worker."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import re
from types import SimpleNamespace
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication,QTreeWidget
from dd_viewer.backend.services.analysis.reports import ReportService
from dd_viewer.frontend.app.analysis_reports_panel import SHARED,AnalysisReportsPanel
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.modules import strings
from dd_viewer.shared.models.analysis_reports import PLANNED,ReportKind
from tests.integration.test_analysis_relations_ui import Bridge,app,settle
from tests.unit.test_reports import load


@pytest.fixture
def panel(tmp_path):
    store,scopes=load(tmp_path)
    service=ReportService(store)
    read=lambda query,allowed_sources:service.read(query,allowed_sources=allowed_sources,scopes=scopes)
    opened=[]
    shell=SimpleNamespace(language="ko",applied_settings=None,read_panel=None,open_address=opened.append)
    shell.ui=lambda key:ui_text(shell.language,key)
    panel=AnalysisReportsPanel(shell,Bridge(SimpleNamespace(read=read),tuple(s.ref.source_id for s in scopes)))
    panel.opened=opened
    panel.show_route("analysis.reports")
    settle()
    return panel


def make(panel,kind):
    panel.kind_box.setCurrentIndex(list(ReportKind).index(kind))
    panel.make_button.click()
    settle()


def test_every_report_has_words_for_everything_it_shows(panel):
    for language in ("ko","en"):
        panel.shell.language=language
        panel.translate()
        for kind in ReportKind:
            make(panel,kind)
            assert panel.report.kind is kind and panel.tabs.count()==len(panel.report.sections)
            text=panel.as_text()
            assert not re.search(r"\b(alpha|section|column|note|report|state|read|type|status|kind|kind_of)\.[a-z_]+\b",text.replace(".darkest","").replace(".json","")),text


def test_open_sort_copy_and_choices(panel):
    assert "공략" in panel.planned.text() and not panel.copy_button.isEnabled() and panel.base_box.isHidden()
    make(panel,ReportKind.COMPARE)
    assert not panel.base_box.isHidden() and "어느 쪽이 적용되는지는 정하지 않아요" in panel.summary.text()
    first=panel.tabs.widget(0).findChild(QTreeWidget)
    assert [first.topLevelItem(i).text(0) for i in range(first.topLevelItemCount())]==[panel.cell(r.cells[0]) for r in panel.report.sections[0].rows]
    panel.tabs.setCurrentIndex(1)
    tree=panel.tabs.currentWidget().findChild(QTreeWidget)
    assert not panel.open_button.isEnabled()
    tree.setCurrentItem(next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount()) if tree.topLevelItem(i).text(1)=="Other value"))
    panel.open_button.click()
    assert panel.opened and "Other" in panel.opened[0]
    panel.tabs.setCurrentIndex(0)
    tree=panel.tabs.currentWidget().findChild(QTreeWidget)
    tree.sortByColumn(4,Qt.SortOrder.DescendingOrder)
    numbers=[int(tree.topLevelItem(i).text(4)) for i in range(tree.topLevelItemCount())]
    assert numbers==sorted(numbers,reverse=True)
    panel.copy_button.click()
    assert "| 효과 | 1 | 1 | 1 | 1 |" in QApplication.clipboard().text() and "복사했어요" in panel.status.text()
    panel.other_box.setCurrentIndex(panel.base_box.currentIndex())
    panel.make_button.click()
    assert "서로 다른 두 출처" in panel.status.text()


def test_all_words_exist():
    for language in ("ko","en"):
        table=strings(language)
        wanted=[*("report."+k.value for k in ReportKind),*("note."+k.value for k in ReportKind),*("planned."+p for p in PLANNED),
            *("state."+s for s in ("ready","old","none")),*("read."+s for s in ("partial","error","unsupported","stale")),
            *("error."+e for e in ("scope","query","source_missing","two_sources"))]
        assert not [k for k in wanted if "alpha.analysis_reports."+k not in table]
        assert all(any(k.startswith(p) for k in table) for p in SHARED.values())


def test_real_window_and_worker(tmp_path):
    import time
    from dd_viewer.bootstrap import APP_ROUTES,create_diagnostics,create_preferences,create_read_session,module_routes
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    from dd_viewer.modules import modules
    from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
    from dd_viewer.shared.models.identity import SourceType
    load(tmp_path)

    def factory():
        session=create_read_session(app_root=tmp_path/"app")
        run=lambda c:session.execute(c,lambda:False)
        for name,kind in (("base",SourceType.BASE_GAME),("mod",SourceType.LOCAL_MOD)):
            token=run(ReadCommand(R.PREVIEW,path=str(tmp_path/name),source_type=kind)).data.token
            ref=run(ReadCommand(R.REGISTER,token=token,confirmed=True)).data.refresh_ref
            run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True))
        return session

    nav=RouteRegistry(enabled_routes=(*APP_ROUTES,*module_routes()),extensions=modules())
    assert [r for m in modules() for r in m.route_ids if r.startswith("analysis.")]==["analysis."+n for n in ("relations","systems","combat","balance","performance","reports")]
    favorites,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(factory,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=favorites,settings_service=settings)

    def wait(done):
        end=time.monotonic()+20
        while not done() and time.monotonic()<end:
            app.processEvents();time.sleep(0.005)
        assert done()
    try:
        assert window.open_address("dd1://analysis.reports").supported
        panel=window.module_panels["analysis_reports"]
        wait(lambda:panel.sources is not None and not bridge.busy)
        panel.kind_box.setCurrentIndex(1)
        panel.make()
        wait(lambda:panel.report is not None and not bridge.busy)
        assert not panel.isHidden() and panel.report.kind is ReportKind.COMPARE and len(panel.report.sources)==2
        assert window.route_label(nav.route("analysis.reports"))=="리포트"
    finally:
        wait(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()
