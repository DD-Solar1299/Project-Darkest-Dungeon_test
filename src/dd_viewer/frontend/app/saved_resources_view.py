"""Resource Manager > saved copy: last resource edits after Mod Builder and before Export Mod.

Lists the files of a saved Workspace copy and lets the user replace, add, remove and undo. Every
change is checked first and asks for approval with the result of that check. A copy that is open
in the Workspace editor is shown but not changed here, because saving it there would overwrite
the change. Original game and mod files are never written.
"""
from uuid import UUID
from PySide6.QtCore import Qt,QThreadPool,QTimer,Signal
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,QHeaderView,
    QAbstractItemView,QFileDialog,QInputDialog,QLabel)
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.app.image_edit_dialog import ImageEditDialog
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.app.saved_book_view import SavedBookView
from dd_viewer.frontend.app.saved_skins_view import SavedSkinsView
from dd_viewer.frontend.components.primitives import ActionButton,SegmentChoice,SelectField,TextField,label as plain_label
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.contracts.workspace_copy import CopyProjectsView
from dd_viewer.shared.contracts.workspace_store import StoreIntent,StoreOperation
from dd_viewer.shared.models.address import parse_address
from dd_viewer.shared.models.resource_browser import GROUPS
from dd_viewer.shared.models.saved_resources import EXPORT_ADDRESS,MOD_BUILDER_ADDRESS,REFUSALS


def size_text(size):
    for unit in ("B","KB","MB"):
        if size<1024 or unit=="MB":
            return f"{size:,} B" if unit=="B" else f"{size:,.1f} {unit}"
        size/=1024


def row_size(row):
    size=size_text(row.size_bytes)
    return f"{row.dimensions[0]}×{row.dimensions[1]} · {size}" if row.dimensions else size


