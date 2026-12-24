"""The notice on the screens that make mods, the guide and the supplement page, in the real window."""
import json
from pathlib import Path
import re
from time import monotonic, sleep
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.services.modding import br_compat as co
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage
from dd_viewer.bootstrap import READ_ROUTES, create_preferences, create_read_session, module_routes
from dd_viewer.frontend.app import br_compat_bar, br_supplement_panel
from dd_viewer.frontend.app.br_compat_bar import report_content
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import AppContext, app_context, modules, set_app_context
from tests.integration.test_mod_manager_ui import Bridge
from tests.unit.test_br_compat import BR, MOD, ORIGINAL
from tests.unit.test_mod_builder import put

APP = QApplication.instance() or QApplication([])
TEXTS = json.loads(Path(br_compat_bar.__file__).parents[2].joinpath("modules/br_convert.json").read_text(encoding="utf-8"))
PROPS = "Curio Prop Name,Sprite Reference,Curio Type\naltar,altar,{}\n"


def wait(worker):
    end = monotonic() + 10
    while worker.busy and monotonic() < end:
        QApplication.processEvents()
        sleep(.002)
    assert not worker.busy


@pytest.fixture
def window(tmp_path, monkeypatch, capfd):
    common = tmp_path / "steamapps" / "common"
    games = {"br": str(put(common / "Black Reliquary", BR)), "dd1": str(put(common / "DarkestDungeon", ORIGINAL))}
    before = app_context()
    (tmp_path / "app").mkdir()
    set_app_context(AppContext(tmp_path / "app", ()))
    session = create_read_session()
    navigation = RouteRegistry(enabled_routes=(*READ_ROUTES, "hero.settings", *module_routes()), extensions=modules())
    favorites, settings = create_preferences(navigation, ui_language="koreana")
    shell = AppShell(navigation, "test", Bridge(session), favorites=favorites, settings_service=settings)
    panel = shell.module_panels["brconvert"]
    panel.convert.games.update(games)
    panel.convert.picked.update(games)
    monkeypatch.setattr(br_supplement_panel, "confirm", lambda *_: True)
    yield SimpleNamespace(shell=shell, bar=shell.br_compat, panel=panel, app=tmp_path / "app")
    wait(shell.br_compat.worker)
    wait(panel.supplement.worker)
    shell.close()
    session.close()
    set_app_context(before)
    assert "Traceback" not in capfd.readouterr().err


def test_the_notice_is_on_the_screens_that_make_mods(window):
    shell, bar = window.shell, window.bar
    for route in ("hero.settings", "monster.settings", "curio.settings", "dungeon.settings", "hamlet.settings", "codex.settings",
                  "tools.mod_builder", "data.export"):
        assert shell.open_address("dd1://" + route).supported and not bar.isHidden(), route
    for address in ("monster.viewer", "tools.br_convert", "tools.mod_builder?make=dlc", "tools.mod_builder?make=overwrite"):
        assert shell.open_address("dd1://" + address).supported and bar.isHidden(), address
    shell.open_address("dd1://tools.mod_builder?make=merge")
    assert not bar.isHidden() and "켜면" in bar.status.text() and bar.details.isHidden()
    bar.toggle.setChecked(True)
    assert co.BrCompatService(window.app).enabled() and "미리보기" in bar.status.text()


def test_a_missing_id_is_named_with_a_replacement_and_leads_to_the_supplement(window):
    shell, bar = window.shell, window.bar
    shell.open_address("dd1://curio.settings")
    bar.toggle.setChecked(True)
    report_content(shell, [{"path": "curios/x_curio_props.csv", "content": PROPS.format("skull_altar")}, {"path": "art.png", "content": None}])
    wait(bar.worker)
    text = bar.details.toPlainText()
    assert "골동품 종류 skull_altar" in text and "crude_altar" in text and "1개" in bar.status.text() and not bar.buttons["supplement"].isHidden()
    shell.open_address("dd1://monster.settings")        # another screen, nothing made there yet
    assert bar.details.isHidden()
    shell.open_address("dd1://curio.settings")
    wait(bar.worker)
    bar.buttons["supplement"].click()
    page = window.panel.supplement
    wait(page.worker)
    assert window.panel.tabs.currentIndex() == 2 and page.picked == {"curio_type skull_altar"}
    shell.open_address("dd1://curio.settings")
    report_content(shell, [{"path": "curios/x_curio_props.csv", "content": PROPS.format("vase")}])
    wait(bar.worker)
    assert "없는 것이 없습니다" in bar.status.text() and bar.details.isHidden() and bar.buttons["convert"].isHidden()
    bar.toggle.setChecked(False)
    assert "켜면" in bar.status.text()


