"""The parts of the main page: mod counts with bars, adding mods, shortcuts. HomePurposePanel puts them in order.

Nothing here reads files. Registered mods come from the shared reading panel, the mods made in this program
from HomeOverviewService on its own thread, and every button opens an internal address.
"""
from datetime import datetime

from PySide6.QtCore import QEvent, Qt, QThreadPool, Signal
from PySide6.QtWidgets import (QApplication, QBoxLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QSizePolicy,
                               QVBoxLayout, QWidget)

from dd_viewer.frontend.app.shortcut_panel import shortcut_label
from dd_viewer.frontend.components.bar_chart import BarChart, BarLegend, BarRow
from dd_viewer.frontend.components.icons import set_icon, tint
from dd_viewer.frontend.components.primitives import ActionButton, IntentToolButton, bind_label, leave_layout, titled_card
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.modules import load
from dd_viewer.shared.models.home_overview import WORK_KINDS
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.mod_manager import MOD_SOURCE_TYPES

P = "alpha.homepage."
NARROW = 720             # below this the two cards stand under each other
LATEST = 3               # made mods listed by name


def muted(text="", *, wrap=True):
    widget = plain_label(text, wrap=wrap)
    widget.setProperty("tone", "muted")
    return widget


def clear(layout):
    while layout.count():
        widget = layout.takeAt(0).widget()
        if widget is not None:
            widget.hide()
            widget.deleteLater()


class CountCard(QWidget):
    """Title strip, one big number, bars with a legend and a row of buttons."""

    def __init__(self, shell, title_key):
        super().__init__()
        self.shell, self.title_key = shell, title_key
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.title = plain_label()
        card, self.box = titled_card(self.title)
        outer.addWidget(card)
        head = QHBoxLayout()
        head.setSpacing(12)
        self.total = QLabel()
        self.total.setObjectName("homeTotal")
        self.sub = muted()
        head.addWidget(self.total)
        head.addWidget(self.sub, 1, Qt.AlignmentFlag.AlignVCenter)
        self.box.addLayout(head)
        self.chart = BarChart(lambda: shell.colors)
        self.legend = BarLegend(lambda: shell.colors)
        self.box.addWidget(self.chart)
        self.box.addWidget(self.legend)
        self.extra = QVBoxLayout()
        self.extra.setSpacing(4)
        self.box.addLayout(self.extra)
        self.box.addStretch(1)
        self.actions = QHBoxLayout()
        self.actions.setSpacing(8)
        self.box.addLayout(self.actions)

    def word(self, key, **values):
        text = self.shell.ui(P + key)
        return text.format(**values) if values else text

    def show_counts(self, rows, names):
        """rows: (label, first, second)."""
        self.chart.set_rows(BarRow(name, (a, b), self.word("count", count=a + b),
                                   self.word("tip", name=name, first=names[0], second=names[1], a=a, b=b)) for name, a, b in rows)
        self.legend.set_names(*names)
        self.total.setText(self.word("count", count=sum(a + b for _, a, b in rows)))
        self._show(bool(rows))

    def show_message(self, text, total="—"):
        self.total.setText(total)
        self.sub.setText(text)
        self._show(False)

    def _show(self, bars):
        self.chart.setVisible(bars)
        self.legend.setVisible(bars)

    def link(self, text, slot):
        button = ActionButton(text)
        button.clicked.connect(lambda *_: slot())
        return button


