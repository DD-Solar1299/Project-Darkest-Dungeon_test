"""The program for people who do not use Korean: first start, fonts, Qt's own words and names without a key."""
from pathlib import Path
import runpy

import pytest
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QApplication

from dd_viewer.backend.services.common.hero_recommendations import ROWS
from dd_viewer.backend.services.texttools.desk import TextDesk
from dd_viewer.frontend.components.qt_words import use_qt_words
from dd_viewer.frontend.components.theme import FONT_FAMILIES, font_families
from dd_viewer.frontend.ui_language import LANGUAGE_IDS, UiWords, from_text, ui_text
from dd_viewer.modules import strings
from dd_viewer.shared.models.build_library import ROLES
from dd_viewer.shared.models.languages import GAME_LANGUAGE_VALUES, game_language_for, system_ui_language, translation_target
from dd_viewer.shared.models.preferences import UI_LANGUAGE_OPTIONS, SettingsSnapshot


@pytest.mark.parametrize("tags,language", (
    (["ko-KR"], "koreana"), (["en-US", "ko"], "english"), (["de-AT", "de"], "de"), (["ja_JP"], "ja"),
    (["zh-Hans-CN"], "zh-CN"), (["zh-Hant-HK"], "zh-TW"), (["zh-TW"], "zh-TW"), (["es-MX"], "es-ES"), (["pt-PT"], "pt-BR"),
    (["sv-SE", "fr-FR"], "fr"), (["sv-SE"], "english"), ([], "english")))
def test_first_start_uses_the_system_language(tags, language):
    assert system_ui_language(tags) == language
    SettingsSnapshot(ui_language=language, game_language=game_language_for(language))      # both are accepted


def test_every_program_language_reads_a_game_language():
    values = [value for value, _ in UI_LANGUAGE_OPTIONS]
    assert {game_language_for(v) for v in values} == set(GAME_LANGUAGE_VALUES)
    assert game_language_for("zh-TW") == "schinese"
    assert translation_target("english") == "koreana" and translation_target("de") == "german"


def test_fonts_start_with_those_of_the_language():
    assert font_families("ko") == FONT_FAMILIES
    assert font_families("ja")[0] == "Yu Gothic UI" and font_families("zh-CN")[0] == "Microsoft YaHei UI"
    assert font_families("ru")[0] == "Segoe UI"
    assert all(set(FONT_FAMILIES) <= set(font_families(language)) for language in LANGUAGE_IDS)


def test_qt_words_follow_the_program_language():
    app = QApplication.instance() or QApplication([])
    say = lambda: QCoreApplication.translate("QPlatformTheme", "Cancel")
    try:
        assert use_qt_words("de") and say() == "Abbrechen"
        assert use_qt_words("ja") and say() == "キャンセル"
        assert not use_qt_words("en") and say() == "Cancel"
        assert all(use_qt_words(language) for language in LANGUAGE_IDS if language != "en")
    finally:
        use_qt_words("en")
    assert app is not None


def test_names_without_a_key_are_translated():
    assert from_text("ko", "Hero skill") == "영웅 스킬"
    assert from_text("en", "영웅 스킬") == "Hero skill"
    assert from_text("german", "a mod's own name") == "a mod's own name"
    assert from_text("de", "Heroes") != "Heroes"


def test_recommendations_and_roles_have_the_approved_korean():
    for hero, row in ROWS.items():
        assert tuple(ui_text("ko", f"alpha.words.recommended.{hero}.{n}") for n in (1, 2, 3)) == row
        assert not any("가" <= c <= "힣" for n in (1, 2, 3) for c in ui_text("en", f"alpha.words.recommended.{hero}.{n}"))
    assert tuple(ui_text("ko", f"alpha.words.role.{n}") for n in range(1, len(ROLES) + 1)) == ROLES


def test_explanations_use_the_words_they_are_given():
    words = TextDesk.words(UiWords("de"))
    assert words.get("no.such.key", "x") == "x"
    assert words["alpha.texttools.ai.head"] == ui_text("de", "alpha.texttools.ai.head")
    assert TextDesk.words("koreana") == strings("ko")


def test_the_package_explains_how_to_start_in_both_languages(tmp_path):
    build = runpy.run_path(str(Path(__file__).parents[2] / "scripts" / "build_windows_gui.py"))
    build["add_start_note"](tmp_path, "0.2.0", "abc1234")
    korean, english = ((tmp_path / name).read_text(encoding="utf-8-sig") for name in ("실행방법.txt", "How to start.txt"))
    assert all("0.2.0" in text and "abc1234" in text and "DDViewer\\logs" in text for text in (korean, english))
    assert not any("가" <= c <= "힣" for c in english)
