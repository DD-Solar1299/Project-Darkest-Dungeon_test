"""Codex Settings (dd1://codex.settings): make a mod with new or changed codex records.

Four steps on one page: pick a starting record, change its values, collect records, make the mod.
Reads go through the TaskBridge (MODULE_READ, scope codex.*). Planning and writing belong to the
service given by the module setup; files are written only when the user presses Make.
"""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QListWidget,
    QPlainTextEdit, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
from dd_viewer.frontend.components.primitives import ActionButton, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation, SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.codex_draft import DRAFT_BY_ID, DRAFT_TYPES, SETTINGS_ROUTE, Draft, DraftBase, DraftChoices

LANGUAGES = ("koreana", "english")
NAME_FIELDS = tuple((part, language) for language in LANGUAGES for part in ("name", "desc"))


class CodexSettingsPanel(QWidget):
    def __init__(self, shell, bridge, template):
        super().__init__()
        self.setObjectName("codexSettingsPanel")
        self.shell, self.bridge, self.template = shell, bridge, template
        self.choices = None             # DraftChoices of the chosen type
        self.base = None                # Draft being edited: its original ID and text
        self.text = ""                  # current text of the draft being edited
        self.start_names = ()           # names as loaded; only changed ones go into the mod
        self.basket, self.plan = [], None
        self.task_id, self.queued, self.filling = None, None, False
        self.texts, self.boxes = [], []           # (widget setter, string key) for translate()
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(self._label("set.intro"))
        self._build_start(self._box(root, "set.start"))
        self._build_values(self._box(root, "set.values"))
        self._build_basket(self._box(root, "set.basket"))
        self._build_output(self._box(root, "set.output"))
        root.addStretch(1)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self._show_draft()
        self.translate()
        self.hide()

    # -- widgets ----------------------------------------------------------
    def _bind(self, setter, key):
        self.texts.append((setter, key))

    def _label(self, key, wrap=True):
        widget = plain_label(wrap=wrap)
        self._bind(widget.setText, key)
        return widget

    def _box(self, root, key):
        box = QGroupBox()
        self._bind(box.setTitle, key)
        root.addWidget(box)
        return QVBoxLayout(box)

    def _button(self, key, name, action, role=None):
        button = ActionButton(role=role) if role else ActionButton()
        button.setObjectName(name)
        button.clicked.connect(lambda _checked=False: action())
        self._bind(button.setText, key)
        self._bind(button.setAccessibleName, key)
        return button

    def _field(self, name, key=None):
        field = TextField()
        field.setObjectName(name)
        if key:
            self._bind(field.setAccessibleName, key)
        return field

    @staticmethod
    def _row(layout, *widgets, stretch=None):
        line = QHBoxLayout()
        for widget in widgets:
            line.addWidget(widget, 1 if widget is stretch else 0)
        if stretch is None:
            line.addStretch(1)
        layout.addLayout(line)

    def _build_start(self, box):
        self.type_box = SelectField()
        self.type_box.setObjectName("codexSetType")
        for kind in DRAFT_TYPES:
            self.type_box.addItem(kind.en, kind.type_id)
        self.type_box.activated.connect(lambda _index: self.load_choices())
        self.search = self._field("codexSetSearch", "set.search")
        self._bind(self.search.setPlaceholderText, "set.search")
        self.search.returnPressed.connect(self.load_choices)
        self._row(box, self._label("set.type", False), self.type_box, self.search,
            self._button("set.find", "codexSetFind", self.load_choices), stretch=self.search)
        self.choice_list = QListWidget()
        self.choice_list.setObjectName("codexSetChoices")
        self.choice_list.setMinimumHeight(150)
        self.choice_list.itemDoubleClicked.connect(lambda _item: self.load_selected())
        box.addWidget(self.choice_list)
        self._row(box, self._button("set.load", "codexSetLoad", self.load_selected, "primary"),
            self._button("set.blank", "codexSetBlank", self.start_blank))
        self.status = plain_label()
        self.status.setObjectName("codexSetStatus")
        box.addWidget(self.status)

    def _build_values(self, box):
        box.addWidget(self._label("set.values_hint"))
        self.table = QTableWidget(0, 3)
        self.table.setObjectName("codexSetTable")
        self.table.setMinimumHeight(260)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.AllEditTriggers)
        self.table.itemChanged.connect(self._value_typed)
        box.addWidget(self.table)
        box.addWidget(self._label("set.raw"))
        self.raw = QPlainTextEdit()
        self.raw.setObjectName("codexSetRaw")
        self.raw.setMinimumHeight(140)
        self._bind(self.raw.setAccessibleName, "set.raw")
        box.addWidget(self.raw)
        self.apply_button = self._button("set.apply", "codexSetApply", self.apply_raw)
        self._row(box, self.apply_button)
        self.names_box = QWidget()
        grid = QGridLayout(self.names_box)
        grid.setContentsMargins(0, 0, 0, 0)
        self.name_fields = {}
        for i, (part, language) in enumerate(NAME_FIELDS):
            key = f"set.{part}_{language}"
            grid.addWidget(self._label(key, False), i, 0)
            self.name_fields[(part, language)] = field = self._field(f"codexSet_{part}_{language}", key)
            grid.addWidget(field, i, 1)
        box.addWidget(self.names_box)
        self.add_button = self._button("set.add", "codexSetAdd", self.add_draft, "primary")
        self._row(box, self.add_button)
        self.edit_status = plain_label()
        self.edit_status.setObjectName("codexSetEditStatus")
        box.addWidget(self.edit_status)

    def _build_basket(self, box):
        self.basket_list = QListWidget()
        self.basket_list.setObjectName("codexSetBasket")
        self.basket_list.setMinimumHeight(90)
        box.addWidget(self.basket_list)
        self._row(box, self._button("set.edit_again", "codexSetEditAgain", self.edit_again),
            self._button("set.remove", "codexSetRemove", self.remove_draft))
        self.mod_id, self.mod_title = self._field("codexSetModId", "set.mod_id"), self._field("codexSetModTitle", "set.mod_title")
        self.mod_id.setPlaceholderText("my_codex_mod")
        for field in (self.mod_id, self.mod_title):
            field.textChanged.connect(self._stale)
        self._row(box, self._label("set.mod_id", False), self.mod_id, self._label("set.mod_title", False), self.mod_title, stretch=self.mod_title)
        self._row(box, self._button("set.preview", "codexSetPreview", self.preview))
        self.report = ReadOnlyText()
        self.report.setObjectName("codexSetReport")
        self.report.setMinimumHeight(170)
        box.addWidget(self.report)

    def _build_output(self, box):
        self.folder = self._field("codexSetFolder", "set.output")
        self.make_button = self._button("set.make", "codexSetMake", self.make, "primary")
        self._row(box, self.folder, self._button("set.choose", "codexSetChoose", self.choose_folder), self.make_button, stretch=self.folder)
        self.result = plain_label()
        self.result.setObjectName("codexSetResult")
        self.result.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.addWidget(self.result)
        self.make_button.setEnabled(False)

    # -- text -------------------------------------------------------------
    def say(self, key, **values):
        text = self.shell.ui("alpha.codex." + key)
        return text.format(**values) if values else text

    def translate(self):
        for setter, key in self.texts:
            setter(self.say(key))
        for i, kind in enumerate(DRAFT_TYPES):
            self.type_box.setItemText(i, kind.label(self.shell.language))
        self.table.setHorizontalHeaderLabels([self.say("set.field"), self.say("set.old"), self.say("set.new")])
        self._show_basket()

    # -- routing and reads ------------------------------------------------
    def show_route(self, route):
        self.setVisible(route == SETTINGS_ROUTE)
        if route == SETTINGS_ROUTE and self.choices is None and self.task_id is None and self.queued is None:
            self.load_choices()

    def open_params(self, route, params):
        """dd1://codex.settings?type=&id=[&source=] loads one record into the form; it never writes."""
        values = dict(params)
        index = self.type_box.findData(values.get("type"))
        if index < 0:
            return False
        changed = index != self.type_box.currentIndex() or self.choices is None
        self.type_box.setCurrentIndex(index)
        if changed:
            self.search.clear()
        filters = {"type": values["type"], "id": values.get("id") or "", **({"source": values["source"]} if values.get("source") else {})}
        after = [("codex.record", filters, None)] if values.get("id") else []
        # The choices also bring the known IDs and protected folders, so they are always read first.
        return self._read([("codex.choices", {"type": values["type"]}, None), *after] if changed or not after else after)

    def kind(self):
        return DRAFT_BY_ID[self.type_box.currentData()]

    def load_choices(self):
        return self._read([("codex.choices", {"type": self.kind().type_id}, self.search.text().strip() or None)])

    def load_selected(self):
        row = self.choice_list.currentRow()
        if self.choices is not None and 0 <= row < len(self.choices.items):
            item = self.choices.items[row]
            self._read([("codex.record", {"type": self.choices.type_id, "id": item.data_id, "source": item.source_id}, None)])

    def _read(self, requests):
        """Run reads one after another; a newer request replaces what is still waiting."""
        self.task_id, self.queued = None, list(requests)
        return self._next()

    def _next(self):
        if not self.queued:
            return False
        if self.bridge is None:
            self.queued = None
            self.status.setText(self.say("set.no_data"))
            return False
        if not self.bridge.accepting:
            self.status.setText(self.say("set.waiting"))     # completed() of the running task tries again
            return False
        (scope, filters, text), *rest = self.queued
        settings = self.shell.applied_settings
        language = settings.game_language if settings is not None else self.shell.language
        try:
            task = self.bridge.submit(ReadCommand(ReadOperation.MODULE_READ, query=Query(scope, language, text=text, filters=filters),
                source_types=tuple(SOURCE_TYPES)))       # every source: its IDs are taken and its folder is protected
        except ValueError:
            self.queued = None
            self.status.setText(self.shell.ui("status.task_request_rejected"))
            return False
        self.task_id, self.queued = task.operation_id, rest
        self.status.setText(self.say("set.loading"))
        return True

    def completed(self, event, result):
        if event.task.operation_id == self.task_id:
            self.task_id = None
            if result.status is ResultStatus.OK and isinstance(result.data, DraftChoices):
                self._show_choices(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data, DraftBase):
                self._start_from(result.data)
            else:
                self.queued = None
                key = result.errors[0].message_key if result.errors else "alpha.codex.set.failed"
                self.status.setText(self.shell.ui(key))
        if self.queued and self.task_id is None:
            QTimer.singleShot(0, self._next)

    def _show_choices(self, data):
        self.choices = data
        self.choice_list.clear()
        for item in data.items:
            name = item.name if item.name == item.data_id else f"{item.name} ({item.data_id})"
            self.choice_list.addItem(f"{name} · {item.source_label}")
        self.status.setText(self.say("set.count", count=len(data.items)) if data.items else self.say("set.empty"))
        self._stale()

    # -- one draft --------------------------------------------------------
    def _start_from(self, base):
        self._edit(Draft(base.type_id, base.text, base.data_id, base.text), base.names)
        self.status.setText(self.say("set.loaded", id=base.data_id, path=base.path))

    def start_blank(self):
        self._edit(Draft(self.kind().type_id, self.kind().template), ())
        self.status.setText(self.say("set.blank_ready"))

    def _edit(self, draft, start_names, typed=()):
        self.base, self.text, self.start_names = draft, draft.text, start_names
        values, loaded = self._by_language(typed), self._by_language(start_names)
        for (part, language), field in self.name_fields.items():
            index = 0 if part == "name" else 1
            field.setText(values[language][index] or loaded[language][index])
        self.edit_status.clear()
        self._show_draft()

    @staticmethod
    def _by_language(names):
        return {language: ("", "") for language in LANGUAGES} | {language: (name, text) for language, name, text in names}

    def _show_draft(self):
        """Fill the table and the raw text from the current text."""
        active = self.base is not None
        for widget in (self.table, self.raw, self.apply_button, self.add_button, self.names_box):
            widget.setEnabled(active)
        if not active:
            return
        kind = DRAFT_BY_ID[self.base.type_id]
        for (part, _), field in self.name_fields.items():
            field.setEnabled(bool(kind.name_key if part == "name" else kind.description_key))
        self.rows = self.template.rows(kind, self.text)
        old = dict(self.template.rows(kind, self.base.original_text)) if self.base.original_text else {}
        self.filling = True
        self.table.setRowCount(len(self.rows))
        for r, (path, value) in enumerate(self.rows):
            for c, text in enumerate((self.template.path_label(path), old.get(path, ""), value)):
                item = QTableWidgetItem(text)
                if c < 2:
                    item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                self.table.setItem(r, c, item)
        self.raw.setPlainText(self.text)
        self.filling = False

    def _value_typed(self, item):
        if self.filling or item.column() != 2:
            return
        path, before = self.rows[item.row()]
        try:
            self.text = self.template.set_value(DRAFT_BY_ID[self.base.type_id], self.text, path, item.text())
            self.edit_status.clear()
        except self.template.DraftError as error:
            self.edit_status.setText(self.say("set.bad_value", field=self.template.path_label(path), error=error))
        # The table is still emitting this change; refresh it afterwards.
        QTimer.singleShot(0, self._show_draft)

    def apply_raw(self):
        """Returns False when the text cannot be read; the current draft is kept then."""
        kind, text = DRAFT_BY_ID[self.base.type_id], self.raw.toPlainText().strip()
        try:
            self.template.rows(kind, text)
        except self.template.DraftError as error:
            self.edit_status.setText(str(error))
            return False
        self.text = text
        self.edit_status.clear()
        self._show_draft()
        return True

    def add_draft(self):
        # Text typed into the raw box but not applied yet is part of what the user sees.
        if self.raw.toPlainText().strip() != self.text.strip() and not self.apply_raw():
            return
        kind = DRAFT_BY_ID[self.base.type_id]
        found = self.template.full_id(kind, self.text)
        if not found or (kind.type_id == "item" and ":" not in found and found != self.base.original_id):
            self.edit_status.setText(self.say("set.need_id"))
            return
        same = found == self.base.original_id
        names = []
        for language in LANGUAGES:
            texts = [self.name_fields[(part, language)].text().strip() for part in ("name", "desc")]
            # An edited record keeps the game's own texts unless the user changed them.
            old = self._by_language(self.start_names)[language] if same else ("", "")
            names.append((language, *(t if t != o.strip() else "" for t, o in zip(texts, old))))
        draft = Draft(kind.type_id, self.text, self.base.original_id, self.base.original_text, tuple(names))
        self.basket = [d for d in self.basket if (d[0].type_id, self._draft_id(d[0])) != (kind.type_id, found)]
        self.basket.append((draft, self.start_names))
        self._show_basket()
        self._stale()
        self.edit_status.setText(self.say("set.added", id=found))

    # -- basket and output ------------------------------------------------
    def _draft_id(self, draft):
        return self.template.full_id(DRAFT_BY_ID[draft.type_id], draft.text)

    def _show_basket(self):
        self.basket_list.clear()
        for draft, _ in self.basket:
            self.basket_list.addItem(f"{DRAFT_BY_ID[draft.type_id].label(self.shell.language)} · {self._draft_id(draft)}")

    def edit_again(self):
        row = self.basket_list.currentRow()
        if 0 <= row < len(self.basket):
            draft, names = self.basket[row]
            self._edit(draft, names, draft.names)

    def remove_draft(self):
        row = self.basket_list.currentRow()
        if 0 <= row < len(self.basket):
            del self.basket[row]
            self._show_basket()
            self._stale()

    def _stale(self, *_):
        self.plan = None
        self.make_button.setEnabled(False)
        self.report.clear()
        self.result.clear()

    def preview(self):
        known = self.choices.known if self.choices is not None else ()
        self.plan = plan = self.template.plan(tuple(d for d, _ in self.basket), mod_id=self.mod_id.text().strip(),
            title=self.mod_title.text(), known=known)
        lines = [f"[{self.say('level.' + f.level)}] {f.message}" + (f" ({f.path})" if f.path else "")
            for level in ("error", "warning", "info") for f in plan.findings if f.level == level]
        lines += [self.say("set.changed", where=w, old=a, new=b) for w, a, b in plan.changes]
        lines += [self.say("set.file" if f.content is not None else "set.supply", path=f.path) for f in plan.files]
        self.report.setPlainText("\n".join(lines))
        self.make_button.setEnabled(plan.ok)
        self.result.setText(self.say("set.ready" if plan.ok else "set.blocked"))

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, self.say("set.choose"))
        if folder:
            self.folder.setText(folder)

    def make(self):
        """approved_write: only from this button."""
        if self.plan is None or not self.plan.ok:
            return
        roots = self.choices.source_roots if self.choices is not None else ()
        try:
            done = self.template.write(self.plan, self.folder.text().strip(), roots)
        except OSError as error:
            self.result.setText(self.say("set.io", error=error.strerror or str(error)))
            return
        if done.get("refused"):
            key = "refused." + done["refused"]
            known = self.shell.ui("alpha.codex." + key) != "alpha.codex." + key
            self.result.setText(self.say(key if known else "refused.other"))
            return
        self.result.setText(self.say("set.done", count=len(done["result"]["written"]), folder=done["result"]["destination"]))
