"""Pop-ups under the top search box: recent searches and the detailed search options."""
from PySide6.QtCore import QEvent,QObject,QPoint,Qt
from PySide6.QtWidgets import QFrame,QListWidget,QVBoxLayout

MAX_SHOWN=8


class RecentSearches(QObject):
    """Recent searches appear when the empty search box is clicked, as on web search pages.

    The list is a plain child of the window, so the search box keeps the keyboard (and Korean
    input) while it is open."""
    def __init__(self,shell):
        super().__init__(shell)
        self.shell,self.field=shell,shell.search
        self.list=QListWidget(shell.centralWidget())
        self.list.setObjectName("recentSearches")
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.itemClicked.connect(self.choose)
        self.list.hide()
        self.field.installEventFilter(self)
        self.field.textChanged.connect(self.update)

    def texts(self):
        service,settings=self.shell.settings_service,self.shell.applied_settings
        if service is None or not settings.history_enabled:
            return ()
        return tuple(service.history().data)[:MAX_SHOWN]

    def update(self,*_):
        if self.field.text() or not self.field.hasFocus():
            self.list.hide()

    def show(self):
        texts=self.texts()
        if self.field.text() or not self.field.isEnabled() or not texts:
            self.list.hide()
            return
        self.list.clear()
        self.list.addItems(texts)
        self.list.setAccessibleName(self.shell.ui("hint.recent_searches"))
        height=sum(self.list.sizeHintForRow(i) for i in range(self.list.count()))+2*self.list.frameWidth()+8
        corner=self.field.mapTo(self.list.parentWidget(),QPoint(0,self.field.height()+2))
        self.list.setGeometry(corner.x(),corner.y(),self.field.width(),height)
        self.list.show()
        self.list.raise_()

    def choose(self,item):
        text=item.text()
        self.list.hide()
        self.shell.use_history(text)

    def eventFilter(self,watched,event):
        kind=event.type()
        if kind==QEvent.Type.MouseButtonRelease:
            self.show()
        elif kind in (QEvent.Type.FocusOut,QEvent.Type.Resize):
            self.list.hide()
        elif kind==QEvent.Type.KeyPress and not self.field.composing:
            key=event.key()
            if key==Qt.Key.Key_Down and not self.list.isVisible():
                self.show()
                return self.list.isVisible()
            if self.list.isVisible():
                if key in (Qt.Key.Key_Down,Qt.Key.Key_Up):
                    step=1 if key==Qt.Key.Key_Down else -1
                    self.list.setCurrentRow(max(0,min(self.list.count()-1,self.list.currentRow()+step)))
                    return True
                if key in (Qt.Key.Key_Return,Qt.Key.Key_Enter) and self.list.currentItem() is not None:
                    self.choose(self.list.currentItem())
                    return True
                if key==Qt.Key.Key_Escape:
                    self.list.hide()
                    return True
        return False


class OptionsPopup(QFrame):
    """Keeps the search options for the whole run. (A menu deletes the widget it shows.)"""
    def __init__(self,shell,content):
        super().__init__(shell,Qt.WindowType.Popup)
        self.setObjectName("searchOptions")
        layout=QVBoxLayout(self)
        layout.setContentsMargins(4,4,4,4)
        layout.addWidget(content)
        content.show()

    def open_under(self,anchor):
        self.adjustSize()
        corner=anchor.mapToGlobal(anchor.rect().bottomRight())
        self.move(corner.x()-self.width(),corner.y()+2)
        self.show()
