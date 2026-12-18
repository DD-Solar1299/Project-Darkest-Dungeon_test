"""Draft-only V3 native review checks. No service calls or product feature activation."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "review" / "v3-alpha"


@pytest.fixture(scope="module")
def review():
    sys.path.insert(0, str(ROOT))
    try:
        import review_state
        yield review_state
    finally:
        sys.path.remove(str(ROOT))


@pytest.fixture(scope="module")
def data(review):
    return review.ReviewData.load(ROOT)


def test_inventory_and_catalogs(data):
    assert len(data.routes) == 55
    assert len(data.config["groups"]) == 10
    assert len(data.specs["internalViews"]) == 30
    assert len(data.catalogs) == 14
    assert len(data.specs["usedKeys"]) == 182
    assert len(data.specs["delta"]) == 163
    for locale, doc in data.catalogs.items():
        for key in data.specs["usedKeys"]:
            assert data.text(key, locale) == doc["keys"][key]
        for key, item in data.specs["delta"].items():
            assert data.text(key, locale) == item["ko" if locale in ("ko", "ko-x-project") else "en"]
    assert data.text("unlisted.review.key", "ko") == "unlisted.review.key"


def test_scope_generation_and_stale_response(review, data):
    state = review.ReviewSession(data)
    old = state.issue_read_stamp()
    state.open_scope()
    state.change_source(1, False)
    assert state.scope == (0, 1, 2, 3)
    state.cancel_scope()
    assert state.accepts(old)
    state.open_scope()
    for index in range(4):
        state.change_source(index, False)
    assert state.apply_scope()
    assert state.scope == ()
    assert not state.accepts(old)
    current = state.issue_read_stamp()
    assert state.accepts(current)
    state.open_scope()
    assert not state.apply_scope()
    assert state.accepts(current)
    assert not state.accepts(state.issue_read_stamp().__class__("hero.list", state.generation, state.ordinal))
    assert not state.accepts(current)


def test_navigation_state_and_capability(review, data):
    state = review.ReviewSession(data)
    assert state.navigate("hero.list")
    state.view().mode = "horizontal"
    old = state.issue_read_stamp()
    assert state.navigate("hero.viewer")
    assert not state.accepts(old)
    assert not state.navigate("hero.viewer")
    assert not state.navigate("not-a-route")
    assert state.back()
    assert state.route == "hero.list"
    assert state.view().mode == "horizontal"
    for r in data.routes:
        assert not state.service_supported(r, "read")
        assert not state.service_supported(r, "commit")
    for i in range(110):
        state.navigate("hero.viewer" if i % 2 == 0 else "hero.list")
    assert len(state.history) == 100


def test_hover_pin_and_preferences(review, data):
    state = review.ReviewSession(data)
    state.enter("data")
    assert state.expanded("data")
    state.toggle_group("data")
    state.leave("data")
    assert state.expanded("data")
    state.toggle_group("data")
    state.enter("data")
    assert not state.expanded("data")
    state.leave("data")
    state.enter("data")
    assert state.expanded("data")
    state.set_width(800)
    assert not state.expanded("data")
    state.set_width(1280)
    assert state.expanded("hero")
    draft = state.open_preferences()
    draft["scale"] = 150
    draft["theme"] = "light"
    state.navigate("hero.list")
    assert state.open_preferences() is draft
    state.cancel_preferences()
    assert state.scale == 100 and state.theme == "dark"
    state.open_preferences()["scale"] = 120
    state.apply_preferences()
    assert state.scale == 120 and state.preferences_draft is None
    game = state.game_locale
    state.set_preferences("ja", game, "system", 100)
    assert state.game_locale == game
    with pytest.raises(ValueError):
        state.set_preferences("en", game, "system", 155)


def test_native_qt_routes_and_tabs(review, data, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QCoreApplication, QEvent
    import native_review
    app = QApplication.instance() or QApplication([])
    win = native_review.ReviewWindow(data)
    try:
        win.show()
        assert len(win.groups) == 10
        for route in data.routes:
            win.navigate(route)
            assert win.state.route == route
            spec = data.specs["screens"][route]
            assert win.tabs.count() == len(spec["tabs"])
            for i, tab in enumerate(spec["tabs"]):
                win.tabs.setCurrentIndex(i)
                assert win.state.view().tab == tab.get("subview", tab["title"])
            app.processEvents()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        win.navigate("settings")
        assert win.tabs.count() == 13
        for locale in data.catalogs:
            win.select_language(locale)
            assert win.state.locale == locale
            assert win.route_title.text() == data.text("menu.settings", locale)
            app.processEvents()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        win.navigate("hero.skin")
        win.resize(800, 600)
        app.processEvents()
        assert win.state.collapsed
        assert win.sidebar.width() == 56
        win.resize(1280, 800)
        app.processEvents()
        assert not win.state.collapsed
        assert win.sidebar.width() == 240
        assert win.records.text().endswith("—")
    finally:
        win.state.cancel_preferences()
        win.close()
        win.deleteLater()
        app.processEvents()
