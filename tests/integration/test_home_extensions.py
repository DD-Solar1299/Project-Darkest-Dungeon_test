"""Home links, add-ons and guides (V3-NAV-017~022, AC27~32), Qt offscreen, synthetic files only."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import json
import sys

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox

import dd_viewer.frontend.app.extension_panel as ep
from dd_viewer.backend.services.common.extensions import ExtensionService, create
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import READ_ROUTES, create_preferences
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.extensions import (AddonError, ExtensionItem, ExtensionSet, PRESETS, check_url,
                                                parse_addon)

app = QApplication.instance() or QApplication([])
ADDON = {"format": "dd1-addon", "format_version": 1, "id": "my_addon", "name": "My add-on", "version": "1.0",
         "description": "Quick doors", "permissions": ["navigate"],
         "buttons": [{"label": "Favorites", "address": "dd1://favorites"}]}


def make_window(root, language="koreana"):
    nav = RouteRegistry(enabled_routes=(*READ_ROUTES, "favorites"))
    favorites, settings = create_preferences(nav, ui_language=language)
    return AppShell(nav, "test", None, favorites=favorites, settings_service=settings, app_data_root=root)


def form(window, kind):
    window.open_route("settings")
    panel = window.preference_panel
    panel.sections.setCurrentIndex(panel.sections.findData("CFG-08"))
    panel.extensions.kind.setCurrentIndex(panel.extensions.kind.findData(kind))
    return panel, panel.extensions


def fill(ext, name, target, note=""):
    ext.name.setText(name)
    ext.target.setText(str(target))
    ext.note.setText(note)


def select(ext, item_id):
    for row in range(ext.list.count()):
        if ext.list.item(row).data(256) == item_id:
            ext.list.setCurrentRow(row)
            return
    raise AssertionError(item_id)


@pytest.fixture
def program(tmp_path):
    path = tmp_path / ("tool.exe" if sys.platform == "win32" else "tool")
    path.write_bytes(b"x")
    path.chmod(0o755)
    return path


@pytest.fixture
def opened(monkeypatch):
    calls = []
    monkeypatch.setattr(ep.QDesktopServices, "openUrl", lambda url: calls.append(url.toString()) or True)
    monkeypatch.setattr(ep.QProcess, "startDetached", lambda *args: calls.append(args) or (True, 1))
    return calls


@pytest.mark.parametrize("url,reason", [
    ("https://www.darkestdungeon.com/", None), ("http://localhost:8080/a?b=c#d", None), ("https://예시.한국/글", None),
    ("file:///C:/x.exe", "bad_scheme"), ("javascript:alert(1)", "bad_scheme"), ("steam://run/262060", "bad_scheme"),
    ("https://", "bad_url"), ("https://good.com@evil.com/", "bad_url"), ("https://a b.com", "bad_url"),
    ("https://a.com:99999/", "bad_url"), ("", "bad_url")])
def test_url_rules(url, reason):
    assert check_url(url) == reason


def test_defaults_links_on_others_off_and_nothing_opens(tmp_path, opened):
    w = make_window(tmp_path / "app")
    home = w.home_purpose.extensions
    assert w.extension_service.get().enabled == {"link"}
    assert set(home.buttons) == {key for key, _ in PRESETS} and not home.isHidden()
    assert opened == [] and not (tmp_path / "app").exists()       # looking at Home opens and writes nothing
    home.buttons["official"].click()
    assert opened == ["https://www.darkestdungeon.com/"]
    w.close()


def test_edit_preset_name_url_note_persists_and_follows_language_elsewhere(tmp_path):
    w = make_window(tmp_path)
    panel, ext = form(w, "link")
    select(ext, "official")
    fill(ext, "내 홈페이지", "https://example.com/mine", "내가 쓴 설명")
    assert ext.update_item() and panel.apply_button.isEnabled()
    assert w.extension_service.get() == ExtensionSet()             # draft only until Apply
    select(ext, "nexus")
    ext.shown.setChecked(False)
    assert ext.update_item()
    assert panel.apply_draft() and not panel.apply_button.isEnabled()
    w.close()
    again = make_window(tmp_path, "english")
    rows = {r[0].item_id: r[1:] for r in again.extension_service.visible(again.ui)["link"]}
    assert rows["official"] == ("내 홈페이지", "https://example.com/mine", "내가 쓴 설명")
    assert rows["board"][0] == "Reddit r/darkestdungeon" and "nexus" not in rows
    labels = [x.text() for x in again.home_purpose.extensions.findChildren(ep.QWidget, "extensionNote")]
    assert "내가 쓴 설명" in labels
    # An emptied description stays empty instead of returning to the default.
    _, ext = form(again, "link")
    select(ext, "steam")
    ext.note.clear()
    assert ext.update_item() and again.preference_panel.apply_draft()
    item = next(i for i in again.extension_service.get().items if i.item_id == "steam")
    assert item.note == "" and item.name == ""
    again.close()


def test_add_move_delete_group_cancel_and_restore(tmp_path, monkeypatch):
    w = make_window(tmp_path)
    panel, ext = form(w, "link")
    fill(ext, "x", "ftp://example.com")
    assert not ext.add() and ext.status.text() == w.ui("alpha.extensions.reason.bad_scheme")
    fill(ext, "", "https://example.com")
    assert not ext.add()
    fill(ext, "내 링크", "https://example.com")
    ext.group.setEditText("내 분류")
    assert ext.add()
    mine = ext.selected()
    assert mine.group == "내 분류" and ext.remove_button.isEnabled()
    ext.move(-1)
    assert ext.draft.of("link")[-2] == mine
    select(ext, "official")
    assert not ext.remove_button.isEnabled()                       # defaults are hidden, never deleted
    panel.discard_draft()
    assert not ext.dirty() and all(i.preset for i in ext.draft.items)
    fill(ext, "내 링크", "https://example.com")
    assert ext.add()
    select(ext, "official")
    fill(ext, "바꿈", "https://example.org")
    assert ext.update_item()
    answers = iter((True, False))
    monkeypatch.setattr(ep, "confirm", lambda *_: next(answers))
    ext.restore()
    assert [i.preset for i in ext.draft.items].count(False) == 1 and ext.draft.items[0] == ExtensionSet().items[0]
    select(ext, next(i.item_id for i in ext.draft.items if not i.preset))
    ext.remove()
    assert not ext.dirty()
    w.close()


def test_leaving_settings_with_unsaved_items_asks(tmp_path, monkeypatch):
    w = make_window(tmp_path)
    panel, ext = form(w, "link")
    ext.enable.setChecked(False)
    asked = []
    monkeypatch.setattr("dd_viewer.frontend.app.preferences_panel.question",
                        lambda *a, **k: asked.append(1) or QMessageBox.StandardButton.Yes)
    assert w.open_route("home").supported and asked == [1]
    assert w.home_purpose.extensions.isHidden()                    # nothing on: no space taken
    w.close()


def test_external_addon_runs_only_on_click_and_reports_failure(tmp_path, program, opened, monkeypatch):
    w = make_window(tmp_path / "app")
    panel, ext = form(w, "external")
    fill(ext, "도구", tmp_path / "none.exe")
    assert not ext.add()
    fill(ext, "도구", "\\\\server\\share\\tool.exe")
    assert not ext.add() and ext.status.text() == w.ui("alpha.extensions.reason.network_path")
    fill(ext, "도구", program)
    assert ext.add() and panel.apply_draft()
    home = w.home_purpose.extensions
    key = w.extension_service.get().of("external")[0].item_id
    w.open_route("home")
    assert key not in home.buttons                                 # registered, but the kind is still off
    panel, ext = form(w, "external")
    ext.enable.setChecked(True)
    assert panel.apply_draft()
    w.open_route("home")
    assert key in home.buttons and opened == []
    home.buttons[key].click()
    assert opened == [(str(program), [], str(program.parent))]
    monkeypatch.setattr(ep.QProcess, "startDetached", lambda *a: (False, 0))
    home.buttons[key].click()
    assert not home.status.isHidden() and str(program) in home.status.text()
    program.unlink()
    home.buttons[key].click()                                      # vanished after Home was drawn
    assert w.ui("alpha.extensions.reason.missing") in home.status.text()
    home.copy_target()
    assert QApplication.clipboard().text() == str(program)
    w.close()


def test_guides_web_and_document_only(tmp_path, program, opened):
    service = ExtensionService()
    doc = tmp_path / "guide.pdf"
    doc.write_bytes(b"%PDF")
    script = tmp_path / "x.bat"
    script.write_text("x")
    assert service.check("guide", str(doc)) is None and service.check("guide", "https://example.com/g") is None
    assert service.check("guide", str(script)) == "bad_document"
    assert service.check("guide", "file:///etc/passwd") == "bad_scheme"
    assert service.check("guide", "guide.pdf") == "bad_path" and service.check("guide", "//srv/g.pdf") == "network_path"
    w = make_window(None)
    assert ep.open_target(w, "guide", str(doc)) is None and opened[-1].endswith("guide.pdf")
    w.close()


def test_internal_addon_is_data_only(tmp_path):
    path = tmp_path / "addon.json"
    path.write_text(json.dumps(ADDON), encoding="utf-8")
    service = ExtensionService()
    assert service.check("internal", str(path)) is None
    for change, reason in (({"format_version": 2}, "addon_version"), ({"permissions": ["write_files"]}, "addon_permission"),
                           ({"permissions": []}, "addon_permission"), ({"script": "x.py"}, "addon_format"),
                           ({"buttons": [{"label": "x", "address": "https://a.com"}]}, "addon_address"),
                           ({"format": "zip"}, "addon_format"), ({"name": 3}, "addon_format")):
        with pytest.raises(AddonError) as error:
            parse_addon({**ADDON, **change})
        assert error.value.reason == reason
    bad = tmp_path / "bad.json"
    bad.write_bytes(b"\xff\x00{")
    assert service.check("internal", str(bad)) == "addon_format"
    w = make_window(tmp_path / "app")
    panel, ext = form(w, "internal")
    fill(ext, "내 애드온", path)
    assert ext.add()
    ext.enable.setChecked(True)
    assert panel.apply_draft()
    w.open_route("home")
    home = w.home_purpose.extensions
    key = next(k for k in home.buttons if isinstance(k, tuple))
    home.buttons[key].click()
    assert w.state.active_route == "favorites"
    path.write_text(json.dumps({**ADDON, "permissions": ["write_files"]}), encoding="utf-8")
    w.open_route("home")
    assert not any(isinstance(k, tuple) for k in home.buttons)     # changed file is blocked again
    w.close()


def test_off_keeps_data_and_bad_file_is_kept(tmp_path):
    service = create(tmp_path)
    mine = ExtensionItem("mine", "guide", "g", "https://example.com", shown=False, note="n")
    value = ExtensionSet((*reversed(ExtensionSet().items), mine), frozenset())
    assert service.save(value).status is ResultStatus.OK
    assert create(tmp_path).get() == value                         # order, hidden and off survive a restart
    file = tmp_path / "extensions.json"
    data = json.loads(file.read_text(encoding="utf-8"))
    data["items"] = [d for d in data["items"] if d["id"] != "wiki"]
    file.write_text(json.dumps(data), encoding="utf-8")
    assert create(tmp_path).get().items[-1].item_id == "wiki"      # new default from a later version
    file.write_text("{broken", encoding="utf-8")
    service = create(tmp_path)
    assert service.get() == ExtensionSet() and file.read_text(encoding="utf-8") == "{broken"
    assert service.save(value).status is ResultStatus.OK
    assert (tmp_path / "extensions.unreadable.json").read_text(encoding="utf-8") == "{broken"
