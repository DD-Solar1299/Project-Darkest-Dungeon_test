"""Make a look add-on: pick a few colors, the text size and the corners while the program shows the result."""
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import QColorDialog, QDialog, QFileDialog, QGridLayout, QHBoxLayout, QSpinBox, QVBoxLayout

from dd_viewer.frontend.components.primitives import ActionButton, ChoiceField, SelectField, TextField, label as plain_label
from dd_viewer.frontend.components.theme import DARK, LIGHT, RADIUS, TYPE_SIZE, look_colors, look_problem
from dd_viewer.frontend.components.window_frame import dress
from dd_viewer.shared.models.extensions import LOOK_CORNER, LOOK_TEXT_SIZE, MAX_NAME, AddonLook

P = "alpha.extensions.look."
# What the person picks -> the token shown as its starting color.
PICKS = {"background": "bg_app", "panel": "surface_panel", "text": "text_primary", "brand": "brand", "accent": "accent"}


class LookMaker(QDialog):
    def __init__(self, shell, service):
        super().__init__(shell)
        self.shell, self.service, self.saved_path = shell, service, None
        self.start_theme = shell._theme
        self.picked = {"dark": {}, "light": {}}
        ui = shell.ui
        self.setObjectName("lookMaker")
        self.setWindowTitle(ui(P + "title"))
        root = QVBoxLayout(self)
        root.addWidget(plain_label(ui(P + "hint")))
        form = QGridLayout()
        self.name = TextField()
        self.name.setMaxLength(MAX_NAME)
        self.name.setText(ui(P + "default_name"))
        self.base = SelectField()
        for key in ("dark", "light"):
            self.base.addItem(ui("label." + key), key)
        self.base.setCurrentIndex(0 if shell.colors["surface_panel"] == DARK["surface_panel"]
                                  or QColor(shell.colors["surface_panel"]).lightness() < 128 else 1)
        self.base.currentIndexChanged.connect(self.show_base)
        self._row(form, 0, ui(P + "name"), self.name)
        self._row(form, 1, ui(P + "base"), self.base)
        self.color_buttons = {}
        for row, key in enumerate(PICKS, 2):
            pick, back = ActionButton(), ActionButton(ui(P + "original"))
            pick.setObjectName("lookColor_" + key)
            pick.setIconSize(QSize(28, 18))
            pick.clicked.connect(lambda *_, k=key: self.pick(k))
            back.clicked.connect(lambda *_, k=key: self.set_color(k, None))
            self._row(form, row, ui(P + key), pick)
            form.addWidget(back, row, 2)
            self.color_buttons[key] = pick
        self.text_size, self.corner = QSpinBox(), QSpinBox()
        for row, (box, key, limits, start) in enumerate(((self.text_size, "text_size", LOOK_TEXT_SIZE, TYPE_SIZE["body"]),
                                                         (self.corner, "corner", LOOK_CORNER, RADIUS["control"])), 7):
            box.setRange(*limits)
            box.setValue(start)
            box.valueChanged.connect(self.preview)
            self._row(form, row, ui(P + key), box)
        form.setColumnStretch(1, 1)
        root.addLayout(form)
        self.home = ChoiceField(ui(P + "home"))
        root.addWidget(self.home)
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
        self.show_base()

    @staticmethod
    def _row(form, row, text, field):
        name = plain_label(text)
        name.setWordWrap(False)
        name.setBuddy(field)
        field.setAccessibleName(text)
        form.addWidget(name, row, 0)
        form.addWidget(field, row, 1)

    def look(self):
        size, corner = self.text_size.value(), self.corner.value()
        colors = {base: look_colors(base == "dark", **picked) for base, picked in self.picked.items()}
        order, hidden = (), frozenset()
        if self.home.isChecked():
            layout = self.shell.home_purpose.current_layout()
            order, hidden = layout.home_order, layout.home_hidden
        return AddonLook(tuple(colors["dark"].items()), tuple(colors["light"].items()),
                         size if size != TYPE_SIZE["body"] else None, corner if corner != RADIUS["control"] else None, order, hidden)

    def show_base(self, *_):
        self.shell._theme = self.base.currentData()
        self.preview()

    def set_color(self, key, color):
        picked = self.picked[self.base.currentData()]
        picked.pop(key, None)
        if color is not None:
            picked[key] = color
        self.preview()

    def pick(self, key):
        color = QColorDialog.getColor(QColor(self.shown_color(key)), self, self.color_buttons[key].accessibleName())
        if color.isValid():
            self.set_color(key, color.name())

    def shown_color(self, key):
        base = self.base.currentData()
        return self.picked[base].get(key) or (DARK if base == "dark" else LIGHT)[PICKS[key]]

    def preview(self, *_):
        look = self.look()
        problem = look_problem(look)
        if problem is None:                 # an unreadable program could not be put right again
            self.shell.preview_look(look)
        for key, button in self.color_buttons.items():
            color = self.shown_color(key)
            swatch = QPixmap(28, 18)
            swatch.fill(QColor(color))
            button.setIcon(QIcon(swatch))
            button.setText(color)
        self.status.setText(self.shell.ui("alpha.extensions.reason." + problem) if problem else "")
        self.save_button.setEnabled(problem is None)

    def pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, self.shell.ui(P + "save"))
        if folder:
            self.save(folder)

    def save(self, folder):
        name = self.name.text().strip()
        if not name or not name.isprintable():
            self.status.setText(self.shell.ui("alpha.extensions.reason.bad_text"))
            return
        try:
            done = self.service.save_look(Path(folder), name, self.look())
        except (OSError, ValueError):
            done = {"path": None}
        if done["path"] is None:
            self.status.setText(self.shell.ui(P + "not_saved"))
            return
        self.saved_path = done["path"]
        self.accept()

    def done(self, result):
        self.shell._theme = self.start_theme
        super().done(result)
