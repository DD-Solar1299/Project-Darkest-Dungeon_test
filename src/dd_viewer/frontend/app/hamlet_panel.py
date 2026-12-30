"""Hamlet (town) screens: overview, viewer, build, codex, skin and settings.

One panel serves the six routes. The left side lists buildings, districts, events and whole-town
files; the right side shows the selected record the way the screen needs it. Reads go through
the TaskBridge (MODULE_READ, scope ``hamlet.<screen>``); every jump is an internal address.
"""
import re

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QFrame, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
    QScrollArea, QSizePolicy, QSplitter, QVBoxLayout, QWidget)

from dd_viewer.frontend.app.document_link import document_button
from dd_viewer.frontend.app.list_pictures import ListPictures, picture_key
from dd_viewer.frontend.app.source_text import source_name, source_text
from dd_viewer.frontend.app.hamlet_settings import HamletSettingsEditor
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.components.primitives import ActionButton, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.frontend.components.record_list import Column, Record, RecordList
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import SOURCE_TYPES, ReadCommand, ReadOperation
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.hamlet import (KINDS_BY_SCREEN, MAX_TEXT, ROUTES, HamletDetail, HamletList, hamlet_address)

LINKS_PER_ROW = 3
IMAGES_PER_PAGE = 12
IDS_ONLY = ("activities", "data", "tone")      # facts that are only names from the files: shown on the page, not in the list
_INDEX = re.compile(r"(\[\d+\])+$")


class TownMap(QWidget):
    """Approximate town picture with one click box per placed building."""
    chosen = Signal(str)

    def __init__(self, data, pixmap, selected=None):
        super().__init__()
        self.setObjectName("hamletMap")
        self.data, self.pixmap, self.selected, self.hover = data, pixmap, selected, None
        self.setMouseTracking(True)
        self.setMinimumSize(320, 180)
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return round(width * self.data.height / self.data.width)

    def rect_of(self, box):
        k = min(self.width() / self.data.width, self.height() / self.data.height)
        return QRectF(box.x * k, box.y * k, box.w * k, box.h * k)

    def box_at(self, point):
        hits = [b for b in self.data.boxes if self.rect_of(b).contains(point)]
        return min(hits, key=lambda b: b.w * b.h, default=None)     # the smallest box wins where boxes overlap

    def paintEvent(self, event):
        painter = QPainter(self)
        k = min(self.width() / self.data.width, self.height() / self.data.height)
        area = QRectF(0, 0, self.data.width * k, self.data.height * k)
        painter.setClipRect(area)
        painter.fillRect(area, QColor(24, 26, 32))
        if self.pixmap is not None:
            painter.drawPixmap(area.toRect(), self.pixmap)
        for box in self.data.boxes:
            rect, active = self.rect_of(box), box is self.hover or box.building_id == self.selected
            painter.fillRect(rect, QColor(190, 40, 40, 110) if active else QColor(10, 10, 10, 60))
            painter.setPen(QPen(QColor(230, 200, 120) if box.known else QColor(150, 150, 150), 2 if active else 1,
                                Qt.PenStyle.SolidLine if box.known else Qt.PenStyle.DashLine))
            painter.drawRect(rect)
        for box in self.data.boxes:       # names last, kept inside the picture and readable on any background
            metrics = painter.fontMetrics()
            w, h = metrics.horizontalAdvance(box.name) + 8, metrics.height() + 2
            centre = self.rect_of(box).center()
            x = max(0, min(area.width() - w, centre.x() - w / 2))
            y = max(0, min(area.height() - h, centre.y() - h / 2))
            painter.fillRect(QRectF(x, y, w, h), QColor(0, 0, 0, 170))
            painter.setPen(QColor(245, 235, 215) if box.known else QColor(180, 180, 180))
            painter.drawText(QRectF(x, y, w, h), Qt.AlignmentFlag.AlignCenter, box.name)

    def mouseMoveEvent(self, event):
        box = self.box_at(event.position())
        if box is not self.hover:
            self.hover = box
            self.setCursor(Qt.CursorShape.PointingHandCursor if box is not None and box.known else Qt.CursorShape.ArrowCursor)
            self.update()

    def leaveEvent(self, event):
        self.hover = None
        self.update()

    def mouseReleaseEvent(self, event):
        box = self.box_at(event.position())
        if box is not None and box.known:
            self.chosen.emit(box.building_id)


