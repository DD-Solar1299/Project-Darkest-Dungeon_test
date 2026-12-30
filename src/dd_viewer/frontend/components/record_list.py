"""The one look of every record list: picture, bold name on the left, a quiet line under it, values in columns.

A row holds only what tells records apart at a glance. The DataID is in the tooltip and on the
detail page; it is written in the row only when two rows of one source would read the same.
Columns that do not fit move, with their title, to the line under the name.
"""
from collections import Counter
from dataclasses import dataclass

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QStyle, QStyledItemDelegate, QWidget

ROW_HEIGHT, HEAD_HEIGHT, PICTURE, GAP = 56, 30, 44, 12
MIN_NAME = 190                      # a column is folded away before the name gets narrower than this
ROW = Qt.ItemDataRole.UserRole + 1


@dataclass(frozen=True, slots=True)
class Record:
    name: str
    note: str = ""
    values: tuple = ()              # one text per column
    source: str = ""
    data_id: str = ""
    picture: object = None          # key handed to the owner of the pictures; None = this row has none


@dataclass(frozen=True, slots=True)
class Column:
    title: str
    width: int = 70
    number: bool = False            # numbers line up on the right


class _Head(QWidget):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner

    def paintEvent(self, event):
        painter, colors = QPainter(self), self.owner.colors()
        painter.fillRect(self.rect(), QColor(colors["brand_soft"]))
        painter.setPen(QColor(colors["brand_text"]))
        font = QFont(self.owner.font())
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        name, places, _ = self.owner.places(self.rect())
        for area, title, number in ((name, self.owner.name_title, False), *((p, c.title, c.number) for p, c, _ in places)):
            side = Qt.AlignmentFlag.AlignRight if number else Qt.AlignmentFlag.AlignLeft
            painter.drawText(area, side | Qt.AlignmentFlag.AlignVCenter,
                QFontMetrics(font).elidedText(title, Qt.TextElideMode.ElideRight, area.width()))
        painter.setPen(QColor(colors["border_default"]))
        painter.drawLine(self.rect().bottomLeft(), self.rect().bottomRight())


