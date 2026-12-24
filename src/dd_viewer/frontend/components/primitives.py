"""Common intent-only widgets. Controllers own all service calls."""
from PySide6.QtCore import Qt,Signal
from PySide6.QtWidgets import (QLabel,QLineEdit,QPlainTextEdit,QPushButton,QToolButton,QComboBox,QStyledItemDelegate,
    QTabBar,QTabWidget,QCheckBox,QScrollArea,QFrame,QLayout,QVBoxLayout,QHBoxLayout)


def label(text="",*,wrap=True):
    widget=QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(wrap)
    return widget


def bind_label(widget,text):
    widget.setText(text)
    widget.setAccessibleName(text)
    widget.setToolTip(text)


def leave_layout(widget):
    """Take a widget out of the layout that holds it. Call this before giving it to another layout or parent.

    Otherwise Qt deletes the old layout item by itself and PySide 6.11 may keep its address; a later list entry at
    the same address can then end the program in QListWidget.clear().
    """
    parent=widget.parentWidget()
    layout=parent.layout() if parent is not None else None
    if layout is None:
        return
    for holder in (layout,*layout.findChildren(QLayout)):
        if holder.indexOf(widget)>=0:
            holder.removeWidget(widget)
            return


class ActionButton(QPushButton):
    def __init__(self,text="",parent=None,*,role=None):
        super().__init__(text,parent)
        self.setAutoDefault(False)
        self.setAccessibleName(text)
        if role not in (None,"primary","secondary"):
            raise ValueError("unknown action role")
        if role is not None:
            self.setProperty("actionRole",role)


def present_toggle(button,selected,action_text):
    """Render confirmed selection, not a speculative click or new permission."""
    button.setProperty("intentSelected",bool(selected))
    button.setAccessibleName(action_text)
    button.setToolTip(action_text)
    button.style().unpolish(button)
    button.style().polish(button)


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
        self.preedit=""

    def typed_text(self):
        """What is on the screen, for suggestions only: a syllable still being written counts, a lone letter (ㅅ) does not."""
        text=self.text()
        if not self.preedit or all("\u3131"<=c<="\u318e" for c in self.preedit):
            return text
        at=self.cursorPosition()
        return text[:at]+self.preedit+text[at:]

    def inputMethodEvent(self,event):
        self.preedit=event.preeditString()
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
        self.setMaxVisibleItems(16)
        self.setItemDelegate(QStyledItemDelegate(self))   # lets the stylesheet space the rows


def add_exact_picker_rows(layout,search,source,load,next_button,choices,open_button):
    """Keep long exact record identities in the model; compact the visible picker."""
    first=QHBoxLayout()
    second=QHBoxLayout()
    for combo in (source,choices):
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(8)
        combo.setMinimumWidth(0)
        combo.currentTextChanged.connect(combo.setToolTip)
    first.addWidget(search,1)
    first.addWidget(source,1)
    first.addWidget(load)
    first.addWidget(next_button)
    second.addWidget(choices,1)
    second.addWidget(open_button)
    layout.addLayout(first)
    layout.addLayout(second)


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


class SegmentChoice(SegmentBar):
    """Stable typed choice values; disabled choices cannot be user selected."""
    @property
    def currentIndexChanged(self):
        return self.currentChanged

    def addItem(self,text,value):
        index=self.addTab(text.replace("&","&&"))     # a single & marks a shortcut letter
        self.setTabData(index,value)
        return index

    def findData(self,value):
        return next((i for i in range(self.count()) if self.tabData(i)==value),-1)

    def currentData(self):
        return self.tabData(self.currentIndex()) if self.currentIndex()>=0 else None

    def itemText(self,index):
        return self.tabText(index).replace("&&","&")

    def setItemText(self,index,text):
        self.setTabText(index,text.replace("&","&&"))
        self.setTabToolTip(index,text)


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


def titled_card(title):
    """Card with a title strip. Returns the card and the layout for its content."""
    card=QFrame()
    card.setProperty("component","summaryCard")
    outer=QVBoxLayout(card)
    outer.setContentsMargins(1,1,1,1)
    outer.setSpacing(0)
    title.setObjectName("homePurposeTitle")
    outer.addWidget(title)
    body=QVBoxLayout()
    body.setContentsMargins(16,12,16,16)
    body.setSpacing(8)
    outer.addLayout(body,1)
    return card,body


class SummaryCard(QFrame):
    """Container only; content/permissions remain in parent screen."""
    def __init__(self,*widgets,parent=None):
        super().__init__(parent)
        self.setProperty("component","summaryCard")
        layout=QVBoxLayout(self)
        layout.setContentsMargins(16,14,16,14)
        for widget in widgets:
            layout.addWidget(widget)
