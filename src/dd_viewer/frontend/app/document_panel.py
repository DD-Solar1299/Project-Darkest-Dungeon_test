"""Tools > Document Export (tools.document_export): choose records, choose what the document shows, make a file.

Reads go through the TaskBridge (MODULE_READ, document.list / document.build). This panel turns text
keys into the document's language; the file itself is made by the injected service. A report made on
the Reports screen arrives through ``take``.
"""
from datetime import datetime
from pathlib import Path
import re

from PySide6.QtCore import Qt, QThreadPool, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileDialog, QGridLayout, QHBoxLayout, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import SOURCE_TYPES, ReadCommand, ReadOperation, SourceUpdate
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.catalog import CATEGORIES, MAX_TEXT
from dd_viewer.shared.models.document_export import (CHOICES, HERO, MAX_ENTRIES, ROUTE, SCOPE_BUILD, SCOPE_LIST, DocEntry, DocSection, Document,
    DocumentData, DocumentFormat, DocumentList, DocumentType)

PREFIX = "alpha.document."
PARTS = ("image", "description", "values", "ids", "files")
DEFAULT_PARTS = {DocumentType.GUIDE: ("image", "description", "values"), DocumentType.DETAIL: PARTS,
    DocumentType.COMPARE: ("image", "values", "ids"), DocumentType.CHECK: ("ids",)}
WORDS = ("overview", "details", "about", "number", "name", "info", "description", "section", "item", "value", "continued")
AS_WRITTEN = "alpha.catalog.note.values_as_written"     # said once for the whole document
KEYS = re.compile(r"alpha\.[a-z_]+(?:\.\w+)+")
KEY = Qt.ItemDataRole.UserRole