class SavedResourcesView(QWidget):
    _done=Signal(object,object,object)     # (finish, result, error) from the worker thread

    def __init__(self,shell,bridge,service,skins,books,to_browser,named=str):
        super().__init__()
        self.setObjectName("savedResources")
        self.shell,self.bridge,self.service=shell,bridge,service
        self.named=named       # source label -> the name the user registered
        self.idle=()           # called when the worker is free again
        self.saved=()          # SavedProjectRow list from the Workspace session
        self.view=None         # SavedCopyView
        self.content=None
        self.wanted=None       # copy id from an address, opened when the list arrives
        self.task_id=None
        self.list_pending=False
        self.after_list=None   # one caller that only needs the list (resource browser)
        self.failed=None       # where an error of the running work is reported, when not here
        self.busy=False
        self.pool=QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self._finished)
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label();self.intro.setWordWrap(True)
        root.addWidget(self.intro)
        top=QHBoxLayout()
        self.copy_label=plain_label()
        self.copy=SelectField();self.copy.setObjectName("savedCopy")
        self.group=SelectField();self.group.setObjectName("savedGroup")
        self.query=TextField();self.query.setObjectName("savedQuery")
        self.mode=SegmentChoice();self.mode.setObjectName("savedMode")
        self.mode.addItem("","files");self.mode.addItem("","book");self.mode.addItem("","skins")
        top.addWidget(self.copy_label);top.addWidget(self.copy,2);top.addWidget(self.mode)
        top.addWidget(self.group);top.addWidget(self.query,1)
        root.addLayout(top)
        actions=QHBoxLayout()
        self.replace_button=self._button("savedReplace",lambda:self.replace_file(),"primary")
        self.edit_button=self._button("savedEditImage",lambda:self.edit_image())
        self.add_button=self._button("savedAdd",lambda:self.add_file())
        self.remove_button=self._button("savedRemove",lambda:self.remove_file())
        self.undo_button=self._button("savedUndo",lambda:self.undo())
        self.builder_button=self._button("savedToBuilder",lambda:self.shell.open_address(MOD_BUILDER_ADDRESS))
        self.export_button=self._button("savedToExport",lambda:self.shell.open_address(EXPORT_ADDRESS))
        for b in (self.replace_button,self.edit_button,self.add_button,self.remove_button,self.undo_button):
            actions.addWidget(b)
        actions.addStretch(1)
        actions.addWidget(self.builder_button);actions.addWidget(self.export_button)
        root.addLayout(actions)
        self.status=plain_label();self.status.setObjectName("savedStatus");self.status.setWordWrap(True)
        root.addWidget(self.status)
        self.file_view=QWidget()
        body=QHBoxLayout(self.file_view)
        body.setContentsMargins(0,0,0,0)
        self.table=QTableWidget(0,3)
        self.table.setObjectName("savedTable")
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.setWordWrap(False)
        self.table.verticalHeader().hide()
        header=self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        self.table.setColumnWidth(0,330);self.table.setColumnWidth(1,120)
        self.table.setMinimumHeight(420)
        body.addWidget(self.table,3)
        side=QVBoxLayout()
        self.image=QLabel();self.image.setObjectName("savedImage")
        self.info=plain_label();self.info.setWordWrap(True);self.info.setMinimumWidth(220)
        side.addWidget(self.image);side.addWidget(self.info);side.addStretch(1)
        body.addLayout(side,2)
        root.addWidget(self.file_view,1)
        self.skin_view=SavedSkinsView(self,skins)
        root.addWidget(self.skin_view,1)
        self.book_view=SavedBookView(self,books,to_browser)
        root.addWidget(self.book_view,1)
        self.copy.currentIndexChanged.connect(lambda *_:self.open_copy(self.copy.currentData()))
        self.group.currentIndexChanged.connect(self.filter_changed)
        self.query.textChanged.connect(self.filter_changed)
        self.table.currentCellChanged.connect(lambda r,_c,p,_p:self.select_row() if r!=p else None)
        self.mode.currentIndexChanged.connect(lambda *_:self.show_mode())
        self.show_mode()
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.translate()

    def show_mode(self):
        mode=self.mode.currentData()
        for widget in (self.file_view,self.replace_button,self.edit_button,self.add_button,self.remove_button):
            widget.setVisible(mode=="files")
        self.group.setVisible(mode!="skins");self.query.setVisible(mode!="skins")
        self.skin_view.setVisible(mode=="skins")
        self.book_view.setVisible(mode=="book")
        self.load_mode()

    def load_mode(self):
        """Read the open copy again for the skins or book part when that is the one on screen."""
        active={"skins":self.skin_view,"book":self.book_view}.get(self.mode.currentData())
        if active is not None:
            active.load()

    def filter_changed(self,*_):
        self.render_files()
        self.book_view.render()

    @staticmethod
    def _button(name,slot,role=None):
        button=ActionButton(role=role)
        button.setObjectName(name)
        button.clicked.connect(slot)
        return button

    def say(self,key,**values):
        text=self.shell.ui("alpha.resource.saved."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"))
        self.copy_label.setText(self.say("copy"))
        self.copy.setAccessibleName(self.copy_label.text())
        self.query.setPlaceholderText(self.shell.ui("alpha.resource.search_placeholder"))
        self.query.setAccessibleName(self.query.placeholderText())
        for button,key in ((self.replace_button,"replace"),(self.edit_button,"edit_image"),(self.add_button,"add"),(self.remove_button,"remove"),
                (self.undo_button,"undo"),(self.builder_button,"to_builder"),(self.export_button,"to_export")):
            button.setText(self.say(key));button.setAccessibleName(button.text())
        self.mode.setItemText(0,self.say("mode.files"));self.mode.setItemText(1,self.say("mode.book"));self.mode.setItemText(2,self.say("mode.skins"))
        self.skin_view.translate();self.book_view.translate()
        current=self.group.currentData()
        self.group.blockSignals(True)
        self.group.clear()
        for value in ("ALL",*GROUPS):
            self.group.addItem(self.shell.ui("alpha.resource.group."+value.lower()),value)
        self.group.setCurrentIndex(max(0,self.group.findData(current)))
        self.group.blockSignals(False)
        self.table.setHorizontalHeaderLabels([self.shell.ui("alpha.resource.col."+k) for k in ("path","group","size")])
        self.render_files()
        self.render_content()

    # -- saved copies ---------------------------------------------------
    def present(self,copy_id=None):
        """Show the view with a fresh list; other screens may have saved, opened or deleted copies."""
        if copy_id is not None:
            self.wanted=copy_id
        self.request_list()

    def list_for(self,use):
        """Give the current list of saved copies to ``use`` without opening one here."""
        self.after_list=use
        self.request_list()

    def request_list(self):
        if self.bridge is None:
            self.status.setText(self.shell.ui("alpha.resource.no_data"))
            return
        if self.task_id is not None or not self.bridge.accepting:
            self.list_pending=True
            self.status.setText(self.shell.ui("alpha.resource.waiting"))
            return
        self.list_pending=False
        try:
            self.task_id=self.bridge.submit(ReadCommand(ReadOperation.WORKSPACE,workspace=StoreIntent(StoreOperation.LIST))).operation_id
        except ValueError:
            self.status.setText(self.shell.ui("status.task_request_rejected"))

    def completed(self,event,result):
        if event.task.operation_id==self.task_id:
            self.task_id=None
            if result.status is ResultStatus.OK and isinstance(result.data,CopyProjectsView):
                if self.after_list is not None:
                    use,self.after_list=self.after_list,None
                    self.saved=tuple(result.data.saved)
                    use(self.saved)
                else:
                    self.show_saved(result.data.saved)
            else:
                self.after_list=None
                self.status.setText(self.shell.ui("alpha.resource.failed"))
        if self.list_pending and self.task_id is None:
            QTimer.singleShot(0,lambda:self.request_list() if self.list_pending else None)

    def show_saved(self,rows):
        self.saved=tuple(rows)
        keep=self.wanted or (str(self.view.copy_id) if self.view is not None else None)
        self.wanted=None
        self.copy.blockSignals(True)
        self.copy.clear()
        for row in self.saved:
            self.copy.addItem(self.copy_name(row),str(row.workspace_id))
        index=self.copy.findData(keep) if keep else 0
        self.copy.setCurrentIndex(index)
        self.copy.blockSignals(False)
        if not self.saved:
            self.view=self.content=None
            self.render_files();self.render_content();self.load_mode()
            self.status.setText(self.say("none"))
        elif index<0:
            # An address or an earlier choice names a copy that is gone; never open another one silently.
            self.view=self.content=None
            self.render_files();self.render_content();self.load_mode()
            self.status.setText(self.say("refused.copy_missing"))
        else:
            self.open_copy(self.copy.currentData())

    def copy_name(self,row):
        """Mod name first; a copy without one is told apart by its first files."""
        return self.say("copy_row",saved_at=row.saved_at.replace("T"," ")[:16],count=len(row.paths),
            names=row.title or ", ".join(p.rsplit("/",1)[-1] for p in row.paths[:2]))

    def opened_elsewhere(self):
        return self.view is not None and any(r.workspace_id==self.view.copy_id and r.opened for r in self.saved)

    def open_copy(self,copy_id):
        if copy_id:
            self.run(lambda:self.service.open(UUID(copy_id)),self.show_view)

    def show_view(self,view,message=None):
        same=self.view is not None and self.view.copy_id==view.copy_id
        path=self.selected_path() if same else None
        self.view=view
        self.content=None
        self.render_files(select=path)
        self.select_row()
        if self.opened_elsewhere():
            self.status.setText(self.say("opened"))
        else:
            self.status.setText(message or self.say("summary",title=view.title or self.say("untitled"),count=len(view.files),
                size=size_text(sum(f.size_bytes for f in view.files))))
        self.load_mode()

    # -- background work ------------------------------------------------
    def run(self,call,finish,failed=None):
        """``failed(text)`` shows an error elsewhere; without it the status line here does."""
        if self.busy:
            return False
        self.busy,self.failed=True,failed
        self.update_buttons()
        def work():
            try:
                result,error=call(),None
            except Exception as problem:       # reported below; the worker thread must not die silently
                result,error=None,problem
            self._done.emit(finish,result,error)
        self.pool.start(work)
        return True

    def _finished(self,finish,result,error):
        self.busy=False
        if error is None:
            finish(result)
        else:
            reason=getattr(error,"reason",None)
            (self.failed or self.status.setText)(self.say("refused."+(reason if reason in REFUSALS else "not_saved"),
                detail=getattr(error,"detail","") or ""))
            if reason=="changed":
                self.request_list()
        self.update_buttons()
        for call in self.idle:
            call()

    # -- files ----------------------------------------------------------
    def selected_path(self):
        item=self.table.item(self.table.currentRow(),0)
        return item.text() if item is not None else None

    def render_files(self,*_,select=None):
        select=select or self.selected_path()
        text=self.query.text().strip().casefold()
        group=self.group.currentData()
        rows=[r for r in (self.view.files if self.view is not None else ()) if group in (None,"ALL",r.group)
            and text in r.path.casefold()]
        self.table.blockSignals(True)
        self.table.setRowCount(len(rows))
        self.table.setCurrentCell(-1,-1)
        for i,row in enumerate(rows):
            for col,value in enumerate((row.path,self.shell.ui("alpha.resource.group."+row.group.lower()),row_size(row))):
                item=QTableWidgetItem(value)
                item.setToolTip(value)
                self.table.setItem(i,col,item)
            if row.path==select:
                self.table.setCurrentCell(i,0)
        self.table.blockSignals(False)
        if self.content is not None and self.selected_path()!=self.content.row.path:
            self.content=None
            self.render_content()
        self.update_buttons()

    def select_row(self):
        path=self.selected_path()
        self.content=None
        self.render_content()
        if self.view is None or path is None:
            return
        def show(content):
            if self.selected_path()==content.row.path:
                self.content=content
                self.render_content()
            else:
                self.select_row()             # the user moved on while this one was loading
        copy_id=self.view.copy_id
        self.run(lambda:self.service.file(copy_id,path),show)

    def render_content(self):
        content=self.content
        pixmap=preview(content.image,320,260) if content is not None and content.image is not None else None
        self.image.setVisible(pixmap is not None)
        if pixmap is not None:
            self.image.setPixmap(pixmap)
        lines=[]
        if content is not None:
            lines=[content.row.path.rsplit("/",1)[-1],row_size(content.row)]
            if content.image is not None and pixmap is None:
                lines.append(self.shell.ui("alpha.resource.preview_limit"))
            if content.used_by:
                lines.append(self.say("used_by",names=", ".join(p.rsplit("/",1)[-1] for p in content.used_by)))
        self.info.setText("\n".join(lines))
        self.update_buttons()

    def update_buttons(self):
        ready=self.view is not None and not self.busy and not self.opened_elsewhere()
        chosen=ready and self.selected_path() is not None
        self.replace_button.setEnabled(chosen)
        self.edit_button.setEnabled(chosen and self.content is not None and self.content.image is not None
            and self.content.image.status=="PNG_READY")
        self.remove_button.setEnabled(chosen and len(self.view.files)>1)
        self.add_button.setEnabled(ready)
        self.undo_button.setEnabled(ready and self.view.can_undo)
        self.skin_view.update_buttons();self.book_view.update_buttons()
        routes=self.shell.state.service
        for button,address in ((self.builder_button,MOD_BUILDER_ADDRESS),(self.export_button,EXPORT_ADDRESS)):
            button.setVisible(routes.resolve_menu(parse_address(address).route_id).supported)

    # -- changes --------------------------------------------------------
    def pick_file(self,title,path=None):
        suffix="*."+path.rsplit(".",1)[-1] if path and "." in path else "*"
        return QFileDialog.getOpenFileName(self,title,"",f"{suffix} ({suffix})")[0]

    def replace_file(self):
        path=self.selected_path()
        source=self.pick_file(self.say("replace"),path) if path else None
        return self.check("REPLACE",path,source) if source else False

    def other_pictures(self,copy_id,rows,path):
        """PNGs of the copy that can be put on the one that is edited."""
        return {"pictures":tuple(f.path for f in rows if f.dimensions and f.path!=path),
            "load":lambda p:self.service.content(copy_id,p)}

    def edit_image(self):
        content,view=self.content,self.view
        if content is None or view is None or preview(content.image,320,260) is None:
            return False
        change=ImageEditDialog(self,self.shell,content.image,
            lambda edit:self.service.edit_image(view.copy_id,view.token,content.row.path,edit),
            **self.other_pictures(view.copy_id,view.files,content.row.path)).choose()
        if change is None:
            self.status.setText(self.say("cancelled"))
            return False
        self.approve(change)
        return True

    def add_file(self):
        source=self.pick_file(self.say("add"))
        if not source:
            return False
        current=self.selected_path() or ""
        folder=current.rpartition("/")[0]
        name=source.replace("\\","/").rsplit("/",1)[-1]
        path,ok=QInputDialog.getText(self,self.say("add"),self.say("add_path"),text=(folder+"/" if folder else "")+name)
        return self.check("ADD",path,source) if ok and path.strip() else False

    def remove_file(self):
        path=self.selected_path()
        return self.check("REMOVE",path) if path else False

    def check(self,action,path,source=None):
        view=self.view
        return self.run(lambda:self.service.check(action,view.copy_id,view.token,path,source),self.approve)

    def approve(self,change):
        lines=[self.say("confirm."+change.action.lower(),path=change.path)]
        if change.action=="REPLACE":
            lines.append(f"{row_size(change.before)} → {row_size(change.after)}")
        for warning in change.warnings:
            lines.append(self.say("warning."+warning.lower(),names=", ".join(
                change.old_loc2 if warning=="OLD_LOC2" else change.used_by)))
        lines.append(self.say("confirm.scope"))
        if confirm(self,self.say(change.action.lower()),"\n\n".join(lines)):
            self.run(lambda:self.service.apply(change),
                lambda view:self.show_view(view,self.say("done."+change.action.lower(),path=change.path)))
        else:
            self.status.setText(self.say("cancelled"))

    def undo(self):
        view=self.view
        if view is None:
            return False
        return self.run(lambda:self.service.undo(view.copy_id,view.token),lambda v:self.show_view(v,self.say("done.undo")))
