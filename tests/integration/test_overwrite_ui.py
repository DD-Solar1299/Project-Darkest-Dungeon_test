"""Overwrite Package screen: pick a pack, check, confirm, make, compare with the game; and its place in the shell."""
import json
from pathlib import Path
import re
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QApplication

import dd_viewer.frontend.app.overwrite_panel as panel_module
from dd_viewer.backend.services.modding import overwrite_package as op
from dd_viewer.backend.settings.workspace_save_storage import SessionWorkspaceSaveStorage
from dd_viewer.modules import load, modules
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_mod_builder_ui import Shell, click, row, wait
from tests.unit.test_mod_builder import game, put, snapshot

TEXTS = json.loads(Path(panel_module.__file__).parents[2].joinpath("modules/overwrite.json").read_text(encoding="utf-8"))
APP = QApplication.instance() or QApplication([])


class OverwriteShell(Shell):
    def ui(self, key):
        return TEXTS[self.language].get(key, key)


@pytest.fixture
def made(tmp_path, monkeypatch, capfd):
    g = game(tmp_path, {"scripts/a.json": "{}"})
    pack = put(tmp_path / "pack", {"scripts/a.json": '{"x":2}', "fx/n.png": b"n"})
    asked, picks = [], [str(pack)]
    monkeypatch.setattr(panel_module, "confirm", lambda _p, _t, message: asked.append(message) or len(asked) > 1)
    monkeypatch.setattr(panel_module.QFileDialog, "getExistingDirectory", lambda *_: picks[-1])
    (tmp_path / "app").mkdir()
    shell = OverwriteShell([row(g, SourceType.BASE_GAME)])
    p = panel_module.OverwritePanel(shell, op.OverwritePackageService(SessionWorkspaceSaveStorage(), tmp_path / "app"))
    p.show_route("data.overwrite_export")
    yield SimpleNamespace(p=p, shell=shell, g=g, pack=pack, asked=asked, picks=picks, out=tmp_path / "app" / "exports")
    p.close()
    assert "Traceback" not in capfd.readouterr().err  # Qt slots print errors instead of raising


def test_pick_check_make_and_status(made):
    p, b, before = made.p, made.p.buttons, (snapshot(made.g), snapshot(made.pack))
    assert not b["check"].isEnabled() and not b["make"].isEnabled()
    click(p, b["pick_source"])
    click(p, b["check"])
    text = p.report.toPlainText()
    assert "바뀌는 원본 파일 1개" in text and "fx/n.png" in text and b["make"].isEnabled()
    p.title.setText("새 이름")
    assert not b["make"].isEnabled()                        # the check no longer fits
    click(p, b["check"])
    click(p, b["make"])
    assert "끌 수 없습니다" in made.asked[0] and not made.out.exists()   # answered No
    click(p, b["make"])
    [folder] = made.out.iterdir()
    assert (folder / "2_restore/scripts/a.json").read_text() == "{}" and str(folder) in p.status.text()
    assert b["open_folder"].isEnabled() and not b["make"].isEnabled()
    made.picks.append(str(folder))
    click(p, b["status"])
    assert "원래 상태" in p.status.text() and (snapshot(made.g), snapshot(made.pack)) == before
    (made.g / "fx").mkdir()
    (made.g / "fx/n.png").write_bytes(b"n")
    click(p, b["status"])
    assert "일부만" in p.status.text() and "fx/n.png" in p.report.toPlainText()


def test_kind_language_and_missing_game(made):
    p = made.p
    click(p, p.buttons["pick_source"])
    p.kind.setCurrentIndex(1)
    p.kind.activated.emit(1)
    click(p, p.buttons["check"])
    assert p.plan["kind"] == "mod"
    made.shell.language = "en"
    p.translate()
    assert "original files changed" in p.report.toPlainText() and p.buttons["check"].text() == "Check"
    made.shell.read_panel.rows = ()
    click(p, p.buttons["check"])
    assert TEXTS["en"]["alpha.overwrite.refused_no_game"] in p.status.text()


def test_every_message_has_text():
    source = Path(op.__file__).read_text(encoding="utf-8")
    codes = set(re.findall(r'plan\.add\("(?:error|warning|info)", "(\w+)"', source)) | {"already_the_same", "empty_package"}
    refused = set(re.findall(r'OverwriteRefused\("(\w+)"', source)) - {"not_confirmed", "bad_kind"}
    keys = {"alpha.overwrite." + k for k in ({"found_" + c for c in codes} | {"refused_" + c for c in refused})}
    assert keys <= TEXTS["ko"].keys() == TEXTS["en"].keys()
    for area in ("hero", "monster", "dungeon", "building", "curio", "trinket", "quirk", "effect", "camping", "event", "quest",
                 "localization", "audio", "fx", "colour", "rule", "interface", "other"):
        assert "alpha.overwrite.area_" + area in TEXTS["ko"]


def test_route_is_in_the_data_group():
    from dd_viewer.bootstrap import module_routes
    assert "data.overwrite_export" in module_routes()
    [module] = [m for m in modules() if m.module_id == "overwrite"]
    panel = load(module.panel)(OverwriteShell(), None)
    panel.show_route("data.overwrite_export")
    assert not panel.isHidden()
    panel.close()


def test_screen_asks_for_the_authors_permission(made):
    assert "허락" in made.p.labels["rights_note"].text()
    made.shell.language = "en"
    made.p.translate()
    assert "permission" in made.p.labels["rights_note"].text()
