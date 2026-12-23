"""The map form as a picture: rooms on a grid and the halls between them. The table under it holds the same values."""
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QPainter, QPalette, QPen
from PySide6.QtWidgets import QWidget

from dd_viewer.shared.models.creation import MAP_SIZE

CELL_WIDTH, CELL_HEIGHT = 120, 66           # one room and the hall to the next
ROOM_WIDTH, ROOM_HEIGHT = 74, 38


class MapView(QWidget):
    room_clicked = Signal(int, int)         # x, y from 1, also of an empty place
    hall_clicked = Signal(int, int, str)    # the left or lower room, "right" | "up"

    def __init__(self, words):
        super().__init__()
        self.words, self.rows, self.start, self.current, self.high = words, [], 1, -1, 3
        self.setObjectName("creationMap")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(self.sizeHint())

    def sizeHint(self):
        return QSize(CELL_WIDTH * MAP_SIZE, CELL_HEIGHT * self.high)

    def show_rows(self, rows, start, current):
        """``rows``: the typed form rows; places that are not whole numbers on the grid are left out."""
        self.rows, self.start, self.current = rows, str(start).strip(), current
        # Row 1 is at the bottom, with one empty row above the highest room.
        self.high = min(MAP_SIZE, max([2, *(y for _, y in self._places())]) + 1)
        self.setFixedSize(self.sizeHint())
        self.setAccessibleName(self.words("map_picture"))
        self.setToolTip(self.words("map_hint"))
        self.update()

    def _places(self):
        places = {}
        for i, row in enumerate(self.rows):
            try:
                spot = int(row["x"]), int(row["y"])
            except (TypeError, ValueError):
                continue
            if all(1 <= n <= MAP_SIZE for n in spot):
                places.setdefault(spot, i)
        return places

    def _middle(self, x, y):
        return QPointF((x - .5) * CELL_WIDTH, (self.high - y + .5) * CELL_HEIGHT)

    def _room(self, x, y):
        at = self._middle(x, y)
        return QRectF(at.x() - ROOM_WIDTH / 2, at.y() - ROOM_HEIGHT / 2, ROOM_WIDTH, ROOM_HEIGHT)

    def paintEvent(self, event):
        painter, colors, places = QPainter(self), self.palette(), self._places()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = colors.color
        faint = color(QPalette.ColorRole.Text)
        faint.setAlpha(45)
        for x in range(1, MAP_SIZE + 1):
            for y in range(1, self.high + 1):
                if (x, y) not in places:
                    painter.setPen(QPen(faint, 1, Qt.PenStyle.DotLine))
                    painter.drawRoundedRect(self._room(x, y), 4, 4)
        small = painter.font()
        small.setPointSizeF(max(7, small.pointSizeF() * .8))
        painter.setFont(small)
        for (x, y), i in places.items():
            for way, there in (("right", (x + 1, y)), ("up", (x, y + 1))):
                hall = self.rows[i][way]
                if hall == "none":
                    continue
                joined = there in places
                near, far = self._room(x, y), self._room(*there)
                a, b = (QPointF(near.right(), near.center().y()), QPointF(far.left(), far.center().y())) if way == "right" else (
                    QPointF(near.center().x(), near.top()), QPointF(far.center().x(), far.bottom()))
                painter.setPen(QPen(color(QPalette.ColorRole.Text) if joined else faint, 3 if joined else 1, Qt.PenStyle.SolidLine if joined else Qt.PenStyle.DashLine))
                painter.drawLine(a, b)
                if joined and hall != "open":
                    text = self.words("hall." + hall)
                    # Over a level hall, beside an upright one.
                    box = QRectF(a.x() - 6, a.y() - 20, b.x() - a.x() + 12, 16) if way == "right" else QRectF(a.x() + 6, b.y(), ROOM_WIDTH, a.y() - b.y())
                    painter.drawText(box, Qt.AlignmentFlag.AlignCenter if way == "right" else Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        for (x, y), i in places.items():
            row, box, chosen, first = self.rows[i], self._room(x, y), i == self.current, str(i + 1) == self.start
            painter.setBrush(color(QPalette.ColorRole.Highlight if chosen else QPalette.ColorRole.Base))
            painter.setPen(QPen(color(QPalette.ColorRole.Text), 3 if first else 1))
            painter.drawRoundedRect(box, 4, 4)
            painter.setPen(color(QPalette.ColorRole.HighlightedText if chosen else QPalette.ColorRole.Text))
            text = self.words("map_start") if first and row["room"] == "empty" else self.words("room." + row["room"])
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, f"{i + 1}\n{text}")
        painter.end()

    def target(self, point):
        """("room", x, y) or ("hall", x, y, way) under a point."""
        x, y = int(point.x() // CELL_WIDTH) + 1, self.high - int(point.y() // CELL_HEIGHT)
        places, box = self._places(), self._room(x, y)
        if not box.contains(point):
            left, low = point.x() < box.left(), point.y() > box.bottom()
            for spot, way, hit in (((x, y), "right", point.x() > box.right()), ((x - 1, y), "right", left), ((x, y), "up", point.y() < box.top()), ((x, y - 1), "up", low)):
                other = (spot[0] + 1, spot[1]) if way == "right" else (spot[0], spot[1] + 1)
                if hit and spot in places and other in places:
                    return "hall", *spot, way
        return "room", x, y

    def mousePressEvent(self, event):
        kind, *where = self.target(event.position())
        x, y = where[:2]
        if event.button() is Qt.MouseButton.LeftButton and 1 <= x <= MAP_SIZE and 1 <= y <= self.high:
            (self.hall_clicked if kind == "hall" else self.room_clicked).emit(*where)
