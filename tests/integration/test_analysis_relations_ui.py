"""Relation explorer screen over the real service, with a synchronous stand-in for the worker."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import re
from types import SimpleNamespace
from uuid import uuid4
from PySide6.QtCore import QObject,Signal,QTimer
from PySide6.QtWidgets import QApplication
from dd_viewer.backend.services.analysis.relation_explorer import RelationExplorerService
from dd_viewer.frontend.app.analysis_relations_panel import AnalysisRelationsPanel
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.modules import strings
from dd_viewer.shared.models.analysis_relations import LinkStatus,RelationKind,RowMark
from tests.unit.test_relation_explorer import build

app=QApplication.instance() or QApplication([])


class Bridge(QObject):
    completed=Signal(object,object)

    def __init__(self,service,allowed):
        super().__init__()
        self.service,self.allowed,self.accepting,self.queries=service,allowed,True,[]

    def submit(self,command):
        query=command.query
        self.queries.append(query)
        task=SimpleNamespace(operation_id=uuid4())
        result=self.service.read(query,allowed_sources=self.allowed)
        QTimer.singleShot(0,lambda:self.completed.emit(SimpleNamespace(task=task),result))
        return task


def make(tmp_path,language="ko",**options):
    store,allowed=build(tmp_path,**options)
    opened=[]
    shell=SimpleNamespace(language=language,applied_settings=None,read_panel=None,open_address=opened.append)
    shell.ui=lambda key:ui_text(shell.language,key)
    panel=AnalysisRelationsPanel(shell,Bridge(RelationExplorerService(store),allowed))
    panel.show_route("analysis.relations")
    settle()
    return panel,opened


def settle():
    for _ in range(5):
        app.processEvents()


def texts(item):
    return [item.child(i).text(0) for i in range(item.childCount())]


def test_find_explore_recenter_back_and_open(tmp_path):
    panel,opened=make(tmp_path)
    panel.query.setText("crusader")
    panel.search_button.click()
    settle()
    assert panel.list.count()==1
    panel.list.itemClicked.emit(panel.list.item(0))
    settle()
    out=panel.tree.topLevelItem(0)
    assert texts(out)==["smite · 전투 스킬"] and "Stun 1 · 효과" in texts(out.child(0))[0]
    assert "단계 제한" in panel.summary.text()
    panel.tree.setCurrentItem(out.child(0).child(0))
    panel.recenter_button.click()
    settle()
    assert panel.heading.text().startswith("Stun 1") and panel.back_button.isEnabled()
    monster=next(i for i in range(panel.tree.topLevelItem(1).childCount()) if "skeleton_defender_A" in panel.tree.topLevelItem(1).child(i).text(0))
    panel.tree.setCurrentItem(panel.tree.topLevelItem(1).child(monster))
    panel.open_button.click()
    assert opened and opened[0].startswith("dd1://monster.list?id=skeleton_defender_A&source=")
    panel.back_button.click()
    settle()
    assert panel.heading.text().startswith("crusader") and not panel.back_button.isEnabled()


def test_filters_problems_and_language_switch(tmp_path):
    panel,_=make(tmp_path)
    assert panel.open_params("analysis.relations",(("type","hero_class"),("id","crusader")))
    settle()
    panel.status_box.setCurrentIndex(panel.status_box.findData("MISSING"))
    settle()
    assert panel.bridge.queries[-1].filters["statuses"]==("MISSING",) and "숨긴 관계" in panel.summary.text()
    panel.problem_button.click()
    settle()
    assert any("nowhere" in panel.list.item(i).text() for i in range(panel.list.count())) and "오류가 나는지는 확인하지 않았어요" in panel.status.text()
    panel.shell.language="english"
    panel.translate()
    assert "Circular references" in panel.status.text() and panel.explore_button.text()=="Relations"
    assert not panel.open_params("analysis.relations",(("bogus","1"),))


def test_busy_worker_sends_only_the_newest_request(tmp_path):
    panel,_=make(tmp_path)
    panel.bridge.accepting=False
    sent=len(panel.bridge.queries)
    panel.explore("buff","sharp")
    panel.explore("effect","ping")
    assert len(panel.bridge.queries)==sent
    panel.bridge.accepting=True
    panel.bridge.completed.emit(SimpleNamespace(task=SimpleNamespace(operation_id=uuid4())),None)
    settle()
    assert len(panel.bridge.queries)==sent+1 and panel.heading.text().startswith("ping")


def test_text_file_is_complete():
    data={lang:{k:v for k,v in strings(lang).items() if k.startswith("alpha.analysis.")} for lang in ("ko","en")}
    assert data["en"] and data["ko"].keys()==data["en"].keys()
    from dd_viewer.shared.contracts.read_session import SOURCE_TYPES
    assert all("alpha.analysis.source."+t.value in data["en"] for t in SOURCE_TYPES)
    fields=lambda v:sorted(re.findall(r"\{(\w+)\}",v))
    assert all(fields(data["ko"][k])==fields(v) for k,v in data["en"].items())
    for prefix,values in (("kind",RelationKind),("status",LinkStatus),("mark",[m for m in RowMark if m is not RowMark.NONE])):
        assert all(f"alpha.analysis.{prefix}.{v.value.casefold()}" in data["en"] for v in values)
    from dd_viewer.backend.index.store import ENTITY_TYPES
    assert all("alpha.analysis.type."+t in data["en"] for t in ENTITY_TYPES)


def test_real_window_menu_address_and_worker(tmp_path):
    """The shipped registration: sidebar group, address, worker session and link to another screen."""
    import time
    from dd_viewer.bootstrap import APP_ROUTES,create_diagnostics,create_preferences,create_read_session,module_routes
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    from dd_viewer.modules import modules
    from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
    from dd_viewer.shared.models.identity import SourceType
    from tests.unit.test_relation_explorer import game
    game(tmp_path/"game")

    def factory():
        session=create_read_session(app_root=tmp_path/"app")
        run=lambda c:session.execute(c,lambda:False)
        token=run(ReadCommand(R.PREVIEW,path=str(tmp_path/"game"),source_type=SourceType.LOCAL_MOD)).data.token
        ref=run(ReadCommand(R.REGISTER,token=token,confirmed=True)).data.refresh_ref
        run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True))
        return session

    nav=RouteRegistry(enabled_routes=(*APP_ROUTES,*module_routes()),extensions=modules())
    groups=[g.group_id for g in nav.groups()]
    assert groups.index("analysis")==groups.index("codex")+1
    favorites,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(factory,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=favorites,settings_service=settings)

    def wait(done):
        end=time.monotonic()+20
        while not done() and time.monotonic()<end:
            app.processEvents();time.sleep(0.01)
        assert done()
    try:
        assert window.route_label(nav.route("analysis"))=="분석 및 연구"
        assert window.open_address("dd1://analysis.relations?type=effect&id=Stun%201").supported
        panel=window.module_panels["analysis"]
        wait(lambda:panel.tree_data is not None)
        assert not panel.isHidden() and panel.heading.text().startswith("Stun 1") and "기본 게임이" in panel.summary.text()
        panel.open_button.click()
        assert window.state.active_route=="codex.effect" and panel.isHidden()
    finally:
        wait(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()
