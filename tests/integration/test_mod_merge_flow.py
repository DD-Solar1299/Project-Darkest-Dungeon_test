"""Mod Manager -> Mod Builder -> Resource Manager -> Mod Builder -> Export, in the real window."""
import json
from time import monotonic, sleep

import pytest
from PySide6.QtGui import QImage

from dd_viewer.bootstrap import READ_ROUTES, create_preferences, create_read_session, module_routes
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.services.modding import mod_builder as mb
from dd_viewer.frontend.app import mod_builder_panel, mod_manager_panel, saved_resources_view
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import AppContext, app_context, modules, set_app_context
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation as R
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_catalog_ui import settle
from tests.integration.test_mod_manager_ui import Bridge, app
from tests.unit.test_mod_builder import PNG, put, snapshot
from tests.unit.test_mod_manager import BASE, QUIRKS, j


def quirks(*rows):
    return j({"quirks": [{"id": i, **more} for i, more in rows]})


def until(test):
    end = monotonic() + 10
    while not test() and monotonic() < end:
        app.processEvents()
        sleep(.005)
    assert test()


@pytest.fixture
def window(tmp_path, monkeypatch):
    game, mods = put(tmp_path / "game", {**BASE, "Darkest.exe": b"MZ"}), tmp_path / "262060"
    put(mods / "1", {QUIRKS: quirks(("tough", {"a": 1}), ("frail", {}), ("one", {})), "heroes/kn/i.png": PNG}, "One")
    put(mods / "2", {QUIRKS: quirks(("tough", {"b": 2}), ("frail", {}), ("two", {})), "heroes/kn/i.png": PNG + b"2"}, "Two")
    put(mods / "3", {"effects/z.effects.darkest": 'effect: .name "z" .target "target"\n'}, "Three")
    (put(mods / "4", {QUIRKS: "{}"}) / "project.xml").write_bytes(mb._project_xml("Old patch", "patch", ["One", "Two"]))
    old = app_context()
    set_app_context(AppContext(tmp_path / "app"))
    session = create_read_session(app_root=tmp_path / "app")
    run = lambda **k: session.execute(ReadCommand(**k), lambda: False)
    token = run(operation=R.PREVIEW, path=str(game), source_type=SourceType.BASE_GAME).data.token
    run(operation=R.REGISTER, token=token, confirmed=True)
    run(operation=R.MOD_FOLDER, path=str(mods), confirmed=True)
    navigation = RouteRegistry(enabled_routes=(*READ_ROUTES, *module_routes()), extensions=modules())
    favorites, settings = create_preferences(navigation, ui_language="koreana")
    shell = AppShell(navigation, "test", Bridge(session), favorites=favorites, settings_service=settings)
    asked = []
    for module in (mod_builder_panel, mod_manager_panel, saved_resources_view):
        monkeypatch.setattr(module, "confirm", lambda *a: asked.append(a[-1]) or True)
    shell.read_panel.submit(ReadCommand(R.LIST))
    settle()
    shell.asked, shell.folders = asked, (game, mods)
    yield shell
    shell.close()
    session.close()
    set_app_context(old)


def order(manager, *names):
    by_name = {m.name: m.source_id for m in manager.mods}
    for at, name in enumerate(names):
        manager.service.move(manager.mods, by_name[name], at)
    manager.service.set_enabled(manager.mods, tuple(by_name[n] for n in names), True)
    manager.render()


def test_problem_to_merged_mod_and_back(window, tmp_path, monkeypatch):
    before = [snapshot(f) for f in window.folders]
    assert window.open_address("dd1://tools.mod_manager").supported
    manager, builder = window.module_panels["mods"], window.module_panels["modbuild"].pages["merge"]
    settle()
    order(manager, "Two", "Three", "One")
    manager.check()
    settle()
    # The quirk list problem hands over the mods that share it, in list order.
    manager.findings.selectRow(next(i for i, f in enumerate(manager.found) if f.rule_id == "C01"))
    manager.buttons["open_builder"].click()
    until(lambda: builder.job is None and builder.mods)
    assert not builder.isHidden() and manager.isHidden()
    assert [m["source"]["name"] for m in builder.mods] == ["Two", "One"]
    assert builder.game.text() == str(window.folders[0]) and builder.mode.currentData() == "patch" and not window.asked
    # Every enabled mod instead: the list there is replaced only after a question.
    window.open_address("dd1://tools.mod_manager")
    settle()
    order(manager, "Old patch", "Two", "Three", "One")
    manager.buttons["merge_enabled"].click()
    until(lambda: builder.job is None and len(builder.mods) == 3)
    assert [m["source"]["name"] for m in builder.mods] == ["Two", "Three", "One"] and len(window.asked) == 1
    assert "뺀 병합 패치 1개" in builder.status.text()  # its content is made again from the mods
    builder.mode.setCurrentIndex(builder.mode.findData("whole"))
    for button in (builder.preview_button, builder.save_button):
        button.click()
        until(lambda: builder.job is None)
    # Last resource edit, then back.
    builder.resource_button.click()
    settle()
    resources = window.module_panels["resource"]
    view = resources.findChild(saved_resources_view.SavedResourcesView)
    until(lambda: view.view is not None)
    assert builder.isHidden() and not resources.isHidden()
    new = tmp_path / "new.png"
    image = QImage(4, 4, QImage.Format.Format_ARGB32)
    image.fill(0)
    assert image.save(str(new))
    until(lambda: view.copy.isEnabled())
    view.render_files(select="heroes/kn/i.png")
    monkeypatch.setattr(view, "pick_file", lambda *a: str(new))
    assert view.replace_file()
    until(lambda: app_context().workspace_saves().list()[0].generation > 0)
    window.open_address(saved_resources_view.MOD_BUILDER_ADDRESS)
    settle()
    assert "바꿈 1개" in builder.edits.text()
    builder.export_button.click()
    settle()
    assert window.state.active_route == "data.export"
    [project] = app_context().workspace_saves().list()
    files = {f.path: f.content for f in project.files}
    assert files["heroes/kn/i.png"] == new.read_bytes()
    assert {q["id"] for q in json.loads(files[QUIRKS])["quirks"]} == {"tough", "frail", "one", "two"}
    assert [snapshot(f) for f in window.folders] == before


def test_addresses_that_name_no_registered_mod(window):
    builder = window.module_panels["modbuild"].pages["merge"]
    assert window.open_address("dd1://tools.mod_builder?mods=ffffffff.12").supported
    assert not builder.mods and "찾지 못했습니다" in builder.status.text()
    assert not window.open_address("dd1://tools.mod_builder?other=1").supported
