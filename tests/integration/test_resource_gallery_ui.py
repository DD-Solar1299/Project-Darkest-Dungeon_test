"""Resource Manager > pictures: board, page, comparison, picking and editing, offscreen with synthetic files."""
import os
import time
from types import SimpleNamespace
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import pytest
from PySide6.QtCore import QTimer,Qt,Signal
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import READ_ROUTES,create_preferences,create_read_session
from dd_viewer.frontend.app import resource_gallery_view as gallery_module,saved_book_view as book_module,work_book as work_module
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import AppContext,app_context,modules,set_app_context
from dd_viewer.shared.contracts.task import TaskState
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.resource_gallery import LARGE
from tests.integration.test_catalog_ui import SyncBridge,register,settle
from tests.unit.test_catalog import base_fixture,put
from tests.unit.test_resource_browser import atlas,png,skel

HERO="heroes/crusader/"
ROSTER=HERO+"crusader_{}/crusader_portrait_roster.png"
SHEET=HERO+"crusader_{}/anim/crusader.sprite.combat.png"


class QuietBridge(SyncBridge):
    quiet_completed=Signal(object,object)

    def submit(self,command,**keywords):
        task=super().submit(command,**keywords)
        task.state=TaskState.SUCCEEDED
        return task

    def submit_quiet(self,command):
        QTimer.singleShot(0,lambda:self.quiet_completed.emit(command,self.session.execute(command,lambda:False)))
        return True


def files_of(root):
    return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.fixture
def screen(tmp_path,monkeypatch):
    game,mod=tmp_path/"game",tmp_path/"mod"
    base_fixture(game)
    for folder in ("effects","shared"):
        put(game,folder+"/readme.txt",b"x")     # what a game folder is known by
    put(game,HERO+"anim/crusader.sprite.combat.skel",skel());put(game,HERO+"anim/crusader.sprite.combat.atlas",atlas("crusader.sprite.combat.png"))
    for i,skin in enumerate("AB"):
        put(game,ROSTER.format(skin),png(6,6,20+i));put(game,SHEET.format(skin),png(8,8,30+i))
    put(game,HERO+"crusader.ability.one.png",png(4,4,40))
    put(game,"panels/hero_panel.png",png(4,4,50))
    put(mod,ROSTER.format("A"),png(6,6,99));put(mod,SHEET.format("A"),png(8,8,98))
    originals=files_of(game),files_of(mod)
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    register(session,game,SourceType.BASE_GAME);ref=register(session,mod)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.resource_manager"),extensions=modules())
    favorites,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",QuietBridge(session),favorites=favorites,settings_service=settings)
    w.resize(1300,900);w.show()
    asked=[]
    monkeypatch.setattr(book_module,"confirm",lambda _p,_t,text:asked.append(text) or True)
    monkeypatch.setattr(work_module.QInputDialog,"getText",lambda *_a,**_k:("내 모드",True))      # the first pick asks what it is called
    panel=w.module_panels["resource"]
    view,work=panel.gallery,panel.work
    def ready():
        quiet=0
        for _ in range(500):
            settle()
            idle=not work.edits.busy and panel.task_id is None and view.pictures.asked is None and not view.pictures.timer.isActive()
            quiet=quiet+1 if idle else 0
            if quiet>3:
                return
            time.sleep(.005)
        raise AssertionError("the gallery stayed busy")
    def plate(section,name,skin=""):
        return next(p for p in view.page.plates if (p.section,p.name,p.skin)==(section,name,skin))
    w.read_panel.load_sources();settle()                                       # as the program does when it starts
    try:
        w.open_address("dd1://tools.resource_manager");ready()
        yield SimpleNamespace(w=w,panel=panel,view=view,work=work,ready=ready,plate=plate,asked=asked,mod=str(ref.source_id),
            held=lambda:{p:page[2] for p,page in view.book_files().items()})
        assert (files_of(game),files_of(mod))==originals                       # whatever was done, only the book changed
    finally:
        w.close()
        session.close()
        set_app_context(before)


def test_look_around(screen):
    view,ready=screen.view,screen.ready
    # First every menu with its owners, then one owner's pictures in sections.
    assert "영웅" in [s.title for s in view.board.sections] and not view.board_row.isVisible()
    view.open_plate(("hero","crusader"));ready()
    assert [s.title for s in view.board.sections]==["초상화","동작","기술 아이콘"] and view.board_row.isVisible()
    assert view.contents.currentItem().data(0,Qt.ItemDataRole.UserRole)==("hero","crusader")
    assert view.pictures.pixmaps and all(not p.isNull() for p in view.pictures.pixmaps.values())
    pose=screen.plate("POSE","combat")
    assert view.plate_tile(pose).title=="전투 대기" and "3" in view.plate_tile(pose).note
    # One by one, around the end.
    view.open_plate(pose);ready()
    assert view.views.currentData()=="page" and (view.look.files,LARGE) in view.pictures.pixmaps
    assert len(view.others.sections[0].tiles)==3
    first=view.plate
    for _ in view.page.plates:
        view.forward.click()
    assert view.plate==first
    view.back.click();ready()
    assert view.plate!=first
    # The search looks everywhere, the source narrows it.
    view.query.setText("combat");view.search();ready()
    assert [p.name for p in view.page.plates]==["combat"] and view.owner is None
    view.query.setText("");ready()
    view.go("hero","crusader");ready()
    view.source.setCurrentIndex(next(i for i in range(view.source.count()) if view.source.itemData(i)==screen.mod));ready()
    assert {p.section for p in view.page.plates}=={"PORTRAIT","POSE"}
    view.source.setCurrentIndex(0);ready()
    # Another language and a narrow window keep the place.
    screen.w.lang.setCurrentIndex(screen.w.lang.findData("english"));ready()
    assert view.board.sections[1].title=="Animations" and view.owner=="crusader"
    screen.w.resize(700,700);ready()
    assert view.width()<gallery_module.NARROW and view.board.isVisible()


