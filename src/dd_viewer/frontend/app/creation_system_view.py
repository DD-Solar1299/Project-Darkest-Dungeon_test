"""System tab of System & Overhaul Creation: pick a recipe, fill the form, save the files as a mod."""
from PySide6.QtWidgets import QCheckBox, QGridLayout, QGroupBox, QHeaderView, QTableWidget, QVBoxLayout, QWidget

from dd_viewer.frontend.components.primitives import ChoiceField, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.creation import RECIPE_BY_ID, RECIPES

# Wording of the choices of a form field, when it is not the plain list for that field name.
CHOICE_WORDS = {"stat": "stat.", "stat2": "stat.", "condition": "rule.", "action": "act.", "carrier": "carrier.", "tone": "tone.",
                "ending": "ending.", "sort": "sort."}
ROW_HEIGHT = 48                             # an input with its padding, without cutting Korean letters


class SystemView(QWidget):
    def __init__(self, panel):
        super().__init__()
        from dd_viewer.frontend.app.creation_panel import Form
        self.panel, self.service, self.words = panel, panel.service, panel.words
        self.form = Form(panel.words)
        self.states = {r.recipe_id: self.service.start(r.recipe_id) for r in RECIPES}   # typed values per recipe
        self.built = self.saved = None      # last preview; the saved mod's output reference
        self.message, self.filling = None, False
        f = self.form
        root = QVBoxLayout(self)
        self.recipe = f.select("recipe", "creationRecipe", lambda *_: self.show_recipe(), tuple(RECIPE_BY_ID), "recipe.")
        f.row(root, f.label("recipe", False), self.recipe, wide=self.recipe)
        self.about = plain_label()
        self.about.setObjectName("creationAbout")
        root.addWidget(self.about)
        self.mod_id = f.field("mod_id", "creationModId", self.stale, 32)
        self.mod_id.setPlaceholderText("my_overhaul")
        self.mod_title = f.field("mod_title", "creationModTitle", self.stale)
        f.row(root, f.label("mod_id", False), self.mod_id, f.label("mod_title", False), self.mod_title, wide=self.mod_title)
        self.fields_box = QGroupBox()
        f.bind(self.fields_box.setTitle, "recipe_fields")
        self.fields_grid = QGridLayout(self.fields_box)
        root.addWidget(self.fields_box)
        self.rows_title = plain_label()
        root.addWidget(self.rows_title)
        self.rows = QTableWidget()
        self.rows.setObjectName("creationRows")
        self.rows.setMinimumHeight(230)
        root.addWidget(self.rows)
        self.add_row_button = f.button("add_row", "creationAddRow", self.add_row)
        self.remove_row_button = f.button("remove_row", "creationRemoveRow", self.remove_row)
        f.row(root, self.add_row_button, self.remove_row_button)
        self.preview_button = f.button("preview", "creationPreview", self.preview)
        self.save_button = f.button("save_mod", "creationSaveMod", self.save, "primary")
        self.attach_button = f.button("attach", "creationAttach", self.attach)
        self.export_button = f.button("to_export", "creationSystemExport", lambda: self.panel.open_address("dd1://data.export"))
        f.row(root, self.preview_button, self.save_button, self.attach_button, self.export_button)
        self.status = plain_label()
        self.status.setObjectName("creationSystemStatus")
        root.addWidget(self.status)
        self.report = ReadOnlyText()
        self.report.setObjectName("creationSystemReport")
        self.report.setMinimumHeight(220)
        f.bind(self.report.setAccessibleName, "preview")
        root.addWidget(self.report)
        root.addStretch(1)
        self.fields = {}

    # ------------------------------------------------------------ form
    def spec(self):
        return RECIPE_BY_ID[self.recipe.currentData()]

    def state(self):
        return self.states[self.recipe.currentData()]

    def translate(self):
        self.form.translate()
        self.show_recipe(keep=True)

    def open_recipe(self, recipe_id):
        self.recipe.setCurrentIndex(list(RECIPE_BY_ID).index(recipe_id))
        self.show_recipe()

    def _widget(self, form, value, changed, name):
        """One input for a form field. ``changed(value)`` gets the raw value; the service checks it."""
        if form.kind == "choice":
            widget = SelectField()
            for choice in form.choices:
                widget.addItem(self.words(CHOICE_WORDS[form.key] + choice), choice)
            widget.setCurrentIndex(form.choices.index(value))
            widget.activated.connect(lambda *_: changed(widget.currentData()))
        elif form.kind == "check":
            widget = ChoiceField() if name.startswith("creationField") else QCheckBox()
            widget.setChecked(value)
            widget.toggled.connect(changed)
        else:
            widget = TextField()
            widget.setMaxLength(2000 if form.key == "text" else 200)
            widget.setText(str(value))
            widget.textEdited.connect(changed)
        widget.setObjectName(name)
        widget.setAccessibleName(self.words("c." + form.key))
        widget.setToolTip(self.words("c." + form.key))
        return widget

    def show_recipe(self, keep=False):
        spec, state = self.spec(), self.state()
        self.about.setText(self.words("about." + spec.recipe_id))
        self.rows_title.setText(self.words("rows." + spec.recipe_id))
        while self.fields_grid.count():
            widget = self.fields_grid.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        self.fields = {}
        for i, form in enumerate(spec.fields):
            put = lambda value, key=form.key: self._put(state["values"], key, value)
            self.fields[form.key] = widget = self._widget(form, state["values"][form.key], put, "creationField_" + form.key)
            self.fields_grid.addWidget(plain_label(self.words("c." + form.key), wrap=False), i // 2, i % 2 * 2)
            self.fields_grid.addWidget(widget, i // 2, i % 2 * 2 + 1)
        self.fields_box.setVisible(bool(spec.fields))
        self._show_rows()
        if keep:
            self.render()
        else:
            self.stale()

    def _show_rows(self, select=None):
        spec, state = self.spec(), self.state()
        self.rows.clear()
        self.rows.setColumnCount(len(spec.columns))
        self.rows.setRowCount(len(state["rows"]))
        self.rows.setHorizontalHeaderLabels([self.words("c." + c.key) for c in spec.columns])
        header = self.rows.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for c, form in enumerate(spec.columns):
            self.rows.setColumnWidth(c, {"choice": 170, "text": 150}.get(form.kind, 90))
        for r, row in enumerate(state["rows"]):
            for c, form in enumerate(spec.columns):
                put = lambda value, target=row, key=form.key: self._put(target, key, value)
                self.rows.setCellWidget(r, c, self._widget(form, row[form.key], put, f"creationRow{r}_{form.key}"))
        self.rows.verticalHeader().setDefaultSectionSize(ROW_HEIGHT)
        if state["rows"]:
            self.rows.setCurrentCell(len(state["rows"]) - 1 if select is None else select, 0)
        self.add_row_button.setEnabled(len(state["rows"]) < spec.max_rows)
        self.remove_row_button.setEnabled(len(state["rows"]) > spec.min_rows)

    def _put(self, target, key, value):
        target[key] = value
        self.stale()

    def add_row(self):
        state = self.state()
        at = self.rows.currentRow() + 1 if state["rows"] else 0
        state["rows"].insert(at, {c.key: c.default for c in self.spec().columns})
        self._show_rows(at)
        self.stale()

    def remove_row(self):
        rows, at = self.state()["rows"], self.rows.currentRow()
        if 0 <= at < len(rows):
            del rows[at]
            self._show_rows(min(at, len(rows) - 1))
            self.stale()

    # ------------------------------------------------------------ result
    def stale(self, *_):
        self.built = self.saved = self.message = None
        self.render()

    def _arguments(self):
        state = self.state()
        return self.spec().recipe_id, self.mod_id.text().strip(), self.mod_title.text().strip(), state["values"], state["rows"], self.panel.known

    def preview(self):
        self.built, self.saved = self.service.build(*self._arguments()), None
        self.message = ("ready" if self.built["ok"] else "blocked", {})
        self.render()

    def save(self):
        """approved_write into the app's own saved copies, only from this button."""
        answer = self.service.save_mod(*self._arguments())
        self.built = answer["built"]
        if answer["refused"]:
            self.message = ("refused", answer)
        else:
            self.saved = {"kind": "saved", "id": answer["workspace_id"]}
            self.message = ("mod_saved", {})
        self.render()

    def attach(self):
        view = self.panel.plan_view
        view.outputs = self.panel.mods()
        view.add_pieces(self.service.pieces_for(self.built, self.saved))
        self.message = ("attached", {"count": len(self.built["made"])})
        self.saved_attached = self.saved
        self.render()

    saved_attached = None

    def render(self):
        key, values = self.message or (None, {})
        self.status.setText("" if key is None else self.panel.refusal(values) if key == "refused" else self.words(key, **values))
        self.save_button.setEnabled(self.built is not None and self.built["ok"] and self.saved is None)
        self.attach_button.setEnabled(self.saved is not None and self.saved != self.saved_attached)
        self.export_button.setEnabled(self.saved is not None)
        if self.built is None:
            self.report.setPlainText(self.words("preview_first"))
            return
        lines = []
        for level in ("error", "warning", "info"):
            for f in self.built["findings"]:
                if f["level"] == level:
                    text = f["detail"] if not f["code"] else self.words("b." + f["code"]) + (f" ({f['detail']})" if f["detail"] else "")
                    lines.append(f"[{self.words('level_' + level)}] {text}")
        lines += [self.words("add_picture", path=p) for p in self.built["resources"]] if self.built["ok"] else []
        for file in self.built["files"]:
            lines += ["", f"── {file['path']}", file["content"].rstrip()]
        self.report.setPlainText("\n".join(lines))
