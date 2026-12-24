"""Catalog screen (monsters/dungeons/buildings/trinkets): session commands + Qt panel, offscreen.

The worker is replaced by a synchronous in-test bridge over a real read session so the panel,
addresses and cross-links are exercised end to end without timing-sensitive threads.
"""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from types import SimpleNamespace
from uuid import uuid4
from PySide6.QtCore import QObject,Signal,QTimer
from PySide6.QtWidgets import QApplication
from dd_viewer.bootstrap import create_read_session,create_preferences,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.catalog_panel import CatalogPanel
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_catalog import base_fixture,curio_mod

app=QApplication.instance() or QApplication([])
CATALOG_ROUTES=("monster.list","dungeon.list","hamlet.list","codex.trinket","codex.quirk","codex.disease","curio.list")


class SyncBridge(QObject):
    completed=Signal(object,object)
    event=Signal(object)
    external_completed=Signal(object,object)
    aside_completed=Signal(object,object)
    accepting_aside=False
    diagnostics_changed=Signal()

    def __init__(self,session):
        super().__init__()
        self.session=session
        self.diagnostics=None
        self.accepting=True
        self.busy=False
        self.active=None
        self.cancellable=False
        self.diagnostics_available=False
        self.commands=[]

    def cancel(self,operation_id=None):
        return False

    def submit(self,command,*,external=False):
        task=SimpleNamespace(operation_id=uuid4())
        self.commands.append(command)
        result=self.session.execute(command,lambda:False)
        QTimer.singleShot(0,lambda:self.completed.emit(SimpleNamespace(task=task),result))
        return task

    def shutdown(self):
        return True


def register(session,root,source_type=SourceType.LOCAL_MOD):
    run=lambda c:session.execute(c,lambda:False)
    p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=source_type)).data
    ref=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
    assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
    return ref


def settle():
    for _ in range(5):
        app.processEvents()


def test_session_catalog_commands(tmp_path):
    session=create_read_session()
    try:
        base_fixture(tmp_path/"game")
        register(session,tmp_path/"game")
        run=lambda c:session.execute(c,lambda:False)
        listing=run(ReadCommand(R.CATALOG_LIST,query=Query("catalog.monster","english"),source_types=(SourceType.LOCAL_MOD,)))
        assert listing.status is ResultStatus.OK and {i.data_id for i in listing.data.items}=={"skeleton_defender_A","corpse_A"}
        by_id=run(ReadCommand(R.CATALOG_LIST,query=Query("catalog.dungeon","english",filters={"id":"crypts"}),source_types=(SourceType.LOCAL_MOD,)))
        assert by_id.data.name=="Ruins"
        missing=run(ReadCommand(R.CATALOG_LIST,query=Query("catalog.dungeon","english",filters={"id":"nope"}),source_types=(SourceType.LOCAL_MOD,)))
        assert missing.status is ResultStatus.ERROR
        detail=run(ReadCommand(R.CATALOG_DETAIL,query=Query("catalog.detail","english"),record_ref=listing.data.items[0].ref,
            source_types=(SourceType.LOCAL_MOD,)))
        assert detail.status is ResultStatus.OK
        # Source-type scope applies: a mod record is invisible when only the base game is selected.
        assert run(ReadCommand(R.CATALOG_LIST,query=Query("catalog.monster","english"),source_types=(SourceType.BASE_GAME,))).data.items==()
    finally:
        session.close()


def test_catalog_panel_list_detail_links_and_history(tmp_path):
    session=create_read_session()
    base_fixture(tmp_path/"game")
    register(session,tmp_path/"game")
    bridge=SyncBridge(session)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,*CATALOG_ROUTES))
    fav,settings=create_preferences(nav,ui_language="english")
    w=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        panel=w.catalog_panel
        assert isinstance(panel,CatalogPanel) and panel.isHidden()
        assert w.open_route("monster.list").supported
        settle()
        assert not panel.isHidden() and panel.list.count()==2
        assert any("Bone Defender" in panel.list.item(i).text() for i in range(panel.list.count()))
        row=next(i for i in range(panel.list.count()) if "Bone Defender" in panel.list.item(i).text())
        panel.list.setCurrentRow(row)
        settle()
        assert panel.detail is not None and panel.detail.data_id=="skeleton_defender_A"
        links=[b for b in panel.detail_host.findChildren(type(panel.search_button)) if b.objectName()=="catalogLink"]
        dungeon=next(b for b in links if b.property("catalogAddress").startswith("dd1://dungeon.list?id=crypts"))
        assert dungeon.text()=="Ruins (crypts)"
        dungeon.click()
        settle()
        assert w.state.active_route=="dungeon.list" and panel.detail.data_id=="crypts"
        w.go_back()
        settle()
        assert w.state.active_route=="monster.list"
        # Address entry: search and exact record.
        assert w.open_address("dd1://monster.list?q=corpse").supported
        settle()
        assert panel.query.text()=="corpse" and panel.list.count()==1
        assert w.open_address("dd1://hamlet.list?id=blacksmith").supported
        settle()
        # The hamlet screen module owns this route and keeps accepting the catalog address.
        town=w.module_panels["hamlet"]
        assert w.state.active_route=="hamlet.list" and town.detail.item.name=="Blacksmith" and panel.isHidden()
        assert not w.open_address("dd1://hamlet.list?hero=x").supported
        assert w.open_route("codex.trinket").supported
        settle()
        assert panel.list.count()==1 and "Sun Ring" in panel.list.item(0).text()
        for width,height in ((1280,800),(800,600)):
            w.resize(width,height)
            settle()
            assert not w.grab().isNull()
        w.open_route("home")
        assert panel.isHidden()
    finally:
        w.close()
        session.close()


