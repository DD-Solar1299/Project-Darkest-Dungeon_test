"""Codex screens end to end: menu routes, session commands, panel, links and history (offscreen)."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import pytest
from dd_viewer.bootstrap import create_read_session,create_preferences,APP_ROUTES,module_routes
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import modules
from tests.integration.test_catalog_ui import SyncBridge,register,settle,app  # noqa: F401 (app keeps Qt alive)
from tests.unit.test_catalog import base_fixture
from tests.unit.test_codex_library import codex_files


@pytest.fixture(params=("english","koreana"))
def window(request,tmp_path):
    session=create_read_session()
    base_fixture(tmp_path/"game")
    codex_files(tmp_path/"game")
    register(session,tmp_path/"game")
    nav=RouteRegistry(enabled_routes=(*APP_ROUTES,*module_routes()),extensions=modules())
    fav,settings=create_preferences(nav,ui_language=request.param)
    w=AppShell(nav,"test",SyncBridge(session),favorites=fav,settings_service=settings)
    yield w
    w.close()
    session.close()


def links(panel):
    return [b for b in panel.detail_host.findChildren(type(panel.search_button)) if b.objectName()=="catalogLink"]


def test_every_codex_screen_opens_and_shows_each_record(window):
    panel=window.catalog_panel
    for name in ("skill","affliction","item","narration","journal","media"):
        assert window.open_route("codex."+name).supported,name
        settle()
        assert not panel.isHidden() and panel.list.count()>0,name
        for row in range(panel.list.count()):
            panel.list.setCurrentRow(row)
            settle()
            assert panel.detail is not None and panel.detail.data_id==panel.items[row].data_id,(name,row)
            for section in panel.detail.sections:
                for key in (section.title_key,section.note_key):
                    assert key is None or window.ui(key)!=key,key
    # The item icon is the file that exists in the source.
    window.open_address("dd1://codex.item?id=supply%3Atorch")
    settle()
    assert panel.detail.image.status=="PNG_READY"


def test_links_move_between_codex_and_other_screens(window):
    panel=window.catalog_panel
    window.open_address("dd1://codex.skill?id=hero%3Acrusader%3Asmite")
    settle()
    next(b for b in links(panel) if "Stun 1" in b.text()).click()
    settle()
    assert window.state.active_route=="codex.effect" and panel.detail.data_id=="Stun 1"
    next(b for b in links(panel) if "smite" in b.text()).click()
    settle()
    assert window.state.active_route=="codex.skill" and panel.detail.data_id=="hero:crusader:smite"


def test_settings_makes_a_mod_from_a_codex_record(window,tmp_path):
    from PySide6.QtWidgets import QPushButton
    panel,settings=window.catalog_panel,window.module_panels["codex"]
    window.open_address("dd1://codex.trinket?id=sun_ring")
    settle()
    next(b for b in links(panel) if "codex.settings" in b.property("catalogAddress")).click()
    settle();settle()
    assert window.state.active_route=="codex.settings" and not settings.isHidden() and panel.isHidden()
    assert settings.base.original_id=="sun_ring" and settings.table.rowCount()>0
    def cell(name):
        return settings.table.item(next(r for r in range(settings.table.rowCount()) if settings.table.item(r,0).text()==name),2)
    cell("price").setText("cheap")
    settle()
    assert settings.edit_status.text() and cell("price").text()=="3000"        # refused, old value back
    cell("price").setText("10")
    settle()
    assert '"price": 10' in settings.raw.toPlainText()
    cell("id").setText("moon_ring")
    settle()
    settings.name_fields[("name","english")].setText("Moon Ring")
    settings.findChild(QPushButton,"codexSetAdd").click()
    assert settings.basket_list.count()==1
    settings.start_blank()
    settings.add_draft()
    assert settings.basket_list.count()==1                                      # no ID, not added
    settings.mod_id.setText("moon")
    settings.preview()
    assert settings.plan.ok and settings.make_button.isEnabled(),settings.report.toPlainText()
    settings.folder.setText(str(tmp_path/"game"/"new"))
    settings.make()
    assert not (tmp_path/"game"/"new").exists()
    settings.folder.setText(str(tmp_path/"made"))
    settings.make()
    assert "moon_ring" in (tmp_path/"made"/"trinkets"/"moon.entries.trinkets.json").read_text(encoding="utf-8")
    assert "Moon Ring" in (tmp_path/"made"/"localization"/"moon.string_table.xml").read_text(encoding="utf-8")
    settings.basket_list.setCurrentRow(0)
    settings.edit_again()
    assert settings.name_fields[("name","english")].text()=="Moon Ring" and settings.base.original_id=="sun_ring"
    settings.remove_draft()
    assert settings.basket_list.count()==0 and not settings.make_button.isEnabled()
    for key,_ in ((k,s) for s,k in settings.texts):
        assert window.ui("alpha.codex."+key)!="alpha.codex."+key,key


def test_settings_opens_from_the_menu(window):
    assert window.open_route("codex.settings").supported
    settle()
    settings=window.module_panels["codex"]
    assert settings.choice_list.count()==1
    settings.choice_list.setCurrentRow(0)
    settings.load_selected()
    settle()
    assert settings.base.original_id=="sun_ring"
    settings.raw.setPlainText("{")
    assert settings.apply_raw() is False and settings.text!="{"


def test_settings_drafts_are_saved_and_opened_again(window,tmp_path):
    settings=window.module_panels["codex"]
    window.open_address("dd1://codex.settings?type=subtitle&id=vo_ruin")
    settle();settle()
    field=settings.name_fields[("desc","english")]
    assert field.text()=="Ruin has come\nto our family." and settings.hint.text()
    settings.save_project()
    assert not settings.storage.list()                                         # no name yet
    field.setText("Ruin has come\nonce more.")
    settings.add_draft()
    settings.type_box.setCurrentIndex(settings.type_box.findData("narration"))
    settings.start_blank()
    settings.table.setCurrentCell(next(r for r,(p,_) in enumerate(settings.rows) if p[-1]=="audio_event"),2)
    settings.copy_button.click()
    assert sum(p[-1]=="audio_event" for p,_ in settings.rows)==2
    settings.mod_id.setText("voices")
    settings.save_project()
    assert [p.name for p in settings.storage.list()]==["voices"]
    # Work after the save is not thrown away by one press.
    settings.remove_draft()
    settings.mod_title.setText("changed")
    settings.open_project()
    assert settings.mod_title.text()=="changed"
    settings.open_project()
    assert settings.mod_title.text()=="" and len(settings.basket)==1
    assert settings.base.type_id=="narration" and sum(p[-1]=="audio_event" for p,_ in settings.rows)==2
    settings.basket_list.setCurrentRow(0)
    settings.edit_again()
    assert field.text()=="Ruin has come\nonce more."
    settings.preview()
    assert settings.plan.ok,settings.report.toPlainText()
    settings.delete_project()
    assert settings.storage.list()
    settings.delete_project()
    assert not settings.storage.list() and len(settings.basket)==1
