"""Tools > Mod Builder > Make DLC (data.dlc_export): pick a mod, name the DLC, check it, make the folder.

Screen only: every action calls a mod.dlc command. Mods and the game folder are only read; files are
written to a new folder when the user presses Make and accepts that a DLC cannot be switched off.
"""
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, Qt, QThreadPool, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QImage
from PySide6.QtWidgets import QFileDialog, QGridLayout, QHBoxLayout, QListWidget, QVBoxLayout, QWidget

from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, ReadOnlyText, SelectField, TextField
from dd_viewer.frontend.components.primitives import label as plain_label
from dd_viewer.shared.models.dlc_package import DEFAULT_NUMBER, ROUTE
from dd_viewer.shared.models.identity import SourceType

MAX_LINES = 12
FIELDS = ("title", "title_en", "details", "details_en", "name", "number")
PART_FIELDS = FIELDS[:-1]
MODES = ("one", "features")  # one entry in the game's DLC list, or one per feature like Crimson Court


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
        self.mode = SelectField()
        self.mode.setObjectName("dlcMode")
        for key in MODES:
            self.mode.addItem("", key)
        self.mode.activated.connect(self.mode_picked)
        root.addWidget(self.mode)
        self.source = SelectField()
        self.source.setObjectName("dlcSource")
        self.source.setSizeAdjustPolicy(SelectField.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.source.activated.connect(self.source_picked)
        self.pick_source = self._button("dlcPickSource", self.pick_mod)
        self.reload_button = self._button("dlcReload", self.load_sources)
        self._row(root, self.source, self.pick_source, self.reload_button)
        self._build_parts(root)
        root.addWidget(self._label("step2"))
        self.fields = self._form(root, FIELDS, "", self.invalidate)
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

    def _form(self, root, keys, prefix, changed):
        grid, fields = QGridLayout(), {}
        for i, key in enumerate(keys):
            grid.addWidget(self._label(prefix + key, False), i, 0)
            fields[key] = field = TextField()
            field.setObjectName("dlc_" + prefix + key)
            field.setMaxLength(400 if key.startswith("details") else 80)
            field.textChanged.connect(changed)
            grid.addWidget(field, i, 1)
        root.addLayout(grid)
        return fields

    def _build_parts(self, root):
        """Only for "features": the mods in this DLC and the texts of the selected one."""
        self.parts = []  # {"source", "label", "shared", texts and name}
        self.filling = False
        self.parts_box = QWidget()
        box = QVBoxLayout(self.parts_box)
        box.setContentsMargins(0, 0, 0, 0)
        self.add_button = self._button("dlcAddPart", self.add_part)
        self.remove_button = self._button("dlcRemovePart", self.remove_part)
        self._row(box, None, self.add_button, self.remove_button)
        self.part_list = QListWidget()
        self.part_list.setObjectName("dlcParts")
        self.part_list.setMinimumHeight(100)
        self.part_list.setMaximumHeight(150)
        self.part_list.currentRowChanged.connect(self.part_picked)
        box.addWidget(self.part_list)
        self.shared = ChoiceField()
        self.shared.setObjectName("dlcShared")
        self.shared.toggled.connect(self.part_edited)
        box.addWidget(self.shared)
        self.part_fields = self._form(box, PART_FIELDS, "part_", self.part_edited)
        root.addWidget(self.parts_box)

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
                            (self.default_target, "default_target"), (self.add_button, "add_part"), (self.remove_button, "remove_part"),
                            (self.shared, "shared")):
            button.setText(self.words(key))
            button.setAccessibleName(button.text())
        for i, key in enumerate(MODES):
            self.mode.setItemText(i, self.words("mode_" + key))
        self.mode.setAccessibleName(self.words("step1"))
        self.part_list.setAccessibleName(self.words("part_list"))
        for key, field in self.part_fields.items():
            field.setAccessibleName(self.words("part_" + key))
        self.source.setAccessibleName(self.words("source"))
        for key, field in self.fields.items():
            field.setAccessibleName(self.words(key))
        self.load_sources()
        self.render_parts()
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
            if plan["features"]:
                yield self.words("feature_count", count=len(plan["features"]))
                yield from ("    " + self.words("feature_line", **f) for f in plan["features"])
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
        if self.source.currentData() != current and not self.features_mode():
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
        source = self.source.currentData()
        if self.features_mode():  # picked only; "add" puts it in the list
            self.update_buttons()
            return
        self.invalidate()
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

    # ------------------------------------------------------------ features
    def features_mode(self):
        return self.mode.currentData() == "features"

    def mode_picked(self, *_):
        self.invalidate()
        self.update_buttons()

    def add_part(self):
        source, label = self.source.currentData(), self.source.currentText()
        if any(p["source"] == source for p in self.parts):
            self.say("already_added")
            return
        self.start(lambda: self.service.inspect(source), lambda info: self.part_added(source, label, info), "reading")

    def part_added(self, source, label, info):
        if info["refused"]:
            self.say("not_done", refused=(info["refused"], info["detail"]))
            return
        used, name, n = {p["name"] for p in self.parts}, info["suggested"], 2
        while name in used:
            name, n = f"{info['suggested'][:36]}_{n}", n + 1
        self.parts.append({**dict.fromkeys(PART_FIELDS, ""), "source": source, "label": label, "shared": False,
                           "name": name, "title": info["title"][:80]})
        if not self.fields["name"].text().strip():
            self.fields["name"].setText(info["suggested"][:35] + "_pack")
        self.plan = self.folder = None
        self.render_parts(len(self.parts) - 1)
        self.say("part_added", count=info["files"])

    def remove_part(self):
        at = self.part_list.currentRow()
        if 0 <= at < len(self.parts):
            del self.parts[at]
            self.render_parts(min(at, len(self.parts) - 1))
            self.invalidate()

    def part_text(self, part):
        title = part["title"] or part["title_en"] or part["name"]
        return f"{self.words('part_shared' if part['shared'] else 'part_own')} · {title} · {part['label']}"

    def render_parts(self, select=None):
        at = self.part_list.currentRow() if select is None else select
        self.part_list.blockSignals(True)
        self.part_list.clear()
        self.part_list.addItems([self.part_text(p) for p in self.parts])
        self.part_list.setCurrentRow(at)
        self.part_list.blockSignals(False)
        self.part_picked()

    def part_picked(self, *_):
        at = self.part_list.currentRow()
        part = self.parts[at] if 0 <= at < len(self.parts) else None
        self.filling = True
        for key, field in self.part_fields.items():
            field.setText(part[key] if part else "")
        self.shared.setChecked(bool(part and part["shared"]))
        self.filling = False
        self.update_buttons()

    def part_edited(self, *_):
        at = self.part_list.currentRow()
        if self.filling or not 0 <= at < len(self.parts):
            return
        part = self.parts[at]
        part.update({key: field.text() for key, field in self.part_fields.items()}, shared=self.shared.isChecked())
        self.part_list.item(at).setText(self.part_text(part))
        self.invalidate()

    def invalidate(self, *_):
        """An input changed: the old check no longer counts."""
        if self.job is None:
            self.plan = self.folder = None
            self.say()

    def options(self):
        game = next((r.path for r in self.registered() if r.ref.source_type is SourceType.BASE_GAME), None)
        features = [{"source": p["source"], **{key: p[key] for key in PART_FIELDS}} for p in self.parts if not p["shared"]]
        return {**{key: field.text() for key, field in self.fields.items()}, "game": game,
                **({"features": features} if self.features_mode() else {})}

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
        if self.features_mode():
            shared = [p["source"] for p in self.parts if p["shared"]]
            if len(shared) > 1 or not options["features"]:
                self.plan = self.folder = None
                self.say("one_shared" if len(shared) > 1 else "need_feature")
                return
            source = shared[0] if shared else None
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
        many = self.features_mode()
        part = many and 0 <= self.part_list.currentRow() < len(self.parts)
        self.parts_box.setVisible(many)
        for key in ("details", "details_en"):  # the game shows the texts of the features instead
            self.fields[key].setVisible(not many)
            self.labels[key].setVisible(not many)
        self.labels["step2"].setText(self.words("step2_features" if many else "step2"))
        self.add_button.setEnabled(idle and self.source.currentData() is not None)
        for w in (self.remove_button, self.shared, *self.part_fields.values()):
            w.setEnabled(idle and part)
        shared = part and self.parts[self.part_list.currentRow()]["shared"]
        for key in PART_FIELDS:  # shared content is not listed in the game, so it needs no texts
            self.part_fields[key].setVisible(not shared)
            self.labels["part_" + key].setVisible(not shared)
        for w in (self.mode, self.part_list, self.source, self.pick_source, self.reload_button, self.pick_target, *self.fields.values()):
            w.setEnabled(idle)
        self.check_button.setEnabled(idle and (bool(self.parts) if many else self.source.currentData() is not None))
        self.make_button.setEnabled(idle and self.plan is not None and self.plan["ok"] and self.folder is None)
        self.open_button.setEnabled(idle and self.folder is not None)
        self.default_target.setEnabled(idle and self.destination is not None)
