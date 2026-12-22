"""Game system explorer screen over the real service, with a synchronous stand-in for the worker."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from types import SimpleNamespace
from dd_viewer.backend.services.analysis.system_explorer import SystemExplorerService
from dd_viewer.backend.services.analysis.system_table import RULES,SYSTEMS
from dd_viewer.frontend.app.analysis_systems_panel import AnalysisSystemsPanel
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.modules import strings
from dd_viewer.shared.models.address import parse_address
from dd_viewer.shared.models.analysis_systems import (STATE_FIELDS,CheckState,InteractionKind,PartRole,Reason,SystemGroup,Verdict)
from tests.integration.test_analysis_relations_ui import Bridge,app,settle
from tests.unit.test_system_explorer import build


def make(tmp_path,language="ko"):
    store,allowed=build(tmp_path)
    opened=[]
    shell=SimpleNamespace(language=language,applied_settings=None,read_panel=None,open_address=opened.append)
    shell.ui=lambda key:ui_text(shell.language,key)
    panel=AnalysisSystemsPanel(shell,Bridge(SystemExplorerService(store),allowed))
    panel.show_route("analysis.systems")
    settle()
    return panel,opened


def pick(panel,text):
    item=next(panel.list.item(i) for i in range(panel.list.count()) if panel.list.item(i).text().startswith(text))
    panel.list.itemClicked.emit(item)
    settle()


def rows(panel):
    """{section title: [(item, value), ...]}"""
    top=[panel.tree.topLevelItem(i) for i in range(panel.tree.topLevelItemCount())]
    return {t.text(0):[(t.child(i).text(0),t.child(i).text(1)) for i in range(t.childCount())] for t in top}


def select(panel,section,item):
    top=next(panel.tree.topLevelItem(i) for i in range(panel.tree.topLevelItemCount()) if panel.tree.topLevelItem(i).text(0).startswith(section))
    panel.tree.setCurrentItem(next(top.child(i) for i in range(top.childCount()) if top.child(i).text(0).startswith(item)))


def test_system_to_definition_and_back(tmp_path):
    panel,opened=make(tmp_path)
    assert panel.list.count()==len(SYSTEMS) and "정의 11개" in panel.status.text() and panel.state_area.isHidden()
    assert [b.text() for b in panel.mode_buttons.values()]==["시스템","미분류","계산 규칙"]
    assert panel.list.item(panel.list.count()-1).text().endswith("효과 0 · 버프 0")
    panel.query.setText("torch_dec")
    assert panel.list.count()==1
    pick(panel,"횃불")
    assert ("능력치 보정","이 시스템의 상태가 상대의 조건 · 1개") in rows(panel)["다른 시스템과의 연결 (원인이라는 뜻은 아니에요)"]
    select(panel,"이 시스템을 쓰는","Dark Pact")
    panel.detail_button.click()
    settle()
    assert panel.heading.text().startswith("Dark Pact") and not panel.state_area.isHidden()
    assert ("stress","10") in rows(panel)["행동"] and "실제 게임 시험: 하지 않음" in panel.summary.text()
    panel.relation_button.click()
    panel.open_button.click()
    assert [parse_address(a).route_id for a in opened]==["analysis.relations","codex.effect"]
    panel.back_button.click()
    settle()
    assert panel.heading.text().startswith("횃불") and not panel.back_button.isEnabled()


def test_virtual_state_changes_the_verdict(tmp_path):
    panel,_=make(tmp_path)
    assert panel.open_params("analysis.systems",{"type":"buff","id":"dark_acc"})
    settle()
    assert "조건 판정: 판정 불가" in panel.summary.text() and panel.state()=={}
    panel.state_inputs["torch"].setValue(10)
    settle()
    assert "조건 판정: 만족" in panel.summary.text()
    panel.state_inputs["torch"].setValue(26)
    settle()
    assert "조건 판정: 판정 불가" in panel.summary.text() and "경계값" in panel.tree.topLevelItem(0).child(0).text(2)
    panel.state_inputs["torch"].setValue(0)
    settle()
    assert panel.state()=={"torch":0} and "조건 판정: 만족" in panel.summary.text()
    assert not panel.open_params("analysis.systems",{"other":"x"})


def test_unclassified_rules_and_language(tmp_path):
    panel,_=make(tmp_path)
    panel.mode_buttons["unclassified"].click()
    assert panel.list.count()==3
    pick(panel,"new_magic")
    assert rows(panel)["미분류 항목"]==[("new_magic","3")]
    panel.mode_buttons["rules"].click()
    settle()
    assert panel.list.count()==len(RULES)
    pick(panel,"횃불 구간")
    assert ("실제 게임 시험","하지 않음") in rows(panel)["규칙"]
    panel.back_button.click()
    settle()
    assert panel.heading.text().startswith("Odd")
    panel.shell.language="en"
    panel.translate()
    assert "Unclassified keys" in rows(panel)


def test_every_value_has_words_in_both_languages():
    for language in ("ko","en"):
        table=strings(language)
        wanted=[*("system."+s for s in SYSTEMS),*("group."+g.value.casefold() for g in SystemGroup),*("section.role."+r.value.casefold() for r in PartRole),
            *("verdict."+v.value.casefold() for v in Verdict),*("reason."+r.value.casefold() for r in Reason),*("check."+c.value.casefold() for c in CheckState),
            *("rule."+r.rule_id.casefold()+(".open" if o else "") for r in RULES for o in {False,r.has_open}),*("state."+n for n,_ in STATE_FIELDS),
            *("state.value."+v for _,r in STATE_FIELDS for v in r if isinstance(v,str)),"interaction.together",
            *(f"interaction.{k.value.casefold()}.{d}" for k in InteractionKind if k is not InteractionKind.TOGETHER for d in ("in","out"))]
        assert not [k for k in wanted if "alpha.analysis_systems."+k not in table]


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
    from tests.unit.test_catalog import put
    from tests.unit.test_system_explorer import BUFFS,EFFECTS,HERO
    put(tmp_path/"game","heroes/crusader/crusader.info.darkest",HERO)
    put(tmp_path/"game","effects/base.effects.darkest",EFFECTS)
    put(tmp_path/"game","shared/buffs/base.buffs.json",BUFFS)

    def factory():
        session=create_read_session(app_root=tmp_path/"app")
        run=lambda c:session.execute(c,lambda:False)
        token=run(ReadCommand(R.PREVIEW,path=str(tmp_path/"game"),source_type=SourceType.LOCAL_MOD)).data.token
        ref=run(ReadCommand(R.REGISTER,token=token,confirmed=True)).data.refresh_ref
        run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True))
        return session

    nav=RouteRegistry(enabled_routes=(*APP_ROUTES,*module_routes()),extensions=modules())
    favorites,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(factory,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=favorites,settings_service=settings)

    def wait(done):
        end=time.monotonic()+20
        while not done() and time.monotonic()<end:
            app.processEvents();time.sleep(0.01)
        assert done()
    try:
        assert window.open_address("dd1://analysis.systems?system=torch").supported
        panel=window.module_panels["analysis_systems"]
        wait(lambda:panel.shown is not None and not bridge.busy)
        assert not panel.isHidden() and panel.heading.text().startswith("횃불") and panel.list.count()==len(SYSTEMS)
        select(panel,"이 시스템을 쓰는","Dark Pact")
        panel.relation_button.click()
        assert window.state.active_route=="analysis.relations" and panel.isHidden()
        wait(lambda:window.module_panels["analysis"].tree_data is not None)
    finally:
        wait(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()
