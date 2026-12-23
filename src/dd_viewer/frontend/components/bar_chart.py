"""Horizontal stacked bars for a few rows: name, two-part bar and the total at the end.

The first part carries the accent colour, the second a grey: one thing to look at, not two competing ones.
Numbers stand beside every bar and in the tooltip, so nothing depends on colour alone.
"""
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QToolTip, QWidget

from dd_viewer.frontend.components.primitives import label as plain_label

ROW, BAR, GAP, SPACE = 30, 14, 2, 12
PARTS = ("accent", "scroll_handle")      # theme tokens


@dataclass(frozen=True, slots=True)
class BarRow:
    name: str
    parts: tuple[int, int]
    end: str = ""        # text after the bar
    tip: str = ""

    @property
    def total(self):
        return sum(self.parts)


class BarChart(QWidget):
    def __init__(self, colors):
        super().__init__()
        self.colors = colors          # callable: the theme may change
        self.rows = ()
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def set_rows(self, rows):
        self.rows = tuple(rows)
        self.setFixedHeight(max(1, ROW * len(self.rows)))
        self.setAccessibleName("\n".join(r.tip or f"{r.name}: {r.end}" for r in self.rows))
        self.update()

    def sizeHint(self):
        return QSize(260, ROW * len(self.rows))

    def _columns(self):
        """(name width, bar left, longest bar)"""
        text = self.fontMetrics()
        name = min(max((text.horizontalAdvance(r.name) + 2 for r in self.rows), default=0), int(self.width() * .45))
        end = max((text.horizontalAdvance(r.end) for r in self.rows), default=0)
        return name, name + SPACE, max(10, self.width() - name - end - 2 * SPACE)

    def bars(self):
        """[(row, [rect or None, rect or None])] as painted."""
        _, left, room = self._columns()
        most = max((r.total for r in self.rows), default=0)
        out = []
        for index, row in enumerate(self.rows):
            y, x, rects = index * ROW + (ROW - BAR) / 2, float(left), []
            for value in row.parts:
                width = max(4.0, value / most * (room - GAP)) if value else 0
                rects.append(QRectF(x, y, width, BAR) if value else None)
                x += width + GAP if value else 0
            out.append((row, rects))
        return out

    def paintEvent(self, event):
        colors, painter, text = self.colors(), QPainter(self), self.fontMetrics()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        name, left, _ = self._columns()
        for index, (row, rects) in enumerate(self.bars()):
            line = QRectF(0, index * ROW, name, ROW)
            painter.setPen(QColor(colors["text_primary"]))
            painter.drawText(line, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                             text.elidedText(row.name, Qt.TextElideMode.ElideRight, name))
            shown = [r for r in rects if r is not None]
            painter.setPen(Qt.PenStyle.NoPen)
            if not shown:
                painter.setBrush(QColor(colors["border_divider"]))
                painter.drawRect(QRectF(left, index * ROW + (ROW - BAR) / 2, 2, BAR))
            for rect, token in zip(rects, PARTS):
                if rect is not None:
                    painter.setBrush(QColor(colors[token]))
                    painter.drawPath(self._shape(rect, rect is shown[-1]))
            end = shown[-1].right() if shown else left + 2
            painter.setPen(QColor(colors["text_primary" if row.total else "text_muted"]))
            painter.drawText(QRectF(end + SPACE / 2, index * ROW, self.width() - end, ROW),
                             Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, row.end)
        painter.end()

    @staticmethod
    def _shape(rect, last):
        """Square at the start, rounded where the bar ends."""
        path = QPainterPath()
        if not last:
            path.addRect(rect)
            return path
        path.setFillRule(Qt.FillRule.WindingFill)
        path.addRoundedRect(rect, 4, 4)
        path.addRect(QRectF(rect.left(), rect.top(), rect.width() / 2, rect.height()))
        return path

    def event(self, event):
        if event.type() == QEvent.Type.ToolTip:
            index = event.pos().y() // ROW
            if 0 <= index < len(self.rows) and self.rows[index].tip:
                QToolTip.showText(event.globalPos(), self.rows[index].tip, self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)


class _Dot(QLabel):
    def __init__(self, colors, token):
        super().__init__()
        self.colors, self.token = colors, token
        self.setFixedSize(10, 10)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.colors()[self.token]))
        painter.drawRoundedRect(self.rect(), 3, 3)
        painter.end()


class BarLegend(QWidget):
    def __init__(self, colors):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self.names = []
        for token in PARTS:
            name = plain_label(wrap=False)
            name.setProperty("tone", "muted")
            row.addWidget(_Dot(colors, token))
            row.addWidget(name)
            row.addSpacing(10)
            self.names.append(name)
        row.addStretch(1)

    def set_names(self, *names):
        for widget, text in zip(self.names, names):
            widget.setText(text)
