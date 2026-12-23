"""Mod Builder screen: add mods, pick features, settle a conflict, save, hand over to Export."""
import json
import re
from pathlib import Path
from time import monotonic, sleep
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

import dd_viewer.frontend.app.mod_builder_panel as panel_module
from dd_viewer.backend.services.modding.mod_builder import ModBuilderService
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage
from dd_viewer.frontend.app.mod_builder_panel import ModBuilderPanel
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_mod_builder import PNG, game, put, snapshot

TEXTS = json.loads(Path(panel_module.__file__).parents[2].joinpath("modules/mod_builder.json").read_text(encoding="utf-8"))

APP = QApplication.instance() or QApplication([])  # kept for the whole run


class Shell:
    """The few AppShell members the panel uses."""

    def __init__(self, rows=(), language="ko"):
        self.read_panel = SimpleNamespace(rows=tuple(rows))
        self.language, self.opened = language, []
        self.state = SimpleNamespace(service=SimpleNamespace(resolve_menu=lambda route: SimpleNamespace(supported=True)))

    def ui(self, key):
        return TEXTS[self.language][key]

    def open_address(self, address):
        self.opened.append(address)
        return SimpleNamespace(supported=True)


def row(path, kind=SourceType.LOCAL_MOD):
    return SimpleNamespace(path=str(path), ref=SimpleNamespace(source_type=kind))


def wait(p):
    end = monotonic() + 10
    while p.job is not None and monotonic() < end:
        QApplication.processEvents()
        sleep(.002)
    assert p.job is None


def click(p, button):
    assert button.isEnabled()
    button.click()
    wait(p)


@pytest.fixture
def made(tmp_path):
    g = game(tmp_path, {"scripts/a.json": '{"x":1,"y":1}'})
    one = put(tmp_path / "m1", {"scripts/a.json": '{"x":2,"y":1}', "heroes/kn/kn.info.darkest": "hero: .id kn\n", "heroes/kn/i.png": PNG}, "One")
    two = put(tmp_path / "m2", {"scripts/a.json": '{"x":4,"y":3}', "monsters/gh/gh.info.darkest": "info: .hp 5\n"}, "Two")
    saves = FileWorkspaceSaveStorage(tmp_path / "app")
    shell = Shell([row(g, SourceType.BASE_GAME), row(one), row(two)])
    p = ModBuilderPanel(shell, ModBuilderService(saves))
    p.show_route("tools.mod_builder")
    yield SimpleNamespace(p=p, shell=shell, saves=saves, g=g, one=one, two=two)
    p.close()


def add_all(p):
    for i in range(2):
        p.source.setCurrentIndex(i)
        click(p, p.add_button)


def test_from_registered_mods_to_export(made):
    p, before = made.p, {f: snapshot(f) for f in (made.g, made.one, made.two)}
    assert p.game.text() == str(made.g) and not p.preview_button.isEnabled()
    add_all(p)
    assert [m["source"]["name"] for m in p.mods] == ["One", "Two"]
    click(p, p.preview_button)
    assert p.conflicts.rowCount() == 1 and p.files.rowCount() == 1 and p.save_button.isEnabled()
    combo = p.conflicts.cellWidget(0, 3)
    texts = [combo.itemText(i) for i in range(combo.count())]
    assert texts[:2] == ["One: 2", "Two: 4"] and "가장 큰 값: 4" in texts and combo.currentIndex() == 0
    combo.setCurrentIndex(1)
    combo.activated.emit(1)
    assert not p.save_button.isEnabled() and "다시" in p.summary.text()  # the shown result is out of date
    click(p, p.preview_button)
    assert p.conflicts.cellWidget(0, 3).currentText() == "Two: 4"
    click(p, p.save_button)
    [project] = made.saves.list()
    assert json.loads(next(f.content for f in project.files if f.path == "scripts/a.json")) == {"x": 4, "y": 3}
    assert not p.save_button.isEnabled()  # no accidental second copy
    click(p, p.export_button)
    assert made.shell.opened == ["dd1://data.export"]
    assert "One + Two" in p.source.itemText(0)  # the result can be combined again
    assert {f: snapshot(f) for f in before} == before


def test_features_order_and_own_value(made, monkeypatch):
    p = made.p
    add_all(p)
    p.mode.setCurrentIndex(p.mode.findData("whole"))
    p.list.setCurrentRow(1)
    p.up_button.click()
    assert [m["source"]["name"] for m in p.mods] == ["Two", "One"]
    one = p.features.topLevelItem(1)
    hero = next(one.child(i) for i in range(one.childCount()) if one.child(i).data(0, Qt.ItemDataRole.UserRole) == "hero:kn")
    assert "영웅: kn" in hero.text(0)
    hero.setCheckState(0, Qt.CheckState.Unchecked)
    p.down_button.click()  # reordering keeps the picked features
    p.up_button.isEnabled() and p.up_button.click()
    assert p.excluded() == {"One": ["hero:kn"]}
    click(p, p.preview_button)
    assert {f["path"] for f in p.plan["files"]} == {"scripts/a.json", "monsters/gh/gh.info.darkest"}
    answers = iter((("abc", True), ("12", True)))
    monkeypatch.setattr(panel_module.QInputDialog, "getText", lambda *a, **k: next(answers))
    for expected in ({}, {"scripts/a.json|x": {"value": 12}}):
        combo = p.conflicts.cellWidget(0, 3)
        combo.setCurrentIndex(combo.count() - 1)
        combo.activated.emit(combo.count() - 1)
        assert p.choices == expected
    click(p, p.preview_button)
    assert p.plan["conflicts"][0]["result"] == 12 and "12" in p.conflicts.cellWidget(0, 3).currentText()


