"""Resource Manager screen (tools.resource_manager, CR-V2-RES-001), read only.

Resource browser: every file of the selected sources in one table with filters (source, type,
top folder, files with a problem, path text). The selected file shows its origin, a PNG preview,
the files it names or is named by, and buttons to the screens that use it. Buttons carry
internal dd1:// addresses opened through AppShell.open_address. Requests go through the
TaskBridge (MODULE_READ, scopes resource.list / resource.detail / resource.media); no direct storage or filesystem access.

Areas: pictures (resource_gallery_view, what the screen opens with), texts (text_view), sound and video,
game UI, animation, and the list of all files. They all put files and changes into one book (work_book), a saved copy that the last tab shows as a whole and
that Export Mod turns into a mod (saved_resources_view).
"""
from hashlib import sha256
from uuid import UUID
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,QHeaderView,
    QAbstractItemView,QSplitter,QScrollArea,QFrame,QLabel,QGroupBox,QGridLayout)
from dd_viewer.frontend.app.animation_view import AnimationView
from dd_viewer.frontend.app.hero_image_preview import preview,preview_image
from dd_viewer.frontend.app.layout_view import LayoutView
from dd_viewer.frontend.app.media_view import MediaView
from dd_viewer.frontend.app.resource_gallery_view import GalleryView
from dd_viewer.frontend.app.saved_book_view import BookChoiceDialog,ask_change
from dd_viewer.frontend.app.saved_resources_view import SavedResourcesView,size_text
from dd_viewer.frontend.app.text_view import TextView
from dd_viewer.frontend.app.work_book import WorkBook
from dd_viewer.frontend.components.media_player import MediaPlayer
from dd_viewer.frontend.components.primitives import ActionButton,ChoiceField,SegmentChoice,SelectField,TextField,label as plain_label
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.resource_browser import (ROUTE,CATEGORIES,GROUPS,LIST_SCOPE,DETAIL_SCOPE,FILES_SCOPE,MAX_TEXT,MEDIA_SCOPE,
    ResourceDetail,ResourceFiles,ResourceMedia,ResourcePage)
from dd_viewer.shared.models.resource_gallery import GalleryPage
from dd_viewer.shared.models.saved_resources import EXPORT_ADDRESS
from dd_viewer.shared.models.game_animations import AnimationPage,SetFiles
from dd_viewer.shared.models.game_layouts import LayoutPage
from dd_viewer.shared.models.game_media import BankAnswer,MediaList
from dd_viewer.shared.models.game_fonts import FontPage,FontSample
from dd_viewer.shared.models.glossary import OfficialNames,TermCheck
from dd_viewer.shared.models.text_colours import ColourPage,ColourUses

PAGE=200
MAX_BUTTON_TEXT=44
NARROW=860            # below this width the detail goes under the table
SOURCE_MENU={"base_game":"menu.data.base","local_mod":"menu.data.local","steam_mod":"menu.data.steam","user_custom":"menu.data.custom"}
PARAMS=frozenset(("path","source","q","group","category","copy","area"))
PARTS=("own","files")
TABS=("image","text","media","ui","animation","saved","")      # "" is the list of every file
THUMB,MAX_THUMBS=88,1000


def short_text(text,limit=MAX_BUTTON_TEXT):
    """Keep the end of a long path: the file name says more than the first folder."""
    return text if len(text)<=limit else "…"+text[-(limit-1):]


