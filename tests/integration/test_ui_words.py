"""Program language file and single phrases (Settings > Language), Qt offscreen, synthetic files only."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import json
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

import dd_viewer.frontend.app.words_panel as wp
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.settings.preferences import SessionPreferencesStorage
from dd_viewer.bootstrap import READ_ROUTES, create_preferences
from dd_viewer.frontend import ui_language
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.shared.models.preferences import SettingsSnapshot
from dd_viewer.shared.models.ui_words import WordsError, parse_words, word_problem, words_json

app = QApplication.instance() or QApplication([])
APPLY = "common.apply"
COUNT = "alpha.words.count"


@pytest.fixture(autouse=True)
def clean():
    yield
    for language in ui_language.LANGUAGE_IDS:
        ui_language.set_user_words(language, {})


def make(root, language="ja"):
    nav = RouteRegistry(enabled_routes=(*READ_ROUTES, "favorites"))
    favorites, settings = create_preferences(nav, storage=SessionPreferencesStorage(SettingsSnapshot(ui_language=language)))
    window = AppShell(nav, "test", None, favorites=favorites, settings_service=settings, app_data_root=root)
    window.open_route("settings")
    panel = window.preference_panel
    panel.sections.setCurrentIndex(panel.sections.findData("CFG-03"))
    return window, panel.words


def pick(words, key):
    words.only_empty.setChecked(False)
    words.filter.setText(ui_language.english_words()[key])
    for row in range(words.list.count()):
        if words.list.item(row).data(256) == key:
            words.list.setCurrentRow(row)
            return
    raise AssertionError(key)


@pytest.mark.parametrize("text,english,problem", [
    ("열기", "Open", None), ("{n}개", "{n} items", None), ("개", "{n} items", "fields"),
    ("{n.__class__}", "{n} items", "fields"), ("{n!r}", "{n} items", "fields"), ("{n:>99999999}", "{n} items", "fields"),
    ("{x}", "Open", "fields"), ("a{", "Open", "fields"), ("", "Open", "text"), ("  ", "Open", "text"),
    ("a\x07", "Open", "text"), ("a\u202e", "Open", "text"), ("가\n나", "Open", None), ("가" * 4001, "Open", "text"), (3, "Open", "text")])
def test_a_wording_keeps_the_fields_of_the_original(text, english, problem):
    assert word_problem(text, english) == problem


def test_a_file_is_read_entry_by_entry():
    english = {"a": "Open", "b": "{n} items", "c": "Close"}
    data = words_json("ja", {"a": "開く", "b": "件", "c": ""}, english)
    data["words"].update(zzz={"english": "", "text": "x"}, c="閉じる", a={"english": "Open", "text": ""})
    found = parse_words(data, english, ("ja",))
    assert found.words == {"c": "閉じる"} and found.empty == 1
    assert dict(found.skipped) == {"b": "fields", "zzz": "unknown"}


@pytest.mark.parametrize("change,reason", [({"format": "x"}, "format"), ({"version": 2}, "version"), ({"version": True}, "version"),
                                           ({"language": "xx"}, "language"), ({"words": []}, "format")])
def test_other_files_are_refused(change, reason):
    with pytest.raises(WordsError) as error:
        parse_words({**words_json("ja", {}, {}), **change}, {}, ("ja",))
    assert error.value.reason == reason


def test_every_shipped_wording_passes_the_same_check():
    english = ui_language.english_words()
    for language in ui_language.LANGUAGE_IDS:
        bad = {k: v for k, v in ui_language._more(language).items() if k not in english or word_problem(v, english[k])}
        assert not bad, (language, list(bad.items())[:5])


def test_one_phrase_changes_at_once_and_is_kept(tmp_path):
    window, words = make(tmp_path)
    pick(words, APPLY)
    before = window.ui(APPLY)
    words.text.setPlainText("これを使う")
    words.keep()
    assert window.preference_panel.apply_button.text() == "これを使う"
    assert window.ui(APPLY) == "これを使う" and words.back_button.isEnabled()
    window.close()
    ui_language.set_user_words("ja", {})
    window, words = make(tmp_path)
    assert window.ui(APPLY) == "これを使う"
    pick(words, APPLY)
    words.put_back()
    assert window.ui(APPLY) == before and not words.clear_button.isEnabled()


def test_a_phrase_without_its_fields_is_not_kept(tmp_path):
    window, words = make(tmp_path)
    pick(words, COUNT)
    words.text.setPlainText("数")
    words.keep()
    assert words.status.text() == window.ui("alpha.words.bad_fields") and not (tmp_path / "ui_words").exists()


def test_file_goes_out_with_english_and_comes_back(tmp_path):
    out = tmp_path / "out"
    window, words = make(tmp_path / "app")
    words.save_file(out)
    path = next(out.iterdir())
    data = json.loads(path.read_text(encoding="utf-8"))
    assert set(data["words"]) == set(ui_language.english_words())
    assert data["words"][APPLY]["english"] == "Apply"
    data["words"][APPLY]["text"] = "使う"
    data["words"][COUNT]["text"] = "x"
    path.write_text(json.dumps(data), encoding="utf-8")
    words.open_file(path)
    assert window.ui(APPLY) == "使う" and COUNT in words.status.text()
    assert ui_language.user_words("ja") == {APPLY: "使う"}        # untouched phrases follow later versions
    saved = (tmp_path / "app/ui_words/ja.json").read_bytes()
    path.write_text("{", encoding="utf-8")
    words.open_file(path)
    assert words.status.text() == window.ui("alpha.words.file_format")
    assert (tmp_path / "app/ui_words/ja.json").read_bytes() == saved


def test_only_empty_phrases_can_be_handed_out(tmp_path, monkeypatch):
    monkeypatch.setattr(ui_language, "shipped_words", lambda language: {k: "x" for k in ui_language.english_words() if k != APPLY})
    window, words = make(tmp_path / "app")
    words.only_empty.setChecked(True)
    words.save_file(tmp_path / "out")
    data = json.loads(next((tmp_path / "out").iterdir()).read_text(encoding="utf-8"))
    assert data["words"] == {APPLY: {"english": "Apply", "text": ""}}


def test_clearing_asks_first(tmp_path, monkeypatch):
    window, words = make(tmp_path)
    pick(words, APPLY)
    words.text.setPlainText("使う")
    words.keep()
    monkeypatch.setattr(wp, "confirm", lambda *a: False)
    words.clear()
    assert ui_language.user_words("ja")
    monkeypatch.setattr(wp, "confirm", lambda *a: True)
    words.clear()
    assert not ui_language.user_words("ja") and window.ui(APPLY) != "使う"


def test_a_damaged_app_copy_is_left_alone(tmp_path):
    (tmp_path / "ui_words").mkdir()
    (tmp_path / "ui_words/ja.json").write_text("[", encoding="utf-8")
    window, words = make(tmp_path)
    assert not ui_language.user_words("ja") and (tmp_path / "ui_words/ja.json").read_text() == "["


def test_every_language_shows_the_form(tmp_path):
    window, words = make(None)
    for index in range(window.lang.count()):
        window.lang.setCurrentIndex(index)
        assert "{" not in words.count.text() and words.save_button.text()


def test_menu_names_of_new_screens_are_translated():
    from dd_viewer.modules import menu_names
    names = menu_names("en")
    assert names["menu.analysis"] == "Analysis & Research"
    for language in ui_language.LANGUAGE_IDS:
        assert set(names) <= set(ui_language.shipped_words(language)), language
    assert ui_language.ui_text("de", "menu.analysis") == "Analyse und Forschung"
    assert ui_language.ui_text("koreana", "menu.analysis") == "분석 및 연구"