def test_refusals_are_explained_and_languages_match(made):
    p = made.p
    p.add({"kind": "folder", "path": str(made.g)})
    wait(p)
    assert "게임 폴더" in p.status.text() and not p.mods
    add_all(p)
    click(p, p.preview_button)
    (made.one / "scripts" / "a.json").write_text('{"x":9,"y":1}')
    click(p, p.save_button)
    assert "바뀌었습니다" in p.status.text() and not made.saves.list()
    made.shell.language = "en"
    p.translate()
    assert "Press Preview again" in p.summary.text() and "press Preview again" in p.status.text()
    assert TEXTS["en"].keys() == TEXTS["ko"].keys()
    fields = lambda t: sorted(re.findall(r"{(\w+)}", t))
    assert all(fields(TEXTS["en"][k]) == fields(v) for k, v in TEXTS["ko"].items())


def test_saved_result_goes_through_the_real_export_session(made):
    """The Export screen's own commands list the result, reopen it as a copy and write it out."""
    from uuid import UUID

    from dd_viewer.bootstrap import create_read_session
    from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation
    from dd_viewer.shared.contracts.result import ResultStatus
    from dd_viewer.shared.contracts.workspace_store import StoreIntent, StoreOperation
    p, app = made.p, made.saves.folder.parent
    add_all(p)
    p.mode.setCurrentIndex(p.mode.findData("whole"))
    click(p, p.preview_button)
    click(p, p.save_button)
    ident = UUID(p.saved_id)
    session = create_read_session(app_root=app)
    try:
        run = lambda op, **kw: session.execute(ReadCommand(ReadOperation.WORKSPACE, workspace=StoreIntent(op, **kw)), lambda: False)
        assert [r.workspace_id for r in run(StoreOperation.LIST).data.saved] == [ident]
        opened = run(StoreOperation.RESTORE, workspace_id=ident)
        assert opened.status is ResultStatus.OK and all(f.source is None for f in opened.data.drafts[0].files)
        out = run(StoreOperation.EXPORT, workspace_id=ident, confirmed=True).data.export
    finally:
        session.close()
    assert not out.blocked and (Path(out.folder) / "heroes/kn/i.png").read_bytes() == PNG
    assert (Path(out.folder) / "project.xml").is_file()


def test_menu_opens_the_screen_and_export_lists_the_result(made, tmp_path, monkeypatch):
    """The real window: menu route, saved result, then Export Mod shows it."""
    from dd_viewer import modules
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.bootstrap import READ_ROUTES, create_read_session
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    app = tmp_path / "app"
    monkeypatch.setattr(modules, "_CONTEXT", [modules.AppContext(app_root=app)])
    nav = RouteRegistry(enabled_routes=(*READ_ROUTES, "tools.mod_builder"), extensions=modules.modules())
    bridge = TaskBridge(lambda: create_read_session(app_root=app))
    w = AppShell(nav, "test", bridge)
    try:
        assert w.open_address("dd1://tools.mod_builder?make=merge").supported
        p = w.module_panels["modbuild"].pages["merge"]
        ready = nav.resolve_menu("tools.resource_manager").supported
        assert p.resource_button.isHidden() is not ready  # no button to a screen that is not there
        assert not p.isHidden() and "합" in TEXTS["ko"]["alpha.modbuild.intro"] and not p.intro.text().startswith("alpha.")
        for folder in (made.one, made.two):
            p.add({"kind": "folder", "path": str(folder)})
            wait(p)
        p.mode.setCurrentIndex(p.mode.findData("whole"))
        click(p, p.preview_button)
        click(p, p.save_button)
        p.export_button.click()
        assert w.state.active_route == "data.export" and p.isHidden()
        end = monotonic() + 10
        while (w.export_panel.task_id is not None or not (w.export_panel.view and w.export_panel.view.saved)) and monotonic() < end:
            QApplication.processEvents()
            sleep(.002)
        assert "project.xml" in w.export_panel.saved.itemText(0)
    finally:
        w.close()
        bridge.close() if hasattr(bridge, "close") else None


def test_resource_step_goes_out_and_shows_what_was_edited(made):
    from dd_viewer.backend.settings.workspace_save_storage import SavedProject, now
    from dd_viewer.shared.models.workspace import WorkspaceFile
    p = made.p
    add_all(p)
    p.mode.setCurrentIndex(p.mode.findData("whole"))
    click(p, p.preview_button)
    assert not p.resource_button.isEnabled()
    click(p, p.save_button)
    assert "합친 그대로" in p.edits.text()
    click(p, p.resource_button)
    assert made.shell.opened == [f"dd1://tools.resource_manager?copy={p.saved_id}"]
    p.show_route("tools.resource_manager")
    [project] = made.saves.list()  # the other screen replaces a picture in the same copy
    files = [WorkspaceFile(f.file_id, f.path, PNG + b"new" if f.path.endswith("i.png") else f.content) for f in project.files]
    made.saves.save(SavedProject(project.workspace_id, project.generation + 1, now(), files))
    p.show_route("tools.mod_builder")
    assert "바꿈 1개" in p.edits.text() and "heroes/kn/i.png" in p.edits.text() and p.export_button.isEnabled()
    made.shell.open_address = lambda address: SimpleNamespace(supported=False)
    click(p, p.resource_button)
    assert "아직" in p.status.text()
    made.saves.delete(project.workspace_id)
    p.show_route("tools.mod_builder")
    assert "없습니다" in p.edits.text() and not p.export_button.isEnabled()


def test_screen_asks_for_the_authors_permission(made):
    assert "허락" in made.p.rights_note.text()
    made.shell.language = "en"
    made.p.translate()
    assert "permission" in made.p.rights_note.text()
