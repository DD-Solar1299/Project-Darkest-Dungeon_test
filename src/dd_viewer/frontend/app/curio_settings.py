"""Curio settings page: change a curio or make a new one, written as a new mod folder.

The form only builds an edit; ``CurioModService`` plans, checks and writes it. "Make" is the
approved_write step: it runs only from that button and never touches a registered source.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCompleter, QFileDialog, QGridLayout, QHBoxLayout, QHeaderView, QLineEdit,
    QStyledItemDelegate, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from dd_viewer.frontend.app.br_compat_bar import report_content
from dd_viewer.frontend.components.primitives import ActionButton, ReadOnlyText, SegmentChoice, SelectField, TextField, label as plain_label
from dd_viewer.modules import app_context, load
from dd_viewer.shared.models import curio as m

SERVICE = "dd_viewer.backend.services.modding.curio_mod:create"
FIELDS = ("id", "prefix", "title", "alignment", "tags", "sprite", "name_ko", "name_en", "desc_ko", "desc_en")
NEW_ONLY = ("id", "sprite")
OUTCOME_COLUMNS = ("result 1", "weight 1", "result 2", "weight 2", "result 3", "weight 3")


class _Suggest(QStyledItemDelegate):
    """Cell editor with the known values for that cell; any text stays allowed and is checked later."""

    def __init__(self, page, table):
        super().__init__(table)
        self.page = page

    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        values = self.page.suggestions(self.parent(), index.row(), index.column())
        if values:
            completer = QCompleter(sorted(values), editor)
            completer.setFilterMode(Qt.MatchFlag.MatchContains)
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            editor.setCompleter(completer)
        return editor


class CurioSettings(QWidget):
    def __init__(self, panel):
        super().__init__()
        self.setObjectName("curioSettings")
        self.panel = panel
        self.service = load(SERVICE)(tuple(app_context().protected_roots))
        self.source, self.filling = None, False
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.intro = plain_label()
        root.addWidget(self.intro)
        self.mode = SegmentChoice()
        self.mode.setObjectName("curioMode")
        self.mode.addItem("", "edit")
        self.mode.addItem("", "new")
        self.mode.currentIndexChanged.connect(self.mode_changed)
        root.addWidget(self.mode)
        grid, self.fields, self.labels = QGridLayout(), {}, {}
        for i, key in enumerate(FIELDS):
            self.labels[key] = plain_label(wrap=False)
            field = TextField()
            field.setObjectName("curioField_" + key)
            field.textChanged.connect(self.changed)
            self.fields[key] = field
            grid.addWidget(self.labels[key], i // 2, 2 * (i % 2))
            grid.addWidget(field, i // 2, 2 * (i % 2) + 1)
            grid.setColumnStretch(2 * (i % 2) + 1, 1)
        root.addLayout(grid)
        self.results_label, self.results = plain_label(), self._table("curioEditResults", 9)
        self.items_label, self.items = plain_label(), self._table("curioEditItems", 8)
        self.row_buttons = {}
        for title, table in ((self.results_label, self.results), (self.items_label, self.items)):
            root.addWidget(title)
            root.addWidget(table)
            row = QHBoxLayout()
            for action, slot in (("add", self.add_row), ("remove", self.remove_row)):
                button = ActionButton()
                button.setObjectName(f"{table.objectName()}_{action}")
                button.clicked.connect(lambda checked=False, s=slot, t=table: s(t))
                self.row_buttons[(table, action)] = button
                row.addWidget(button)
            row.addStretch(1)
            root.addLayout(row)
        row = QHBoxLayout()
        self.check_button, self.revert_button = ActionButton(), ActionButton()
        self.check_button.setObjectName("curioCheck")
        self.check_button.clicked.connect(self.check)
        self.revert_button.setObjectName("curioRevert")
        self.revert_button.clicked.connect(lambda: self.panel.reload_settings())
        row.addWidget(self.check_button)
        row.addWidget(self.revert_button)
        row.addStretch(1)
        root.addLayout(row)
        self.report = ReadOnlyText()
        self.report.setObjectName("curioReport")
        self.report.setMinimumHeight(170)
        root.addWidget(self.report)
        row = QHBoxLayout()
        self.output_label, self.output = plain_label(wrap=False), TextField()
        self.output.setObjectName("curioOutput")
        self.output.textChanged.connect(self.update_buttons)
        self.browse_button, self.make_button = ActionButton(), ActionButton(role="primary")
        self.browse_button.clicked.connect(self.browse)
        self.make_button.setObjectName("curioMake")
        self.make_button.clicked.connect(self.make)
        row.addWidget(self.output_label)
        row.addWidget(self.output, 1)
        row.addWidget(self.browse_button)
        row.addWidget(self.make_button)
        root.addLayout(row)
        self.status = plain_label()
        self.status.setObjectName("curioMakeStatus")
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        root.addWidget(self.status)
        root.addStretch(1)
        self.update_buttons()

    def _table(self, name, columns):
        table = QTableWidget(0, columns)
        table.setObjectName(name)
        table.verticalHeader().setVisible(False)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        table.setItemDelegate(_Suggest(self, table))
        table.setMinimumHeight(190)
        table.itemChanged.connect(self.changed)
        return table

    def ui(self, key, **values):
        return self.panel.ui(key, **values)

    def translate(self):
        self.intro.setText(self.ui("alpha.curio.set.intro"))
        self.mode.setItemText(0, self.ui("alpha.curio.set.mode_edit"))
        self.mode.setItemText(1, self.ui("alpha.curio.set.mode_new"))
        for key in FIELDS:
            text = self.ui("alpha.curio.set.field." + key)
            self.labels[key].setText(text)
            self.fields[key].setAccessibleName(text)
        self.results_label.setText(self.ui("alpha.curio.set.results"))
        self.items_label.setText(self.ui("alpha.curio.set.items"))
        outcomes = [self.ui("alpha.curio.set." + c.split()[0], number=c.split()[1]) for c in OUTCOME_COLUMNS]
        self.results.setHorizontalHeaderLabels([self.ui("alpha.curio.col." + c) for c in ("kind", "weight", "share")] + outcomes)
        self.items.setHorizontalHeaderLabels([self.ui("alpha.curio.col." + c) for c in ("item", "kind")] + outcomes)
        for (_, action), button in self.row_buttons.items():
            button.setText(self.ui("alpha.curio.set.row_" + action))
        self.check_button.setText(self.ui("alpha.curio.set.check"))
        self.revert_button.setText(self.ui("alpha.curio.set.revert"))
        self.output_label.setText(self.ui("alpha.curio.set.output"))
        self.browse_button.setText(self.ui("alpha.curio.set.browse"))
        self.make_button.setText(self.ui("alpha.curio.set.make"))

    # -- form -------------------------------------------------------------
    def set_source(self, source):
        self.source = source
        self.fill()

    def fill(self):
        """Show the source block as it is written."""
        self.filling = True
        edit = self.service.start(self.source) if self.source is not None else None
        for field in self.fields.values():
            field.clear()
        for table in (self.results, self.items):
            table.setRowCount(0)
        if edit is not None:
            for key in ("prefix", "title", "alignment", "sprite", "id"):
                self.fields[key].setText(edit[key])
            self.fields["tags"].setText(", ".join(edit["tags"]))
            for r in edit["results"]:
                self._append(self.results, (r["kind"], r["weight"], "", *(x for o in r["outcomes"] for x in o)))
            for r in edit["items"]:
                self._append(self.items, (r["item"], r["kind"], *(x for o in r["outcomes"] for x in o)))
            for table in (self.results, self.items):
                for c in range(table.columnCount()):
                    table.setColumnWidth(c, 130 if c >= 2 and (c - table.columnCount()) % 2 == 0 else 95)
        self.filling = False
        self.mode_changed()

    def _append(self, table, values):
        row = table.rowCount()
        table.insertRow(row)
        for column in range(table.columnCount()):
            item = QTableWidgetItem(values[column] if column < len(values) else "")
            if table is self.results and column == 2:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(row, column, item)

    def add_row(self, table):
        self._append(table, ())
        table.setCurrentCell(table.rowCount() - 1, 0)

    def remove_row(self, table):
        if table.currentRow() >= 0:
            table.removeRow(table.currentRow())
            self.changed()

    def mode_changed(self, *_):
        new = self.mode.currentData() == "new"
        for key in NEW_ONLY:
            self.fields[key].setEnabled(new)
        if self.source is not None and not self.filling:
            self.filling = True
            curio_id = self.source.data_id + ("_new" if new else "")
            if new and self.fields["id"].text() == self.source.data_id or not new:
                self.fields["id"].setText(curio_id)
                self.fields["prefix"].setText(("my_" + curio_id)[:64])
            self.filling = False
        self.changed()

    def changed(self, *_):
        if self.filling:
            return
        self.filling = True
        weights = [w for w in (self._cell(self.results, r, 1) for r in range(self.results.rowCount())) if w]
        for row in range(self.results.rowCount()):
            weight, item = self._cell(self.results, row, 1), self.results.item(row, 2)
            if item is not None:
                item.setText(m.share_text(m.share(weight, weights)) if weight else "")
        self.filling = False
        self.report.setPlainText("")
        self.status.setText("")
        self.update_buttons()

    @staticmethod
    def _cell(table, row, column):
        item = table.item(row, column)
        return item.text().strip() if item is not None else ""

    def _outcomes(self, table, row, first):
        values = [(self._cell(table, row, c), self._cell(table, row, c + 1)) for c in range(first, first + 6, 2)]
        return [list(v) for v in values if any(v)]

    def edit(self):
        text = {k: f.text().strip() for k, f in self.fields.items()}
        return {"mode": self.mode.currentData(), "id": text["id"], "prefix": text["prefix"], "title": text["title"],
            "alignment": text["alignment"], "sprite": text["sprite"], "tags": [t.strip() for t in text["tags"].split(",") if t.strip()],
            "names": {"koreana": text["name_ko"], "english": text["name_en"]},
            "descriptions": {"koreana": text["desc_ko"], "english": text["desc_en"]},
            "results": [{"kind": self._cell(self.results, r, 0), "weight": self._cell(self.results, r, 1),
                "outcomes": self._outcomes(self.results, r, 3)} for r in range(self.results.rowCount())],
            "items": [{"item": self._cell(self.items, r, 0), "kind": self._cell(self.items, r, 1),
                "outcomes": self._outcomes(self.items, r, 2)} for r in range(self.items.rowCount())]}

    def suggestions(self, table, row, column):
        if self.source is None:
            return ()
        kind_column = 0 if table is self.results else 1
        if table is self.items and column == 0:
            return self.source.items
        if column == kind_column:
            return m.RESULT_KINDS
        first = 3 if table is self.results else 2
        if column < first or (column - first) % 2:
            return ()
        return {"Loot": (*m.LOOT_WORDS, *self.source.loot_tables), "Quirk": (*m.QUIRK_WORDS, *self.source.quirks),
            "Disease": (*m.DISEASE_WORDS, *self.source.diseases), "Effect": self.source.effects,
            "Purge": m.QUIRK_WORDS}.get(self._cell(table, row, kind_column), ())

    # -- commands -------------------------------------------------------------
    def update_buttons(self, *_):
        ready = self.source is not None
        for widget in (self.mode, self.results, self.items, self.check_button, self.revert_button, *self.row_buttons.values()):
            widget.setEnabled(ready)
        self.make_button.setEnabled(ready and bool(self.output.text().strip()))

    def place_text(self, place):
        """"Loot · weight 1" with the column name in the UI language."""
        head, _, column = place.rpartition(" · ")
        name, _, number = column.partition(" ")
        return (head + " · " if head else "") + f"{self.ui('alpha.curio.place.' + name)} {number}".strip()

    def show_plan(self, plan):
        lines = [f"[{self.ui('alpha.curio.set.level_' + level)}] " + self.ui("alpha.curio.find." + code, detail=detail)
            for level, code, detail in plan.findings]
        if plan.changes:
            lines += ["", self.ui("alpha.curio.set.changes")]
            lines += [f"  {self.place_text(place)}: {before or '∅'} → {after or '∅'}" for place, before, after in plan.changes]
        if plan.files:
            lines += ["", self.ui("alpha.curio.set.files"), *("  " + f.path for f in plan.files)]
        self.report.setPlainText("\n".join(lines))

    def check(self):
        if self.source is None:
            return None
        plan = self.service.plan(self.source, self.edit())
        self.show_plan(plan)
        report_content(self.panel.shell, plan.files)
        self.status.setText(self.ui("alpha.curio.set.ok" if plan.ok else "alpha.curio.set.has_errors"))
        return plan

    def browse(self):
        path = QFileDialog.getExistingDirectory(self, self.output_label.text())
        if path:
            self.output.setText(path)

    def make(self):
        """approved_write: only from this button press."""
        made = self.service.write(self.source, self.edit(), self.output.text().strip())
        self.show_plan(made["plan"])
        if made["refused"]:
            self.status.setText(self.ui("alpha.curio.set.not_made", reason=self.ui("alpha.curio.refused." + made["refused"])))
            return None
        self.status.setText(self.ui("alpha.curio.set.made", path=made["result"]["destination"], count=len(made["result"]["written"])))
        return made["result"]
