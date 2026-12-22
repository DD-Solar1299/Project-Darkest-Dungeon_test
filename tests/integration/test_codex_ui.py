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
