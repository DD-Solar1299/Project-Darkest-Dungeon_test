"""Pictures side by side under headings, painted as one widget so that thousands of them stay fast.

The board knows only tiles and pixmaps. ``picture`` of a tile is any key into ``pixmaps``; a missing key means the
picture is still being made and None that there is none. One click chooses, Ctrl adds, a double click or Enter opens.
"""
from bisect import bisect_right
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QAbstractScrollArea, QFrame, QToolTip

from dd_viewer.frontend.components.theme import painted

GAP, PAD, HEAD, LINE = 8, 7, 34, 17


@dataclass(frozen=True, slots=True)
class Tile:
    key: object
    title: str
    note: str = ""
    picture: object = None
    marked: str = ""            # e.g. "Picked"; also changes the frame
    tip: str = ""


@dataclass(frozen=True, slots=True)
class Section:
    title: str
    tiles: tuple
    note: str = ""


class PictureBoard(QAbstractScrollArea):
    chosen = Signal()               # the selection changed
    opened = Signal(object)         # key of the tile
    moved = Signal()                # other tiles are on screen

    def __init__(self, pixmaps, *, picture=QSize(112, 108), many=True, strip=False, open_on_click=False):
        super().__init__()
        self.pixmaps, self.picture, self.many, self.strip = pixmaps, picture, many, strip
        self.open_on_click = open_on_click
        self.sections, self.tiles, self.rects, self.heads = (), [], [], []
        self.selected, self.current, self.empty = [], -1, ""
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded if strip else Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        if strip:
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.setFixedHeight(self.tile_size().height() + 16)
        for bar in (self.verticalScrollBar(), self.horizontalScrollBar()):
            bar.valueChanged.connect(lambda *_: (self.viewport().update(), self.moved.emit()))

    def tile_size(self):
        return QSize(self.picture.width() + 2 * PAD, self.picture.height() + 2 * PAD + 2 * LINE + 2)

    # -- content -------------------------------------------------------
    def set_sections(self, sections, *, keep=True):
        """``keep``: the same tiles stay chosen and the place on the page is not lost."""
        before = self.keys() if keep else []
        place = (self.horizontalScrollBar().value(), self.verticalScrollBar().value()) if keep else (0, 0)
        self.sections = tuple(s for s in sections if s.tiles)
        self.tiles = [t for s in self.sections for t in s.tiles]
        index = {t.key: i for i, t in enumerate(self.tiles)}
        self.selected = [index[k] for k in before if k in index]
        self.current = self.selected[-1] if self.selected else -1
        self.setAccessibleDescription(self.words(self.current))
        self.arrange()
        self.horizontalScrollBar().setValue(place[0])
        self.verticalScrollBar().setValue(place[1])
        self.moved.emit()

    def keys(self):
        return [self.tiles[i].key for i in self.selected]

    def select(self, keys):
        wanted = set(keys)
        self.selected = [i for i, t in enumerate(self.tiles) if t.key in wanted]
        self.current = self.selected[0] if self.selected else -1
        self.show_tile(self.current)
        self.viewport().update()

    def words(self, i):
        t = self.tiles[i] if 0 <= i < len(self.tiles) else None
        return ", ".join(x for x in (t.title, t.note, t.marked) if x) if t else self.empty

    # -- places --------------------------------------------------------
    def arrange(self):
        size, width = self.tile_size(), self.viewport().width()
        columns = max(1, (width + GAP) // (size.width() + GAP))
        if not self.strip:                  # the tiles share the width of the row
            size = QSize(max(size.width(), min((width + GAP) // columns - GAP, size.width() * 3 // 2)), size.height())
        self.rects, self.heads, y = [], [], 0
        for section in self.sections:
            if not self.strip:
                self.heads.append((QRect(0, y, width, HEAD), section))
                y += HEAD
            for i in range(len(section.tiles)):
                column, row = (i, 0) if self.strip else (i % columns, i // columns)
                self.rects.append(QRect(column * (size.width() + GAP), y + row * (size.height() + GAP), size.width(), size.height()))
            rows = 1 if self.strip else -(-len(section.tiles) // columns)
            y += rows * (size.height() + GAP) + (0 if self.strip else GAP)
        self.columns = columns
        self.bottoms = [r.bottom() for r in self.rects]
        bar = self.horizontalScrollBar() if self.strip else self.verticalScrollBar()
        page = width if self.strip else self.viewport().height()
        whole = (self.rects[-1].right() + 1 if self.rects else 0) if self.strip else y
        bar.setRange(0, max(0, whole - page))
        bar.setPageStep(page)
        bar.setSingleStep(48)
        self.viewport().update()

    def _offset(self):
        return self.horizontalScrollBar().value() if self.strip else 0, 0 if self.strip else self.verticalScrollBar().value()

    def on_screen(self):
        x, y = self._offset()
        seen = QRect(x, y, self.viewport().width(), self.viewport().height())
        if self.strip:
            return [i for i, r in enumerate(self.rects) if r.intersects(seen)]
        out = []
        for i in range(bisect_right(self.bottoms, y - 1), len(self.rects)):
            if self.rects[i].top() > seen.bottom():
                break
            out.append(i)
        return out

    def missing(self):
        """Pictures of the visible tiles that were not made yet."""
        if not self.isVisible():
            return []
        return [p for p in (self.tiles[i].picture for i in self.on_screen()) if p is not None and p not in self.pixmaps]

    def index_at(self, point):
        x, y = self._offset()
        point = QPointF(point).toPoint()
        point.setX(point.x() + x)
        point.setY(point.y() + y)
        return next((i for i in self.on_screen() if self.rects[i].contains(point)), -1)

    def show_tile(self, i):
        if not 0 <= i < len(self.rects):
            return
        r, bar = self.rects[i], self.horizontalScrollBar() if self.strip else self.verticalScrollBar()
        low, high = (r.left(), r.right()) if self.strip else (r.top() - HEAD, r.bottom())
        if low < bar.value():
            bar.setValue(low)
        elif high > bar.value() + bar.pageStep():
            bar.setValue(high - bar.pageStep() + 1)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange()
        self.moved.emit()

    def showEvent(self, event):
        super().showEvent(event)
        self.moved.emit()

    # -- choosing ------------------------------------------------------
    def choose(self, i, add=False):
        self.current = i
        if i < 0:
            self.selected = []
        elif add and self.many:
            self.selected = [s for s in self.selected if s != i] if i in self.selected else [*self.selected, i]
        else:
            self.selected = [i]
        self.setAccessibleDescription(self.words(i))
        self.viewport().update()
        self.chosen.emit()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            i = self.index_at(event.position())
            self.choose(i, bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier))
            if i >= 0 and self.open_on_click:
                self.opened.emit(self.tiles[i].key)

    def mouseDoubleClickEvent(self, event):
        i = self.index_at(event.position())
        if i >= 0 and not self.open_on_click and event.button() == Qt.MouseButton.LeftButton:
            self.opened.emit(self.tiles[i].key)

    def keyPressEvent(self, event):
        key = event.key()
        steps = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1}
        if not self.strip:
            steps |= {Qt.Key.Key_Up: -self.columns, Qt.Key.Key_Down: self.columns}
        if key in steps and self.tiles:
            i = min(max(self.current + steps[key], 0), len(self.tiles) - 1) if self.current >= 0 else 0
            self.choose(i)
            self.show_tile(i)
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.current >= 0:
            self.opened.emit(self.tiles[self.current].key)
        else:
            super().keyPressEvent(event)

    def viewportEvent(self, event):
        if event.type() == QEvent.Type.ToolTip:
            i = self.index_at(event.position() if hasattr(event, "position") else event.pos())
            QToolTip.showText(event.globalPos(), (self.tiles[i].tip or self.words(i)) if i >= 0 else "", self.viewport())
            return True
        return super().viewportEvent(event)

    # -- painting ------------------------------------------------------
    def paintEvent(self, _event):
        colors, painter = painted(self.window()), QPainter(self.viewport())
        painter.fillRect(self.viewport().rect(), QColor(colors["surface_panel"]))
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        if not self.tiles:
            painter.setPen(QColor(colors["text_muted"]))
            painter.drawText(self.viewport().rect().adjusted(12, 12, -12, -12), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.empty)
            return
        x, y = self._offset()
        painter.translate(-x, -y)
        plain, bold = QFont(self.font()), QFont(self.font())
        bold.setWeight(QFont.Weight.DemiBold)
        for rect, section in self.heads:
            if rect.bottom() < y or rect.top() > y + self.viewport().height():
                continue
            painter.setFont(bold)
            painter.setPen(QColor(colors["brand_text"]))
            painter.drawText(rect, Qt.AlignmentFlag.AlignVCenter, section.title)
            after = painter.fontMetrics().horizontalAdvance(section.title) + 10
            painter.setFont(plain)
            painter.setPen(QColor(colors["text_muted"]))
            painter.drawText(rect.adjusted(after, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter,
                f"{len(section.tiles):,}" + (" · " + section.note if section.note else ""))
        for i in self.on_screen():
            self._paint_tile(painter, colors, plain, bold, i)

    def _paint_tile(self, painter, colors, plain, bold, i):
        tile, rect, chosen = self.tiles[i], QRectF(self.rects[i]).adjusted(1, 1, -1, -1), i in self.selected
        edge = "accent" if tile.marked else "brand_text" if chosen else "border_divider"
        painter.setPen(QPen(QColor(colors[edge]), 2 if tile.marked or chosen else 1))
        painter.setBrush(QColor(colors["accent_soft" if tile.marked else "brand_soft" if chosen else "surface_input"]))
        painter.drawRoundedRect(rect, 7, 7)
        if i == self.current and self.hasFocus():
            painter.setPen(QPen(QColor(colors["border_focus"]), 1, Qt.PenStyle.DotLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect.adjusted(3, 3, -3, -3), 5, 5)
        area = QRectF(rect.x() + PAD, rect.y() + PAD, rect.width() - 2 * PAD, self.picture.height())
        pixmap = self.pixmaps.get(tile.picture)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(backdrop(colors))
        painter.drawRoundedRect(area, 4, 4)
        if pixmap is not None:
            draw_fitted(painter, pixmap, area)
        else:
            painter.setPen(QColor(colors["text_muted"]))
            painter.drawText(area, Qt.AlignmentFlag.AlignCenter, "–" if tile.picture is None or tile.picture in self.pixmaps else "…")
        text = QRectF(area.x(), area.bottom() + 1, area.width(), LINE)
        painter.setFont(plain)
        if tile.marked:
            painter.setPen(QColor(colors["accent"]))
            wide = painter.fontMetrics().horizontalAdvance("✓") + 4
            painter.drawText(text, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "✓")
        else:
            wide = 0
        painter.setFont(bold)
        painter.setPen(QColor(colors["selection_text" if tile.marked else "text_primary"]))
        painter.drawText(text, Qt.AlignmentFlag.AlignVCenter,
            painter.fontMetrics().elidedText(tile.title, Qt.TextElideMode.ElideRight, int(text.width()) - wide))
        painter.setFont(plain)
        painter.setPen(QColor(colors["text_muted"]))
        painter.drawText(text.translated(0, LINE), Qt.AlignmentFlag.AlignVCenter,
            painter.fontMetrics().elidedText(tile.note, Qt.TextElideMode.ElideRight, int(text.width())))


def backdrop(colors):
    """Behind a picture: the game's figures are mostly black, so the dark look needs a lighter ground."""
    return QColor(colors["scroll_handle" if QColor(colors["surface_panel"]).lightness() < 128 else "surface_input"])


def draw_fitted(painter, pixmap, area, *, grow=1.0):
    """The whole picture in the middle of ``area``; small ones are made at most ``grow`` times larger."""
    share = min(area.width() / pixmap.width(), area.height() / pixmap.height(), grow)
    w, h = pixmap.width() * share, pixmap.height() * share
    painter.drawPixmap(QRectF(area.center().x() - w / 2, area.center().y() - h / 2, w, h), pixmap, QRectF(pixmap.rect()))


class PicturePage(QFrame):
    """One large picture. ``pixmap`` None with ``text`` says why there is none."""

    def __init__(self, height=300):
        super().__init__()
        self.pixmap, self.text = None, ""
        self.setMinimumSize(120, height)

    def show_picture(self, pixmap, text=""):
        self.pixmap, self.text = pixmap, text
        self.update()

    def paintEvent(self, _event):
        colors, painter = painted(self.window()), QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        painter.setPen(QColor(colors["border_default"]))
        painter.setBrush(backdrop(colors))
        rect = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        painter.drawRoundedRect(rect, 8, 8)
        if self.pixmap is not None:
            draw_fitted(painter, self.pixmap, rect.adjusted(12, 12, -12, -12), grow=3.0)
        else:
            painter.setPen(QColor(colors["text_muted"]))
            painter.drawText(rect.adjusted(12, 12, -12, -12), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.text)