class ResourcePanel(QWidget):
    def __init__(self,shell,bridge,saved_service,skin_service,book_service,colour_service,text_service,font_service,glossary,desk,
            media_service,layout_service,animation_service):
        super().__init__()
        self.setObjectName("resourcePanel")
        self.shell,self.bridge=shell,bridge
        self.page=None
        self.detail=None
        self.player=self.play_button=None
        self.task_id=None
        self.queued=None
        self.offset=0
        self.loaded_scope=None
        self.books=book_service
        self.last_tab=""
        self.book=None          # (copy id or None, title) the chosen files go to
        outer=QVBoxLayout(self)
        outer.setContentsMargins(0,0,0,0)
        self.tabs=SegmentChoice()
        self.tabs.setObjectName("resourceTabs")
        for tab in TABS:
            self.tabs.addItem("",tab)
        outer.addWidget(self.tabs)
        self.area=""
        self.browser=QWidget()
        root=QVBoxLayout(self.browser)
        root.setContentsMargins(0,0,0,0)
        outer.addWidget(self.browser,1)
        self.saved_view=SavedResourcesView(shell,bridge,saved_service,skin_service,book_service,self.pick_for_book,self.named)
        self.saved_view.hide()
        self.thumbs={}         # SHA-256 → small QImage or None, for the pictures of the open book
        def pages(copy_id):
            """Runs on the worker; QImage may be made there."""
            out,kept={},{}
            for page,content in book_service.contents(copy_id):
                digest=sha256(content).hexdigest()
                if page.image is not None and len(kept)<MAX_THUMBS:
                    kept[digest]=self.thumbs[digest] if digest in self.thumbs else preview_image(page.image,THUMB,THUMB)
                out[page.row.path.casefold()]=(page.row.path,page.row.group,digest,kept.get(digest))
            self.thumbs=kept
            return out
        def contents(copy_id):
            view,colours=colour_service.colours(copy_id)
            return (view,colours,text_service.texts(copy_id),font_service.fonts(copy_id),media_service.events(copy_id),
                layout_service.layouts(copy_id),animation_service.arts(copy_id),pages(copy_id))
        self.work=WorkBook(shell,self.saved_view,contents,self.open_book,lambda:shell.open_address(EXPORT_ADDRESS))
        self.work.say_status=self.say_status
        outer.insertWidget(1,self.work)
        outer.addWidget(self.saved_view,1)
        self.gallery=GalleryView(shell,bridge,self.work,book_service,self._submit,self.read_files,self.named)
        self.gallery_scope=None
        self.taker=None        # (take, refused) of the gallery while the files it picked are read
        self.gallery.hide()
        outer.addWidget(self.gallery,1)
        self.text_view=TextView(shell,bridge,self.work,text_service,colour_service,font_service,glossary,self.ask_text,desk)
        self.text_scope=self.media_scope=None
        self.text_view.hide()
        outer.addWidget(self.text_view,1)
        self.media_view=MediaView(shell,self.work,media_service,self.ask_text,self.named)
        self.media_view.hide()
        outer.addWidget(self.media_view,1)
        self.part=SegmentChoice();self.part.setObjectName("resourcePart")
        for part in PARTS:                      # game UI and animation: their own screen, or the files of the area
            self.part.addItem("",part)
        self.part.hide()
        outer.insertWidget(2,self.part)
        self.layout_view=LayoutView(shell,self.work,layout_service,self.ask_text,self.named)
        self.animation_view=AnimationView(shell,self.work,animation_service,self.ask_text,self.named,self.put_files)
        self.own_views={"ui":self.layout_view,"animation":self.animation_view}
        self.own_scopes={}
        for view in self.own_views.values():
            view.hide()
            outer.addWidget(view,1)
        top=QHBoxLayout()
        self.source=SelectField();self.source.setObjectName("resourceSource")
        self.group=SelectField();self.group.setObjectName("resourceGroup")
        self.category=SelectField();self.category.setObjectName("resourceCategory")
        self.folder=SelectField();self.folder.setObjectName("resourceFolder")
        # The choices arrive after the first show, so the boxes have to grow with them. Mod names can be very
        # long: the source box takes the free width of its row, and its open list shows them whole.
        for box in (self.group,self.category,self.folder):
            box.setSizeAdjustPolicy(SelectField.SizeAdjustPolicy.AdjustToContents)
        self.source.setSizeAdjustPolicy(SelectField.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.source.setMinimumWidth(300)
        self.source.currentTextChanged.connect(self.source.setToolTip)
        self.issues=ChoiceField();self.issues.setObjectName("resourceIssues")
        self.source_label=plain_label();self.group_label=plain_label();self.folder_label=plain_label();self.category_label=plain_label()
        self.filters=((self.source_label,self.source),(self.category_label,self.category),(self.group_label,self.group),
            (self.folder_label,self.folder))
        for label,box in self.filters[:2]:
            top.addWidget(label);top.addWidget(box,1 if box is self.source else 0)
        root.addLayout(top)
        top=QHBoxLayout()
        for label,box in self.filters[2:]:
            top.addWidget(label);top.addWidget(box)
        top.addWidget(self.issues)
        top.addStretch(1)
        root.addLayout(top)
        row=QHBoxLayout()
        self.query=TextField()
        self.query.setObjectName("resourceQuery")
        self.query.setMaxLength(MAX_TEXT)
        self.query.returnPressed.connect(self.run_search)
        self.search_button=ActionButton(role="primary");self.search_button.setObjectName("resourceSearch")
        self.search_button.clicked.connect(self.run_search)
        self.prev_button=ActionButton();self.prev_button.setObjectName("resourcePrev")
        self.next_button=ActionButton();self.next_button.setObjectName("resourceNext")
        self.prev_button.clicked.connect(lambda:self.request(max(0,self.offset-PAGE)))
        self.next_button.clicked.connect(lambda:self.request(self.offset+PAGE))
        self.prev_button.setEnabled(False);self.next_button.setEnabled(False)
        row.addWidget(self.query,1)
        self.book_button=ActionButton();self.book_button.setObjectName("resourceToBook")
        self.book_button.clicked.connect(lambda *_:self.put_in_book())
        self.skin_button=ActionButton();self.skin_button.setObjectName("resourceSkins")
        self.skin_button.clicked.connect(lambda *_:self.open_book(mode="skins"))
        for button in (self.search_button,self.prev_button,self.next_button,self.book_button,self.skin_button):
            row.addWidget(button)
        self.book_button.setEnabled(False)
        root.addLayout(row)
        self.status=plain_label()
        self.status.setObjectName("resourceStatus")
        self.status.setWordWrap(True)
        root.addWidget(self.status)
        split=self.split=QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)
        self.table=QTableWidget(0,5)
        self.table.setObjectName("resourceTable")
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.itemSelectionChanged.connect(lambda:self.book_button.setEnabled(bool(self.chosen_rows())))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        header=self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        for col,width in enumerate((330,120,130,170)):
            self.table.setColumnWidth(col,width)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.setMinimumWidth(320)
        self.table.currentCellChanged.connect(lambda r,_c,previous,_p:self.select_row(r) if r!=previous else None)
        split.addWidget(self.table)
        self.detail_scroll=QScrollArea()
        self.detail_scroll.setWidgetResizable(True)
        self.detail_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.detail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.detail_scroll.setMinimumWidth(300)
        self.detail_scroll.setMinimumHeight(220)
        self.detail_host=QWidget()
        self.detail_layout=QVBoxLayout(self.detail_host)
        self.detail_scroll.setWidget(self.detail_host)
        split.addWidget(self.detail_scroll)
        split.setStretchFactor(0,3)
        split.setStretchFactor(1,2)
        split.setSizes((600,400))
        split.setMinimumHeight(520)
        root.addWidget(split,1)
        for _,box in self.filters:
            box.currentIndexChanged.connect(self.filter_changed)
        self.issues.toggled.connect(self.filter_changed)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.tabs.currentChanged.connect(lambda *_:self.tab_changed())
        self.part.currentChanged.connect(lambda *_:self.tab_changed())
        self.hide()
        self.translate()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        wanted=Qt.Orientation.Vertical if self.width()<NARROW else Qt.Orientation.Horizontal
        if self.split.orientation()!=wanted:
            self.split.setOrientation(wanted)
            self.split.setSizes((300,300) if wanted==Qt.Orientation.Vertical else (600,400))

    # -- text -----------------------------------------------------------
    def ui(self,key):
        return self.shell.ui(key)

    def translate(self):
        for i,tab in enumerate(TABS):
            self.tabs.setItemText(i,self.ui("alpha.resource.tab."+(tab or "browse")))
        self.work.translate();self.saved_view.translate();self.gallery.translate();self.text_view.translate();self.media_view.translate();self.layout_view.translate();self.animation_view.translate()
        self.name_parts()
        self.source_label.setText(self.ui("alpha.resource.source"))
        self.group_label.setText(self.ui("alpha.resource.group"))
        self.folder_label.setText(self.ui("alpha.resource.folder"))
        self.category_label.setText(self.ui("alpha.resource.category"))
        self.issues.setText(self.ui("alpha.resource.only_issues"))
        self.query.setPlaceholderText(self.ui("alpha.resource.search_placeholder"))
        self.query.setAccessibleName(self.ui("alpha.resource.search_placeholder"))
        for label,box in self.filters:
            box.setAccessibleName(label.text())
        for button,key in ((self.search_button,"alpha.resource.search"),(self.prev_button,"alpha.resource.prev"),
                (self.next_button,"alpha.resource.next"),(self.book_button,"alpha.resource.book.put"),
                (self.skin_button,"alpha.resource.open_skins")):
            button.setText(self.ui(key));button.setAccessibleName(self.ui(key))
        self.table.setHorizontalHeaderLabels([self.ui(k) for k in ("alpha.resource.col.path","alpha.resource.col.group",
            "alpha.resource.col.size","alpha.resource.col.source","alpha.resource.col.issue")])
        self.fill_groups()
        self.fill_categories()
        self.fill_folders()
        if self.page is not None:
            self.show_page(self.page)
        elif not self.status.text():
            self.status.setText(self.ui("alpha.resource.hint"))
        if self.detail is not None:
            self.render_detail(self.detail)

    @staticmethod
    def _fill(box,items,current):
        """Replace the choices without sending a request; keep the selection when it still exists."""
        box.blockSignals(True)
        box.clear()
        for text,value in items:
            box.addItem(text,value)
        index=box.findData(current) if current is not None else 0
        box.setCurrentIndex(max(0,index))
        box.setToolTip(box.currentText())
        box.view().setMinimumWidth(min(900,box.view().sizeHintForColumn(0)+40))
        box.blockSignals(False)

    def fill_groups(self):
        counts=dict(self.page.counts) if self.page is not None else {}
        items=[(self.ui("alpha.resource.group.all"),"ALL")]
        for group in GROUPS:
            if self.area and group not in counts:
                continue                    # an area lists only the kinds it holds
            text=self.ui("alpha.resource.group."+group.lower())
            items.append((f"{text} ({counts[group]:,})" if group in counts else text,group))
        self._fill(self.group,items,self.group.currentData())

    def fill_categories(self):
        counts=dict(self.page.categories) if self.page is not None else {}
        items=[(self.ui("alpha.resource.group.all"),None)]
        for category in CATEGORIES:
            text=self.ui("menu."+category)
            items.append((f"{text} ({counts.get(category,0):,})" if self.page is not None else text,category))
        self._fill(self.category,items,self.category.currentData())

    def fill_folders(self):
        folders=self.page.folders if self.page is not None else ()
        items=[(self.ui("alpha.resource.all_folders"),None)]
        items+=[(f if f else self.ui("alpha.resource.root_folder"),f) for f in folders]
        self._fill(self.folder,items,self.folder.currentData())

    def source_name(self,row):
        """Source type and registered folder name, e.g. "로컬 모드 · My Mod"."""
        kind=self.ui(SOURCE_MENU[row.ref.source_type.value]) if row.ref.source_type.value in SOURCE_MENU else row.ref.source_type.value
        folder=row.path.replace("\\","/").rstrip("/").rsplit("/",1)[-1]
        return f"{kind} · {folder}" if folder else kind

    def named(self,text):
        """Replace the service's short source labels with the names the user registered."""
        panel=self.shell.read_panel
        for row in (panel.rows if panel is not None else ()):
            text=text.replace(f"{row.ref.source_type.value} · {str(row.ref.source_id)[:8]}",self.source_name(row))
        return text

    def fill_sources(self):
        items=[(self.ui("alpha.resource.all_sources"),None)]
        panel=self.shell.read_panel
        for row in (panel.rows if panel is not None else ()):
            items.append((self.source_name(row),str(row.ref.source_id)))
        self._fill(self.source,items,self.source.currentData())

    # -- routing --------------------------------------------------------
    def show_route(self,route):
        visible=route==ROUTE
        # retranslate() calls this again for the same screen; only a real entry reloads saved copies.
        entered=visible and self.isHidden()
        self.setVisible(visible)
        if not visible:
            self.media_view.stop()
            if self.player is not None:
                self.player.stop()
        if visible:
            self.show_tab(entered)

    def tab_changed(self):
        if not self.isHidden():
            self.show_tab(True)

    def show_tab(self,entered,copy_id=None):
        tab=self.tabs.currentData()
        saved=tab=="saved"
        if entered and not saved:
            view=self.saved_view.view if self.last_tab=="saved" else None
            self.work.refresh(str(view.copy_id) if view is not None else None)
        self.last_tab=tab
        self.work.setVisible(not saved and tab!="image")      # the pictures have it in their own tray
        self.gallery.setVisible(tab=="image")
        own=self.own_view()
        self.part.setVisible(tab in self.own_views)
        self.name_parts()
        self.browser.setVisible(not saved and own is None and tab not in ("image","text","media"))
        for view in self.own_views.values():
            view.setVisible(view is own)
        self.saved_view.setVisible(saved)
        self.text_view.setVisible(tab=="text")
        self.media_view.setVisible(tab=="media")
        if tab!="media":
            self.media_view.stop()
        elif entered:
            changed=self.media_scope!=self.scope_key()
            self.media_scope=self.scope_key()
            self.media_view.present(changed)
        if tab=="media":
            return
        if tab=="image":
            if entered:
                changed=self.gallery_scope!=self.scope_key()
                self.gallery_scope=self.scope_key()
                self.gallery.present(changed)
            return
        if own is not None:
            if entered:
                changed=self.own_scopes.get(tab)!=self.scope_key()
                self.own_scopes[tab]=self.scope_key()
                own.present(changed)
            return
        if tab=="text":
            if entered:
                changed=self.text_scope!=self.scope_key()
                self.text_scope=self.scope_key()
                self.text_view.show_mode(changed)
            return
        if saved:
            if entered:
                self.saved_view.present(copy_id or self.work.copy_id)
            return
        if tab!=self.area:
            self.set_area(tab)
        self.fill_sources()
        if self.loaded_scope!=self.scope_key() and self.task_id is None and self.queued is None:
            self.request(0)

    def own_view(self):
        """The screen made for the area on the open tab, unless its files are shown."""
        return self.own_views.get(self.tabs.currentData()) if self.part.currentData()=="own" else None

    def name_parts(self):
        tab=self.tabs.currentData()
        for i,part in enumerate(PARTS):
            self.part.setItemText(i,self.ui("alpha.resource.part."+(tab if part=="own" and tab in self.own_views else part)))

    def set_area(self,area):
        """Show the files of another area with fresh filters."""
        self.area,self.loaded_scope,self.page=area,None,None
        self.skin_button.setVisible(area=="")
        for box in (self.group,self.category,self.folder):
            box.blockSignals(True)
            box.setCurrentIndex(0)
            box.blockSignals(False)
        self.query.clear()
        self.fill_groups();self.fill_categories();self.fill_folders()

    def select_tab(self,name):
        self.tabs.blockSignals(True)
        self.tabs.setCurrentIndex(self.tabs.findData(name))
        self.tabs.blockSignals(False)

    def open_params(self,route,params):
        """Address entry: without a value the pictures are shown. ?path=<file>[&source=<id>] opens one file; ?q=, ?group= and ?category= filter the list;
        ?copy=<saved copy id> opens a saved copy for the last edits before export;
        ?area=image|text|media|ui|animation opens one area, with ?q= the search in it."""
        params=dict(params)
        if route!=ROUTE or not params or not set(params)<=PARAMS:
            return False
        if params.get("copy"):
            self.select_tab("saved")
            self.show_tab(True,params["copy"])
            return True
        area=params.get("area") or ""
        if area not in TABS or area=="saved":
            return False
        self.select_tab(area)
        if area=="image" and not params.get("path"):
            self.gallery.query.setText((params.get("q") or "")[:MAX_TEXT])
            self.gallery.searched=self.gallery.query.text().strip()
            self.gallery.category,self.gallery.owner=params.get("category") if params.get("category") in CATEGORIES else "",None
            self.gallery.page=None
            self.show_tab(True)
            return True
        if area=="image":
            area=""
            self.select_tab(area)
        if area=="text":
            self.show_tab(True)
            if params.get("q"):
                self.text_view.show_text(params["q"][:MAX_TEXT])
            return True
        if area=="media" and not params.get("path"):
            self.show_tab(True)
            self.media_view.query.setText((params.get("q") or "")[:MAX_TEXT])
            return True
        if area=="media":                   # one file by its path: the table of all files shows it
            area=""
            self.select_tab(area)
        if area in self.own_views:
            files=bool(set(params)-{"area"})    # a search or a file is about the files of the area
            self.part.blockSignals(True)
            self.part.setCurrentIndex(int(files))
            self.part.blockSignals(False)
            if not files:
                self.show_tab(True)
                return True
        self.part.setVisible(area in self.own_views)
        self.name_parts()
        for view in self.own_views.values():
            view.hide()
        self.set_area(area)
        self.last_tab=area
        self.work.refresh()
        self.work.show();self.browser.show();self.saved_view.hide();self.gallery.hide();self.text_view.hide();self.media_view.hide()
        if params.get("path"):
            return self.request_detail(params["path"],params.get("source"))
        self.query.setText((params.get("q") or "")[:MAX_TEXT])
        index=self.group.findData((params.get("group") or "ALL").upper())
        self.group.blockSignals(True)
        self.group.setCurrentIndex(max(0,index))
        self.group.blockSignals(False)
        self.category.blockSignals(True)
        self.category.setCurrentIndex(max(0,self.category.findData(params.get("category"))) if params.get("category") else 0)
        self.category.blockSignals(False)
        return self.request(0)

    # -- requests -------------------------------------------------------
    def source_types(self):
        panel=self.shell.read_panel
        selected=tuple(panel.selected_types) if panel is not None else ()
        return selected or tuple(SOURCE_TYPES)

    def scope_key(self):
        """Selected types and registered sources with their scan state: a change reloads the list."""
        panel=self.shell.read_panel
        rows=panel.rows if panel is not None else ()
        return self.source_types(),tuple((r.ref.source_id,r.scan_state,r.committed_files) for r in rows)

    def filter_changed(self,*_):
        if not self.isHidden():
            self.request(0)

    def run_search(self):
        return self.request(0)

    def request(self,offset):
        source=self.source.currentData()
        filters={"area":self.area,"group":self.group.currentData() or "ALL","issue":self.issues.isChecked(),"offset":offset}
        if self.category.currentData() is not None:
            filters["category"]=self.category.currentData()
        if self.folder.currentData() is not None:
            filters["folder"]=self.folder.currentData()
        return self._submit(ReadCommand(ReadOperation.MODULE_READ,query=Query(LIST_SCOPE,self.shell.language,
            source_filter=(UUID(source),) if source else None,text=self.query.text().strip() or None,filters=filters,
            page_request=PageRequest(PAGE)),source_types=self.source_types()))

    def ask_text(self,scope,filters,language=None):
        return self._submit(ReadCommand(ReadOperation.MODULE_READ,query=Query(scope,language or self.shell.language,filters=filters),
            source_types=self.source_types()))

    def say_status(self,text):
        """Status of a change to the book."""
        tab=self.tabs.currentData()
        if tab=="image":
            self.gallery.say_status(text)
            return
        self.text_view.say(text) if tab=="text" else (self.media_view if tab=="media" else self.own_view() or self).status.setText(text)

    def note(self,text):
        """Status of a read, on the tab the user is looking at."""
        self.say_status(text)

    def request_detail(self,path,source=None):
        return self._request_file(DETAIL_SCOPE,path,source)

    def _request_file(self,scope,path,source):
        filters={"path":path}
        if source:
            filters["source"]=str(source)
        return self._submit(ReadCommand(ReadOperation.MODULE_READ,query=Query(scope,self.shell.language,
            filters=filters),source_types=self.source_types()))

    def _submit(self,command):
        if self.bridge is None:
            self.note(self.ui("alpha.resource.no_data"))
            return False
        if self.task_id is not None or not self.bridge.accepting:
            self.queued=command                     # only the latest choice matters
            self.note(self.ui("alpha.resource.waiting"))
            return False
        try:
            task=self.bridge.submit(command)
        except ValueError:
            self.note(self.ui("status.task_request_rejected"))
            return False
        self.task_id=task.operation_id
        self.note(self.ui("alpha.resource.loading"))
        return True

    def completed(self,event,result):
        if event.task.operation_id==self.task_id:
            self.task_id=None
            if result.status is ResultStatus.OK and isinstance(result.data,ResourcePage):
                self.loaded_scope=self.scope_key()
                self.show_page(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,GalleryPage):
                self.gallery.show_page(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,ResourceDetail):
                if not any(v.takes(result.data) for v in self.own_views.values()):
                    self.render_detail(result.data)
                    self.show_summary()
            elif result.status is ResultStatus.OK and isinstance(result.data,ResourceMedia):
                if self.tabs.currentData()=="media":
                    self.media_view.show_file(result.data)
                else:
                    self.play(result.data)
                    self.show_summary()
            elif result.status is ResultStatus.OK and isinstance(result.data,MediaList):
                self.media_view.show_media(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,AnimationPage):
                self.animation_view.show_page(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,SetFiles):
                self.animation_view.show_set(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,LayoutPage):
                self.layout_view.show_page(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,BankAnswer):
                self.media_view.show_bank(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,ResourceFiles):
                taker,self.taker=self.taker,None
                taker[0](result.data) if taker is not None else self.check_book(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,ColourPage):
                self.text_view.colours.show_page(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,ColourUses):
                self.text_view.colours.show_uses(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,FontPage):
                self.text_view.fonts.show_page(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,FontSample):
                self.text_view.fonts.show_drawn(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,OfficialNames):
                self.text_view.glossary.show_names(result.data)
            elif result.status is ResultStatus.OK and isinstance(result.data,TermCheck):
                self.text_view.glossary.show_check(result.data)
            elif result.status is ResultStatus.CANCELLED:
                self.note(self.ui("state.taskstate.cancelled"))
            else:
                self.animation_view.read_failed()
                key=result.errors[0].message_key if result.errors else "alpha.resource.failed"
                taker,self.taker=self.taker,None
                taker[1](self.ui(key)) if taker is not None else self.note(self.ui(key))
        elif self.task_id is not None:
            return
        if self.queued is not None:
            QTimer.singleShot(0,self._send_queued)

    def _send_queued(self):
        if self.queued is not None and self.task_id is None:
            command,self.queued=self.queued,None
            self._submit(command)

    # -- list -----------------------------------------------------------
    def show_page(self,page):
        self.page=page
        self.offset=page.offset
        self.fill_groups()
        self.fill_categories()
        self.fill_folders()
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setCurrentCell(-1,-1)
        self.table.setRowCount(len(page.rows))
        for i,row in enumerate(page.rows):
            size=size_text(row.size_bytes)
            if row.dimensions:
                size=f"{row.dimensions[0]}×{row.dimensions[1]} · {size}"
            notes=[self.ui("alpha.resource.issue."+row.issue.lower())] if row.issue else []
            if row.same_path:
                notes.append(self.ui("alpha.resource.same_path_count").format(count=row.same_path))
            for col,text in enumerate((row.path,self.ui("alpha.resource.group."+row.group.lower()),size,
                    self.named(row.source_label)," · ".join(notes))):
                item=QTableWidgetItem(text)
                item.setToolTip(row.path if col==0 else text)
                self.table.setItem(i,col,item)
        self.table.blockSignals(False)
        self.mark_detail()
        self.show_summary()
        self.prev_button.setEnabled(page.offset>0)
        self.next_button.setEnabled(page.truncated)

    def show_summary(self):
        page=self.page
        if page is None:
            self.status.setText("")
        elif not page.files_total:
            self.status.setText(self.ui("alpha.resource.empty"))
        else:
            self.status.setText(self.ui("alpha.resource.summary").format(first=page.offset+1 if page.rows else 0,
                last=page.offset+len(page.rows),matched=page.total,total=page.files_total,issues=page.issues_total))

    def mark_detail(self):
        """Highlight the open file when it is on this page."""
        if self.detail is None or self.page is None:
            return
        key=(self.detail.row.source_id,self.detail.row.path)
        for i,row in enumerate(self.page.rows):
            if (row.source_id,row.path)==key:
                self.table.blockSignals(True)
                self.table.setCurrentCell(i,0)
                self.table.blockSignals(False)
                return

    def select_row(self,index):
        rows=self.page.rows if self.page is not None else ()
        if 0<=index<len(rows):
            self.request_detail(rows[index].path,rows[index].source_id)

    # -- books ----------------------------------------------------------
    def pick_for_book(self):
        """From the book: choose pictures; the open book takes them."""
        self.select_tab("image")
        self.show_tab(True)

    def open_book(self,copy_id=None,mode="book"):
        self.select_tab("saved")
        self.saved_view.mode.setCurrentIndex(self.saved_view.mode.findData(mode))
        self.show_tab(True,copy_id)

    def chosen_rows(self):
        rows=self.page.rows if self.page is not None else ()
        return [rows[i.row()] for i in self.table.selectionModel().selectedRows() if i.row()<len(rows)]

    def put_in_book(self):
        """Choose a book, read the chosen files as registered, then check and ask before storing."""
        return self.put_files(tuple((str(r.source_id),r.path) for r in self.chosen_rows()))

    def read_files(self,chosen,take,refused):
        """The bytes of (source id, path) pairs for ``take``, or why not for ``refused``."""
        self.taker=(take,refused)
        self._submit(ReadCommand(ReadOperation.MODULE_READ,query=Query(FILES_SCOPE,self.shell.language,filters={"files":chosen}),
            source_types=tuple(SOURCE_TYPES)))

    def put_files(self,chosen):
        """``chosen``: (source id, path) pairs."""
        if not chosen:
            return False
        if self.saved_view.busy:
            self.say_status(self.ui("alpha.resource.waiting"))
            return False
        def read():
            self._submit(ReadCommand(ReadOperation.MODULE_READ,query=Query(FILES_SCOPE,self.shell.language,
                filters={"files":chosen}),source_types=self.source_types()))
        view=self.work.view
        if view is not None:
            self.book=(str(view.copy_id),view.title)
            read()
            return True
        def ask(saved):
            books=[(self.saved_view.copy_name(r),str(r.workspace_id)) for r in saved if not r.opened]
            picked=BookChoiceDialog(self,self.saved_view.book_view.say,books,len(chosen)).choose()
            if picked is None:
                self.say_status(self.saved_view.say("cancelled"))
                return
            self.book=picked
            read()
        self.saved_view.list_for(lambda saved:QTimer.singleShot(0,lambda:ask(saved)))
        return True

    def check_book(self,found):
        copy_id,title=self.book
        view,say=self.saved_view,self.saved_view.book_view.say
        def check():
            token=self.books.open(copy_id).token if copy_id else None
            return self.books.check_add(copy_id,token,found.files,title,found.failed)
        def approve(change):
            if not ask_change(self,say,view.say("confirm.scope"),change):
                self.say_status(view.say("cancelled"))
                return
            def stored(saved):
                self.work.refresh(str(saved.copy_id),say("done.add",title=change.title,count=change.count))
            view.run(lambda:self.books.apply(change),stored,self.say_status)
        self.say_status(say("working"))
        if not view.run(check,approve,self.say_status):
            self.say_status(self.ui("alpha.resource.waiting"))

    # -- detail ---------------------------------------------------------
    def _text(self,text):
        label=QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setMinimumWidth(1)              # long paths wrap instead of widening the panel
        return label

    def _links(self,links):
        host=QWidget()
        column=QVBoxLayout(host)
        column.setContentsMargins(0,0,0,0)
        for link in links:
            # Empty label: the link opens a menu screen, so its translated menu name is shown.
            text=self.named(link.label) or self.ui("alpha.resource.open_translation")
            button=ActionButton(short_text(text))
            button.setObjectName("resourceLink")
            button.setToolTip(text)
            button.setAccessibleName(text)
            button.setMinimumWidth(1)
            button.setProperty("resourceAddress",link.address)
            button.clicked.connect(lambda checked=False,a=link.address:self.shell.open_address(a))
            column.addWidget(button)
        return host

    def render_detail(self,detail):
        self.detail=detail
        if self.player is not None:
            self.player.stop()
        self.player=self.play_button=None
        while self.detail_layout.count():
            widget=self.detail_layout.takeAt(0).widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        title=self._text(detail.row.path.rsplit("/",1)[-1])
        title.setObjectName("resourceTitle")
        self.detail_layout.addWidget(title)
        self.detail_layout.addWidget(self._text(self.ui("alpha.resource.support."+detail.support.lower())))
        if detail.row.issue:
            self.detail_layout.addWidget(self._text(self.ui("alpha.resource.issue."+detail.row.issue.lower())))
        if detail.support=="PREVIEW":
            pixmap=preview(detail.image,360,280)
            if pixmap is not None:
                image=QLabel()
                image.setObjectName("resourceImage")
                image.setPixmap(pixmap)
                self.detail_layout.addWidget(image)
            else:
                limit=detail.image is not None and detail.image.status=="LIMIT"
                self.detail_layout.addWidget(self._text(self.ui("alpha.resource.preview_limit" if limit else "alpha.resource.preview_unavailable")))
        elif detail.support=="PLAY":
            self.play_button=ActionButton(self.ui("alpha.resource.media.load"),role="primary")
            self.play_button.setObjectName("resourcePlay")
            self.play_button.setAccessibleName(self.play_button.text())
            self.play_button.clicked.connect(lambda *_:self._request_file(MEDIA_SCOPE,detail.row.path,detail.row.source_id))
            self.detail_layout.addWidget(self.play_button)
        if detail.links:
            box=QGroupBox(self.ui("alpha.resource.section.screens"))
            QVBoxLayout(box).addWidget(self._links(detail.links))
            self.detail_layout.addWidget(box)
        for section in detail.sections:
            box=QGroupBox(self.ui(section.title_key))
            grid=QGridLayout(box)
            grid.setColumnStretch(1,1)
            for r,(name,value) in enumerate(section.rows):
                if section.title_key=="alpha.resource.section.file":
                    name=self.ui("alpha.resource.field."+name)
                elif value in ("=","≠","∅"):
                    value=self.ui({"=":"alpha.resource.value.same","≠":"alpha.resource.value.different","∅":"alpha.resource.value.not_found"}[value])
                elif section.title_key=="alpha.resource.section.pages":
                    value=self.ui("alpha.resource.value.found").format(count=value)
                shown=self.named(value)
                if len(shown)>40:
                    # One selectable line that scrolls: a path or hash is copied exactly.
                    cell=TextField();cell.setReadOnly(True);cell.setClearButtonEnabled(False);cell.setText(shown);cell.setCursorPosition(0)
                else:
                    cell=self._text(shown)
                cell.setToolTip(shown)
                grid.addWidget(self._text(self.named(name)),r,0,Qt.AlignmentFlag.AlignTop)
                grid.addWidget(cell,r,1)
            if section.links:
                grid.addWidget(self._links(section.links),len(section.rows),0,1,2)
            if section.note_key:
                grid.addWidget(self._text(self.ui(section.note_key)),len(section.rows)+1,0,1,2)
            self.detail_layout.addWidget(box)
        self.detail_layout.addWidget(self._text(self.ui("alpha.resource.read_only")))
        self.detail_layout.addStretch(1)
        self.mark_detail()

    def play(self,media):
        """Put the player where the button was; an answer for a file that is no longer open is dropped."""
        row=self.detail.row if self.detail is not None else None
        if self.play_button is None or row is None or (row.source_id,row.path)!=(media.source_id,media.path):
            return
        texts={k:self.ui("alpha.resource.media."+k) for k in ("play","pause","position","volume")}
        try:
            player=MediaPlayer(media.path.rsplit("/",1)[-1],media.data,media.video,texts)
        except (ImportError,RuntimeError):
            self._cannot_play()
            return
        self.player=player
        player.failed.connect(self._cannot_play)
        self.detail_layout.replaceWidget(self.play_button,player)
        self.play_button.hide()
        self.play_button.deleteLater()
        self.play_button=None
        if not self.isHidden():
            player.play_pause()

    def _cannot_play(self):
        self.status.setText(self.ui("alpha.resource.media_failed"))


