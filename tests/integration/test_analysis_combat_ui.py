"""Combat simulation screen over the real service, with a synchronous stand-in for the worker."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import re
from pathlib import Path
from types import SimpleNamespace
from dd_viewer.backend.services.analysis import combat_simulation
from dd_viewer.backend.services.analysis.combat_simulation import CombatSimulationService
from dd_viewer.frontend.app.analysis_combat_panel import AnalysisCombatPanel
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.modules import strings
from dd_viewer.shared.models.analysis_combat import RESISTS,STATS,ActionStatus,NoteKind,TargetKind
from tests.integration.test_analysis_relations_ui import Bridge,app,settle
from tests.unit.test_combat_simulation import build,fixture


def make(tmp_path):
    store,allowed=build(tmp_path)
    shell=SimpleNamespace(language="ko",applied_settings=None,read_panel=None)
    shell.ui=lambda key:ui_text(shell.language,key)
    panel=AnalysisCombatPanel(shell,Bridge(CombatSimulationService(store),allowed))
    panel.show_route("analysis.combat")
    settle()
    return panel


def add(panel,side,name):
    box=panel.party_boxes[side]
    box.setCurrentIndex(next(i for i in range(box.count()) if name in box.itemText(i)))
    panel.add_buttons[side].click()
    settle()


def rows(panel):
    top=[panel.tree.topLevelItem(i) for i in range(panel.tree.topLevelItemCount())]
    return {t.text(0):{t.child(i).text(0):t.child(i).text(1) for i in range(t.childCount())} for t in top}


def test_build_a_party_and_attack(tmp_path):
    panel=make(tmp_path)
    assert "추가하고" in panel.summary.text() and not panel.roll_button.isEnabled()
    add(panel,"heroes","crusader")
    dummy=next(v for k,v in rows(panel).items() if k.startswith("대상:"))
    assert (dummy["명중"],dummy["피해"],dummy["남는 HP"])==("85%","6 ~ 12","88 ~ 94")
    assert "실제 게임 시험: 하지 않음" in panel.summary.text()
    add(panel,"monsters","bones_A")                         # replaces the starting dummy
    assert panel.party_lists["monsters"].count()==1
    assert next(v for k,v in rows(panel).items() if k.startswith("대상:"))["명중"]=="75%"
    panel.party_lists["heroes"].setCurrentRow(0)
    panel.unit_inputs["weapon"].setValue(1)
    settle()
    assert panel.parties["heroes"][0]["weapon"]==1 and panel.action.units[0].stats[6].base==7
    panel.kind_box.setCurrentIndex(panel.kind_box.findData("buff"))
    panel.item_box.setCurrentIndex(panel.item_box.findData("acc10"))
    panel.item_add.click()
    settle()
    assert next(v for k,v in rows(panel).items() if k.startswith("대상:"))["명중"]=="85%"
    panel.item_list.setCurrentRow(0)
    panel.item_remove.click()
    settle()
    assert panel.parties["heroes"][0]["items"]==() and panel.action.targets[0].hit.point==.75


def test_order_ranks_and_dice(tmp_path):
    panel=make(tmp_path)
    for _ in range(3):
        add(panel,"heroes","crusader")
    add(panel,"heroes","crusader")
    add(panel,"heroes","crusader")
    assert len(panel.parties["heroes"])==4 and "4열까지" in panel.status.text()
    panel.party_lists["heroes"].setCurrentRow(0)
    panel.backward_button.click()
    panel.backward_button.click()
    settle()
    assert panel.actor==("heroes",2) and panel.action.status is ActionStatus.WRONG_RANK and not panel.roll_button.isEnabled()
    panel.remove_button.click()
    settle()
    assert panel.actor is None and panel.action is None
    panel.actor_box.setCurrentIndex(0)
    settle()
    assert panel.action.status is ActionStatus.READY
    panel.roll_button.click()
    settle()
    first=panel.action.rolls
    panel.roll_button.click()
    settle()
    assert first and panel.action.rolls==first and any(k.startswith("주사위 결과") for k in rows(panel))
    panel.shell.language="en"
    panel.translate()
    assert any(k.startswith("Dice result") for k in rows(panel))


def test_address_adds_the_unit(tmp_path):
    panel=make(tmp_path)
    assert panel.open_params("analysis.combat",{"type":"monster","id":"big_A"})
    settle()
    assert panel.party_lists["monsters"].item(0).text().startswith("1~2열") and panel.actor==("monsters",0)
    assert not panel.open_params("analysis.combat",{"type":"buff","id":"x"})
    panel.open_params("analysis.combat",{"type":"monster","id":"nobody"})
    assert "없어요" in panel.status.text()


def test_every_value_has_words_in_both_languages():
    steps=set(re.findall(r'self\.step\("(\w+)"',Path(combat_simulation.__file__).read_text(encoding="utf-8")))
    assert len(steps)>=9
    for language in ("ko","en"):
        table=strings(language)
        wanted=[*("status."+s.value.casefold() for s in ActionStatus),*("kind."+k.value.casefold() for k in TargetKind),*("note."+n.value.casefold() for n in NoteKind),
            *("stat."+s for s in STATS),*("stat.resist."+r for r in RESISTS),*("step."+s for s in steps),
            *("error."+e for e in ("scope","query","changed","unit_missing","skill_missing","level_missing"))]
        assert not [k for k in wanted if "alpha.analysis_combat."+k not in table]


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
    fixture(tmp_path/"game")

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
        assert window.open_address("dd1://analysis.combat?type=hero_class&id=crusader").supported
        panel=window.module_panels["analysis_combat"]
        wait(lambda:panel.action is not None and not bridge.busy)
        assert not panel.isHidden() and panel.action.targets[0].damage.high==12
        assert window.route_label(nav.route("analysis.combat"))=="전투 시뮬레이션"
    finally:
        wait(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()


def test_menu_order_follows_the_requirement():
    from dd_viewer.modules import modules
    routes=[r for m in modules() for r in m.route_ids if r.startswith("analysis.")]
    assert routes[:3]==["analysis.relations","analysis.systems","analysis.combat"]
