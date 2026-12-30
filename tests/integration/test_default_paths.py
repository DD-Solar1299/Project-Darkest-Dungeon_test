"""Default folders: the installed games and their mods are found by name and registered without any setting.
Synthetic folders only; offscreen Qt."""
import os
import shutil
import sys
import time

import pytest
from PySide6.QtWidgets import QApplication

from dd_viewer.backend.discovery import sources as discovery
from dd_viewer.backend.services.common import source as source_service
from dd_viewer.shared.contracts.read_session import ReadOperation as R
from dd_viewer.shared.contracts.result import ResultStatus
from tests.integration.test_source_paths import BASE, CUSTOM, LOCAL, STEAM, Session, folder, screen, session, steam  # noqa: F401 (fixtures)


@pytest.fixture
def installed(monkeypatch):
    """Say which Steam libraries and drives this computer has."""
    def use(*libraries, drives=()):
        monkeypatch.setattr(source_service, "steam_libraries", lambda *a: tuple(libraries))
        monkeypatch.setattr(source_service, "fixed_drives", lambda: tuple(drives))
    use()
    return use


def names(rows, kind=None):
    return [os.path.basename(r.path) for r in rows if kind is None or r.ref.source_type is kind]


def test_games_are_found_by_name_wherever_they_are(tmp_path):
    first, second = tmp_path / "a" / "steamapps" / "common", tmp_path / "b" / "steamapps" / "common"
    (first / "DarkestDungeon").mkdir(parents=True)                       # left over from a removed game: no data
    folder(first / "DarkestDungeonII", "x")                              # another game
    game = folder(second / "darkest dungeon", "x", game=True)
    libraries = (tmp_path / "a", tmp_path / "b")
    assert discovery.default_games(libraries) == {"original": game}
    copy = folder(first / "DarkestDungeon - copy", "x", game=True)
    assert discovery.default_games(libraries)["original"] == game        # the exact name wins
    shutil.rmtree(game)
    assert discovery.default_games(libraries)["original"] == copy
    drive = tmp_path / "drive"
    other = folder(drive / "GOG Games" / "Black Reliquary", "x", game=True)
    assert discovery.default_games(libraries, (drive,)) == {"original": copy, "reliquary": other}
    assert discovery.default_games(()) == {}
    assert all(p.is_dir() for p in discovery.steam_libraries(sys.platform, tmp_path))      # the registry on Windows
    assert all(d.is_dir() for d in discovery.fixed_drives()) and bool(discovery.fixed_drives()) is (os.name == "nt")


def test_defaults_are_registered_once_and_removed_ones_stay_removed(steam, session, installed):
    installed(steam.parent)
    made = session()
    result = made.run(R.DEFAULTS)
    rows = result.data.rows
    assert names(rows) == ["DarkestDungeon", "Black Reliquary", "one", "two", "113one", "113two"]
    assert all(r.default for r in rows) and [r.in_use for r in rows] == [True, False, True, True, True, True]
    assert [k for k, _ in result.data.defaults] == [BASE, BASE, LOCAL, STEAM]
    assert made.run(R.DEFAULTS).data.added == 0
    made.on(R.REMOVE, rows[2].ref)
    folder(steam / "common" / "DarkestDungeon" / "mods" / "three", "find_three", title="three")
    made.session.close()
    made = session()
    assert not any(r.default for r in made.rows())                       # known after the first look
    assert names(made.run(R.DEFAULTS).data.rows, LOCAL) == ["two", "three"]      # new mods come, removed ones do not
    assert sorted(names(made.run(R.DEFAULTS, confirmed=True).data.rows, LOCAL)) == ["one", "three", "two"]


