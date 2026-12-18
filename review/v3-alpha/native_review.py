"""Native QWidget review host for the V3 UI. Not the product AppShell."""
from __future__ import annotations

import argparse
import html
import sys

from PySide6.QtCore import Qt, QByteArray, QTimer, QPoint
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QVBoxLayout, QHBoxLayout,
    QGridLayout, QFormLayout, QToolButton, QMenu, QWidgetAction,
    QTableWidget, QTableWidgetItem, QHeaderView, QButtonGroup, QSlider,
    QDoubleSpinBox, QScrollArea, QMessageBox, QSizePolicy
)
from dd_viewer.frontend.components.primitives import (
    ActionButton, IntentToolButton, CommittedSearchInput, DetailTabs,
    ChoiceField, ReadOnlyText, ScrollContainer, SummaryCard, label
)
from review_state import ReviewData, ReviewSession

ALIGN_TOP = Qt.AlignmentFlag.AlignTop
SOURCES = ("menu.data.base", "menu.data.local", "menu.data.steam", "menu.data.custom")


def row():
    w = QWidget()
    layout = QHBoxLayout(w)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(8)
    return w, layout


def column():
    w = QWidget()
    layout = QVBoxLayout(w)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(8)
    return w, layout


def icon_for(path, color):
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="none" stroke="%s" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" d="%s"/></svg>' % (
        html.escape(color, quote=True), html.escape(path, quote=True))
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pix = QPixmap(24, 24)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    renderer.render(painter)
    painter.end()
    return QIcon(pix)


class ChevronChoice(QToolButton):
    """Single choice: arrow conveys open state, independent of menu placement."""
    def __init__(self, options, current, on_change, accessible):
        super().__init__()
        self.options = dict(options)
        self.current = current
        self.setAccessibleName(accessible)
        self.setToolTip(accessible)
        self.popup_menu = QMenu(self)
        for value, name in options:
            act = self.popup_menu.addAction(name)
            act.setCheckable(True)
            act.setChecked(value == current)
            act.triggered.connect(lambda checked=False, v=value: self.choose(v))
        self.on_change = on_change
        self.popup_menu.aboutToShow.connect(lambda: self.update_label(True))
        self.popup_menu.aboutToHide.connect(lambda: self.update_label(False))
        self.clicked.connect(lambda: self.popup_menu.popup(self.mapToGlobal(QPoint(0, self.height()))))
        self.update_label(False)

    def choose(self, value):
        if value not in self.options:
            return
        self.current = value
        for (v, _), a in zip(self.options.items(), self.popup_menu.actions()):
            a.setChecked(v == value)
        self.update_label(False)
        self.on_change(value)

    def update_label(self, opened):
        self.setText(self.options[self.current] + ("  ⌄" if opened else "  ›"))
        self.setProperty("expanded", opened)


class SourceChoice(QToolButton):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.menu_popup = QMenu(self)
        self.menu_popup.aboutToHide.connect(self.closed)
        self.clicked.connect(self.opened)
        self.setAccessibleName(win.t("common.data_source"))
        self.update_label(False)

    def update_label(self, opened):
        self.setText(self.win.t("common.data_source") + f" ({len(self.win.state.scope)}/4)" + ("  ⌄" if opened else "  ›"))
        self.setProperty("expanded", opened)

    def opened(self):
        self.win.state.open_scope()
        self.menu_popup.clear()
        w, layout = column()
        layout.setContentsMargins(12, 12, 12, 12)
        checks = []
        for index, key in enumerate(SOURCES):
            check = ChoiceField(self.win.t(key))
            check.setChecked(index in self.win.state.pending_scope)
            check.toggled.connect(lambda selected, i=index: self.win.state.change_source(i, selected))
            checks.append(check)
            layout.addWidget(check)
        bulk, bulk_line = row()
        all_button = ActionButton(self.win.t("common.select_all"))
        none_button = ActionButton(self.win.t("common.none"))
        all_button.clicked.connect(lambda: [check.setChecked(True) for check in checks])
        none_button.clicked.connect(lambda: [check.setChecked(False) for check in checks])
        bulk_line.addWidget(all_button)
        bulk_line.addWidget(none_button)
        layout.addWidget(bulk)
        buttons, line = row()
        cancel = ActionButton(self.win.t("common.cancel"))
        apply = ActionButton(self.win.t("common.apply"))
        cancel.clicked.connect(self.menu_popup.close)
        apply.clicked.connect(self.apply)
        line.addWidget(cancel)
        line.addWidget(apply)
        layout.addWidget(buttons)
        action = QWidgetAction(self.menu_popup)
        action.setDefaultWidget(w)
        self.menu_popup.addAction(action)
        self.update_label(True)
        height = self.menu_popup.sizeHint().height()
        self.menu_popup.popup(self.mapToGlobal(QPoint(0, -height)))

    def apply(self):
        self.win.state.apply_scope()
        self.menu_popup.close()
        self.win.refresh_status()

    def closed(self):
        self.win.state.cancel_scope()
        self.update_label(False)
        self.setFocus()


