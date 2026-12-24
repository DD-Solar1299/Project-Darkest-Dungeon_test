"""Black Reliquary conversion screen: pick, check, replace one item, confirm, make; and the way in from Mod Manager."""
import json
from pathlib import Path
import re
from types import SimpleNamespace
from uuid import uuid4

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

import dd_viewer.frontend.app.br_convert_panel as panel_module
from dd_viewer.backend.services.modding import br_convert as bc
from dd_viewer.modules import load, modules
from dd_viewer.shared.models.br_convert import KINDS
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_mod_builder_ui import Shell, click, wait
from tests.unit.test_br_convert import DD1, MOD, RELIQUARY_GAME
from tests.unit.test_mod_builder import put, snapshot

TEXTS = json.loads(Path(panel_module.__file__).parents[2].joinpath("modules/br_convert.json").read_text(encoding="utf-8"))
APP = QApplication.instance() or QApplication([])


class ConvertShell(Shell):
    def ui(self, key):
        return TEXTS[self.language].get(key, key)


def row(path, kind=SourceType.LOCAL_MOD):
    return SimpleNamespace(path=str(path), ref=SimpleNamespace(source_type=kind, source_id=uuid4()))


@pytest.fixture
def made(tmp_path, monkeypatch, capfd):
    common = tmp_path / "steamapps" / "common"
    br, dd1 = put(common / "Black Reliquary", RELIQUARY_GAME), put(common / "DarkestDungeon", DD1)
    mod, asked, picks = put(tmp_path / "123", MOD), [], []
    monkeypatch.setattr(panel_module, "confirm", lambda _p, _t, message: asked.append(message) or len(asked) > 1)
    monkeypatch.setattr(panel_module.QFileDialog, "getExistingDirectory", lambda *_: picks[-1])
    (tmp_path / "app").mkdir()
    shell = ConvertShell([row(br, SourceType.BASE_GAME), row(mod)])
    p = panel_module.BrConvertPanel(shell, bc.BrConvertService(tmp_path / "app"))
    p.show_route("tools.br_convert")
    yield SimpleNamespace(p=p, shell=shell, br=br, dd1=dd1, mod=mod, asked=asked, picks=picks, out=tmp_path / "app" / "exports", tmp=tmp_path)
    p.close()
    assert "Traceback" not in capfd.readouterr().err  # Qt slots print errors instead of raising


def cells(p, column):
    return [p.table.item(r, column).text() for r in range(p.table.rowCount())]


def test_from_mod_manager_to_a_finished_copy(made):
    p, b, before = made.p, made.p.buttons, snapshot(made.mod)
    assert p.games == {"br": str(made.br), "dd1": str(made.dd1)} and not b["check"].isEnabled()
    assert p.open_params("tools.br_convert", (("mod", str(made.shell.read_panel.rows[1].ref.source_id)),))
    wait(p)
    assert "의뢰 목표 2개" in p.report.toPlainText() and b["make"].isEnabled()
    at = cells(p, 1).index("signet")
    assert cells(p, 2)[at] == "뺌" and cells(p, 0)[at] == "장신구"
    p.table.selectRow(at)
    p.choice.setCurrentIndex(p.choice.findData("ring"))
    click(p, b["apply"])
    assert cells(p, 2)[at] == "ring" and cells(p, 3)[at] == "직접 고름" and p.choice.currentData() == "ring"
    click(p, b["make"])
    assert not made.out.exists()                            # answered No
    click(p, b["make"])
    [folder] = made.out.iterdir()
    assert str(folder) in p.status.text() and b["open_folder"].isEnabled() and not b["make"].isEnabled()
    assert snapshot(made.mod) == before
    click(p, b["check"])
    assert "모드는 바뀌지 않았습니다" in p.report.toPlainText()


