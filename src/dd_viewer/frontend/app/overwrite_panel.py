"""Tools > Mod Builder > Overwrite Package (data.overwrite_export): pick a pack, see what it changes, make a result.

Screen only: every action calls a mod.overwrite command. The pack and the game folder are only read;
files are written to a new folder when the user presses Make and confirms.
"""
from pathlib import Path

from PySide6.QtCore import QThreadPool, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileDialog, QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.overwrite_package import KINDS, ROUTE

MAX_LINES = 12
BUTTONS = {"pick_source": "pick_pack", "reload": "load_sources", "check": "check", "make": "make",
           "open_folder": "open_folder", "status": "check_status", "pick_target": "pick_folder",
           "default_target": "default_folder"}


class OverwritePanel(QWidget):
    _done = Signal(object, object)  # (result, error) from the worker thread

    def __init__(self, shell, service):
        super().__init__()
        self.setObjectName("overwritePanel")
        self.shell, self.service = shell, service
        self.plan = self.asked = self.job = self.folder = self.state = None
        self.destination = None  # None = app data exports folder
        self.message = None
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self.finished)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.labels, self.buttons = {}, {}
        for key, slot in BUTTONS.items():
            self.buttons[key] = button = ActionButton(role="primary" if key == "make" else None)
            button.setObjectName("overwrite_" + key)
            button.clicked.connect(lambda *_, slot=slot: getattr(self, slot)())
        for key in ("intro", "safe_note", "rights_note", "step1"):
            root.addWidget(self._label(key))
        self.source = self._select("overwriteSource")
        self.source.activated.connect(self.invalidate)
        self._row(root, self.source, "pick_source", "reload")
        root.addWidget(self._label("step2"))
        grid = QGridLayout()
        self.kind = self._select("overwriteKind")
        for kind in KINDS:
            self.kind.addItem("", kind)
        self.kind.activated.connect(self.invalidate)
        self.title = TextField()
        self.title.setObjectName("overwriteTitle")
        self.title.setMaxLength(80)
        self.title.textChanged.connect(self.invalidate)
        for i, (key, widget) in enumerate((("kind", self.kind), ("title", self.title))):
            grid.addWidget(self._label(key, False), i, 0)
            grid.addWidget(widget, i, 1)
        root.addLayout(grid)
        root.addWidget(self._label("kind_hint"))
        root.addWidget(self._label("step3"))
        self._row(root, None, "check", "make", "open_folder", "status")
        self.target = plain_label()
        self._row(root, self.target, "pick_target", "default_target")
        self.status = plain_label()
        self.status.setObjectName("overwriteStatus")
        root.addWidget(self.status)
        self.report = ReadOnlyText()
        self.report.setObjectName("overwriteReport")
        self.report.setMinimumHeight(300)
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
        text = self.shell.ui("alpha.overwrite." + key)
        return text.format(**values) if values else text

    def translate(self):
        for key, widget in self.labels.items():
            widget.setText(self.words(key))
        for key, button in self.buttons.items():
            button.setText(self.words(key))
            button.setAccessibleName(button.text())
        for i, kind in enumerate(KINDS):
            self.kind.setItemText(i, self.words("kind_" + kind))
        for key, widget in (("step1", self.source), ("kind", self.kind), ("title", self.title)):
            widget.setAccessibleName(self.words(key))
        self.load_sources()
        self.render()

    def say(self, key=None, **values):
        self.message = (key, values) if key else None
        self.render()

    def refusal(self, code, detail=""):
        key = "alpha.overwrite.refused_" + code
        text = self.shell.ui(key)
        return (text if text != key else self.words("refused_other")) + (f" ({detail})" if detail else "")

    def render(self):
        self.target.setText(self.words("target", folder=self.destination or self.words("target_default")))
        key, values = self.message or (None, {})
        if key is None:
            self.status.clear()
        elif "refused" in values:
            self.status.setText(self.words(key, reason=self.refusal(*values["refused"])))
        else:
            self.status.setText(self.words(key, **values))
        self.report.setPlainText("\n".join(self.state_lines() if self.state else self.lines()))
        self.update_buttons()

    def _paths(self, paths, count):
        yield from ("    " + p for p in paths[:MAX_LINES])
        if paths and count > MAX_LINES:
            yield "    " + self.words("more", count=count - MAX_LINES)

    def lines(self):
        plan = self.plan
        if plan is None:
            return
        if plan["files"]:
            yield self.words("summary", changed=plan["changed"], new=plan["new"], size=f"{plan['size'] / 1048576:.1f}")
            for row in plan["areas"]:
                yield "    " + self.words("area", area=self.words("area_" + row["area"]), changed=row["changed"], new=row["new"])
            yield ""
        for level in ("error", "warning", "info"):
            for f in plan["findings"]:
                if f["level"] == level:
                    yield f"[{self.words('level_' + level)}] {self.words('found_' + f['code'], count=f['count'])}"
                    yield from self._paths(f["paths"], len(f["paths"]))
        for state in ("changed", "new"):
            paths = [f["path"] for f in plan["files"] if f["state"] == state]
            if paths:
                yield ""
                yield self.words("list_" + state, count=len(paths))
                yield from self._paths(paths, len(paths))

    def state_lines(self):
        for key in ("left_new", "other"):
            paths = self.state[key]
            if paths and (key == "other" or self.state["state"] != "applied"):
                yield self.words("state_" + key, count=len(paths))
                yield from ("    " + p for p in paths)  # in full: these are the files to look at by hand

    # ------------------------------------------------------------ inputs
    def show_route(self, route):
        self.setVisible(route == ROUTE)
        if route == ROUTE:
            self.load_sources()

    def registered(self):
        panel = getattr(self.shell, "read_panel", None)
        return tuple(panel.rows) if panel is not None else ()

    def game(self):
        return next((r.path for r in self.registered() if r.ref.source_type is SourceType.BASE_GAME), None)

    def load_sources(self):
        """Saved copies and registered mods; the picked folder stays."""
        current = self.source.currentData()
        rows = [(self.words("source_none"), None)]
        rows += [(self.words("source_saved", title=r["title"], saved_at=r["saved_at"][:16].replace("T", " ")),
                  {"kind": "saved", "id": r["id"]}) for r in self.service.saved_copies()]
        rows += [(self.words("source_registered", title=Path(r.path).name), {"kind": "folder", "path": r.path})
                 for r in self.registered() if r.ref.source_type is not SourceType.BASE_GAME]
        if current is not None and current["kind"] == "folder" and current not in [data for _, data in rows]:
            rows.append((self.words("source_folder", title=Path(current["path"]).name), current))
        self.source.clear()
        for text, data in rows:
            self.source.addItem(text, data)
        self.source.setCurrentIndex(next((i for i, (_, data) in enumerate(rows) if data == current), 0))
        if self.source.currentData() != current:
            self.invalidate()
        self.update_buttons()

    def pick_pack(self):
        path = QFileDialog.getExistingDirectory(self, self.words("pick_source"))
        if path:
            data = {"kind": "folder", "path": path}
            at = next((i for i in range(self.source.count()) if self.source.itemData(i) == data), -1)
            if at < 0:
                self.source.addItem(self.words("source_folder", title=Path(path).name), data)
                at = self.source.count() - 1
            self.source.setCurrentIndex(at)
            self.invalidate()

    def invalidate(self, *_):
        """An input changed: the old check no longer counts."""
        if self.job is None:
            self.plan = self.folder = self.state = None
            self.say()

    def options(self):
        mods = [r.path for r in self.registered() if r.ref.source_type is not SourceType.BASE_GAME]
        return {"game": self.game(), "kind": self.kind.currentData(), "title": self.title.text(), "mods": mods}

    # ------------------------------------------------------------ commands
    def start(self, call, finish, busy):
        """Run one command off the UI thread; packs of several GB take a while to read."""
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
        self.plan = self.folder = self.state = None
        self.asked = (source, options)
        self.start(lambda: self.service.plan(source, **options), self.checked, "checking")

    def checked(self, answer):
        if answer["refused"]:
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.plan = answer["plan"]
        self.say("ready" if self.plan["ok"] else "blocked")

    def make(self):
        """approved_write: only from this button, only the checked result, only after the question."""
        if self.plan is None or not self.plan["ok"] or not confirm(self, self.words("confirm_title"),
                self.words("confirm_" + self.plan["kind"], title=self.plan["title"], changed=self.plan["changed"], new=self.plan["new"])):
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
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.folder = answer["folder"]
        self.say("made_" + answer["kind"], folder=answer["folder"])

    def check_status(self):
        """Compare an earlier result with the game: is it applied, undone or half undone?"""
        path = QFileDialog.getExistingDirectory(self, self.words("status"), self.folder or "")
        if path:
            game = self.game()
            self.plan = self.folder = self.state = None
            self.start(lambda: self.service.status(path, game=game), self.status_read, "checking")

    def status_read(self, answer):
        if answer["refused"]:
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.state = answer
        self.say("state_is_" + answer["state"], total=answer["total"], applied=len(answer["applied"]),
                 original=len(answer["original"]), other=len(answer["other"]))

    # ------------------------------------------------------------ output folder
    def pick_folder(self):
        path = QFileDialog.getExistingDirectory(self, self.words("pick_target"))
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
        for w in (self.source, self.kind, self.title, *self.buttons.values()):
            w.setEnabled(idle)
        for key, ready in (("check", self.source.currentData() is not None),
                           ("make", self.plan is not None and self.plan["ok"] and self.folder is None),
                           ("open_folder", self.folder is not None), ("default_target", self.destination is not None)):
            self.buttons[key].setEnabled(idle and ready)