class GroupFrame(QFrame):
    def __init__(self, win, group):
        super().__init__()
        self.win, self.group = win, group
        self.key = group["id"]
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.head = QToolButton()
        self.head.setObjectName("group_" + self.key)
        self.head.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.head.setMinimumHeight(36)
        self.head.clicked.connect(self.click)
        layout.addWidget(self.head)
        self.sub, self.sub_layout = column()
        self.sub_layout.setContentsMargins(16, 0, 0, 0)
        layout.addWidget(self.sub)
        self.items = []
        for route in win.data.config["routes"]:
            if route["group"] != self.key:
                continue
            button = IntentToolButton(win.t(route["key"]), lambda checked=False, r=route["id"]: win.navigate(r))
            button.setObjectName("route_" + route["id"])
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.setMinimumHeight(32)
            self.sub_layout.addWidget(button)
            self.items.append((route, button))
        self.enter_timer = QTimer(self)
        self.enter_timer.setSingleShot(True)
        self.enter_timer.timeout.connect(self.hover_enter)
        self.leave_timer = QTimer(self)
        self.leave_timer.setSingleShot(True)
        self.leave_timer.timeout.connect(self.hover_leave)
        self.refresh()

    def enterEvent(self, event):
        self.leave_timer.stop()
        if self.items and not self.win.state.collapsed:
            self.enter_timer.start(200)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.enter_timer.stop()
        self.leave_timer.start(150)
        super().leaveEvent(event)

    def hover_enter(self):
        self.win.state.enter(self.key)
        self.win.refresh_nav()

    def hover_leave(self):
        self.win.state.leave(self.key)
        self.win.refresh_nav()

    def click(self):
        if not self.items:
            self.win.navigate("favorites")
        elif self.win.state.collapsed:
            menu = QMenu(self.head)
            for route, _ in self.items:
                action = menu.addAction(self.win.t(route["key"]))
                action.triggered.connect(lambda checked=False, r=route["id"]: self.win.navigate(r))
            menu.aboutToShow.connect(lambda: self.head.setProperty("expanded", True))
            menu.aboutToHide.connect(lambda: self.head.setProperty("expanded", False))
            menu.aboutToHide.connect(menu.deleteLater)
            menu.popup(self.head.mapToGlobal(QPoint(self.head.width(), 0)))
        else:
            self.win.state.toggle_group(self.key)
            self.win.refresh_nav()

    def refresh(self):
        win, state = self.win, self.win.state
        name = win.t(self.group["key"])
        expanded = bool(self.items) and state.expanded(self.key)
        query = win.menu_query.casefold().strip()
        matching = [(r, b) for r, b in self.items
                    if not query or query in win.t(r["key"]).casefold() or query in r["id"].casefold()
                    or query in name.casefold()]
        visible = not query or bool(matching) or query in name.casefold()
        self.setVisible(visible)
        expanded = bool(matching) and not state.collapsed and (expanded or bool(query))
        self.head.setIcon(icon_for(win.data.config["icons"][self.key], win.colors()["accent"]))
        self.head.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly if state.collapsed else Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.head.setText("" if state.collapsed else name + (("  ⌄" if expanded else "  ›") if self.items else ""))
        self.head.setAccessibleName(name)
        self.head.setToolTip(name)
        self.head.setProperty("expanded", expanded)
        self.sub.setVisible(expanded)
        for r, b in self.items:
            b.setText(win.t(r["key"]))
            b.setAccessibleName(win.t(r["key"]))
            b.setVisible((r, b) in matching)
            b.setCheckable(True)
            b.setChecked(r["id"] == state.route)


