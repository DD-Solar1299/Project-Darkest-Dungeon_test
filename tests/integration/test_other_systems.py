"""Linux and macOS: where the game is, folders reached through links, the socket and export refusals.
Synthetic folders only; the system is named by hand so that every rule is checked on every computer."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
import sys

import pytest

from dd_viewer import launcher
from dd_viewer.api import server
from dd_viewer.backend.discovery.sources import game_data_folder, inspect_root, steam_game_folder
from dd_viewer.backend.io_readonly import picked_path
from dd_viewer.backend.save.reader import read_profile
from dd_viewer.backend.services.analysis import process_usage
from dd_viewer.backend.services.common.extensions import ExtensionService
from dd_viewer.backend.services.common.mod_drop import add_mods, look
from dd_viewer.backend.settings.registration import RegistrationRepository
from dd_viewer.backend.settings.session_storage import SessionRegistrationStorage
from dd_viewer.backend.services.common.source import SourceService, workshop_folder
from dd_viewer.backend.settings.workspace_export import refuse_reason
from dd_viewer.shared.models.extensions import EXTERNAL
from dd_viewer.shared.models.identity import SourceStatus, SourceType

BASE, LOCAL, STEAM = SourceType.BASE_GAME, SourceType.LOCAL_MOD, SourceType.STEAM_MOD
posix = pytest.mark.skipif(os.name == "nt", reason="links and sockets of Linux and macOS")


def data(folder):
    for name in ("heroes", "effects", "shared"):
        (folder / name).mkdir(parents=True)
    return folder


def mod(folder, title):
    (folder / "effects").mkdir(parents=True)
    (folder / "project.xml").write_text(f"<project><Title>{title}</Title></project>", encoding="utf-8")
    return folder


def linux_game(steam):
    game = data(steam / "steamapps" / "common" / "DarkestDungeon")
    (game / "_linux").mkdir()
    (game / "_linux" / "darkest.bin.x86_64").write_bytes(b"\x7fELF")
    mod(game / "mods" / "one", "one")
    mod(steam / "steamapps" / "workshop" / "content" / "262060" / "111", "ws")
    return game


def mac_game(steam):
    game = steam / "steamapps" / "common" / "DarkestDungeon"
    inside = data(game / "_osx" / "Darkest.app" / "Contents" / "Resources" / "data")
    mod(inside / "mods" / "one", "one")
    mod(steam / "steamapps" / "workshop" / "content" / "262060" / "111", "ws")
    return game, inside


@pytest.fixture
def home(tmp_path):
    return Path(os.path.realpath(tmp_path))


@pytest.fixture
def service():
    return SourceService(RegistrationRepository(SessionRegistrationStorage()))


def test_the_linux_game_and_its_mods_are_recognized(home, service):
    game = linux_game(home / "Steam")
    found, = look(service, game, BASE)
    assert found.status is SourceStatus.CANDIDATE and "binary_candidate:_linux/darkest.bin.x86_64" in found.reasons
    assert [c.path.name for c in look(service, game, LOCAL)] == ["one"]           # the game folder picked for its mods
    assert [c.path.name for c in look(service, game, STEAM)] == ["111"]
    assert inspect_root(game, LOCAL).reasons[0].startswith("game folder")


def test_the_mac_game_is_found_from_every_folder_a_person_can_pick(home, service):
    game, inside = mac_game(home / "Steam")
    for picked in (game, game / "_osx", game / "_osx" / "Darkest.app", inside, game.parent):
        found, = look(service, picked, BASE)
        assert found.path == inside and found.status is SourceStatus.CANDIDATE, picked
    assert [c.path for c in look(service, game, LOCAL)] == [inside / "mods" / "one"]
    assert [c.path.name for c in look(service, game, STEAM)] == ["111"]
    service.apply_selected(look(service, game, BASE)[0], confirmed=True)
    assert dict(service.suggested_folders()) == {LOCAL: inside / "mods", STEAM: workshop_folder(inside)}
    assert workshop_folder(inside) == home / "Steam" / "steamapps" / "workshop" / "content" / "262060"


def test_the_gog_mac_program_and_folders_without_a_game(home):
    inside = data(home / "Applications" / "Darkest Dungeon.app" / "Contents" / "Resources" / "data")
    assert game_data_folder(home / "Applications" / "Darkest Dungeon.app") == inside
    assert workshop_folder(inside) is None
    data(home / "Applications" / "Copy.app" / "Contents" / "Resources" / "data")
    assert game_data_folder(home / "Applications") == home / "Applications"       # two games: never guessed
    assert game_data_folder(home / "missing") == home / "missing"


def test_steam_is_looked_for_only_where_each_system_keeps_it(home):
    linux = linux_game(home / "a" / ".local" / "share" / "Steam")
    mac, _ = mac_game(home / "b" / "Library" / "Application Support" / "Steam")
    assert steam_game_folder("linux", home / "a") == linux and steam_game_folder("darwin", home / "b") == mac
    assert steam_game_folder("darwin", home / "a") is None and steam_game_folder("win32", home / "a") is None
    other = linux_game(home / "card")                                             # a second Steam library
    steam = home / "c" / ".local" / "share" / "Steam" / "steamapps"
    steam.mkdir(parents=True)
    path = str(home / "card").replace("\\", "\\\\")
    (steam / "libraryfolders.vdf").write_text('"libraryfolders" { "0" { "path" "%s" } }' % path, encoding="utf-8")
    assert steam_game_folder("linux", home / "c") == other
    (steam / "libraryfolders.vdf").write_text("broken {", encoding="utf-8")
    assert steam_game_folder("linux", home / "c") is None


def test_nothing_is_exported_into_a_game_of_another_system(home):
    linux = data(home / "GOG" / "game")
    (linux / "darkest.bin.x86_64").write_bytes(b"\x7fELF")
    assert refuse_reason(linux / "mods") == refuse_reason(home / "GOG") == "game_folder"
    inside = data(home / "Applications" / "Darkest Dungeon.app" / "Contents" / "Resources" / "data")
    for folder in (inside, inside / "mods", inside.parents[2], home / "Applications"):
        assert refuse_reason(folder) == "game_folder", folder
    (home / "out").mkdir()
    assert refuse_reason(home / "out") is None


@posix
def test_a_folder_behind_a_link_is_read_at_its_real_place(home, service):
    game = linux_game(home / ".local" / "share" / "Steam")
    (home / ".steam").mkdir()
    (home / ".steam" / "steam").symlink_to(home / ".local" / "share" / "Steam", target_is_directory=True)
    linked = home / ".steam" / "steam" / "steamapps" / "common" / "DarkestDungeon"
    assert inspect_root(linked, BASE).status is SourceStatus.INVALID              # the read boundary itself stays strict
    assert picked_path(linked) == game
    assert add_mods(service, picked_path(linked / "mods")).added[0][1] == "one"
    assert service.list_scopes()[0].root == game / "mods" / "one"
    (game / "persist.game.json").write_bytes(b"x")
    assert read_profile(linked, ("persist.game.json",), max_bytes=10)[0].state == "read"
    assert picked_path("relative") == Path("relative") and picked_path(str(home) + "/../x").parts[-2:] == ("..", "x")


@posix
def test_a_typed_home_folder(monkeypatch, home):
    monkeypatch.setenv("HOME", str(home))
    assert picked_path("~/games") == home / "games"


@pytest.mark.parametrize("system,folder", [("darwin", "Library/Application Support"), ("linux", ".local/share")])
def test_both_programs_find_the_socket_without_the_same_environment(monkeypatch, system, folder):
    monkeypatch.setattr(server.sys, "platform", system)
    monkeypatch.setattr(server.Path, "home", classmethod(lambda cls: cls("/home/a")))
    monkeypatch.setenv("TMPDIR", "/var/folders/xy")
    monkeypatch.setenv("XDG_DATA_HOME", "/elsewhere")
    assert Path(server.default_server_name()) == Path("/home/a") / folder / "DDViewer" / "api.sock"
    monkeypatch.setattr(server.Path, "home", classmethod(lambda cls: cls("/home/" + "a" * 90)))
    assert server.default_server_name().startswith("dd1-api-")                    # too long for a socket: Qt's own place


@posix
def test_app_data_folder_ignores_a_relative_setting_and_follows_a_linked_home(monkeypatch, home):
    (home / "real").mkdir()
    (home / "link").symlink_to(home / "real", target_is_directory=True)
    monkeypatch.setattr(launcher.sys, "platform", "linux")
    monkeypatch.setenv("HOME", str(home / "link"))
    monkeypatch.setenv("XDG_DATA_HOME", "relative")
    assert launcher.app_data_root() == home / "real" / ".local" / "share" / "DDViewer"
    monkeypatch.setenv("XDG_DATA_HOME", str(home / "data"))
    assert launcher.app_data_root() == home / "data" / "DDViewer"


def test_programs_opened_from_the_linux_package_get_their_own_libraries(monkeypatch):
    monkeypatch.setattr(launcher.sys, "platform", "linux")
    monkeypatch.setenv("LD_LIBRARY_PATH", "/package")
    monkeypatch.setenv("LD_LIBRARY_PATH_ORIG", "/before")
    launcher.restore_library_path()
    assert os.environ["LD_LIBRARY_PATH"] == "/package"                            # not a package: nothing changes
    monkeypatch.setattr(launcher.sys, "frozen", True, raising=False)
    launcher.restore_library_path()
    assert os.environ["LD_LIBRARY_PATH"] == "/before" and "LD_LIBRARY_PATH_ORIG" not in os.environ
    launcher.restore_library_path()
    assert "LD_LIBRARY_PATH" not in os.environ


def test_a_mac_program_can_be_a_home_shortcut(monkeypatch, tmp_path):
    app = tmp_path / "Tool.app"
    app.mkdir()
    service = ExtensionService()
    monkeypatch.setattr(sys, "platform", "darwin")
    assert service.check(EXTERNAL, str(app)) is None
    monkeypatch.setattr(sys, "platform", "linux")
    assert service.check(EXTERNAL, str(app)) is not None


@pytest.mark.skipif(not sys.platform.startswith(("win32", "linux", "darwin")), reason="no such number elsewhere")
def test_memory_in_use_can_be_read_on_every_system():
    used = process_usage.memory_bytes()
    assert 10 * 1024 ** 2 < used < process_usage.total_memory()