def test_compare_use_edit_and_undo(screen,monkeypatch):
    view,work,ready=screen.view,screen.work,screen.ready
    answers=[False]
    monkeypatch.setattr(gallery_module,"ask_change",lambda *_a:answers.pop(0) if answers else True)
    view.go("hero","crusader");ready()
    portrait=screen.plate("PORTRAIT","portrait_roster","A")
    mods=next(look for look in portrait.looks if not look.base)
    view.add_compared(portrait,portrait.looks[0],show=True);view.add_compared(portrait,mods,show=True);ready()
    assert len(view.cards)==2 and view.place.currentData()=="A"
    # The first pick makes the book; the file gets the game's own place.
    view.cards[1].use.click();ready()
    path=ROSTER.format("A").casefold()
    assert screen.held()=={path:mods.digest} and "골랐습니다" in view.status.text()
    assert not view.cards[1].use.isEnabled() and view.cards[0].use.isEnabled()
    assert view.picked.count()==1 and "초상화" in view.picked.item(0).text()
    # The same picture for the other skin; then the game's own again in the first place.
    view.place.setCurrentIndex(view.place.findData("B"));view.cards[1].use.click();ready()
    assert screen.held()[ROSTER.format("B").casefold()]==mods.digest
    view.tray_undo.click();ready()
    assert list(screen.held())==[path]
    # A picture of another place and size is only used after a yes.
    icon=screen.plate("ABILITY","ability.one")
    view.add_compared(icon,icon.looks[0],show=True);view.place.setCurrentIndex(0);ready()
    view.cards[2].use.click();ready()
    assert screen.held()=={path:mods.digest} and not answers
    view.cards[2].use.click();ready()
    assert screen.held()=={path:icon.looks[0].digest}
    # A sheet of moving parts fits nothing but its own animation.
    pose=screen.plate("POSE","combat")
    view.add_compared(pose,pose.looks[0],show=True);ready()
    assert not view.cards[3].use.isEnabled() and view.cards[3].use.toolTip() and not view.use(pose,pose.looks[0])
    view.compare_clear.click()
    assert not view.compared and view.compare_empty.isVisible()
    # Editing on the page: the picture goes to the book and its editor opens on that copy.
    seen=[]
    class Dialog:
        def __init__(self,_parent,_shell,image,change,colours_only=False,**_others):
            seen.append((image.dimensions,colours_only));self.change=change
        def choose(self):
            from dd_viewer.shared.models.image_edit import ImageEdit
            return self.change(ImageEdit(brightness=40))[0]
    monkeypatch.setattr(gallery_module,"ImageEditDialog",Dialog)
    view.open_plate(pose);ready()
    view.page_edit.click();ready()
    sheet=SHEET.format("A").casefold()
    assert seen==[((8,8),True)] and sheet in screen.held() and screen.held()[sheet] not in {l.digest for l in pose.looks}
    assert "저장" in view.status.text()
    # What is being made: edit and remove there, whole pictures at once.
    for i in range(view.picked.count()):
        view.picked.item(i).setSelected("초상화" in view.picked.item(i).text())
    view.tray_edit.click();ready()
    assert seen[-1]==((4,4),False)
    view.tray_remove.click();ready()
    assert path not in screen.held() and view.picked.count()==1


def test_several_pictures_theme_and_make(screen):
    view,ready=screen.view,screen.ready
    view.go("hero","crusader");ready()
    plates=[screen.plate("PORTRAIT","portrait_roster","A"),screen.plate("POSE","combat"),screen.plate("ABILITY","ability.one")]
    view.board.select(plates)
    view.update_buttons()
    assert "3" in view.board_use.text()
    view.board_use.click();ready()
    assert view.picked.count()==3 and view.plate_tile(plates[0]).marked
    view.purpose.setCurrentIndex(1)
    assert view.coverage.isVisible() and view.shelf_buttons["hero"].text().endswith("3") and "테마" in view.tray_make.text()
    view.shelf_buttons["monster"].click();ready()
    assert (view.category,view.owner)==("monster",None)
    # The book of the other tabs is the same one, and making the mod starts from it.
    opened=[]
    screen.work.buttons["export"].clicked.disconnect()
    screen.work.buttons["export"].clicked.connect(lambda *_:opened.append(screen.work.copy_id))
    view.tray_make.click()
    assert opened==[screen.work.copy_id] and opened[0] is not None
    view.tray_open.click();ready()
    assert screen.panel.tabs.currentData()=="saved"
    screen.panel.tabs.setCurrentIndex(screen.panel.tabs.findData("image"));ready()
    assert view.isVisible() and view.picked.count()==3
