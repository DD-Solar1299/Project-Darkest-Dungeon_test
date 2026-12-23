"""Make DLC screen: pick a mod, check, accept the warning, make; and its place in the real shell."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QApplication

import dd_viewer.frontend.app.dlc_panel as panel_module
from dd_viewer.backend.services.modding import dlc_package as dp
from dd_viewer.backend.settings.workspace_save_storage import SessionWorkspaceSaveStorage
from dd_viewer.modules import modules
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_mod_builder_ui import Shell, click, row, wait
from tests.unit.test_mod_builder import game, put, snapshot

TEXTS = json.loads(Path(panel_module.__file__).parents[2].joinpath("modules/dlc.json").read_text(encoding="utf-8"))
APP = QApplication.instance() or QApplication([])


class DlcShell(Shell):
    def ui(self, key):
        return TEXTS[self.language].get(key, key)


@pytest.fixture
def made(tmp_path, monkeypatch, capfd):
    g = game(tmp_path, {"scripts/a.json": "{}"})
    mod = put(tmp_path / "m1", {"scripts/a.json": '{"x":2}', "preview_icon.png": dp.plain_icon(size=300)}, "One")
    asked = []
    monkeypatch.setattr(panel_module, "confirm", lambda _p, _t, message: asked.append(message) or len(asked) > 1)
    (tmp_path / "app").mkdir()
    service = dp.DlcPackageService(SessionWorkspaceSaveStorage(), tmp_path / "app",
                                   scale_icon=lambda raw: panel_module.scaled_png(raw, dp.ICON_SIZE))
    shell = DlcShell([row(g, SourceType.BASE_GAME), row(mod)])
    p = panel_module.DlcPanel(shell, service)
    p.show_route("data.dlc_export")
    yield SimpleNamespace(p=p, shell=shell, g=g, mod=mod, asked=asked, out=tmp_path / "app" / "exports")
    p.close()
    assert "Traceback" not in capfd.readouterr().err  # Qt slots print errors instead of raising


def test_registered_mod_to_dlc(made):
    p, before = made.p, (snapshot(made.g), snapshot(made.mod))
    assert p.source.count() == 2 and not p.check_button.isEnabled() and not p.make_button.isEnabled()
    p.source.setCurrentIndex(1)
    p.source.activated.emit(1)
    wait(p)
    assert (p.fields["title"].text(), p.fields["name"].text(), p.fields["number"].text()) == ("One", "one", "000000")
    click(p, p.check_button)
    assert p.make_button.isEnabled() and "scripts/a.json" in p.report.toPlainText() and "해제할 수 없습니다" in p.report.toPlainText()
    p.fields["title"].setText("하나")
    assert not p.make_button.isEnabled()                       # the check no longer fits
    click(p, p.check_button)
    click(p, p.make_button)
    assert "해제할 수 없습니다" in made.asked[0] and not made.out.exists()   # answered No
    click(p, p.make_button)
    [folder] = made.out.iterdir()
    assert dp.png_size((folder / "dlc/000000_one/preview_icon.png").read_bytes()) == (64, 64)
    assert str(folder) in p.status.text() and p.open_button.isEnabled() and not p.make_button.isEnabled()
    assert (snapshot(made.g), snapshot(made.mod)) == before


def test_two_mods_as_features_with_shared_content(made, tmp_path):
    p = made.p
    put(tmp_path / "m2", {"heroes/kn/kn.info.darkest": "x"}, "One")
    put(tmp_path / "m3", {"effects/a.effects.darkest": "x"}, "Common")
    made.shell.read_panel.rows += (row(tmp_path / "m2"), row(tmp_path / "m3"))
    p.load_sources()
    assert p.parts_box.isHidden()
    p.mode.setCurrentIndex(1)
    p.mode.activated.emit(1)
    assert not p.parts_box.isHidden() and p.fields["details"].isHidden() and not p.check_button.isEnabled()
    for i in (1, 2, 3):
        p.source.setCurrentIndex(i)
        p.source.activated.emit(i)
        click(p, p.add_button)
    assert [x["name"] for x in p.parts] == ["one", "one_2", "common"] and p.fields["name"].text() == "one_pack"
    p.shared.setChecked(True)
    assert p.parts[2]["shared"] and p.part_fields["title"].isHidden() and "공용" in p.part_list.item(2).text()
    p.part_list.setCurrentRow(1)
    assert not p.shared.isChecked() and not p.part_fields["title"].isHidden()
    p.part_fields["title"].setText("기사")
    assert "기사" in p.part_list.item(1).text()
    click(p, p.check_button)
    assert p.make_button.isEnabled() and "기사 (features/one_2)" in p.report.toPlainText()
    p.part_fields["title"].setText("새 기사")
    assert not p.make_button.isEnabled()
    click(p, p.check_button)
    made.asked.append("yes from here")
    click(p, p.make_button)
    [folder] = made.out.iterdir()
    dlc = folder / "dlc/000000_one_pack"
    assert (dlc / "effects/a.effects.darkest").is_file() and (dlc / "features/one_2/heroes/kn/kn.info.darkest").is_file()
    p.part_list.setCurrentRow(0)
    p.shared.setChecked(True)
    click(p, p.check_button)
    assert p.status.text() == TEXTS["ko"]["alpha.dlc.one_shared"] and not p.make_button.isEnabled()
    for _ in range(3):
        click(p, p.remove_button)
    assert p.part_list.count() == 0 and not p.check_button.isEnabled() and not p.remove_button.isEnabled()


def test_errors_and_language(made, monkeypatch, tmp_path):
    p = made.p
    monkeypatch.setattr(panel_module.QFileDialog, "getExistingDirectory", lambda *_: str(made.g))
    p.pick_mod()
    wait(p)
    assert TEXTS["ko"]["alpha.dlc.refused_game_folder"] in p.status.text()
    p.source.setCurrentIndex(1)
    p.fields["name"].setText("Bad Name")
    click(p, p.check_button)
    assert not p.make_button.isEnabled() and "고쳐야 함" in p.report.toPlainText()
    made.shell.language = "en"
    p.translate()
    assert "Must fix" in p.report.toPlainText() and p.check_button.text() == "Check"


def test_every_message_has_text():
    source = Path(dp.__file__).read_text(encoding="utf-8")
    import re
    codes = set(re.findall(r'plan\.add\("(?:error|warning|info)", "(\w+)"', source)) | {c for _, c in dp.LEVELS} | {"bad_name", "reserved_name"}
    refused = set(re.findall(r'DlcRefused\("(\w+)"', source)) - {"not_confirmed"}
    assert TEXTS["ko"].keys() == TEXTS["en"].keys()
    assert {"alpha.dlc.found_" + c for c in codes} | {"alpha.dlc.refused_" + c for c in refused} <= TEXTS["ko"].keys()


def test_route_is_in_the_data_group():
    from dd_viewer.bootstrap import module_routes
    assert "data.dlc_export" in module_routes()
    [module] = [m for m in modules() if m.module_id == "dlc"]
    from dd_viewer.modules import load
    panel = load(module.panel)(DlcShell(), None)
    panel.show_route("data.dlc_export")
    assert not panel.isHidden()
    panel.close()