class _Painter(QStyledItemDelegate):
    def sizeHint(self, option, index):
        return QSize(0, ROW_HEIGHT)

    def paint(self, painter, option, index):
        owner, row, area = self.parent(), index.data(ROW), option.rect
        colors, chosen = owner.colors(), bool(option.state & QStyle.StateFlag.State_Selected)
        painter.save()
        if chosen or option.state & QStyle.StateFlag.State_MouseOver:
            painter.fillRect(area, QColor(colors["accent_soft" if chosen else "surface_raised"]))
        painter.setPen(QColor(colors["border_divider"]))
        painter.drawLine(area.bottomLeft(), area.bottomRight())
        if chosen:
            painter.fillRect(QRect(area.left(), area.top(), 3, area.height()), QColor(colors["brand"]))
        name, places, folded = owner.places(area)
        if owner.pictures:
            frame = QRect(area.left() + GAP, area.top() + (ROW_HEIGHT - PICTURE) // 2, PICTURE, PICTURE)
            painter.fillRect(frame, QColor(colors["surface_input"]))
            pixmap = owner.pixmaps.get(row.picture)
            if pixmap is not None:
                size = pixmap.size().scaled(frame.size(), Qt.AspectRatioMode.KeepAspectRatio)
                painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                painter.drawPixmap(QRect(frame.center().x() - size.width() // 2 + 1, frame.center().y() - size.height() // 2 + 1,
                    size.width(), size.height()), pixmap)
        plain, bold = QFont(option.font), QFont(option.font)
        bold.setWeight(QFont.Weight.Bold)
        ink, quiet = QColor(colors["selection_text" if chosen else "text_primary"]), QColor(colors["selection_text" if chosen else "text_muted"])

        def write(font, color, place, text, side=Qt.AlignmentFlag.AlignLeft):
            painter.setFont(font)
            painter.setPen(color)
            painter.drawText(place, side | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine,
                QFontMetrics(font).elidedText(text, Qt.TextElideMode.ElideRight, place.width()))

        values = (*row.values, row.source)
        note = " · ".join(x for x in (row.note, *(f"{c.title} {values[i]}" if i < len(row.values) else values[i]
            for c, i in folded if values[i])) if x)
        if note:
            half = ROW_HEIGHT // 2
            write(bold, ink, QRect(name.left(), area.top() + 5, name.width(), half - 5), row.name)
            write(plain, quiet, QRect(name.left(), area.top() + half, name.width(), half - 6), note)
        else:
            write(bold, ink, name, row.name)
        for place, column, i in places:
            write(plain, quiet if i == len(row.values) else ink, place, values[i],
                Qt.AlignmentFlag.AlignRight if column.number else Qt.AlignmentFlag.AlignLeft)
        painter.restore()


class RecordList(QListWidget):
    """A QListWidget whose ``item(i).text()`` is the name alone. ``colors`` is asked at every paint: the theme may change."""
    moved = Signal()                    # other rows may be on screen now
    refilled = Signal()

    def __init__(self, colors, parent=None):
        super().__init__(parent)
        self.colors = colors
        self.columns, self.name_title, self.pictures = (), "", False
        self.pixmaps = {}               # picture key -> QPixmap, or None when there is no picture
        self.head = _Head(self)
        self.setItemDelegate(_Painter(self))
        self.setUniformItemSizes(True)
        self.setMouseTracking(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.verticalScrollBar().setSingleStep(ROW_HEIGHT // 2)
        self.setViewportMargins(0, HEAD_HEIGHT, 0, 0)

    def set_titles(self, name, columns, source):
        """``columns`` stand between the name and the source, in this order."""
        self.name_title, self.columns = name, (*columns, Column(source, 170))
        self.head.update()
        self.viewport().update()

    def set_records(self, records, *, pictures=False):
        """Replace the rows without selection signals; the caller chooses the row to mark."""
        records = tuple(records)
        same = Counter((r.name, r.note, r.values, r.source) for r in records)
        blocked = self.blockSignals(True)
        self.clear()
        self.pictures, self.pixmaps = pictures, {}
        for r in records:
            if r.data_id and r.data_id != r.name and same[r.name, r.note, r.values, r.source] > 1:
                r = Record(r.name, " · ".join(x for x in (r.note, r.data_id) if x), r.values, r.source, r.data_id, r.picture)
            item = QListWidgetItem(r.name)
            item.setData(ROW, r)
            item.setToolTip("\n".join(dict.fromkeys(x for x in (r.name, r.data_id, r.source) if x)))
            facts = (f"{c.title} {v}" for c, v in zip(self.columns, r.values) if v)
            item.setData(Qt.ItemDataRole.AccessibleTextRole, ", ".join(x for x in (r.name, r.note, *facts, r.source) if x))
            self.addItem(item)
        self.blockSignals(blocked)
        self.head.update()
        self.refilled.emit()

    def places(self, area):
        """(name area, [(area, column, value index)], [(column, value index) that did not fit])."""
        left = area.left() + GAP + (PICTURE + GAP if self.pictures else 0)
        used = [(c, i) for i, c in enumerate(self.columns)]
        folded = []
        while used and area.right() - left - sum(c.width + GAP for c, _ in used) < MIN_NAME:
            folded.insert(0, used.pop())
        right, places = area.right() - GAP, []
        for column, i in reversed(used):
            places.insert(0, (QRect(right - column.width, area.top(), column.width, area.height()), column, i))
            right -= column.width + GAP
        return QRect(left, area.top(), max(0, right - left), area.height()), places, folded

    def rows_on_screen(self):
        """The records a user sees now, and a few below them."""
        first = self.indexAt(self.viewport().rect().topLeft() + self.viewport().rect().topRight() / 2).row()
        if first < 0:
            return []
        last = first + self.viewport().height() // ROW_HEIGHT + 4
        return [self.item(i).data(ROW) for i in range(first, min(self.count(), last))]

    def scrollContentsBy(self, dx, dy):
        super().scrollContentsBy(dx, dy)
        self.moved.emit()

    def showEvent(self, event):
        super().showEvent(event)
        self.moved.emit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.moved.emit()
        view = self.viewport().geometry()
        self.head.setGeometry(view.left(), view.top() - HEAD_HEIGHT, view.width(), HEAD_HEIGHT)
