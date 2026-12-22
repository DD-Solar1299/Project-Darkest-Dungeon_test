"""Data Files > Make DLC (data.dlc_export): pick a mod, name the DLC, check it, make the folder.

Screen only: every action calls a mod.dlc command. Mods and the game folder are only read; files are
written to a new folder when the user presses Make and accepts that a DLC cannot be switched off.
"""
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, Qt, QThreadPool, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QImage
from PySide6.QtWidgets import QFileDialog, QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.dlc_package import DEFAULT_NUMBER, ROUTE
from dd_viewer.shared.models.identity import SourceType

MAX_LINES = 12
FIELDS = ("title", "title_en", "details", "details_en", "name", "number")


def scaled_png(raw, size):
    """``raw`` picture as a size x size PNG, or None when it cannot be read."""
    image = QImage.fromData(raw)
    if image.isNull():
        return None
    image = image.scaled(size, size, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    return bytes(buffer.data()) if image.save(buffer, "PNG") else None


class DlcPanel(QWidget):
    _done = Signal(object, object)  # (result, error) from the worker thread

    def __init__(self, shell, service):
        super().__init__()
        self.setObjectName("dlcPanel")
        self.shell, self.service = shell, service
        self.plan = self.asked = self.job = self.folder = None
        self.destination = None  # None = app data exports folder
        self.message = None
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self.finished)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.labels = {}
        root.addWidget(self._label("intro"))
        root.addWidget(self._label("permanent_note"))
        root.addWidget(self._label("step1"))
        self.source = SelectField()
        self.source.setObjectName("dlcSource")
        self.source.setSizeAdjustPolicy(SelectField.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.source.activated.connect(self.source_picked)
        self.pick_source = self._button("dlcPickSource", self.pick_mod)
        self.reload_button = self._button("dlcReload", self.load_sources)
        self._row(root, self.source, self.pick_source, self.reload_button)
        root.addWidget(self._label("step2"))
        grid = QGridLayout()
        self.fields = {}
        for i, key in enumerate(FIELDS):
            grid.addWidget(self._label(key, False), i, 0)
            self.fields[key] = field = TextField()
            field.setObjectName("dlc_" + key)
            field.setMaxLength(400 if key.startswith("details") else 80)
            field.textChanged.connect(self.invalidate)
            grid.addWidget(field, i, 1)
        root.addLayout(grid)
        root.addWidget(self._label("name_hint"))
        root.addWidget(self._label("step3"))
        self.check_button = self._button("dlcCheck", self.check)
        self.make_button = self._button("dlcMake", self.make, "primary")
        self.open_button = self._button("dlcOpenFolder", self.open_folder)
        self._row(root, None, self.check_button, self.make_button, self.open_button)
        self.target = plain_label()
        self.pick_target = self._button("dlcPickTarget", self.pick_folder)
        self.default_target = self._button("dlcDefaultTarget", self.default_folder)
        self._row(root, self.target, self.pick_target, self.default_target)
        self.status = plain_label()
        self.status.setObjectName("dlcStatus")
        root.addWidget(self.status)
        self.report = ReadOnlyText()
        self.report.setObjectName("dlcReport")
        self.report.setMinimumHeight(260)
        root.addWidget(self.report)
        root.addStretch(1)
        self.fields["number"].setText(DEFAULT_NUMBER)
        self.translate()
        self.hide()

    def _label(self, key, wrap=True):
        self.labels[key] = plain_label(wrap=wrap)
        return self.labels[key]

    @staticmethod
    def _button(name, slot, role=None):
        button = ActionButton(role=role)
        button.setObjectName(name)
        button.clicked.connect(lambda *_: slot())
        return button

    @staticmethod
    def _row(root, wide, *widgets):
        row = QHBoxLayout()
        if wide is not None:
            row.addWidget(wide, 1)
        for w in widgets:
            row.addWidget(w)
        if wide is None:
            row.addStretch(1)
        root.addLayout(row)

    # ------------------------------------------------------------ text
    def words(self, key, **values):
        text = self.shell.ui("alpha.dlc." + key)
        return text.format(**values) if values else text

    def translate(self):
        for key, widget in self.labels.items():
            widget.setText(self.words(key))
        for button, key in ((self.pick_source, "pick_source"), (self.reload_button, "reload"), (self.check_button, "check"),
                            (self.make_button, "make"), (self.open_button, "open_folder"), (self.pick_target, "pick_target"),
                            (self.default_target, "default_target")):
            button.setText(self.words(key))
            button.setAccessibleName(button.text())
        self.source.setAccessibleName(self.words("step1"))
        for key, field in self.fields.items():
            field.setAccessibleName(self.words(key))
        self.load_sources()
        self.render()

    def say(self, key=None, **values):
        self.message = (key, values) if key else None
        self.render()

    def refusal(self, code, detail=""):
        key = "alpha.dlc.refused_" + code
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
        self.report.setPlainText("\n".join(self.lines()))
        self.update_buttons()

    def lines(self):
        plan = self.plan
        if plan is None:
            return
        for level in ("error", "warning", "info"):
            for f in plan["findings"]:
                if f["level"] == level:
                    yield f"[{self.words('level_' + level)}] {self.words('found_' + f['code'], count=f['count'])}"
                    yield from ("    " + p for p in f["paths"][:MAX_LINES])
                    if f["count"] > MAX_LINES:
                        yield "    " + self.words("more", count=f["count"] - MAX_LINES)
        if plan["files"]:
            yield ""
            yield self.words("summary", folder=plan["folder"], count=len(plan["files"]), size=f"{plan['size'] / 1048576:.1f}")
            yield from ("    " + self.words("built", path=f["path"]) for f in plan["files"]
                        if f["origin"] == "built" and not f["path"].endswith(".loc2"))

    # ------------------------------------------------------------ inputs
    def show_route(self, route):
        self.setVisible(route == ROUTE)
        if route == ROUTE:
            self.load_sources()

    def registered(self):
        panel = getattr(self.shell, "read_panel", None)
        return tuple(panel.rows) if panel is not None else ()

    def load_sources(self):
        """Saved copies made in this program and registered mods; the picked folder stays."""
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

    def pick_mod(self):
        path = QFileDialog.getExistingDirectory(self, self.words("pick_source"))
        if path:
            data = {"kind": "folder", "path": path}
            at = next((i for i in range(self.source.count()) if self.source.itemData(i) == data), -1)
            if at < 0:
                self.source.addItem(self.words("source_folder", title=Path(path).name), data)
                at = self.source.count() - 1
            self.source.setCurrentIndex(at)
            self.source_picked()

    def source_picked(self, *_):
        self.invalidate()
        source = self.source.currentData()
        if source is not None:
            self.start(lambda: self.service.inspect(source), self.inspected, "reading")

    def inspected(self, info):
        if info["refused"]:
            self.say("not_done", refused=(info["refused"], info["detail"]))
            return
        self.fields["title"].setText(info["title"][:80])
        self.fields["title_en"].clear()
        self.fields["name"].setText(info["suggested"])
        self.say("picked", count=info["files"])

    def invalidate(self, *_):
        """An input changed: the old check no longer counts."""
        if self.job is None:
            self.plan = self.folder = None
            self.say()

    def options(self):
        game = next((r.path for r in self.registered() if r.ref.source_type is SourceType.BASE_GAME), None)
        return {**{key: field.text() for key, field in self.fields.items()}, "game": game}

    # ------------------------------------------------------------ commands
    def start(self, call, finish, busy):
        """Run one command off the UI thread; big mods take seconds to read."""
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
        self.plan = self.folder = None
        self.asked = (source, options)
        self.start(lambda: self.service.plan(source, **options), self.checked, "checking")

    def checked(self, answer):
        if answer["refused"]:
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.plan = answer["plan"]
        self.say("ready" if self.plan["ok"] else "blocked")

    def make(self):
        """approved_write: only from this button, only the checked result, only after the warning."""
        if self.plan is None or not self.plan["ok"] or not confirm(self, self.words("confirm_title"),
                self.words("confirm", title=self.plan["title"])):
            return
        source, options = self.asked
        digest, target = self.plan["digest"], self.destination
        roots = tuple(r.path for r in self.registered())
        self.start(lambda: self.service.write(source, digest, accepted_permanent=True, destination=target,
                                              forbidden=roots, **options), self.made, "making")

    def made(self, answer):
        if answer["refused"]:
            if answer["refused"] == "changed_since_preview":
                self.plan = None
            self.say("not_done", refused=(answer["refused"], answer["detail"]))
            return
        self.folder = answer["folder"]
        self.say("made", folder=answer["folder"], dlc=answer["dlc"])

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
        for w in (self.source, self.pick_source, self.reload_button, self.pick_target, *self.fields.values()):
            w.setEnabled(idle)
        self.check_button.setEnabled(idle and self.source.currentData() is not None)
        self.make_button.setEnabled(idle and self.plan is not None and self.plan["ok"] and self.folder is None)
        self.open_button.setEnabled(idle and self.folder is not None)
        self.default_target.setEnabled(idle and self.destination is not None)
