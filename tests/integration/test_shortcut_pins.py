"""DIR-02 pinned shortcuts: model, app-data file, (+) window pins and the bar. Synthetic tmp_path only."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import json
import pytest
from PySide6.QtWidgets import QApplication
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.settings.shortcut_storage import FileShortcutStorage,FILE_NAME,UNREADABLE_NAME
from dd_viewer.bootstrap import APP_ROUTES,create_preferences,create_shortcut_storage
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.shortcut_panel import ShortcutBoard
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.shortcuts import ShortcutSet,MAX_PINNED

app=QApplication.instance() or QApplication([])
HOME,FAV=Address("home"),Address("favorites")


def make_window(storage=None,routes=("favorites",)):
    nav=RouteRegistry(enabled_routes=routes)
    favorites,settings=create_preferences(nav,ui_language="koreana")
    return AppShell(nav,"test",None,favorites=favorites,settings_service=settings,shortcut_storage=storage)


def test_set_round_trip_and_validation():
    value=ShortcutSet((HOME,Address("hero.list",(("q","가 &"),))),(HOME,))
    assert ShortcutSet.from_json(json.loads(json.dumps(value.to_json())))==value
    for bad in (dict(items=(HOME,HOME)),dict(items=(HOME,),pinned=(FAV,)),dict(items=["home"])):
        with pytest.raises(ValueError):
            ShortcutSet(**bad)
    with pytest.raises(ValueError):
        ShortcutSet.from_json({"schema_version":2})


def test_board_pin_rules():
    board=ShortcutBoard(("home",))
    assert board.pin(FAV) and board.items==(HOME,FAV)      # pinning adds to the list
    assert board.pin(HOME) and not board.pin(HOME) and board.pinned==(FAV,HOME)
    assert board.swap_pins(FAV,HOME) and board.pinned==(HOME,FAV)
    assert board.remove(HOME) and board.pinned==(FAV,)     # removing also unpins
    assert board.unpin(FAV) and board.items==(FAV,)
    for i in range(MAX_PINNED):
        assert board.pin(Address("r%d"%i))
    assert not board.pin(FAV) and board.problem=="full"


def test_pin_from_plus_window_shows_in_bar_and_survives_restart(tmp_path):
    w=make_window(create_shortcut_storage(tmp_path/"app"))
    assert w.pinned_bar.isHidden()
    w.show_shortcuts()
    w.shortcut_dialog.pins[FAV].click()
    assert not w.pinned_bar.isHidden() and w.shortcut_dialog.pins[FAV].property("intentSelected")
    assert w.pinned_bar.buttons[FAV].text()=="즐겨찾기"
    w.shortcut_dialog.pin_current.click()                  # current screen = home
    assert not w.shortcut_dialog.pin_current.isEnabled()
    w.close()
    again=make_window(create_shortcut_storage(tmp_path/"app"))
    assert tuple(again.pinned_bar.buttons)==(FAV,HOME)
    again.pinned_bar.buttons[FAV].click()
    assert again.state.active_route=="favorites" and again.pinned_bar.buttons[FAV].property("activeRoute")
    left,right,unpin=again.pinned_bar.build_menu(FAV).actions()
    assert not left.isEnabled() and right.isEnabled()
    right.trigger()
    assert tuple(again.pinned_bar.buttons)==(HOME,FAV)
    again.pinned_bar.build_menu(FAV).actions()[2].trigger()
    again.shortcut_board.unpin(HOME)
    assert again.pinned_bar.isHidden() and not create_shortcut_storage(tmp_path/"app").load().pinned
    again.close()


def test_unsupported_pin_is_hidden_but_kept(tmp_path):
    storage=FileShortcutStorage(tmp_path)
    storage.save(ShortcutSet((HOME,Address("hero.list")),(Address("hero.list"),HOME)))
    w=make_window(storage)
    assert tuple(w.pinned_bar.buttons)==(HOME,) and len(w.shortcut_board.pinned)==2
    w.close()


def test_narrow_window_moves_pins_to_menu():
    w=make_window(routes=APP_ROUTES)
    for route in ("home","hero.list","hero.viewer","hero.build","hero.codex","hero.skin","hero.settings","monster.list","dungeon.list","hamlet.list","curio.list","favorites"):
        assert w.shortcut_board.pin(Address(route))
    w.resize(800,600);w.show();app.processEvents()
    bar=w.pinned_bar
    assert w.width()==800 and bar.overflow and bar.more.isVisible()
    shown=[b for b in bar.buttons.values() if b.isVisible()]
    assert len(shown)+len(bar.overflow)==12
    assert all(b.geometry().right()<bar.more.x() for b in shown) and bar.more.geometry().right()<bar.width()
    w.resize(2600,700);app.processEvents()
    assert not bar.overflow and not bar.more.isVisible()
    w.close()


def test_bad_file_falls_back_and_is_kept(tmp_path):
    (tmp_path/FILE_NAME).write_text("{bad",encoding="utf-8")
    storage=FileShortcutStorage(tmp_path)
    assert storage.load_failed and storage.load()==ShortcutSet()
    assert ShortcutBoard(storage=storage).pin(HOME)
    assert (tmp_path/UNREADABLE_NAME).read_text(encoding="utf-8")=="{bad"
    assert FileShortcutStorage(tmp_path).load().pinned==(HOME,)


def test_failed_save_changes_nothing():
    class Broken:
        def load(self): return ShortcutSet()
        def save(self,value): raise OSError("full disk")
    w=make_window(Broken())
    w.show_shortcuts()
    w.shortcut_dialog.pins[HOME].click()
    assert not w.shortcut_board.pinned and w.pinned_bar.isHidden()
    assert "저장하지 못했습니다" in w.shortcut_dialog.status.text()
    w.close()
