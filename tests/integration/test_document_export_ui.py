"""Document Export through the real window: list, preview, files, and what other screens hand over."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import re
from pathlib import Path
import pytest
from PySide6.QtCore import Qt
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import APP_ROUTES, create_preferences, create_read_session, module_routes
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import modules, strings
from dd_viewer.shared.models.document_export import BuiltEntry, DocSection, DocumentData, DocumentFormat, DocumentType
from tests.integration.test_catalog_ui import SyncBridge, app, register, settle  # noqa: F401 (app keeps Qt alive)
from tests.unit.test_catalog import base_fixture, put
from tests.unit.test_combat_simulation import HERO
from tests.unit.test_document_export import png


@pytest.fixture
def window(tmp_path):
    session = create_read_session(app_root=tmp_path / "app")
    base_fixture(tmp_path / "game")
    put(tmp_path / "game", "heroes/crusader/crusader.info.darkest", HERO)
    put(tmp_path / "game", "heroes/crusader/crusader_A/crusader_portrait_roster.png", png(85, 85))
    register(session, tmp_path / "game")
    nav = RouteRegistry(enabled_routes=(*APP_ROUTES, *module_routes()), extensions=modules())
    favorites, settings = create_preferences(nav, ui_language="koreana")
    window = AppShell(nav, "test", SyncBridge(session), favorites=favorites, settings_service=settings)
    yield window
    window.close()
    session.close()


def finish(panel):
    settle()                            # the read, then the worker, then its answer
    panel.pool.waitForDone()
    settle()


def pick(box, value):
    box.setCurrentIndex(box.findData(getattr(value, "value", value)))
    box.activated.emit(box.currentIndex())
    settle()


def test_hero_document_from_list_to_file(window, tmp_path):
    assert window.open_address("dd1://tools.document_export").supported
    settle()
    panel = window.module_panels["document"]
    panel.folder = str(tmp_path)
    assert not panel.isHidden() and panel.list.count() == 1 and not panel.make_button.isEnabled()
    panel.all_button.click()
    pick(panel.language, "koreana")
    assert panel.chosen() and panel.title.text() == "영웅 공략집"         # the choice stays when the names are read again
    panel.preview_button.click()
    settle()
    text = panel.preview.toPlainText()
    assert "smite (Lv 2): 종류 근접 · 명중 90% · 피해 0% · 치명타 1% · 사용 위치 1·2열 · 대상 위치 적 1·2열 중 하나" in text and "[장비 단계별 수치]" in text
    assert not re.search(r"alpha\.", text) and not list(tmp_path.glob("*.*"))
    for fmt in DocumentFormat:
        pick(panel.format, fmt)
        panel.make_button.click()
        finish(panel)
        assert panel.made_path and Path(panel.made_path).suffix == "." + fmt.value and Path(panel.made_path).stat().st_size > 200, panel.status.text()
        assert panel.made_path in panel.status.text() and panel.open_button.isEnabled()
    panel.folder = str(tmp_path / "game")                               # the registered source itself
    panel.make_button.click()
    finish(panel)
    assert panel.made_path is None and "등록한 자료" in panel.status.text()


def test_every_category_and_type_reads_in_both_languages(window):
    window.open_address("dd1://tools.document_export")
    settle()
    panel = window.module_panels["document"]
    made = 0
    for language in ("english", "koreana"):
        pick(panel.language, language)
        for i in range(panel.category.count()):
            pick(panel.category, panel.category.itemData(i))
            panel.all_button.click()
            for kind in DocumentType:
                pick(panel.kind, kind)
                if panel.preview_button.isEnabled():
                    panel.preview.clear()
                    panel.preview_button.click()
                    settle()
                    text = panel.preview.toPlainText()
                    assert "alpha." not in text + panel.status.text() + panel.title.text() and (text or kind in (DocumentType.COMPARE, DocumentType.CHECK))
                    made += bool(text)
    assert made > 20


def test_catalog_button_opens_the_same_record(window):
    window.open_address("dd1://monster.list?id=skeleton_defender_A")
    settle()
    window.open_address("dd1://codex.trinket?id=sun_ring")
    settle()
    window.catalog_panel.detail_host.findChildren(type(window.catalog_panel.search_button), "documentLink")[-1].click()
    settle()
    panel = window.module_panels["document"]
    assert window.state.active_route == "tools.document_export" and panel.category.currentData() == "trinket"
    assert [data_id for _, data_id in panel.chosen()] == ["sun_ring"]


def test_report_becomes_a_document_and_can_be_left(window, tmp_path):
    window.open_address("dd1://analysis.reports")
    settle()
    reports = window.module_panels["analysis_reports"]
    assert not reports.document_button.isEnabled()
    reports.make_button.click()
    settle()
    reports.document_button.click()
    settle()
    panel = window.module_panels["document"]
    assert window.state.active_route == "tools.document_export" and panel.chooser.isHidden() and panel.report.entries
    panel.folder = str(tmp_path)
    for fmt in DocumentFormat:
        pick(panel.format, fmt)
        panel.make_button.click()
        finish(panel)
        assert panel.made_path and Path(panel.made_path).exists(), panel.status.text()
    panel.back_button.click()
    settle()
    assert not panel.chooser.isHidden() and panel.list.count() == 1


def test_strings_are_complete():
    ko, en = ({k for k in strings(language) if k.startswith("alpha.document.")} for language in ("ko", "en"))
    assert ko == en and len(ko) > 100


@pytest.mark.parametrize("address, category, data_id", (
    ("dd1://monster.viewer?id=skeleton_defender_A", "monster", "skeleton_defender_A"), ("dd1://dungeon.viewer?id=crypts", "dungeon", "crypts"),
    ("dd1://hamlet.viewer?kind=event&id=dry_week", "event", "dry_week"), ("dd1://hamlet.viewer?kind=town&id=town", "town", "town"),
    ("dd1://curio.viewer?id=old_chest", "curio", "old_chest")))
def test_viewers_hand_their_record_over(tmp_path, address, category, data_id):
    from tests.unit.test_curio import curio_files
    from tests.unit.test_dungeon import dungeon_files
    from tests.unit.test_hamlet import town
    session = create_read_session(app_root=tmp_path / "app")
    game = tmp_path / "game"
    base_fixture(game)
    for write in (curio_files, dungeon_files, town):
        write(game)
    register(session, game)
    nav = RouteRegistry(enabled_routes=(*APP_ROUTES, *module_routes()), extensions=modules())
    favorites, settings = create_preferences(nav, ui_language="koreana")
    window = AppShell(nav, "test", SyncBridge(session), favorites=favorites, settings_service=settings)
    try:
        assert window.open_address(address).supported
        settle()
        settle()
        owner = window.module_panels[window.module_for_route(window.state.active_route).module_id]
        owner.findChildren(object, "documentLink")[-1].click()
        settle()
        panel = window.module_panels["document"]
        assert window.state.active_route == "tools.document_export" and panel.category.currentData() == category
        assert [i for _, i in panel.chosen()] == [data_id]
        panel.preview_button.click()
        settle()
        assert panel.preview.toPlainText() and "alpha." not in panel.preview.toPlainText()
    finally:
        window.close()
        session.close()


def test_documents_go_to_downloads_unless_that_is_not_possible(window, tmp_path):
    window.open_address("dd1://tools.document_export")
    settle()
    panel = window.module_panels["document"]
    downloads = tmp_path / "Downloads"
    (downloads / "DD Viewer").mkdir(parents=True)
    panel.service.downloads, panel.service.root = downloads, tmp_path / "app" / "exports"
    panel.service.forbidden = (downloads / "DD Viewer",)        # the program itself was unpacked there
    panel.all_button.click()
    pick(panel.format, DocumentFormat.TXT)
    panel.render()
    assert str(downloads) in panel.target.text() and "다운로드 폴더" in panel.target.text()
    panel.make_button.click()
    finish(panel)
    assert Path(panel.made_path).parent == downloads, panel.status.text()
    panel.service.downloads = tmp_path / "gone"
    panel.render()
    assert "내보내기 폴더" in panel.target.text()
    panel.make_button.click()
    finish(panel)
    assert Path(panel.made_path).parent == panel.service.root


def test_facts_become_tables_and_comparisons_show_only_what_differs(window):
    window.open_address("dd1://tools.document_export")
    settle()
    panel = window.module_panels["document"]
    pick(panel.language, "koreana")
    rows = (("weapon 1", "atk 0% · dmg 6 12 → atk 0% · dmg 7 13"), ("smite Lv 1", "launch 12 · move 0 1 → launch 34 · move 1 0"))
    facts = (("가", "atk 90% · target ~12"), ("나", "heal 2 2 · target @1234 · effect Stun 1, Mark"), ("다", "target ?34"))
    entry = BuiltEntry("영웅", "OK", "x", "local_mod", "", (DocSection("alpha.catalog.section.compare_base", rows),
        DocSection("alpha.document.section.combat_skills", facts), DocSection("alpha.document.section.hero_stats", (("DMG", "6 12"), ("Stun", "40%")))))
    made = panel.document(DocumentData("hero", DocumentType.GUIDE, (entry,), (("local_mod", "x"),), 1)).entries[0]
    compare, skills, stats = made.sections
    assert compare.grid == (("항목", "원본 게임", "이 출처"), (("무기 단계 1", "피해 6~12", "피해 7~13"),
        ("smite Lv 1", "사용 위치 1·2열 · 이동 앞으로 1", "사용 위치 3·4열 · 이동 뒤로 1")))
    assert skills.grid == (("스킬", "명중", "회복", "대상 위치", "효과"), (("가", "90%", "", "적 1·2열 전체", ""),
        ("나", "", "2", "아군 1·2·3·4열 중 하나", "Stun 1, Mark"), ("다", "", "", "적 3·4열 중 무작위", "")))
    assert stats.rows == (("피해", "6~12"), ("기절 저항", "40%")) and not stats.grid
