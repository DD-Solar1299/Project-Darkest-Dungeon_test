"""System tab of System & Overhaul Creation: pick a recipe, fill the form, save the files as a mod."""
from collections.abc import Mapping

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QGridLayout, QGroupBox, QHeaderView, QScrollArea, QTableWidget, QVBoxLayout, QWidget

from dd_viewer.frontend.app.br_compat_bar import report_content
from dd_viewer.frontend.app.creation_map_view import MapView
from dd_viewer.frontend.components.primitives import ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.creation import MAP_HALLS, RECIPE_BY_ID, RECIPES

# Wording of the choices of a form field, when it is not the plain list for that field name.
CHOICE_WORDS = {"stat": "stat.", "stat2": "stat.", "condition": "rule.", "action": "act.", "carrier": "carrier.", "tone": "tone.",
                "ending": "ending.", "sort": "sort.", "skill_buff": "stat.", "room": "room.", "right": "hall.", "up": "hall.", "form": "form."}
ROW_HEIGHT = 48                             # an input with its padding, without cutting Korean letters


def input_widget(words, form, value, changed, name, samples=None, hero=None):
    """One input for a form field. ``changed(value)`` gets the raw value; the service checks it.
    ``hero`` narrows a list of hero skills to those of one hero."""
    if form.kind in ("choice", "sample"):
        widget = SelectField()
        if form.kind == "choice":
            for choice in form.choices:
                widget.addItem(words(CHOICE_WORDS[form.key] + choice), choice)
        else:
            records = (samples or {}).get(form.choices[0]) or {}
            own = f"{hero}/" if hero and form.choices[0] == "hero_skill" else ""
            ids = sorted(i for i in records if i.startswith(own))
            widget.addItem(words("sample_pick" if ids else "sample_none"), "")
            for ident in ids if value in ids or not value else [value, *ids]:       # a missing one stays visible
                record = records.get(ident)
                title = record.get("name", "") if isinstance(record, Mapping) else ""
                widget.addItem(f"{title} ({ident.removeprefix(own)})" if title else ident.removeprefix(own), ident)
        widget.setCurrentIndex(max(0, widget.findData(value)))
        widget.activated.connect(lambda *_: changed(widget.currentData()))
    elif form.kind == "check":
        widget = QCheckBox()
        widget.setChecked(bool(value))
        widget.toggled.connect(changed)
    else:
        widget = TextField()
        widget.setMaxLength(2000 if form.key == "text" else 200)
        widget.setText(str(value))
        widget.setCursorPosition(0)                 # a long text shows its start
        if form.kind == "keep":
            widget.setPlaceholderText(words("keep"))
        widget.textEdited.connect(changed)
    widget.setObjectName(name)
    widget.setAccessibleName(words("c." + form.key))
    widget.setToolTip(words("c." + form.key))
    return widget


