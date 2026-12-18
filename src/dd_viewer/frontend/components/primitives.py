"""Common intent-only widgets. Controllers own all service calls."""
from PySide6.QtCore import Qt,Signal
from PySide6.QtWidgets import (QLabel,QLineEdit,QPlainTextEdit,QPushButton,QToolButton,QComboBox,
    QTabBar,QTabWidget,QCheckBox,QScrollArea,QFrame,QVBoxLayout)


def label(text="",*,wrap=True):
    widget=QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(wrap)
    return widget


def bind_label(widget,text):
    widget.setText(text)
    widget.setAccessibleName(text)
    widget.setToolTip(text)


class ActionButton(QPushButton):
    def __init__(self,text="",parent=None):
        super().__init__(text,parent)
        self.setAutoDefault(False)
        self.setAccessibleName(text)


class IntentToolButton(QToolButton):
    def __init__(self,text="",slot=None,parent=None):
        super().__init__(parent)
        bind_label(self,text)
        if slot is not None:
            self.clicked.connect(slot)


class TextField(QLineEdit):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setClearButtonEnabled(True)


class CommittedSearchInput(TextField):
    """Qt preedit never represents an accepted query; controller gates debounce."""
    compositionChanged=Signal(bool)

    def __init__(self,parent=None):
        super().__init__(parent)
        self.composing=False

    def inputMethodEvent(self,event):
        self.composing=bool(event.preeditString()) or bool(event.commitString())
        self.compositionChanged.emit(self.composing)
        super().inputMethodEvent(event)
        self.composing=bool(event.preeditString())
        self.compositionChanged.emit(self.composing)

    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape and not self.composing:
            self.clear()
            event.accept()
            return
        super().keyPressEvent(event)


class SelectField(QComboBox):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setEditable(False)
        self.setMaxVisibleItems(12)


class ChoiceField(QCheckBox):
    """Text is both visible label and keyboard-accessible name."""
    def __init__(self,text="",parent=None):
        super().__init__(text,parent)
        self.setAccessibleName(text)


class SegmentBar(QTabBar):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setUsesScrollButtons(True)
        self.setElideMode(Qt.TextElideMode.ElideRight)


class DetailTabs(QTabWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setUsesScrollButtons(True)
        self.setElideMode(Qt.TextElideMode.ElideRight)


class ReadOnlyText(QPlainTextEdit):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setReadOnly(True)


class ScrollContainer(QScrollArea):
    def __init__(self,parent=None,*,vertical_only=False):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        if vertical_only:
            self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)


class SummaryCard(QFrame):
    """Container only; content/permissions remain in parent screen."""
    def __init__(self,*widgets,parent=None):
        super().__init__(parent)
        self.setProperty("component","summaryCard")
        layout=QVBoxLayout(self)
        layout.setContentsMargins(8,8,8,8)
        for widget in widgets:
            layout.addWidget(widget)
