"""System & Overhaul Creation in the real window: plan, make a system, combine, go on to Export."""
import json
from time import monotonic, sleep

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QLabel

from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import APP_ROUTES, create_preferences, create_read_session, module_routes
from dd_viewer.frontend.app import creation_panel
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.components import dialogs
from dd_viewer.modules import AppContext, app_context, modules, set_app_context
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation as R
from dd_viewer.shared.models.creation import PIECE_TYPES, RECIPES, VIEWS, creation_address, piece_address
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_catalog_ui import settle
from tests.integration.test_mod_manager_ui import Bridge, app
from tests.unit.test_mod_builder import put, snapshot
from tests.unit.test_mod_manager import BASE, QUIRKS, j

TOUGH = {"id": "tough", "is_positive": True, "is_disease": False, "classification": "physical", "buffs": [], "incompatible_quirks": [], "random_chance": 1}

RIPOSTE = b'effect: .name "Riposte 1" .target "performer" .chance 100% .riposte 1 .duration 2 .on_hit true .on_miss true'


def until(test):
    end = monotonic() + 10
    while not test() and monotonic() < end:
        app.processEvents()
        sleep(.005)
    assert test()


@pytest.fixture
def window(tmp_path, monkeypatch, capfd):
    game = put(tmp_path / "game", {**BASE, QUIRKS: j({"quirks": [TOUGH]}), "effects/x.effects.darkest": RIPOSTE, "Darkest.exe": b"MZ"})
    mods = tmp_path / "262060"
    put(mods / "1", {QUIRKS: j({"quirks": [{"id": "one"}]})}, "One")
    old = app_context()
    set_app_context(AppContext(tmp_path / "app"))
    session = create_read_session(app_root=tmp_path / "app")
    run = lambda **k: session.execute(ReadCommand(**k), lambda: False)
    token = run(operation=R.PREVIEW, path=str(game), source_type=SourceType.BASE_GAME).data.token
    ref = run(operation=R.REGISTER, token=token, confirmed=True).data.refresh_ref
    run(operation=R.REFRESH, source_id=ref.source_id, source_revision=ref.source_revision, confirmed=True)
    run(operation=R.MOD_FOLDER, path=str(mods), confirmed=True)
    navigation = RouteRegistry(enabled_routes=(*APP_ROUTES, *module_routes()), extensions=modules())
    favorites, settings = create_preferences(navigation, ui_language="koreana")
    shell = AppShell(navigation, "test", Bridge(session), favorites=favorites, settings_service=settings)
    shell.asked, shell.answer = [], True
    for module in (dialogs, creation_panel):
        monkeypatch.setattr(module, "confirm", lambda *a: shell.asked.append(a[-1]) or shell.answer)
    shell.read_panel.submit(ReadCommand(R.LIST))
    settle()
    shell.folders = (game, mods)
    assert shell.open_address(creation_address()).supported
    settle()
    yield shell
    settle()                            # reads still queued run before the session goes
    shell.answer = True
    shell.close()
    session.close()
    set_app_context(old)
    assert "Traceback" not in capfd.readouterr().err     # Qt slots print errors instead of raising


def pick(box, value):
    box.setCurrentIndex(next(i for i in range(box.count()) if box.itemData(i) == value))
    box.activated.emit(box.currentIndex())


def type_in(field, text):
    field.setText(text)
    field.textEdited.emit(text)


def add(view, kind, name):
    pick(view.new_type, kind)
    view.add_button.click()
    type_in(view.name, name)