def test_inputs_and_language(made):
    p, b = made.p, made.p.buttons
    p.source.setCurrentIndex(1)
    p.source.activated.emit(1)
    click(p, b["check"])
    p.art.setChecked(True)
    assert not b["make"].isEnabled() and not p.table.rowCount() and not p.report.toPlainText()   # the check no longer fits
    click(p, b["check"])
    made.shell.language = "en"
    p.translate()
    assert "come from Darkest Dungeon 1" in p.report.toPlainText() and "Taken out" in cells(p, 2) and b["check"].text() == "Check"
    made.picks.append(str(made.dd1))
    click(p, b["pick_br"])
    click(p, b["check"])
    assert TEXTS["en"]["alpha.brconvert.refused_not_reliquary"] in p.status.text() and p.plan is None
    p.load_sources()
    assert p.games["br"] == str(made.dd1)                   # what the user picked is not replaced
    made.picks.append(str(put(made.tmp / "other", {"heroes/x/x.info.darkest": "x"})))
    click(p, b["pick_source"])
    assert p.source.currentData() == made.picks[-1] and not p.open_params("tools.br_convert", (("mod", "12345678"),))


def test_every_message_has_text():
    source = Path(bc.__file__).read_text(encoding="utf-8")
    found = set(re.findall(r'plan\.add\("(?:error|warning|info)", "(\w+)"', source)) | {"art_missing_can_borrow", "goals_removed", "plots_removed", "curio_rows_removed"}
    refused = set(re.findall(r'OverwriteRefused\("(\w+)"', source)) - {"not_confirmed", "bad_choice"}
    keys = {"found_" + c for c in found} | {"refused_" + c for c in refused} | {"kind_" + k for k in KINDS}
    keys |= {"by_" + w for w in ("user", "table", "similar", "any", "removed")} | {"any_positive", "any_negative", "any_random"}
    assert {"alpha.brconvert." + k for k in keys} <= TEXTS["ko"].keys() == TEXTS["en"].keys()
    assert len(found) > 12


def test_route_and_the_mod_manager_button():
    from dd_viewer.bootstrap import module_routes
    from dd_viewer.frontend.app import mod_manager_panel as manager
    assert "tools.br_convert" in module_routes() and manager.CONVERT_ROUTE == "tools.br_convert"
    [module] = [m for m in modules() if m.module_id == "brconvert"]
    assert module.address_params == {"mod", "view"}
    panel = load(module.panel)(ConvertShell(), None)
    panel.show_route("tools.br_convert")
    assert not panel.isHidden()
    panel.close()


def test_the_l09_problem_opens_the_conversion(tmp_path, monkeypatch):
    from dd_viewer.frontend.app import mod_manager_panel
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.bootstrap import READ_ROUTES, create_preferences, create_read_session, module_routes
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation
    from tests.integration.test_catalog_ui import settle
    from tests.integration.test_mod_manager_ui import Bridge
    monkeypatch.setattr(mod_manager_panel, "confirm", lambda *_: True)
    br = put(tmp_path / "steamapps" / "common" / "Black Reliquary", RELIQUARY_GAME)
    put(tmp_path / "mods" / "123", MOD)
    session = create_read_session()
    run = lambda **k: session.execute(ReadCommand(**k), lambda: False)  # noqa: E731
    token = run(operation=ReadOperation.PREVIEW, path=str(br), source_type=SourceType.BASE_GAME).data.token
    run(operation=ReadOperation.REGISTER, token=token, confirmed=True)
    navigation = RouteRegistry(enabled_routes=(*READ_ROUTES, *module_routes()), extensions=modules())
    favorites, settings = create_preferences(navigation, ui_language="koreana")
    shell = AppShell(navigation, "test", Bridge(session), favorites=favorites, settings_service=settings)
    try:
        assert shell.open_address("dd1://tools.mod_manager").supported
        manager = shell.module_panels["mods"]
        manager.send(ReadCommand(ReadOperation.MOD_FOLDER, path=str(tmp_path / "mods")))
        for _ in range(4):
            settle()
        manager.table.item(0, 1).setCheckState(Qt.CheckState.Checked)
        settle()
        manager.check()
        for _ in range(3):
            settle()
        at = next(i for i, f in enumerate(manager.found) if f.rule_id == "L09")
        manager.findings.selectRow(at)
        button = manager.buttons["open_convert"]
        assert not button.isHidden() and "변환" in button.text()
        button.click()
        settle()
        screen = shell.module_panels["brconvert"]
        panel = screen.convert
        assert screen.tabs.currentIndex() == 1
        wait(panel)
        assert not screen.isHidden() and panel.source.currentData() == str(tmp_path / "mods" / "123")
        assert panel.plan["ok"] and "necromancer_A" in cells(panel, 1)
    finally:
        shell.close()
        session.close()
