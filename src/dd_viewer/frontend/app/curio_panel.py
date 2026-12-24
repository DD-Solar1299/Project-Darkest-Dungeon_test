"""Curio screens (curio.list / viewer / codex / skin / settings) in one panel.

One curio stays selected while the user moves between the pages. Every read goes through the
TaskBridge as ``MODULE_READ``; relations are buttons whose internal address is opened by the
shell, so back/forward and shortcuts work like everywhere else.
"""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
    QListWidget, QListWidgetItem, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from dd_viewer.frontend.app.document_link import document_button
from dd_viewer.frontend.app.curio_settings import CurioSettings
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.app.source_text import source_text
from dd_viewer.frontend.components.primitives import ActionButton, SelectField, TextField, label as plain_label, present_toggle
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation, SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models import curio as m
from dd_viewer.shared.models.address import Address

FACETS = ("kind", "item", "tag", "region", "alignment", "dungeon")
SCOPES = {m.VIEWER: "curio.viewer", m.CODEX: "curio.codex", m.SKIN: "curio.skin", m.SETTINGS: "curio.source"}
LINK_COLUMNS = 4
MAX_LINKS = 40


class CurioPanel(QWidget):
    def __init__(self, shell, bridge):
        super().__init__()
        self.setObjectName("curioPanel")
        self.shell, self.bridge = shell, bridge
        self.route = m.LIST                   # the page shown; curio.list?id= shows the viewer page
        self.selected = None                  # (curio id, source id or None)
        self.cards, self.data, self.data_key = (), None, None
        self.listed = False
        self.task_id, self.queued, self.current = None, None, None
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        bar = QHBoxLayout()
        self.picker = SelectField()
        self.picker.setObjectName("curioPicker")
        self.picker.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.picker.setMinimumContentsLength(14)
        self.picker.activated.connect(self.picked)
        bar.addWidget(self.picker, 1)
        self.page_buttons = {}
        for route in m.ROUTES:
            button = ActionButton()
            button.setObjectName("curioPage_" + route.split(".")[1])
            button.clicked.connect(lambda checked=False, r=route: self.go(r))
            self.page_buttons[route] = button
            bar.addWidget(button)
        root.addLayout(bar)
        self.status = plain_label()
        self.status.setObjectName("curioStatus")
        root.addWidget(self.status)

        self.pages = QStackedWidget()
        root.addWidget(self.pages, 1)
        self.list_page = self._build_list()
        self.pages.addWidget(self.list_page)
        self.detail_host = QWidget()
        self.detail_layout = QVBoxLayout(self.detail_host)
        self.detail_layout.setContentsMargins(0, 0, 0, 0)
        self.pages.addWidget(self.detail_host)
        self.settings = CurioSettings(self)
        self.pages.addWidget(self.settings)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self.translate()

    # -- building -------------------------------------------------------
    def _build_list(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.query = TextField()
        self.query.setObjectName("curioQuery")
        self.query.setMaxLength(128)
        self.query.returnPressed.connect(self.request_list)
        self.search_button = ActionButton(role="primary")
        self.search_button.setObjectName("curioSearch")
        self.search_button.clicked.connect(self.request_list)
        self.reset_button = ActionButton()
        self.reset_button.setObjectName("curioReset")
        self.reset_button.clicked.connect(self.reset_filters)
        self.view_button = ActionButton()
        self.view_button.setObjectName("curioView")
        self.view_button.clicked.connect(self.toggle_view)
        row.addWidget(self.query, 1)
        for button in (self.search_button, self.reset_button, self.view_button):
            row.addWidget(button)
        box.addLayout(row)
        grid, self.facets, self.facet_labels = QGridLayout(), {}, {}
        for i, key in enumerate(FACETS):
            self.facet_labels[key] = plain_label(wrap=False)
            combo = SelectField()
            combo.setObjectName("curioFilter_" + key)
            combo.addItem("", None)
            combo.activated.connect(self.request_list)
            self.facets[key] = combo
            grid.addWidget(self.facet_labels[key], i // 3, 2 * (i % 3))
            grid.addWidget(combo, i // 3, 2 * (i % 3) + 1)
            grid.setColumnStretch(2 * (i % 3) + 1, 1)
        box.addLayout(grid)
        self.views = QStackedWidget()
        self.table = QTableWidget(0, 7)
        self.table.setObjectName("curioTable")
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.currentCellChanged.connect(lambda row, *_: self.card_selected(row))
        self.table.cellDoubleClicked.connect(lambda *_: self.go(m.VIEWER))
        self.views.addWidget(self.table)
        self.grid = QListWidget()
        self.grid.setObjectName("curioCards")
        self.grid.setViewMode(QListWidget.ViewMode.IconMode)
        self.grid.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.grid.setMovement(QListWidget.Movement.Static)
        self.grid.setWordWrap(True)
        self.grid.setSpacing(8)
        self.grid.currentRowChanged.connect(self.card_selected)
        self.grid.itemDoubleClicked.connect(lambda *_: self.go(m.VIEWER))
        self.views.addWidget(self.grid)
        self.views.setMinimumHeight(420)
        box.addWidget(self.views, 1)
        return page

    # -- text -----------------------------------------------------------
    def ui(self, key, **values):
        text = self.shell.ui(key)
        return text.format(**values) if values else text

    def translate(self):
        for route, button in self.page_buttons.items():
            text = self.ui("alpha.curio.page." + route.split(".")[1])
            button.setText(text)
            present_toggle(button, route == self.route, text)
        self.query.setPlaceholderText(self.ui("alpha.curio.search_hint"))
        self.query.setAccessibleName(self.ui("alpha.curio.search_hint"))
        self.picker.setAccessibleName(self.ui("alpha.curio.pick"))
        self.search_button.setText(self.ui("alpha.curio.search"))
        self.reset_button.setText(self.ui("alpha.curio.reset"))
        self.view_button.setText(self.ui("alpha.curio.show_cards" if self.views.currentIndex() == 0 else "alpha.curio.show_table"))
        for key in FACETS:
            self.facet_labels[key].setText(self.ui("alpha.curio.facet." + key))
            self.facets[key].setItemText(0, self.ui("alpha.curio.all"))
            self.facets[key].setAccessibleName(self.ui("alpha.curio.facet." + key))
        self.table.setHorizontalHeaderLabels([self.ui("alpha.curio.col." + c)
            for c in ("name", "id", "alignment", "kinds", "items", "places", "source")])
        self.settings.translate()
        if self.data is not None and self.route != m.SETTINGS:
            self.render()

    # -- routing ----------------------------------------------------------
    def sources_changed(self):
        self.listed = False

    def show_route(self, route):
        self.setVisible(route in m.ROUTES)
        if route not in m.ROUTES:
            return
        self.show_page(route)
        if not self.listed:
            self.request_list()
        elif route != m.LIST:
            self.request_page()

    def show_page(self, page):
        self.route = page
        for r, button in self.page_buttons.items():
            present_toggle(button, r == page, button.text())
        self.pages.setCurrentIndex(0 if page == m.LIST else 2 if page == m.SETTINGS else 1)

    def open_params(self, route, params):
        params = dict(params)
        if params.get("id"):
            self.selected = (params["id"], params.get("source"))
            self.sync_picker()
            # Links from other screens use the catalog address curio.list?id=: show that curio.
            self.show_page(m.VIEWER if route == m.LIST else route)
            return self.request_page()
        if route == m.LIST and params:
            self.query.setText(params.get("q", ""))
            for key, combo in self.facets.items():
                self.set_facet(combo, params.get(key))
            return self.request_list()
        return True

    def go(self, route):
        """Open a page for the selected curio through the shell, so history keeps it."""
        params = ()
        if self.selected is not None and route != m.LIST:
            params = tuple((k, str(v)) for k, v in (("id", self.selected[0]), ("source", self.selected[1])) if v)
        self.shell.open_address(Address(route, params).format())

    # -- requests -----------------------------------------------------------
    def source_types(self):
        panel = self.shell.read_panel
        return (tuple(panel.selected_types) if panel is not None else ()) or tuple(SOURCE_TYPES)

    def language(self):
        settings = self.shell.applied_settings
        return settings.game_language if settings is not None else self.shell.language

    def submit(self, scope, *, text=None, filters=None):
        command = ReadCommand(ReadOperation.MODULE_READ, query=Query(scope, self.language(), text=text, filters=filters or {}),
            source_types=self.source_types())
        if self.bridge is None:
            self.status.setText(self.ui("alpha.catalog.no_data"))
            return False
        if self.task_id is not None or not self.bridge.accepting:
            self.queued = (scope, text, filters)
            self.status.setText(self.ui("alpha.catalog.waiting"))
            return False
        try:
            task = self.bridge.submit(command)
        except ValueError:
            self.status.setText(self.ui("status.task_request_rejected"))
            return False
        self.task_id, self.current = task.operation_id, (scope, filters)
        self.status.setText(self.ui("alpha.catalog.loading"))
        return True

    def request_list(self, *_):
        filters = {k: c.currentData() for k, c in self.facets.items() if c.currentData()}
        return self.submit("curio.list", text=self.query.text().strip() or None, filters=filters)

    def request_page(self):
        """Load the current page for the selected curio, unless it is already shown."""
        if self.selected is None:
            self.clear()
            self.settings.set_source(None)
            self.status.setText(self.ui("alpha.curio.pick_first"))
            return False
        scope = SCOPES[self.route]
        if self.route == m.SETTINGS and self.settings.source is not None and self.matches(self.settings.source):
            return True                       # keep what the user typed
        filters = {k: v for k, v in (("id", self.selected[0]), ("source", self.selected[1])) if v}
        return self.submit(scope, filters=filters)

    def reload_settings(self):
        """Read the curio again and drop the form's edits."""
        self.settings.source = None
        return self.request_page()

    def matches(self, data):
        return data.data_id == self.selected[0] and self.selected[1] in (None, str(data.ref.source_id))

    def completed(self, event, result):
        if event.task.operation_id != self.task_id:
            if self.queued is not None and self.task_id is None:
                QTimer.singleShot(0, self.run_queued)     # another screen's task has ended
            return
        (scope, _), self.task_id, self.current = self.current, None, None
        data = result.data if result.status in (ResultStatus.OK, ResultStatus.PARTIAL) else None
        if isinstance(data, m.CurioList):
            self.show_list(data)
        elif isinstance(data, m.CurioSource):
            self.selected = (data.data_id, str(data.ref.source_id))
            self.settings.set_source(data)
            self.status.setText("")
        elif data is not None:
            self.selected = (data.data_id, str(data.ref.source_id))
            self.data = data
            self.status.setText("")
            self.render()
        elif result.status is ResultStatus.CANCELLED:
            self.status.setText(self.ui("state.taskstate.cancelled"))
        else:
            self.status.setText(self.ui(result.errors[0].message_key if result.errors else "alpha.catalog.failed"))
            if scope != "curio.list":
                self.clear()
        self.sync_picker()
        if self.queued is not None:
            QTimer.singleShot(0, self.run_queued)

    def run_queued(self):
        if self.queued is not None and self.task_id is None:
            (scope, text, filters), self.queued = self.queued, None
            self.submit(scope, text=text, filters=filters)

    # -- list -----------------------------------------------------------------
    @staticmethod
    def set_facet(combo, value):
        index = combo.findData(value) if value else 0
        if index < 0:
            combo.addItem(value, value)
            index = combo.count() - 1
        combo.setCurrentIndex(index)

    def reset_filters(self):
        self.query.clear()
        for combo in self.facets.values():
            combo.setCurrentIndex(0)
        self.request_list()

    def toggle_view(self):
        self.views.setCurrentIndex(1 - self.views.currentIndex())
        self.translate()

    def show_list(self, data):
        first, self.listed, self.cards = not self.listed, True, data.items
        for key, values in data.facets:
            combo, current = self.facets[key], self.facets[key].currentData()
            combo.clear()
            combo.addItem(self.ui("alpha.curio.all"), None)
            for value in values:
                combo.addItem(value, value)
            if current:
                self.set_facet(combo, current)
        self.table.blockSignals(True)
        self.grid.blockSignals(True)
        self.table.setRowCount(len(data.items))
        self.grid.clear()
        for row, card in enumerate(data.items):
            values = (card.name, card.data_id, card.alignment, ", ".join(card.kinds), ", ".join(card.items),
                ", ".join(card.dungeons) or ", ".join(card.regions),
                source_text(self.shell, card.source_label, card.ref.source_id))
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.table.setItem(row, column, item)
            item = QListWidgetItem(f"{card.name}\n{card.data_id}\n{card.alignment} · {', '.join(card.kinds)}")
            item.setToolTip(source_text(self.shell, card.source_label, card.ref.source_id))
            self.grid.addItem(item)
        if first:
            for column, width in enumerate((170, 170, 80, 210, 190, 150)):
                self.table.setColumnWidth(column, width)
        self.table.blockSignals(False)
        self.grid.blockSignals(False)
        self.status.setText(self.ui("alpha.curio.count", count=len(data.items), total=data.total) if data.total
            else self.ui("alpha.curio.empty"))
        if not self.query.text() and not any(c.currentData() for c in self.facets.values()):
            self.picker.clear()
            for card in data.items:
                text = card.name if card.name == card.data_id else f"{card.name} ({card.data_id})"
                self.picker.addItem(f"{text} · {source_text(self.shell, card.source_label, card.ref.source_id)}", (card.data_id, str(card.ref.source_id)))
        if self.route != m.LIST and first:
            self.request_page()

    def card_selected(self, row):
        if 0 <= row < len(self.cards):
            card = self.cards[row]
            self.selected = (card.data_id, str(card.ref.source_id))
            self.sync_picker()

    def sync_picker(self):
        index = -1
        if self.selected is not None:
            index = next((i for i in range(self.picker.count()) if self.picker.itemData(i)[0] == self.selected[0]
                and self.selected[1] in (None, self.picker.itemData(i)[1])), -1)
        self.picker.setCurrentIndex(index)

    def picked(self, index):
        self.selected = tuple(self.picker.itemData(index))
        self.go(m.VIEWER if self.route == m.LIST else self.route)

    # -- viewer, codex and skin ---------------------------------------------------
    def clear(self):
        self.data = None
        while self.detail_layout.count():
            widget = self.detail_layout.takeAt(0).widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

    def text(self, value, name=None):
        widget = plain_label(value)
        widget.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        if name:
            widget.setObjectName(name)
        return widget

    def section(self, key, rows=(), links=(), note=None, name=None):
        """A titled box: (label, value) rows, link buttons, note."""
        box = QGroupBox(self.ui(key))
        if name:
            box.setObjectName(name)
        grid = QGridLayout(box)
        grid.setColumnStretch(1, 1)
        line = 0
        for left, right in rows:
            grid.addWidget(self.text(left), line, 0, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(self.text(right), line, 1)
            line += 1
        if links:
            grid.addWidget(self.link_grid(links), line, 0, 1, 2)
            line += 1
        if note:
            grid.addWidget(self.text(note), line, 0, 1, 2)
        self.detail_layout.addWidget(box)
        return box

    def link_grid(self, links):
        host = QWidget()
        grid = QGridLayout(host)
        grid.setContentsMargins(0, 0, 0, 0)
        for i, link in enumerate(links[:MAX_LINKS]):
            button = ActionButton(source_text(self.shell, link.label))
            button.setObjectName("curioLink")
            button.setProperty("catalogAddress", link.address)
            button.clicked.connect(lambda checked=False, a=link.address: self.shell.open_address(a))
            grid.addWidget(button, i // LINK_COLUMNS, i % LINK_COLUMNS)
        if len(links) > MAX_LINKS:
            grid.addWidget(self.text(self.ui("alpha.curio.more", count=len(links) - MAX_LINKS)), MAX_LINKS // LINK_COLUMNS, 0)
        return host

    def grid_table(self, headers, rows, name):
        table = QTableWidget(len(rows), len(headers))
        table.setObjectName(name)
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.setWordWrap(True)
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                table.setItem(r, c, item)
        header = table.horizontalHeader()      # measured again once the theme's font is applied
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setMaximumSectionSize(320)
        header.setStretchLastSection(True)
        table.resizeRowsToContents()
        height = sum(table.rowHeight(r) for r in range(len(rows))) + 60
        table.setFixedHeight(min(height, 460))
        return table

    def render(self):
        data = self.data
        self.clear()
        self.data = data
        title = self.text(data.name, "curioTitle")
        font = title.font()
        font.setPointSizeF(font.pointSizeF() * 1.4)
        font.setBold(True)
        title.setFont(font)
        self.detail_layout.addWidget(title)
        state = {"FALLBACK_SOURCE": "alpha.catalog.name_fallback", "FILE_TITLE": "alpha.catalog.name_file_title",
            "UI_STRING": "alpha.curio.name_ui_string", "MISSING": "alpha.catalog.name_missing"}.get(getattr(data, "name_status", ""))
        self.detail_layout.addWidget(self.text(" · ".join(x for x in (data.data_id, source_text(self.shell, data.source_label, data.ref.source_id), self.ui(state) if state else "") if x)))
        button = None if isinstance(data, m.CurioSkins) else document_button(self.shell, "curio", data.data_id, data.ref.source_id)
        if button is not None:
            self.detail_layout.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
        if isinstance(data, m.CurioSkins):
            self.render_skins(data)
        elif self.route == m.CODEX:
            self.render_codex(data)
        else:
            self.render_viewer(data)
        self.detail_layout.addStretch(1)

    def outcome_text(self, result):
        parts = []
        for o in result.outcomes:
            if result.kind == "Loot":
                text = self.ui("alpha.curio.draws", table=o.result, count=o.weight or "-")
            else:
                text = f"{o.result} · {self.ui('alpha.curio.weight')} {o.weight or '-'}"
                if o.share is not None and len(result.outcomes) > 1:
                    text += f" ({m.share_text(o.share)})"
            if o.status == "NOT_FOUND":
                text += " · " + self.ui("alpha.curio.not_found")
            parts.append(text)
        return "\n".join(parts)

    def render_viewer(self, d):
        if d.texts:
            self.section("alpha.curio.sec.text", tuple((self.ui(self.text_key(k)), v) for k, v in d.texts), name="curioTexts")
        self.section("alpha.curio.sec.basic", ((self.ui("alpha.curio.facet.alignment"), d.alignment or "-"),
            (self.ui("alpha.curio.facet.region"), ", ".join(d.regions) or "-"), (self.ui("alpha.curio.full"), d.full or "-"),
            (self.ui("alpha.curio.facet.tag"), ", ".join(d.tags) or "-")))
        box = self.section("alpha.curio.sec.results", note=self.ui("alpha.curio.note.chances"))
        rows = []
        for r in d.results:
            check = {"DIFFERS": self.ui("alpha.curio.differs", chance=r.chance)}.get(r.chance_status, "")
            rows.append((r.kind, r.weight or self.ui("alpha.curio.unset"), (m.share_text(r.share) or "-") + (" " + check if check else ""),
                self.outcome_text(r), r.text))
        box.layout().addWidget(self.grid_table([self.ui("alpha.curio.col." + c) for c in ("kind", "weight", "share", "outcomes", "text")],
            rows, "curioResults"), 0, 0, 1, 2)
        box = self.section("alpha.curio.sec.items", note=None if d.items else self.ui("alpha.curio.none_written"))
        if d.items:
            box.layout().addWidget(self.grid_table([self.ui("alpha.curio.col." + c) for c in ("item", "kind", "outcomes", "text")],
                [(f"{r.item_name} ({r.item})" if r.item_name else r.item, r.kind, self.outcome_text(r), r.text) for r in d.items],
                "curioItems"), 0, 0, 1, 2)
        self.section("alpha.curio.sec.places", tuple((self.ui("alpha.curio.prop"), p) for p, _ in d.props), d.dungeons,
            self.ui("alpha.curio.note.places" if d.dungeons else "alpha.curio.note.no_places"))
        if d.comparison is not None:
            self.section("alpha.curio.sec.compare", d.comparison, note=None if d.comparison else self.ui("alpha.catalog.note.same_as_base"),
                name="curioCompare")
        if d.other_sources:
            self.section("alpha.curio.sec.other_sources", links=d.other_sources, note=self.ui("alpha.curio.note.other_sources"))
        self.section("alpha.curio.sec.files", tuple(("", f) for f in d.files))

    @staticmethod
    def text_key(key):
        for part, name in (("content", "content"), ("item_slot", "item_slot"), ("investigate", "investigate"), ("nothing", "nothing")):
            if part in key:
                return "alpha.curio.text." + name
        return "alpha.curio.text.content"

    def render_codex(self, d):
        # Forced interaction: only quirks whose own curio_tag is one of this curio's tags.
        rows = tuple((q.link.label, self.ui("alpha.curio.tag_chance", tag=q.tag, chance=q.chance or "-") + f" · {source_text(self.shell, q.source_label)}")
            for q in d.quirks)
        self.section("alpha.curio.sec.quirks", rows, tuple(q.link for q in d.quirks),
            self.ui("alpha.curio.note.quirks" if rows else "alpha.curio.note.no_quirks"), "curioQuirks")
        found, rows = {}, []
        for r in (*d.results, *d.items):
            for o in r.outcomes:
                if r.kind != "Loot":
                    where = f"{r.item_name or r.item} → {r.kind}" if r.item else r.kind
                    state = {"SPECIAL": "alpha.curio.special", "NOT_FOUND": "alpha.curio.not_found"}.get(o.status)
                    rows.append((where, o.result + (f" · {self.ui(state)}" if state else "")))
                    if o.link:
                        found[o.link.address] = o.link
        self.section("alpha.curio.sec.given", tuple(rows), tuple(found.values()),
            None if rows else self.ui("alpha.curio.none_written"), "curioGiven")
        if d.effects:
            self.section("alpha.curio.sec.effects", tuple((f"{e.name} · {source_text(self.shell, e.source_label)}", " · ".join(f"{k} {v}" for k, v in e.fields))
                for e in d.effects), note=self.ui("alpha.curio.note.effects"), name="curioEffects")
        box = self.section("alpha.curio.sec.loot", note=self.ui("alpha.curio.note.loot" if d.loot else "alpha.curio.note.no_loot"), name="curioLoot")
        if d.loot:
            rows = [(t.table_id, t.difficulty or "-", t.dungeon or "-", f"{kind} {target}".strip(), chance, f"{source_text(self.shell, t.source_label)} · {t.path}")
                for t in d.loot for kind, target, chance in t.entries]
            box.layout().addWidget(self.grid_table([self.ui("alpha.curio.col." + c)
                for c in ("table", "difficulty", "dungeon", "entry", "weight", "source")], rows, "curioLootTable"), 0, 0, 1, 2)
            shared = {link.address: link for t in d.loot for link in t.shared_with}
            if shared:
                self.section("alpha.curio.sec.shared_loot", links=tuple(shared.values()), note=self.ui("alpha.curio.note.shared_loot"))

    def render_skins(self, d):
        if not d.images:
            self.section("alpha.curio.sec.art", note=self.ui("alpha.curio.note.no_art"), name="curioArt")
        for image in d.images:
            rows = [(self.ui("alpha.curio.prop"), image.prop), (self.ui("alpha.curio.sprite"), image.sprite or "-"),
                (self.ui("alpha.curio.art_state"), self.ui("alpha.curio.art." + image.status.casefold()))]
            if image.folder:
                rows += [(self.ui("alpha.curio.folder"), f"{source_text(self.shell, image.source_label)} · {image.folder}"),
                    (self.ui("alpha.curio.sec.files"), ", ".join(image.files))]
            rows += [(self.ui("alpha.curio.atlas_page"), name + ("" if found else " · " + self.ui("alpha.curio.not_found")))
                for name, found in image.pages]
            box = self.section("alpha.curio.sec.art", rows, name="curioArt")
            pixmap = preview(image.image, 760, 420)
            if pixmap is not None:
                picture = QLabel()
                picture.setObjectName("curioImage")
                picture.setPixmap(pixmap)
                box.layout().addWidget(picture, len(rows), 0, 1, 2)
            elif image.image is not None:
                box.layout().addWidget(self.text(self.ui("alpha.curio.no_preview", reason=image.image.reason)), len(rows), 0, 1, 2)
        self.detail_layout.addWidget(self.text(self.ui("alpha.curio.note.art")))