def test_curio_screen_and_quick_lookup_details_open_catalog(tmp_path):
    session=create_read_session()
    base_fixture(tmp_path/"game")
    register(session,tmp_path/"game")
    register(session,curio_mod(tmp_path).root)
    bridge=SyncBridge(session)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,*CATALOG_ROUTES))
    fav,settings=create_preferences(nav,ui_language="english")
    w=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        panel=w.catalog_panel
        assert w.open_address("dd1://curio.list?id=discarded_pack").supported
        settle()
        # The curio screen module owns curio.list; ?id= links still show that curio.
        curio=w.module_panels["curio"]
        assert w.state.active_route=="curio.list" and curio.data.name=="Discarded Pack" and panel.isHidden()
        # A trinket in two sources (both registered as local mods here, so no base comparison);
        # the source with the icon file shows it.
        icons=0
        listing=session.execute(ReadCommand(R.CATALOG_LIST,query=Query("catalog.trinket","english"),
            source_types=(SourceType.LOCAL_MOD,)),lambda:False).data
        hits=[SimpleNamespace(record_ref=i.ref,display_name=i.name,stale=False) for i in listing.items]
        w.show_quick_lookup()
        quick=w.quick_window
        quick.show_hits(hits)
        for row,item in enumerate(listing.items):
            quick.results.setCurrentRow(row)
            result=quick.open_details()
            settle()
            assert result.supported and w.state.active_route=="codex.trinket"
            assert panel.detail.ref==item.ref
            if panel.detail.image is not None and panel.detail.image.status=="PNG_READY":
                assert panel.detail_host.findChild(type(panel.status),"catalogIcon") is not None
                icons+=1
        assert len(listing.items)==2 and icons==1
        quick.close()
    finally:
        w.close()
        session.close()


def test_translation_tool_table_filter_and_viewer_link(tmp_path):
    from dd_viewer.frontend.app.translation_panel import TranslationPanel
    from tests.unit.test_translation import LOC
    from tests.unit.test_catalog import put
    session=create_read_session()
    base_fixture(tmp_path/"game")
    put(tmp_path/"game","localization/test.string_table.xml",LOC)
    register(session,tmp_path/"game")
    bridge=SyncBridge(session)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,*CATALOG_ROUTES,"tools.translation"))
    fav,settings=create_preferences(nav,ui_language="english")
    w=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        panel=w.translation_panel
        assert isinstance(panel,TranslationPanel) and panel.isHidden()
        assert w.open_route("tools.translation").supported
        settle()
        assert not panel.isHidden() and panel.page is not None
        keys=[panel.table.item(i,0).text() for i in range(panel.table.rowCount())]
        assert "str_monstername_skeleton_defender_A" in keys and "bark [2/2]" in keys
        assert "translated" in panel.status.text()
        panel.status_filter.setCurrentIndex(panel.status_filter.findData("MISSING"))
        settle()
        missing=[panel.table.item(i,0).text() for i in range(panel.table.rowCount())]
        assert "only_en" in missing and "skill_desc" not in missing
        assert {panel.table.item(i,3).text() for i in range(panel.table.rowCount())}=={"Missing"}
        panel.status_filter.setCurrentIndex(panel.status_filter.findData("ALL"))
        panel.query.setText("Bone")
        panel.run_search()
        settle()
        assert panel.table.rowCount()==2     # same key in two files of one source = two rows
        row=next(i for i,r in enumerate(panel.page.rows) if r.file_path.endswith("test.string_table.xml"))
        panel.table.setCurrentCell(row,0)
        settle()
        assert panel.detail_target.toPlainText()=="해골 방패병" and not panel.link_button.isHidden()
        panel.link_button.click()
        settle()
        assert w.state.active_route=="monster.list" and w.catalog_panel.detail.data_id=="skeleton_defender_A"
        assert panel.isHidden()
        w.go_back()
        settle()
        assert w.state.active_route=="tools.translation" and not panel.isHidden()
        for width,height in ((1280,800),(800,600)):
            w.resize(width,height);settle()
            assert not w.grab().isNull()
    finally:
        w.close()
        session.close()
