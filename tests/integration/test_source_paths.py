"""Registering games and mods: folders of mods, moved folders, a second game and packs copied over the game.
Synthetic folders only; offscreen Qt."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import shutil
import time

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog

from dd_viewer.bootstrap import READ_ROUTES, create_preferences, create_read_session
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.settings.app_preferences import AppPreferencesStorage
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.shared.contracts.query import PageRequest, Query
from dd_viewer.shared.contracts.read_session import SOURCE_TYPES, ReadCommand, ReadOperation as R
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceStatus, SourceType
from dd_viewer.shared.models.preferences import SettingsSnapshot

BASE, LOCAL, STEAM, CUSTOM = SOURCE_TYPES


def folder(path, effect, *, title=None, game=False):
    for name in ("effects", *(("heroes", "shared") if game else ())):
        (path / name).mkdir(parents=True, exist_ok=True)
    (path / "effects" / "a.effects.darkest").write_text(f'effect: .name "{effect}"', encoding="utf-8")
    if title:
        (path / "project.xml").write_text(f"<project><Title>{title}</Title></project>", encoding="utf-8")
    if game:
        (path / "_windows").mkdir(exist_ok=True)
        (path / "_windows" / "Darkest.exe").write_bytes(b"MZ")
    return path


@pytest.fixture
def steam(tmp_path):
    """A Steam library with the game, two local mods, two Workshop mods and Black Reliquary with one mod."""
    apps = tmp_path / "library" / "steamapps"
    game = folder(apps / "common" / "DarkestDungeon", "find_game", game=True)
    for name in ("one", "two"):
        folder(game / "mods" / name, "find_" + name, title=name)
        folder(apps / "workshop" / "content" / "262060" / ("11" + str(len(name)) + name), "find_ws_" + name, title="ws " + name)
    other = folder(apps / "common" / "Black Reliquary", "find_reliquary", game=True)
    for hero in ("dredge", "judicator"):
        (other / "heroes" / hero).mkdir()
        (other / "heroes" / hero / f"{hero}.info.darkest").write_text("", encoding="utf-8")
    folder(other / "mods" / "br_mod", "find_br_mod", title="br mod")
    return apps


class Session:
    def __init__(self, app_root, protected=()):
        storage = AppPreferencesStorage(app_root, SettingsSnapshot())
        self.session = create_read_session(registration_storage=storage, app_root=app_root, protected_roots=(app_root, *protected))

    def run(self, op, **values):
        return self.session.execute(ReadCommand(op, **values), lambda: False)

    def preview(self, path, kind):
        return self.run(R.PREVIEW, path=str(path), source_type=kind).data

    def register(self, path, kind):
        """Register and read, as the screen does."""
        result = self.run(R.REGISTER, token=self.preview(path, kind).token, confirmed=True)
        if result.data is not None and result.data.refresh_ref is not None:
            for ref in (result.data.refresh_ref, *result.data.pending):
                assert self.on(R.REFRESH, ref).status is ResultStatus.OK
        return result

    def on(self, op, ref, **values):
        return self.run(op, source_id=ref.source_id, source_revision=ref.source_revision, confirmed=True, **values)

    def rows(self):
        return self.run(R.LIST).data.rows

    def row(self, name):
        return next(r for r in self.rows() if os.path.basename(r.path) == name)

    def found(self):
        page = self.run(R.SEARCH, query=Query("GLOBAL", "english", text="find_", page_request=PageRequest(50)), source_types=SOURCE_TYPES).data
        return sorted(h.record_ref.data_id[5:] for h in page.items)


@pytest.fixture
def session(tmp_path):
    made = []
    def make(**options):
        made.append(Session(tmp_path / "app", **options))
        return made[-1]
    yield make
    for s in made:
        s.session.close()


@pytest.mark.parametrize("kind, pick, titles", [(LOCAL, "common/DarkestDungeon/mods", ["one", "two"]),
    (LOCAL, "common/DarkestDungeon", ["one", "two"]), (STEAM, "workshop/content/262060", ["ws one", "ws two"]),
    (STEAM, "common/DarkestDungeon", ["ws one", "ws two"]), (LOCAL, "common/DarkestDungeon/mods/one", ["one"])])
def test_a_folder_of_mods_registers_every_mod(steam, session, kind, pick, titles):
    s = session()
    s.register(steam / "common" / "DarkestDungeon", BASE)
    seen = s.preview(steam / pick, kind)
    assert [name for _, name in seen.found] == titles and {k for k, _ in seen.found} == {kind}
    done = s.register(steam / pick, kind).data
    assert done.added == len(titles) and all(r.scan_state == "READY" for r in s.rows())
    assert s.preview(steam / pick, kind).known == len(titles) and not s.preview(steam / pick, kind).found
    assert s.register(steam / pick, kind).data.message_key == "source.already_registered"


def test_place_decides_the_type_and_refusals_say_why(steam, session, tmp_path):
    game = steam / "common" / "DarkestDungeon"
    s = session(protected=(tmp_path / "library" / "DD Viewer",))
    s.register(game, BASE)
    assert s.preview(game / "mods" / "one", STEAM).found == ((LOCAL, "one"),)      # used to fail as "invalid session request"
    empty = tmp_path / "x" / "mods"
    empty.mkdir(parents=True)
    assert s.preview(empty, LOCAL).reasons == ("no mods in folder",)
    mine = folder(tmp_path / "mine", "find_mine", title="mine")
    s.register(mine, CUSTOM)
    again = s.register(mine, LOCAL)
    assert again.status is ResultStatus.ERROR and again.errors[0].message_key == "alpha.sourcepaths.refused.other_type"
    inside = s.register(folder(mine / "deeper", "find_deeper", title="deeper"), CUSTOM)
    assert inside.errors[0].message_key == "alpha.sourcepaths.refused.overlap"
    around = s.register(folder(tmp_path / "library", "find_library", title="library"), CUSTOM)
    assert around.errors[0].message_key == "alpha.sourcepaths.refused.protected"
    assert dict(s.run(R.LIST).data.suggested) == {LOCAL: str(game / "mods"), STEAM: str(steam / "workshop" / "content" / "262060")}


def test_a_moved_library_is_connected_again_with_its_mods(steam, session, tmp_path):
    s = session()
    for pick, kind in (("common/DarkestDungeon", BASE), ("common/DarkestDungeon/mods", LOCAL), ("workshop/content/262060", STEAM)):
        s.register(steam / pick, kind)
    ids = {r.ref.source_id for r in s.rows()}
    s.session.close()
    new = tmp_path / "other disk" / "steamapps"
    new.parent.mkdir()
    steam.rename(new)
    s = session()                                                    # the program is started again
    assert {r.observation for r in s.rows()} == {SourceStatus.MISSING}
    seen = s.preview(new / "common" / "DarkestDungeon", BASE)
    assert seen.moved == ("DarkestDungeon", str(steam / "common" / "DarkestDungeon"))
    assert s.register(new / "common" / "DarkestDungeon", BASE).data.added == 5
    assert {r.ref.source_id for r in s.rows()} == ids and {r.scan_state for r in s.rows()} == {"READY"}
    assert s.found() == ["game", "one", "two", "ws_one", "ws_two"]


def test_relocating_to_a_copy_and_to_a_folder_put_back(steam, session, tmp_path):
    game = steam / "common" / "DarkestDungeon"
    s = session()
    s.register(game, BASE)
    row = s.row("DarkestDungeon")
    copy = tmp_path / "copy"
    shutil.copytree(game, copy)
    shutil.rmtree(game)                                              # another disk: nothing links the two folders
    assert s.preview(copy, BASE).moved is None
    moved = s.on(R.RELOCATE, row.ref, token=s.preview(copy, BASE).token).data
    assert moved.refresh_ref.source_id == row.ref.source_id and s.on(R.REFRESH, moved.refresh_ref).status is ResultStatus.OK
    assert [r.path for r in s.rows()] == [str(copy)] and s.found() == ["game"]
    wrong = s.on(R.RELOCATE, moved.refresh_ref, token=s.preview(folder(tmp_path / "mod", "find_mod", title="mod"), CUSTOM).token)
    assert wrong.status is ResultStatus.ERROR and [r.path for r in s.rows()] == [str(copy)]
    # The same path with a new folder in it (reinstalled game).
    copy.rename(tmp_path / "away")
    shutil.copytree(tmp_path / "away", copy)
    assert s.on(R.REFRESH, moved.refresh_ref).data.rows[0].scan_state == "UNAVAILABLE"
    assert s.register(copy, BASE).status is ResultStatus.OK and s.rows()[0].scan_state == "READY" and len(s.rows()) == 1


def test_a_mods_folder_that_appears_later_does_not_block_the_game(tmp_path, session):
    game = folder(tmp_path / "game", "find_game", game=True)
    s = session()
    s.register(game, BASE)
    folder(game / "mods" / "late", "find_late", title="late")
    assert s.on(R.REFRESH, s.rows()[0].ref).status is ResultStatus.OK
    assert s.register(game / "mods", LOCAL).data.added == 1 and s.found() == ["game", "late"]


def test_black_reliquary_is_a_second_game_and_one_is_shown_at_a_time(steam, session):
    s = session()
    for pick, kind in (("common/DarkestDungeon", BASE), ("common/DarkestDungeon/mods/one", LOCAL), ("common/Black Reliquary", BASE),
                       ("common/Black Reliquary/mods", LOCAL), ("workshop/content/262060", STEAM)):
        s.register(steam / pick, kind)
    assert s.row("Black Reliquary").note == "reliquary" and s.row("DarkestDungeon").note == ""
    assert {os.path.basename(r.path) for r in s.rows() if not r.in_use} == {"Black Reliquary", "br_mod"}
    assert s.found() == ["game", "one", "ws_one", "ws_two"]
    assert s.on(R.USE_GAME, s.row("Black Reliquary").ref).status is ResultStatus.OK
    assert s.found() == ["br_mod", "reliquary", "ws_one", "ws_two"]
    s.session.close()
    s = session()                                                    # the choice is kept
    assert s.row("Black Reliquary").in_use and not s.row("DarkestDungeon").in_use and not s.row("one").in_use
    assert s.on(R.USE_GAME, s.row("one").ref).status is ResultStatus.ERROR


def test_a_pack_copied_over_the_game_is_recognized(steam, session, tmp_path):
    s = session()
    s.register(steam / "common" / "DarkestDungeon", BASE)
    pack = folder(tmp_path / "download" / "pack files", "find_pack", game=True)       # brings a Darkest.exe as well
    folder(pack / "mods" / "in pack", "find_in_pack", title="in pack")
    seen = s.preview(tmp_path / "download", CUSTOM)
    assert seen.found == ((CUSTOM, "pack files"), (CUSTOM, "in pack")) and "overwrite pack" in seen.reasons
    s.register(tmp_path / "download", CUSTOM)
    assert s.row("pack files").note == "overwrite" and s.row("in pack").note == ""
    assert s.found() == ["game", "in_pack", "pack"]                  # each file is read once
    folder(pack / "mods" / "added", "find_added", title="added")
    again = s.preview(pack / "mods", LOCAL)                          # known mods are counted whatever their type
    assert again.found == ((LOCAL, "added"),) and again.known == 1
    assert s.register(pack / "mods", LOCAL).data.added == 1 and s.row("in pack").ref.source_type is CUSTOM


# -- the screen -----------------------------------------------------------
@pytest.fixture
def screen(tmp_path):
    app = QApplication.instance() or QApplication([])
    opened = []

    def wait(bridge):
        end = time.monotonic() + 10
        while time.monotonic() < end:
            app.processEvents()
            if not bridge.busy:
                app.processEvents()
                if not bridge.busy:
                    return
            time.sleep(.002)
        raise AssertionError("timed out")

    def start():
        root = tmp_path / "app"
        storage = AppPreferencesStorage(root, SettingsSnapshot(ui_language="koreana", game_language="koreana"))
        nav = RouteRegistry(enabled_routes=READ_ROUTES)
        favorites, settings = create_preferences(nav, ui_language="koreana", storage=storage)
        bridge = TaskBridge(lambda: create_read_session(registration_storage=storage, app_root=root))
        window = AppShell(nav, "test", bridge, favorites=favorites, settings_service=settings, app_data_root=root)
        window.show()
        panel = window.read_panel
        panel.asked = []
        panel.confirm = lambda message: panel.asked.append(message) or True
        panel.wait = lambda: wait(bridge)
        panel.load_sources()
        panel.wait()
        opened.append((window, bridge))
        return window, panel

    def stop():
        while opened:
            window, bridge = opened.pop()
            bridge.cancel()
            wait(bridge)
            window.close()
            assert bridge.shutdown()
        app.processEvents()
    start.stop = stop
    yield start
    stop()


def test_each_type_gets_its_own_path_and_can_be_registered_in_turn(steam, screen, monkeypatch):
    window, panel = screen()
    game = steam / "common" / "DarkestDungeon"
    window.open_route("data.base")
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a: str(game))
    panel.browse.click(); panel.wait()                               # picking previews at once
    assert panel.register.isEnabled() and "DarkestDungeon" in panel.preview_note.text()
    panel.register.click(); panel.wait()
    assert panel.path.text() == "" and panel.rows[0].scan_state == "READY"
    for route, folder_, count in (("data.local", game / "mods", 3), ("data.steam", steam / "workshop" / "content" / "262060", 5)):
        window.open_route(route)
        assert panel.path.text() == str(folder_)                     # not the game folder that was typed before
        panel.preview.click(); panel.wait()
        panel.register.click(); panel.wait()
        assert len(panel.rows) == count and {r.scan_state for r in panel.rows} == {"READY"}
        assert "2개" in panel.preview_note.text()
    window.open_route("data.custom")
    assert panel.path.text() == "" and not panel.register.isEnabled()
    # The drop-down of the settings page works the same way, and a typed path stays.
    window.open_route("settings")
    panel.preference = window.preference_panel.sections
    panel.preference.setCurrentIndex(panel.preference.findData("CFG-02"))
    assert panel.refresh.isVisibleTo(panel) and panel.remove.isVisibleTo(panel) and panel.relocate.isVisibleTo(panel)
    panel.path.setText("typed")
    panel.kind.setCurrentIndex(panel.kind.findData("local_mod"))
    assert panel.path.text() == "typed"


def test_moved_game_after_a_restart(steam, screen, monkeypatch, tmp_path):
    window, panel = screen()
    game = steam / "common" / "DarkestDungeon"
    window.open_route("data.base")
    panel.path.setText(str(game)); panel.preview.click(); panel.wait(); panel.register.click(); panel.wait()
    screen.stop()
    new = tmp_path / "games" / "DD"
    shutil.copytree(game, new)
    shutil.rmtree(game)
    window, panel = screen()
    window.open_route("data.base")
    assert window.ui("alpha.sourcepaths.state.missing") in panel.source_list.item(0).text()
    for button in (panel.browse, panel.refresh, panel.relocate, panel.remove):
        assert button.isVisibleTo(panel) and button.isEnabled()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a: str(steam))     # not a game: explained, nothing changes
    shutil.rmtree(steam / "common" / "Black Reliquary")
    panel.relocate.click(); panel.wait()
    assert window.ui("alpha.sourcepaths.advice.base_game") in panel.preview_note.text() and panel.rows[0].path == str(game)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a: str(new))
    panel.relocate.click(); panel.wait(); panel.wait()
    assert str(new) in panel.asked[-1]
    assert panel.rows[0].path == str(new) and panel.rows[0].scan_state == "READY"
    assert panel.preview_note.text() == window.ui("alpha.sourcepaths.relocated")


def test_choosing_the_game_that_is_shown(steam, screen):
    window, panel = screen()
    window.open_route("data.base")
    assert not panel.use_game.isVisibleTo(panel)
    for name in ("DarkestDungeon", "Black Reliquary"):
        panel.path.setText(str(steam / "common" / name)); panel.preview.click(); panel.wait(); panel.register.click(); panel.wait()
    assert "DarkestDungeon" in panel.preview_note.text() and len(panel.rows) == 1 and len(panel.all_rows) == 2
    panel.source_list.setCurrentRow(next(i for i, r in enumerate(panel.all_rows) if r.note == "reliquary"))
    assert panel.use_game.isVisibleTo(panel) and panel.use_game.isEnabled()
    panel.use_game.click(); panel.wait()
    assert [os.path.basename(r.path) for r in panel.rows] == ["Black Reliquary"] and not panel.use_game.isEnabled()


def test_folders_can_be_registered_while_the_game_is_being_read(steam, screen, monkeypatch):
    """Reading a whole game takes a minute or more; the other types must not wait for it."""
    from threading import Event
    from dd_viewer.backend.services.common import scanner
    gate, started, plain = Event(), Event(), scanner.scan

    def slow(scope, *, cancelled, **options):
        started.set()
        while not gate.is_set():
            if cancelled():
                break
            time.sleep(.002)
        return plain(scope, cancelled=cancelled, **options)
    monkeypatch.setattr(scanner, "scan", slow)
    window, panel = screen()
    bridge = window.bridge

    def until(done):
        end = time.monotonic() + 10
        while not done():
            assert time.monotonic() < end
            QApplication.processEvents()
            time.sleep(.002)
    try:
        window.open_route("data.base")
        panel.path.setText(str(steam / "common" / "DarkestDungeon")); panel.preview.click(); panel.wait()
        panel.register.click()
        until(lambda: started.is_set() and bridge.accepting_aside)
        for route, total in (("data.local", 3), ("data.steam", 5)):
            window.open_route(route)
            assert panel.path.isEnabled() and panel.browse.isEnabled() and panel.browse_many.isEnabled() and panel.kind.isEnabled()
            panel.preview.click()
            until(lambda: panel.candidate is not None)
            assert panel.register.isEnabled() and not panel.refresh.isEnabled()
            panel.register.click()
            until(lambda: len(panel.all_rows) == total)
            assert bridge.busy and "개 남았습니다" in panel.preview_note.text()
        panel.path.setText(str(steam / "workshop")); panel.preview.click()              # an error is shown beside the button
        until(lambda: not bridge._aside and panel.preview_note.text())
        assert bridge.busy
    finally:
        gate.set()
    panel.wait()
    assert {r.scan_state for r in panel.all_rows} == {"READY"} and not panel.read_queue


def test_what_was_read_is_there_after_a_restart(steam, screen, monkeypatch):
    from dd_viewer.backend.services.common import scanner
    scans, plain = [], scanner.scan
    monkeypatch.setattr(scanner, "scan", lambda scope, **o: scans.append(scope.root.name) or plain(scope, **o))
    window, panel = screen()
    game = steam / "common" / "DarkestDungeon"
    for route, path in (("data.base", game), ("data.local", game / "mods")):
        window.open_route(route)
        panel.path.setText(str(path)); panel.preview.click(); panel.wait(); panel.register.click(); panel.wait()
    files = [r.committed_files for r in panel.rows]
    screen.stop()
    (game / "mods" / "two" / "effects" / "a.effects.darkest").write_text('effect: .name "find_changed"', encoding="utf-8")
    scans.clear()
    window, panel = screen()
    assert scans == [] and [r.scan_state for r in panel.rows] == ["READY", "READY", "CHANGED"]
    assert [r.committed_files for r in panel.rows] == files
    window.open_route("data.local")
    assert "바뀜" in panel.source_list.item(1).text() and "1개" in panel.source_note.text()
    panel.run_source_action(); panel.wait()                          # reads the changed one only
    assert scans == ["two"] and {r.scan_state for r in panel.rows} == {"READY"}


def test_the_saved_index_is_used_only_when_it_can_be_trusted(steam, tmp_path):
    from dd_viewer.bootstrap import INDEX_FOLDER
    app = tmp_path / "app"
    first = Session(app)
    first.register(steam / "common" / "DarkestDungeon", BASE)
    first.register(steam / "workshop" / "content" / "262060", STEAM)
    seen = first.found()
    second = Session(app)                                            # a second window: its own index, nothing is lost
    assert {r.scan_state for r in second.rows()} == {"NOT_SCANNED"}
    second.session.close(); first.session.close()

    again = Session(app)
    assert again.found() == seen
    again.on(R.REMOVE, again.rows()[1].ref)
    assert again.on(R.REFRESH, again.rows()[0].ref).status is ResultStatus.OK       # generations go on after a restart
    left = again.found()
    assert len(left) == len(seen) - 1
    again.session.close()
    again = Session(app)
    assert again.found() == left
    again.session.close()

    file = app / INDEX_FOLDER / "index.sqlite"
    for damage in (b"not a database" * 100, b""):
        file.write_bytes(damage)
        made = Session(app)
        assert {r.scan_state for r in made.rows()} == {"NOT_SCANNED"}
        assert made.on(R.REFRESH, made.rows()[0].ref).status is ResultStatus.OK
        made.session.close()
        made = Session(app)
        assert made.rows()[0].scan_state == "READY"
        made.session.close()


def test_another_version_reads_the_originals_again(tmp_path):
    from dd_viewer.backend.index.store import saved_store
    store = saved_store(tmp_path, "one")
    with store._write_transaction():
        store._db.execute("UPDATE index_meta SET revision=7")
    store.close()
    store = saved_store(tmp_path, "one")
    assert store.revision == 7
    store.close()
    store = saved_store(tmp_path, "two")
    assert store.revision == 0
    store.distrust(); store.close()
    assert not list(tmp_path.glob("index.sqlite*"))


def test_a_replaced_folder_does_not_show_the_old_content(steam, session, tmp_path):
    made = session()
    made.register(steam / "common" / "DarkestDungeon", BASE)
    made.session.close()
    game = steam / "common" / "DarkestDungeon"
    game.rename(tmp_path / "away")
    folder(game, "find_other", game=True)
    made = session()
    assert made.rows()[0].scan_state == "NOT_SCANNED" and made.found() == []


def test_several_games_are_registered_at_once_under_their_folder_names(steam, session, screen):
    common = steam / "common"
    folder(common / "Tool", "find_tool")                             # has files of a game, is not one
    window, panel = screen()
    window.open_route("data.base")
    # Picked one by one, the way the dialog returns them (it adds the folder it is in).
    (common / "Notes").mkdir()
    panel.pick_folders([str(common), str(common / "Black Reliquary"), str(common / "DarkestDungeon"), str(common / "Notes" )]); panel.wait()
    note = panel.preview_note.text()
    assert "2개를 찾았습니다: DarkestDungeon, Black Reliquary" in note and "Notes" in note
    panel.register.click(); panel.wait()
    assert [r.path for r in panel.all_rows if r.scan_state == "READY"] == [str(common / "DarkestDungeon"), str(common / "Black Reliquary")] and len(panel.all_rows) == 2
    assert "기본 게임 · DarkestDungeon" in panel.source_list.item(0).text()
    assert [r.in_use for r in panel.all_rows] == [True, False]
    screen.stop()


def test_the_folder_around_the_games_finds_all_of_them(steam, session):
    view = session().preview(steam / "common", BASE)
    assert [name for _, name in view.found] == ["DarkestDungeon", "Black Reliquary"]