def test_a_saved_copy_is_checked_on_the_export_screen(window):
    from tests.integration.test_catalog_ui import settle
    from dd_viewer.backend.services.modding.mod_builder import ModBuilderService
    builder = ModBuilderService(FileWorkspaceSaveStorage(window.app))
    source = [{"kind": "folder", "path": str(put(window.app.parent / "m", {k: v for k, v in MOD.items() if "curios" in k}, "Rats"))}]
    plan = builder.plan(source, mode="whole")["plan"]
    assert builder.save(source, plan["digest"], mode="whole")["refused"] is None
    window.bar.toggle.setChecked(True)
    window.shell.open_address("dd1://data.export")
    settle()
    saved = window.shell.export_panel.saved              # this test's session has no saves of its own
    saved.addItem("Rats", builder.saved_copies()[0]["id"])
    saved.setCurrentIndex(saved.count() - 1)
    wait(window.bar.worker)
    assert "kleptomaniac" in window.bar.details.toPlainText()


def test_without_black_reliquary_it_says_what_to_do(window):
    window.panel.convert.games["br"] = None
    window.shell.open_address("dd1://hamlet.settings")
    window.bar.toggle.setChecked(True)
    report_content(window.shell, [])
    assert "CFG-02" in window.bar.status.text() and not window.bar.worker.busy


def test_guide_and_supplement_pages(window):
    shell, page = window.shell, window.panel.supplement
    shell.open_address("dd1://tools.br_convert")
    assert window.panel.tabs.currentIndex() == 0
    window.panel.guide.cards["supplement"][2].click()
    assert window.panel.tabs.currentIndex() == 2 and "시험 중" in page.labels["state"].text()
    page.buttons["find"].click()
    wait(page.worker)
    page.kind.setCurrentIndex(page.kind.findData("trinket"))
    assert page.table.rowCount() == 1 and not page.table.item(0, 0).flags() & Qt.ItemFlag.ItemIsUserCheckable
    page.kind.setCurrentIndex(0)
    page.buttons["trial"].click()
    page.table.item(0, 0).setCheckState(Qt.CheckState.Checked)
    assert page.test.isChecked() and len(page.picked) >= 3
    page.buttons["check"].click()
    wait(page.worker)
    assert page.plan["ok"], page.report.toPlainText()
    assert "alpha." not in page.report.toPlainText()
    page.buttons["make"].click()
    wait(page.worker)
    [folder] = (window.app / "exports").iterdir()
    assert (folder / "DD1_Supplement_Caller" / "project.xml").is_file() and str(folder) in page.status.text()
    window.panel.translate()
    assert str(folder) in page.status.text()


def test_every_message_has_text():
    source = Path(co.__file__).read_text(encoding="utf-8")
    keys = {"sup_found_" + c for c in re.findall(r'plan\.add\("(?:error|warning|info)", "(\w+)"', source)} | {"sup_found_art_missing"}
    keys |= {"refused_" + c for c in re.findall(r'OverwriteRefused\("(\w+)"', source)} - {"refused_not_confirmed", "refused_bad_choice"}
    keys |= {"compat_kind_" + k for k in (*co.NAMED, "brain")} | {"kind_" + k for k in co.LISTED} | {"compat_found_" + k for k in ("art", "programs", "overlap")}
    for module, head in ((br_compat_bar, "compat_"), (br_supplement_panel, "sup_")):
        keys |= {head + k for k in re.findall(r'self\.(?:words|say|_label)\("(\w+)"', Path(module.__file__).read_text(encoding="utf-8")) if not k.endswith("_")}
    assert {"alpha.brconvert." + k for k in keys} <= TEXTS["ko"].keys() == TEXTS["en"].keys()