class ModsCard(CountCard):
    """Registered mods by type: read or not read yet."""

    def __init__(self, shell, read_rest):
        super().__init__(shell, "mods.title")
        self.setObjectName("homeModsCard")
        self.game = muted(wrap=False)
        self.extra.addWidget(self.game)
        self.read_all = self.link("", read_rest)
        self.read_all.setObjectName("homeReadRest")
        self.add_game = self.link("", self.open_game)
        self.manage = self.link("", lambda: shell.open_address("dd1://tools.mod_manager"))
        for button in (self.read_all, self.add_game, self.manage):
            self.actions.addWidget(button)
        self.actions.addStretch(1)

    def open_game(self):
        panel = self.shell.preference_panel
        if panel is not None and self.shell.open_route("settings").supported:
            panel.sections.setCurrentIndex(panel.sections.findData("CFG-02"))

    def waiting(self):
        """Registered mods whose files are not in the search data yet."""
        panel = self.shell.read_panel
        return tuple(r for r in panel.rows if r.ref.source_type in MOD_SOURCE_TYPES and r.scan_state != "READY") if panel else ()

    def render(self):
        panel, word = self.shell.read_panel, self.word
        self.title.setText(word(self.title_key))
        for button, key in ((self.read_all, "mods.read_all"), (self.add_game, "mods.add_game"), (self.manage, "mods.manage")):
            bind_label(button, word(key))
        self.manage.setVisible(self.shell.state.service.resolve_menu("tools.mod_manager").supported)
        known = panel is not None and panel.rows_observed
        self.game.setVisible(known)
        self.read_all.setVisible(known and bool(self.waiting()))
        if not known:
            self.add_game.hide()
            self.show_message(word("mods.not_loaded"))
            return
        game = any(r.ref.source_type is SourceType.BASE_GAME for r in panel.rows)
        self.game.setText(word("mods.game_on" if game else "mods.game_off"))
        self.add_game.setVisible(not game and self.shell.preference_panel is not None)
        mods = [r for r in panel.rows if r.ref.source_type in MOD_SOURCE_TYPES]
        if not mods:
            self.show_message(word("mods.none"), word("count", count=0))
            return
        rows = []
        for kind in MOD_SOURCE_TYPES:
            mine = [r for r in mods if r.ref.source_type is kind]
            ready = sum(r.scan_state == "READY" for r in mine)
            rows.append((panel.label_type(kind), ready, len(mine) - ready))
        self.show_counts(rows, (word("mods.ready"), word("mods.waiting")))
        ready = sum(r[1] for r in rows)
        self.sub.setText(word("mods.sub", ready=ready, waiting=len(mods) - ready) if ready < len(mods) else word("mods.all_ready"))


class WorksCard(CountCard):
    """Mods made in this program: merged, new or edited; finished (exported once) or in progress."""
    _done = Signal(object, object)

    def __init__(self, shell):
        super().__init__(shell, "works.title")
        self.setObjectName("homeWorksCard")
        self.data, self.problem, self.busy, self.again = None, None, False, False
        self.latest = []
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self._loaded)
        self.service = load("dd_viewer.backend.services.common.home_overview:create")(shell.app_data_root)
        self.make = self.link("", lambda: shell.open_address("dd1://tools.mod_builder"))
        self.open = self.link("", self.open_works)
        for button in (self.make, self.open):
            self.actions.addWidget(button)
        self.actions.addStretch(1)

    def open_works(self):
        self.shell.open_address("dd1://data.export")

    def refresh(self):
        """Reads the saved copies off the UI thread; the last picture stays until the new one is there."""
        if self.busy:
            self.again = True
            return
        self.busy = True

        def run():
            try:
                result = (self.service.works(), None)
            except Exception as error:      # shown to the user; a worker must never end silently
                result = (None, error)
            try:
                self._done.emit(*result)
            except RuntimeError:            # the window closed meanwhile
                pass
        self.pool.start(run)

    def _loaded(self, data, problem):
        self.busy, self.problem = False, problem
        if problem is None:
            self.data = data
        self.render()
        if self.again:
            self.again = False
            self.refresh()

    def render(self):
        word = self.word
        self.title.setText(word(self.title_key))
        self.title.setToolTip(word("works.done_hint"))
        clear(self.extra)
        self.latest = []
        service = self.shell.state.service
        for button, key, route in ((self.make, "works.make", "tools.mod_builder"), (self.open, "works.open", "data.export")):
            bind_label(button, word(key))
            button.setVisible(service.resolve_menu(route).supported)
        if self.problem is not None or self.data is None:
            self.show_message(word("works.failed" if self.problem is not None else "works.loading"))
            return
        if self.data.unreadable:
            self.extra.addWidget(muted(word("works.unreadable", count=self.data.unreadable)))
        if not self.data.items:
            self.open.hide()
            self.show_message(word("works.none"), word("count", count=0))
            return
        rows = [(word("works." + kind), *self.data.counts(kind)) for kind in WORK_KINDS]
        self.show_counts(rows, (word("works.done"), word("works.working")))
        self.legend.setToolTip(word("works.done_hint"))
        self.sub.setText(word("works.sub", done=sum(r[1] for r in rows), working=sum(r[2] for r in rows)))
        for item in self.data.items[:LATEST]:
            state = word("works." + ("changed" if item.changed_after_export else "done" if item.finished else "working"))
            saved = datetime.fromisoformat(item.saved_at).astimezone().strftime("%Y-%m-%d")
            button = IntentToolButton(f"{item.title or word('works.unnamed')}   ·   {state}   ·   {saved}", self.open_works)
            button.setObjectName("homeRowButton")
            button.setEnabled(service.resolve_menu("data.export").supported)
            set_icon(button, "forward", size=14, only=False)
            tint(button, self.shell.colors)
            button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self.extra.addWidget(button)
            self.latest.append(button)


