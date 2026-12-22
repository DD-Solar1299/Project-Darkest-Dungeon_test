"""Dungeon screens in the real shell, offscreen: routes, shared selection, links and the mod maker."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import pytest
from PySide6.QtWidgets import QListWidget
from dd_viewer.bootstrap import create_read_session,create_preferences,APP_ROUTES,module_routes
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import modules
from tests.integration.test_catalog_ui import SyncBridge,register,settle
from tests.unit.test_catalog import base_fixture
from tests.unit.test_dungeon import dungeon_files,png


@pytest.fixture
def shell(tmp_path):
    root=tmp_path/"game"
    base_fixture(root)
    dungeon_files(root)
    session=create_read_session()
    register(session,root)
    nav=RouteRegistry(enabled_routes=(*APP_ROUTES,*module_routes()),extensions=modules())
    favorites,settings=create_preferences(nav,ui_language="koreana")
    window=AppShell(nav,"test",SyncBridge(session),favorites=favorites,settings_service=settings)
    window.source_root=root
    yield window
    window.close()
    session.close()


def open_(window,address):
    assert window.open_address(address).supported
    settle()
    return window.module_panels["dungeon"]


def test_five_screens_share_the_selected_dungeon(shell):
    panel=open_(shell,"dd1://dungeon.viewer?id=crypts")
    assert not panel.isHidden() and panel.page.view=="viewer" and panel.pick.count()==1
    assert panel.findChild(QListWidget) is not None and panel.cards.count()==3
    for view in ("build","codex","skin","settings"):
        panel.view_buttons[view].click()
        settle()
        assert shell.state.active_route=="dungeon."+view and panel.page.view==view and panel.page.dungeon_id=="crypts"
        assert [v for v,h in panel.hosts.items() if not h.isHidden()]==[view]
    shell.open_route("home")
    assert panel.isHidden()


def test_filter_difficulty_and_monster_link(shell):
    panel=open_(shell,"dd1://dungeon.build?id=crypts")
    table=panel.tables["build"]["encounters"]
    assert table.grid.rowCount()==6
    panel.level.setCurrentIndex(panel.level.findData("1"))
    assert table.grid.rowCount()==3
    panel.filter.setText("복도")
    assert table.grid.rowCount()==1
    table.grid.selectRow(0)
    assert "1번째 줄" in table.place.text()
    table.open_first()
    settle()
    assert shell.state.active_route=="monster.list"


def test_list_detail_opens_the_dungeon_screens(shell):
    shell.open_address("dd1://dungeon.list?id=crypts")
    settle()
    links=[l for s in shell.catalog_panel.detail.sections if s.title_key=="alpha.dungeon.open_in" for l in s.links]
    assert len(links)==5
    shell.open_address(links[3].address)
    settle()
    assert shell.state.active_route=="dungeon.skin"


def test_missing_dungeon_says_so(shell):
    panel=open_(shell,"dd1://dungeon.viewer?id=nope")
    assert panel.status.text()==panel.ui("alpha.dungeon.not_found")
    panel=open_(shell,"dd1://dungeon.viewer?id=crypts")
    assert panel.page.dungeon_id=="crypts" and panel.status.text().startswith("crypts")


def test_make_a_mod_from_the_screen(shell,tmp_path):
    panel=open_(shell,"dd1://dungeon.skin?id=crypts")
    good,bad=tmp_path/"good.png",tmp_path/"bad.png"
    good.write_bytes(png(8,4,200));bad.write_bytes(png(5,5))
    assert not panel.stage_image(str(bad)) and "8×4" in panel.skin_status.text()
    assert panel.stage_image(str(good))
    panel=open_(shell,"dd1://dungeon.settings?id=crypts")
    assert len(panel.edits)==1
    panel.rows_table.grid.selectRow(0)
    assert panel.member_values()==panel.rows_table.current().key.split()
    panel.weight.setText("7")
    assert panel.change_row() and panel.add_row()
    panel.members[0].setEditText("nobody_A")
    assert not panel.add_row() and "nobody_A" in panel.edit_status.text()
    row=next(i for i,r in enumerate(panel.values_table.rows) if r.cells[2]=="4500")
    panel.values_table.grid.selectRow(row)
    panel.value.setText("9000")
    assert panel.change_value() and len(panel.edits)==4
    assert panel.make_mod() is None and panel.make_status.text()==panel.ui("alpha.dungeon.set.need_output")
    panel.mod_id.setText("my_mod")
    panel.output.setText(str(shell.source_root))
    assert panel.preview_mod().ok
    assert panel.make_mod() is None and panel.ui("alpha.dungeon.refused.source_or_program_folder") in panel.make_status.text()
    panel.output.setText(str(tmp_path/"out"))
    assert panel.make_mod()
    made=tmp_path/"out"/"my_mod"
    assert (made/"dungeons/crypts/crypts.corridor_bg.png").read_bytes()==good.read_bytes()
    assert b".chance 7 " in (made/"dungeons/crypts").glob("my_mod.*.mash.darkest").__next__().read_bytes()
    assert b"9000" in (made/"campaign/quest/quest.plot_quests.json").read_bytes()
    assert not (shell.source_root/"my_mod").exists()


def test_language_change_retranslates(shell):
    panel=open_(shell,"dd1://dungeon.settings?id=crypts")
    shell.language="english"
    panel.translate()
    assert panel.make_button.text()=="Make the mod" and panel.kind.itemText(0)=="Hall"


def test_every_panel_text_key_exists():
    """Constant keys, and the prefixes keys are built from, are in the dungeon string file."""
    import re
    from pathlib import Path
    import dd_viewer.frontend.app.dungeon_panel as module
    from dd_viewer.modules import strings
    source=Path(module.__file__).read_text(encoding="utf-8")
    keys=set(strings("ko"))
    used=set(re.findall(r'"(alpha\.dungeon\.[a-z0-9_.]+)"',source))
    assert used and all(k in keys or any(x.startswith(k) for x in keys) for k in used)
    for view,names in module.TABLES.items():
        assert all("alpha.dungeon.table."+n in keys for n in names)
