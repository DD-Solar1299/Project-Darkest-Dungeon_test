"""Resource Manager screen: real read session + panel through a synchronous bridge, offscreen."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QLabel
from dd_viewer.bootstrap import create_read_session,create_preferences,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.resource_panel import ResourcePanel
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.components.primitives import ActionButton
from dd_viewer.modules import modules
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_catalog_ui import SyncBridge,register,settle,app  # noqa: F401
from tests.unit.test_catalog import base_fixture,put
from tests.unit.test_resource_browser import fill_base,png

ICON="panels/icons_equip/trinket/inv_trinket+sun_ring.png"


def links(panel):
    return {b.property("resourceAddress"):b for b in panel.detail_host.findChildren(ActionButton)
        if b.objectName()=="resourceLink"}


def paths(panel):
    return [panel.table.item(i,0).text() for i in range(panel.table.rowCount())]


def test_session_reads_preview_and_scope(tmp_path):
    game=tmp_path/"game"
    base_fixture(game);fill_base(game)
    session=create_read_session()
    try:
        ref=register(session,game)
        def detail(path,types=(SourceType.LOCAL_MOD,)):
            return session.execute(ReadCommand(R.MODULE_READ,query=Query("resource.detail","english",
                filters={"path":path,"source":str(ref.source_id)}),source_types=types),lambda:False)
        found=detail(ICON)
        assert found.status is ResultStatus.OK and found.data.image.status=="PNG_READY"
        assert detail(ICON,(SourceType.BASE_GAME,)).status is ResultStatus.ERROR      # source type not selected
        assert detail("audio/general.bank").data.image is None
        put(game,ICON,png(4,4,200))                                                   # changed after the scan
        assert detail(ICON).data.image.status=="STALE" and detail(ICON).data.image.png is None
    finally:
        session.close()


def test_resource_panel(tmp_path):
    game=tmp_path/"game"
    base_fixture(game);fill_base(game)
    session=create_read_session()
    register(session,game)
    bridge=SyncBridge(session)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"codex.trinket","tools.translation","tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        panel=w.module_panels["resource"]
        assert isinstance(panel,ResourcePanel) and panel.isHidden()
        assert w.open_route("tools.resource_manager").supported
        settle()
        assert not panel.isHidden() and ICON in paths(panel) and panel.page.issues_total==4
        # Leaving and returning keeps the loaded list.
        sent=len(bridge.commands)
        w.open_route("tools.translation");settle()
        middle=len(bridge.commands)
        w.go_back();settle()
        assert not panel.isHidden() and len(bridge.commands)==middle>=sent
        panel.group.setCurrentIndex(panel.group.findData("MEDIA"));settle()
        assert paths(panel)==["audio/general.bank"]
        panel.group.setCurrentIndex(0);settle()
        panel.issues.setChecked(True);settle()
        assert panel.table.rowCount()==4 and all(panel.table.item(i,4).text() for i in range(4))
        panel.issues.setChecked(False);settle()
        # Select a file: preview and a button to the screen that uses it.
        panel.table.setCurrentCell(paths(panel).index(ICON),0);settle()
        assert panel.detail.row.path==ICON and panel.detail_host.findChild(QLabel,"resourceImage") is not None
        links(panel)["dd1://codex.trinket?id=sun_ring"].click();settle()
        assert w.state.active_route=="codex.trinket" and w.catalog_panel.detail.data_id=="sun_ring"
        # Addresses: one file, a filtered list, and an undeclared parameter.
        assert w.open_address("dd1://tools.resource_manager?path=fx/hit/hit.atlas").supported;settle()
        assert panel.detail.row.path=="fx/hit/hit.atlas" and panel.detail.row.issue=="PAGE_NOT_FOUND"
        texture=next(b for a,b in links(panel).items() if "hit.png" in a)
        texture.click();settle()
        assert panel.detail.row.path=="fx/hit/hit.png"
        assert w.open_address("dd1://tools.resource_manager?q=sun_ring&group=image").supported;settle()
        assert paths(panel)==[ICON] and panel.group.currentData()=="IMAGE"
        assert not w.open_address("dd1://tools.resource_manager?hero=x").supported
        w.lang.setCurrentIndex(w.lang.findData("english"));settle()
        assert panel.table.horizontalHeaderItem(0).text()=="File"
        for width,height in ((1280,800),(800,600)):
            w.resize(width,height);settle()
    finally:
        w.close()
        session.close()
