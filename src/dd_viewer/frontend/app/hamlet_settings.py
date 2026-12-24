"""Hamlet Settings editor: turn one town record into a small mod.

Works on copies of the file texts the read service returned. Every edit, check and the final
write are commands of the injected town mod service; nothing is written before the user presses
"Make" and the output is always a new or empty folder.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from dd_viewer.frontend.app.br_compat_bar import report_content
from dd_viewer.frontend.components.primitives import ActionButton, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label

MODES = {"building": ("override",), "district": ("override", "copy"), "event": ("override", "copy", "blank")}
NAME_KEY = {"event": "id", "district": "name"}


class HamletSettingsEditor(QWidget):
    def __init__(self, shell, service):
        super().__init__()
        self.setObjectName("hamletSettings")
        self.shell, self.service = shell, service
        self.detail, self.key, self.docs, self.rows, self.made = None, None, [], [], None
        self.drafts = {}               # unsaved edits per (record, mode), kept until the app closes
        self.known = {}
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self.step1 = QGroupBox()
        grid = QGridLayout(self.step1)
        self.mode_label, self.mode = plain_label(wrap=False), SelectField()
        self.mode.setObjectName("hamletMode")
        self.mode.currentIndexChanged.connect(lambda *_: self.mode_changed())
        self.id_label, self.new_id = plain_label(wrap=False), TextField()
        self.new_id.setObjectName("hamletNewId")
        self.new_id.setMaxLength(64)
        self.new_id.editingFinished.connect(self.id_changed)
        self.mode_note = plain_label()
        grid.addWidget(self.mode_label, 0, 0)
        grid.addWidget(self.mode, 0, 1)
        grid.addWidget(self.id_label, 1, 0)
        grid.addWidget(self.new_id, 1, 1)
        grid.addWidget(self.mode_note, 2, 0, 1, 2)
        root.addWidget(self.step1)

        self.step2 = QGroupBox()
        box = QVBoxLayout(self.step2)
        self.values = QTableWidget(0, 4)
        self.values.setObjectName("hamletValues")
        self.values.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.values.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.values.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.values.horizontalHeader().setMaximumSectionSize(300)
        self.values.horizontalHeader().setStretchLastSection(True)
        self.values.setMinimumHeight(320)
        self.values.cellChanged.connect(self.cell_changed)
        self.values.currentCellChanged.connect(lambda *_: self.update_buttons())
        box.addWidget(self.values)
        row = QHBoxLayout()
        self.copy_button, self.remove_button, self.reset_button = ActionButton(), ActionButton(), ActionButton()
        for button, name, slot in ((self.copy_button, "hamletCopyItem", lambda: self.structure("copy")),
                                   (self.remove_button, "hamletRemoveItem", lambda: self.structure("remove")),
                                   (self.reset_button, "hamletReset", self.reset)):
            button.setObjectName(name)
            button.clicked.connect(slot)
            row.addWidget(button)
        row.addStretch(1)
        box.addLayout(row)
        self.edit_note = plain_label()
        self.edit_note.setObjectName("hamletEditNote")
        box.addWidget(self.edit_note)
        root.addWidget(self.step2)

        self.step3 = QGroupBox()
        grid = QGridLayout(self.step3)
        self.text_labels, self.texts = {}, {}
        for r, (language, part) in enumerate((("koreana", "title"), ("koreana", "description"), ("english", "title"), ("english", "description"))):
            name, field = plain_label(wrap=False), TextField()
            field.setObjectName(f"hamletText_{language}_{part}")
            field.textChanged.connect(self.invalidate)
            self.text_labels[(language, part)], self.texts[(language, part)] = name, field
            grid.addWidget(name, r, 0)
            grid.addWidget(field, r, 1)
        self.text_note = plain_label()
        grid.addWidget(self.text_note, 4, 0, 1, 2)
        root.addWidget(self.step3)

        self.step4 = QGroupBox()
        box = QVBoxLayout(self.step4)
        row = QHBoxLayout()
        self.title_label, self.mod_title = plain_label(wrap=False), TextField()
        self.mod_title.setObjectName("hamletModTitle")
        self.mod_title.textChanged.connect(self.invalidate)
        self.check_button = ActionButton()
        self.check_button.setObjectName("hamletCheck")
        self.check_button.clicked.connect(self.check)
        row.addWidget(self.title_label)
        row.addWidget(self.mod_title, 1)
        row.addWidget(self.check_button)
        box.addLayout(row)
        self.findings = ReadOnlyText()
        self.findings.setObjectName("hamletFindings")
        self.findings.setMinimumHeight(180)
        box.addWidget(self.findings)
        row = QHBoxLayout()
        self.out_label, self.output = plain_label(wrap=False), TextField()
        self.output.setObjectName("hamletOutput")
        self.output.textChanged.connect(self.update_buttons)
        self.browse = ActionButton()
        self.browse.clicked.connect(self.choose)
        self.make_button = ActionButton(role="primary")
        self.make_button.setObjectName("hamletMake")
        self.make_button.clicked.connect(self.make)
        for widget, stretch in ((self.out_label, 0), (self.output, 1), (self.browse, 0), (self.make_button, 0)):
            row.addWidget(widget, stretch)
        box.addLayout(row)
        self.status = plain_label()
        self.status.setObjectName("hamletMakeStatus")
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.addWidget(self.status)
        root.addWidget(self.step4)
        self.translate()

    # -- text ---------------------------------------------------------
    def say(self, key, **values):
        text = self.shell.ui("alpha.hamlet.make." + key)
        return text.format(**values) if values else text

    def translate(self):
        for widget, key in ((self.step1, "step1"), (self.step2, "step2"), (self.step3, "step3"), (self.step4, "step4")):
            widget.setTitle(self.say(key))
        for widget, key in ((self.mode_label, "mode_label"), (self.id_label, "new_id"), (self.copy_button, "copy_item"),
                (self.remove_button, "remove_item"), (self.reset_button, "reset"), (self.text_note, "text_note"),
                (self.title_label, "mod_title"), (self.check_button, "check"), (self.out_label, "output"),
                (self.browse, "browse"), (self.make_button, "make")):
            widget.setText(self.say(key))
        for (language, part), widget in self.text_labels.items():
            widget.setText(self.say(f"text_{language}_{part}"))
        self.values.setHorizontalHeaderLabels([self.say("col_" + c) for c in ("field", "original", "value", "file")])
        for i in range(self.mode.count()):
            self.mode.setItemText(i, self.say("mode_" + self.mode.itemData(i)))
        self.update_note()

    def update_note(self):
        mode = self.mode.currentData()
        self.mode_note.setText(self.say("note_" + mode) if mode else "")
        self.id_label.setVisible(mode in ("copy", "blank"))
        self.new_id.setVisible(mode in ("copy", "blank"))

    # -- record -------------------------------------------------------
    def load(self, detail):
        """Show a record; edits already made to it in this session come back."""
        self.stash()
        self.detail, self.known = detail, {k: list(v) for k, v in detail.known}
        self.mode.blockSignals(True)
        self.mode.clear()
        for mode in MODES[detail.item.kind]:
            self.mode.addItem(self.say("mode_" + mode), mode)
        self.mode.blockSignals(False)
        self.start()

    def stash(self):
        if self.key is not None:
            self.drafts[self.key] = {"docs": self.docs, "new_id": self.new_id.text(), "mod_title": self.mod_title.text(),
                                     "texts": {k: w.text() for k, w in self.texts.items()}}

    def mode_changed(self):
        self.stash()
        self.start()

    def start(self, fresh=False):
        item, mode = self.detail.item, self.mode.currentData()
        self.key = (item.kind, item.data_id, item.source_id, item.path, mode)
        draft = None if fresh else self.drafts.get(self.key)
        if draft and mode == "override" and [d["original"] for d in draft["docs"]] != [d.text for d in self.detail.documents]:
            draft = None               # the file changed on disk since the edit began
        new_id = draft["new_id"] if draft else f"new_{item.data_id}"[:64].lower() if mode == "copy" else "new_event"
        for field, text in ((self.new_id, new_id), (self.mod_title, draft["mod_title"] if draft else "")):
            field.setText(text)
        for key, field in self.texts.items():
            field.setText(draft["texts"][key] if draft else "")
        self.docs = draft["docs"] if draft else self.new_docs(mode, new_id)
        self.edit_note.setText("" if self.docs else self.say("no_document"))
        self.update_note()
        self.fill()
        self.invalidate()

    def new_docs(self, mode, new_id):
        documents = self.detail.documents
        if mode == "override":
            return [{"path": d.path, "pointer": d.pointer, "original": d.text, "current": d.text, "moved": False} for d in documents]
        if mode == "copy" and not documents:
            return []
        source = documents[0] if mode == "copy" else None
        try:
            path, text, pointer = self.service.start_new(self.detail.item.kind, new_id, *((source.text, source.pointer) if source else ()))
        except ValueError:
            return []
        return [{"path": path, "pointer": pointer, "original": None, "current": text, "moved": False}]

    def id_changed(self):
        """The new ID names the file and the record; other edits stay."""
        if self.mode.currentData() == "override" or not self.docs:
            return
        kind, new_id, doc = self.detail.item.kind, self.new_id.text().strip(), self.docs[0]
        problems = self.service.check_id(kind, new_id, self.known.get(kind, ()))
        if problems:
            self.edit_note.setText(self.shell.ui(problems[0]["key"]))
        else:
            doc["path"] = self.service.start_new(kind, new_id, doc["current"], doc["pointer"])[0]
            doc["current"] = self.service.edit(doc["current"], "set", (*doc["pointer"], NAME_KEY[kind]), new_id)
            self.edit_note.setText("")
            self.fill()
        self.invalidate()

    def reset(self):
        self.drafts.pop(self.key, None)
        self.start(fresh=True)

    # -- values -------------------------------------------------------
    def fill(self):
        kind = self.detail.item.kind
        self.rows = []
        for doc in self.docs:
            locked = (NAME_KEY[kind],) if kind in NAME_KEY else ()
            before = {} if doc["original"] is None or doc["moved"] else \
                {f.pointer: f.value for f in self.service.fields(doc["original"], doc["pointer"])}
            self.rows += [(doc, f, before.get(f.pointer, "")) for f in self.service.fields(doc["current"], doc["pointer"], locked)]
        self.values.blockSignals(True)
        self.values.setRowCount(len(self.rows))
        self.values.setColumnHidden(1, all(d["original"] is None for d in self.docs))
        self.values.setColumnHidden(3, len(self.docs) < 2)
        for r, (doc, field, before) in enumerate(self.rows):
            stem = field.label.rsplit(".", 1)[-1].split("[", 1)[0]
            key = "alpha.hamlet.f." + stem
            known = self.shell.ui(key)
            cells = (field.label if known == key else f"{known}  ({field.label})", before, field.value, doc["path"])
            for c, text in enumerate(cells):
                cell = QTableWidgetItem(text)
                cell.setToolTip(field.label if c == 0 else text)
                if c != 2 or field.locked:
                    cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.values.setItem(r, c, cell)
            self.mark(r)
        self.values.blockSignals(False)
        self.update_buttons()

    def mark(self, r):
        doc, field, before = self.rows[r]
        font = self.values.item(r, 2).font()
        font.setBold(doc["original"] is not None and not doc["moved"] and before != field.value)
        self.values.item(r, 2).setFont(font)

    def cell_changed(self, r, c):
        if c != 2 or r >= len(self.rows):
            return
        doc, field, before = self.rows[r]
        text = self.values.item(r, 2).text()
        if text == field.value:
            return
        try:
            doc["current"] = self.service.edit(doc["current"], "set", field.pointer, text)
        except ValueError:
            self.edit_note.setText(self.say("bad_" + field.kind, value=text))
            self.values.blockSignals(True)
            self.values.item(r, 2).setText(field.value)
            self.values.blockSignals(False)
            return
        fresh = next(f for f in self.service.fields(doc["current"], doc["pointer"]) if f.pointer == field.pointer)
        self.rows[r] = (doc, fresh, before)
        self.values.blockSignals(True)
        self.mark(r)
        self.values.blockSignals(False)
        self.edit_note.setText("")
        self.invalidate()

    def structure(self, op):
        r = self.values.currentRow()
        if not 0 <= r < len(self.rows) or not self.rows[r][1].item:
            return
        doc, field, _ = self.rows[r]
        doc["current"], doc["moved"] = self.service.edit(doc["current"], op, field.item), True
        self.fill()
        if self.rows:
            self.values.setCurrentCell(min(r, len(self.rows) - 1), 2)
        self.invalidate()

    # -- check and make -----------------------------------------------
    def invalidate(self, *_):
        self.made = None
        self.findings.clear()
        self.status.clear()
        self.update_buttons()

    def update_buttons(self, *_):
        r = self.values.currentRow()
        item = 0 <= r < len(self.rows) and bool(self.rows[r][1].item)
        self.copy_button.setEnabled(item)
        self.remove_button.setEnabled(item)
        self.check_button.setEnabled(bool(self.docs))
        self.make_button.setEnabled(bool(self.made and self.made["ok"] and self.output.text().strip()))

    def check(self):
        new = self.mode.currentData() != "override"
        texts = {}
        for (language, part), field in self.texts.items():
            texts.setdefault(language, {})[part] = field.text()
        self.made = self.service.plan(self.detail.item.kind, self.new_id.text().strip() if new else self.detail.item.data_id,
            "new" if new else "override", [{k: d[k] for k in ("path", "pointer", "original", "current")} for d in self.docs],
            texts=texts, mod_title=self.mod_title.text(), known=self.known)
        lines = [f"[{self.say('level_' + f['level'])}] {self.shell.ui(f['key'])}" + (f": {f['detail']}" if f["detail"] else "")
                 for f in self.made["findings"]]
        lines += ["", self.say("files")] + ["  " + f["path"] for f in self.made["files"]]
        if self.made["changes"]:
            lines += ["", self.say("changes")] + self.made["changes"]
        self.findings.setPlainText("\n".join(lines))
        self.status.setText(self.say("ready" if self.made["ok"] else "blocked"))
        report_content(self.shell, self.made["files"])
        self.update_buttons()
        return self.made

    def choose(self):
        path = QFileDialog.getExistingDirectory(self, self.say("output"))
        if path:
            self.output.setText(path)

    def make(self):
        """approved_write: only from this button press, on the plan the user just checked."""
        if not self.made or not self.made["ok"]:
            return None
        result = self.service.write(self.made, self.output.text().strip())
        if result["refused"]:
            self.status.setText(self.say("refused", reason=self.say("refused_" + result["refused"])))
        else:
            self.status.setText(self.say("done", count=len(result["written"]), path=result["destination"]))
        return result
