"""Catalog screen for non-hero categories (trinkets, monsters, dungeons, town buildings, curios,
quirks, diseases).

One screen serves every category: a searchable list on the left and the selected record on
the right. Every cross-reference is a button whose internal dd1:// address is opened through
AppShell.open_address, so back/forward history and shortcuts work the same as for menus.
Read only: requests go through the TaskBridge (CATALOG_LIST / CATALOG_DETAIL); no direct
storage or filesystem access.
"""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QSplitter,QGroupBox,
    QGridLayout,QLabel,QScrollArea,QFrame)
from dd_viewer.frontend.components.primitives import ActionButton,TextField,label as plain_label
from dd_viewer.frontend.components.record_list import Column,Record,RecordList
from dd_viewer.frontend.app.list_pictures import ListPictures,picture_key
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.frontend.app.document_link import document_button
from dd_viewer.frontend.app.source_text import source_name,source_text
from dd_viewer.frontend.ui_language import from_text
from dd_viewer.shared.models.catalog import CATEGORY_BY_ROUTE,CatalogList,CatalogDetail,MAX_TEXT
from dd_viewer.frontend.app.hero_image_preview import preview

MAX_LINKS=40
COLUMNS={"monster":(("hp",60,True),("spd",60,True)),"trinket":(("rarity",110,False),),"quirk":(("quirk",80,False),),
    "dungeon":(("groups",100,True),)}
PICTURED=("monster","trinket","dungeon","item","building","curio")     # the other categories have no picture of their own


class CatalogPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.setObjectName("catalogPanel")
        self.shell,self.bridge=shell,bridge
        self.category=None
        self.items=()
        self.detail=None
        self.task_id=None
        self.task_kind=None
        self.queued=None
        self.pending_select=None
        self.loaded_category=None
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        row=QHBoxLayout()
        self.query=TextField()
        self.query.setObjectName("catalogQuery")
        self.query.setMaxLength(MAX_TEXT)
        self.query.returnPressed.connect(self.run_search)
        self.search_button=ActionButton(role="primary")
        self.search_button.setObjectName("catalogSearch")
        self.search_button.clicked.connect(self.run_search)
        self.reload_button=ActionButton()
        self.reload_button.setObjectName("catalogReload")
        self.reload_button.clicked.connect(lambda:self.request_list(force=True))
        row.addWidget(self.query,1)
        row.addWidget(self.search_button)
        row.addWidget(self.reload_button)
        root.addLayout(row)
        self.status=plain_label()
        self.status.setObjectName("catalogStatus")
        self.status.setWordWrap(True)
        root.addWidget(self.status)
        split=QSplitter(Qt.Orientation.Horizontal)
        self.list=RecordList(lambda:shell.colors)
        self.pictures=ListPictures(self.list,bridge)
        self.list.setObjectName("catalogList")
        self.list.setMinimumWidth(260)
        self.list.currentRowChanged.connect(self.selection_changed)
        split.addWidget(self.list)
        self.detail_scroll=QScrollArea()
        self.detail_scroll.setWidgetResizable(True)
        self.detail_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.detail_host=QWidget()
        self.detail_layout=QVBoxLayout(self.detail_host)
        self.detail_scroll.setWidget(self.detail_host)
        split.addWidget(self.detail_scroll)
        split.setStretchFactor(1,2)
        split.setSizes([540,720])
        split.setMinimumHeight(420)
        root.addWidget(split,1)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self.translate()

    # -- text -----------------------------------------------------------
    def ui(self,key):
        return self.shell.ui(key)

    def translate(self):
        self.query.setPlaceholderText(self.ui("alpha.catalog.search_placeholder"))
        self.query.setAccessibleName(self.ui("alpha.catalog.search_placeholder"))
        for button,key in ((self.search_button,"alpha.catalog.search"),(self.reload_button,"alpha.catalog.reload")):
            button.setText(self.ui(key));button.setAccessibleName(self.ui(key))
        self.set_titles()
        if self.items:
            self.fill_list()
        if self.detail is not None:
            self.render_detail(self.detail)
        elif not self.status.text():
            self.status.setText(self.ui("alpha.catalog.hint"))

    # -- routing --------------------------------------------------------
    def show_route(self,route):
        category=CATEGORY_BY_ROUTE.get(route)
        owner=getattr(self.shell,"module_for_route",None)
        if category is not None and owner is not None and owner(route) is not None:
            category=None   # a screen module (dd_viewer.modules) owns this route
        self.setVisible(category is not None)
        if category is None:
            return
        if self.category is None or category.category_id!=self.category.category_id:
            self.category=category
            self.items,self.detail=(),None
            self.list.set_records(())
            self.set_titles()
            self.clear_detail()
            self.query.clear()
        if self.loaded_category!=category.category_id and self.pending_select is None:
            self.request_list()

    def open_params(self,route,params):
        """Address entry: ?id=<DataID>[&source=<source id>] opens one record; ?q=<text> filters."""
        category=CATEGORY_BY_ROUTE.get(route)
        if category is None:
            return False
        self.category=category
        params=dict(params)
        if params.get("q"):
            self.query.setText(params["q"][:MAX_TEXT])
            self.pending_select=None
            return self.request_list(force=True)
        if params.get("id"):
            self.pending_select=(params["id"],params.get("source"))
            if self.loaded_category!=category.category_id:
                self.request_list(force=True)
            return self.request_record(params["id"],params.get("source"))
        return self.request_list()

    def sources_changed(self):
        self.loaded_category=None

    # -- requests -------------------------------------------------------
    def source_types(self):
        panel=self.shell.read_panel
        selected=tuple(panel.selected_types) if panel is not None else ()
        return selected or tuple(SOURCE_TYPES)

    def language(self):
        settings=self.shell.applied_settings
        return settings.game_language if settings is not None else self.shell.language

    def _submit(self,command,kind):
        if self.bridge is None:
            self.status.setText(self.ui("alpha.catalog.no_data"))
            return False
        if not self.bridge.accepting:
            self.queued=(command,kind)
            self.status.setText(self.ui("alpha.catalog.waiting"))
            return False
        try:
            task=self.bridge.submit(command)
        except ValueError:
            self.status.setText(self.ui("status.task_request_rejected"))
            return False
        self.task_id,self.task_kind=task.operation_id,kind
        self.status.setText(self.ui("alpha.catalog.loading"))
        return True

    def request_list(self,force=False):
        if self.category is None:
            return False
        if not force and self.loaded_category==self.category.category_id:
            return True
        text=self.query.text().strip() or None
        command=ReadCommand(ReadOperation.CATALOG_LIST,query=Query("catalog."+self.category.category_id,self.language(),text=text),
            source_types=self.source_types())
        return self._submit(command,"list")

    def run_search(self):
        self.pending_select=None
        return self.request_list(force=True)

    def request_record(self,data_id,source=None):
        filters={"id":data_id}
        if source:
            filters["source"]=source
        command=ReadCommand(ReadOperation.CATALOG_LIST,query=Query("catalog."+self.category.category_id,self.language(),filters=filters),
            source_types=self.source_types())
        return self._submit(command,"record")

    def request_detail(self,item):
        command=ReadCommand(ReadOperation.CATALOG_DETAIL,query=Query("catalog.detail",self.language()),
            record_ref=item.ref,source_types=self.source_types())
        return self._submit(command,"detail")

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            return
        kind,self.task_id,self.task_kind=self.task_kind,None,None
        ok=result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and result.data is not None
        if ok and isinstance(result.data,CatalogList):
            self.show_items(result.data)
        elif ok and isinstance(result.data,CatalogDetail):
            self.pending_select=None
            self.render_detail(result.data)
            self.select_ref(result.data.ref)
            # The detail is open: drop the "loading…" text and show the list count again.
            self.status.setText(getattr(self,"list_status","") or "")
        elif result.status is ResultStatus.CANCELLED:
            self.status.setText(self.ui("state.taskstate.cancelled"))
        else:
            key=result.errors[0].message_key if result.errors else "alpha.catalog.failed"
            self.status.setText(self.ui(key))
        if self.queued is not None:
            command,queued_kind=self.queued
            self.queued=None
            QTimer.singleShot(0,lambda:self._submit(command,queued_kind))

    # -- list -----------------------------------------------------------
    def show_items(self,data):
        if self.category is None or data.category_id!=self.category.category_id:
            return
        self.loaded_category=data.category_id
        self.items=data.items
        self.set_titles()
        self.fill_list()
        count=self.ui("alpha.catalog.count").format(count=len(data.items),total=data.total)
        self.list_status=count if data.items else self.ui("alpha.catalog.empty")
        self.status.setText(self.list_status)

    def set_titles(self):
        columns=COLUMNS.get(self.category.category_id,()) if self.category is not None else ()
        self.list.set_titles(self.ui("alpha.pictures.name"),
            tuple(Column(self.ui("alpha.pictures."+key),width,number) for key,width,number in columns),self.ui("alpha.pictures.source"))

    def fill_list(self):
        category=self.category.category_id
        keys=[key for key,_,_ in COLUMNS.get(category,())]
        def value(facts,key):
            text=facts.get(key,"")
            return self.ui("alpha.pictures.quirk."+text) if key=="quirk" and text else text
        self.list.set_records((Record(item.name,item.summary if item.note is None else item.note,
            tuple(value(dict(item.facts),key) for key in keys),source_name(self.shell,item.source_label,item.ref.source_id),
            item.data_id,picture_key(category,item.ref.source_id,item.data_id)) for item in self.items),pictures=category in PICTURED)
        if self.detail is not None:
            self.select_ref(self.detail.ref)

    def select_ref(self,ref):
        for i,item in enumerate(self.items):
            if item.ref.record_id==ref.record_id:
                self.list.blockSignals(True)
                self.list.setCurrentRow(i)
                self.list.blockSignals(False)
                return True
        return False

    def selection_changed(self,row):
        if 0<=row<len(self.items):
            item=self.items[row]
            if self.detail is None or self.detail.ref.record_id!=item.ref.record_id:
                self.request_detail(item)

    # -- detail ---------------------------------------------------------
    def clear_detail(self):
        while self.detail_layout.count():
            child=self.detail_layout.takeAt(0)
            widget=child.widget()
            if widget is not None:
                widget.deleteLater()

    def _row_name(self,name):
        """File field names with a known meaning are shown in words; others stay as written."""
        if self.category is None or self.category.category_id!="monster":
            return from_text(self.shell.language,name)
        for key in ("alpha.monster.stat."+name,"alpha.monster."+name):
            text=self.ui(key)
            if text!=key:
                return text
        return from_text(self.shell.language,name)

    def _place_links(self,grid,links):
        """Three to a row: one long row would push the whole page sideways."""
        for i,link in enumerate(links[:MAX_LINKS]):
            grid.addWidget(self._link_button(link),i//3,i%3,Qt.AlignmentFlag.AlignLeft)
        grid.setColumnStretch(3,1)

    def _link_button(self,link):
        button=ActionButton(source_text(self.shell,from_text(self.shell.language,link.label)))
        button.setObjectName("catalogLink")
        # The address is internal; the user only sees the label.
        button.setProperty("catalogAddress",link.address)
        button.clicked.connect(lambda checked=False,a=link.address:self.shell.open_address(a))
        return button

    def render_detail(self,detail):
        self.detail=detail
        self.clear_detail()
        title=QLabel(detail.name)
        title.setObjectName("catalogTitle")
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)
        self.detail_layout.addWidget(title)
        button=document_button(self.shell,detail.category_id,detail.data_id,detail.ref.source_id)
        if button is not None:
            self.detail_layout.addWidget(button,0,Qt.AlignmentFlag.AlignLeft)
        pixmap=preview(detail.image,96,192) if detail.image is not None else None
        if pixmap is not None:
            icon=QLabel()
            icon.setObjectName("catalogIcon")
            icon.setPixmap(pixmap)
            icon.setToolTip(detail.image_path or "")
            self.detail_layout.addWidget(icon)
        meta=plain_label()
        meta.setWordWrap(True)
        status_key={"OK":None,"FALLBACK_SOURCE":"alpha.catalog.name_fallback","FILE_TITLE":"alpha.catalog.name_file_title","MISSING":"alpha.catalog.name_missing"}.get(detail.name_status)
        meta.setText(" · ".join(x for x in (detail.data_id,source_text(self.shell,detail.source_label,detail.ref.source_id),self.ui(status_key) if status_key else "") if x))
        self.detail_layout.addWidget(meta)
        if detail.description:
            desc=plain_label()
            desc.setWordWrap(True)
            desc.setText(detail.description)
            self.detail_layout.addWidget(desc)
        for section in detail.sections:
            box=QGroupBox(self.ui(section.title_key))
            grid=QGridLayout(box)
            for r,(name,value) in enumerate(section.rows):
                key=QLabel(self._row_name(name));key.setTextFormat(Qt.TextFormat.PlainText)
                val=QLabel(from_text(self.shell.language,value) if value in ("Yes","No","예","아니요") else value);val.setTextFormat(Qt.TextFormat.PlainText);val.setWordWrap(True)
                val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                grid.addWidget(key,r,0,Qt.AlignmentFlag.AlignTop)
                grid.addWidget(val,r,1)
            if section.links:
                links=QWidget()
                flow=QGridLayout(links)
                flow.setContentsMargins(0,0,0,0)
                self._place_links(flow,section.links)
                grid.addWidget(links,len(section.rows),0,1,2)
            if section.note_key:
                note=plain_label();note.setWordWrap(True);note.setText(self.ui(section.note_key))
                grid.addWidget(note,len(section.rows)+1,0,1,2)
            self.detail_layout.addWidget(box)
        if detail.other_sources:
            box=QGroupBox(self.ui("alpha.catalog.section.other_sources"))
            self._place_links(QGridLayout(box),detail.other_sources)
            self.detail_layout.addWidget(box)
        files=plain_label()
        files.setWordWrap(True)
        files.setText(self.ui("alpha.catalog.files")+"\n"+"\n".join(detail.files))
        self.detail_layout.addWidget(files)
        note=plain_label();note.setWordWrap(True);note.setText(self.ui("alpha.catalog.read_only"))
        self.detail_layout.addWidget(note)
        self.detail_layout.addStretch(1)