def test_plan_a_story_save_and_reopen(window):
    panel = window.module_panels["modbuild"].pages["system"]
    view = panel.plan_view
    assert panel.known and "tough" in panel.known["quirk"] and "맞춰" in panel.data_status.text()
    type_in(view.title, "안개 섬")
    pick(view.kind, "story")
    add(view, "scene", "도착")
    add(view, "scene", "전투")
    add(view, "quirk", "굳셈")
    type_in(view.data_id, "tough")
    pick(view.link_from, view.plan["pieces"][0]["key"])
    pick(view.link_to, view.plan["pieces"][1]["key"])
    view.condition.setText("배를 탐")
    view.add_link_button.click()
    view.condition.setText("배를 탐")
    view.add_link_button.click()
    assert view.links.rowCount() == 1 and "이미 있는" in view.status.text()
    view.check()
    text = view.report.toPlainText()
    assert "이미 있는 ID" in text and "굳셈" in text and "여기서 끝납니다 · 전투" in text and "게임에서 실행해 확인한 것은 없습니다" in text
    assert window.open_address(creation_address()).supported
    settle()
    assert view.checked is not None                                 # coming back with the same data keeps it
    pick(view.intent, "modify")
    assert view.checked is None                                     # an edit drops the old check
    view.review_button.click()
    assert view.pieces.item(2, 6).text() == "검토함"
    view.note.setPlainText("바뀜")
    assert view.pieces.item(2, 6).text() == "다시 검토"
    view.save_button.click()
    assert not view.dirty and "1번" in view.status.text()
    type_in(view.title, "안개 섬 2")
    view.save_button.click()
    window.answer = False
    type_in(view.title, "안개 섬 3")
    view.new()
    assert view.plan["title"] == "안개 섬 3" and window.asked      # No keeps the edits
    window.close()
    assert view.plan["title"] == "안개 섬 3" and len(window.asked) == 2
    window.answer = True
    pick(view.revision, 1)
    assert view.title.text() == "안개 섬" and view.dirty and view.plan["revision"] == 2
    view.save_button.click()
    assert view.service.revisions(view.plan["id"]) == [3, 2, 1]
    plan_id = view.plan["id"]
    view.new()
    assert view.pieces.rowCount() == 0 and not view.editor.isVisibleTo(view)
    assert window.open_address(creation_address("plan", plan_id)).supported and view.pieces.rowCount() == 3
    view.copy_text()
    assert "도착 → 다음 → 전투 (배를 탐)" in QGuiApplication.clipboard().text()
    view.pieces.selectRow(0)
    view.remove_button.click()
    assert view.pieces.rowCount() == 2 and view.links.rowCount() == 0


def test_make_a_system_and_combine(window):
    panel, before = window.module_panels["modbuild"].pages["system"], [snapshot(f) for f in window.folders]
    system, view = panel.system_view, panel.plan_view
    assert window.open_address("dd1://tools.creation?recipe=progression").supported and panel.tabs.currentIndex() == 1
    type_in(system.mod_id, "fog")
    type_in(system.mod_title, "안개병")
    system.preview_button.click()
    assert system.save_button.isEnabled()
    pick(system.rows.cellWidget(0, 3), "crit")
    assert not system.save_button.isEnabled() and system.built is None
    type_in(system.rows.cellWidget(0, 0), "안개 기침")
    system.add_row_button.click()
    assert system.rows.rowCount() == 4
    system.remove_row_button.click()
    type_in(system.fields["infect_chance"], "0")
    system.preview_button.click()
    assert "고쳐야" in system.status.text() and not system.save_button.isEnabled()
    type_in(system.fields["infect_chance"], "20")
    system.preview_button.click()
    assert "fog_stage1" in system.report.toPlainText() and "안개 기침" in system.report.toPlainText()
    system.save_button.click()
    system.attach_button.click()
    assert view.pieces.rowCount() == 4 and not system.attach_button.isEnabled() and "저장본" in view.pieces.item(0, 7).text()
    add(view, "quirk", "하나")
    pick(view.output, view.outputs[-1][1])
    type_in(view.title, "안개 오버홀")
    assert "허락" in panel.findChild(QLabel, "creationRightsNote").text()
    view.preview_button.click()
    until(lambda: panel.job is None)
    assert view.save_mod_button.isEnabled(), view.combined.toPlainText()
    view.save_mod_button.click()
    until(lambda: panel.job is None)
    assert view.saved_id and "저장본을 만들었습니다" in view.combined.toPlainText()
    project = next(p for p in app_context().workspace_saves().list() if str(p.workspace_id) == view.saved_id)
    quirks = [q["id"] for f in project.files if f.path.endswith("quirk_library.json") for q in json.loads(f.content)["quirks"]]
    assert {"fog_stage1", "fog_stage2", "fog_stage3", "one"} <= set(quirks)
    assert [snapshot(f) for f in window.folders] == before
    view.resources_button.click()
    settle()
    assert window.state.active_route == "tools.resource_manager"
    assert window.open_address("dd1://tools.creation").supported
    view.export_button.click()
    settle()
    assert window.state.active_route == "data.export"