class StatusSection(QWidget):
    def __init__(self, shell, read_rest):
        super().__init__()
        self.shell = shell
        self.row = QBoxLayout(QBoxLayout.Direction.LeftToRight, self)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.row.setSpacing(14)
        self.mods, self.works = ModsCard(shell, read_rest), WorksCard(shell)
        for card in (self.mods, self.works):
            card.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            self.row.addWidget(card, 1)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        ways = QBoxLayout.Direction
        self.row.setDirection(ways.TopToBottom if self.width() < NARROW else ways.LeftToRight)

    def render(self):
        self.mods.render()
        self.works.render()
        self.works.refresh()


class AddSection(QFrame):
    """Says that mods can be dropped here, with buttons for people who would rather pick."""

    def __init__(self, shell, drop):
        super().__init__()
        self.shell = shell
        self.setObjectName("homeDropArea")
        row = QHBoxLayout(self)
        row.setContentsMargins(18, 14, 18, 14)
        row.setSpacing(12)
        self.text = plain_label()
        self.folder, self.zip = ActionButton(), ActionButton()
        self.folder.clicked.connect(drop.choose_folder)
        self.zip.clicked.connect(drop.choose_zip)
        row.addWidget(self.text, 1)
        row.addWidget(self.folder)
        row.addWidget(self.zip)

    def render(self):
        self.text.setText(self.shell.ui(P + "add.text"))
        bind_label(self.folder, self.shell.ui(P + "add.folder"))
        bind_label(self.zip, self.shell.ui(P + "add.zip"))
        for widget in (self.folder, self.zip):
            widget.setEnabled(self.shell.bridge is not None)


