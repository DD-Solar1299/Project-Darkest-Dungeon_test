"""Resource Manager screen: real read session + panel through a synchronous bridge, offscreen."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import QPoint,QRect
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
        assert not panel.isHidden() and not panel.gallery.isHidden() and panel.browser.isHidden()      # pictures first
        panel.tabs.setCurrentIndex(panel.tabs.findData(""));settle()
        assert panel.gallery.isHidden() and ICON in paths(panel) and panel.page.issues_total==4
        # Leaving and returning keeps the loaded list.
        lists=lambda:sum(c.operation is R.MODULE_READ for c in bridge.commands)
        sent=lists()
        w.open_route("codex.trinket");settle()
        middle=lists()
        w.go_back();settle()
        assert not panel.isHidden() and lists()==middle==sent
        panel.group.setCurrentIndex(panel.group.findData("MEDIA"));settle()
        assert paths(panel)==["audio/general.bank"]
        panel.group.setCurrentIndex(0);settle()
        panel.category.setCurrentIndex(panel.category.findData("hero"));settle()
        assert panel.table.rowCount() and all(p.startswith("heroes/") for p in paths(panel))
        panel.category.setCurrentIndex(0);settle()
        assert [panel.category.itemData(i) for i in range(7)]==[None,"hero","monster","curio","dungeon","hamlet","codex"]
        assert panel.source.minimumWidth()>=300 and panel.source.view().minimumWidth()>=panel.source.view().sizeHintForColumn(0)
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


def test_play_a_video(tmp_path):
    from PySide6.QtTest import QTest
    from tests._media_sample import OGV
    def wait(done):
        for _ in range(500):
            if done():
                return True
            QTest.qWait(20)
        return False
    game=tmp_path/"game"
    base_fixture(game);fill_base(game)
    put(game,"video/intro.ogv",OGV)
    put(game,"audio/broken.ogg",b"not a sound")
    session=create_read_session()
    ref=register(session,game)
    bridge=SyncBridge(session)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        def media(path):
            return session.execute(ReadCommand(R.MODULE_READ,query=Query("resource.media","english",
                filters={"path":path,"source":str(ref.source_id)}),source_types=(SourceType.LOCAL_MOD,)),lambda:False)
        assert media("video/intro.ogv").data.data==OGV and media("video/intro.ogv").data.video
        assert media("audio/general.bank").errors[0].message_key=="alpha.resource.media_unsupported"
        panel=w.module_panels["resource"]
        assert w.open_address("dd1://tools.resource_manager?path=video/intro.ogv").supported;settle()
        assert panel.detail.support=="PLAY" and panel.player is None      # nothing is read before the button
        panel.play_button.click();settle()
        player=panel.player
        assert player is not None and player.screen is not None and panel.play_button is None
        assert wait(lambda:player.player.duration()>0)
        assert 400<=player.player.duration()<=900 and player.toggle.isEnabled()
        w.open_route("data.base");settle()
        assert player.toggle.text()==panel.ui("alpha.resource.media.play")      # leaving the screen stops it
        assert w.open_address("dd1://tools.resource_manager?path=audio/broken.ogg").supported;settle()
        assert panel.player is None
        panel.play_button.click();settle()
        assert wait(lambda:panel.status.text()==panel.ui("alpha.resource.media_failed"))
        put(game,"video/intro.ogv",OGV+b"x")                                    # changed after the scan
        assert media("video/intro.ogv").status is ResultStatus.ERROR
    finally:
        w.close()
        session.close()


def test_saved_copy_edit_between_builder_and_export(tmp_path,monkeypatch):
    import time
    from uuid import uuid4
    from dd_viewer.backend.settings.workspace_save_storage import SavedProject,now
    from dd_viewer.frontend.app import saved_resources_view as module
    from dd_viewer.modules import AppContext,app_context,set_app_context
    from dd_viewer.shared.models.workspace import WorkspaceFile,validated_files
    from tests.unit.test_saved_resources import FILES
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    bridge=SyncBridge(session)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.mod_builder","tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        saves=app_context().workspace_saves()
        ids=[]
        for stamp in ("2026-01-01T00:00:00+00:00",now()):
            files=validated_files([WorkspaceFile(uuid4(),p,raw) for p,raw in FILES.items()])
            ids.append(uuid4());saves.save(SavedProject(ids[-1],0,stamp,files))
        view=w.module_panels["resource"].saved_view
        def ready():
            for _ in range(200):
                settle()
                if not view.busy and view.task_id is None and not view.list_pending:
                    settle()
                    if not view.busy:return
                time.sleep(.01)
            raise AssertionError("saved copy view stayed busy")
        # The address opens exactly the copy Mod Builder named, not the newest one.
        assert w.open_address(f"dd1://tools.resource_manager?copy={ids[0]}").supported
        ready()
        assert not view.isHidden() and view.view.copy_id==ids[0] and view.table.rowCount()==len(FILES)
        assert not view.builder_button.isHidden() and not view.export_button.isHidden()
        row=next(i for i in range(view.table.rowCount()) if view.table.item(i,0).text()=="fx/hit/hit.png")
        view.table.setCurrentCell(row,0);ready()
        assert view.content.used_by and not view.image.isHidden()
        new=tmp_path/"hit.png";new.write_bytes(png(16,8))
        monkeypatch.setattr(module.QFileDialog,"getOpenFileName",lambda *a,**k:(str(new),""))
        asked=[]
        monkeypatch.setattr(module,"confirm",lambda _p,_t,text:asked.append(text) or len(asked)>1)
        view.replace_button.click();ready()                       # first answer: no
        assert "8×8" in asked[0] and "16×8" in asked[0] and saves.get(ids[0]).generation==0
        view.replace_button.click();ready()
        assert saves.get(ids[0]).generation==1 and saves.get(ids[1]).generation==0
        assert view.selected_path()=="fx/hit/hit.png" and view.content.row.dimensions==(16,8)
        # Export Mod reads the edited copy.
        view.export_button.click();settle()
        assert w.state.active_route=="data.export"
        w.go_back();ready()
        assert view.view.copy_id==ids[0]
        view.undo_button.click();ready()
        assert {f.path:f.content for f in saves.get(ids[0]).files}==FILES
        # Image edit: drag a crop, see the exact result, approve it.
        row=next(i for i in range(view.table.rowCount()) if view.table.item(i,0).text()=="fx/hit/hit.png")
        view.table.setCurrentCell(row,0);ready()
        assert view.edit_button.isEnabled()
        def drive(dialog):
            dialog.show()
            assert not dialog.ok.isEnabled()
            dialog.take_crop(QRect(2,0,4,8))
            assert (dialog.out_w.value(),dialog.out_h.value())==(4,8)
            dialog.out_w.setValue(8)
            assert dialog.out_h.value()==16                       # ratio kept
            dialog.keep.setChecked(False);dialog.out_h.setValue(8)
            dialog.values["hue"].setValue(90)
            dialog.take_colour(QPoint(1,1));dialog.set_colour("swap_new",(1,2,3))
            assert dialog.edit().swap.new==(1,2,3) and "fx/hit/hit.png" not in dialog.pictures
            dialog.layer_from_book("missing.png")
            assert dialog.layer is None and "32 MB" in dialog.status.text()
            dialog.set_layer(FILES["fx/hit/hit.png"],"hit.png");dialog.layer_opacity.setValue(50)
            for _ in range(300):
                settle()
                if dialog.ok.isEnabled():break
                time.sleep(.01)
            assert dialog.ok.isEnabled() and dialog.change.after.dimensions==(8,8)
            dialog.accept()
            return dialog.DialogCode.Accepted
        monkeypatch.setattr(module.ImageEditDialog,"exec",drive)
        generation=saves.get(ids[0]).generation
        view.edit_button.click();ready()
        assert saves.get(ids[0]).generation==generation+1
        assert {f.path:f.content for f in saves.get(ids[0]).files}["fx/hit/hit.png"]!=FILES["fx/hit/hit.png"]
        view.undo_button.click();ready()
        # A copy open in the Workspace editor is view only.
        from dd_viewer.shared.contracts.workspace_store import StoreIntent,StoreOperation
        assert session.execute(ReadCommand(R.WORKSPACE,workspace=StoreIntent(StoreOperation.RESTORE,ids[0])),lambda:False).status is ResultStatus.OK
        view.present();ready()
        assert view.opened_elsewhere() and not any(b.isEnabled() for b in
            (view.replace_button,view.edit_button,view.add_button,view.remove_button,view.undo_button))
        # An unknown copy is reported; no other copy is opened instead.
        assert w.open_address(f"dd1://tools.resource_manager?copy={uuid4()}").supported
        ready()
        assert view.view is None and view.table.rowCount()==0 and not view.add_button.isEnabled()
        # Back to the browser through its own address.
        assert w.open_address("dd1://tools.resource_manager?q=x").supported;settle()
        assert view.isHidden() and not w.module_panels["resource"].browser.isHidden()
    finally:
        w.close()
        session.close()
        set_app_context(before)


def test_skins_of_a_saved_copy(tmp_path,monkeypatch):
    import time
    from dd_viewer.frontend.app import saved_skins_view as module
    from dd_viewer.modules import AppContext,app_context,set_app_context
    from tests.unit.test_saved_skins import skin_folder
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    bridge=SyncBridge(session)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        owner=w.module_panels["resource"].saved_view
        skins=owner.skin_view
        def ready():
            for _ in range(300):
                settle()
                if not owner.busy and owner.task_id is None and not owner.list_pending and not skins.pending:
                    settle()
                    if not owner.busy:return
                time.sleep(.01)
            raise AssertionError("skins view stayed busy")
        w.open_address("dd1://tools.resource_manager")
        panel=w.module_panels["resource"]
        panel.tabs.setCurrentIndex(panel.tabs.findData("saved"));ready()
        owner.mode.setCurrentIndex(owner.mode.findData("skins"));ready()
        assert not skins.isHidden() and owner.file_view.isHidden()
        assert skins.buttons["new_copy"].isEnabled() and not skins.buttons["add"].isEnabled()
        folder=skin_folder(tmp_path/"mod")
        monkeypatch.setattr(module.QFileDialog,"getExistingDirectory",lambda *a,**k:str(folder))
        asked,answer=[],[True]
        monkeypatch.setattr(module,"confirm",lambda _p,_t,text:asked.append(text) or answer[0])
        seen=[]
        def accept(slot=None,recolour=False):
            def run(dialog):
                seen.append((dialog.hero.text(),dialog.slot.currentData()))
                if slot:dialog.slot.setCurrentIndex(dialog.slot.findData(slot))
                dialog.recolour.setChecked(recolour)
                return dialog.DialogCode.Accepted
            monkeypatch.setattr(module.SkinSlotDialog,"exec",run)
        accept()
        skins.buttons["new_copy"].click();ready()
        assert seen==[("crusader","B")] and len(owner.saved)==1
        assert skins.table.rowCount()==1 and skins.table.item(0,3).text()=="B"
        # Copy into the first free slot after the game's own, with other colours.
        def colours(dialog):
            dialog.show()
            assert dialog.shape.isHidden()
            for _ in range(300):
                settle()
                if dialog.ok.isEnabled():break
                time.sleep(.01)
            assert dialog.ok.isEnabled()                          # keeping the colours is allowed for a copy
            dialog.values["brightness"].setValue(50)
            assert not dialog.ok.isEnabled()
            for _ in range(300):
                settle()
                if dialog.ok.isEnabled():break
                time.sleep(.01)
            dialog.accept()
            return dialog.DialogCode.Accepted
        monkeypatch.setattr(module.ImageEditDialog,"exec",colours)
        accept(recolour=True)
        skins.buttons["copy"].click();ready()
        assert seen[-1]==("crusader","E") and [skins.table.item(i,3).text() for i in range(2)]==["B","E"]
        # Saying no changes nothing; one undo takes back the whole skin.
        answer[0]=False
        skins.buttons["remove"].click();ready()
        assert skins.table.rowCount()==2
        answer[0]=True
        accept("E")
        skins.table.setCurrentCell(0,0)
        skins.buttons["move"].click();ready()
        assert "crusader_E" in asked[-1] and skins.table.rowCount()==2
        owner.undo_button.click();ready();owner.undo_button.click();ready()
        assert [skins.table.item(i,3).text() for i in range(skins.table.rowCount())]==["B"]
        owner.mode.setCurrentIndex(owner.mode.findData("files"));ready()
        assert owner.table.rowCount()==3 and skins.isHidden()
    finally:
        w.close()
        session.close()
        set_app_context(before)


def test_book_from_browser_to_edit(tmp_path,monkeypatch):
    import time
    from dd_viewer.frontend.app import resource_panel as browser_module,saved_book_view as module
    from dd_viewer.modules import AppContext,app_context,set_app_context
    game=tmp_path/"game"
    base_fixture(game);fill_base(game)
    original=(game/ICON).read_bytes()
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    register(session,game)
    bridge=SyncBridge(session)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        panel=w.module_panels["resource"]
        owner,book=panel.saved_view,panel.saved_view.book_view
        def ready():
            for _ in range(300):
                settle()
                if not owner.busy and owner.task_id is None and not owner.list_pending and not book.pending and panel.task_id is None:
                    settle()
                    if not owner.busy:return
                time.sleep(.01)
            raise AssertionError("book view stayed busy")
        asked=[]
        monkeypatch.setattr(module,"confirm",lambda _p,_t,text:asked.append(text) or True)
        # An empty book, then pictures from the registered game.
        w.open_address("dd1://tools.resource_manager")
        panel.tabs.setCurrentIndex(panel.tabs.findData("saved"));ready()
        owner.mode.setCurrentIndex(owner.mode.findData("book"));ready()
        assert not book.isHidden() and owner.file_view.isHidden() and not owner.query.isHidden()
        monkeypatch.setattr(module.QInputDialog,"getText",lambda *a,**k:("내 북",True))
        book.buttons["new"].click();ready()
        assert book.view.title=="내 북" and book.list.count()==0 and "내 북" in owner.copy.currentText()
        book.buttons["from_game"].click();ready()
        assert owner.isHidden() and panel.tabs.currentData()=="image" and panel.work.copy_id is not None
        panel.tabs.setCurrentIndex(panel.tabs.findData(""));ready()
        panel.group.setCurrentIndex(panel.group.findData("IMAGE"));ready()
        assert not panel.book_button.isEnabled()
        panel.table.selectAll();settle()
        count=len(panel.page.rows)
        assert panel.book_button.isEnabled() and count>1
        assert "내 북" in panel.work.copy.currentText()                              # the open book takes them, no question which
        monkeypatch.setattr(browser_module.BookChoiceDialog,"exec",lambda *_:pytest.fail("asked for the book again"))
        panel.book_button.click();ready()
        count-=1                                                                 # the fixture's broken image is left out
        assert "내 북" in panel.status.text() and str(count) in panel.status.text()
        assert "넣지 않습니다" in asked[-1]
        panel.work.buttons["open"].click();ready()
        assert not book.isHidden() and book.list.count()==count
        assert all(not book.list.item(i).icon().isNull() for i in range(count))
        # Filter, choose one, edit it.
        owner.query.setText("sun_ring")
        assert book.list.count()==1
        book.list.item(0).setSelected(True)
        assert book.buttons["edit"].isEnabled() and not book.image.isHidden()
        def drive(value):
            def run(dialog):
                dialog.show()
                dialog.values["brightness"].setValue(value)
                for _ in range(300):
                    settle()
                    if dialog.ok.isEnabled():break
                    time.sleep(.01)
                dialog.accept()
                return dialog.DialogCode.Accepted
            return run
        from dd_viewer.frontend.app import saved_resources_view
        monkeypatch.setattr(saved_resources_view,"confirm",lambda *_:True)
        monkeypatch.setattr(module.ImageEditDialog,"exec",drive(50))
        token=book.view.token
        book.buttons["edit"].click();ready()
        assert book.view.token!=token and book.pages()[0].image.png!=original and (game/ICON).read_bytes()==original
        # Several at once: one step, one undo.
        owner.query.setText("")
        book.list.selectAll()
        assert not book.buttons["edit"].isEnabled() and not book.buttons["replace"].isEnabled()
        token=book.view.token
        book.buttons["recolour"].click();ready()
        assert str(count) in asked[-1] and book.view.token!=token and len(book.selected_paths())==count
        owner.undo_button.click();ready()
        book.list.clearSelection();book.list.item(0).setSelected(True)
        book.buttons["remove"].click();ready()
        assert book.list.count()==count-1
        # A file changed since the scan is named, not copied.
        put(game,ICON,png(4,4,200))
        panel.tabs.setCurrentIndex(panel.tabs.findData(""));ready()
        panel.query.setText("sun_ring");panel.run_search();ready()
        panel.table.selectAll();settle()
        def new(dialog):
            dialog.book.setCurrentIndex(0)
            assert not dialog.ok.isEnabled()
            dialog.title.setText("둘째")
            assert dialog.ok.isEnabled()
            return dialog.DialogCode.Accepted
        monkeypatch.setattr(browser_module.BookChoiceDialog,"exec",new)
        panel.book_button.click();ready()
        assert "sun_ring" in panel.status.text() and len(owner.saved)==1
        w.lang.setCurrentIndex(w.lang.findData("english"));settle()
        assert panel.book_button.text()=="Put in a book"
    finally:
        w.close()
        session.close()
        set_app_context(before)


def test_text_colours(tmp_path,monkeypatch):
    import time
    from PySide6.QtGui import QColor
    from dd_viewer.frontend.app import text_colours_view as module,text_translation_view as text_module,work_book as book_module
    from dd_viewer.modules import AppContext,app_context,set_app_context
    game=tmp_path/"game"
    base_fixture(game);fill_base(game)
    base=b'colour: .id "notable" .rgba 200 180 110 255\ncolour: .id "borrow" .shared_id notable\ncolour: .id "panel_only" .rgba #fff\n.\n'
    put(game,"colours/base.colours.darkest",base)
    put(game,"localization/zz.string_table.xml",'<?xml version="1.0" encoding="utf-8"?><root><language id="koreana">'
        '<entry id="t1"><![CDATA[A {colour_start|notable}big{colour_end} day]]></entry><entry id="t2"><![CDATA[plain]]></entry>'
        '</language></root>'.encode())
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    register(session,game)
    bridge=SyncBridge(session)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.translation","tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        panel=w.module_panels["resource"]
        owner,view=panel.saved_view,panel.text_view.colours
        def ready():
            for _ in range(300):
                settle()
                if not owner.busy and owner.task_id is None and not owner.list_pending and panel.task_id is None and panel.queued is None \
                        and panel.text_view.translation.task_id is None and panel.text_view.translation.queued is None:
                    settle()
                    if not owner.busy and owner.task_id is None:return
                time.sleep(.01)
            raise AssertionError("colour view stayed busy")
        w.open_address("dd1://tools.resource_manager");ready()
        # The old menu is gone from the sidebar and its address opens the texts here.
        assert "tools.translation" not in [r.route_id for g in nav.groups() for r in g.routes] and w.translation_panel is None
        assert w.open_route("tools.translation").supported;ready()
        assert w.state.active_route=="tools.resource_manager" and panel.tabs.currentData()=="text"
        text,work=panel.text_view.translation,panel.work
        assert not text.isHidden() and text.page.rows
        panel.text_view.mode.setCurrentIndex(panel.text_view.mode.findData("colours"));ready()
        assert panel.text_view.translation.isHidden() and view.rows==("notable",)
        view.used_only.setChecked(False)
        assert set(view.rows)=={"notable","borrow","panel_only"} and "#C8B46E" in view.table.item(view.rows.index("borrow"),1).text()
        view.table.setCurrentCell(view.rows.index("notable"),0)
        view.buttons["uses"].click();ready()
        assert view.use_table.rowCount()==1 and view.use_table.item(0,0).text()=="t1"
        # Change it in a new saved copy, then add one more colour.
        colour=[QColor(1,2,3)]
        monkeypatch.setattr(module.QColorDialog,"getColor",lambda *a,**k:colour[0])
        monkeypatch.setattr(book_module.QInputDialog,"getText",lambda *a,**k:("My colours",True))
        asked,answer=[],[False]
        monkeypatch.setattr(module,"confirm",lambda _p,_t,text:asked.append(text) or answer[0])
        view.buttons["change"].click();ready()
        assert "#010203" in asked[-1] and not app_context().workspace_saves().list()       # said no
        answer[0]=True
        view.buttons["change"].click();ready()
        assert "My colours" in work.copy.currentText() and work.colours["notable"].rgba==(1,2,3,255)
        assert view.table.item(view.rows.index("notable"),3).text() and "#010203" in view.table.item(view.rows.index("borrow"),1).text()
        monkeypatch.setattr(module.QInputDialog,"getText",lambda *a,**k:("notable",True))
        view.buttons["new"].click();ready()
        assert "notable" in view.status.text() and len(work.colours)==1                        # the name is taken
        monkeypatch.setattr(module.QInputDialog,"getText",lambda *a,**k:("fresh",True))
        view.buttons["new"].click();ready()
        assert set(work.colours)=={"notable","fresh"} and work.buttons["undo"].isEnabled()
        work.buttons["undo"].click();ready()
        assert set(work.colours)=={"notable"}
        view.table.setCurrentCell(view.rows.index("notable"),0)
        view.buttons["reset"].click();ready()
        assert not work.colours and "#C8B46E" in view.table.item(view.rows.index("notable"),1).text()
        # Translate into the same book, with a colour mark; the unsaved text survives another row.
        colour[0]=QColor(9,8,7)
        view.buttons["change"].click();ready()
        view.use_table.cellDoubleClicked.emit(0,0) if view.use_table.rowCount() else view.buttons["uses"].click()
        ready()
        if text.isHidden():
            view.use_table.cellDoubleClicked.emit(0,0);ready()
        assert not text.isHidden() and [r.key for r in text.page.rows]==["t1"]
        text.query.clear();text.run_search();ready()
        find=lambda key:next(i for i,r in enumerate(text.page.rows) if r.key==key)
        text.table.setCurrentCell(find("t2"),0)
        text.detail_target.setPlainText("새 글 ")
        text.detail_target.moveCursor(text.detail_target.textCursor().MoveOperation.End)
        text.put_colour("notable")
        assert text.save_button.isEnabled() and "rgb(9,8,7)" in text.preview.text()
        text.table.setCurrentCell(find("t1"),0);text.table.setCurrentCell(find("t2"),0)
        written="새 글 {colour_start|notable}{colour_end}"
        assert text.detail_target.toPlainText()==written and text.table.item(find("t2"),3).text()=="저장 안 함"
        text.save_button.click();ready()
        assert work.texts=={("koreana","t2"):(written,)} and set(work.colours)=={"notable"}
        assert text.table.item(find("t2"),3).text()=="북에 있음" and text.detail_target.toPlainText()==written
        monkeypatch.setattr(text_module,"confirm",lambda *a:True)
        text.reset_button.click();ready()
        assert not work.texts and text.detail_target.toPlainText()=="plain" and set(work.colours)=={"notable"}
        work.buttons["undo"].click();ready()
        assert work.texts
        panel.text_view.mode.setCurrentIndex(panel.text_view.mode.findData("colours"));ready()
        view.table.setCurrentCell(view.rows.index("notable"),0)
        view.buttons["reset"].click();ready()
        colour[0]=QColor()                                                                  # picker closed
        view.buttons["change"].click();ready()
        assert not work.colours
        work.buttons["open"].click();ready()
        assert panel.text_view.isHidden() and owner.view.title=="My colours"
        assert (game/"colours/base.colours.darkest").read_bytes()==base
        w.lang.setCurrentIndex(w.lang.findData("english"));settle()
        assert view.buttons["change"].text()=="Change colour"
    finally:
        w.close()
        session.close()
        set_app_context(before)


def test_fonts(tmp_path,monkeypatch):
    import time
    from dd_viewer.frontend.app import text_fonts_view as module,work_book as book_module
    from dd_viewer.modules import AppContext,app_context,set_app_context
    from tests.unit.test_game_fonts import DEFINITIONS,fnt,tga
    game,pc=tmp_path/"game",tmp_path/"pc"
    pc.mkdir()
    base_fixture(game);fill_base(game)
    put(game,"fonts/fonts.darkest",DEFINITIONS)
    for name,letters in (("title","ab"),("small","ab"),("ko","가나")):
        put(game,f"fonts/{name}.fnt",fnt(letters,(name+"_0.tga",)));put(game,f"fonts/{name}_0.tga",tga())
    put(game,"localization/zz.string_table.xml",'<root><language id="koreana"><entry id="k1"><![CDATA[{colour_start|x}가{colour_end} a다 %d]]></entry>'
        '<entry id="k2">다</entry></language></root>'.encode())
    (pc/"new.fnt").write_bytes(fnt("다라",("q.tga",),"New"));(pc/"q.tga").write_bytes(tga("L"))
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    register(session,game)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.translation","tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",SyncBridge(session),favorites=fav,settings_service=settings)
    try:
        panel=w.module_panels["resource"]
        owner,view,work=panel.saved_view,panel.text_view.fonts,panel.work
        def ready():
            for _ in range(300):
                settle()
                if not owner.busy and owner.task_id is None and not owner.list_pending and panel.task_id is None and panel.queued is None \
                        and panel.text_view.translation.task_id is None and panel.text_view.translation.queued is None:
                    settle()
                    if not owner.busy and owner.task_id is None:return
                time.sleep(.01)
            raise AssertionError("font view stayed busy")
        w.open_address("dd1://tools.resource_manager?area=text");ready()
        panel.text_view.mode.setCurrentIndex(panel.text_view.mode.findData("fonts"));ready()
        lost={font:{l.letter for l in letters} for font,letters,_ in view.page.missing}
        assert [(r.font,r.role,r.problem) for r in view.rows()]==[("title","BASE",None),("title","ADDED",None),("small","BASE",None)]
        assert "다" in lost["title"] and "a" not in lost["title"] and "가" in lost["small"] and "{" not in lost["small"]
        view.table.setCurrentCell(1,0)
        assert view.missing.item(0,0).text()=="다" and view.missing.item(0,1).text()=="2"
        view.sample_text.setText("가a다");view.buttons["sample"].click();ready()
        assert not view.sample.pixmap().isNull() and "다" in view.status.text() and "가" not in view.status.text()
        monkeypatch.setattr(module.QFileDialog,"getOpenFileName",lambda *a,**k:(str(pc/"new.fnt"),""))
        monkeypatch.setattr(book_module.QInputDialog,"getText",lambda *a,**k:("폰트 북",True))
        asked=[]
        monkeypatch.setattr(module,"confirm",lambda _p,_t,text:asked.append(text) or True)
        view.buttons["replace"].click();ready()
        assert "가" in asked[0] and "확인되지 않았습니다" in asked[0] and work.fonts["fonts/ko.fnt"].face=="New"
        assert view.table.item(1,5).text()=="바꿈"
        view.table.setCurrentCell(1,0)
        view.sample.clear();view.buttons["sample"].click();ready()
        assert not view.sample.pixmap().isNull()
        view.buttons["reset"].click();ready()
        assert not work.fonts and (game/"fonts/ko.fnt").read_bytes()==fnt("가나",("ko_0.tga",))
    finally:
        w.close()
        session.close()
        set_app_context(before)


def test_word_list(tmp_path,monkeypatch):
    import time
    from dd_viewer.frontend.app import text_glossary_view as module,text_translation_view as edit_module,work_book as book_module
    from dd_viewer.modules import AppContext,app_context,set_app_context
    game=tmp_path/"game"
    base_fixture(game);fill_base(game)
    def table(language,*rows):
        return f'<language id="{language}">'+"".join(f'<entry id="{k}"><![CDATA[{t}]]></entry>' for k,t in rows)+"</language>"
    put(game,"localization/zz.string_table.xml",("<root>"
        +table("english",("hero_class_name_zz","Bone Knight"),("zz_1","The {colour_start|x}Bone{colour_end} Knight bleeds"),("zz_2","A bone knight"))
        +table("koreana",("hero_class_name_zz","뼈 기사"),("zz_1","뼈 기사가 출혈"),("zz_2","백골 기사"))+"</root>").encode())
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    for folder in ("effects","shared"):
        put(game,folder+"/readme.txt",b"x")     # what a game folder is known by
    register(session,game,SourceType.BASE_GAME)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.translation","tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",SyncBridge(session),favorites=fav,settings_service=settings)
    try:
        panel=w.module_panels["resource"]
        owner,view,text=panel.saved_view,panel.text_view.glossary,panel.text_view.translation
        def ready():
            for _ in range(300):
                settle()
                if not owner.busy and owner.task_id is None and not owner.list_pending and panel.task_id is None and panel.queued is None \
                        and text.task_id is None and text.queued is None:
                    settle()
                    if not owner.busy and owner.task_id is None:return
                time.sleep(.01)
            raise AssertionError("word list view stayed busy")
        asked=[]
        for m in (module,edit_module):
            monkeypatch.setattr(m,"confirm",lambda _p,_t,question:asked.append(question) or True)
        monkeypatch.setattr(book_module.QInputDialog,"getText",lambda *a,**k:("단어 북",True))
        w.open_address("dd1://tools.resource_manager?area=text");ready()
        panel.text_view.mode.setCurrentIndex(panel.text_view.mode.findData("glossary"));ready()
        assert not view.buttons["save"].isEnabled() and not view.buttons["check"].isEnabled()
        view.buttons["names"].click();ready()
        assert "Bone Knight → 뼈 기사" in {f"{t.source} → {t.target}" for t in view.shown} and "이름" in asked[-1]
        view.query.setText("bone kn");view.table.setCurrentCell(0,0)
        assert view.word.text()=="Bone Knight"
        view.fixed.setChecked(True);view.buttons["save"].click()
        assert view.selected().fixed and (root/"glossary.json").exists()
        view.buttons["check"].click();ready()
        assert [view.found.item(i,3).text() for i in range(view.found.rowCount())]==["zz_2"]
        view.found.cellDoubleClicked.emit(0,0);ready()
        text.table.setCurrentCell(0,0)
        assert text.words.isVisibleTo(text) and "고정 용어" in text.words.text()
        text.detail_target.setPlainText("어느 기사");text.save_button.click();ready()
        assert "Bone Knight → 뼈 기사" in asked[-1]
        text.detail_target.setPlainText("");text.put_word("0")
        assert text.detail_target.toPlainText()=="뼈 기사" and "✓" in text.words.text()
        count=len(asked)
        text.save_button.click();ready()
        assert len(asked)==count and panel.work.texts["koreana","zz_2"]==("뼈 기사",)
    finally:
        w.close()
        session.close()
        set_app_context(before)


def test_media(tmp_path,monkeypatch):
    import time
    from dd_viewer.frontend.app import media_view as module,work_book as book_module
    from dd_viewer.modules import AppContext,app_context,set_app_context
    from tests.unit.test_game_media import GUID_A,GUID_B,bank,ogv
    game,pc=tmp_path/"game",tmp_path/"pc"
    pc.mkdir()
    base_fixture(game);fill_base(game)
    put(game,"video/intro.ogv",ogv());put(game,"video/intro.sub",b"1");put(game,"audio/secondary_banks/zz.bank",bank(("vo_a",44100,False,None)))
    put(game,"audio/zz.campaign.load_order.json",b'{"load_order":["secondary_banks/zz.bank"]}')
    put(game,"audio/zz.campaign.guid_overrides.json",('{"event_guid_overrides":[{"event_id":"event:/vo/zz","guid_override":"%s"}]}'%GUID_A).encode())
    (pc/"new.ogv").write_bytes(ogv(640,480));(pc/"new.bank").write_bytes(bank(("mine",10,False,None),version=70))
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    register(session,game)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.translation","tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",SyncBridge(session),favorites=fav,settings_service=settings)
    try:
        panel=w.module_panels["resource"]
        owner,view=panel.saved_view,panel.media_view
        def ready():
            for _ in range(300):
                settle()
                if not owner.busy and owner.task_id is None and not owner.list_pending and panel.task_id is None and panel.queued is None:
                    settle()
                    if not owner.busy and owner.task_id is None:return
                time.sleep(.01)
            raise AssertionError("media view stayed busy")
        def mode(name):
            view.mode.setCurrentIndex(view.mode.findData(name));ready()
        def pick(text):
            view.query.setText(text);view.table.setCurrentCell(0,0)
        asked=[]
        monkeypatch.setattr(module,"confirm",lambda _p,_t,question:asked.append(question) or True)
        monkeypatch.setattr(book_module.QInputDialog,"getText",lambda *a,**k:("소리 북",True))
        w.open_address("dd1://tools.resource_manager?area=media");ready()
        pick("intro")
        assert view.isVisibleTo(panel) and not panel.browser.isVisibleTo(panel) and "intro.sub" in view.info.text()
        view.buttons["play"].click();ready()
        assert view.waiting is None                                                  # answered; the fake video cannot be decoded
        monkeypatch.setattr(module.QFileDialog,"getOpenFileName",lambda *a,**k:(str(pc/"new.ogv"),""))
        view.buttons["replace"].click();ready()
        assert "640×480" in asked[-1] and view.table.item(0,4).text()=="바꿈"
        mode("BANK");pick("zz.bank")
        assert "zz.campaign.load_order.json" in view.info.text()
        view.buttons["contents"].click();ready()
        assert view.sounds.item(0,0).text()=="vo_a" and "Vorbis" in view.status.text()
        monkeypatch.setattr(module.BankDialog,"choose",lambda self:("my_bank","town",str(pc/"new.bank"),(("event:/vo/my",GUID_B),)))
        view.buttons["add_bank"].click();ready()
        assert "66 → 70" in asked[-1] and "audio/my_bank.town.load_order.json" in asked[-1]
        view.query.clear();ready()
        assert [l.name for l in view.lines if l.row is None]==["audio/secondary_banks/my_bank.bank"]
        mode("EVENT");pick("vo/zz")
        monkeypatch.setattr(module.EventDialog,"choose",lambda self:(self.event.text(),GUID_B,self.when.currentData()))
        view.buttons["set_event"].click();ready()
        assert view.table.item(0,1).text()==GUID_B and panel.work.events["event:/vo/zz"][1].endswith("_sound.campaign.guid_overrides.json")
        view.buttons["reset_event"].click();ready()
        assert view.table.item(0,1).text()==GUID_A
        mode("BANK");pick("my_bank");view.buttons["reset"].click();ready()
        assert {f.path for f in panel.work.view.files}=={"project.xml","video/intro.ogv"}
        assert w.open_address("dd1://tools.resource_manager?area=media&path=video/intro.ogv").supported
        ready()
        assert panel.browser.isVisibleTo(panel) and panel.detail.row.path=="video/intro.ogv"
    finally:
        w.close()
        session.close()
        set_app_context(before)


def test_layouts(tmp_path,monkeypatch):
    import time
    from dd_viewer.frontend.app import layout_view as module,work_book as book_module
    from tests.unit.test_saved_resources import FILES
    from dd_viewer.modules import AppContext,app_context,set_app_context
    game=tmp_path/"game"
    base_fixture(game);fill_base(game)
    put(game,"game_over/game_over.layout.darkest",b"game_over_layout:\n\t.background_pos 0 0\n\t.estate_info_pos 400 70\n\t.name_colour 10 20 30\n")
    put(game,"game_over/game_over.background.png",FILES["fx/hit/hit.png"])
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    register(session,game)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.translation","tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",SyncBridge(session),favorites=fav,settings_service=settings)
    try:
        panel=w.module_panels["resource"]
        owner,view=panel.saved_view,panel.layout_view
        def ready():
            for _ in range(300):
                settle()
                if not owner.busy and owner.task_id is None and not owner.list_pending and panel.task_id is None and panel.queued is None:
                    settle()
                    if not owner.busy and owner.task_id is None:return
                time.sleep(.01)
            raise AssertionError("layout view stayed busy")
        monkeypatch.setattr(module,"confirm",lambda *_:True)
        monkeypatch.setattr(book_module.QInputDialog,"getText",lambda *a,**k:("배치 북",True))
        w.open_address("dd1://tools.resource_manager?area=ui");ready()
        assert view.isVisibleTo(panel) and not panel.browser.isVisibleTo(panel)
        view.file.setCurrentIndex(next(i for i,f in enumerate(view.files) if "game_over" in f[2]));ready()
        assert view.table.rowCount()==3 and len(view.canvas.places)==2 and not view.buttons["save"].isEnabled()
        view.picture.setCurrentIndex(1);ready()
        assert view.canvas.background is not None and panel.detail is None
        view.canvas.picked.emit(1);view.canvas.moved.emit(1,25,-10)
        assert view.table.item(1,3).text()=="● 425 60"
        view.boxes[0].setText("x");view.boxes[0].editingFinished.emit()
        assert view.boxes[0].text()=="425" and "정수" in view.status.text()
        monkeypatch.setattr(module.QColorDialog,"getColor",lambda *_:module.QColor(1,2,3))
        view.select_field(2);view.colour.click()
        view.buttons["save"].click();ready()
        raw=panel.work.layouts["game_over/game_over.layout.darkest"][1]
        assert b"estate_info_pos 425 60" in raw and b"name_colour 1 2 3" in raw and not view.draft()
        assert view.table.item(1,3).text()=="425 60"
        panel.part.setCurrentIndex(1);ready()
        assert panel.browser.isVisibleTo(panel) and not view.isVisibleTo(panel) and panel.table.rowCount()>0
        w.open_address("dd1://tools.resource_manager?area=ui&q=game_over");ready()
        assert panel.browser.isVisibleTo(panel) and panel.query.text()=="game_over"
        w.open_address("dd1://tools.resource_manager?area=image");ready()
        assert not panel.part.isVisibleTo(panel)
    finally:
        w.close();session.close();set_app_context(before)


def test_animations(tmp_path,monkeypatch):
    import time
    from dd_viewer.frontend.app import animation_view as module,resource_panel as panel_module,work_book as book_module
    from tests.unit.test_resource_browser import atlas,png,skel
    from dd_viewer.modules import AppContext,app_context,set_app_context
    game=tmp_path/"game"
    base_fixture(game);fill_base(game)
    for who,name in (("crusader","smite"),("vestal","glow")):
        for ext,raw in (("skel",skel()),("atlas",atlas(f"{who}.sprite.{name}.png")),("png",png(8,8,3 if name=="glow" else 5))):
            put(game,f"heroes/{who}/fx/{who}.sprite.{name}.{ext}",raw)
    put(game,"heroes/crusader/crusader.art.darkest",b'combat_skill: .id "smite" .anim "attack" .fx "smite"\n')
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    register(session,game)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.translation","tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",SyncBridge(session),favorites=fav,settings_service=settings)
    try:
        panel=w.module_panels["resource"]
        owner,view=panel.saved_view,panel.animation_view
        def ready():
            for _ in range(300):
                settle()
                if not owner.busy and owner.task_id is None and not owner.list_pending and panel.task_id is None and panel.queued is None:
                    settle()
                    if not owner.busy and owner.task_id is None:return
                time.sleep(.01)
            raise AssertionError("animation view stayed busy")
        monkeypatch.setattr(module,"confirm",lambda *a:asked.append(a[2]) or True)
        monkeypatch.setattr(book_module.QInputDialog,"getText",lambda *a,**k:("효과 북",True))
        asked,offered=[],[]
        def choose(word):
            def run(self):
                offered[:]=[text for text,_ in self.choices]
                return next((v,) for text,v in self.choices if word in text)
            monkeypatch.setattr(module.PickDialog,"choose",run)
        w.open_address("dd1://tools.resource_manager?area=animation");ready()
        assert view.isVisibleTo(panel) and not panel.browser.isVisibleTo(panel) and view.table.rowCount()>=4
        view.query.setText("crusader.sprite.smite");ready()
        assert view.table.rowCount()==1 and "smite" in view.info.text() and not view.picture.pixmap().isNull()
        choose("vestal.sprite.glow");view.buttons["replace"].click();ready()
        files={f.path:f.size_bytes for f in panel.work.view.files}
        assert {f"heroes/crusader/fx/crusader.sprite.smite.{e}" for e in ("skel","atlas","png")}<=set(files) and view.table.item(0,5).text()=="북"
        view.buttons["reset"].click();ready()                # the title file stays
        assert not any("smite" in f.path for f in panel.work.view.files)
        monkeypatch.setattr(panel_module,"ask_change",lambda *_:True)
        view.buttons["put"].click();ready()
        assert "heroes/crusader/fx/crusader.sprite.smite.png" in {f.path for f in panel.work.view.files}
        view.mode.setCurrentIndex(1);view.query.clear();ready()
        assert view.table.rowCount()==2                     # the hero's skill and the monster's
        view.query.setText("smite");ready()
        assert view.table.rowCount()==1 and view.table.item(0,4).text()=="smite"
        view.table.setCurrentCell(0,5)
        choose("glow");view.buttons["effect"].click();ready()
        assert offered[0].startswith("smite") and view.table.item(0,5).text()=="glow" and view.table.item(0,2).text()=="북"
        assert "heroes/crusader/fx/crusader.sprite.glow.skel" in {f.path for f in panel.work.view.files}
        view.table.setCurrentCell(0,5);view.buttons["no_effect"].click();ready()
        assert view.table.item(0,5).text()=="" and view.table.item(0,4).text()=="smite"
        view.buttons["reset_art"].click();ready()
        assert view.table.item(0,2).text()!="북"
        panel.part.setCurrentIndex(1);ready()
        assert panel.browser.isVisibleTo(panel) and not view.isVisibleTo(panel) and panel.table.rowCount()>0
    finally:
        w.close();session.close();set_app_context(before)