def test_recipes_screens_and_language(window):
    panel = window.module_panels["modbuild"].pages["system"]
    for recipe in RECIPES:
        panel.system_view.open_recipe(recipe.recipe_id)
        assert panel.system_view.rows.rowCount() == len(recipe.start_rows)
        type_in(panel.system_view.mod_id, "m")
        panel.system_view.preview_button.click()
        assert "모드 ID는" in panel.system_view.report.toPlainText()
    for kind in PIECE_TYPES:
        for data_id, intent in (("", "new"), ("x", "modify")):
            address = piece_address({"type": kind.type_id, "data_id": data_id, "intent": intent})
            assert (address is None) == (kind.route is None)
            if address:
                assert window.open_address(address).supported, address
                settle()
    assert not window.open_address("dd1://tools.creation?other=1").supported
    panel.system_view.recipe.setCurrentIndex(0)
    window.ui_words = window.ui
    english = json.loads((creation_panel.Path(creation_panel.__file__).parents[2] / "modules/creation.json").read_text(encoding="utf-8"))["en"]
    window.ui = lambda key: english.get(key) or window.ui_words(key)
    panel.translate()
    assert panel.tabs.tabText(0) == "Creation plan" and panel.plan_view.save_button.text() == "Save plan"
    assert panel.system_view.recipe.itemText(0) == english["alpha.creation.recipe.progression"]


def test_story_is_drawn_and_clickable(window):
    view = window.module_panels["modbuild"].pages["system"].plan_view
    assert view.flow_area.isHidden()
    for name in ("도착", "전투", "끝"):
        add(view, "scene", name)
    keys = [p["key"] for p in view.plan["pieces"]]
    for a, kind, b in ((0, "next", 1), (1, "success", 2), (1, "fail", 0)):
        pick(view.link_from, keys[a])
        pick(view.link_kind, kind)
        pick(view.link_to, keys[b])
        view.add_link_button.click()
    assert not view.flow_area.isHidden() and list(view.flow.layout_["nodes"]) == keys and not view.flow.grab().isNull()
    QTest.mouseClick(view.flow, Qt.MouseButton.LeftButton, pos=view.flow.box(*view.flow.layout_["nodes"][keys[1]]).center().toPoint())
    assert view.picked()["key"] == keys[1] == view.flow.current
    type_in(view.target, "없는 DLC")
    view.check()
    assert "없는 DLC" in view.report.toPlainText()


def test_draw_a_map(window):
    view = window.module_panels["modbuild"].pages["system"].system_view
    view.open_recipe("map")
    assert not view.map_area.isHidden() and view.rows.rowCount() == 4
    click = lambda point: QTest.mouseClick(view.map, Qt.MouseButton.LeftButton, pos=point.toPoint())
    click(view.map._middle(3, 2))
    rows = view.state()["rows"]
    assert (rows[4]["x"], rows[4]["y"]) == (3, 2) and view.rows.currentRow() == 4
    between = (view.map._middle(2, 2) + view.map._middle(3, 2)) / 2
    click(between)
    click(between)
    assert rows[3]["right"] == "battle" and view.rows.currentRow() == 3
    click(view.map._middle(1, 1))
    assert view.rows.currentRow() == 0 and len(rows) == 5
    type_in(view.rows.cellWidget(4, 0), "x")            # a place that is not a number is only left out of the picture
    assert not view.map.grab().isNull() and view.map.target(between)[0] == "room"
    view.open_recipe("events")
    assert view.map_area.isHidden()


