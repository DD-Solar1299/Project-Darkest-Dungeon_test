"""Tools tab of System & Overhaul Creation: keep filled-in forms as an own tool and use it again."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QGridLayout, QGroupBox, QHeaderView, QListWidget, QTableWidgetItem, QVBoxLayout, QWidget

from dd_viewer.frontend.app.creation_plan_view import NoteField, table
from dd_viewer.frontend.app.creation_system_view import CHOICE_WORDS, findings_text, input_widget
from dd_viewer.frontend.components import dialogs
from dd_viewer.frontend.components.primitives import ReadOnlyText
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.creation import RECIPE_BY_ID

INPUT_COLUMNS = ("tool.place", "tool.field", "tool.value", "tool.label")


class ToolsView(QWidget):
    def __init__(self, panel):
        super().__init__()
        from dd_viewer.frontend.app.creation_panel import Form
        self.panel, self.service, self.words = panel, panel.service, panel.words
        self.form = f = Form(panel.words)
        self.tool, self.dirty, self.filling = self.service.new_tool(), False, False
        self.answers = []                   # one value per open input
        self.built = self.saved = self.message = None
        root = QVBoxLayout(self)
        root.addWidget(f.label("tool.intro"))
        box = self._box(root, "tool.box_define")
        self.tools = f.select("tool.list", "creationTools")
        self.open_button = f.button("open", "creationToolOpen", self.open)
        f.row(box, self.tools, self.open_button, f.button("tool.new", "creationToolNew", self.new), f.button("tool.import", "creationToolImport", self.import_file),
              wide=self.tools)
        self.name = f.field("name", "creationToolName", self.edited)
        self.purpose = NoteField("creationToolPurpose", self.edited)
        f.bind(self.purpose.setAccessibleName, "tool.purpose")
        grid = QGridLayout()
        for i, (key, widget) in enumerate((("name", self.name), ("tool.purpose", self.purpose))):
            grid.addWidget(f.label(key, False), i, 0)
            grid.addWidget(widget, i, 1)
        grid.setColumnStretch(1, 1)
        box.addLayout(grid)
        box.addWidget(f.label("tool.steps_hint"))
        self.steps = QListWidget()
        self.steps.setObjectName("creationToolSteps")
        self.steps.setFixedHeight(90)
        f.bind(self.steps.setAccessibleName, "tool.steps")
        self.steps.currentRowChanged.connect(lambda *_: self.update_buttons())
        box.addWidget(self.steps)
        self.add_step_button = f.button("tool.add_step", "creationToolAddStep", self.add_step)
        self.remove_step_button = f.button("tool.remove_step", "creationToolRemoveStep", self.remove_step)
        f.row(box, self.add_step_button, self.remove_step_button)
        box.addWidget(f.label("tool.inputs_hint"))
        self.inputs = table("creationToolInputs", len(INPUT_COLUMNS), 200, lambda: None)
        self.inputs.setEditTriggers(self.inputs.EditTrigger.AllEditTriggers)
        self.inputs.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.inputs.itemChanged.connect(self.input_edited)
        f.bind(self.inputs.setAccessibleName, "tool.inputs")
        box.addWidget(self.inputs)
        self.save_button = f.button("tool.save", "creationToolSave", self.save, "primary")
        self.review_button = f.button("tool.review", "creationToolReview", self.review)
        self.export_button = f.button("tool.export", "creationToolExport", self.export_file)
        f.row(box, self.save_button, self.review_button, self.export_button)
        self.status = plain_label()
        self.status.setObjectName("creationToolStatus")
        box.addWidget(self.status)
        box = self._box(root, "tool.box_use")
        self.mod_id = f.field("mod_id", "creationToolModId", self.stale, 32)
        self.mod_title = f.field("mod_title", "creationToolModTitle", self.stale)
        f.row(box, f.label("mod_id", False), self.mod_id, f.label("mod_title", False), self.mod_title, wide=self.mod_title)
        self.answers_grid = QGridLayout()
        box.addLayout(self.answers_grid)
        self.preview_button = f.button("preview", "creationToolPreview", self.preview)
        self.make_button = f.button("save_mod", "creationToolMake", self.make, "primary")
        self.attach_button = f.button("attach", "creationToolAttach", self.attach)
        f.row(box, self.preview_button, self.make_button, self.attach_button)
        self.report = ReadOnlyText()
        self.report.setObjectName("creationToolReport")
        self.report.setMinimumHeight(200)
        f.bind(self.report.setAccessibleName, "preview")
        box.addWidget(self.report)
        root.addStretch(1)

    def _box(self, root, key):
        box = QGroupBox()
        self.form.bind(box.setTitle, key)
        root.addWidget(box)
        return QVBoxLayout(box)

    # ------------------------------------------------------------ drawing
    def translate(self):
        self.form.translate()
        self.inputs.setHorizontalHeaderLabels([self.words(c) for c in INPUT_COLUMNS])
        self.list_tools()
        self.show_tool()

    def data_changed(self):
        self.show_answers()
        self.stale()

    def list_tools(self):
        found = self.service.tool_list()
        self.tools.clear()
        for t in found["tools"]:
            self.tools.addItem(f"{t['name']} · {self.words('revision')} {t['revision']}", t["id"])
        self.tools.setCurrentIndex(max(0, self.tools.findData(self.tool["id"])))
        if found["unreadable"] and self.message is None:
            self.message = ("tool.unreadable", {"count": len(found["unreadable"])})

    def places(self):
        """(step, row, field) of every value in the tool; a form this version no longer has is left out."""
        for s, step in enumerate(self.tool["steps"]):
            recipe = RECIPE_BY_ID.get(step["recipe"])
            if recipe is None:
                continue
            yield from ((s, -1, f) for f in recipe.fields if f.key in step["values"])
            yield from ((s, r, c) for r, row in enumerate(step["rows"]) for c in recipe.columns if c.key in row)

    def value_at(self, step, row, key):
        part = self.tool["steps"][step]
        return (part["values"] if row == -1 else part["rows"][row])[key]

    def value_text(self, form, value):
        if form.kind == "choice" and value in form.choices:
            return self.words(CHOICE_WORDS[form.key] + value)
        return self.words("yes" if value else "no") if form.kind == "check" else str(value)

    def show_tool(self):
        self.filling = True
        if self.name.text() != self.tool["name"]:
            self.name.setText(self.tool["name"])
        if self.purpose.toPlainText() != self.tool["purpose"]:
            self.purpose.setPlainText(self.tool["purpose"])
        row = self.steps.currentRow()
        self.steps.clear()
        for i, step in enumerate(self.tool["steps"], 1):
            known = step["recipe"] in RECIPE_BY_ID
            self.steps.addItem(f"{i}. {self.words('recipe.' + step['recipe']) if known else step['recipe']} · {self.words('ai.rows', count=len(step['rows']))}")
        self.steps.setCurrentRow(min(max(row, 0), self.steps.count() - 1))
        chosen = {(x["step"], x["row"], x["key"]): x["label"] for x in self.tool["inputs"]}
        places = list(self.places())
        self.inputs.setRowCount(len(places))
        for i, (s, r, form) in enumerate(places):
            place = f"{s + 1}. " + (self.words("recipe_fields") if r == -1 else self.words("tool.row", number=r + 1))
            head = QTableWidgetItem(place)
            head.setData(Qt.ItemDataRole.UserRole, (s, r, form.key))
            head.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsSelectable)
            head.setCheckState(Qt.CheckState.Checked if (s, r, form.key) in chosen else Qt.CheckState.Unchecked)
            self.inputs.setItem(i, 0, head)
            for c, text in ((1, self.words("c." + form.key)), (2, self.value_text(form, self.value_at(s, r, form.key)))):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.inputs.setItem(i, c, item)
            self.inputs.setItem(i, 3, QTableWidgetItem(chosen.get((s, r, form.key), "")))
        self.filling = False
        self.show_answers()
        self.stale()

    def forms(self):
        """The form field of each open input, or None when this version has no such field."""
        by_place = {(s, r, f.key): f for s, r, f in self.places()}
        return [by_place.get((x["step"], x["row"], x["key"])) for x in self.tool["inputs"]]

    def show_answers(self):
        while self.answers_grid.count():
            widget = self.answers_grid.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        if len(self.answers) != len(self.tool["inputs"]):
            self.answers = [self.value_at(x["step"], x["row"], x["key"]) for x in self.tool["inputs"]]
        self.answer_widgets = []
        for i, (item, form) in enumerate(zip(self.tool["inputs"], self.forms())):
            if form is None:
                continue
            text = item["label"].strip() or self.words("c." + item["key"])
            widget = input_widget(self.words, form, self.answers[i], lambda value, at=i: self.answered(at, value), f"creationToolAnswer{i}", self.panel.samples)
            widget.setAccessibleName(text)
            self.answers_grid.addWidget(plain_label(text, wrap=False), i, 0)
            self.answers_grid.addWidget(widget, i, 1)
            self.answer_widgets.append(widget)
        self.answers_grid.setColumnStretch(1, 1)

    def render(self):
        key, values = self.message or (None, {})
        parts = [] if key is None else [self.panel.refusal(values) if key == "refused" else self.words(key, **values)]
        if self.dirty:
            parts.append(self.words("not_saved_yet"))
        self.status.setText(" ".join(parts))
        found = self.built or {"findings": self.service.check_tool(self.tool), "ok": False, "resources": [], "files": []}
        self.report.setPlainText(findings_text(self.words, found))
        self.update_buttons()

    def update_buttons(self):
        reviewed = self.tool["reviewed"] == self.service.tool_digest(self.tool)
        self.open_button.setEnabled(self.tools.count() > 0)
        self.remove_step_button.setEnabled(0 <= self.steps.currentRow() < len(self.tool["steps"]))
        self.add_step_button.setEnabled(len(self.tool["steps"]) < 8)
        self.review_button.setEnabled(bool(self.tool["steps"]) and not reviewed)
        self.export_button.setEnabled(bool(self.tool["steps"]))
        self.preview_button.setEnabled(bool(self.tool["steps"]))
        self.make_button.setEnabled(self.built is not None and self.built["ok"] and self.saved is None and reviewed)
        self.attach_button.setEnabled(self.saved is not None)

    # ------------------------------------------------------------ the definition
    def stale(self, *_):
        self.built = self.saved = None
        self.render()

    def changed(self):
        self.dirty, self.message = True, None

    def edited(self, *_):
        if not self.filling and (self.name.text(), self.purpose.toPlainText()) != (self.tool["name"], self.tool["purpose"]):
            self.tool.update(name=self.name.text(), purpose=self.purpose.toPlainText()[:20_000])
            self.changed()
            self.stale()

    def add_step(self):
        """The form on the system tab, exactly as it is filled in now."""
        system = self.panel.system_view
        state = system.state()
        self.tool["steps"].append(self.service.tool_step(system.spec().recipe_id, state["values"], state["rows"]))
        self.changed()
        self.show_tool()

    def remove_step(self):
        at = self.steps.currentRow()
        del self.tool["steps"][at]
        self.tool["inputs"] = [{**x, "step": x["step"] - (x["step"] > at)} for x in self.tool["inputs"] if x["step"] != at]
        self.answers = []
        self.changed()
        self.show_tool()

    def input_edited(self, item):
        if self.filling or item.column() not in (0, 3):
            return
        chosen = []
        for i in range(self.inputs.rowCount()):
            head = self.inputs.item(i, 0)
            if head.checkState() == Qt.CheckState.Checked:
                step, row, key = head.data(Qt.ItemDataRole.UserRole)
                chosen.append({"step": step, "row": row, "key": key, "label": self.inputs.item(i, 3).text()[:200]})
        if chosen == self.tool["inputs"]:
            return
        if len(chosen) > 60:
            self.message = ("tool.too_many", {})
            self.show_tool()
            return
        if [(x["step"], x["row"], x["key"]) for x in chosen] != [(x["step"], x["row"], x["key"]) for x in self.tool["inputs"]]:
            self.answers = []
        self.tool["inputs"] = chosen
        self.changed()
        self.show_answers()
        self.stale()

    def review(self):
        self.tool["reviewed"] = self.service.tool_digest(self.tool)
        self.changed()
        self.render()

    # ------------------------------------------------------------ saved tools and files
    def leave(self):
        return not self.dirty or dialogs.confirm(self, self.words("tool.unsaved_title"), self.words("tool.unsaved"))

    def take(self, tool, dirty=False):
        self.tool, self.dirty, self.message, self.answers = tool, dirty, None, []
        self.list_tools()
        self.show_tool()

    def new(self):
        if self.leave():
            self.take(self.service.new_tool())

    def open(self):
        if self.leave():
            tool = self.service.tools.get(self.tools.currentData())
            if tool is None:
                self.message = ("tool.missing", {})
                self.render()
            else:
                self.take(tool)

    def save(self):
        if not self.tool["name"].strip():
            self.message = ("tool.need_name", {})
            self.render()
            return
        answer = self.service.save_tool(self.tool)
        if answer["refused"]:
            self.message = ("refused", answer)
        else:
            self.tool, self.dirty = answer["plan"], False
            self.message = ("saved" if self.service.tools.persistent else "saved_session", {"number": self.tool["revision"]})
            self.list_tools()
        self.render()

    def import_file(self):
        """Reads the definition only. It arrives unsaved and not reviewed, so it cannot make a mod yet."""
        if not self.leave():
            return
        path, _ = QFileDialog.getOpenFileName(self, self.words("tool.import"), "", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, "rb") as handle:
                raw = handle.read(1_000_000).decode("utf-8-sig")
        except (OSError, UnicodeError):
            raw = ""
        answer = self.service.import_tool(raw)
        if answer["refused"]:
            self.message = ("refused", answer)
            self.render()
            return
        self.take(answer["tool"], dirty=True)
        self.message = ("tool.imported", {})
        self.render()

    def export_file(self):
        path, _ = QFileDialog.getSaveFileName(self, self.words("tool.export"), "creation_tool.json", "JSON (*.json)")
        if not path:
            return
        answer = self.service.write_tool(self.tool, path, [r.path for r in self.panel.registered()])
        self.message = ("refused", answer) if answer["refused"] else ("tool.exported", {"path": path})
        self.render()

    # ------------------------------------------------------------ using it
    def answered(self, at, value):
        self.answers[at] = value
        self.stale()

    def _arguments(self):
        return self.tool, self.mod_id.text().strip(), self.mod_title.text().strip(), self.answers, self.panel.known, self.panel.samples

    def preview(self):
        self.built, self.saved = self.service.run_tool(*self._arguments()), None
        self.message = ("ready" if self.built["ok"] else "blocked", {})
        self.render()

    def make(self):
        """approved_write into the app's own saved copies, only from this button."""
        answer = self.service.save_tool_mod(*self._arguments())
        self.built = answer["built"]
        if answer["refused"]:
            self.message = ("refused", answer)
        else:
            self.saved, self.message = {"kind": "saved", "id": answer["workspace_id"]}, ("mod_saved", {})
        self.render()

    def attach(self):
        self.panel.plan_view.add_pieces(self.service.pieces_for(self.built, self.saved))
        self.message = ("attached", {"count": len(self.built["made"])})
        self.saved = None
        self.render()