class TileGrid(QWidget):
    """Equal tiles in as many columns as fit."""

    def __init__(self, *, tile, most, spacing=10):
        super().__init__()
        self.tile, self.most = tile, most
        self.tiles = []
        self.columns = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(spacing)

    def set_tiles(self, tiles):
        clear(self.grid)
        self.tiles, self.columns = list(tiles), 0
        self.arrange()

    def fitting(self):
        return max(1, min(self.most, (self.width() + self.grid.spacing()) // (self.tile + self.grid.spacing())))

    def arrange(self):
        columns = self.fitting()
        if columns == self.columns:
            return
        for column in range(self.most):
            self.grid.setColumnStretch(column, 1 if column < columns else 0)
        for index, widget in enumerate(self.tiles):
            leave_layout(widget)
            self.grid.addWidget(widget, index // columns, index % columns)
        self.columns = columns

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange()


class ShortcutSection(QWidget):
    """The (+) window's shortcuts as tiles; dragging one puts it where another stands."""

    def __init__(self, shell):
        super().__init__()
        self.shell, self.board = shell, shell.shortcut_board
        self.buttons = {}
        self.dragged = self.press = self.over = None
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.grid = TileGrid(tile=180, most=6, spacing=8)
        root.addWidget(self.grid)
        self.note = muted()
        root.addWidget(self.note)

    def visible_items(self):
        service = self.shell.state.service
        return tuple(a for a in self.board.items if a.route_id != "home" and service.resolve_menu(a.route_id).supported)

    def render(self):
        shell = self.shell
        self.buttons = {}
        names = [shortcut_label(shell, a) for a in self.visible_items()]
        shorts = [n.split(" > ")[-1] for n in names]
        for address, name, short in zip(self.visible_items(), names, shorts):
            button = IntentToolButton(short if shorts.count(short) == 1 else name)
            button.setToolTip(name)
            button.setAccessibleName(name)
            button.setObjectName("homeShortcut_" + address.route_id)
            button.clicked.connect(lambda checked=False, a=address: shell.open_address(a.format()))
            button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            button.customContextMenuRequested.connect(lambda pos, a=address, b=button: self.show_menu(a, b, pos))
            button.installEventFilter(self)
            self._dress(button, self._icon(address))
            self.buttons[address] = button
        self.add = IntentToolButton(shell.ui(P + "shortcut.add"), shell.show_shortcuts)
        self.add.setObjectName("homeShortcutAdd")
        self._dress(self.add, "plus")
        self.grid.set_tiles([*self.buttons.values(), self.add])
        problem = self.board.problem
        self.note.setText(shell.ui("alpha.shortcuts." + problem) if problem
                          else shell.ui(P + ("shortcut.hint" if self.buttons else "shortcut.none")))

    def _icon(self, address):
        route = self.shell.state.service.route(address.route_id)
        name = getattr(route, "group_id", None)
        group = next((g for g in self.shell.state.service.groups() if g.group_id == name), None)
        fixed = {"favorites": "star", "settings": "settings", "resume": "history"}
        return fixed.get(address.route_id) or getattr(group, "icon_key", None) or "forward"

    def _dress(self, button, key):
        button.setProperty("homeTile", True)
        button.setMinimumHeight(42)
        button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        set_icon(button, key, tone="brand_text", size=18, only=False)
        tint(button, self.shell.colors)

    # -- order ---------------------------------------------------------
    def move(self, address, target):
        moved = self.board.move(address, target)
        self.render()
        return moved

    def step(self, address, by):
        shown = self.visible_items()
        index = shown.index(address) + by
        return 0 <= index < len(shown) and self.move(address, shown[index])

    def remove(self, address):
        self.board.remove(address)
        self.render()

    def build_menu(self, address):
        menu, shown = QMenu(self), self.visible_items()
        index = shown.index(address)
        for key, by, enabled in (("shortcut.earlier", -1, index > 0), ("shortcut.later", 1, index < len(shown) - 1)):
            action = menu.addAction(self.shell.ui(P + key))
            action.setEnabled(enabled)
            action.triggered.connect(lambda checked=False, b=by: self.step(address, b))
        menu.addAction(self.shell.ui("alpha.shortcut.remove")).triggered.connect(lambda checked=False: self.remove(address))
        return menu

    def show_menu(self, address, button, pos):
        menu = self.build_menu(address)
        menu.exec(button.mapToGlobal(pos))
        menu.deleteLater()

    def _mark(self, address):
        if address == self.over:
            return
        for key, on in ((self.over, False), (address, True)):
            button = self.buttons.get(key)
            if button is not None:
                button.setProperty("dropTarget", on)
                button.style().unpolish(button)
                button.style().polish(button)
        self.over = address

    def _under(self, spot):
        return next((a for a, b in self.buttons.items() if b.rect().contains(b.mapFromGlobal(spot))), None)

    def eventFilter(self, button, event):
        kind = event.type()
        if kind == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self.press, self.dragged = event.globalPosition().toPoint(), None
        elif kind == QEvent.Type.MouseMove and self.press is not None:
            spot = event.globalPosition().toPoint()
            if self.dragged is None and (spot - self.press).manhattanLength() >= QApplication.startDragDistance():
                self.dragged = next((a for a, b in self.buttons.items() if b is button), None)
                button.setDown(False)
                button.setCursor(Qt.CursorShape.ClosedHandCursor)
            if self.dragged is not None:
                under = self._under(spot)
                self._mark(under if under != self.dragged else None)
                return True
        elif kind == QEvent.Type.MouseButtonRelease and self.press is not None:
            self.press, dragged, self.dragged = None, self.dragged, None
            if dragged is not None:             # the end of a drag is not a click
                target = self._under(event.globalPosition().toPoint())
                self._mark(None)
                button.unsetCursor()
                button.setDown(False)
                if target is not None and target != dragged:
                    self.move(dragged, target)
                return True
        return super().eventFilter(button, event)