def test_hero_skills_follow_the_hero(window):
    view = window.module_panels["modbuild"].pages["system"].system_view
    view.panel.samples = {"hero": {"a": {"name": "가"}, "b": {"name": ""}}, "hero_skill": {"a/x": {"name": "베기"}, "b/y": {"name": ""}}}
    view.open_recipe("modes")
    pick(view.fields["hero"], "a")
    switch = view.fields["switch"]
    assert view.fields["hero"].currentText() == "가 (a)" and [switch.itemText(i) for i in range(1, switch.count())] == ["베기 (x)"]
    pick(switch, "a/x")
    pick(view.fields["hero"], "b")
    assert view.state()["values"]["switch"] == "" and view.rows.cellWidget(0, 0).itemData(1) == "b/y"


def test_unreadable_mod_is_explained(window, tmp_path):
    view = window.module_panels["modbuild"].pages["system"].plan_view
    add(view, "quirk", "하나")
    view.plan["pieces"][0]["output"] = {"kind": "folder", "path": str(tmp_path / "gone")}
    view.render()
    assert view.output.currentText() == "연결한 모드를 찾을 수 없음"
    view.preview_button.click()
    until(lambda: window.module_panels["modbuild"].pages["system"].job is None)
    assert "고쳐야 할" in view.combined.toPlainText() and not view.save_mod_button.isEnabled()


def test_ask_an_outside_ai_and_use_the_answer(window):
    panel = window.module_panels["modbuild"].pages["system"]
    view, page, before = panel.plan_view, panel.ai_view, [snapshot(f) for f in window.folders]
    add(view, "scene", "도착")
    assert window.open_address("dd1://tools.creation?view=ai").supported and panel.tabs.currentIndex() == VIEWS.index("ai")
    page.make_button.click()
    assert "먼저 창작 계획을 저장" in page.status.text() and page.request is None
    view.save_button.click()
    pick(page.kind, "ideas")
    page.targets.item(0).setCheckState(Qt.CheckState.Checked)
    page.instruction.setPlainText("등대 이야기")
    page.make_button.click()
    page.copy_button.click()
    text = QGuiApplication.clipboard().text()
    assert "등대 이야기" in text and "도착" in text and page.request["id"] in text
    page.open_box.click()
    assert page.request["open"] and "읽을 수 있습니다" in page.status.text()
    page.reply.setPlainText("모르겠습니다")
    page.read_button.click()
    assert "형식을 찾지 못했습니다" in page.status.text() and page.items.rowCount() == 0 and page.reply.toPlainText()
    items = [{"kind": "piece", "ref": "n", "type": "trinket", "name": "등불", "data_id": "", "note": "메모"},
             {"kind": "link", "from": view.plan["pieces"][0]["key"], "relation": "needs", "to": "n", "condition": ""},
             {"kind": "piece", "type": "scene", "name": "{colour_start|notable}끝", "data_id": "", "note": ""}]
    page.reply.setPlainText(json.dumps({"request_id": page.request["id"], "items": items}, ensure_ascii=False))
    page.read_button.click()
    assert page.items.rowCount() == 3 and "3개" in page.status.text() and view.pieces.rowCount() == 1
    page.items.selectRow(2)
    assert not page.decisions["accepted"].isEnabled() and page.decisions["rejected"].isEnabled() and "색 표시" in page.detail.toPlainText()
    page.items.selectRow(0)
    page.decisions["accepted"].click()
    page.decisions["accepted"].click()
    assert view.pieces.rowCount() == 1                              # accepting alone changes nothing
    page.apply_button.click()
    assert view.pieces.rowCount() == 2 and view.links.rowCount() == 1 and view.dirty and "계획을 저장" in page.status.text()
    assert page.items.item(0, 2).text() == "넣음" and not page.apply_button.isEnabled()
    request_id, plan_id = page.request["id"], view.plan["id"]
    view.save_button.click()
    view.new()
    assert page.request is None and page.requests.count() == 0 and page.targets.count() == 0
    view.open_plan(plan_id)
    assert page.request["id"] == request_id and page.items.item(0, 2).text() == "넣음"
    assert [snapshot(f) for f in window.folders] == before


