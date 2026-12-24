"""Supplement mod (experimental): list what Black Reliquary lacks, pick, check, make.

Screen only: mod.br.missing, mod.br.supplement_plan and, after the question, mod.br.supplement_write.
"""
from PySide6.QtCore import QSignalBlocker, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QAbstractItemView, QHBoxLayout, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from dd_viewer.frontend.app.br_compat_bar import Worker
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label

KINDS = ("quirk", "disease", "curio_type", "curio", "monster", "trinket")
MAX_LINES = 12
BUTTONS = {"find": "find", "trial": "pick_trial", "all": "pick_shown", "none": "pick_none", "check": "check", "make": "make", "open": "open_folder"}


class BrSupplementPanel(QWidget):
    def __init__(self, shell, service, convert):
        """``convert``: the conversion page beside this one; both use its game folders."""
        super().__init__()
        self.setObjectName("brSupplementPanel")
        self.shell, self.service, self.convert = shell, service, convert
        self.rows, self.trial, self.asked = [], [], []
        self.picked = set()
        self.plan = self.options = self.folder = self.message = None
        self.worker = Worker(self)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.labels, self.buttons = {}, {}
        for key, slot in BUTTONS.items():
            self.buttons[key] = button = ActionButton(role="primary" if key == "make" else None)
            button.setObjectName("brSupplement_" + key)
            button.clicked.connect(lambda *_, slot=slot: getattr(self, slot)())
        for key in ("state", "intro", "rights"):
            root.addWidget(self._label(key))
        row = QHBoxLayout()
        self.kind = SelectField()
        self.kind.setObjectName("brSupplementKind")
        for key in ("", *KINDS):
            self.kind.addItem("", key)
        self.filter = TextField()
        self.filter.setObjectName("brSupplementFilter")
        self.kind.currentIndexChanged.connect(self.show_rows)
        self.filter.textChanged.connect(self.show_rows)
        row.addWidget(self.buttons["find"])
        row.addWidget(self.kind)
        row.addWidget(self.filter, 1)
        root.addLayout(row)
        self.table = QTableWidget(0, 3)
        self.table.setObjectName("brSupplementTable")
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().hide()
        self.table.setMinimumHeight(260)
        for column, mode in enumerate((QHeaderView.ResizeMode.Stretch, QHeaderView.ResizeMode.ResizeToContents, QHeaderView.ResizeMode.Stretch)):
            self.table.horizontalHeader().setSectionResizeMode(column, mode)
        self.table.itemChanged.connect(self.ticked)
        root.addWidget(self.table)
        self.count = plain_label()
        root.addWidget(self.count)
        self._row(root, "trial", "all", "none")
        self.test = ChoiceField()
        self.test.setObjectName("brSupplementTest")
        self.test.toggled.connect(self.invalidate)
        root.addWidget(self.test)
        self._row(root, "check", "make", "open")
        self.status = plain_label()
        self.status.setObjectName("brSupplementStatus")
        root.addWidget(self.status)
        self.report = ReadOnlyText()
        self.report.setObjectName("brSupplementReport")
        self.report.setMinimumHeight(200)
        root.addWidget(self.report)
        root.addStretch(1)
        self.translate()

    def _label(self, key):
        self.labels[key] = plain_label()
        return self.labels[key]

    def _row(self, root, *keys):
        row = QHBoxLayout()
        for key in keys:
            row.addWidget(self.buttons[key])
        row.addStretch(1)
        root.addLayout(row)

    # ------------------------------------------------------------ text
    def words(self, key, **values):
        text = self.shell.ui("alpha.brconvert.sup_" + key)
        return text.format(**values) if values else text

    def kind_name(self, kind):
        return self.shell.ui("alpha.brconvert." + ("kind_" if kind in KINDS else "compat_kind_") + kind)

    def translate(self):
        for key, widget in self.labels.items():
            widget.setText(self.words(key))
        for key, button in self.buttons.items():
            button.setText(self.words(key))
            button.setAccessibleName(button.text())
        self.test.setText(self.words("test"))
        for at, key in enumerate(("", *KINDS)):
            self.kind.setItemText(at, self.kind_name(key) if key else self.words("every_kind"))
        self.kind.setAccessibleName(self.words("every_kind"))
        self.filter.setPlaceholderText(self.words("filter"))
        self.filter.setAccessibleName(self.words("filter"))
        self.table.setAccessibleName(self.words("list"))
        self.table.setHorizontalHeaderLabels([self.words("column_" + c) for c in ("id", "kind", "path")])
        self.show_rows()
        self.render()

    def say(self, key=None, **values):
        self.message = (key, values) if key else None
        self.render()

    def render(self):
        key, values = self.message or (None, {})
        if key == "not_done":
            self.status.setText(self.words(key, reason=self.convert.refusal(values["refused"], values["detail"])))
        else:
            self.status.setText(self.words(key, **values) if key else "")
        self.report.setPlainText("\n".join(self.lines()))
        self.update_buttons()

    def lines(self):
        plan = self.plan
        if plan is None:
            return
        yield self.words("summary", count=sum(not m["needed"] for m in plan["made"]), needed=sum(m["needed"] for m in plan["made"]),
                         files=len(plan["files"]), size=f"{plan['size'] / 1048576:.1f}")
        for level in ("error", "warning", "info"):
            for f in plan["findings"]:
                if f["level"] == level:
                    yield f"[{self.shell.ui('alpha.brconvert.level_' + level)}] {self.words('found_' + f['code'], count=f['count'])}"
                    yield from ("    " + p for p in f["paths"][:MAX_LINES])
                    if len(f["paths"]) > MAX_LINES:
                        yield "    " + self.shell.ui("alpha.brconvert.more").format(count=len(f["paths"]) - MAX_LINES)
        needed = [m for m in plan["made"] if m["needed"]]
        if needed:
            yield ""
            yield self.words("list_needed")
            yield from (f"    {self.kind_name(m['kind'])} {m['id']}" for m in needed)

    # ------------------------------------------------------------ list
    def shown(self):
        kind, text = self.kind.currentData(), self.filter.text().strip().casefold()
        return [r for r in self.rows if (not kind or r["kind"] == kind) and text in r["id"].casefold()]

    def show_rows(self, *_):
        rows = self.shown()
        with QSignalBlocker(self.table):
            self.table.setRowCount(len(rows))
            for i, r in enumerate(rows):
                name = QTableWidgetItem(r["id"])
                pick = f"{r['kind']} {r['id']}"
                name.setData(Qt.ItemDataRole.UserRole, pick)
                flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                name.setFlags(flags | Qt.ItemFlag.ItemIsUserCheckable if r["makes"] else flags)
                if r["makes"]:
                    name.setCheckState(Qt.CheckState.Checked if pick in self.picked else Qt.CheckState.Unchecked)
                self.table.setItem(i, 0, name)
                self.table.setItem(i, 1, QTableWidgetItem(self.kind_name(r["kind"])))
                self.table.setItem(i, 2, QTableWidgetItem(r["path"] if r["makes"] else self.words("only_listed")))
        self.show_count()

    def show_count(self):
        self.count.setText(self.words("count", total=len(self.rows), shown=len(self.shown()), picked=len(self.picked)) if self.rows else "")

    def ticked(self, item):
        pick = item.data(Qt.ItemDataRole.UserRole)
        if pick:
            (self.picked.add if item.checkState() == Qt.CheckState.Checked else self.picked.discard)(pick)
            self.show_count()
            self.invalidate()

    def pick(self, picks):
        self.picked = set(picks)
        self.show_rows()
        self.invalidate()

    def pick_trial(self):
        self.pick(self.trial)
        self.test.setChecked(True)

    def pick_shown(self):
        self.pick(self.picked | {f"{r['kind']} {r['id']}" for r in self.shown() if r["makes"]})

    def pick_none(self):
        self.pick(())

    def want(self, picks):
        """The notice of another screen sends the IDs its mod needs."""
        self.asked = list(picks)
        if self.rows:
            self.take_asked()
        elif not self.worker.busy:
            self.find()

    def take_asked(self):
        have = {f"{r['kind']} {r['id']}".casefold(): f"{r['kind']} {r['id']}" for r in self.rows if r["makes"]}
        self.test.setChecked(False)
        self.pick(have[p.casefold()] for p in self.asked if p.casefold() in have)
        self.asked = []
        self.say("handed", count=len(self.picked))

    def invalidate(self, *_):
        self.plan = self.folder = None
        if not self.worker.busy:
            self.say()

    # ------------------------------------------------------------ commands
    def start(self, call, finish, busy):
        if self.worker.busy:
            return

        def done(result, error):
            if error is not None:
                result = {"refused": "unreadable", "detail": str(error)}
            if result["refused"]:
                if result["refused"] == "changed_since_preview":
                    self.plan = None
                self.say("not_done", refused=result["refused"], detail=result.get("detail", ""))
            else:
                finish(result)
        self.worker.start(call, done)
        self.say(busy)

    def find(self):
        games = self.convert.find_games()
        self.start(lambda: self.service.missing(**games), self.found, "finding")

    def found(self, answer):
        self.rows, self.trial = answer["rows"], answer["test"]
        self.plan = self.folder = None
        have = {f"{r['kind']} {r['id']}" for r in self.rows}
        self.picked &= have
        self.show_rows()
        self.say("listed", count=len(self.rows))
        if self.asked:
            self.take_asked()

    def check(self):
        self.plan = self.folder = None
        self.options = (sorted(self.picked), {**self.convert.find_games(), "test": self.test.isChecked()})
        picks, options = self.options
        self.start(lambda: self.service.supplement_plan(picks, **options), self.checked, "checking")

    def checked(self, answer):
        self.plan = answer["plan"]
        self.say("ready" if self.plan["ok"] else "blocked")

    def make(self):
        """approved_write: only from this button, only the checked result, only after the question."""
        if self.plan is None or not self.plan["ok"] or not confirm(self, self.words("confirm_title"), self.words("confirm", count=len(self.plan["made"]))):
            return
        picks, options = self.options
        digest, target = self.plan["digest"], self.convert.destination
        roots = tuple(r.path for r in self.convert.registered())
        self.start(lambda: self.service.supplement_write(picks, digest, accepted=True, destination=target, forbidden=roots, **options), self.made, "making")

    def made(self, answer):
        self.folder = answer["folder"]
        self.say("made", folder=answer["folder"], names=", ".join(answer["names"]))

    def open_folder(self):
        if self.folder:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder))

    def update_buttons(self):
        idle = not self.worker.busy
        for widget in (self.table, self.test, self.kind, self.filter):
            widget.setEnabled(idle)
        for key, ready in (("find", True), ("trial", bool(self.trial)), ("all", bool(self.rows)), ("none", bool(self.picked)),
                           ("check", bool(self.picked)), ("make", self.plan is not None and self.plan["ok"] and self.folder is None),
                           ("open", self.folder is not None)):
            self.buttons[key].setEnabled(idle and ready)