def findings_text(words, built):
    """The report of a build: findings by level, pictures to add, then every file."""
    lines = []
    for level in ("error", "warning", "info"):
        for f in built["findings"]:
            if f["level"] == level:
                text = f["detail"] if not f["code"] else words("b." + f["code"]) + (f" ({f['detail']})" if f["detail"] else "")
                lines.append(f"[{words('level_' + level)}] {text}")
    lines += [words("add_picture", path=p) for p in built["resources"]] if built["ok"] else []
    for file in built["files"]:
        lines += ["", f"── {file['path']}", file["content"].rstrip()]
    return "\n".join(lines)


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
        self.map = MapView(panel.words)
        self.map.room_clicked.connect(self.map_room)
        self.map.hall_clicked.connect(self.map_hall)
        self.map_hint = f.label("map_hint")
        root.addWidget(self.map_hint)
        self.map_area = QScrollArea()
        self.map_area.setWidget(self.map)
        self.map_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root.addWidget(self.map_area)
        self.rows_title = plain_label()
        root.addWidget(self.rows_title)
        self.rows = QTableWidget()
        self.rows.setObjectName("creationRows")
        self.rows.setMinimumHeight(230)
        self.rows.currentCellChanged.connect(lambda *_: self.draw_map())
        root.addWidget(self.rows)
        self.add_row_button = f.button("add_row", "creationAddRow", lambda *_: self.add_row())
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

    def open_form(self, recipe_id, values, rows):
        """Fill the form, for example from an accepted AI answer. Nothing is made until Preview and Save."""
        spec = RECIPE_BY_ID[recipe_id]
        self.states[recipe_id] = {"values": {f.key: self._fitting(f, values.get(f.key, f.default)) for f in spec.fields},
                                  "rows": [{c.key: self._fitting(c, r.get(c.key, c.default)) for c in spec.columns} for r in rows]}
        self.open_recipe(recipe_id)

    @staticmethod
    def _fitting(form, value):
        """A value the input can show; others stay as typed text and the check names them."""
        if form.kind == "choice":
            return value if value in form.choices else form.default
        return value if isinstance(value, bool) == (form.kind == "check") else form.default

    def data_changed(self):
        self.show_recipe()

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
            if form.key == "hero":
                put = self.hero_picked
            self.fields[form.key] = widget = input_widget(self.words, form, state["values"][form.key], put, "creationField_" + form.key, self.panel.samples, state["values"].get("hero"))
            self.fields_grid.addWidget(plain_label(self.words("c." + form.key), wrap=False), i // 2, i % 2 * 2)
            self.fields_grid.addWidget(widget, i // 2, i % 2 * 2 + 1)
        self.fields_box.setVisible(bool(spec.fields))
        for widget in (self.map_hint, self.map_area):
            widget.setVisible(spec.recipe_id == "map")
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
            self.rows.setColumnWidth(c, {"choice": 170, "sample": 230, "text": 250 if form.key == "monsters" else 150}.get(form.kind, 90))
        for r, row in enumerate(state["rows"]):
            for c, form in enumerate(spec.columns):
                put = lambda value, target=row, key=form.key: self._put(target, key, value)
                self.rows.setCellWidget(r, c, input_widget(self.words, form, row[form.key], put, f"creationRow{r}_{form.key}", self.panel.samples, state["values"].get("hero")))
        self.rows.verticalHeader().setDefaultSectionSize(ROW_HEIGHT)
        if state["rows"]:
            self.rows.setCurrentCell(len(state["rows"]) - 1 if select is None else select, 0)
        self.add_row_button.setEnabled(len(state["rows"]) < spec.max_rows)
        self.remove_row_button.setEnabled(len(state["rows"]) > spec.min_rows)

    def _put(self, target, key, value):
        target[key] = value
        self.stale()

    def hero_picked(self, hero):
        """Skills belong to a hero, so the ones chosen for another are cleared."""
        state, spec = self.state(), self.spec()
        for forms, targets in ((spec.fields, [state["values"]]), (spec.columns, state["rows"])):
            for form in forms:
                if form.choices == ("hero_skill",):
                    for target in targets:
                        target[form.key] = ""
        state["values"]["hero"] = hero
        self.show_recipe()

    # -- map picture
    def draw_map(self):
        if self.spec().recipe_id == "map":
            state = self.state()
            self.map.show_rows(state["rows"], state["values"]["start"], self.rows.currentRow())
            self.map_area.setFixedHeight(self.map.height() + self.map_area.horizontalScrollBar().sizeHint().height() + 2 * self.map_area.frameWidth())

    def map_room(self, x, y):
        """Selects the room of a place, or adds one there."""
        rows = self.state()["rows"]
        at = next((i for i, row in enumerate(rows) if (str(row["x"]).strip(), str(row["y"]).strip()) == (str(x), str(y))), None)
        if at is not None:
            self.rows.setCurrentCell(at, 0)
        elif len(rows) < self.spec().max_rows:
            self.add_row(len(rows), x=x, y=y)

    def map_hall(self, x, y, way):
        """The next kind of hall between two rooms, starting over after the last."""
        rows = self.state()["rows"]
        at = next(i for i, row in enumerate(rows) if (int(row["x"]), int(row["y"])) == (x, y))
        rows[at][way] = MAP_HALLS[(MAP_HALLS.index(rows[at][way]) + 1) % len(MAP_HALLS)]
        self._show_rows(at)
        self.stale()

    def add_row(self, at=None, **values):
        state = self.state()
        if at is None:
            at = self.rows.currentRow() + 1 if state["rows"] else 0
        state["rows"].insert(at, {**{c.key: c.default for c in self.spec().columns}, **values})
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
        self.draw_map()
        self.render()

    def _arguments(self):
        state = self.state()
        return self.spec().recipe_id, self.mod_id.text().strip(), self.mod_title.text().strip(), state["values"], state["rows"], self.panel.known, self.panel.samples

    def preview(self):
        self.built, self.saved = self.service.build(*self._arguments()), None
        self.message = ("ready" if self.built["ok"] else "blocked", {})
        report_content(self.panel.shell, self.built["files"])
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
        self.report.setPlainText(findings_text(self.words, self.built))
