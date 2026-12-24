"""Tools > Black Reliquary conversion (tools.br_convert): pick a mod, see what must change, make the copy.

Screen only: every action calls a mod.br command. The mod and both game folders are only read; the copy
is written to a new folder when the user presses Make and confirms.
"""
from pathlib import Path

from PySide6.QtCore import QSignalBlocker, QThreadPool, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QGridLayout, QHBoxLayout, QHeaderView, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget)

from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.br_convert import REMOVE, ROUTE
from dd_viewer.shared.models.identity import SourceType

MAX_LINES = 12
COLUMNS = ("kind", "id", "to", "why", "used")
ANY = ("quirk", "disease")                         # taking these out leaves "any quirk", not nothing
BUTTONS = {"pick_source": "pick_mod", "reload": "load_sources", "pick_br": "pick_reliquary", "pick_dd1": "pick_original",
           "check": "check", "make": "make", "open_folder": "open_folder", "apply": "apply_choice",
           "pick_target": "pick_folder", "default_target": "default_folder"}


class BrConvertPanel(QWidget):
    _done = Signal(object, object)  # (result, error) from the worker thread

    def __init__(self, shell, service):
        super().__init__()
        self.setObjectName("brConvertPanel")
        self.shell, self.service = shell, service
        self.plan = self.asked = self.job = self.folder = None
        self.games = {"br": None, "dd1": None}
        self.picked = set()                        # game folders the user chose; the rest is found again
        self.choices = {}                          # changed in this visit; None goes back to automatic
        self.destination = None                    # None = app data exports folder
        self.message = None
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self.finished)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.labels, self.buttons = {}, {}
        for key, slot in BUTTONS.items():
            self.buttons[key] = button = ActionButton(role="primary" if key == "make" else None)
            button.setObjectName("br_" + key)
            button.clicked.connect(lambda *_, slot=slot: getattr(self, slot)())
        for key in ("intro", "safe_note", "rights_note", "step1"):
            root.addWidget(self._label(key))
        self.source = self._select("brSource")
        self.source.activated.connect(self.invalidate)
        self._row(root, self.source, "pick_source", "reload")
        root.addWidget(self._label("step2"))
        grid = QGridLayout()
        self.folders = {}
        for i, key in enumerate(("br", "dd1")):
            self.folders[key] = plain_label()
            self.folders[key].setObjectName("brFolder_" + key)
            grid.addWidget(self._label(key, False), i, 0)
            grid.addWidget(self.folders[key], i, 1)
            grid.addWidget(self.buttons["pick_" + key], i, 2)
        self.title = TextField()
        self.title.setObjectName("brTitle")
        self.title.setMaxLength(80)
        self.title.textChanged.connect(self.invalidate)
        grid.addWidget(self._label("title", False), 2, 0)
        grid.addWidget(self.title, 2, 1, 1, 2)
        grid.setColumnStretch(1, 1)
        root.addLayout(grid)
        self.art = ChoiceField()
        self.art.setObjectName("brBorrowArt")
        self.art.toggled.connect(self.invalidate)
        root.addWidget(self.art)
        root.addWidget(self._label("art_hint"))
        root.addWidget(self._label("step3"))
        self._row(root, None, "check", "make", "open_folder")
        self.target = plain_label()
        self._row(root, self.target, "pick_target", "default_target")
        self.status = plain_label()
        self.status.setObjectName("brStatus")
        root.addWidget(self.status)
        self.table_title = self._label("references")
        root.addWidget(self.table_title)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setObjectName("brReferences")
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        for i in range(len(COLUMNS)):
            self.table.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents if i in (0, 4) else QHeaderView.ResizeMode.Stretch)
        self.table.setMinimumHeight(180)
        self.table.currentCellChanged.connect(lambda *_: self.show_choice())
        root.addWidget(self.table)
        self.choice = self._select("brChoice")
        self._row(root, self.choice, "apply")
        self.report = ReadOnlyText()
        self.report.setObjectName("brReport")
        self.report.setMinimumHeight(260)
        root.addWidget(self.report)
        root.addStretch(1)
        self.translate()
        self.hide()

    def _label(self, key, wrap=True):
        self.labels[key] = plain_label(wrap=wrap)
        return self.labels[key]

    @staticmethod
    def _select(name):
        field = SelectField()
        field.setObjectName(name)
        field.setSizeAdjustPolicy(SelectField.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        return field

    def _row(self, root, wide, *keys):
        row = QHBoxLayout()
        if wide is not None:
            row.addWidget(wide, 1)
        for key in keys:
            row.addWidget(self.buttons[key])
        if wide is None:
            row.addStretch(1)
        root.addLayout(row)

    # ------------------------------------------------------------ text
    def words(self, key, **values):
        text = self.shell.ui("alpha.brconvert." + key)
        return text.format(**values) if values else text

    def translate(self):
        for key, widget in self.labels.items():
            widget.setText(self.words(key))
        for key, button in self.buttons.items():
            button.setText(self.words(key))
            button.setAccessibleName(button.text() if not key.startswith("pick_") else self.words("name_" + key))
        self.art.setText(self.words("art"))
        self.art.setAccessibleName(self.art.text())
        self.table.setHorizontalHeaderLabels([self.words("column_" + c) for c in COLUMNS])
        for key, widget in (("step1", self.source), ("title", self.title), ("references", self.table), ("choice", self.choice)):
            widget.setAccessibleName(self.words(key))
        self.load_sources()
        self.show_references()
        self.render()

    def say(self, key=None, **values):
        self.message = (key, values) if key else None
        self.render()

    def refusal(self, code, detail=""):
        key = "alpha.brconvert.refused_" + code
        text = self.shell.ui(key)
        return (text if text != key else self.words("refused_other")) + (f" ({detail})" if detail else "")

    def render(self):
        for key, widget in self.folders.items():
            widget.setText(self.games[key] or self.words("none_" + key))
        self.target.setText(self.words("target", folder=self.destination or self.words("target_default")))
        key, values = self.message or (None, {})
        if key is None:
            self.status.clear()
        elif "refused" in values:
            self.status.setText(self.words(key, reason=self.refusal(*values["refused"])))
        else:
            self.status.setText(self.words(key, **values))
        self.report.setPlainText("\n".join(self.lines()))
        self.update_buttons()

    def _paths(self, paths):
        yield from ("    " + p for p in paths[:MAX_LINES])
        if len(paths) > MAX_LINES:
            yield "    " + self.words("more", count=len(paths) - MAX_LINES)

    def lines(self):
        plan = self.plan
        if plan is None:
            return
        yield self.words("summary", files=plan["files"], changed=len(plan["changed"]), merged=len(plan["merged"]),
                         size=f"{plan['size'] / 1048576:.1f}")
        if plan["before"]:
            yield self.words("before_changed" if plan["before"]["mod_changed"] else "before_same",
                             made_at=plan["before"]["made_at"][:16].replace("T", " "))
        yield ""
        for level in ("error", "warning", "info"):
            for f in plan["findings"]:
                if f["level"] == level:
                    yield f"[{self.words('level_' + level)}] {self.words('found_' + f['code'], count=f['count'])}"
                    yield from self._paths(f["paths"])
        if plan["changed"]:
            yield ""
            yield self.words("list_changed", count=len(plan["changed"]))
            yield from self._paths(plan["changed"])

    # ------------------------------------------------------------ missing references
    def show_references(self):
        rows = self.plan["references"] if self.plan else []
        keep = self.table.currentRow()
        with QSignalBlocker(self.table):
            self.table.setRowCount(len(rows))
            for i, r in enumerate(rows):
                to = self.words("taken_out") if r["to"] is None else self.words("any_" + r["to"]) if r["by"] == "any" else r["to"]
                for c, text in enumerate((self.words("kind_" + r["kind"]), r["id"], to, self.words("by_" + r["by"]), str(len(r["files"])))):
                    item = QTableWidgetItem(text)
                    item.setToolTip("\n".join(r["files"][:MAX_LINES]) if c == 4 else text)
                    self.table.setItem(i, c, item)
            if rows:
                self.table.selectRow(min(max(keep, 0), len(rows) - 1))
        self.show_choice()

    def reference(self):
        rows, at = self.plan["references"] if self.plan else [], self.table.currentRow()
        return rows[at] if 0 <= at < len(rows) else None

    def show_choice(self):
        r = self.reference()
        self.choice.clear()
        if r is not None:
            self.choice.addItem(self.words("choice_auto"), None)
            self.choice.addItem(self.words("choice_any" if r["kind"] in ANY else "choice_remove"), REMOVE)
            for name in self.plan["options"].get(r["kind"], ()):
                self.choice.addItem(name, name)
            if r["by"] == "user":
                self.choice.setCurrentIndex(max(self.choice.findData(r["to"] or REMOVE), 0))
        self.update_buttons()

    def apply_choice(self):
        """Remember what to put in place of the selected ID and check again."""
        r = self.reference()
        if r is not None:
            self.choices[f"{r['kind']} {r['id']}"] = self.choice.currentData()
            self.check()

    # ------------------------------------------------------------ inputs
    def show_route(self, route):
        self.setVisible(route == ROUTE)
        if route == ROUTE:
            self.load_sources()

    def open_params(self, route, params):
        """dd1://tools.br_convert?mod=<source id> picks that mod and checks it (Mod Manager sends it)."""
        wanted = (dict(params).get("mod") or "").lower()
        found = [r for r in self.registered() if len(wanted) >= 8 and str(r.ref.source_id).startswith(wanted)
                 and r.ref.source_type is not SourceType.BASE_GAME]
        if len(found) != 1 or self.job is not None:
            return False
        self.load_sources()
        self.source.setCurrentIndex(self.source.findData(found[0].path))
        self.invalidate()
        if self.games["br"]:
            self.check()
        return True

    def registered(self):
        panel = getattr(self.shell, "read_panel", None)
        # Every registered game counts here, not only the one the screens show.
        return tuple(getattr(panel, "all_rows", panel.rows)) if panel is not None else ()

    def load_sources(self):
        """Registered mods and games; what the user picked stays."""
        if self.job is not None:
            return
        rows = [(self.words("source_none"), None)]
        rows += [(self.words("source_registered", title=Path(r.path).name), r.path)
                 for r in self.registered() if r.ref.source_type is not SourceType.BASE_GAME]
        current = self.source.currentData()
        if current is not None and current not in [data for _, data in rows]:
            rows.append((self.words("source_folder", title=Path(current).name), current))
        self.source.clear()
        for text, data in rows:
            self.source.addItem(text, data)
        self.source.setCurrentIndex(max(self.source.findData(current), 0) if current else 0)
        before = dict(self.games)
        self.games.update(self.find_games())
        if self.source.currentData() != current or self.games != before:
            self.invalidate()
        self.render()

    def find_games(self):
        """The two game folders: what the user picked, else what is registered or beside it in Steam."""
        found = self.service.games([r.path for r in self.registered()])
        return {k: self.games[k] if k in self.picked else v for k, v in found.items()}

    def _pick(self, key):
        return QFileDialog.getExistingDirectory(self, self.words("name_" + key))

    def pick_mod(self):
        path = self._pick("pick_source")
        if path:
            if self.source.findData(path) < 0:
                self.source.addItem(self.words("source_folder", title=Path(path).name), path)
            self.source.setCurrentIndex(self.source.findData(path))
            self.invalidate()

    def _pick_game(self, key):
        path = self._pick("pick_" + key)
        if path:
            self.games[key] = path
            self.picked.add(key)
            self.invalidate()

    def pick_reliquary(self):
        self._pick_game("br")

    def pick_original(self):
        self._pick_game("dd1")

    def invalidate(self, *_):
        """An input changed: the old check no longer counts."""
        if self.job is None:
            self.plan = self.folder = None
            self.show_references()
            self.say()

    def options(self):
        return {**self.games, "title": self.title.text(), "choices": dict(self.choices), "borrow_art": self.art.isChecked()}

    # ------------------------------------------------------------ commands
    def start(self, call, finish, busy):
        """Run one command off the UI thread; large mods take a while to read."""
        if self.job is not None:
            return
        self.job = finish
        self.say(busy)

        def run():
            try:
                result, error = call(), None
            except Exception as exc:  # shown to the user; a worker must never end silently
                result, error = None, exc
            self._done.emit(result, error)
        self.pool.start(run)

    def finished(self, result, error):
        finish, self.job = self.job, None
        if error is not None:
            self.say("not_done", refused=("unreadable", str(error)))
        else:
            finish(result)
        self.update_buttons()

    def check(self):
        source, options = self.source.currentData(), self.options()
        self.asked = (source, options)
        self.folder = None
        self.start(lambda: self.service.plan(source, **options), self.checked, "checking")

    def checked(self, answer):
        self.plan = answer["plan"]
        self.show_references()
        if answer["refused"]:
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
        else:
            self.say("ready" if self.plan["ok"] else "blocked")

    def make(self):
        """approved_write: only from this button, only the checked result, only after the question."""
        if self.plan is None or not self.plan["ok"] or not confirm(self, self.words("confirm_title"),
                self.words("confirm", title=self.plan["title"], changed=len(self.plan["changed"]), left_out=len(self.plan["left_out"]))):
            return
        source, options = self.asked
        digest, target = self.plan["digest"], self.destination
        roots = tuple(r.path for r in self.registered())
        self.start(lambda: self.service.write(source, digest, accepted=True, destination=target,
                                              forbidden=roots, **options), self.made, "making")

    def made(self, answer):
        if answer["refused"]:
            if answer["refused"] == "changed_since_preview":
                self.plan = None
                self.show_references()
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.folder = answer["folder"]
        self.say("made", folder=answer["folder"], name=answer["name"])

    # ------------------------------------------------------------ output folder
    def pick_folder(self):
        path = self._pick("pick_target")
        if path:
            self.destination = path
            self.render()

    def default_folder(self):
        self.destination = None
        self.render()

    def open_folder(self):
        if self.folder:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder))

    def update_buttons(self):
        idle = self.job is None
        for w in (self.source, self.title, self.art, self.choice, self.table, *self.buttons.values()):
            w.setEnabled(idle)
        chosen = self.reference() is not None
        for key, ready in (("check", self.source.currentData() is not None and self.games["br"] is not None),
                           ("make", self.plan is not None and self.plan["ok"] and self.folder is None), ("apply", chosen),
                           ("open_folder", self.folder is not None), ("default_target", self.destination is not None)):
            self.buttons[key].setEnabled(idle and ready)
        self.choice.setEnabled(idle and chosen)
