"""Explicit non-destructive modal defaults. No approval tokens or mutations."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox,QDialog,QVBoxLayout,QHBoxLayout,QDialogButtonBox
from dd_viewer.frontend.components.primitives import ChoiceField,ActionButton
from dd_viewer.frontend.components.window_frame import dress


def question(parent,title,message,*,allow_discard=False):
    box=QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle(title)
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(message)
    buttons=QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No
    if allow_discard:
        buttons|=QMessageBox.StandardButton.Cancel
    box.setStandardButtons(buttons)
    default=QMessageBox.StandardButton.Cancel if allow_discard else QMessageBox.StandardButton.No
    box.setDefaultButton(default)
    box.setEscapeButton(default)
    dress(box)
    return QMessageBox.StandardButton(box.exec())


def confirm(parent,title,message):
    return question(parent,title,message)==QMessageBox.StandardButton.Yes


class MultiSelectDialog(QDialog):
    """Draft choices; no applied state until accepted. Empty choice is valid."""
    def __init__(self,parent,*,title,options,selected,labels):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.options=tuple(options)
        keys=tuple(key for key,_ in self.options)
        if len(set(keys))!=len(keys) or not set(selected)<=set(keys):
            raise ValueError("invalid option identity")
        self._checks={}
        layout=QVBoxLayout(self)
        row=QHBoxLayout()
        self.all_button=ActionButton(labels["all"])
        self.clear_button=ActionButton(labels["clear"])
        self.all_button.clicked.connect(lambda:self.set_all(True))
        self.clear_button.clicked.connect(lambda:self.set_all(False))
        row.addWidget(self.all_button)
        row.addWidget(self.clear_button)
        layout.addLayout(row)
        for key,text in self.options:
            box=ChoiceField(text)
            box.setChecked(key in selected)
            self._checks[key]=box
            layout.addWidget(box)
        self.buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        done=self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        cancel=self.buttons.button(QDialogButtonBox.StandardButton.Cancel)
        done.setText(labels["apply"])
        cancel.setText(labels["cancel"])
        done.setAccessibleName(done.text())
        cancel.setAccessibleName(cancel.text())
        cancel.setDefault(True)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        dress(self)

    def set_all(self,enabled):
        for box in self._checks.values():
            box.setChecked(enabled)

    def selected(self):
        return tuple(key for key,_ in self.options if self._checks[key].isChecked())

    def choose(self):
        return self.selected() if self.exec()==QDialog.DialogCode.Accepted else None
