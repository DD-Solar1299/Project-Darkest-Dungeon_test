"""System & Overhaul Creation in the real window: plan, make a system, combine, go on to Export."""
import json
from time import monotonic, sleep

import pytest
from PySide6.QtGui import QGuiApplication

from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import APP_ROUTES, create_preferences, create_read_session, module_routes
from dd_viewer.frontend.app import creation_panel
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.components import dialogs
from dd_viewer.modules import AppContext, app_context, modules, set_app_context
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation as R
from dd_viewer.shared.models.creation import PIECE_TYPES, RECIPES, creation_address, piece_address
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_catalog_ui import settle
from tests.integration.test_mod_manager_ui import Bridge, app
from tests.unit.test_mod_builder import put, snapshot
from tests.unit.test_mod_manager import BASE, QUIRKS, j

TOUGH = {"id": "tough", "is_positive": True, "is_disease": False, "classification": "physical", "buffs": [], "incompatible_quirks": [], "random_chance": 1}


def until(test):
    end = monotonic() + 10
    while not test() and monotonic() < end:
        app.processEvents()
        sleep(.005)
    assert test()


@pytest.fixture
def window(tmp_path, monkeypatch, capfd):
    game = put(tmp_path / "game", {**BASE, QUIRKS: j({"quirks": [TOUGH]}), "Darkest.exe": b"MZ"})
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
    panel = window.module_panels["creation"]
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
    panel, before = window.module_panels["creation"], [snapshot(f) for f in window.folders]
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
    panel = window.module_panels["creation"]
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


def test_unreadable_mod_is_explained(window, tmp_path):
    view = window.module_panels["creation"].plan_view
    add(view, "quirk", "하나")
    view.plan["pieces"][0]["output"] = {"kind": "folder", "path": str(tmp_path / "gone")}
    view.render()
    assert view.output.currentText() == "연결한 모드를 찾을 수 없음"
    view.preview_button.click()
    until(lambda: window.module_panels["creation"].job is None)
    assert "고쳐야 할" in view.combined.toPlainText() and not view.save_mod_button.isEnabled()
