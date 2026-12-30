"""The one book (saved copy) every part of the Resource Manager works on.

Pictures, texts, colours, fonts and sounds picked or changed in any area go to the book chosen here, so
they are exported together as one mod. Reads and writes run on the saved-copy view's worker.
"""
from uuid import UUID
from PySide6.QtCore import QTimer,Signal
from PySide6.QtWidgets import QHBoxLayout,QInputDialog,QWidget
from dd_viewer.frontend.components.primitives import ActionButton,SelectField,label as plain_label


class WorkBook(QWidget):
    changed=Signal()                        # another book, or new contents of the same one
    busy_changed=Signal()

    def __init__(self,shell,edits,contents,open_book,export):
        """``contents(copy_id)`` → (SavedCopyView, colours, texts, fonts, sound events, layouts, skill art, pages), called on
        the worker. ``pages``: {path in small letters: (path, group, SHA-256, small QImage or None)}."""
        super().__init__()
        self.setObjectName("workBook")
        self.shell,self.edits,self.contents=shell,edits,contents
        self.view,self.colours,self.texts,self.fonts,self.events,self.layouts,self.arts,self.pages=None,{},{},{},{},{},{},{}
        row=QHBoxLayout(self)
        row.setContentsMargins(0,0,0,0)
        self.label=plain_label()
        self.copy=SelectField();self.copy.setObjectName("workBookCopy")
        row.addWidget(self.label);row.addWidget(self.copy,1)
        self.buttons={}
        for key,slot in (("undo",self.undo),("open",lambda:open_book(self.copy_id)),("export",export)):
            button=ActionButton()
            button.setObjectName("workBook_"+key)
            button.clicked.connect(lambda *_,run=slot:run())
            row.addWidget(button)
            self.buttons[key]=button
        self.say_status=lambda text:None    # the area on screen sets this
        self.copy.currentIndexChanged.connect(lambda *_:self.load())
        edits.idle=(self.worker_free,)
        self.update_buttons()

    def say(self,key,**values):
        text=self.shell.ui("alpha.resource.work."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.label.setText(self.say("label"));self.copy.setAccessibleName(self.label.text())
        for key,button in self.buttons.items():
            button.setText(self.say(key));button.setAccessibleName(button.text())
        if self.copy.count():
            self.copy.setItemText(0,self.say("new"))

    @property
    def copy_id(self):
        return self.copy.currentData()

    @property
    def token(self):
        return self.view.token if self.view is not None else None

    def worker_free(self):
        self.update_buttons()
        self.busy_changed.emit()

    def update_buttons(self):
        idle=not self.edits.busy
        self.copy.setEnabled(idle)
        self.buttons["undo"].setEnabled(idle and self.view is not None and self.view.can_undo)
        self.buttons["open"].setEnabled(self.copy_id is not None)

    # -- the list -------------------------------------------------------
    def refresh(self,want=None,message=None):
        """Read the list again; other screens may have saved, opened or deleted copies."""
        def show(saved):
            keep=want or self.copy_id
            self.copy.blockSignals(True)
            self.copy.clear()
            self.copy.addItem(self.say("new"),None)
            for row in saved:
                if not row.opened:          # open in the Workspace editor: saving there would undo this
                    self.copy.addItem(self.edits.copy_name(row),str(row.workspace_id))
            self.copy.setCurrentIndex(max(0,self.copy.findData(keep)) if keep else 0)
            self.copy.blockSignals(False)
            self.reload(message)
        self.edits.list_for(show)

    def reload(self,message=None):
        # The worker is free again only after the result that asked for this was handled.
        QTimer.singleShot(0,lambda:self.load(message))

    def load(self,message=None):
        copy_id=self.copy_id
        if copy_id is None:
            self.view,self.colours,self.texts,self.fonts,self.events,self.layouts,self.arts,self.pages=None,{},{},{},{},{},{},{}
            self.changed.emit();self.update_buttons()
            return
        def show(found):
            self.view,colours,texts,self.fonts,self.events,self.layouts,self.arts,self.pages=found
            self.colours={d.name:d for d in colours}
            self.texts={(t.language,t.key):t.texts for t in texts}
            self.changed.emit()
            if message:
                self.say_status(message)
        self.edits.run(lambda:self.contents(UUID(copy_id)),show,self.say_status)

    # -- changes --------------------------------------------------------
    def target(self):
        """(copy id, token, title) for a change, asking the name of a new book; None when cancelled."""
        if self.view is not None:
            return self.view.copy_id,self.view.token,""
        title,ok=QInputDialog.getText(self,self.say("new"),self.shell.ui("alpha.resource.book.title"))
        title=title.strip()
        return (None,None,title) if ok and title else None

    def store(self,apply,change,message):
        """Store a checked change and show the book again."""
        return self.run(lambda:apply(change),lambda view:self.refresh(str(view.copy_id),message))

    def undo(self):
        view=self.view
        return view is not None and self.run(lambda:self.edits.service.undo(view.copy_id,view.token),
            lambda _:self.reload(self.edits.say("done.undo")))

    def run(self,call,finish):
        started=self.edits.run(call,finish,self.say_status)
        self.update_buttons()
        return started
