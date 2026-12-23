"""Resource Manager > saved copy > book: the files of the open copy as pictures.

Files come from the registered game and mods (resource browser, "put in a book") or from the user's
PC. Everything here changes the saved copy only. Lives inside SavedResourcesView like the skins view
and uses its worker, status line, undo and single-image editor.
"""
from PySide6.QtCore import QSize,Qt
from PySide6.QtGui import QIcon,QPixmap
from PySide6.QtWidgets import (QAbstractItemView,QDialog,QDialogButtonBox,QFileDialog,QFormLayout,QHBoxLayout,QInputDialog,
    QLabel,QListView,QListWidget,QListWidgetItem,QVBoxLayout,QWidget)
from dd_viewer.frontend.app.hero_image_preview import preview,preview_image
from dd_viewer.frontend.app.image_edit_dialog import ImageEditDialog
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,SelectField,TextField,label as plain_label
from dd_viewer.frontend.components.window_frame import dress
from dd_viewer.shared.models.saved_books import MAX_TITLE

TILE=112
MAX_TILES=600
MAX_NAMES=6
BUTTONS=("from_game","from_pc","new","edit","recolour","replace","remove","rename")


def names_text(say,values):
    shown=", ".join(values[:MAX_NAMES])
    return say("more",names=shown,count=len(values)-MAX_NAMES) if len(values)>MAX_NAMES else shown


def ask_change(parent,say,scope,change):
    """Show what the check found and ask. True when the user agrees."""
    action=change.action.lower()
    lines=[say("confirm."+action,title=change.title,count=change.count)]
    lines+=[say("warning."+key.lower(),names=names_text(say,names)) for key,names in change.warnings]
    lines.append(scope)
    return confirm(parent,say("action."+action),"\n\n".join(lines))


class BookChoiceDialog(QDialog):
    """Which book the chosen files go to: one that exists, or a new one with a name."""
    def __init__(self,parent,say,books,count,current=None):
        super().__init__(parent)
        self.setObjectName("bookChoiceDialog")
        self.setModal(True)
        self.setWindowTitle(say("put"))
        root=QVBoxLayout(self)
        root.addWidget(plain_label(say("put_intro",count=count)))
        form=QFormLayout()
        self.book=SelectField();self.book.setObjectName("bookChoice")
        self.title=TextField();self.title.setObjectName("bookTitle");self.title.setMaxLength(MAX_TITLE)
        self.book.addItem(say("new"),None)
        for name,copy_id in books:
            self.book.addItem(name,copy_id)
        self.title_label=plain_label(say("title"))
        for label,widget in ((plain_label(say("book")),self.book),(self.title_label,self.title)):
            widget.setAccessibleName(label.text())
            form.addRow(label,widget)
        root.addLayout(form)
        self.buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        self.ok=self.buttons.button(QDialogButtonBox.StandardButton.Ok);self.ok.setText(say("put_ok"))
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(say("cancel"))
        self.buttons.accepted.connect(self.accept);self.buttons.rejected.connect(self.reject)
        root.addWidget(self.buttons)
        self.book.currentIndexChanged.connect(self.update_state)
        self.title.textChanged.connect(self.update_state)
        self.book.setCurrentIndex(max(0,self.book.findData(current)) if current else min(1,len(books)))
        self.update_state()
        dress(self)

    def update_state(self,*_):
        new=self.book.currentData() is None
        self.title.setVisible(new);self.title_label.setVisible(new)
        self.ok.setEnabled(not new or bool(self.title.text().strip()))

    def choose(self):
        """(copy id or None for a new book, title) or None."""
        if self.exec()!=QDialog.DialogCode.Accepted:
            return None
        return self.book.currentData(),self.title.text().strip()