class HamletPanel(QWidget):
    def __init__(self, shell, bridge, maker=None):
        super().__init__()
        self.setObjectName("hamletPanel")
        self.shell, self.bridge = shell, bridge
        self.screen = None
        self.items, self.detail, self.page = (), None, 0
        self.task_id, self.queued, self.loaded = None, None, None
        self.wanted = None                     # filters of the record to show next
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.intro = plain_label()
        self.intro.setObjectName("hamletIntro")
        root.addWidget(self.intro)
        row = QHBoxLayout()
        self.kind = SelectField()
        self.kind.setObjectName("hamletKind")
        self.kind.currentIndexChanged.connect(lambda *_: self.request_list())
        self.query = TextField()
        self.query.setObjectName("hamletQuery")
        self.query.setMaxLength(MAX_TEXT)
        self.query.returnPressed.connect(self.search)
        self.search_button = ActionButton(role="primary")
        self.search_button.setObjectName("hamletSearch")
        self.search_button.clicked.connect(self.search)
        row.addWidget(self.kind)
        row.addWidget(self.query, 1)
        row.addWidget(self.search_button)
        root.addLayout(row)
        self.status = plain_label()
        self.status.setObjectName("hamletStatus")
        root.addWidget(self.status)
        split = QSplitter(Qt.Orientation.Horizontal)
        self.list = RecordList(lambda: shell.colors)
        self.pictures = ListPictures(self.list, bridge)
        self.list.setObjectName("hamletList")
        self.list.setMinimumWidth(240)
        self.list.currentRowChanged.connect(self.row_changed)
        split.addWidget(self.list)
        side = QWidget()
        self.side = QVBoxLayout(side)
        self.side.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        host = QWidget()
        self.body = QVBoxLayout(host)
        self.scroll.setWidget(host)
        self.side.addWidget(self.scroll)
        split.addWidget(side)
        split.setStretchFactor(1, 3)
        split.setSizes([540, 720])
        split.setMinimumHeight(640)
        root.addWidget(split, 1)
        if maker is None:
            from dd_viewer.modules import load
            maker = load("dd_viewer.backend.services.hamlet.mod_maker:create")()
        self.editor = HamletSettingsEditor(shell, maker)
        self.editor.hide()
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self.translate()

    # -- text ---------------------------------------------------------
    def ui(self, key, **values):
        text = self.shell.ui(key)
        return text.format(**values) if values else text

    def field_name(self, name):
        """File field → readable name; unknown fields keep the name used in the file."""
        if name.startswith("alpha.hamlet."):
            return self.ui(name)
        index = _INDEX.search(name)
        stem = name[:index.start()] if index else name
        key = "alpha.hamlet.f." + stem.rsplit(".", 1)[-1]
        text = self.shell.ui(key)
        return name if text == key else text + (" " + index.group() if index else "")

    def translate(self):
        self.search_button.setText(self.ui("alpha.hamlet.search"))
        self.search_button.setAccessibleName(self.ui("alpha.hamlet.search"))
        self.fill_kinds()
        if self.screen:
            self.intro.setText(self.ui("alpha.hamlet.intro." + self.screen))
            hint = self.ui("alpha.hamlet.search_codex" if self.screen == "codex" else "alpha.hamlet.search_hint")
            self.query.setPlaceholderText(hint)
            self.query.setAccessibleName(hint)
        self.list.set_titles(self.ui("alpha.pictures.name"), (Column(self.ui("alpha.hamlet.kind"), 80),), self.ui("alpha.pictures.source"))
        self.fill_list()
        self.editor.translate()

    def fill_kinds(self):
        kinds = KINDS_BY_SCREEN.get(self.screen, ())
        current = self.kind.currentData()
        self.kind.blockSignals(True)
        self.kind.clear()
        if len(kinds) != 1:
            self.kind.addItem(self.ui("alpha.hamlet.kind.all"), None)
        for kind in kinds:
            self.kind.addItem(self.ui("alpha.hamlet.kind." + kind), kind)
        self.kind.setCurrentIndex(max(0, self.kind.findData(current)))
        self.kind.setAccessibleName(self.ui("alpha.hamlet.kind"))
        self.kind.blockSignals(False)

    # -- routing ------------------------------------------------------
    def sources_changed(self):
        self.loaded = None

    def show_route(self, route):
        self.setVisible(route in ROUTES)
        if route not in ROUTES:
            return
        screen = route.split(".", 1)[1]
        if screen != self.screen:
            previous, self.screen = self.detail, screen
            self.items, self.detail, self.loaded, self.page, self.wanted = (), None, None, 0, None
            self.clear()
            self.query.clear()
            self.kind.blockSignals(True)
            self.kind.clear()                  # each screen starts with every kind
            self.kind.blockSignals(False)
            self.translate()
            # Keep looking at the same record when only the screen changes.
            if previous is not None and previous.item.kind in KINDS_BY_SCREEN[screen]:
                i = previous.item
                self.wanted = {"kind": i.kind, "id": i.data_id, "source": i.source_id}
        if self.loaded is None:
            QTimer.singleShot(0, self.first_load)

    def first_load(self):
        if self.loaded is None and self.screen is not None:
            self.request_list()

    def open_params(self, route, params):
        """``?id=[&kind=&source=&path=]`` opens one record, ``?q=`` filters the list."""
        if route not in ROUTES:
            return False
        params = dict(params)
        self.wanted = {k: params[k] for k in ("kind", "id", "source", "path") if params.get(k)} if params.get("id") else None
        self.page = 0
        if "q" in params:
            self.query.setText(params["q"][:MAX_TEXT])
        if self.loaded is not None and self.wanted:
            return self.request_detail()
        return self.request_list()

    # -- requests -----------------------------------------------------
    def _submit(self, filters, text=None):
        if self.bridge is None:
            self.status.setText(self.ui("alpha.hamlet.no_data"))
            return False
        panel, settings = self.shell.read_panel, self.shell.applied_settings
        types = tuple(panel.selected_types) if panel is not None else ()
        command = ReadCommand(ReadOperation.MODULE_READ, query=Query("hamlet." + self.screen,
            settings.game_language if settings is not None else self.shell.language, text=text, filters=filters),
            source_types=types or tuple(SOURCE_TYPES))
        if not self.bridge.accepting:
            self.queued = command
            return False
        return self._send(command)

    def _send(self, command):
        try:
            task = self.bridge.submit(command)
        except ValueError:
            self.status.setText(self.ui("status.task_request_rejected"))
            return False
        self.task_id = task.operation_id
        self.status.setText(self.ui("alpha.hamlet.loading"))
        return True

    def request_list(self):
        text = None if self.screen == "codex" else self.query.text().strip() or None
        return self._submit({"kind": self.kind.currentData()} if self.kind.currentData() else {}, text)

    def request_detail(self):
        filters = dict(self.wanted)
        if self.page:
            filters["page"] = str(self.page)
        return self._submit(filters, self.query.text().strip() or None if self.screen == "codex" else None)

    def search(self):
        """The codex searches the dialogue of the open record; other screens search the list."""
        if self.screen == "codex" and self.wanted:
            return self.request_detail()
        return self.request_list()

    def completed(self, event, result):
        if event.task.operation_id != self.task_id:
            return
        self.task_id = None
        data = result.data if result.status in (ResultStatus.OK, ResultStatus.PARTIAL) else None
        follow = None
        if isinstance(data, HamletList) and data.screen == self.screen:
            self.show_items(data)
            if self.wanted is None and data.items and self.detail is None:
                self.want(data.items[0])
            follow = self.request_detail if self.wanted and self.queued is None else None
        elif isinstance(data, HamletDetail) and data.screen == self.screen:
            self.show_detail(data)
        elif result.status is ResultStatus.CANCELLED:
            self.status.setText(self.ui("state.taskstate.cancelled"))
        elif data is None:
            self.status.setText(self.ui(result.errors[0].message_key if result.errors else "alpha.hamlet.failed"))
        if self.queued is not None:
            command, self.queued = self.queued, None
            follow = lambda: self._send(command)
        if follow is not None:
            QTimer.singleShot(0, follow)

    # -- list ---------------------------------------------------------
    def want(self, item):
        self.wanted = {"kind": item.kind, "id": item.data_id, "source": item.source_id}
        if item.kind != "town":
            self.wanted["path"] = item.path
        self.page = 0

    def fill_list(self):
        records = []
        for item in self.items:
            town = item.kind == "town"
            facts = (item.context, *(f"{self.field_name(k)} {v}" for k, v in item.summary if k not in IDS_ONLY))
            records.append(Record(source_text(self.shell, item.name) if town else item.name, " · ".join(f for f in facts if f),
                (self.ui("alpha.hamlet.kind." + item.kind),), "" if town else source_name(self.shell, item.source_label, item.source_id),
                item.data_id, None if town else picture_key(item.kind, item.source_id, item.data_id)))
        self.list.set_records(records, pictures=True)

    def show_items(self, data):
        self.loaded, self.items = data.index_revision, data.items
        self.fill_list()
        self.status.setText(self.ui("alpha.hamlet.count", count=len(data.items), total=data.total) if data.items
                            else self.ui("alpha.hamlet.empty"))
        if self.detail is not None:
            self.select(self.detail.item)

    def select(self, item):
        same = lambda i: (i.kind, i.data_id, i.source_id, i.path) == (item.kind, item.data_id, item.source_id, item.path)
        row = next((n for n, i in enumerate(self.items) if same(i)), -1)
        self.list.blockSignals(True)
        self.list.setCurrentRow(row)
        self.list.blockSignals(False)

    def row_changed(self, row):
        if 0 <= row < len(self.items):
            self.want(self.items[row])
            self.request_detail()

    # -- detail -------------------------------------------------------
    def clear(self):
        self.editor.hide()
        self.body.removeWidget(self.editor)
        self.editor.setParent(self)
        self.editor.hide()
        while self.body.count():
            widget = self.body.takeAt(0).widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def link_grid(self, links, name="hamletLink"):
        host = QWidget()
        grid = QGridLayout(host)
        grid.setContentsMargins(0, 0, 0, 0)
        for i, link in enumerate(links):
            button = ActionButton(self.ui(link.label) if link.label.startswith("alpha.") else source_text(self.shell, link.label))
            button.setObjectName(name)
            button.setProperty("hamletAddress", link.address)      # internal; the user sees the label only
            button.clicked.connect(lambda checked=False, a=link.address: self.shell.open_address(a))
            grid.addWidget(button, i // LINKS_PER_ROW, i % LINKS_PER_ROW)
        grid.setColumnStretch(LINKS_PER_ROW, 1)
        return host

    def show_detail(self, detail):
        self.detail = detail
        item = detail.item
        if self.wanted is None or self.wanted.get("id") != item.data_id:
            self.want(item)
        self.clear()
        self.select(item)
        self.status.setText(self.ui("alpha.hamlet.count", count=len(self.items), total=len(self.items)) if self.items else "")
        title = plain_label()
        title.setObjectName("catalogTitle")
        title.setText(source_text(self.shell, item.name))
        self.body.addWidget(title)
        meta = [self.ui("alpha.hamlet.kind." + item.kind), "" if item.kind == "town" else item.data_id, source_text(self.shell, item.source_label), item.context,
                {"FALLBACK_SOURCE": self.ui("alpha.hamlet.name_other"), "MISSING": self.ui("alpha.hamlet.name_none")}.get(item.name_status, "")]
        self.body.addWidget(plain_label(" · ".join(m for m in meta if m)))
        button = document_button(self.shell, item.kind, item.data_id, item.source_id) if self.screen in ("list", "viewer") else None
        if button is not None:
            self.body.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
        if detail.links:
            self.body.addWidget(self.link_grid(detail.links, "hamletGo"))
        for key, value in detail.warnings:
            warning = plain_label("⚠ " + self.ui(key, detail=value))
            warning.setObjectName("hamletWarning")
            self.body.addWidget(warning)
        if detail.description:
            self.body.addWidget(plain_label(detail.description))
        if detail.town_map is not None:
            self.add_map(detail)
        elif self.screen == "list":
            self.body.addWidget(plain_label(self.ui("alpha.hamlet.note.no_map")))
        if detail.images:
            self.add_images(detail)
        if self.screen == "settings":
            self.editor.load(detail)
            self.body.addWidget(self.editor)
            self.editor.show()
        for section in detail.sections:
            if section.rows or section.links or section.note_key:
                self.body.addWidget(self.section_box(section))
        if detail.other_sources:
            box = QGroupBox(self.ui("alpha.hamlet.other_sources"))
            QVBoxLayout(box).addWidget(self.link_grid(detail.other_sources))
            self.body.addWidget(box)
        if self.screen == "viewer" and detail.documents:
            self.add_raw(detail)
        if detail.files:
            self.body.addWidget(plain_label(self.ui("alpha.hamlet.files") + "\n" + "\n".join(detail.files)))
        self.body.addStretch(1)
        self.scroll.verticalScrollBar().setValue(0)

    def section_box(self, section):
        box = QGroupBox(self.ui(section.title_key))
        grid = QGridLayout(box)
        grid.setColumnStretch(1, 1)
        dialogue = section.title_key.startswith("alpha.hamlet.dialogue.")
        for r, (name, value) in enumerate(section.rows):
            key, text = plain_label(), plain_label()
            key.setText(name.replace("_", "_\u200b") if dialogue else self.field_name(name))     # long keys may wrap
            key.setToolTip(name)
            key.setMaximumWidth(260)
            text.setText(value)
            text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            grid.addWidget(key, r, 0, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(text, r, 1)
        n = len(section.rows)
        if section.links:
            grid.addWidget(self.link_grid(section.links), n, 0, 1, 2)
        if section.note_key:
            grid.addWidget(plain_label(self.ui(section.note_key)), n + 1, 0, 1, 2)
        return box

    def add_map(self, detail):
        data = detail.town_map
        pixmap = preview(data.background, data.width, data.height) if data.background is not None else None
        widget = TownMap(data, pixmap, detail.item.data_id if detail.item.kind == "building" else None)
        widget.setAccessibleName(self.ui("alpha.hamlet.map"))
        widget.chosen.connect(self.open_building)
        self.body.addWidget(widget)
        lines = [self.ui("alpha.hamlet.note.map"), self.ui("alpha.hamlet.map_source", source=data.layout_source)]
        if pixmap is None:
            lines.append(self.ui("alpha.hamlet.note.no_background"))
        self.body.addWidget(plain_label(" ".join(lines)))

    def open_building(self, building_id):
        return self.shell.open_address(hamlet_address(self.screen, "building", building_id))

    def picture(self, image, width=300, height=200):
        label = plain_label()
        pixmap = preview(image, width, height) if image is not None else None
        if pixmap is None:
            label.setText(self.ui("alpha.hamlet.image.unavailable", reason=(image.reason if image is not None else "")))
        else:
            label.setPixmap(pixmap)
            label.setObjectName("hamletImage")
        return label

    def add_images(self, detail):
        box = QGroupBox(self.ui("alpha.hamlet.images", total=detail.images_total))
        grid = QGridLayout(box)
        for i, image in enumerate(detail.images):
            cell = QWidget()
            column = QVBoxLayout(cell)
            size = image.image.dimensions if image.image is not None else None
            column.addWidget(self.picture(image.image))
            state = self.ui("alpha.hamlet.base_" + image.base_state) if image.base_state else ""
            column.addWidget(plain_label(" · ".join(t for t in (self.ui(image.group), f"{size[0]}×{size[1]}" if size else "", state) if t)))
            if image.base_image is not None:
                column.addWidget(plain_label(self.ui("alpha.hamlet.base_picture")))
                column.addWidget(self.picture(image.base_image))
            path = QLabel(image.path.rsplit("/", 1)[-1])
            path.setTextFormat(Qt.TextFormat.PlainText)
            path.setToolTip(image.path)
            column.addWidget(path)
            column.addStretch(1)
            grid.addWidget(cell, i // 3, i % 3)
        self.body.addWidget(box)
        pages = (detail.images_total + IMAGES_PER_PAGE - 1) // IMAGES_PER_PAGE
        if pages > 1:
            host = QWidget()
            row = QHBoxLayout(host)
            for name, step in (("previous", -1), ("next", 1)):
                button = ActionButton(self.ui("alpha.hamlet." + name))
                button.setObjectName("hamletPage_" + name)
                button.setEnabled(0 <= self.page + step < pages)
                button.clicked.connect(lambda checked=False, s=step: self.turn_page(s))
                row.addWidget(button)
            row.addWidget(plain_label(f"{self.page + 1} / {pages}"))
            row.addStretch(1)
            self.body.addWidget(host)

    def turn_page(self, step):
        self.page = max(0, self.page + step)
        return self.request_detail()

    def add_raw(self, detail):
        button = ActionButton(self.ui("alpha.hamlet.raw_show"))
        button.setObjectName("hamletRaw")
        text = ReadOnlyText()
        text.setObjectName("hamletRawText")
        text.setPlainText("\n\n".join(f"── {d.path} ──\n{d.text}" for d in detail.documents))
        text.setMinimumHeight(320)
        text.hide()

        def toggle():
            text.setVisible(text.isHidden())
            button.setText(self.ui("alpha.hamlet.raw_show" if text.isHidden() else "alpha.hamlet.raw_hide"))
        button.clicked.connect(toggle)
        self.body.addWidget(button)
        self.body.addWidget(text)
