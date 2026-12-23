"""Tools > Mod Builder: the start page, its four pages, and every old way in (address, favorite, pin, search)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton

from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import module_routes
from dd_viewer.frontend.app.mod_making_panel import PAGES, ROUTE
from dd_viewer.frontend.app.shortcut_panel import shortcut_label
from dd_viewer.modules import modules
from dd_viewer.shared.models.address import Address, parse_address
from dd_viewer.shared.models.preferences import FavoriteKind, FavoriteTarget
from tests.integration.test_mod_merge_flow import settle, window  # noqa: F401 (fixture)

OLD = {"tools.creation": "system", "data.dlc_export": "dlc", "data.overwrite_export": "overwrite", "tools.mod_merge": "merge"}


def shown(host):
    """The page on screen; None = the start page."""
    assert not host.isHidden() and host.start.isHidden() is (host.page is not None) is not host.bar.isHidden()
    pages = [key for key, panel in host.pages.items() if not panel.isHidden()]
    assert pages == ([host.page] if host.page else [])
    return host.page


def test_the_menu_asks_what_to_make(window):  # noqa: F811
    menu = {g.group_id: [r.route_id for r in g.routes] for g in window.state.service.groups()}
    assert ROUTE in menu["tools"] and not set(OLD) & {r for routes in menu.values() for r in routes}
    host = window.module_panels["modbuild"]
    assert not {"creation", "dlc", "overwrite"} & set(window.module_panels)      # built once, inside the host
    assert window.open_route(ROUTE).supported and shown(host) is None
    assert list(host.cards) == ["merge", "system", "dlc", "overwrite"] and "무엇을" in host.heading.text()
    for key in host.cards:
        button = host.findChild(QPushButton, "modMaking_" + key)
        assert not any(text.startswith(("alpha.", "menu.")) for text in (w.text() for w in host.cards[key]))
        button.click()
        settle()
        assert shown(host) == key and host.name.text() == host.cards[key][0].text()
        host.again.click()
        assert shown(host) is None
    assert "뺄 수 없습니다" in host.cards["dlc"][2].text() and "끌 수 없습니다" in host.cards["overwrite"][2].text()


def test_old_addresses_open_the_new_place(window):  # noqa: F811
    host = window.module_panels["modbuild"]
    service = window.state.service
    assert {key: page.route for key, page in PAGES.items()} == {key: old for old, key in OLD.items()}
    for old, key in OLD.items():
        assert dict(parse_address(service.moved(old)).params) == {"make": key}
        for way_in in (window.open_route, lambda r: window.open_address("dd1://" + r)):
            window.open_route("home")
            assert way_in(old).supported and window.state.active_route == ROUTE and shown(host) == key
            settle()
    system = host.pages["system"]
    assert window.open_address("dd1://tools.creation?view=ai").supported and system.tabs.currentIndex() == 2
    settle()
    assert window.open_address("dd1://tools.creation?make=dlc&view=tools").supported     # the old id decides the page
    assert shown(host) == "system" and system.tabs.currentIndex() == 3
    settle()
    assert not window.open_address("dd1://tools.creation?other=1").supported
    window.open_address("dd1://tools.mod_builder?make=nothing")
    assert shown(host) is None
    window.open_address("dd1://tools.mod_builder?make=dlc&plan=1")                         # not a parameter of that page
    assert shown(host) is None


def test_back_returns_to_the_page_that_was_left(window):  # noqa: F811
    host = window.module_panels["modbuild"]
    window.open_address("dd1://data.dlc_export")
    host.pages["dlc"].fields["title"].setText("안개")
    window.open_route("data.export")
    assert host.isHidden()
    settle()
    window.go_back()
    assert shown(host) == "dlc" and host.pages["dlc"].fields["title"].text() == "안개"
    window.open_route(ROUTE)                                        # the menu itself asks again; nothing is lost
    assert shown(host) is None
    window.open_address("dd1://tools.mod_builder?make=last")
    assert shown(host) == "dlc" and host.pages["dlc"].fields["title"].text() == "안개"


def test_favorites_pins_and_search_name_the_page(window):  # noqa: F811
    host = window.module_panels["modbuild"]
    old = FavoriteTarget(FavoriteKind.MENU_ROUTE, route_id="data.dlc_export")
    window.toggle_favorite(old)
    window.shortcut_board.pin(Address("tools.creation"))
    window.open_route(ROUTE)
    assert not window.is_favorite(window.page_target())
    host.cards["dlc"][3].click()
    assert window.page_target() == old and window.favorite.text() == "★"
    window.toggle_page_favorite()
    assert not window.is_favorite(old)
    [pin] = window.pinned_bar.buttons.values()
    assert pin.text() == "도구 > 시스템·오버홀 제작" == shortcut_label(window, Address("tools.creation"))
    assert not pin.property("activeRoute")
    pin.click()
    settle()
    assert shown(host) == "system" and pin.property("activeRoute") and window.current_address() == Address("tools.creation")
    window.search.setText("DLC 만들기")
    window.read_panel.menu_matches()
    results = window.read_panel.menu_results
    assert [results.item(i).data(Qt.ItemDataRole.UserRole) for i in range(results.count())] == ["data.dlc_export"]


def test_only_enabled_pages_are_offered():
    parts = RouteRegistry(enabled_routes=(ROUTE,), extensions=modules())
    assert parts.moved("data.dlc_export") and not parts.resolve_menu("data.dlc_export").supported
    without = RouteRegistry(enabled_routes=("data.dlc_export",), extensions=modules())
    assert without.moved("data.dlc_export") is None                 # nowhere to move to: the menu stays
    assert set(OLD) <= set(module_routes())
