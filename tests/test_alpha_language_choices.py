from dataclasses import replace
import pytest
from dd_viewer.shared.models.preferences import SettingsSnapshot,UI_LANGUAGE_OPTIONS
from dd_viewer.frontend.ui_language import ui_text

def test_alpha_all_ui_language_choices():
    assert len(UI_LANGUAGE_OPTIONS)==14
    for value,name in UI_LANGUAGE_OPTIONS:
        snapshot=replace(SettingsSnapshot(),ui_language=value)
        assert snapshot.game_language=="english"
        assert ui_text(value,"menu.hero")!="menu.hero"
    with pytest.raises(ValueError):
        replace(SettingsSnapshot(),game_language="ja")
    with pytest.raises(ValueError):
        replace(SettingsSnapshot(),ui_language="invalid")
