"""Monster screens offscreen: a synchronous bridge over the real service, synthetic data only."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QPushButton, QTableWidget

from dd_viewer.backend.services.modding.monster_template import MonsterTemplateService
from dd_viewer.frontend.app import monster_panel
from dd_viewer.frontend.app.monster_panel import MonsterPanel
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.shared.models.address import parse_address
from dd_viewer.shared.models.monster import ROUTES
from dd_viewer.shared.models.messages import spoken
from tests.integration.test_catalog_ui import SyncBridge, app
from tests.unit.test_monster import world  # noqa: F401  (fixture)


class Shell:
    """The part of AppShell that a screen panel uses."""
    language, applied_settings, read_panel = "english", None, None

    def __init__(self):
        self.visited = []

    def ui(self, key):
        return ui_text(self.language, key)

    def said(self, message):
        return spoken(message, self.ui)

    def open_route(self, route):
        self.open_address("dd1://" + route)

    def open_address(self, text):
        address = parse_address(text)
        self.visited.append(text)
        if address.params:
            assert self.panel.open_params(address.route_id, address.params)
        else:
            self.panel.show_route(address.route_id)


class Session:
    def __init__(self, ask):
        self.ask = ask

    def execute(self, command, cancelled):
        ids = tuple(s.ref.source_id for s in self.ask.scopes)
        return self.ask.service.read(command.query, allowed_sources=ids, scopes=self.ask.scopes)


@pytest.fixture
def panel(world):  # noqa: F811
    shell = Shell()
    shell.panel = made = MonsterPanel(shell, SyncBridge(Session(world)), MonsterTemplateService())
    made.ask = world
    yield made
    made.deleteLater()


def settle():
    for _ in range(20):
        app.processEvents()


def cells(panel, name):
    table = panel.findChild(QTableWidget, name)
    return [[table.item(r, c).text() for c in range(table.columnCount())] for r in range(table.rowCount())]


def open_page(panel, page, data_id="ghoul_king_A"):
    panel.shell.open_address(f"dd1://monster.{page}?id={data_id}")
    settle()


def test_viewer_shows_record_and_links_open_other_monsters(panel):
    panel.show_route("monster.viewer")
    settle()
    assert panel.list.count() == 5 and panel.filters["dungeon"].findData("crypts") > 0
    open_page(panel, "viewer")
    skills = cells(panel, "monsterSkills")
    assert [r[0] for r in skills] == ["wail", "call"]
    assert "Missing Effect (no definition)" in skills[0][4] and "own side" in skills[1][3]
    open_page(panel, "viewer", "skeleton_defender_A&source=" + panel.ask.mod)
    assert panel.image_label.pixmap().width() == 240
    link = next(b for b in panel.findChildren(QPushButton, "monsterLink") if "skeleton_defender_B" in b.property("monsterAddress"))
    link.click()
    settle()
    assert panel.data.row.data_id == "skeleton_defender_B"


def test_first_monster_opens_by_itself_and_sorting_keeps_it(panel):
    panel.show_route("monster.viewer")
    settle()
    settle()
    assert panel.data.row.data_id == panel.rows[0].data_id and panel.list.currentRow() == 0
    first = panel.selected
    panel.sort.setCurrentIndex(panel.sort.findData("hp"))
    panel._sorted()
    health = [monster_panel._number(dict(r.stats).get("hp")) for r in panel.rows]
    assert health == sorted(health, reverse=True) and panel.selected == first
    assert panel.rows[panel.list.currentRow()].data_id == first[0]


def test_filters_and_codex(panel):
    panel.shell.open_address("dd1://monster.codex?boss=yes")
    settle()
    assert panel.list.count() == 1 and panel.data.total == 1
    panel.filters["boss"].setCurrentIndex(0)
    panel.load_list()
    panel.group_box.setCurrentIndex(panel.group_box.findData("dungeon"))
    panel._regroup()
    settle()
    assert panel.data.group_by == "dungeon" and [g.key for g in panel.data.groups] == ["crypts"]
    panel.findChild(QTableWidget, "monsterGroupTable").cellClicked.emit(0, 0)
    settle()
    assert panel.route == "monster.viewer" and panel.data is not None


def test_build_and_skin(panel):
    open_page(panel, "build")
    assert cells(panel, "monsterEncounters")
    panel.compare_field.setText("skeleton_defender_B, ghoul_king_A")
    panel.run_compare()
    settle()
    assert "skeleton_defender_B" in [c.data_id for c in panel.data.columns]
    open_page(panel, "skin", "skeleton_defender_A&source=" + panel.ask.mod)
    assert panel.image_label.pixmap().width() == 480


def test_settings_edits_one_value_and_writes_only_after_make(panel, tmp_path):
    open_page(panel, "settings")
    form, out = panel.form, tmp_path / "out"
    row = next(i for i, v in enumerate(form["values"]) if v[2] == "hp")
    assert not form["make"].isEnabled()
    form["table"].item(row, 3).setText("77")
    panel.run_preview()
    assert "90 → 77" in form["report"].toPlainText() and form["make"].isEnabled()
    form["folder"].setText(str(panel.ask.scopes[1].root / "new"))
    panel.make()
    assert "registered source" in form["result"].text() and not (panel.ask.scopes[1].root / "new").exists()
    form["folder"].setText(str(out))
    panel.make()
    text = next(out.rglob("*.info.darkest")).read_text()
    assert ".hp 77" in text and ".hp 90" not in text
    form["table"].item(row, 3).setText("78")          # a later change needs a new preview
    assert not form["make"].isEnabled() and panel.plan is None


def test_new_monster_keeps_typing_when_art_is_read(panel, tmp_path):
    open_page(panel, "settings", "skeleton_defender_A&source=" + panel.ask.mod)
    panel.form["new"].setChecked(True)
    panel.form["id"].setText("my_guard")
    panel.form["name"].setText("Guard")
    panel.form["borrow"].setChecked(True)
    settle()
    assert panel.data.resources and panel.form["id"].text() == "my_guard" and panel.form["new"].isChecked()
    panel.shell.language = "koreana"
    panel.translate()
    assert panel.form["id"].text() == "my_guard" and panel.form["borrow"].isChecked()
    panel.form["mash"].setChecked(True)
    panel.run_preview()
    assert panel.plan.ok, panel.plan.findings
    panel.form["folder"].setText(str(tmp_path / "made"))
    panel.make()
    assert list((tmp_path / "made").rglob("*.mash.darkest")) and list((tmp_path / "made").rglob("*.png"))


def test_late_answer_does_not_replace_a_newer_page(panel):
    panel.show_route("monster.viewer")
    settle()
    panel.select("ghoul_king_A")                       # answer pending
    panel.shell.open_address("dd1://monster.settings?id=skeleton_defender_B")
    settle()
    assert panel.route == "monster.settings" and panel.data.row.data_id == "skeleton_defender_B" and panel.form
    panel.selected = None
    panel.shell.open_address("dd1://monster.build")
    settle()
    assert panel.data is None


def test_errors_are_shown_as_text(panel):
    open_page(panel, "viewer", "nobody")
    assert panel.data is None and panel.status.text() == ui_text("english", "alpha.monster.not_found")
    assert not panel.open_params("monster.viewer", (("x", "1"),))


def test_every_text_exists_in_both_languages():
    source = Path(monster_panel.__file__)
    texts = json.loads((source.parents[2] / "modules/monster.json").read_text(encoding="utf-8"))
    holes = lambda text: sorted(re.findall(r"\{\w+\}", text))  # noqa: E731
    assert texts["ko"].keys() == texts["en"].keys()
    assert all(holes(text) == holes(texts["en"][key]) for key, text in texts["ko"].items())
    used = set(re.findall(r'say\("(alpha\.monster\.[\w.+]*\w)"', source.read_text(encoding="utf-8")))
    assert used and used <= set(texts["ko"]), used - set(texts["ko"])
    assert {"alpha.monster.page." + r.partition(".")[2] for r in ROUTES} <= set(texts["ko"])


def test_menu_routes_and_list_links_in_the_real_app(tmp_path):
    """Real shell, registry, session and module discovery."""
    from dd_viewer.bootstrap import APP_ROUTES, create_read_session, create_preferences, module_routes
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.modules import modules
    from tests.integration.test_catalog_ui import register
    from tests.unit.test_monster import monsters
    session = create_read_session()
    try:
        register(session, monsters(tmp_path).root)
        navigation = RouteRegistry(enabled_routes=(*APP_ROUTES, *module_routes()), extensions=modules())
        favorites, settings = create_preferences(navigation, ui_language="koreana")
        shell = AppShell(navigation, "t", SyncBridge(session), favorites=favorites, settings_service=settings)
        screen = shell.module_panels["monster"]
        assert shell.open_address("dd1://monster.viewer?id=ghoul_king_A").supported
        settle()
        assert not screen.isHidden() and shell.catalog_panel.isHidden() and screen.data.row.data_id == "ghoul_king_A"
        assert not shell.open_address("dd1://monster.viewer?path=x").supported
        for route in ROUTES:
            assert shell.open_route(route).supported
            settle()
        assert screen.form and screen.template.extra_protected
        assert shell.open_address("dd1://monster.list?id=ghoul_king_A").supported
        settle()
        assert screen.isHidden() and not shell.catalog_panel.isHidden()
        addresses = [x.address for section in shell.catalog_panel.detail.sections for x in section.links]
        assert any(a.startswith("dd1://monster.settings?id=ghoul_king_A") for a in addresses)
        shell.close()
    finally:
        session.close()
