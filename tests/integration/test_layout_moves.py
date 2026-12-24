"""No screen may take a widget out of its layout behind PySide's back.

PySide 6.11 keeps the address of a layout item that Qt deleted by itself (the widget was given to another parent or
layout, or was deleted, without removeWidget). When a list entry later gets the same address, QListWidget.clear() can
end the program with an access violation. Seen in Windows CI on 2026-12-24.
"""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QLayout, QTabWidget, QVBoxLayout, QWidget
import shiboken6
from shiboken6 import Shiboken

from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import (APP_ROUTES, create_diagnostics, create_preferences, create_read_session,
                                 create_shortcut_storage, create_ui_layout, module_routes)
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.frontend.components.primitives import leave_layout
from dd_viewer.modules import modules

app = QApplication.instance() or QApplication([])


def address(wrapper):
    return Shiboken.getCppPointer(wrapper)[0]


def dead_items():
    """Addresses PySide still knows as layout items although no layout holds them. Makes PySide know all live ones."""
    wrappers = Shiboken.getAllValidWrappers()
    known = {address(w) for w in wrappers if type(w).__name__ in ("QWidgetItem", "QSpacerItem", "QLayoutItem")}
    layouts, live, seen = [w for w in wrappers if isinstance(w, QLayout)], set(), set()
    while layouts:
        layout = layouts.pop()
        if not shiboken6.isValid(layout) or address(layout) in seen:
            continue
        seen.add(address(layout))
        for index in range(layout.count()):
            item = layout.itemAt(index)
            if item is not None:
                live.add(address(item))
                if isinstance(item, QLayout):
                    layouts.append(item)
    return known - live


def settle():
    for _ in range(3):
        app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)


@pytest.fixture
def window(tmp_path):
    root = tmp_path / "app"
    nav = RouteRegistry(enabled_routes=(*APP_ROUTES, *module_routes()), extensions=modules())
    favorites, settings = create_preferences(nav, ui_language="koreana")
    bridge = TaskBridge(lambda: create_read_session(protected_roots=(root,), app_root=root),
                        diagnostics=create_diagnostics())
    shell = AppShell(nav, "test", bridge, favorites=favorites, settings_service=settings, app_data_root=root,
                     ui_layout=create_ui_layout(root), shortcut_storage=create_shortcut_storage(root))
    shell.resize(1280, 900)
    shell.show()
    settle()
    yield shell
    assert bridge.shutdown()
    shell.close()


def test_every_screen_moves_its_widgets_cleanly(window):
    before = dead_items()
    for route in (*APP_ROUTES, *module_routes(), "home"):
        window.open_route(route)
        settle()
    window.resize(800, 700)
    settle()
    window.retranslate()
    window.resize(1500, 900)
    settle()
    assert not dead_items() - before


def test_the_hero_wizard_can_move_from_the_page_into_tabs():
    nav = RouteRegistry(enabled_routes=("home", "hero.settings"))
    shell = AppShell(nav, "test", None)
    before, tabs = dead_items(), QTabWidget()
    shell.hero_template_panel.embed_in(tabs)
    settle()
    assert tabs.indexOf(shell.hero_template_panel) == 0
    assert not dead_items() - before
    shell.close()


def test_leave_layout_finds_the_inner_layout_and_leaves_nothing_behind():
    page, other, label = QWidget(), QWidget(), QLabel("x")
    row, root, target = QHBoxLayout(), QVBoxLayout(page), QVBoxLayout(other)
    row.addWidget(label)
    root.addLayout(row)             # a filled layout: PySide now knows the address of its item
    before = dead_items()
    leave_layout(label)
    assert row.indexOf(label) == -1
    target.addWidget(label)
    assert target.indexOf(label) == 0
    assert not dead_items() - before
    leave_layout(QLabel("alone"))   # nothing holds it: nothing happens
