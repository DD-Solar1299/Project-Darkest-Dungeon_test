"""DIR-02 (+) shortcut window and address entry point, Qt offscreen, no data sources."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import create_preferences
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.shortcut_panel import ShortcutBoard
from dd_viewer.shared.models.address import Address

app=QApplication.instance() or QApplication([])


def make_window():
    nav=RouteRegistry(enabled_routes=("favorites",))
    favorites,settings=create_preferences(nav,ui_language="koreana")
    return AppShell(nav,"test",None,favorites=favorites,settings_service=settings)


def test_board_dedupes_and_removes():
    board=ShortcutBoard(("home","home","favorites"))
    assert board.items==(Address("home"),Address("favorites"))
    assert not board.add(Address("home")) and board.remove(Address("home")) and not board.remove(Address("home"))


def test_open_address_uses_route_resolution():
    w=make_window()
    assert w.open_address("dd1://favorites").supported and w.state.active_route=="favorites"
    bad=w.open_address("dd1://NOPE")
    assert not bad.supported and bad.reason=="invalid_address:invalid_route" and w.notice.text()
    pending=w.open_address("dd1://hero.viewer")
    assert not pending.supported and pending.reason=="not_implemented" and w.state.active_route=="favorites"
    params=w.open_address("dd1://favorites?hero=crusader")
    assert not params.supported and params.reason=="address_params_not_supported"
    w.close()


def test_shortcut_window_shows_only_ready_routes_and_navigates():
    w=make_window()
    w.show_shortcuts()
    dialog=w.shortcut_dialog
    assert dialog.isVisible()
    shown={a.route_id for a in dialog.buttons}
    assert shown=={"home","favorites"}  # pending routes (hero, settings) are not enabled here
    dialog.buttons[Address("favorites")].click()
    assert w.state.active_route=="favorites" and not dialog.isVisible()
    w.close()


def test_shortcut_filter_add_current_remove_and_history_buttons():
    w=make_window()
    w.shortcut_board.remove(Address("favorites"))
    assert w.open_route("favorites").supported
    w.show_shortcuts()
    dialog=w.shortcut_dialog
    assert dialog.add_current.isEnabled()
    dialog.add_current.click()
    assert w.shortcut_board.contains(Address("favorites")) and not dialog.add_current.isEnabled()
    dialog.filter.setText("즐겨")
    assert set(dialog.buttons)=={Address("favorites")}
    dialog.filter.setText("zzz")
    assert not dialog.buttons and not dialog.empty.isHidden()
    dialog.remove(Address("favorites"))
    assert not w.shortcut_board.contains(Address("favorites"))
    assert w.back_button.isEnabled() and not w.forward_button.isEnabled()
    w.go_back()
    assert w.state.active_route=="home" and w.forward_button.isEnabled()
    w.go_forward()
    assert w.state.active_route=="favorites" and not w.forward_button.isEnabled()
    w.close()
