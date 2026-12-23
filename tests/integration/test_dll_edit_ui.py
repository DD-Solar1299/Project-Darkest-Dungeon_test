"""DLL Edit screen: open a DLL, collect changes, check, confirm, make; load them again; and its place in the shell."""
import json
from pathlib import Path
import re
from types import SimpleNamespace
from uuid import uuid4

import pytest
from PySide6.QtWidgets import QApplication

import dd_viewer.frontend.app.dll_edit_panel as panel_module
from dd_viewer.backend.services.modding import dll_edit as de
from dd_viewer.backend.services.modding import overwrite_package as op
from dd_viewer.modules import load, modules
from dd_viewer.shared.models.dll_edit import EDIT_KINDS
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_mod_builder_ui import Shell, click, wait
from tests.unit.test_dll_edit import DATA_AT, make_dll

TEXTS = json.loads(Path(panel_module.__file__).parents[2].joinpath("modules/dll_edit.json").read_text(encoding="utf-8"))
APP = QApplication.instance() or QApplication([])


class DllShell(Shell):
    def ui(self, key):
        return TEXTS[self.language].get(key, key)


@pytest.fixture
def made(tmp_path, monkeypatch, capfd):
    mod = tmp_path / "mods/m"
    mod.mkdir(parents=True)
    (mod / "Mod.dll").write_bytes(make_dll())
    (tmp_path / "app").mkdir()
    asked, files = [], [str(mod / "Mod.dll")]
    answers = {"yes": True}
    monkeypatch.setattr(panel_module, "confirm", lambda _p, _t, message: asked.append(message) or answers["yes"])
    monkeypatch.setattr(panel_module.QFileDialog, "getOpenFileName", lambda *_: (files[-1], ""))
    row = SimpleNamespace(path=str(mod), ref=SimpleNamespace(source_type=SourceType.LOCAL_MOD, source_id=uuid4()))
    shell = DllShell([row])
    p = panel_module.DllEditPanel(shell, de.DllEditService(tmp_path / "app"))
    p.show_route("tools.dll_edit")
    yield SimpleNamespace(p=p, shell=shell, asked=asked, answers=answers, files=files, mod=mod, row=row, out=tmp_path / "app/exports", root=tmp_path)
    p.close()
    assert "Traceback" not in capfd.readouterr().err  # Qt slots print errors instead of raising


def pick(table, text):
    [item] = [table.topLevelItem(i) for i in range(table.topLevelItemCount()) if text in table.topLevelItem(i).text(0)]
    table.setCurrentItem(item)


def test_change_a_text_and_a_value_then_make_the_copy(made):
    p, b = made.p, made.p.buttons
    before = (made.mod / "Mod.dll").read_bytes()
    assert not any(b[k].isEnabled() for k in ("search", "find_value", "add_direct", "load_list", "compare", "check", "make"))
    click(p, b["pick_dll"])
    assert "Settings.ini" in p.about.toPlainText() and p.tables["texts"].topLevelItemCount() == 3
    pick(p.tables["texts"], "Torch")
    assert p.fields["new_text"].text() == "Torch is now %d of %s"
    p.fields["new_text"].setText("횃불 " * 20)
    assert "너무 깁니다" in p.room.text()
    click(p, b["add_text"])
    assert "원래 문구보다 깁니다" in p.status.text() and not p.edits
    p.fields["new_text"].setText("횃불 %d %s")
    click(p, b["add_text"])
    p.fields["value"].setText("0.5")
    click(p, b["find_value"])
    pick(p.tables["values"], hex(DATA_AT + 0x240))
    p.fields["new_value"].setText("0.25")
    click(p, b["add_value"])
    edits = p.tables["edits"]
    assert [edits.topLevelItem(i).text(3) for i in range(2)] == ["횃불 %d %s", "0.25"] and not b["make"].isEnabled()
    click(p, b["check"])
    assert "바꾸는 곳 2곳" in p.report.toPlainText() and b["make"].isEnabled()
    made.answers["yes"] = False
    click(p, b["make"])
    assert "확인하지 않았습니다" in made.asked[-1] and not made.out.exists()
    made.answers["yes"] = True
    click(p, b["make"])
    [folder] = made.out.iterdir()
    assert str(folder) in p.status.text() and b["open_folder"].isEnabled()
    assert (made.mod / "Mod.dll").read_bytes() == before != (folder / "1_changed/Mod.dll").read_bytes()
    # take the changes out, then get them back from the list and from the changed DLL
    click(p, b["clear"])
    assert not p.edits and not b["make"].isEnabled()
    for key, name in (("load_list", "dll_edits.json"), ("compare", "1_changed/Mod.dll")):
        made.files.append(str(folder / name))
        click(p, b[key])
        assert len(p.edits) == 2 and p.plan["ok"], key
    edits.setCurrentItem(edits.topLevelItem(0))
    click(p, b["remove"])
    assert len(p.edits) == 1 and p.plan is None