class DocumentPanel(QWidget):
    _done = Signal(object, object)      # (result, error) from the worker thread

    def __init__(self, shell, bridge, service, preview):
        super().__init__()
        self.setObjectName("documentPanel")
        self.shell, self.bridge, self.service, self.as_text = shell, bridge, service, preview
        self.task_id = self.queued = self.purpose = self.message = self.folder = self.made_path = self.ready = None
        self.wanted = None              # (id, source) to tick when its list arrives
        self.report = None              # Document handed over by the Reports screen
        self.loaded = None              # (category, language) of the list shown
        self.saving = False
        self.title_edited = False
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self._saved)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.labels = {}
        root.addWidget(self._label("intro"))
        self.report_line = plain_label()
        self.report_line.setObjectName("documentReport")
        self.back_button = self._button("back", self.leave_report)
        self._row(root, self.report_line, self.back_button)
        self.chooser = QWidget()
        box = QVBoxLayout(self.chooser)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(self._label("step1"))
        self.category = self._select("category", (HERO, *(c.category_id for c in CATEGORIES), *CHOICES[1:]), self.request_list)
        self.query = TextField()
        self.query.setObjectName("documentQuery")
        self.query.setMaxLength(MAX_TEXT)
        self.query.returnPressed.connect(self.request_list)
        self.find_button = self._button("find", self.request_list)
        self._row(box, self.query, self.category, self.find_button, first=self.category)
        self.list = QListWidget()
        self.list.setObjectName("documentList")
        self.list.setMinimumHeight(240)
        self.list.itemChanged.connect(lambda *_: self.update_buttons())
        box.addWidget(self.list)
        self.count = plain_label(wrap=False)
        self.all_button = self._button("all", lambda: self.tick(True))
        self.none_button = self._button("none", lambda: self.tick(False))
        self._row(box, self.count, self.all_button, self.none_button)
        root.addWidget(self.chooser)
        root.addWidget(self._label("step2"))
        grid = QGridLayout()
        self.kind = self._select("type", tuple(t.value for t in DocumentType), self.type_picked)
        self.format = self._select("format", tuple(f.value for f in DocumentFormat), self.update_buttons)
        self.language = self._select("language", ("koreana", "english"), self.language_picked)
        for i, (name, widget) in enumerate((("type", self.kind), ("format", self.format), ("language", self.language))):
            grid.addWidget(self._label(name, False), 0, i)
            grid.addWidget(widget, 1, i)
        grid.setColumnStretch(3, 1)
        root.addLayout(grid)
        self.parts = {}
        row = QHBoxLayout()
        row.addWidget(self._label("parts", False))
        for name in PARTS:
            self.parts[name] = part = ChoiceField()
            part.setObjectName("document_" + name)
            row.addWidget(part)
        row.addStretch(1)
        root.addLayout(row)
        self.title = TextField()
        self.title.setObjectName("documentTitle")
        self.title.setMaxLength(80)
        self.title.textEdited.connect(lambda *_: setattr(self, "title_edited", True))
        self._row(root, self.title, first=self._label("title", False))
        root.addWidget(self._label("step3"))
        self.target = plain_label()
        self.pick_button = self._button("pick_folder", self.pick_folder)
        self.default_button = self._button("default_folder", self.default_folder)
        self._row(root, self.target, self.pick_button, self.default_button)
        self.make_button = self._button("make", lambda: self.start("make"), "primary")
        self.preview_button = self._button("preview", lambda: self.start("preview"))
        self.open_button = self._button("open", self.open_file)
        self.open_folder_button = self._button("open_folder", self.open_folder)
        self._row(root, None, self.make_button, self.preview_button, self.open_button, self.open_folder_button)
        self.status = plain_label()
        self.status.setObjectName("documentStatus")
        root.addWidget(self.status)
        self.preview = ReadOnlyText()
        self.preview.setObjectName("documentPreview")
        self.preview.setMinimumHeight(260)
        self.preview.hide()
        root.addWidget(self.preview)
        root.addStretch(1)
        settings = shell.applied_settings
        self.language.setCurrentIndex(max(0, self.language.findData(settings.game_language if settings is not None else "koreana")))
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.type_picked()
        self.translate()
        self.hide()

    # -- widgets ---------------------------------------------------------
    def _label(self, key, wrap=True):
        self.labels[key] = plain_label(wrap=wrap)
        return self.labels[key]

    def _button(self, key, slot, role=None):
        button = ActionButton(role=role)
        button.setObjectName("document_" + key)
        button.setProperty("textKey", key)
        button.clicked.connect(lambda *_: slot())
        return button

    def _select(self, name, values, slot):
        box = SelectField()
        box.setObjectName("document_" + name)
        box.setMinimumWidth(180)
        for value in values:
            box.addItem("", value)
        box.activated.connect(lambda *_: slot())
        return box

    @staticmethod
    def _row(root, wide, *widgets, first=None):
        row = QHBoxLayout()
        if first is not None:
            row.addWidget(first)
        if wide is not None:
            row.addWidget(wide, 1)
        for w in widgets:
            if w is not first:
                row.addWidget(w)
        if wide is None:
            row.addStretch(1)
        root.addLayout(row)

    # -- text ------------------------------------------------------------
    def text(self, key, **values):
        text = self.shell.ui(PREFIX + key)
        return text.format(**values) if values else text

    def translate(self):
        for key, widget in self.labels.items():
            widget.setText(self.text(key))
        for button in self.findChildren(ActionButton):
            if button.property("textKey"):
                button.setText(self.text(button.property("textKey")))
                button.setAccessibleName(button.text())
        for i in range(self.category.count()):
            self.category.setItemText(i, self.category_name(self.category.itemData(i), self.shell.language))
        for box, name in ((self.kind, "type"), (self.format, "format"), (self.language, "language")):
            for i in range(box.count()):
                box.setItemText(i, self.text(f"{name}.{box.itemData(i)}"))
            box.setAccessibleName(self.text(name))
        self.category.setAccessibleName(self.text("step1"))
        self.list.setAccessibleName(self.text("step1"))
        for widget, key in ((self.query, "query"), (self.title, "title")):
            widget.setAccessibleName(self.text(key))
        self.query.setPlaceholderText(self.text("query"))
        for name, part in self.parts.items():
            part.setText(self.text("part." + name))
            part.setAccessibleName(part.text())
        self.suggest_title()
        self.render()

    @staticmethod
    def category_name(category_id, language):
        category = next((c for c in CATEGORIES if c.category_id == category_id), None)
        if category is None:
            return ui_text(language, PREFIX + category_id)
        return category.ko if language in ("koreana", "ko", "ko-x-project") else category.en

    def suggest_title(self):
        if not self.title_edited:
            language = self.language.currentData()
            self.title.setText(self.report.title if self.report else ui_text(language, PREFIX + "title." + self.kind.currentData())
                .format(category=self.category_name(self.category.currentData(), language)))

    def say(self, key=None, **values):
        self.message = (key, values) if key else None
        self.render()

    def render(self):
        self.target.setText(self.text("target", folder=self.folder or self.text("target_default")))
        key, values = self.message or (None, {})
        if key is None:
            self.status.clear()
        elif key.startswith("alpha."):
            self.status.setText(self.shell.ui(key))
        elif "refused" in values:
            name = PREFIX + "refused." + values["refused"]
            reason = self.shell.ui(name)
            self.status.setText(self.text(key, reason=reason if reason != name else self.text("refused.other")))
        else:
            self.status.setText(self.text(key, **values))
        self.report_line.setText(self.text("from_report", title=self.report.title) if self.report else "")
        self.update_buttons()

    def update_buttons(self):
        idle = self.task_id is None and self.queued is None and not self.saving
        chosen, report = len(self.chosen()), self.report is not None
        self.chooser.setVisible(not report)
        self.back_button.setVisible(report)
        self.report_line.setVisible(report)
        for widget in (self.kind, self.language, *self.parts.values()):
            widget.setEnabled(idle and not report)      # a report arrives finished
        for widget in (self.category, self.query, self.find_button, self.list, self.all_button, self.none_button):
            widget.setEnabled(idle)
        self.count.setText(self.text("count", chosen=f"{chosen:,}", total=f"{self.list.count():,}"))
        usable = self.service.available(self.format.currentData())
        ready = idle and (report or 0 < chosen <= MAX_ENTRIES)
        self.make_button.setEnabled(ready and usable)
        self.make_button.setToolTip("" if usable else self.text("refused.no_library"))
        self.preview_button.setEnabled(ready)
        self.default_button.setEnabled(self.folder is not None)
        for button in (self.open_button, self.open_folder_button):
            button.setEnabled(self.made_path is not None)

    # -- routing ---------------------------------------------------------
    def show_route(self, route):
        self.setVisible(route == ROUTE)
        if route == ROUTE and self.report is None and self.wanted is None and self.loaded is None:
            self.request_list()

    def open_params(self, route, params):
        """?category=<id>&id=<record>[&source=<id>] comes with that record ticked."""
        params = dict(params)
        at = self.category.findData(params.get("category"))
        if at < 0:
            return False
        self.report = None
        self.category.setCurrentIndex(at)
        self.query.setText((params.get("id") or "")[:MAX_TEXT])
        self.wanted = (params["id"], params.get("source")) if params.get("id") else None
        self.request_list()
        return True

    def take(self, document):
        """A finished document from another screen (Reports)."""
        self.report, self.title_edited, self.made_path = document, False, None
        self.preview.hide()
        self.suggest_title()
        self.say()

    def leave_report(self):
        self.report, self.title_edited = None, False
        self.suggest_title()
        self.say()
        if self.loaded is None:
            self.request_list()

    # -- choices ---------------------------------------------------------
    def type_picked(self):
        for name, part in self.parts.items():
            part.setChecked(name in DEFAULT_PARTS[DocumentType(self.kind.currentData())])
        self.suggest_title()

    def language_picked(self):
        self.suggest_title()
        self.wanted = None
        self.request_list(keep=True)

    def chosen(self):
        items = (self.list.item(i) for i in range(self.list.count()))
        return tuple(i.data(KEY) for i in items if i.checkState() is Qt.CheckState.Checked)

    def tick(self, on):
        self.list.blockSignals(True)
        for i in range(self.list.count()):
            self.list.item(i).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
        self.list.blockSignals(False)
        self.say("too_many" if len(self.chosen()) > MAX_ENTRIES else None, limit=f"{MAX_ENTRIES:,}")

    def pick_folder(self):
        path = QFileDialog.getExistingDirectory(self, self.text("pick_folder"), self.folder or "")
        if path:
            self.folder = path
            self.render()

    def default_folder(self):
        self.folder = None
        self.render()

    # -- requests --------------------------------------------------------
    def request_list(self, keep=False):
        self.kept = set(self.chosen()) if keep else set()
        self.suggest_title()
        self.submit("list", Query(SCOPE_LIST, self.language.currentData(), text=self.query.text().strip() or None,
            filters={"category": self.category.currentData()}))

    def start(self, purpose):
        self.preview.hide()
        self.made_path = None
        if self.report is not None:
            self.finish(purpose, Document(self.title.text().strip() or self.report.title, self.report.notes, self.report.entries))
            return
        self.submit(purpose, Query(SCOPE_BUILD, self.language.currentData(), filters={"category": self.category.currentData(),
            "type": self.kind.currentData(), "records": self.chosen()}))

    def submit(self, purpose, query=None):
        """``query`` None asks for the registered folders."""
        if self.bridge is None:
            self.say("no_data")
            return
        if not self.bridge.accepting:
            self.queued = (purpose, query)          # only the newest request matters
            self.say("waiting")
            return
        panel = self.shell.read_panel
        types = (tuple(panel.selected_types) if panel is not None else ()) or tuple(SOURCE_TYPES)
        try:
            self.task_id = self.bridge.submit(ReadCommand(ReadOperation.LIST) if query is None else
                ReadCommand(ReadOperation.MODULE_READ, query=query, source_types=types)).operation_id
        except ValueError:
            self.say("rejected")
            return
        self.purpose = purpose
        self.say("reading")

    def completed(self, event, result):
        if self.queued is not None:
            QTimer.singleShot(0, self._send_queued)
        if event.task.operation_id != self.task_id:
            return
        self.task_id = None
        if result.status is ResultStatus.CANCELLED:
            self.say("cancelled")
        elif result.data is None:
            self.say(result.errors[0].message_key if result.errors else "rejected")
        elif isinstance(result.data, SourceUpdate):
            self.write(tuple(row.path for row in result.data.rows))
        elif isinstance(result.data, DocumentList):
            self.show_items(result.data)
        elif isinstance(result.data, DocumentData):
            if result.data.entries:
                self.finish(self.purpose, self.document(result.data))
            else:
                self.say("nothing." + result.data.document_type.value)

    def _send_queued(self):
        queued, self.queued = self.queued, None
        if queued is not None:
            self.submit(*queued)

    def show_items(self, data):
        self.loaded = (data.category_id, self.language.currentData())
        self.list.blockSignals(True)
        self.list.clear()
        for item in data.items:
            key = (item.source_id, item.data_id)
            row = QListWidgetItem((item.name if item.name == item.data_id else f"{item.name}  ({item.data_id})") + "  · " + item.source_label)
            row.setData(KEY, key)
            ticked = key in self.kept or (self.wanted is not None and item.data_id == self.wanted[0] and self.wanted[1] in (None, key[0]))
            row.setCheckState(Qt.CheckState.Checked if ticked else Qt.CheckState.Unchecked)
            self.list.addItem(row)
        self.list.blockSignals(False)
        self.wanted = None
        self.say(None if data.items else "empty")

    # -- document --------------------------------------------------------
    def document(self, data):
        """The read records in words of the document's language, with only the ticked parts."""
        language = self.language.currentData()
        say = lambda key, **values: ui_text(language, PREFIX + key).format(**values)
        on = {name for name, part in self.parts.items() if part.isChecked()}

        def named(key):                             # section titles and notes are keys; a missing one stays blank
            if not key.startswith("alpha."):
                return key                          # a name from the files
            text = ui_text(language, key)
            return "" if text == key else text

        def keys(text):                             # text keys inside a label or value; an unknown one shows its last part
            return KEYS.sub(lambda m: named(m[0]) or m[0].rpartition(".")[2], text)

        def word(group, text):
            key = f"{PREFIX}{group}.{text}"
            found = ui_text(language, key) if re.fullmatch(r"[A-Za-z0-9_. ]+", text) else key
            return text if found == key else found

        def value(text):
            """"atk 85% · dmg 5 10" -> "명중 85% · 피해 5 10": only the known first word of each part changes."""
            parts = []
            for part in text.split(" · "):
                first, _, rest = part.partition(" ")
                shown = word("field", first) if rest else first
                parts.append(f"{shown} {word('value', rest)}" if rest and shown != first else word("value", part))
            return keys(" · ".join(parts))

        entries = []
        for e in data.entries:
            meta = [f"ID: {e.data_id}"] if "ids" in on else []
            if "ids" in on or len(data.sources) > 1:
                meta.append(say("source", source=e.source_label))
            if data.document_type is DocumentType.CHECK or ("ids" in on and e.name_status != "OK"):
                meta += [say("problem.name." + e.name_status)] if e.name_status != "OK" else []
                meta += [say("problem.image")] if e.image_status not in ("", "PNG_READY") else []
            sections = [DocSection(named(s.title), tuple((keys(word("field", a)), value(b)) for a, b in s.rows), page=s.page, note="" if s.note == AS_WRITTEN else named(s.note))
                for s in e.sections] if "values" in on else []
            if "files" in on and e.files:
                sections.append(DocSection(named("alpha.catalog.files"), tuple(("", f) for f in e.files), page=max((s.page for s in sections), default=0)))
            entries.append(DocEntry(e.name, " · ".join(meta), e.description if "description" in on else "", tuple(sections),
                e.image if "image" in on else None))
        notes = [say("note.made", time=datetime.now().strftime("%Y-%m-%d %H:%M"), count=len(entries)),
            say("note.sources", sources=", ".join(data.sources)), say("note." + data.document_type.value)]
        if data.skipped:
            notes.append(say("note.skipped", count=data.skipped))
        if data.images_left_out:
            notes.append(say("note.images_left_out", count=data.images_left_out))
        return Document(self.title.text().strip() or say("hero"), tuple(notes), tuple(entries))

    def finish(self, purpose, document):
        if purpose == "preview":
            self.preview.setPlainText(self.as_text(document))
            self.preview.show()
            self.say("previewed")
            return
        self.ready = document
        self.submit("save")             # where the registered folders are now; the file must not land in one

    def write(self, registered):
        document, self.ready = self.ready, None
        language = self.language.currentData()
        words = {w: ui_text(language, PREFIX + "word." + w) for w in WORDS}
        fmt, folder = self.format.currentData(), self.folder
        self.saving = True
        self.say("making")

        def run():
            try:
                result, error = self.service.save(document, fmt, words, folder=folder, forbidden=registered), None
            except Exception as exc:                # shown to the user; a worker must never end silently
                result, error = None, exc
            self._done.emit(result, error)
        self.pool.start(run)

    def _saved(self, result, error):
        self.saving = False
        if error is not None:
            self.say("failed", detail=str(error) or type(error).__name__)
        elif result["refused"]:
            self.say("not_made", refused=result["refused"])
        else:
            self.made_path = result["path"]
            self.say("made", path=result["path"])

    def open_file(self):
        if self.made_path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.made_path))

    def open_folder(self):
        if self.made_path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(self.made_path).parent)))