def test_ai_system_answer_opens_in_the_form(window):
    panel = window.module_panels["modbuild"].pages["system"]
    page = panel.ai_view
    panel.plan_view.save_button.click()
    pick(page.kind, "system")
    pick(page.recipe, "combat")
    page.make_button.click()
    assert "Riposte 1" in page.text.toPlainText()
    rows = [{"sample": "Riposte 1", "percent": 70, "duration": "", "swap": "", "skill_buff": "none", "amount": 0}]
    page.reply.setPlainText(json.dumps({"request_id": page.request["id"], "items": [{"kind": "system", "recipe": "combat", "values": {}, "rows": rows}]}))
    page.read_button.click()
    page.decisions["accepted"].click()
    page.apply_button.click()
    system = panel.system_view
    assert system.spec().recipe_id == "combat" and system.built is None
    type_in(system.mod_id, "fog")
    type_in(system.mod_title, "안개")
    system.preview_button.click()
    assert ".chance 70% .riposte 1" in system.report.toPlainText()


def test_make_and_reuse_an_own_tool(window, tmp_path, monkeypatch):
    panel, before = window.module_panels["modbuild"].pages["system"], [snapshot(f) for f in window.folders]
    page, system = panel.tools_view, panel.system_view
    assert window.open_address("dd1://tools.creation?view=tools").supported
    system.open_recipe("combat")
    pick(system.rows.cellWidget(0, 0), "Riposte 1")
    page.add_step_button.click()
    type_in(page.name, "반격 만들기")
    labels = [page.inputs.item(i, 1).text() for i in range(page.inputs.rowCount())]
    at = labels.index(panel.words("c.percent"))
    page.inputs.item(at, 0).setCheckState(Qt.CheckState.Checked)
    page.inputs.item(at, 3).setText("발동 확률")
    assert page.tool["inputs"] == [{"step": 0, "row": 0, "key": "percent", "label": "발동 확률"}]
    assert page.answer_widgets[0].accessibleName() == "발동 확률"
    type_in(page.answer_widgets[0], "45")
    type_in(page.mod_id, "fog")
    type_in(page.mod_title, "안개")
    page.preview_button.click()
    assert ".chance 45%" in page.report.toPlainText() and not page.make_button.isEnabled()      # not reviewed yet
    page.review_button.click()
    assert page.make_button.isEnabled()
    page.save_button.click()
    assert not page.dirty and page.tools.count() == 1
    page.preview_button.click()
    page.make_button.click()
    page.attach_button.click()
    assert panel.plan_view.pieces.rowCount() == 1 and "저장본" in panel.plan_view.pieces.item(0, 7).text()
    out = tmp_path / "tool.json"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(window.folders[1] / "1" / "tool.json"), ""))
    page.export_button.click()
    assert "폴더에는 저장하지" in page.status.text() and [snapshot(f) for f in window.folders] == before
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(out), ""))
    page.export_button.click()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(out), ""))
    page.import_file()
    assert page.name.text() == "반격 만들기" and page.dirty and page.tool["reviewed"] == "" and page.tools.count() == 1
    page.preview_button.click()
    assert not page.make_button.isEnabled() and "검토" in page.report.toPlainText()
    window.answer = False
    page.new()
    assert page.tool["steps"]                                       # No keeps the imported tool
    window.answer = True
    pick(page.tools, page.service.tool_list()["tools"][0]["id"])
    page.open()
    assert page.tool["reviewed"] and not page.dirty
    page.remove_step_button.click()
    assert page.tool["steps"] == [] and page.tool["inputs"] == [] and page.inputs.rowCount() == 0
    out.write_text("x")
    page.import_file()
    assert "잘못됐습니다" in page.status.text()
