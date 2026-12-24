"""Main page: sections, mod counts, made mods, shortcut order, its settings and dropped mods. Synthetic files only."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from time import monotonic, sleep
from uuid import uuid4
import zipfile

import pytest
import shiboken6
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from dd_viewer.backend.discovery.sources import GAME_FOLDERS
from dd_viewer.backend.services.common.home_overview import HomeOverviewService
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.settings.work_history import note_export, note_kind
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage, SavedProject
from dd_viewer.bootstrap import (APP_ROUTES, create_diagnostics, create_preferences, create_read_session, create_shortcut_storage,
                                 create_ui_layout, module_routes)
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.modules import modules
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation
from dd_viewer.shared.models.home_overview import CREATED, EDITED, MERGED
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.ui_layout import HOME_SECTIONS, UiLayout
from dd_viewer.shared.models.workspace import WorkspaceFile

app = QApplication.instance() or QApplication([])


def wait_for(check, seconds=20):
    end = monotonic() + seconds
    while not check():
        assert monotonic() < end, "timed out"
        app.processEvents()
        sleep(.005)


@pytest.fixture
def home(tmp_path):
    """The real window with a real reading worker and an app data folder."""
    opened = []

    def start():
        root = tmp_path / "app"
        nav = RouteRegistry(enabled_routes=(*APP_ROUTES, *module_routes()), extensions=modules())
        favorites, settings = create_preferences(nav, ui_language="koreana")
        bridge = TaskBridge(lambda: create_read_session(protected_roots=(root,), app_root=root), diagnostics=create_diagnostics())
        window = AppShell(nav, "test", bridge, favorites=favorites, settings_service=settings, app_data_root=root,
                          ui_layout=create_ui_layout(root), shortcut_storage=create_shortcut_storage(root))
        opened.append((window, bridge))
        window.resize(1280, 900)
        window.show()
        return window
    yield start
    for window, bridge in opened:
        window.home_purpose.drop.close_or_stop()
        wait_for(lambda: not bridge.busy)
        window.preference_panel.discard_draft()
        window.close()
        wait_for(bridge.shutdown)
        window.home_purpose.status.works.pool.waitForDone()
        shiboken6.delete(window)            # a closed window stays in memory: over 100 MB for each test


def mod(path, title=None):
    (path / "trinkets").mkdir(parents=True)
    (path / "trinkets/a.txt").write_text("x")
    if title:
        (path / "project.xml").write_text(f"<project><Title>{title}</Title></project>", encoding="utf-8")
    return path


def archive(path, *names, content="x"):
    with zipfile.ZipFile(path, "w") as z:
        for name in names:
            z.writestr(name, content)
    return path


def drop(window, *paths):
    drop = window.home_purpose.drop
    drop.add(paths)
    wait_for(lambda: not drop.running)
    return drop.note.text.text()


_KEPT = []       # a drag event only points at its data


def mime(*paths):
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(p)) for p in paths])
    _KEPT.append(data)
    return data


# -- dropped mods ------------------------------------------------------
def test_drag_shows_the_message_and_a_drop_adds_and_reads_the_mod(home, tmp_path):
    window = home()
    overlay = window.home_purpose.drop.overlay
    folder = mod(tmp_path / "내 모드", "좋은 모드")
    data, spot, keys = mime(folder), QPoint(600, 400), Qt.KeyboardModifier.NoModifier
    enter = QDragEnterEvent(spot, Qt.DropAction.CopyAction | Qt.DropAction.MoveAction, data, Qt.MouseButton.LeftButton, keys)
    app.sendEvent(window, enter)
    assert enter.isAccepted() and enter.dropAction() is Qt.DropAction.CopyAction
    assert overlay.isVisible() and overlay.title.text() == "파일을 올려주세요"
    app.sendEvent(window, QDragLeaveEvent())
    assert overlay.isHidden()
    app.sendEvent(window, enter)
    event = QDropEvent(QPointF(spot), Qt.DropAction.CopyAction, data, Qt.MouseButton.LeftButton, keys)
    app.sendEvent(window, event)
    drop = window.home_purpose.drop
    wait_for(lambda: not drop.running)
    row, = window.read_panel.rows
    assert row.ref.source_type is SourceType.USER_CUSTOM and row.scan_state == "READY" and row.path == str(folder)
    assert "좋은 모드" in drop.note.text.text() and "읽지 못했습니다" not in drop.note.text.text()
    assert window.home_purpose.status.mods.total.text() == "1개"


def test_a_file_that_is_no_mod_says_so(home, tmp_path):
    window = home()
    picture = tmp_path / "그림.png"
    picture.write_bytes(b"x")
    drop = window.home_purpose.drop
    enter = QDragEnterEvent(QPoint(600, 400), Qt.DropAction.CopyAction, mime(picture), Qt.MouseButton.LeftButton,
                            Qt.KeyboardModifier.NoModifier)
    app.sendEvent(window, enter)
    assert drop.overlay.title.text() == "잘못된 모드 입니다."
    drop.overlay.hide()
    empty, plain = tmp_path / "빈 폴더", tmp_path / "사진"
    empty.mkdir()
    (plain / "2026").mkdir(parents=True)
    drop.add([picture, tmp_path / "a.7z", empty, plain])
    wait_for(lambda: not drop.running)
    text = drop.note.text.text()
    assert text.startswith("잘못된 모드 입니다.") and "압축을 푼 폴더" in text and "비어 있습니다" in text
    assert not window.read_panel.rows and window.home_purpose.drop.note.property("refused") is True


def test_other_pages_do_not_take_the_drop(home, tmp_path):
    window = home()
    window.open_route("favorites")
    enter = QDragEnterEvent(QPoint(600, 400), Qt.DropAction.CopyAction, mime(tmp_path), Qt.MouseButton.LeftButton,
                            Qt.KeyboardModifier.NoModifier)
    enter.ignore()
    app.sendEvent(window, enter)
    assert window.home_purpose.drop.overlay.isHidden()


def test_stopping_keeps_what_was_added_and_the_rest_can_be_read_later(home, tmp_path):
    window = home()
    drop = window.home_purpose.drop
    for name in ("a", "b", "c"):
        mod(tmp_path / "many" / name)
    drop.add([tmp_path / "many"])
    wait_for(lambda: drop.total == 3)
    drop.close_or_stop()
    wait_for(lambda: not drop.running)
    wait_for(lambda: window.bridge.accepting)
    window.read_panel.submit(ReadCommand(ReadOperation.LIST))
    wait_for(lambda: len(window.read_panel.rows) == 3)
    assert "멈췄습니다" in drop.note.text.text()
    waiting = window.home_purpose.status.mods.waiting()
    assert waiting and not window.home_purpose.status.mods.read_all.isHidden()
    wait_for(lambda: window.bridge.accepting)
    window.home_purpose.status.mods.read_all.click()
    wait_for(lambda: not drop.running)
    assert not window.home_purpose.status.mods.waiting() and drop.note.text.text() == f"모드 {len(waiting)}개를 읽었습니다."


@pytest.fixture
def add(tmp_path):
    root = tmp_path / "app"
    session = create_read_session(protected_roots=(root,), app_root=root)

    def run(path):
        return session.execute(ReadCommand(ReadOperation.ADD_MODS, path=str(path), confirmed=True), lambda: False).data
    run.root, run.session = root, session
    yield run
    session.close()


def test_a_zip_is_unpacked_into_the_app_folder_once(add, tmp_path):
    source = archive(tmp_path / "묶음.zip", "wrap/One/heroes/a.txt", "wrap/Two/project.xml", content="<project><Title>둘</Title></project>")
    before = source.read_bytes()
    view = add(source)
    assert sorted(name for _, name in view.added) == ["One", "둘"] and not view.rejected
    paths = [r.path for r in add.session._rows()]
    assert all(p.startswith(str(add.root / "user_mods")) for p in paths) and source.read_bytes() == before
    again = add(source)
    assert not again.added and len(again.known) == 2 and len(list((add.root / "user_mods").iterdir())) == 1


@pytest.mark.parametrize("names, reason", [(("../out/heroes/a.txt",), "archive_unsafe"), (("C:/x/heroes/a.txt",), "archive_unsafe"),
    (("con.txt",), "archive_unsafe"), (("heroes/a.txt", "HEROES/A.txt"), "archive_unsafe"), (("readme.txt",), "not_mod"), ((), "empty")])
def test_an_unsafe_or_foreign_zip_leaves_nothing_behind(add, tmp_path, names, reason):
    view = add(archive(tmp_path / "x.zip", *names))
    assert view.rejected == (("x.zip", reason),) and not view.added
    assert not (add.root / "user_mods").exists() or not list((add.root / "user_mods").iterdir())
    assert not (tmp_path / "out").exists() and not (add.root / "out").exists()


def test_a_pack_copied_over_the_game_brings_its_own_mods(add, tmp_path):
    pack = tmp_path / "download" / "pack"
    for name in ("heroes", "effects", "shared", "scripts"):
        (pack / name).mkdir(parents=True)
    (pack / "Darkest.exe").write_bytes(b"MZ")
    mod(pack / "mods" / "inside", "inside")
    view = add(tmp_path / "download")
    assert [(ref.source_type, name) for ref, name in view.added] == [(SourceType.USER_CUSTOM, "pack"), (SourceType.USER_CUSTOM, "inside")]
    assert not view.rejected


def test_drop_rules_for_folders(add, tmp_path):
    broken = tmp_path / "broken.zip"
    broken.write_bytes(b"not a zip")
    assert add(broken).rejected[0][1] == "unreadable"
    game = tmp_path / "game"
    for name in GAME_FOLDERS:          # with only a few of them it would be a pack copied over the game
        (game / name).mkdir(parents=True)
    (game / "Darkest.exe").write_bytes(b"MZ")
    assert add(game).rejected == (("game", "game_folder"),)
    assert add(tmp_path / "gone").rejected[0][1] == "missing"
    assert add(add.root / "user_mods").rejected[0][1] == "missing"
    (add.root / "workspaces" / "heroes").mkdir(parents=True)
    assert add(add.root / "workspaces").rejected[0][1] == "protected"
    # Mods in the game's own folder and the Workshop folder keep their type; project.xml stands for its folder.
    assert add(mod(game / "mods" / "local")).added[0][0].source_type is SourceType.LOCAL_MOD
    assert add(mod(tmp_path / "262060" / "123")).added[0][0].source_type is SourceType.STEAM_MOD
    mine = mod(tmp_path / "mine", "내 것")
    assert add(mine / "project.xml").added[0][1] == "내 것"
    assert add(mine).known == ("내 것",)
    inside = mod(mine / "inner")
    assert add(inside).rejected == (("inner", "overlap"),)


def test_add_needs_confirmation():
    with pytest.raises(ValueError):
        ReadCommand(ReadOperation.ADD_MODS, path="/x")


# -- made mods ---------------------------------------------------------
def save(storage, title, saved_at="2026-12-20T10:00:00+00:00", key=None):
    project = SavedProject(key or uuid4(), 0, saved_at, [WorkspaceFile(uuid4(), "project.xml", f"<project><Title>{title}</Title></project>".encode())])
    storage.save(project)
    return project.workspace_id


def test_made_mods_are_counted_by_kind_and_first_export(tmp_path):
    storage = FileWorkspaceSaveStorage(tmp_path)
    merged, new, old = save(storage, "합본"), save(storage, "새것", "2099-01-01T00:00:00+00:00"), save(storage, "예전")
    note_kind(storage, merged, MERGED)
    note_kind(storage, new, CREATED)
    note_export(storage, new)
    (tmp_path / "exports" / f"20261201-090000_{str(old)[:8]}").mkdir(parents=True)      # made before the history file
    service = HomeOverviewService(storage)
    view = service.works()
    assert view.counts(MERGED) == (0, 1) and view.counts(CREATED) == (2, 0) and view.counts(EDITED) == (0, 0)
    assert view.items[0].title == "새것" and view.items[0].changed_after_export
    (tmp_path / "workspaces" / f"{uuid4()}.json").write_text("{")
    (tmp_path / "work_history.json").write_text("broken")
    again = service.works()
    assert again.unreadable == 1 and len(again.items) == 3
    storage.delete(merged)
    assert len(service.works().items) == 2


def test_the_page_shows_made_mods(home, tmp_path):
    storage = FileWorkspaceSaveStorage(tmp_path / "app")
    note_export(storage, save(storage, "끝난 모드"))
    save(storage, "하는 중")
    window = home()
    card = window.home_purpose.status.works
    wait_for(lambda: card.data is not None)
    assert card.total.text() == "2개" and card.sub.text() == "완성 1개, 만드는 중 1개"
    assert len(card.latest) == 2 and [r.parts for r in card.chart.rows] == [(0, 0), (1, 1), (0, 0)]
    card.latest[0].click()
    assert window.state.active_route == "data.export"


# -- order and settings ------------------------------------------------
def test_dragging_a_shortcut_changes_the_saved_order(home):
    window = home()
    section = window.home_purpose.shortcuts
    app.processEvents()
    first, *_, last = shown = section.visible_items()
    source, target = section.buttons[first], section.buttons[last]
    QTest.mousePress(source, Qt.MouseButton.LeftButton, pos=QPoint(20, 10))
    QTest.mouseMove(source, QPoint(60, 14))
    QTest.mouseMove(source, source.mapFromGlobal(target.mapToGlobal(QPoint(30, 12))))
    assert target.property("dropTarget") is True
    QTest.mouseRelease(source, Qt.MouseButton.LeftButton, pos=source.mapFromGlobal(target.mapToGlobal(QPoint(30, 12))))
    assert section.visible_items() == (*shown[1:], first) and window.state.active_route == "home"
    assert section.step(first, -1) and section.visible_items()[-2] == first
    assert home().home_purpose.shortcuts.visible_items() == section.visible_items()
    section.buttons[first].click()
    assert window.state.active_route == first.route_id


def test_settings_arrange_the_page_at_once(home):
    window = home()
    page = window.home_purpose
    page.arrange_button.click()
    assert window.state.active_route == "settings" and window.preference_panel.section_id == "CFG-08"
    settings = window.preference_panel.home
    box = settings.sections
    box.list.item(HOME_SECTIONS.index("add")).setCheckState(Qt.CheckState.Unchecked)
    box.list.setCurrentRow(HOME_SECTIONS.index("doors"))
    box.up.click()
    settings.doors.list.item(1).setCheckState(Qt.CheckState.Unchecked)
    assert not window.preference_panel.dirty()
    window.open_route("home")
    app.processEvents()
    assert page.adding.isHidden() and not page.doors.isHidden() and "b" not in page.cards
    assert page.doors.y() < page.shortcuts.y()
    again = home()
    assert again.home_purpose.visible_sections() == ("picture", "status", "doors", "shortcuts", "links")
    again.preference_panel.home.sections.reset.click()
    assert again.home_purpose.visible_sections() == HOME_SECTIONS
    again.home_purpose.arrange_sections(HOME_SECTIONS, HOME_SECTIONS)
    assert not again.home_purpose.empty.isHidden() and not again.home_purpose.arrange_button.isHidden()


def test_layout_file_from_an_older_or_newer_version():
    data = UiLayout().to_json()
    del data["home_sections"], data["home_sections_hidden"]
    assert UiLayout.from_json(data) == UiLayout()
    data.update(home_sections=["doors", "later", "doors"], home_sections_hidden=["add", "later"])
    value = UiLayout.from_json(data)
    assert value.home_sections == ("doors", "picture", "status", "add", "shortcuts", "links") and value.home_sections_hidden == {"add"}
    with pytest.raises(ValueError):
        UiLayout(home_sections=("doors",))