def test_direct_change_and_switching_asks_first(made):
    p, b = made.p, made.p.buttons
    click(p, b["pick_dll"])
    p.fields["position"].setText("400")
    p.fields["direct_new"].setText("cc cc")
    click(p, b["add_direct"])
    click(p, b["check"])
    assert "코드 1곳" in p.report.toPlainText()
    (made.root / "Other.dll").write_bytes(make_dll(half=0.75))
    made.files.append(str(made.root / "Other.dll"))
    made.answers["yes"] = False
    click(p, b["pick_dll"])
    assert p.edits and p.source.currentData() == p.path == str(made.mod / "Mod.dll")
    made.answers["yes"] = True
    click(p, b["pick_dll"])
    assert not p.edits and p.source.currentData() == p.path == str(made.root / "Other.dll")


def test_mod_manager_link_and_search_in_registered_mods(made):
    p = made.p
    assert not p.open_params("tools.dll_edit", {"mod": str(uuid4())})
    assert p.open_params("tools.dll_edit", {"mod": str(made.row.ref.source_id)[:8]})
    wait(p)
    assert p.info["name"] == "Mod.dll"
    click(p, p.buttons["find_dlls"])
    assert "1개" in p.status.text() and p.source.count() == 2
    made.shell.language = "en"
    p.translate()
    assert p.buttons["check"].text() == "Check" and "texts" in p.about.toPlainText() and p.source.currentData() == p.path


def test_a_broken_file_is_explained(made):
    (made.root / "x.dll").write_bytes(b"MZ")
    made.files.append(str(made.root / "x.dll"))
    click(made.p, made.p.buttons["pick_dll"])
    assert "Windows DLL 파일이 아닙니다" in made.p.status.text() and made.p.path is None


def test_every_message_has_text():
    source = Path(de.__file__).read_text(encoding="utf-8")
    codes = set(re.findall(r'plan\.add\("(?:error|warning|info)", "(\w+)"', source)) - {"place_"}
    codes |= {"old_differs", "overlap", "extra_marks", "place_header", "place_names", "place_code"}
    refused = set(re.findall(r'DllRefused\("(\w+)"', source)) - {"not_confirmed"} | {"dll_missing", "list_missing", "game_missing", "io", "extra_marks"}
    folder = op.result_folder.__code__.co_consts
    refused |= {c for c in ("game_folder", "folder_missing", "no_app_data", "source_or_program_folder") if c in folder}
    refused |= {"not_absolute", "steam_library", "save_folder"}
    keys = {"found_" + c for c in codes} | {"refused_" + c for c in refused} | {"kind_" + k for k in EDIT_KINDS}
    keys |= set(re.findall(r'(?:words|say|_label)\("(\w+[a-z])"', Path(panel_module.__file__).read_text(encoding="utf-8")))
    assert {"alpha.dlledit." + k for k in keys} <= TEXTS["ko"].keys()
    assert TEXTS["ko"].keys() == TEXTS["en"].keys()
    for key, text in TEXTS["ko"].items():
        assert set(re.findall(r"\{\w+\}", text)) == set(re.findall(r"\{\w+\}", TEXTS["en"][key])), key


def test_route_is_in_the_tools_group():
    from dd_viewer.bootstrap import module_routes
    assert "tools.dll_edit" in module_routes()
    [module] = [m for m in modules() if m.module_id == "dlledit"]
    panel = load(module.panel)(DllShell(), None)
    panel.show_route("tools.dll_edit")
    assert not panel.isHidden()
    panel.close()