class SavedBookView(QWidget):
    def __init__(self,owner,service,to_browser):
        super().__init__()
        self.setObjectName("savedBook")
        self.owner,self.shell,self.service=owner,owner.shell,service
        self.view=None                         # BookView of the open copy
        self.thumbnails={}                     # path -> QIcon
        self.pending=False
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label();self.intro.setWordWrap(True)
        root.addWidget(self.intro)
        rows=(QHBoxLayout(),QHBoxLayout())
        slots={"from_game":to_browser,"from_pc":self.from_pc,"new":self.new_book,"edit":self.edit,"recolour":self.recolour,
            "replace":self.replace,"remove":self.remove,"rename":self.rename}
        self.buttons={}
        for i,key in enumerate(BUTTONS):
            button=ActionButton(role="primary" if key in ("from_game","edit") else None)
            button.setObjectName("book_"+key)
            button.clicked.connect(lambda *_,run=slots[key]:run())
            rows[i>=3].addWidget(button)
            self.buttons[key]=button
        for row in rows:
            row.addStretch(1)
            root.addLayout(row)
        body=QHBoxLayout()
        self.list=QListWidget()
        self.list.setObjectName("bookPages")
        self.list.setViewMode(QListView.ViewMode.IconMode)
        self.list.setResizeMode(QListView.ResizeMode.Adjust)
        self.list.setMovement(QListView.Movement.Static)
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.list.setUniformItemSizes(True)
        self.list.setIconSize(QSize(TILE,TILE))
        self.list.setGridSize(QSize(TILE+28,TILE+44))
        self.list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.list.setWordWrap(False)
        self.list.setMinimumHeight(420)
        body.addWidget(self.list,3)
        side=QVBoxLayout()
        self.image=QLabel();self.image.setObjectName("bookImage")
        self.info=plain_label();self.info.setWordWrap(True);self.info.setMinimumWidth(220)
        side.addWidget(self.image);side.addWidget(self.info);side.addStretch(1)
        body.addLayout(side,2)
        root.addLayout(body,1)
        self.list.itemSelectionChanged.connect(self.render_selected)
        self.list.itemDoubleClicked.connect(lambda *_:self.edit() if self.buttons["edit"].isEnabled() else None)

    def say(self,key,**values):
        text=self.shell.ui("alpha.resource.book."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"))
        self.list.setAccessibleName(self.say("pages"))
        for key,button in self.buttons.items():
            button.setText(self.say(key));button.setAccessibleName(button.text())
        self.render()

    # -- pages ----------------------------------------------------------
    def load(self):
        """Pages of the copy that is open now; called again when the running task ends."""
        copy=self.owner.view
        if copy is None:
            self.view=None
            self.render()
            return
        if self.view is not None and (self.view.copy_id,self.view.token)==(copy.copy_id,copy.token):
            self.update_buttons()
            return
        def read():
            view=self.service.open(copy.copy_id)
            # QImage may be made in the worker; icons are made in the window's own thread.
            return view,{p.row.path:preview_image(p.image,TILE,TILE) for p in view.pages[:MAX_TILES] if p.image is not None}
        self.pending=not self.owner.run(read,self.show_pages)

    def show_pages(self,found):
        self.view,images=found
        self.thumbnails={path:self.icon(QPixmap.fromImage(image)) for path,image in images.items() if image is not None}
        self.render()
        if self.owner.view is not None and self.view.token!=self.owner.view.token:
            self.pending=True

    @staticmethod
    def icon(pixmap):
        icon=QIcon(pixmap)
        icon.addPixmap(pixmap,QIcon.Mode.Selected)      # no selection tint over the colours
        return icon

    def shown(self):
        text=self.owner.query.text().strip().casefold()
        group=self.owner.group.currentData()
        return [p for p in (self.view.pages if self.view is not None else ()) if group in (None,"ALL",p.row.group)
            and text in p.row.path.casefold()]

    def render(self,*_):
        keep=set(self.selected_paths())
        pages=self.shown()
        self.list.blockSignals(True)
        self.list.clear()
        for page in pages[:MAX_TILES]:
            path=page.row.path
            icon=self.thumbnails.get(path)
            kind=self.shell.ui("alpha.resource.group."+page.row.group.lower())
            item=QListWidgetItem(path.rsplit("/",1)[-1] if icon is not None else f"{path.rsplit('/',1)[-1]}\n({kind})")
            item.setData(Qt.ItemDataRole.UserRole,path)
            item.setToolTip(path)
            if icon is not None:
                item.setIcon(icon)
            self.list.addItem(item)
            item.setSelected(path in keep)
        self.list.blockSignals(False)
        self.hidden=max(0,len(pages)-MAX_TILES)
        self.render_selected()

    def selected_paths(self):
        return [i.data(Qt.ItemDataRole.UserRole) for i in self.list.selectedItems()]

    def pages(self):
        chosen=set(self.selected_paths())
        return [p for p in (self.view.pages if self.view is not None else ()) if p.row.path in chosen]

    def render_selected(self):
        pages=self.pages()
        one=pages[0] if len(pages)==1 else None
        pixmap=preview(one.image,320,260) if one is not None and one.image is not None else None
        self.image.setVisible(pixmap is not None)
        if pixmap is not None:
            self.image.setPixmap(pixmap)
        if one is not None:
            from dd_viewer.frontend.app.saved_resources_view import row_size
            text=one.row.path+"\n"+row_size(one.row)
            if one.image is not None and pixmap is None:
                text+="\n"+self.shell.ui("alpha.resource.preview_limit")
        elif pages:
            text=self.say("chosen",count=len(pages))
        elif self.view is not None:
            text=self.say("pick_hint" if self.view.pages else "empty")
        else:
            text=self.say("no_book") if not self.owner.saved else ""
        if self.hidden:
            text+="\n"+self.say("hidden",count=self.hidden)
        self.info.setText(text)
        self.update_buttons()

    @staticmethod
    def editable(page):
        return page.image is not None and page.image.status=="PNG_READY"

    def update_buttons(self):
        if self.pending and not self.owner.busy:
            self.pending=False
            self.load()
        idle=not self.owner.busy
        ready=idle and self.view is not None and self.owner.view is not None and not self.owner.opened_elsewhere() \
            and self.view.token==self.owner.view.token
        pages=self.pages()
        self.buttons["from_game"].setEnabled(idle)
        self.buttons["new"].setEnabled(idle)
        self.buttons["from_pc"].setEnabled(ready)
        self.buttons["rename"].setEnabled(ready)
        self.buttons["edit"].setEnabled(ready and len(pages)==1 and self.editable(pages[0]))
        self.buttons["replace"].setEnabled(ready and len(pages)==1)
        self.buttons["recolour"].setEnabled(ready and any(map(self.editable,pages)))
        self.buttons["remove"].setEnabled(ready and bool(pages))

    # -- actions --------------------------------------------------------
    def from_pc(self):
        view=self.view
        paths=QFileDialog.getOpenFileNames(self,self.say("from_pc"),"",self.say("image_filter")+" (*.png);;* (*)")[0]
        if not paths:
            return False
        first=self.selected_paths()
        folder,ok=QInputDialog.getText(self,self.say("from_pc"),self.say("pc_folder"),text=first[0].rpartition("/")[0] if first else "")
        if not ok:
            return self.cancelled()
        return self.check(lambda:self.service.check_pick(view.copy_id,view.token,paths,folder))

    def new_book(self):
        title,ok=QInputDialog.getText(self,self.say("new"),self.say("title"))
        return self.check(lambda:self.service.check_new(title)) if ok and title.strip() else self.cancelled()

    def rename(self):
        view=self.view
        title,ok=QInputDialog.getText(self,self.say("rename"),self.say("title"),text=view.title)
        if not ok or not title.strip() or title.strip()==view.title:
            return self.cancelled()
        return self.check(lambda:self.service.check_rename(view.copy_id,view.token,title))

    def edit(self):
        view,page=self.view,self.pages()[0]
        change=ImageEditDialog(self,self.shell,page.image,
            lambda edit:self.owner.service.edit_image(view.copy_id,view.token,page.row.path,edit),
            **self.owner.other_pictures(view.copy_id,[p.row for p in view.pages],page.row.path)).choose()
        if change is None:
            return self.cancelled()
        self.owner.approve(change)
        return True

    def recolour(self):
        view=self.view
        pages=[p for p in self.pages() if self.editable(p)]
        edit=ImageEditDialog(self,self.shell,pages[0].image,
            lambda edit:self.owner.service.edit_image(view.copy_id,view.token,pages[0].row.path,edit),colours_only=True).choose_edit()
        if edit is None:
            return self.cancelled()
        paths=[p.row.path for p in pages]
        return self.check(lambda:self.service.check_recolour(view.copy_id,view.token,paths,edit))

    def replace(self):
        path=self.pages()[0].row.path
        source=self.owner.pick_file(self.say("replace"),path)
        return self.owner.check("REPLACE",path,source) if source else self.cancelled()

    def remove(self):
        view,paths=self.view,self.selected_paths()
        return self.check(lambda:self.service.check_remove(view.copy_id,view.token,paths))

    def cancelled(self):
        self.owner.status.setText(self.owner.say("cancelled"))
        return False

    def check(self,call):
        started=self.owner.run(call,self.approve)
        if started:
            self.owner.status.setText(self.say("working"))
        return started

    def approve(self,change):
        if not ask_change(self,self.say,self.owner.say("confirm.scope"),change):
            return self.cancelled()
        def stored(view):
            if change.token is None:             # a new book: list the copies again and open this one
                self.owner.present(str(view.copy_id))
            else:
                self.owner.show_view(view,self.say("done."+change.action.lower(),title=change.title,count=change.count))
                if change.action=="RENAME":
                    self.owner.present(str(view.copy_id))
        return self.owner.run(lambda:self.service.apply(change),stored)
