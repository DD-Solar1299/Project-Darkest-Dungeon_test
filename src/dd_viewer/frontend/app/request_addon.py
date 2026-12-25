"""AI request add-ons: the window that shows a request to copy, and the window that makes one.

Nothing is sent from here. The user reads the request, copies it and pastes it into their AI program.
"""
from pathlib import Path

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QDialog, QFileDialog, QGridLayout, QHBoxLayout, QPlainTextEdit, QVBoxLayout

from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, TextField, label as plain_label
from dd_viewer.frontend.components.window_frame import dress
from dd_viewer.shared.models.extensions import MAX_NAME, MAX_REQUEST, AddonRequest

P = "alpha.extensions.request."
# What a person picks -> the read commands behind it.
TOPICS = {
    "search": ("data.search", "catalog.list", "catalog.get"),
    "hero": ("data.search", "hero.get", "hero.build"),
    "mods": ("source.list", "mods.list", "mods.check"),
    "words": ("translation.table", "loc.resolve"),
    "analysis": ("analysis.relations.explore", "analysis_balance.stats", "analysis_balance.skills"),
    "merge": ("mod.builder.saved_copies", "mod.builder.inspect_all", "mod.builder.plan"),
    "create": ("creation.ids", "creation.samples", "mod.creation.build"),
    "screen": ("ui.open",),
}


class RequestDialog(QDialog):
    def __init__(self, shell, service, request):
        super().__init__(shell)
        self.shell, self.service, self.request = shell, service, request
        ui = shell.ui
        self.setObjectName("requestDialog")
        self.setWindowTitle(ui(P + "title"))
        self.resize(620, 460)
        root = QVBoxLayout(self)
        root.addWidget(plain_label(ui(P + "hint")))
        form = QGridLayout()
        self.answers = {}
        for row, key in enumerate(request.inputs):
            field = self.answers[key] = TextField()
            field.setMaxLength(200)
            field.setAccessibleName(key)
            field.textChanged.connect(self.show_text)
            form.addWidget(plain_label(key), row, 0)
            form.addWidget(field, row, 1)
        form.setColumnStretch(1, 1)
        root.addLayout(form)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setAccessibleName(ui(P + "title"))
        root.addWidget(self.text, 1)
        notes = [] if shell.api_running else [ui(P + "api_off")]
        if service.needs_extended(request):
            notes.append(ui(P + "extended"))
        self.note = plain_label("\n".join(notes))
        self.note.setVisible(bool(notes))
        root.addWidget(self.note)
        self.status = plain_label()
        root.addWidget(self.status)
        row = QHBoxLayout()
        row.addStretch(1)
        self.close_button = ActionButton(ui("common.close"), role="secondary")
        self.close_button.clicked.connect(self.reject)
        self.copy_button = ActionButton(ui(P + "copy"), role="primary")
        self.copy_button.clicked.connect(self.copy)
        row.addWidget(self.close_button)
        row.addWidget(self.copy_button)
        root.addLayout(row)
        dress(self)
        self.show_text()

    def show_text(self, *_):
        answers = {key: field.text() for key, field in self.answers.items()}
        self.text.setPlainText(self.service.request_text(self.request, answers, self.shell.ui))
        self.copy_button.setEnabled(all(a.strip() for a in answers.values()))
        self.status.clear()

    def copy(self):
        QGuiApplication.clipboard().setText(self.text.toPlainText())
        self.status.setText(self.shell.ui(P + "copied"))


class RequestMaker(QDialog):
    def __init__(self, shell, service):
        super().__init__(shell)
        self.shell, self.service, self.saved_path = shell, service, None
        ui = shell.ui
        self.setObjectName("requestMaker")
        self.setWindowTitle(ui(P + "make_title"))
        self.resize(620, 560)
        root = QVBoxLayout(self)
        root.addWidget(plain_label(ui(P + "make_hint")))
        form = QGridLayout()
        self.name, self.label = TextField(), TextField()
        self.text = QPlainTextEdit()
        for row, (field, key) in enumerate(((self.name, "name"), (self.label, "label"), (self.text, "text"))):
            field.setAccessibleName(ui(P + key))
            form.addWidget(plain_label(ui(P + key)), row, 0)
            form.addWidget(field, row, 1)
        self.name.setMaxLength(MAX_NAME)
        self.label.setMaxLength(MAX_NAME)
        self.name.setText(ui(P + "example_name"))
        self.label.setText(ui(P + "example_label"))
        self.text.setPlainText(ui(P + "example_text"))
        form.setColumnStretch(1, 1)
        root.addLayout(form, 1)
        root.addWidget(plain_label(ui(P + "topics")))
        grid = QGridLayout()
        self.topics = {}
        for index, key in enumerate(TOPICS):
            box = self.topics[key] = ChoiceField(ui(P + "topic." + key))
            box.setChecked(key == "mods")
            grid.addWidget(box, index // 2, index % 2)
        root.addLayout(grid)
        self.status = plain_label()
        root.addWidget(self.status)
        row = QHBoxLayout()
        row.addStretch(1)
        self.cancel_button = ActionButton(ui("common.cancel"), role="secondary")
        self.cancel_button.clicked.connect(self.reject)
        self.save_button = ActionButton(ui(P + "save"), role="primary")
        self.save_button.clicked.connect(self.pick_folder)
        row.addWidget(self.cancel_button)
        row.addWidget(self.save_button)
        root.addLayout(row)
        dress(self)

    def made(self):
        commands = dict.fromkeys(c for key, box in self.topics.items() if box.isChecked() for c in TOPICS[key])
        return AddonRequest(self.label.text().strip(), self.text.toPlainText().strip(), tuple(commands))

    def pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, self.shell.ui(P + "save"))
        if folder:
            self.save(folder)

    def save(self, folder):
        name, request = self.name.text().strip(), self.made()
        if not name or not request.label or not request.text or len(request.text) > MAX_REQUEST:
            self.status.setText(self.shell.ui("alpha.extensions.reason.bad_text"))
            return
        try:
            done = self.service.save_request(Path(folder), name, request)
        except ValueError as error:
            self.status.setText(self.shell.ui("alpha.extensions.reason." + getattr(error, "reason", "bad_text")))
            return
        except OSError:
            done = {"path": None}
        if done["path"] is None:
            self.status.setText(self.shell.ui(P + "not_saved"))
            return
        self.saved_path = done["path"]
        self.accept()
