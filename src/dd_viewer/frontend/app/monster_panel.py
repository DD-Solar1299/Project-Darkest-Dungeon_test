"""Monster screens: viewer, build, codex, skin and settings (one panel, five routes).

A shared list with filters on the left; the open route decides the page on the right. The
selected monster stays selected when the page changes. Reads go through the TaskBridge as
``monster.*`` queries. Links are buttons with an internal address opened by the shell, so
back/forward and shortcuts work as for menus. Only Settings can write, through the injected
template service, after the user presses Make.
"""
import re

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QFileDialog, QFrame, QGridLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QListWidget, QListWidgetItem, QRadioButton, QScrollArea, QSplitter, QTabWidget, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget)

from dd_viewer.frontend.app.br_compat_bar import report_content
from dd_viewer.frontend.app.document_link import document_button
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.app.source_text import source_text
from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import SOURCE_TYPES, ReadCommand, ReadOperation
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.monster import (CORE_STATS, MAX_TEXT, RESISTS, ROUTES, MashEntry,
    MonsterEdit, monster_address)

PARAMS = frozenset(("id", "source", "q", "species", "dungeon", "enemy_type", "boss", "group"))
MAX_LINKS = 60
SORTS = ("name", "hp", "spd", "def", "prot")     # name first; numbers from high to low
PAGE_READS = {"monster.viewer": "viewer", "monster.build": "build", "monster.codex": "codex",
              "monster.skin": "skin", "monster.settings": "settings"}


