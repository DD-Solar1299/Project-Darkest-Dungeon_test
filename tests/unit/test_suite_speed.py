"""Keeps the test run fast and complete: words are looked up without rebuilding them, and split runs miss no test."""
import dd_viewer.modules as registry
from dd_viewer.frontend import ui_language
from scripts.check_test_parts import problems


def test_words_are_not_rebuilt_for_every_lookup(monkeypatch):
    built = []
    names = registry.menu_names
    monkeypatch.setattr(ui_language, "_module_tables", {})
    monkeypatch.setattr(registry, "menu_names", lambda language: built.append(language) or names(language))
    for _ in range(50):
        for language in ("koreana", "english", "ja"):
            ui_language.ui_text(language, "missing.key")
    assert sorted(built) == ["en", "ko"]


def test_parts_must_hold_every_test_once():
    good = [{"all": ["a", "b", "c"], "part": ["a", "c"]}, {"all": ["a", "b", "c"], "part": ["b"]}]
    assert problems(good, 2) == []
    assert problems(good, 3)                                                       # a part is missing
    assert problems([good[0], {**good[1], "part": []}], 2) == ["not run: b"]
    assert problems([good[0], {**good[1], "part": ["b", "c"]}], 2) == ["run twice: c"]
    assert problems([good[0], {"all": ["a", "b"], "part": ["b"]}], 2)              # parts disagree about the tests
    assert problems([{"all": [], "part": []}], 1)
