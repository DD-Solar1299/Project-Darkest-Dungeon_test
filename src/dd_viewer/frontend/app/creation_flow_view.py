"""The order of a plan's scenes as a picture. The pieces and links tables hold the same information."""
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QPainter, QPainterPath, QPalette, QPen, QPolygonF, QRegion
from PySide6.QtWidgets import QWidget

BOX_WIDTH, BOX_HEIGHT = 150, 46
GAP_WIDTH, GAP_HEIGHT = 110, 26             # room for the words on an arrow
MARGIN = 14


class FlowView(QWidget):
    picked = Signal(str)                    # key of the piece clicked

    def __init__(self):
        super().__init__()
        self.layout_, self.names, self.words, self.current = {"nodes": {}, "links": [], "columns": 0, "rows": 0}, {}, None, None
        self.setObjectName("creationFlow")

    def show_flow(self, layout, names, link_text, current, title):
        """``layout`` from ``plans.flow_layout``; ``names`` {key: text}; ``link_text(link)`` = words on its arrow."""
        self.layout_, self.names, self.words, self.current = layout, names, link_text, current
        # Links that go back run under the picture.
        self.back = [x for x in layout["links"] if x["back"]]
        self.setFixedSize(self.sizeHint())
        self.setAccessibleName(title)
        self.setToolTip(title)
        self.update()

    back = ()

    def sizeHint(self):
        columns, rows = max(1, self.layout_["columns"]), max(1, self.layout_["rows"])
        return QSize(2 * MARGIN + columns * BOX_WIDTH + (columns - 1) * GAP_WIDTH + (GAP_WIDTH // 2 if self.back else 0),
                     2 * MARGIN + rows * BOX_HEIGHT + (rows - 1) * GAP_HEIGHT + 18 * len(self.back))

    @staticmethod
    def box(column, row):
        return QRectF(MARGIN + column * (BOX_WIDTH + GAP_WIDTH), MARGIN + row * (BOX_HEIGHT + GAP_HEIGHT), BOX_WIDTH, BOX_HEIGHT)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette, metrics = self.palette(), painter.fontMetrics()
        ink = palette.color(QPalette.ColorRole.Text)
        lines, words = [], []
        nodes, low = self.layout_["nodes"], self.height() - MARGIN
        for link in self.layout_["links"]:
            a, b = self.box(*nodes[link["from"]]), self.box(*nodes[link["to"]])
            path = QPainterPath(QPointF(a.right(), a.center().y()))
            if link["back"]:
                floor = low - 18 * self.back.index(link)
                right, left = a.right() + 14, b.center().x()
                for x, y in ((right, a.center().y()), (right, floor), (left, floor), (left, b.bottom())):
                    path.lineTo(x, y)
                tip, way = QPointF(left, b.bottom()), QPointF(0, -1)
                words.append((QPointF((right + left) / 2, floor), self.words(link), abs(right - left) - 12))
            else:
                at = path.currentPosition()
                for column, row in (*link["through"], nodes[link["to"]]):
                    box = self.box(column, row)
                    to, half = QPointF(box.left(), box.center().y()), GAP_WIDTH / 2
                    path.cubicTo(QPointF(at.x() + half, at.y()), QPointF(to.x() - half, to.y()), to)
                    if (column, row) != tuple(nodes[link["to"]]):
                        path.lineTo(box.right(), to.y())
                    at = path.currentPosition()
                tip, way = at, QPointF(1, 0)
                first = self.box(*(link["through"][0] if link["through"] else nodes[link["to"]]))
                words.append((QPointF((a.right() + first.left()) / 2, (a.center().y() + first.center().y()) / 2), self.words(link), GAP_WIDTH - 14))
            lines.append((path, tip, way))
        free = QRegion(self.rect())             # the lines leave room for the words on them
        for i, (middle, text, width) in enumerate(words):
            text = metrics.elidedText(text, Qt.TextElideMode.ElideRight, int(width))
            size = metrics.size(0, text)
            place = QRectF(middle.x() - size.width() / 2 - 3, middle.y() - size.height() / 2, size.width() + 6, size.height())
            words[i] = place, text
            if text:
                free -= QRegion(place.toRect())
        painter.setClipRegion(free)
        painter.setPen(QPen(ink, 1.5))
        for path, tip, way in lines:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
            side = QPointF(-way.y(), way.x())
            painter.setBrush(ink)
            painter.drawPolygon(QPolygonF([tip, tip - way * 8 + side * 4, tip - way * 8 - side * 4]))
        painter.setClipping(False)
        for place, text in words:
            painter.drawText(place, Qt.AlignmentFlag.AlignCenter, text)
        for key, at in nodes.items():
            box, chosen = self.box(*at), key == self.current
            painter.setBrush(palette.color(QPalette.ColorRole.Highlight if chosen else QPalette.ColorRole.Base))
            painter.setPen(QPen(ink, 1))
            painter.drawRoundedRect(box, 5, 5)
            painter.setPen(palette.color(QPalette.ColorRole.HighlightedText if chosen else QPalette.ColorRole.Text))
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, metrics.elidedText(self.names[key], Qt.TextElideMode.ElideRight, BOX_WIDTH - 12))
        painter.end()

    def mousePressEvent(self, event):
        for key, at in self.layout_["nodes"].items():
            if self.box(*at).contains(event.position()):
                self.picked.emit(key)
                return