class MonsterPanel(QWidget):
    def __init__(self, shell, bridge, template=None):
        """``template`` makes mod files for Settings; without it Settings only shows the monster."""
        super().__init__()
        self.setObjectName("monsterPanel")
        self.shell, self.bridge, self.template = shell, bridge, template
        self.route = None
        self.rows = ()
        self.selected = None            # (data id, source id text or None)
        self.data = None                # projection shown on the page
        self.list_loaded = False
        self.compare_ids = ()
        self.queue = {}                 # kind -> (query, source types); newest request per kind
        self.task = None                # (operation id, kind)
        self.plan = None
        self.form = None
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        tabs = QHBoxLayout()
        self.page_buttons = {}
        for route in ROUTES:
            button = ActionButton()
            button.setObjectName("monsterPage_" + route.partition(".")[2])
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, r=route: self.shell.open_route(r))
            self.page_buttons[route] = button
            tabs.addWidget(button)
        tabs.addStretch(1)
        root.addLayout(tabs)
        search = QHBoxLayout()
        self.query = TextField()
        self.query.setObjectName("monsterQuery")
        self.query.setMaxLength(MAX_TEXT)
        self.query.returnPressed.connect(self.load_list)
        self.find_button = ActionButton(role="primary")
        self.find_button.setObjectName("monsterFind")
        self.find_button.clicked.connect(self.load_list)
        self.reload_button = ActionButton()
        self.reload_button.clicked.connect(self.reload)
        search.addWidget(self.query, 1)
        search.addWidget(self.find_button)
        search.addWidget(self.reload_button)
        root.addLayout(search)
        filters = QHBoxLayout()
        self.filters = {}
        for key in ("species", "enemy_type", "dungeon", "boss"):
            box = SelectField()
            box.setObjectName("monsterFilter_" + key)
            box.activated.connect(self.load_list)
            self.filters[key] = box
            filters.addWidget(box, 1)
        self.sort = SelectField()
        self.sort.setObjectName("monsterSort")
        for key in SORTS:
            self.sort.addItem("", key)
        self.sort.activated.connect(self._sorted)
        filters.addWidget(self.sort, 1)
        root.addLayout(filters)
        self.status = plain_label()
        self.status.setObjectName("monsterStatus")
        root.addWidget(self.status)
        split = QSplitter(Qt.Orientation.Horizontal)
        self.list = QListWidget()
        self.list.setObjectName("monsterList")
        self.list.setMinimumWidth(240)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.list.currentRowChanged.connect(self._picked)
        split.addWidget(self.list)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        split.addWidget(self.scroll)
        split.setStretchFactor(1, 3)
        split.setSizes([340, 920])
        split.setMinimumHeight(620)
        root.addWidget(split, 1)
        if bridge is not None:
            bridge.completed.connect(self._completed)
        self._facets(None)
        self.translate()
        self._render()
        self.hide()

    # -- texts -----------------------------------------------------------
    def say(self, key, **values):
        found = self.shell.ui(key)
        return found.format(**values) if values else found

    def translate(self):
        self.query.setPlaceholderText(self.say("alpha.monster.search"))
        self.query.setAccessibleName(self.say("alpha.monster.search"))
        for button, key in ((self.find_button, "find"), (self.reload_button, "reload")):
            button.setText(self.say("alpha.monster." + key))
            button.setAccessibleName(button.text())
        for route, button in self.page_buttons.items():
            button.setText(self.say("alpha.monster.page." + route.partition(".")[2]))
            button.setAccessibleName(button.text())
        for key, first in (("species", "all_species"), ("enemy_type", "all_types"), ("dungeon", "all_dungeons")):
            self.filters[key].setItemText(0, self.say("alpha.monster." + first))
        for i, key in enumerate(("any_boss", "only_boss", "no_boss")):
            self.filters["boss"].setItemText(i, self.say("alpha.monster." + key))
        for i, key in enumerate(SORTS):
            self.sort.setItemText(i, self.say("alpha.monster.sort_name") if key == "name"
                else self.say("alpha.monster.sort_high", stat=self._stat_name(key)))
        self._render()                  # the settings form keeps what the user typed

    def _facets(self, facets):
        for key, values in (("species", facets.species if facets else ()), ("enemy_type", facets.enemy_types if facets else ()),
                            ("dungeon", facets.dungeons if facets else ())):
            box, current = self.filters[key], self.filters[key].currentData()
            first = box.itemText(0)
            box.clear()
            box.addItem(first, None)
            for value in values:
                box.addItem(value, value)
            box.setCurrentIndex(max(0, box.findData(current)))
        if not self.filters["boss"].count():
            for value in (None, "yes", "no"):
                self.filters["boss"].addItem("", value)

    # -- routes ----------------------------------------------------------
    def sources_changed(self):
        self.list_loaded = False

    def show_route(self, route):
        self.setVisible(route in ROUTES)
        if route not in ROUTES:
            return
        for key, button in self.page_buttons.items():
            button.setChecked(key == route)
            button.setProperty("intentSelected", key == route)
            button.style().unpolish(button)
            button.style().polish(button)
        changed, self.route = route != self.route, route
        if not self.list_loaded and "list" not in self.queue and (self.task is None or self.task[1] != "list"):
            self.load_list()
        if changed:
            self._reset()
            self.load_page()

    def _reset(self):
        """Forget the shown page and any answer still on its way for it."""
        self.data = self.form = self.plan = None
        self.queue.pop("page", None)
        self.queue.pop("image", None)
        if self.task is not None and self.task[1] != "list":
            self.task = (self.task[0], "stale")
        self._render()

    def open_params(self, route, params):
        """?id=[&source=] selects one monster; ?q=, ?species=, ?dungeon=, … filter the list."""
        params = dict(params)
        if route not in ROUTES or not set(params) <= PARAMS:
            return False
        self.show_route(route)
        if params.get("id"):
            self.select(params["id"], params.get("source"))
        wanted = {k: params[k] for k in ("species", "enemy_type", "dungeon", "boss") if params.get(k)}
        if wanted or params.get("q"):
            self.query.setText(params.get("q", "")[:MAX_TEXT])
            for key, box in self.filters.items():
                if key in wanted and box.findData(wanted[key]) < 0:
                    box.addItem(wanted[key], wanted[key])
                box.setCurrentIndex(max(0, box.findData(wanted.get(key))))
            self.load_list()
        if route == "monster.codex" and params.get("group"):
            self.codex_group = params["group"]
            self.load_page()
        return True

    codex_group = "species"

    # -- requests --------------------------------------------------------
    def _query(self, name, text=None, **filters):
        settings = self.shell.applied_settings
        language = settings.game_language if settings is not None else self.shell.language
        return Query("monster." + name, language, text=text, filters={k: v for k, v in filters.items() if v})

    def _types(self):
        panel = getattr(self.shell, "read_panel", None)
        return (tuple(panel.selected_types) if panel is not None else ()) or tuple(SOURCE_TYPES)

    def _request(self, kind, query, types=None):
        if self.bridge is None:
            self.status.setText(self.say("alpha.monster.no_data"))
            return
        self.queue[kind] = (query, types or self._types())
        self._pump()

    def _pump(self):
        if not self.queue or self.task is not None:
            return
        if not self.bridge.accepting:
            self.status.setText(self.say("alpha.monster.waiting"))
            return                      # any completed task calls _pump again
        kind = next(k for k in ("page", "list", "image") if k in self.queue)
        query, types = self.queue.pop(kind)
        try:
            task = self.bridge.submit(ReadCommand(ReadOperation.MODULE_READ, query=query, source_types=types))
        except ValueError:
            self.status.setText(self.say("alpha.monster.failed"))
            return
        self.task = (task.operation_id, kind)
        self.status.setText(self.say("alpha.monster.loading"))

    def _completed(self, event, result):
        if self.task is not None and event.task.operation_id == self.task[0]:
            kind, self.task = self.task[1], None
            if kind != "stale" and kind not in self.queue:       # a newer request of the same kind wins
                self._accept(kind, result)
        if self.queue:
            QTimer.singleShot(0, self._pump)

    def _accept(self, kind, result):
        if result.status is not ResultStatus.OK or result.data is None:
            key = result.errors[0].message_key if result.errors else "alpha.monster.failed"
            if kind == "page" and self.form is not None:      # art could not be read: give the form back
                kept = self._typed()
                kept["on"]["borrow"] = False
                self.form = kept
                self._render()
            self.status.setText(self.say(key))
            return
        self.status.setText(self._count())
        if kind == "list":
            self._show_list(result.data)
        elif kind == "image":
            self._show_image(result.data)
        else:
            self.data = result.data
            self._render()

    def _count(self):
        return self.say("alpha.monster.count", shown=len(self.rows), total=self.total) if self.rows else ""

    total = 0

    def reload(self):
        self.load_list()
        self.load_page()

    def load_list(self, *_):
        self._request("list", self._query("list", self.query.text().strip() or None, **self._filter_values()))
        if self.route == "monster.codex":
            self.load_page()

    def _filter_values(self):
        return {k: box.currentData() for k, box in self.filters.items()}

    def load_page(self):
        name = PAGE_READS.get(self.route)
        if name == "codex":
            self._request("page", self._query("codex", self.query.text().strip() or None, group=self.codex_group, **self._filter_values()))
        elif name is None or self.selected is None:
            self._render()
        else:
            extra = {"compare": self.compare_ids} if name == "build" else {}
            # Settings needs every registered source: used ids and folders that must stay untouched.
            self._request("page", self._query(name, id=self.selected[0], source=self.selected[1], **extra),
                tuple(SOURCE_TYPES) if name == "settings" else None)

    # -- list ------------------------------------------------------------
    def _show_list(self, data):
        self.list_loaded, self.rows, self.total = True, self._in_order(data.rows), data.total
        self._facets(data.facets)
        self._fill_list()
        self.status.setText(self._count() or self.say("alpha.monster.empty"))
        if self.selected is None and self.rows and self.route not in (None, "monster.codex"):
            row = self.rows[0]          # never open on an empty page
            self.select(row.data_id, str(row.ref.source_id))

    def _in_order(self, rows):
        key = self.sort.currentData()
        rows = sorted(rows, key=lambda r: (r.name.casefold(), r.data_id, r.source_label, str(r.ref.source_id), r.mode))
        if key != "name":
            rows.sort(key=lambda r: _number(dict(r.stats).get(key)), reverse=True)
        return tuple(rows)

    def _sorted(self, *_):
        self.rows = self._in_order(self.rows)
        self._fill_list()

    def _fill_list(self):
        self.list.blockSignals(True)
        self.list.clear()
        for row in self.rows:
            stats = dict(row.stats)
            facts = [self.say("alpha.monster.boss") if row.boss else "",
                     *(f"{self._stat_name(k)} {stats[k]}" for k in ("hp", "spd") if k in stats),
                     ", ".join(row.enemy_types), row.mode]
            item = QListWidgetItem(row.name + "\n" + " · ".join(p for p in facts if p))
            item.setToolTip("\n".join((item.text(), row.data_id, source_text(self.shell, row.source_label, row.ref.source_id))))
            self.list.addItem(item)
        self.list.blockSignals(False)
        self._mark()

    def _mark(self):
        for i, row in enumerate(self.rows):
            if self.selected and row.data_id == self.selected[0] and self.selected[1] in (None, str(row.ref.source_id)):
                self.list.blockSignals(True)
                self.list.setCurrentRow(i)
                self.list.blockSignals(False)
                return

    def _picked(self, index):
        if 0 <= index < len(self.rows):
            row = self.rows[index]
            if self.route == "monster.codex":     # the codex has no single record; open the viewer
                self.shell.open_address(monster_address("monster.viewer", row.data_id, row.ref.source_id))
            else:
                self.select(row.data_id, str(row.ref.source_id))

    def select(self, data_id, source=None):
        self.selected = (data_id, source)
        self.compare_ids = ()
        self._reset()
        self._mark()
        if self.route != "monster.codex":
            self.load_page()

    # -- page building ---------------------------------------------------
    def _render(self):
        if not hasattr(self, "scroll"):
            return
        host = QWidget()
        self.body = QVBoxLayout(host)
        self.image_label = None
        if self.data is None:
            hint = plain_label()
            hint.setText(self.say("alpha.monster.pick_one") if self.selected is None and self.route != "monster.codex" else "")
            self.body.addWidget(hint)
        else:
            {"monster.viewer": self._viewer, "monster.build": self._build, "monster.codex": self._codex,
             "monster.skin": self._skin, "monster.settings": self._settings}[self.route](self.data)
        self.body.addStretch(1)
        self.scroll.setWidget(host)

    def _heading(self, row):
        title = plain_label()
        title.setObjectName("catalogTitle")
        title.setText(row.name)
        self.body.addWidget(title)
        name = {"FALLBACK_SOURCE": "name_fallback", "MISSING": "name_missing"}.get(row.name_status)
        parts = [row.data_id, self.say("alpha.monster.boss." + row.boss) if row.boss else "",
                 self.say("alpha.monster.mode", mode=row.mode) if row.mode else "", source_text(self.shell, row.source_label, row.ref.source_id),
                 self.say("alpha.monster." + name) if name else ""]
        self._note(" · ".join(p for p in parts if p))
        button = document_button(self.shell, "monster", row.data_id, row.ref.source_id) if self.route == "monster.viewer" else None
        if button is not None:
            self.body.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)

    def _note(self, text, layout=None):
        note = plain_label()
        note.setText(text)
        (layout or self.body).addWidget(note)
        return note

    def _box(self, title):
        box = QGroupBox(title)
        layout = QVBoxLayout(box)
        self.body.addWidget(box)
        return layout

    @staticmethod
    def _pairs(layout, rows):
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        for i, (name, value) in enumerate(rows):
            for column, words in enumerate((name, value)):
                cell = QLabel(words)
                cell.setTextFormat(Qt.TextFormat.PlainText)
                cell.setWordWrap(column == 1)
                cell.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                grid.addWidget(cell, i, column, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(grid)

    @staticmethod
    def _table(layout, headers, rows, name, height=None):
        table = QTableWidget(len(rows), len(headers))
        table.setObjectName(name)
        table.setHorizontalHeaderLabels(list(headers))
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.verticalHeader().hide()
        table.setWordWrap(True)
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                table.setItem(r, c, item)
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setMaximumSectionSize(420)
        header.setStretchLastSection(True)
        table.resizeRowsToContents()
        wanted = table.horizontalHeader().sizeHint().height() + sum(table.rowHeight(i) for i in range(len(rows))) + 24
        table.setFixedHeight(min(wanted, height or 420))
        layout.addWidget(table)
        return table

    def _links(self, layout, links):
        grid = QGridLayout()
        for i, link in enumerate(links[:MAX_LINKS]):
            button = ActionButton(source_text(self.shell, link.label))
            button.setObjectName("monsterLink")
            button.setProperty("monsterAddress", link.address)
            button.clicked.connect(lambda checked=False, a=link.address: self.shell.open_address(a))
            grid.addWidget(button, i // 3, i % 3)
        layout.addLayout(grid)

    def _stat_name(self, key):
        name = "alpha.monster.stat." + key
        found = self.shell.ui(name)
        return key if found == name else found

    # -- viewer ----------------------------------------------------------
    def _ranks(self, ranks):
        if not ranks.readable:
            return ranks.text
        marks = [self.say("alpha.monster." + k) for k, on in (("own_side", ranks.own_side), ("all_ranks", ranks.all_ranks)) if on]
        return " ".join((*map(str, ranks.ranks), *marks))

    def _tiles(self, layout, values, columns):
        """Name above value, side by side, so the main numbers are read at one glance."""
        grid = QGridLayout()
        for i, (name, value) in enumerate(values):
            cell = QVBoxLayout()
            cell.setSpacing(0)
            title, number = plain_label(wrap=False), plain_label(wrap=False)
            title.setText(name)
            title.setProperty("tone", "muted")
            number.setText(value)
            font = number.font()
            font.setBold(True)
            font.setPointSizeF(font.pointSizeF() * 1.25)
            number.setFont(font)
            cell.addWidget(title)
            cell.addWidget(number)
            grid.addLayout(cell, i // columns, i % columns)
            grid.setColumnStretch(i % columns, 1)
        layout.addLayout(grid)

    def _tab(self, tabs, key):
        """New tab; the page helpers write to ``self.body``, so it points at the tab until the next one."""
        page = QWidget()
        self.body = QVBoxLayout(page)
        tabs.addTab(page, self.say("alpha.monster.tab." + key))

    def _viewer(self, data):
        row, main, stats = data.row, self.body, dict(data.row.stats)
        summary = QHBoxLayout()
        summary.setSpacing(16)
        self.image_label = QLabel()
        self.image_label.setObjectName("monsterImage")
        self.image_label.setWordWrap(True)
        self.image_label.setMaximumWidth(260)
        summary.addWidget(self.image_label, 0, Qt.AlignmentFlag.AlignTop)
        if data.image is not None:
            self.image_label.setToolTip(self.say("alpha.monster.image_note"))
            self._request("image", self._query("image", id=row.data_id, source=str(row.ref.source_id), path=data.image.file.path))
        else:
            self.image_label.setText(self.say("alpha.monster.no_picture"))
        side = QVBoxLayout()
        side.setSpacing(10)
        summary.addLayout(side, 1)
        main.addLayout(summary)
        self.body = side
        self._heading(row)
        basic = [("alpha.monster.species", row.species), ("alpha.monster.types", ", ".join(row.enemy_types)), ("alpha.monster.size", row.size)]
        self._note(" · ".join(f"{self.say(k)} {v}" for k, v in basic if v))
        self._tiles(side, [(self._stat_name(k), stats[k]) for k in CORE_STATS if k in stats], 4)
        self._tiles(side, [(self.say("alpha.monster.resist", name=self._stat_name(k)), stats[k]) for k in RESISTS if k in stats], 5)
        side.addStretch(1)
        tabs = QTabWidget()
        tabs.setObjectName("monsterTabs")
        main.addWidget(tabs)
        self._tab(tabs, "skills")
        if data.skills:
            rows = [(s.name or s.data_id, " · ".join(f"{self._stat_name(k)} {v}" for k, v in s.values if k not in ("launch", "target")), self._ranks(s.launch),
                self._ranks(s.target), ", ".join(e.data_id if e.found else self.say("alpha.monster.effect_missing", id=e.data_id)
                    for e in s.effects)) for s in data.skills]
            table = self._table(self.body, [self.say("alpha.monster." + k) for k in ("skill", "facts", "launch", "target", "effects")], rows, "monsterSkills")
            for i, skill in enumerate(data.skills):
                table.item(i, 0).setToolTip("\n".join((skill.data_id, *(f"{k} {v}" for k, v in skill.art))))
                table.item(i, 4).setToolTip("\n\n".join(e.data_id + "\n" + "\n".join(f"{k} {v}" for k, v in e.facts) for e in skill.effects))
            self._note(self.say("alpha.monster.skill_note"))
        else:
            self._note(self.say("alpha.monster.no_skills"))
        self.body.addStretch(1)
        related = [(k, links) for k, links in (("links", data.links), ("siblings", data.siblings), ("appears", data.dungeon_links),
                                               ("other_sources", data.other_sources)) if links]
        if related:
            self._tab(tabs, "related")
            for key, links in related:
                self._links(self._box(self.say("alpha.monster." + key)), links)
            self.body.addStretch(1)
        extra = [(self._stat_name(k), v) for k, v in stats.items() if k not in RESISTS and k not in CORE_STATS]
        if data.traits or data.brain or extra:
            self._tab(tabs, "behaviour")
            if data.brain:
                box = self._box(self.say("alpha.monster.ai", brain=data.brain))
                if data.ai:
                    self._table(box, [self.say("alpha.monster.value"), self.say("alpha.monster.detail")], data.ai, "monsterAi", 260)
                    self._note(self.say("alpha.monster.ai_note"), box)
                else:
                    self._note(self.say("alpha.monster.ai_unread" if data.ai_status == "NOT_READ" else "alpha.monster.ai_missing",
                        brain=data.brain), box)
            if data.traits or extra:
                self._pairs(self._box(self.say("alpha.monster.traits")), [*extra, *data.traits])
            self.body.addStretch(1)
        self._tab(tabs, "files")
        names = " / ".join(dict.fromkeys(t for _, t in data.names))
        if names:
            self._pairs(self.body, [(self.say("alpha.monster.names"), names)])
        self._note("\n".join(data.files))
        raw = ReadOnlyText()
        raw.setPlainText("\n".join(data.raw))
        raw.setMinimumHeight(220)
        self.body.addWidget(raw)
        self.body = main

    def _show_image(self, image):
        if self.image_label is None:
            return
        pixmap = preview(image, 240, 240) if self.route == "monster.viewer" else preview(image, 480, 260)
        if pixmap is None:
            self.image_label.setText(self.say("alpha.monster.failed"))
        else:
            self.image_label.setPixmap(pixmap)

    # -- build -----------------------------------------------------------
    def _build(self, data):
        self._heading(data.row)
        box = self._box(self.say("alpha.monster.compare"))
        line = QHBoxLayout()
        self.compare_field = TextField()
        self.compare_field.setObjectName("monsterCompare")
        self.compare_field.setPlaceholderText(self.say("alpha.monster.compare_add"))
        self.compare_field.setText(", ".join(self.compare_ids))
        self.compare_field.returnPressed.connect(self.run_compare)
        button = ActionButton(self.say("alpha.monster.compare_run"))
        button.setObjectName("monsterCompareRun")
        button.clicked.connect(self.run_compare)
        line.addWidget(self.compare_field, 1)
        line.addWidget(button)
        box.addLayout(line)
        rows = [(self._stat_name(k), *values) for k, values in data.stats] + [(k, *values) for k, values in data.skills]
        table = self._table(box, [self.say("alpha.monster.value"), *(c.data_id for c in data.columns)], rows, "monsterCompareTable", 460)
        if len(data.columns) <= 4:              # equal columns read better than one squeezed at the edge
            header = table.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        for r, (_, *values) in enumerate(rows):
            if len(set(values)) > 1:            # rows that differ stand out
                font = table.item(r, 0).font()
                font.setBold(True)
                table.item(r, 0).setFont(font)
        positions = self._box(self.say("alpha.monster.positions"))
        self._table(positions, ["", *(self.say("alpha.monster.rank", n=n) for n in (1, 2, 3, 4))],
            [(self.say("alpha.monster.usable"), *map(str, data.launch_counts)), (self.say("alpha.monster.reaches"), *map(str, data.target_counts))],
            "monsterRanks")
        box = self._box(self.say("alpha.monster.encounters", count=len(data.encounters)))
        if data.encounters:
            self._table(box, [self.say("alpha.monster." + k) for k in ("dungeon", "file", "slot", "weight", "share", "group", "source")],
                [(e.dungeon, e.file, e.slot + (" · " + self.say("alpha.monster.conditional") if e.conditional else ""), e.chance, e.share or "-",
                  " + ".join(e.monsters), source_text(self.shell, e.source_label)) for e in data.encounters], "monsterEncounters", 360)
            self._note(self.say("alpha.monster.encounter_note"), box)
        else:
            self._note(self.say("alpha.monster.no_encounter"), box)
        if data.companions:
            self._note(", ".join(f"{name} ×{count}" for name, count in data.companions[:40]), self._box(self.say("alpha.monster.companions")))

    def run_compare(self):
        self.compare_ids = tuple(dict.fromkeys(x.strip() for x in self.compare_field.text().split(",") if x.strip()))
        self.load_page()

    # -- codex -----------------------------------------------------------
    def _codex(self, data):
        line = QHBoxLayout()
        line.addWidget(plain_label(self.say("alpha.monster.group_by"), wrap=False))
        self.group_box = SelectField()
        self.group_box.setObjectName("monsterGroupBy")
        for key in ("species", "dungeon", "enemy_type"):
            self.group_box.addItem(self.say("alpha.monster.by." + key), key)
        self.group_box.setCurrentIndex(self.group_box.findData(data.group_by))
        self.group_box.activated.connect(self._regroup)
        line.addWidget(self.group_box)
        line.addStretch(1)
        self.body.addLayout(line)
        self._note(self.say("alpha.monster.codex_summary", groups=len(data.groups), total=data.total, ungrouped=data.ungrouped))
        self.group_list = QListWidget()
        self.group_list.setObjectName("monsterGroups")
        self.group_list.setMinimumHeight(180)
        for group in data.groups:
            bosses = sum(bool(r.boss) for r in group.rows)
            self.group_list.addItem(f"{group.key} · {len(group.rows)}" + (f" · {self.say('alpha.monster.boss')} {bosses}" if bosses else ""))
        self.body.addWidget(self.group_list)
        holder = QWidget()
        self.group_body = QVBoxLayout(holder)
        self.body.addWidget(holder)
        self.group_list.currentRowChanged.connect(self._show_group)
        if data.groups:
            self.group_list.setCurrentRow(0)

    def _regroup(self, *_):
        self.codex_group = self.group_box.currentData()
        self.load_page()

    def _show_group(self, index):
        while self.group_body.count():
            self.group_body.takeAt(0).widget().deleteLater()
        if not 0 <= index < len(self.data.groups):
            return
        rows = self.data.groups[index].rows
        table = self._table(self.group_body, [self.say("alpha.monster." + k) for k in ("names", "types", "size", "stat.hp", "stat.spd", "appears", "source")],
            [(r.name if r.name == r.data_id else f"{r.name} ({r.data_id})", ", ".join(r.enemy_types), r.size, dict(r.stats).get("hp", ""),
              dict(r.stats).get("spd", ""), ", ".join(r.dungeons), source_text(self.shell, r.source_label, r.ref.source_id)) for r in rows], "monsterGroupTable")
        table.cellClicked.connect(lambda r, _c: self.shell.open_address(
            monster_address("monster.viewer", rows[r].data_id, rows[r].ref.source_id)))

    # -- skin ------------------------------------------------------------
    def _skin(self, data):
        self._heading(data.row)
        if not data.files:
            self._note(self.say("alpha.monster.no_picture"))
            return
        self._note(self.say("alpha.monster.skin_note"))
        table = self._table(self.body, [self.say("alpha.monster." + k) for k in ("kind", "slot", "detail", "file", "replaces")],
            [(f.kind, self.say("alpha.monster.place." + f.place), f.detail, f.file.path, ", ".join(f.replaces)) for f in data.files],
            "monsterSkinFiles", 320)
        self.image_label = QLabel()
        self.image_label.setObjectName("monsterImage")
        self.body.addWidget(self.image_label)
        table.currentCellChanged.connect(lambda r, *_: self._skin_picked(r))
        first = next((i for i, f in enumerate(data.files) if f.kind == "PNG"), None)
        if first is not None:
            table.setCurrentCell(first, 0)

    def _skin_picked(self, index):
        if 0 <= index < len(self.data.files) and self.data.files[index].kind == "PNG":
            row = self.data.row
            self._request("image", self._query("image", id=row.data_id, source=str(row.ref.source_id), path=self.data.files[index].file.path))

    # -- settings --------------------------------------------------------
    def _settings(self, source):
        self._heading(source.row)
        self._note(self.say("alpha.monster.set.intro"))
        if self.template is None:
            return
        kept = self._typed()
        self.form = form = {}
        line = QHBoxLayout()
        form["mode"] = QButtonGroup(self.body.parentWidget())
        for key in ("edit", "new"):
            form[key] = QRadioButton(self.say("alpha.monster.set." + key))
            form[key].setObjectName("monsterMode_" + key)
            form["mode"].addButton(form[key])
            line.addWidget(form[key])
        line.addStretch(1)
        self.body.addLayout(line)
        box = self._box(self.say("alpha.monster.set.values"))
        self._note(self.say("alpha.monster.set.effect_hint"), box)
        form["values"] = self.template.editable(source.info_text)
        shown = [(skill or line, self._stat_name(field), value.replace("\n", ", "), value.replace("\n", ", "))
                 for line, skill, field, value in form["values"]]
        table = form["table"] = self._table(box, [self.say("alpha.monster.skill"), self.say("alpha.monster.value"),
            self.say("alpha.monster.set.old"), self.say("alpha.monster.set.newvalue")], shown, "monsterEditTable", 320)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        table.setEditTriggers(QAbstractItemView.EditTrigger.AllEditTriggers)
        for r in range(table.rowCount()):
            for c in range(3):
                table.item(r, c).setFlags(Qt.ItemFlag.ItemIsEnabled)
        table.itemChanged.connect(self._stale_plan)
        form["new_box"] = QGroupBox(self.say("alpha.monster.set.identity"))
        grid = QGridLayout(form["new_box"])
        for i, (key, title) in enumerate((("id", "set.id"), ("name", "set.name"))):
            grid.addWidget(plain_label(self.say("alpha.monster." + title), wrap=False), i, 0)
            form[key] = TextField()
            form[key].setObjectName("monsterNew_" + key)
            grid.addWidget(form[key], i, 1, 1, 3)
        form["id"].setPlaceholderText("my_ghoul")
        form["borrow"] = ChoiceField(self.say("alpha.monster.set.borrow"))
        form["borrow"].setObjectName("monsterBorrow")
        grid.addWidget(form["borrow"], 2, 0, 1, 4)
        form["mash"] = ChoiceField(self.say("alpha.monster.set.mash"))
        form["mash"].setObjectName("monsterMash")
        grid.addWidget(form["mash"], 3, 0, 1, 4)
        form["mash"].setEnabled(bool(source.dungeons))
        form["dungeon"], form["slot"] = SelectField(), SelectField()
        for value in source.dungeons:
            form["dungeon"].addItem(value, value)
        for value in ("hall", "room", "stall", "boss"):
            form["slot"].addItem(value, value)
        for key, value in (("level", "1"), ("chance", "1"), ("with", "")):
            form[key] = TextField()
            form[key].setText(value)
        for i, (key, title) in enumerate((("dungeon", "dungeon"), ("level", "set.level"), ("slot", "slot"), ("chance", "weight"), ("with", "set.with"))):
            form[key].setObjectName("monsterMash_" + key)
            grid.addWidget(plain_label(self.say("alpha.monster." + title), wrap=False), 4 + i // 2, 2 * (i % 2))
            grid.addWidget(form[key], 4 + i // 2, 2 * (i % 2) + 1)
        self.body.addWidget(form["new_box"])
        form["preview"] = ActionButton(self.say("alpha.monster.set.preview"))
        form["preview"].setObjectName("monsterPreview")
        form["preview"].clicked.connect(self.run_preview)
        self.body.addWidget(form["preview"], 0, Qt.AlignmentFlag.AlignLeft)
        form["report"] = ReadOnlyText()
        form["report"].setObjectName("monsterReport")
        form["report"].setMinimumHeight(180)
        self.body.addWidget(form["report"])
        out = self._box(self.say("alpha.monster.set.output"))
        line = QHBoxLayout()
        form["folder"] = TextField()
        form["folder"].setObjectName("monsterFolder")
        choose = ActionButton(self.say("alpha.monster.set.choose"))
        choose.clicked.connect(self._choose_folder)
        form["make"] = ActionButton(self.say("alpha.monster.set.make"), role="primary")
        form["make"].setObjectName("monsterMake")
        form["make"].clicked.connect(self.make)
        line.addWidget(form["folder"], 1)
        line.addWidget(choose)
        line.addWidget(form["make"])
        out.addLayout(line)
        form["result"] = self._note("", out)
        form["result"].setObjectName("monsterResult")
        form["edit"].setChecked(True)
        if kept:
            self._restore(kept)
        for key in ("id", "name", "level", "chance", "with"):
            form[key].textChanged.connect(self._stale_plan)
        for key in ("dungeon", "slot"):
            form[key].currentIndexChanged.connect(self._stale_plan)
        form["mash"].toggled.connect(self._stale_plan)
        form["borrow"].toggled.connect(self._borrow)
        form["new"].toggled.connect(self._stale_plan)
        self._stale_plan()

    def _typed(self):
        """What the user entered so far, as plain values that outlive the widgets."""
        form = self.form
        if form is None or "typed" in form:
            return form
        return {"typed": [form["table"].item(r, 3).text() for r in range(form["table"].rowCount())],
                "text": {**{k: form[k].text() for k in ("id", "name", "level", "chance", "with", "folder")},
                         **{k: form[k].currentData() for k in ("dungeon", "slot")}},
                "on": {k: form[k].isChecked() for k in ("new", "mash", "borrow")}}

    def _restore(self, kept):
        form = self.form
        for r in range(min(form["table"].rowCount(), len(kept["typed"]))):
            form["table"].item(r, 3).setText(kept["typed"][r])
        for key in ("id", "name", "level", "chance", "with", "folder"):
            form[key].setText(kept["text"][key])
        for key in ("dungeon", "slot"):
            form[key].setCurrentIndex(max(0, form[key].findData(kept["text"][key])))
        for key in ("new", "mash", "borrow"):
            form[key].setChecked(kept["on"][key])

    def _borrow(self, *_):
        """Art bytes are read only when asked for."""
        form, source = self.form, self.data
        self._stale_plan()
        if form["borrow"].isChecked() and not source.resources and not source.resource_note:
            self.form = self._typed()
            self.scroll.widget().setEnabled(False)
            self._request("page", self._query("settings", id=source.row.data_id, source=str(source.row.ref.source_id), borrow=True),
                tuple(SOURCE_TYPES))

    def _stale_plan(self, *_):
        self.plan = None
        form = self.form
        new = form["new"].isChecked()
        form["new_box"].setVisible(new)
        for key in ("dungeon", "level", "slot", "chance", "with"):
            form[key].setEnabled(form["mash"].isChecked())
        form["make"].setEnabled(False)
        form["report"].clear()
        form["result"].clear()

    def edits(self):
        out = []
        for r, (line, skill, field, value) in enumerate(self.form["values"]):
            typed = self.form["table"].item(r, 3).text().strip()
            if field == "effect":
                typed = "\n".join(x.strip() for x in typed.split(",") if x.strip())
            if typed != value.strip():
                out.append(MonsterEdit(line, field, typed, skill))
        return tuple(out)

    def run_preview(self):
        form, mash = self.form, None
        new = form["new"].isChecked()
        if new and form["mash"].isChecked():
            mates = tuple(x.strip() for x in form["with"].text().split(",") if x.strip())
            mash = MashEntry(form["dungeon"].currentData() or "", form["level"].text().strip(), form["slot"].currentData(),
                form["chance"].text().strip(), ("", *mates))
        source = self.data
        self.plan = plan = self.template.plan(source, kind="new" if new else "edit", edits=self.edits(),
            new_id=form["id"].text().strip(), name=form["name"].text(), mash=mash, borrow=form["borrow"].isChecked())
        lines = [f"[{self.say('alpha.monster.level.' + f.level)}] {self.shell.said(f.message)}"
                 for level in ("error", "warning", "info") for f in plan.findings if f.level == level]
        lines += [self.say("alpha.monster.set.changed", where=w, old=self.shell.said(a), new=self.shell.said(b)) for w, a, b in plan.changes]
        lines += [self.say("alpha.monster.set.file" if f.content is not None else "alpha.monster.set.supply", path=f.path) for f in plan.files]
        lines += [self.say("alpha.monster.set.file", path=b[1]) for b in plan.borrowed]
        form["report"].setPlainText("\n".join(lines))
        form["make"].setEnabled(plan.ok)
        report_content(self.shell, plan.files)
        form["result"].setText(self.say("alpha.monster.set.ready" if plan.ok else "alpha.monster.set.blocked"))

    def _choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, self.say("alpha.monster.set.choose"))
        if folder:
            self.form["folder"].setText(folder)

    def make(self):
        if self.plan is None or not self.plan.ok:
            return
        try:
            done = self.template.write(self.data, self.plan, self.form["folder"].text().strip())
        except OSError as error:
            self.form["result"].setText(self.say("alpha.monster.set.io", error=error.strerror or str(error)))
            return
        if done.get("refused"):
            key = "alpha.monster.refused." + done["refused"]
            known = self.shell.ui(key) != key
            self.form["result"].setText(self.say(key if known else "alpha.monster.refused.other"))
            return
        result = done["result"]
        self.form["result"].setText(self.say("alpha.monster.set.done", count=len(result["written"]) + len(result["borrowed_art"]),
            folder=result["destination"]))


def _number(text):
    """Number at the start of a value as written ("12.5%"); values without one sort last."""
    found = re.match(r"-?\d+(?:\.\d+)?", text or "")
    return float(found.group()) if found else float("-inf")