def test_a_game_chosen_by_the_user_is_kept(steam, session, installed, tmp_path):
    mine = folder(tmp_path / "mine" / "MyCopy", "find_mine", game=True)
    folder(mine / "mods" / "own", "find_own", title="own")
    installed(steam.parent)
    made = session()
    made.register(mine, BASE)
    rows = made.run(R.DEFAULTS).data.rows
    assert names(rows, BASE) == ["MyCopy", "Black Reliquary"] and names(rows, LOCAL) == ["own"]
    assert [r.default for r in rows if r.ref.source_type is BASE] == [False, True]
    shutil.rmtree(mine)                                                  # gone: the installed game takes its place
    rows = made.run(R.DEFAULTS).data.rows
    assert next(r for r in rows if r.in_use and r.ref.source_type is BASE).path == str(steam / "common" / "DarkestDungeon")


def test_nothing_installed_is_no_error(session, installed):
    result = session().run(R.DEFAULTS)
    assert result.status is ResultStatus.OK and result.data.rows == () and result.data.defaults == ()


def settle(panel):
    end = time.monotonic() + 20
    while panel.starting or panel.bridge.busy:
        assert time.monotonic() < end
        QApplication.processEvents()
        time.sleep(.002)


def test_first_start_needs_no_setting(steam, screen, installed):
    installed(steam.parent)
    window, panel = screen()
    panel.load_sources(defaults=True)
    settle(panel)
    assert panel.asked == [] and {r.scan_state for r in panel.rows} == {"READY"} and len(panel.rows) == 5
    other = next(r for r in panel.all_rows if r.note == "reliquary")
    assert other.scan_state == "NOT_SCANNED"                             # read when it is shown first
    window.open_route("data.base")
    assert "기본 게임 · DarkestDungeon · 기본 경로" in panel.source_list.item(0).text()
    assert "기본 경로: " + str(steam / "common" / "DarkestDungeon") in panel.kind_hint.text()
    panel.source_list.setCurrentRow(1)
    panel.use_game.click(); panel.wait()
    assert [r.scan_state for r in panel.rows if r.ref.source_type is BASE] == ["READY"]
    panel.find_defaults.click(); panel.wait(); settle(panel)
    assert panel.preview_note.text() == window.ui("alpha.sourcepaths.defaults_known")


def test_a_waiting_screen_goes_before_the_next_source(steam, screen, installed):
    from PySide6.QtCore import QTimer
    from dd_viewer.shared.contracts.read_session import ReadCommand
    installed(steam.parent)
    window, panel = screen()
    order, asked = [], []

    def heard(*_):
        order.append(sum(r.scan_state == "READY" for r in panel.rows))
        if order[-1] == 1 and not asked:             # the game was read; the mods still wait
            asked.append(1)
            QTimer.singleShot(0, lambda: asked.append(window.bridge.submit(ReadCommand(R.LIST))))
    window.bridge.completed.connect(heard)
    panel.load_sources(defaults=True)
    settle(panel)
    assert len(asked) == 2 and {r.scan_state for r in panel.rows} == {"READY"}


def test_the_program_starts_without_a_game(screen, installed):
    window, panel = screen()
    panel.load_sources(defaults=True)
    settle(panel)
    window.open_route("data.steam")
    assert window.ui("alpha.sourcepaths.no_default") in panel.kind_hint.text() and panel.browse.isEnabled()
    panel.find_defaults.click(); panel.wait(); settle(panel)
    assert panel.preview_note.text() == window.ui("alpha.sourcepaths.defaults_none")
    for route in ("home", "settings", "data.export"):
        assert window.open_route(route).supported


def test_closing_stops_the_reading_the_program_started(steam, screen, installed, monkeypatch):
    from dd_viewer.backend.services.common import scanner
    reading = []

    def endless(scope, *, cancelled, **options):
        reading.append(scope.root.name)
        while not cancelled():
            time.sleep(.002)
        return plain(scope, cancelled=cancelled, **options)
    plain = scanner.scan
    monkeypatch.setattr(scanner, "scan", endless)
    installed(steam.parent)
    window, panel = screen()
    panel.load_sources(defaults=True)
    end = time.monotonic() + 10
    while not reading:
        assert time.monotonic() < end
        QApplication.processEvents()
    window.close()
    while window.isVisible():
        assert time.monotonic() < end
        QApplication.processEvents()
    assert reading == ["DarkestDungeon"]
