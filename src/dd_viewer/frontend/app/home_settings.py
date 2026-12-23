"""Settings > main page (CFG-08): which sections and door cards are shown, in which order; links and add-ons below.

The two lists are saved at once, like dragging a shortcut. The links keep the settings draft (Apply/Cancel).
"""
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QAbstractItemView, QBoxLayout, QGroupBox, QHBoxLayout, QListWidget, QListWidgetItem, QSizePolicy,
                               QVBoxLayout, QWidget)

from dd_viewer.frontend.app.extension_panel import ExtensionSettings
from dd_viewer.frontend.app.home_sections import muted
from dd_viewer.frontend.components.primitives import ActionButton, bind_label
from dd_viewer.shared.models.home_purpose import PURPOSE_KEYS
from dd_viewer.shared.models.ui_layout import HOME_SECTIONS

P = "alpha.homepage."
KEY = Qt.ItemDataRole.UserRole
ROW = 32
NARROW = 640


class OrderList(QGroupBox):
    """Checklist whose rows can be dragged or moved with buttons. Every change calls ``changed(order, hidden)``."""

    def __init__(self, changed, default):
        super().__init__()
        self.changed, self.default = changed, tuple(default)
        root = QVBoxLayout(self)
        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setFixedHeight(ROW * len(self.default) + 14)
        self.list.itemChanged.connect(self._send)
        self.list.model().rowsMoved.connect(self._send)
        self.list.currentRowChanged.connect(self._buttons)
        root.addWidget(self.list)
        row = QHBoxLayout()
        self.up, self.down, self.reset = ActionButton(), ActionButton(), ActionButton()
        self.up.clicked.connect(lambda: self.move(-1))
        self.down.clicked.connect(lambda: self.move(1))
        self.reset.clicked.connect(lambda: self.changed(self.default, ()))
        for button in (self.up, self.down, self.reset):
            row.addWidget(button)
        row.addStretch(1)
        root.addLayout(row)
        root.addStretch(1)

    def present(self, order, hidden, name):
        """name(key) -> visible text."""
        current = self.list.currentItem()
        chosen = current.data(KEY) if current is not None else None
        self.list.blockSignals(True)
        self.list.clear()
        for key in order:
            item = QListWidgetItem(name(key))
            item.setData(KEY, key)
            item.setSizeHint(QSize(0, ROW))
            item.setFlags((item.flags() | Qt.ItemFlag.ItemIsUserCheckable) & ~Qt.ItemFlag.ItemIsDropEnabled)
            item.setCheckState(Qt.CheckState.Unchecked if key in hidden else Qt.CheckState.Checked)
            self.list.addItem(item)
            if key == chosen:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        self._buttons()

    def items(self):
        return [self.list.item(i) for i in range(self.list.count())]

    def order(self):
        return tuple(i.data(KEY) for i in self.items())

    def _send(self, *_):
        items = self.items()
        self._buttons()
        if sorted(i.data(KEY) for i in items) == sorted(self.default):      # not in the middle of a move
            self.changed(self.order(), tuple(i.data(KEY) for i in items if i.checkState() is Qt.CheckState.Unchecked))

    def _buttons(self, *_):
        row = self.list.currentRow()
        self.up.setEnabled(row > 0)
        self.down.setEnabled(0 <= row < self.list.count() - 1)

    def move(self, step):
        row = self.list.currentRow()
        target = row + step
        if row < 0 or not 0 <= target < self.list.count():
            return
        self.list.blockSignals(True)
        item = self.list.takeItem(row)
        self.list.insertItem(target, item)
        self.list.setCurrentRow(target)
        self.list.blockSignals(False)
        self._send()


class HomeSettings(QWidget):
    def __init__(self, shell, changed):
        super().__init__()
        self.shell = shell
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)
        self.hint = muted()
        root.addWidget(self.hint)
        self.row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.row.setSpacing(14)
        self.sections = OrderList(self.save_sections, HOME_SECTIONS)
        self.doors = OrderList(self.save_doors, PURPOSE_KEYS)
        for box in (self.sections, self.doors):
            box.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            self.row.addWidget(box, 1)
        root.addLayout(self.row)
        self.links = QGroupBox()
        inside = QVBoxLayout(self.links)
        self.extensions = ExtensionSettings(shell, changed)
        inside.addWidget(self.extensions)
        root.addWidget(self.links)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        ways = QBoxLayout.Direction
        self.row.setDirection(ways.TopToBottom if self.width() < NARROW else ways.LeftToRight)

    def save_sections(self, order, hidden):
        self.shell.home_purpose.arrange_sections(order, hidden)
        self.render()

    def save_doors(self, order, hidden):
        self.shell.home_purpose.arrange_doors(order, hidden)
        self.render()

    def render(self):
        ui, layout = self.shell.ui, self.shell.home_purpose.current_layout()
        self.sections.present(layout.home_sections, layout.home_sections_hidden, lambda k: ui(P + "section." + k))
        self.doors.present(layout.home_order, layout.home_hidden, lambda k: ui("alpha.home.purpose." + k + ".title"))

    def translate(self):
        ui = self.shell.ui
        self.hint.setText(ui(P + "set.hint"))
        self.sections.setTitle(ui(P + "set.sections"))
        self.doors.setTitle(ui(P + "set.doors"))
        self.links.setTitle(ui(P + "set.links"))
        for box in (self.sections, self.doors):
            box.list.setAccessibleName(box.title())
            for button, key in ((box.up, "set.up"), (box.down, "set.down"), (box.reset, "set.reset")):
                bind_label(button, ui(P + key))
        self.render()
        self.extensions.translate()
