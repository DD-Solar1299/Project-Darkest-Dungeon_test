"""Hamlet screens in the real shell, offscreen: routes, map, links, pictures and making a mod."""
import json
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PySide6.QtCore import QPointF
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import READ_ROUTES, create_preferences, create_read_session, module_routes
from dd_viewer.frontend.app.hamlet_panel import TownMap
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import modules
from dd_viewer.shared.models.hamlet import ROUTES
from tests.integration.test_catalog_ui import SyncBridge, register, settle
from tests.unit.test_hamlet import EVENTS, town


@pytest.fixture
def shell(tmp_path):
    session = create_read_session()
    town(tmp_path / "town")
    register(session, tmp_path / "town")
    nav = RouteRegistry(enabled_routes=(*READ_ROUTES, *module_routes()), extensions=modules())
    favorites, settings = create_preferences(nav, ui_language="koreana")
    window = AppShell(nav, "test", SyncBridge(session), favorites=favorites, settings_service=settings)
    window.resize(1280, 800)
    window.show()
    yield window
    window.close()
    session.close()


def button(panel, name, address=None):
    return next(b for b in panel.findChildren(type(panel.search_button), name)
                if address is None or str(b.property("hamletAddress")).startswith(address))


def test_every_hamlet_route_shows_a_record_and_hides_elsewhere(shell):
    panel = shell.module_panels["hamlet"]
    for route in ROUTES:
        assert shell.open_route(route).supported
        settle()
        assert not panel.isHidden() and panel.detail is not None and panel.detail.screen == route.split(".")[1]
        assert "alpha.hamlet" not in panel.status.text() + panel.intro.text()
    shell.open_route("home")
    assert panel.isHidden()
    assert not shell.open_address("dd1://hamlet.viewer?hero=x").supported


def test_map_click_links_and_history(shell):
    panel = shell.module_panels["hamlet"]
    assert shell.open_address("dd1://hamlet.build?kind=town&id=town").supported
    settle()
    town_map = panel.findChild(TownMap, "hamletMap")
    box = next(b for b in town_map.data.boxes if b.building_id == "tavern")
    assert town_map.box_at(town_map.rect_of(box).center()) is box
    assert town_map.box_at(QPointF(-5, -5)) is None
    town_map.chosen.emit("tavern")
    settle()
    assert panel.detail.item.data_id == "tavern" and shell.state.active_route == "hamlet.build"
    button(panel, "hamletGo", "dd1://hamlet.viewer").click()
    settle()
    assert shell.state.active_route == "hamlet.viewer" and panel.detail.item.data_id == "tavern"
    button(panel, "hamletLink", "dd1://hamlet.viewer?kind=event&id=dry_week").click()
    settle()
    assert panel.detail.item.data_id == "dry_week"
    shell.go_back()
    settle()
    assert shell.state.active_route == "hamlet.build"


def test_codex_search_and_skin_pictures(shell):
    panel = shell.module_panels["hamlet"]
    shell.open_address("dd1://hamlet.codex?kind=building&id=tavern")
    settle()
    assert len(panel.detail.sections) > 2
    panel.query.setText("한 잔")
    panel.search()
    settle()
    assert [r[0] for s in panel.detail.sections for r in s.rows] == ["str_bar_committed"]
    shell.open_address("dd1://hamlet.skin?kind=event&id=dry_week")
    settle()
    assert panel.findChildren(type(panel.status), "hamletImage")


def test_settings_edit_check_and_make(shell, tmp_path):
    panel, editor = shell.module_panels["hamlet"], shell.module_panels["hamlet"].editor
    shell.open_address("dd1://hamlet.settings?kind=event&id=dry_week")
    settle()
    row = lambda label: next(i for i, (_, f, _) in enumerate(editor.rows) if f.label == label)
    assert not editor.values.item(row("id"), 2).flags() & editor.values.item(row("id"), 2).flags().ItemIsEditable
    editor.values.item(row("base_chance"), 2).setText("lots")
    assert editor.values.item(row("base_chance"), 2).text() == "10.0" and editor.edit_note.text()
    editor.values.item(row("base_chance"), 2).setText("25")
    assert not editor.make_button.isEnabled()
    # Leaving and coming back keeps the edit.
    shell.open_address("dd1://hamlet.settings?kind=building&id=tavern")
    settle()
    shell.open_address("dd1://hamlet.settings?kind=event&id=dry_week")
    settle()
    assert editor.values.item(row("base_chance"), 2).text() == "25"
    editor.output.setText(str(tmp_path / "out"))
    assert editor.check()["ok"] and editor.make_button.isEnabled()
    editor.make_button.click()
    made = (tmp_path / "out/campaign/town_events/base.town_events.events.json").read_bytes()
    assert made == EVENTS.replace(b"10.0", b"25")
    # A new event from this one.
    editor.mode.setCurrentIndex(editor.mode.findData("copy"))
    editor.new_id.setText("wet_week")
    editor.new_id.editingFinished.emit()
    editor.values.setCurrentCell(row("requirements.hero_level_counts[1].level"), 2)
    editor.remove_button.click()
    editor.output.setText(str(tmp_path / "new"))
    editor.check()
    editor.make()
    event = json.loads((tmp_path / "new/campaign/town_events/wet_week.town_events.events.json").read_text("utf-8"))["events"][0]
    assert event["id"] == "wet_week" and event["requirements"]["hero_level_counts"] == []
    assert (tmp_path / "town/campaign/town_events/base.town_events.events.json").read_bytes() == EVENTS
    # The blank event uses the ID in its own field.
    editor.mode.setCurrentIndex(editor.mode.findData("blank"))
    assert editor.docs[0]["path"].endswith("new_event.town_events.events.json")