def create(shell,bridge):
    from dd_viewer.backend.services.modding.saved_resources import SavedResourceService
    from dd_viewer.backend.services.common.glossary import GlossaryService
    from dd_viewer.modules import app_context
    from dd_viewer.backend.services.modding.saved_animations import SavedAnimationService
    from dd_viewer.backend.services.modding.saved_books import SavedBookService
    from dd_viewer.backend.services.modding.saved_colours import SavedColourService
    from dd_viewer.backend.services.modding.saved_fonts import SavedFontService
    from dd_viewer.backend.services.modding.saved_layouts import SavedLayoutService
    from dd_viewer.backend.services.modding.saved_media import SavedMediaService
    from dd_viewer.backend.services.modding.saved_skins import SavedSkinService
    from dd_viewer.backend.services.modding.saved_texts import SavedTextService
    from dd_viewer.backend.services.texttools.desk import TextDesk
    saved=SavedResourceService(app_context().workspace_saves())
    books,glossary=SavedBookService(saved),GlossaryService(app_context().app_root)
    return ResourcePanel(shell,bridge,saved,SavedSkinService(saved),books,SavedColourService(saved),SavedTextService(saved),
        SavedFontService(saved),glossary,TextDesk(saved,books,app_context().app_root,glossary.terms),
        SavedMediaService(saved),SavedLayoutService(saved),SavedAnimationService(saved))