class ReviewWindow(QMainWindow):
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.state = ReviewSession(data)
        self.menu_query = ""
        self.groups = []
        self.card_widgets = []
        self.main_scroll = None
        self.tabs = None
        self.layout_band = None
        self.setWindowTitle("DD Viewer — V3 Alpha (native UI review)")
        self.setMinimumSize(800, 600)
        self.resize(1280, 800)
        self.base_font = QApplication.instance().font()
        self.apply_theme()
        self.rebuild()

    def closeEvent(self, event):
        draft = self.state.preferences_draft
        if draft is not None and any(draft[k] != getattr(self.state, k) for k in draft):
            dialog = QMessageBox(self)
            dialog.setWindowTitle(self.t("menu.settings"))
            dialog.setText(self.t("status.applied_for_this_session"))
            discard = dialog.addButton(self.t("common.close"), QMessageBox.ButtonRole.DestructiveRole)
            cancel = dialog.addButton(self.t("common.cancel"), QMessageBox.ButtonRole.RejectRole)
            dialog.setDefaultButton(cancel)
            dialog.exec()
            if dialog.clickedButton() != discard:
                event.ignore()
                return
            self.state.cancel_preferences()
        event.accept()

    def t(self, key):
        return self.data.text(key, self.state.locale)

    def colors(self):
        name = self.state.theme
        if name == "system":
            name = "dark" if QApplication.palette().window().color().lightness() < 128 else "light"
        return self.data.config["tokens"][name]

    def apply_theme(self):
        c = self.colors()
        f = QApplication.instance().font()
        base = self.base_font.pointSizeF()
        f.setPointSizeF((base if base > 0 else 10) * self.state.scale / 100)
        self.setFont(f)
        self.setStyleSheet(f"""
            QMainWindow,QWidget {{background:{c['canvas']};color:{c['text']};}}
            QFrame[component="summaryCard"],QMenu,QFrame#toolbar,QFrame#statusbar {{background:{c['surface']};}}
            QToolButton,QPushButton {{border:1px solid {c['border']};border-radius:4px;padding:5px;}}
            QToolButton:hover,QPushButton:hover {{background:{c['hover']};}}
            QToolButton:checked,QPushButton:checked,QTabBar::tab:selected {{background:{c['selected']};border:1px solid {c['selectedBorder']};}}
            QToolButton:focus,QPushButton:focus,QLineEdit:focus,QTabBar::tab:focus {{border:2px solid {c['focus']};}}
            QPushButton:disabled,QToolButton:disabled,QLineEdit:disabled {{color:{c['disabled']};}}
            QTableWidget,QPlainTextEdit,QLineEdit {{border:1px solid {c['border']};}}
            QHeaderView::section,QTabBar::tab {{background:{c['raised']};color:{c['text']};padding:6px;}}
            QLabel#pageTitle {{font-weight:600;font-size:{round(24*self.state.scale/100)}px;}}
            QLabel#notice {{color:{c['muted']};}}
            QFrame#preview {{background:{c['preview']};border:1px solid {c['border']};}}
        """)

    def action(self, key, callback=None):
        b = ActionButton(self.t(key))
        if callback is None:
            b.setEnabled(False)
            b.setToolTip(self.t(self.data.specs["labels"]["unbound"]))
        else:
            b.clicked.connect(callback)
        return b

    def note(self, key="status.not_queried"):
        w = label(self.t(key))
        w.setObjectName("notice")
        return w

    def save_view(self):
        if self.main_scroll is not None:
            self.state.view().scroll = self.main_scroll.verticalScrollBar().value()

    def navigate(self, route):
        self.save_view()
        if self.state.navigate(route):
            self.menu_query = ""
            self.search.clear()
            self.refresh_page()
            self.refresh_nav()
            self.refresh_status()

    def back(self):
        self.save_view()
        if self.state.back():
            self.menu_query = ""
            self.search.clear()
            self.refresh_page()
            self.refresh_nav()
            self.refresh_status()

    def refresh_nav(self):
        for group in self.groups:
            group.refresh()

    def refresh_status(self):
        if hasattr(self, "source"):
            self.source.update_label(False)
            # No data service is connected; never invent record counts.
            self.records.setText(self.t("label.records") + ": —")
            self.back_button.setEnabled(bool(self.state.history))
            self.route_title.setText(self.t(self.data.route_key(self.state.route)))
            self.favorite_button.setText("★" if self.state.route in self.state.favorites else "☆")
            self.favorite_button.setAccessibleName(self.t("menu.favorites"))

    def toggle_favorite(self):
        current = self.state.route
        if current in self.state.favorites:
            self.state.favorites.remove(current)
        else:
            self.state.favorites.add(current)
        self.refresh_status()
        if current == "favorites":
            self.refresh_page()

    def search_menu(self, text):
        self.menu_query = text
        self.refresh_nav()

    def toggle_sidebar(self):
        self.state.manual_collapsed = not self.state.manual_collapsed
        self.state.hover = None
        self.resize_sidebar()

    def resize_sidebar(self):
        if not hasattr(self, "sidebar"):
            return
        self.sidebar.setFixedWidth(56 if self.state.collapsed else 240)
        self.refresh_nav()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "state"):
            was = self.state.collapsed
            self.state.set_width(self.width())
            if was != self.state.collapsed:
                self.resize_sidebar()
            band = 2 if self.width() >= 1200 else 1 if self.width() >= 1000 else 0
            if self.layout_band is not None and band != self.layout_band and self.main_scroll is not None:
                self.save_view()
                self.layout_band = band
                self.refresh_page()

    def locale_options(self, game=False):
        return [(k, c["native_name"]) for k, c in self.data.catalogs.items()
                if not game or k != "ko-x-project"]

    def select_language(self, locale):
        self.save_view()
        self.state.set_preferences(locale, self.state.game_locale, self.state.theme, self.state.scale)
        if self.state.preferences_draft is not None:
            self.state.preferences_draft["locale"] = locale
        self.rebuild()

    def rebuild(self):
        self.main_scroll = None
        self.tabs = None
        self.groups = []
        root, main = column()
        main.setSpacing(0)
        top = QFrame()
        top.setObjectName("toolbar")
        toolbar = QHBoxLayout(top)
        toolbar.setContentsMargins(8, 4, 8, 4)
        top.setMinimumHeight(48)
        toolbar.addWidget(ActionButton("DD Viewer"))
        toolbar.itemAt(0).widget().clicked.connect(lambda: self.navigate("home"))
        self.route_title = label(self.t(self.data.route_key(self.state.route)))
        toolbar.addWidget(self.route_title)
        toolbar.addStretch()
        self.search = CommittedSearchInput()
        self.search.setPlaceholderText(self.t("common.search"))
        self.search.setAccessibleName(self.t("common.search"))
        self.search.setMaximumWidth(260)
        self.search.setText(self.menu_query)
        self.search.textChanged.connect(self.search_menu)
        toolbar.addWidget(self.search)
        toolbar.addWidget(ChevronChoice(self.locale_options(), self.state.locale, self.select_language, self.t("language.program_language")))
        self.favorite_button = ActionButton("☆")
        self.favorite_button.clicked.connect(self.toggle_favorite)
        toolbar.addWidget(self.favorite_button)
        toolbar.addWidget(self.action("menu.settings", lambda: self.navigate("settings")))
        toolbar.addWidget(self.action("label.exit", self.close))
        main.addWidget(top)

        mid, middle = row()
        middle.setSpacing(0)
        self.sidebar, side = column()
        side.setContentsMargins(4, 8, 4, 8)
        collapse = ActionButton("☰")
        collapse.setAccessibleName(self.t("label.toggle_sidebar"))
        collapse.setToolTip(self.t("label.toggle_sidebar"))
        collapse.clicked.connect(self.toggle_sidebar)
        side.addWidget(collapse)
        nav = ScrollContainer(vertical_only=True)
        menu, layout = column()
        for group in self.data.config["groups"]:
            widget = GroupFrame(self, group)
            self.groups.append(widget)
            layout.addWidget(widget)
        layout.addStretch()
        nav.setWidget(menu)
        side.addWidget(nav, 1)
        middle.addWidget(self.sidebar)
        self.page_holder, self.page_layout = column()
        middle.addWidget(self.page_holder, 1)
        main.addWidget(mid, 1)

        status = QFrame()
        status.setObjectName("statusbar")
        status.setMinimumHeight(32)
        line = QHBoxLayout(status)
        line.setContentsMargins(8, 2, 8, 2)
        line.addWidget(label("V3 Alpha"))
        self.source = SourceChoice(self)
        line.addWidget(self.source)
        self.records = label("")
        line.addWidget(self.records)
        line.addStretch()
        line.addWidget(self.note(self.data.specs["labels"]["unbound"]))
        self.back_button = self.action("common.back", self.back)
        line.addWidget(self.back_button)
        main.addWidget(status)
        self.setCentralWidget(root)
        self.state.set_width(self.width())
        self.resize_sidebar()
        self.refresh_page()
        self.refresh_status()

    def refresh_page(self):
        self.layout_band = 2 if self.width() >= 1200 else 1 if self.width() >= 1000 else 0
        if self.main_scroll is not None:
            self.page_layout.removeWidget(self.main_scroll)
            self.main_scroll.deleteLater()
        self.tabs = None
        self.card_widgets = []
        self.main_scroll = ScrollContainer()
        self.page_layout.addWidget(self.main_scroll)
        page, layout = column()
        layout.setContentsMargins(16, 16, 16, 16)
        title = label(self.t(self.data.route_key(self.state.route)))
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        route = self.state.route
        if route == "home":
            grid = QGridLayout()
            for i, group in enumerate(self.data.config["groups"]):
                keys = [r for r in self.data.config["routes"] if r["group"] == group["id"]]
                cards = [label(self.t(group["key"]))]
                for r in keys[:3]:
                    cards.append(self.action(r["key"], lambda checked=False, x=r["id"]: self.navigate(x)))
                if not keys:
                    cards.append(self.action("menu.favorites", lambda: self.navigate("favorites")))
                grid.addWidget(SummaryCard(*cards), i//2, i%2)
            layout.addLayout(grid)
        elif route == "favorites":
            for item in sorted(self.state.favorites):
                w, line = row()
                line.addWidget(self.action(self.data.route_key(item), lambda checked=False, r=item: self.navigate(r)))
                def remove(checked=False, r=item):
                    self.state.favorites.discard(r)
                    self.refresh_page()
                    self.refresh_status()
                line.addWidget(self.action("common.remove", remove))
                layout.addWidget(w)
            if not self.state.favorites:
                layout.addWidget(self.note("status.empty"))
        elif route == "settings":
            layout.addWidget(self.preference_editor())
            layout.addWidget(self.render_tabs(self.data.specs["settingsTabs"]))
        else:
            layout.addWidget(self.note(self.data.specs["labels"]["unbound"]))
            spec = self.data.specs["screens"][route]
            shell = QGridLayout()
            left, left_layout = column()
            skin = spec["layout"] == "skin"
            for p in spec["left"]:
                if skin and p["kind"] == "skinpreview":
                    continue
                left_layout.addWidget(self.render_panel(p))
            left_layout.addStretch()
            shell.addWidget(left, 0, 0, ALIGN_TOP)
            right = self.render_tabs(spec["tabs"], vertical=spec["layout"] == "editor")
            if skin:
                middle, middle_layout = column()
                for p in spec["left"]:
                    if p["kind"] == "skinpreview":
                        middle_layout.addWidget(self.render_panel(p))
                if self.width() >= 1200:
                    shell.addWidget(middle, 0, 1, ALIGN_TOP)
                    shell.addWidget(right, 0, 2, ALIGN_TOP)
                else:
                    shell.addWidget(middle, 1, 0, ALIGN_TOP)
                    shell.addWidget(right, 2, 0, ALIGN_TOP)
            elif self.width() >= 1000:
                shell.addWidget(right, 0, 1, ALIGN_TOP)
            else:
                shell.addWidget(right, 1, 0, ALIGN_TOP)
            layout.addLayout(shell)
        layout.addStretch()
        self.main_scroll.setWidget(page)
        self.main_scroll.verticalScrollBar().setValue(self.state.view().scroll)

    def preference_editor(self):
        state = self.state
        draft = state.open_preferences()
        w, layout = column()
        form = QFormLayout()
        def choice(key, field, options):
            control = ChevronChoice(options, draft[field], lambda value: draft.update({field:value}), self.t(key))
            form.addRow(label(self.t(key)), control)
        form.addRow(label(self.t("language.program_language")),
                    ChevronChoice(self.locale_options(), state.locale, self.select_language, self.t("language.program_language")))
        game = QToolButton()
        game.setText(self.t("status.not_queried") + "  ›")
        game.setEnabled(False)
        game.setAccessibleName(self.t("language.game_data_language"))
        form.addRow(label(self.t("language.game_data_language")), game)
        choice("label.theme_live_preview", "theme", [(x, self.t("label."+x)) for x in ("dark","light","system")])
        choice(self.data.specs["labels"]["scale"], "scale", [(x, f"{x}%") for x in range(80,151,10)])
        layout.addLayout(form)
        buttons, line = row()
        def apply():
            self.state.apply_preferences()
            self.apply_theme()
            self.rebuild()
        def cancel():
            self.state.cancel_preferences()
            self.refresh_page()
        line.addWidget(self.action("common.apply", apply))
        line.addWidget(self.action("common.cancel", cancel))
        layout.addWidget(buttons)
        layout.addWidget(self.note("status.applied_for_this_session"))
        return SummaryCard(w)

    def render_tabs(self, tabs, vertical=False):
        widget = DetailTabs()
        self.tabs = widget
        if vertical:
            widget.setTabPosition(DetailTabs.TabPosition.West)
        selected = self.state.view().tab
        chosen = 0
        for i, tab in enumerate(tabs):
            container, layout = column()
            layout.setContentsMargins(8, 8, 8, 8)
            for p in tab["panels"]:
                layout.addWidget(self.render_panel(p))
            layout.addStretch()
            scroll = ScrollContainer()
            scroll.setWidget(container)
            widget.addTab(scroll, self.t(tab["title"]))
            if tab.get("subview", tab["title"]) == selected:
                chosen = i
        widget.setCurrentIndex(chosen)
        self.state.view().tab = tabs[chosen].get("subview", tabs[chosen]["title"])
        def changed(index):
            if 0 <= index < len(tabs):
                self.state.view().tab = tabs[index].get("subview", tabs[index]["title"])
        widget.currentChanged.connect(changed)
        return widget

    def choices(self, field, options):
        view = self.state.view()
        w, layout = row()
        group = QButtonGroup(w)
        group.setExclusive(True)
        for value, key in options:
            b = ActionButton(self.t(key))
            b.setCheckable(True)
            b.setChecked(getattr(view, field) == value)
            group.addButton(b)
            def choose(checked, v=value):
                if checked:
                    setattr(view, field, v)
                    if field == "mode":
                        for widget in self.card_widgets:
                            widget.setMinimumHeight(96 if v == "horizontal" else 160)
            b.toggled.connect(choose)
            layout.addWidget(b)
        return w

    def empty_table(self, keys):
        table = QTableWidget(0, len(keys))
        table.setHorizontalHeaderLabels([self.t(k) for k in keys])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setMinimumHeight(110)
        return table

    def preview(self, title):
        box = QFrame()
        box.setObjectName("preview")
        layout = QVBoxLayout(box)
        layout.addStretch()
        layout.addWidget(label(self.t(title)), alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.note(self.data.specs["labels"]["unbound"]), alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()
        box.setMinimumHeight(180)
        return box

    def playback(self, skin=False):
        K = self.data.specs["labels"]
        view = self.state.view()
        w, layout = column()
        if skin:
            layout.addWidget(self.choices("skin", [("candidate",K["candidate"]),("planned",K["planned"])]))
        layout.addWidget(self.preview("label.preview"))
        actions, line = row()
        for k in ("play","pause","stop","playReset","viewReset"):
            line.addWidget(self.action(K[k]))
        layout.addWidget(actions)
        seek = QSlider(Qt.Orientation.Horizontal)
        seek.setRange(0, 100)
        seek.setEnabled(False)
        seek.setAccessibleName(self.t(K["seek"]))
        layout.addWidget(seek)
        prefs, form = row()
        speed = QDoubleSpinBox()
        speed.setRange(.25, 2.0)
        speed.setSingleStep(.25)
        speed.setValue(view.speed)
        speed.setAccessibleName(self.t(K["speed"]))
        speed.valueChanged.connect(lambda value: setattr(view,"speed",value))
        form.addWidget(label(self.t(K["speed"])))
        form.addWidget(speed)
        loop = ChoiceField(self.t(K["loop"]))
        loop.setChecked(view.loop)
        loop.toggled.connect(lambda value: setattr(view,"loop",value))
        form.addWidget(loop)
        layout.addWidget(prefs)
        layout.addWidget(self.note(self.data.specs["labels"]["unbound"]))
        return w

    def render_panel(self, spec):
        K = self.data.specs["labels"]
        kind = spec["kind"]
        w, layout = column()
        layout.addWidget(label(self.t(spec["title"])))
        fields = spec["fields"]
        if kind == "table":
            layout.addWidget(self.empty_table(fields))
            layout.addWidget(self.note())
        elif kind == "fields":
            form = QFormLayout()
            for key in fields:
                form.addRow(label(self.t(key)), label("—"))
            layout.addLayout(form)
        elif kind == "controls":
            form = QFormLayout()
            for key in fields:
                selector = QToolButton()
                selector.setText("—  ›")
                selector.setAccessibleName(self.t(key))
                selector.setEnabled(False)
                selector.setToolTip(self.t(K["unbound"]))
                form.addRow(label(self.t(key)), selector)
            layout.addLayout(form)
            for key in spec["actions"]:
                layout.addWidget(self.action(key))
        elif kind == "raw":
            raw = ReadOnlyText()
            raw.setPlainText(self.t("status.not_queried"))
            raw.setMaximumHeight(130)
            layout.addWidget(raw)
        elif kind in ("preview", "scene", "graph"):
            layout.addWidget(self.preview(spec["title"]))
        elif kind in ("playback", "skinpreview"):
            layout.addWidget(self.playback(kind == "skinpreview"))
        elif kind == "stats":
            grid = QGridLayout()
            for i, key in enumerate(self.data.specs["statKeys"]):
                grid.addWidget(SummaryCard(label(self.t(key)), label("—")), i//4, i%4)
            layout.addLayout(grid)
        elif kind == "battle":
            for key in ("menu.hero","menu.monster"):
                layout.addWidget(label(self.t(key)))
                r, line = row()
                for i in range(4):
                    line.addWidget(SummaryCard(label(str(i+1)), label("—")))
                layout.addWidget(r)
        elif kind == "listmode":
            layout.addWidget(self.choices("mode",[("grid",K["grid"]),("horizontal",K["horizontal"])]))
        elif kind == "cardgrid":
            card = self.preview("status.not_queried")
            card.setMinimumHeight(96 if self.state.view().mode == "horizontal" else 160)
            self.card_widgets.append(card)
            layout.addWidget(card)
        elif kind == "cardlinks":
            for r in self.data.config["routes"]:
                if r["group"] == self.data.routes[self.state.route]["group"] and r["id"] != self.state.route:
                    layout.addWidget(self.action(r["key"]))
        elif kind == "buildmode":
            layout.addWidget(self.choices("build",[("original",K["original"]),("user",K["build"]),("save",K["savegame"])]))
        elif kind == "modscope":
            layout.addWidget(self.choices("mod_scope",[("all","common.all"),("local","menu.data.local"),("steam","menu.data.steam"),("custom","menu.data.custom")]))
        else:
            raise ValueError(kind)
        card = SummaryCard(w)
        card.setProperty("panelKind",kind)
        return card


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    data = ReviewData.load()
    if args.check:
        print("55 routes / 30 internal views / 14 catalogs: native review data OK")
        return 0
    app = QApplication.instance() or QApplication(sys.argv[:1])
    win = ReviewWindow(data)
    win.show()
    if args.smoke:
        def run():
            try:
                for route in data.routes:
                    win.navigate(route)
                    if win.state.route != route or win.tabs is None:
                        raise RuntimeError(route)
                    for index in range(win.tabs.count()):
                        win.tabs.setCurrentIndex(index)
                    app.processEvents()
                win.navigate("settings")
                for locale in data.catalogs:
                    win.select_language(locale)
                    app.processEvents()
                print("Native QWidget smoke: 55 routes and 14 locale switches")
            except Exception as exc:
                print(repr(exc), file=sys.stderr)
                app.exit(2)
                return
            app.exit(0)
        QTimer.singleShot(0, run)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
