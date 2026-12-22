"""Curio screens through a real read session and the shell, offscreen."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QLabel, QPushButton, QTableWidget

from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import APP_ROUTES, create_preferences, create_read_session, module_routes
from dd_viewer.frontend.app.curio_panel import CurioPanel
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import modules
from tests.integration.test_catalog_ui import SyncBridge, register, settle
from tests.unit.test_curio import curio_files


def open_window(tmp_path, language="english"):
    session = create_read_session()
    curio_files(tmp_path / "game")
    register(session, tmp_path / "game")
    nav = RouteRegistry(enabled_routes=(*APP_ROUTES, *module_routes()), extensions=modules())
    favorites, settings = create_preferences(nav, ui_language=language)
    return session, AppShell(nav, "test", SyncBridge(session), favorites=favorites, settings_service=settings)


def shown(panel):
    return " ".join(x.text() for x in panel.detail_host.findChildren(QLabel))


def test_pages_keep_the_selected_curio_and_history(tmp_path):
    session, w = open_window(tmp_path)
    try:
        panel = w.module_panels["curio"]
        assert isinstance(panel, CurioPanel) and panel.isHidden()
        assert w.open_route("curio.viewer").supported
        settle()
        assert panel.status.text() == panel.ui("alpha.curio.pick_first")
        assert w.open_route("curio.list").supported
        settle()
        assert panel.table.rowCount() == 2 and w.catalog_panel.isHidden()
        row = next(r for r in range(2) if panel.table.item(r, 1).text() == "old_chest")
        panel.table.setCurrentCell(row, 0)
        for page, expected in (("viewer", "Ancient Chest"), ("codex", "hoarder"), ("skin", "chest_art")):
            panel.page_buttons["curio." + page].click()
            settle()
            assert w.state.active_route == "curio." + page and expected in shown(panel), page
        assert panel.findChild(QLabel, "curioImage") is not None
        w.go_back()
        settle()
        assert w.state.active_route == "curio.codex"
        link = next(b for b in panel.findChildren(QPushButton, "curioLink") if "codex.quirk" in b.property("catalogAddress"))
        link.click()
        settle()
        assert w.state.active_route == "codex.quirk" and panel.isHidden() and w.catalog_panel.detail.data_id == "hoarder"
        assert w.open_address("dd1://curio.list?tag=Food").supported
        settle()
        assert panel.table.rowCount() == 1 and panel.facets["tag"].currentData() == "Food"
        panel.reset_button.click()
        settle()
        assert panel.table.rowCount() == 2
        panel.view_button.click()
        assert panel.grid.count() == 2 and panel.views.currentWidget() is panel.grid
        assert w.open_address("dd1://curio.viewer?id=nope").supported
        settle()
        assert panel.data is None and panel.status.text()
        assert w.open_address("dd1://curio.list?id=dinner_table").supported      # link from another screen
        settle()
        assert panel.pages.currentIndex() == 1 and panel.data.data_id == "dinner_table"
        panel.page_buttons["curio.list"].click()
        settle()
        assert panel.pages.currentIndex() == 0
        assert not w.open_address("dd1://curio.list?hero=x").supported
    finally:
        w.close()
        session.close()


def test_settings_check_make_and_new(tmp_path):
    session, w = open_window(tmp_path, "koreana")
    try:
        panel = w.module_panels["curio"]
        assert w.open_address("dd1://curio.settings?id=old_chest").supported
        settle()
        form = panel.settings
        assert form.source.data_id == "old_chest" and not form.fields["id"].isEnabled()
        assert form.results.rowCount() == 4 and form.items.rowCount() == 2
        assert not form.check().ok                                   # nothing changed yet
        row = next(r for r in range(4) if form.results.item(r, 0).text() == "Loot")
        form.results.item(row, 1).setText("7")
        assert form.results.item(row, 2).text() == "70.00%"
        assert "hoarder" in form.suggestions(form.results, next(r for r in range(4) if form.results.item(r, 0).text() == "Quirk"), 3)
        assert form.check().ok and "3 → 7" in form.report.toPlainText()
        w.open_route("curio.viewer")
        settle()
        w.open_route("curio.settings")
        settle()
        assert form.results.item(row, 1).text() == "7"               # edits survive a page change
        assert not form.make_button.isEnabled()
        form.output.setText(str(tmp_path / "game" / "inside"))
        assert form.make() is None and not (tmp_path / "game" / "inside").exists()
        form.output.setText(str(tmp_path / "made"))
        form.make_button.click()
        assert (tmp_path / "made" / "curios" / "my_old_chest_curio_type_library.csv").is_file()
        form.mode.setCurrentIndex(1)
        assert form.fields["id"].isEnabled() and form.fields["id"].text() == "old_chest_new"
        form.output.setText(str(tmp_path / "made_new"))
        assert form.make()["written"] and (tmp_path / "made_new" / "curios" / "my_old_chest_new_curio_props.csv").is_file()
        form.add_row(form.items)
        assert not form.check().ok
        form.revert_button.click()
        settle()
        assert form.items.rowCount() == 2 and form.fields["id"].text() == "old_chest_new"
        for width, height in ((1280, 800), (800, 600)):
            w.resize(width, height)
            settle()
            assert not w.grab().isNull()
        assert panel.findChild(QTableWidget, "curioEditResults") is form.results
    finally:
        w.close()
        session.close()


def test_every_dynamic_text_key_exists():
    """Keys built from codes (findings, refusals, states) must be in the module's strings."""
    import re
    from pathlib import Path
    import dd_viewer
    from dd_viewer.modules import strings
    root = Path(dd_viewer.__file__).parent
    planner = (root / "backend/services/modding/curio_mod.py").read_text(encoding="utf-8")
    codes = set(re.findall(r'add\([^,()]*(?:\([^)]*\))?[^,()]*, "([a-z_0-9]+)"', planner)) - {"duplicate_"} | {
        "duplicate_kind", "duplicate_item", "duplicate_tag"}
    refusals = set(re.findall(r'return "([a-z_]+)"', (root / "backend/settings/workspace_export.py").read_text(encoding="utf-8")))
    known = set(strings("ko"))
    assert len(codes) > 20 and {f"alpha.curio.find.{c}" for c in codes} <= known
    assert {f"alpha.curio.refused.{c}" for c in refusals | {"plan_has_errors", "protected_overlap", "destination_not_empty", "unsafe_path"}} <= known
