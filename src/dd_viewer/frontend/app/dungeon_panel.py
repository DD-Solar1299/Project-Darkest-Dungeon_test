"""Dungeon screens: viewer, build, codex, skin and settings in one panel (SDD-V2-DUN-001).

All five screens show the same selected dungeon, so moving between them keeps the selection.
Reads go through the TaskBridge (MODULE_READ, scope ``dungeon.<view>``); every button opens an
internal address through AppShell.open_address. Settings only collects edits: planning and
writing belong to DungeonModService, and writing starts from the make button only.
"""
from dataclasses import replace
from pathlib import Path
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QGroupBox,QListWidget,QListWidgetItem,QLabel,
    QTableWidget,QTableWidgetItem,QAbstractItemView,QHeaderView,QFileDialog,QCompleter)
from dd_viewer.frontend.app.br_compat_bar import report_content
from dd_viewer.frontend.app.document_link import document_button
from dd_viewer.frontend.app.source_text import source_text
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.components.primitives import ActionButton,TextField,SelectField,DetailTabs,ReadOnlyText,label as plain_label,present_toggle
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.dungeon import (VIEWS,ROUTES,IMAGE_SCOPE,ENCOUNTER_KINDS,PROP_POOLS,MAX_SLOTS,
    DungeonPage,DungeonImageResult,dungeon_address,difficulties,place_cards)
from dd_viewer.shared.models.hero_images import MAX_IMAGE_BYTES

KIND_COLUMNS=frozenset(("kind","pool","quest_type","change","target","quest","used_by"))
TABLES={
    "build":("encounters","props","weights","shared_encounters","plot_quests","generated_quests","goals","unlock","unresolved","compare"),
    "codex":("monsters","curios","bosses","plot_quests","generated_quests","goals","unlock","basic"),
}
WIDE_COLUMNS=frozenset(("monsters","row","reward","detail","file"))
CARD_ROWS=60


class DungeonTableView(QWidget):
    """One table with a text filter, a count and link buttons for the selected row."""
    def __init__(self,panel,name,height=260):
        super().__init__()
        self.panel,self.table,self.rows=panel,None,()
        root=QVBoxLayout(self)
        root.setContentsMargins(0,4,0,0)
        self.note=plain_label()
        root.addWidget(self.note)
        self.grid=QTableWidget(0,0)
        self.grid.setObjectName("dungeonTable_"+name)
        self.grid.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.grid.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.grid.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.grid.verticalHeader().hide()
        self.grid.setMinimumHeight(height)
        self.grid.itemSelectionChanged.connect(self.row_changed)
        self.grid.cellDoubleClicked.connect(self.open_first)
        root.addWidget(self.grid,1)
        self.place=plain_label()
        self.place.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        root.addWidget(self.place)
        self.links=QHBoxLayout()
        root.addLayout(self.links)

    def cell(self,column,text):
        if column in KIND_COLUMNS:
            return ", ".join(self.panel.word("kind",x) for x in text.split(", "))
        if column in ("length","field"):
            return self.panel.word(column,text)
        return self.panel.word("bool",text) if column=="value" and text in ("true","false") else text

    def show_table(self,table,text="",difficulty=None):
        self.table=table
        rows=table.rows if table is not None else ()
        if difficulty and table is not None and "difficulty" in table.columns:
            at=table.column("difficulty")
            rows=[r for r in rows if difficulty in r.cells[at].split(", ")]
        needle=text.strip().casefold()
        shown=[]
        for r in rows:
            cells=[self.cell(c,v) for c,v in zip(table.columns,r.cells)]
            if not needle or needle in " ".join((*cells,r.path,r.key)).casefold():
                shown.append((r,cells))
        self.rows=tuple(r for r,_ in shown)
        total=len(table.rows) if table is not None else 0
        self.note.setText(" · ".join(x for x in (self.panel.ui("alpha.dungeon.count",shown=len(shown),total=total),
            self.panel.ui("alpha.dungeon.note."+table.note) if table is not None and table.note else "") if x))
        self.grid.blockSignals(True)
        self.grid.clear()
        self.grid.setRowCount(len(shown))
        self.grid.setColumnCount(len(table.columns) if table is not None else 0)
        if table is not None:
            self.grid.setHorizontalHeaderLabels([self.panel.ui("alpha.dungeon.col."+c) for c in table.columns])
        for i,(r,cells) in enumerate(shown):
            for j,value in enumerate(cells):
                item=QTableWidgetItem(value)
                item.setToolTip(value)
                self.grid.setItem(i,j,item)
        header=self.grid.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.grid.resizeColumnsToContents()
        for j in range(self.grid.columnCount()):
            self.grid.setColumnWidth(j,min(self.grid.columnWidth(j)+12,480 if table.columns[j] in WIDE_COLUMNS else 260))
            self.grid.setColumnHidden(j,bool(shown) and not any(cells[j] for _,cells in shown))
        header.setStretchLastSection(True)
        self.grid.blockSignals(False)
        self.row_changed()

    def current(self):
        i=self.grid.currentRow() if self.grid.selectionModel() is not None and self.grid.selectionModel().hasSelection() else -1
        return self.rows[i] if 0<=i<len(self.rows) else None

    def row_changed(self):
        self.panel.clear_layout(self.links)
        row=self.current()
        self.place.setVisible(row is not None and bool(row.path))
        if row is None:
            return
        if row.path:
            self.place.setText(self.panel.ui("alpha.dungeon.row_place",path=row.path,line=row.line) if row.line else self.panel.ui("alpha.dungeon.file_place",path=row.path))
        for link in row.links:
            self.links.addWidget(self.panel.link_button(link))
        self.links.addStretch(1)

    def open_first(self,*_):
        row=self.current()
        if row is not None and row.links:
            self.panel.shell.open_address(row.links[0].address)


class DungeonPanel(QWidget):
    def __init__(self,shell,bridge,service=None):
        super().__init__()
        self.setObjectName("dungeonPanel")
        self.shell,self.bridge=shell,bridge
        self.view,self.page=None,None
        self.selected=None            # (dungeon id, source id text) shared by the five screens
        self.task_id,self.queued=None,None
        self.image_index,self.loaded_images=(),{}
        self.edits=[]                 # [(edit dict, shown text)]
        self.edits_for=None
        self.protected=()
        if service is None:
            from dd_viewer.backend.services.modding.dungeon_mod import DungeonModService
            from dd_viewer.modules import app_context
            service=DungeonModService(lambda:(*app_context().protected_roots,*self.protected))
        self.service=service
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        row=QHBoxLayout()
        self.pick_label=plain_label(wrap=False)
        self.pick=SelectField()
        self.pick.setObjectName("dungeonPick")
        self.pick.setMinimumWidth(220)
        self.pick.activated.connect(self.picked)
        self.level_label=plain_label(wrap=False)
        self.level=SelectField()
        self.level.setObjectName("dungeonLevel")
        self.level.currentIndexChanged.connect(self.refresh_rows)
        self.filter=TextField()
        self.filter.setObjectName("dungeonFilter")
        self.filter.textChanged.connect(self.refresh_rows)
        self.reload=ActionButton()
        self.reload.setObjectName("dungeonReload")
        self.reload.clicked.connect(lambda:self.request(force=True))
        for widget in (self.pick_label,self.pick,self.level_label,self.level):
            row.addWidget(widget)
        row.addWidget(self.filter,1)
        row.addWidget(self.reload)
        root.addLayout(row)
        row=QHBoxLayout()
        self.view_buttons={}
        for view in VIEWS:
            button=ActionButton()
            button.setObjectName("dungeonView_"+view)
            button.clicked.connect(lambda checked=False,v=view:self.open_view(v))
            self.view_buttons[view]=button
            row.addWidget(button)
        row.addStretch(1)
        self.others=QHBoxLayout()
        row.addLayout(self.others)
        root.addLayout(row)
        self.heading=plain_label()
        self.heading.setObjectName("dungeonTitle")
        font=self.heading.font()
        font.setBold(True)
        self.heading.setFont(font)
        root.addWidget(self.heading)
        self.status=plain_label()
        self.status.setObjectName("dungeonStatus")
        root.addWidget(self.status)
        # Plain widgets instead of a stack: each screen keeps its own size.
        self.body=QWidget()
        body=QVBoxLayout(self.body)
        body.setContentsMargins(0,0,0,0)
        root.addWidget(self.body,1)
        self.hosts,self.tables={},{}
        for view,build in (("viewer",self.build_viewer),("build",self.build_tables),("codex",self.build_tables),
                ("skin",self.build_skin),("settings",self.build_settings)):
            host=QWidget()
            self.hosts[view]=host
            build(host,view)
            body.addWidget(host)
            host.hide()
        self.problems=plain_label()
        self.problems.setObjectName("dungeonProblems")
        root.addWidget(self.problems)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self.translate()

    # -- text -----------------------------------------------------------
    def ui(self,key,**values):
        text=self.shell.ui(key)
        return text.format(**values) if values else text

    def word(self,group,value):
        """Translated word for a known file term, otherwise the term itself."""
        key=f"alpha.dungeon.{group}.{value}"
        text=self.shell.ui(key) if value else key
        return value if text==key else text

    def translate(self):
        u=lambda key:self.ui("alpha.dungeon."+key)
        self.pick_label.setText(u("pick"))
        self.level_label.setText(u("difficulty"))
        self.filter.setPlaceholderText(u("filter"))
        for widget,key in ((self.pick,"pick"),(self.level,"difficulty"),(self.filter,"filter")):
            widget.setAccessibleName(u(key))
        for button,key in ((self.reload,"reload"),*((b,"view."+v) for v,b in self.view_buttons.items())):
            button.setText(u(key));button.setAccessibleName(u(key))
        for view,tables in self.tables.items():
            tabs=self.table_tabs[view]
            for i,name in enumerate(TABLES[view]):
                tabs.setTabText(i,u("table."+name))
        self.images_box.setTitle(u("images"))
        self.plan_box.setTitle(u("plan"))
        self.quest_box.setTitle(u("table.plot_quests"))
        self.plan_note.setText(u("plan_note"))
        self.skin_group_label.setText(u("skin.group"))
        self.skin_replace.setText(u("skin.replace"))
        self.skin_settings.setText(u("skin.go_settings"))
        self.translate_settings()
        if self.page is not None:
            self.render()

    # -- routing --------------------------------------------------------
    def show_route(self,route):
        self.setVisible(route in ROUTES)
        if route not in ROUTES:
            return
        self.view=route.partition(".")[2]
        for view,host in self.hosts.items():
            host.setVisible(view==self.view)
        self.mark_view()
        self.request()

    def open_params(self,route,params):
        """?id=<dungeon id>[&source=<source id>] selects the dungeon."""
        values=dict(params)
        if route in ROUTES and values.get("id"):
            self.selected=(values["id"],values.get("source"))
            self.request()

    def mark_view(self):
        for view,button in self.view_buttons.items():
            present_toggle(button,view==self.view,self.ui("alpha.dungeon.view."+view))

    def open_view(self,view):
        page=self.page
        self.shell.open_address(dungeon_address(view,page.dungeon_id,page.source_id) if page is not None and page.dungeon_id
            else "dd1://dungeon."+view)

    def picked(self,*_):
        data=self.pick.currentData()
        if data:
            self.shell.open_address(dungeon_address(self.view,data[0],data[1]))

    def link_button(self,link):
        button=ActionButton(source_text(self.shell,link.label))
        button.setObjectName("dungeonLink")
        button.setProperty("catalogAddress",link.address)
        button.clicked.connect(lambda checked=False,a=link.address:self.shell.open_address(a))
        return button

    @staticmethod
    def clear_layout(layout):
        while layout.count():
            child=layout.takeAt(0)
            if child.widget() is not None:
                child.widget().hide()
                child.widget().deleteLater()

    # -- requests -------------------------------------------------------
    def source_types(self):
        panel=self.shell.read_panel
        return (tuple(panel.selected_types) if panel is not None else ()) or tuple(SOURCE_TYPES)

    def language(self):
        settings=self.shell.applied_settings
        return settings.game_language if settings is not None else self.shell.language

    def request(self,force=False):
        if force:
            self.loaded_images.clear()
        filters={}
        if self.selected is not None:
            filters["id"]=self.selected[0]
            if self.selected[1]:
                filters["source"]=self.selected[1]
        return self.submit("dungeon."+self.view,filters)

    def submit(self,scope,filters):
        if self.bridge is None:
            self.status.setText(self.ui("alpha.dungeon.no_dungeons"))
            return False
        command=ReadCommand(ReadOperation.MODULE_READ,query=Query(scope,self.language(),filters=filters),source_types=self.source_types())
        if not self.bridge.accepting:
            self.queued=(scope,filters)
            self.status.setText(self.ui("alpha.dungeon.waiting"))
            return False
        try:
            task=self.bridge.submit(command)
        except ValueError:
            self.status.setText(self.shell.ui("status.task_request_rejected"))
            return False
        self.task_id=task.operation_id
        if scope!=IMAGE_SCOPE:
            self.status.setText(self.ui("alpha.dungeon.loading"))
        return True

    def completed(self,event,result):
        if event.task.operation_id==self.task_id:
            self.task_id=None
            ok=result.status in (ResultStatus.OK,ResultStatus.PARTIAL)
            if ok and isinstance(result.data,DungeonImageResult):
                self.loaded_images[result.data.path]=result.data.image
                self.show_image()
            elif ok and isinstance(result.data,DungeonPage):
                if result.data.view==self.view:
                    self.show_page(result.data)
            elif result.status is ResultStatus.CANCELLED:
                self.status.setText(self.shell.ui("state.taskstate.cancelled"))
            else:
                self.status.setText(self.shell.ui(result.errors[0].message_key) if result.errors else self.ui("alpha.dungeon.failed"))
        if self.queued is not None and self.task_id is None:
            queued,self.queued=self.queued,None
            QTimer.singleShot(0,lambda:self.submit(*queued))

    # -- page -----------------------------------------------------------
    def show_page(self,page):
        key=(page.dungeon_id,str(page.source_id))
        if self.page is None or (self.page.dungeon_id,str(self.page.source_id))!=key:
            self.loaded_images.clear()
        self.page=page
        if page.dungeon_id:
            self.selected=key
        self.render()

    def render(self):
        page=self.page
        self.pick.blockSignals(True)
        self.pick.clear()
        for c in page.choices:
            name=c.name if c.name==c.dungeon_id else f"{c.name} ({c.dungeon_id})"
            self.pick.addItem(f"{name} · {source_text(self.shell,c.source_label,c.source_id)}",(c.dungeon_id,str(c.source_id)))
            if (c.dungeon_id,c.source_id)==(page.dungeon_id,page.source_id):
                self.pick.setCurrentIndex(self.pick.count()-1)
        self.pick.blockSignals(False)
        self.clear_layout(self.others)
        if not page.dungeon_id:
            self.heading.setText("")
            self.status.setText(self.ui("alpha.dungeon.no_dungeons"))
            self.body.hide()
            return
        self.body.show()
        self.heading.setText(page.name)
        self.status.setText(f"{page.dungeon_id} · {source_text(self.shell,page.source_label,page.source_id)}")
        button=document_button(self.shell,"dungeon",page.dungeon_id,page.source_id) if page.view=="viewer" else None
        if button is not None:
            self.others.addWidget(button)
        if page.others:
            self.others.addWidget(plain_label(self.ui("alpha.dungeon.other_sources"),wrap=False))
            for link in page.others[:6]:
                self.others.addWidget(self.link_button(link))
        chosen=self.level.currentData()
        levels=difficulties(page) or (tuple(sorted({x for r in page.table("monsters").rows for x in r.cells[2].split(", ") if x}))
            if page.table("monsters") else ())
        self.level.blockSignals(True)
        self.level.clear()
        self.level.addItem(self.ui("alpha.dungeon.all"),None)
        for value in levels:
            self.level.addItem(value,value)
        self.level.setCurrentIndex(max(0,self.level.findData(chosen)))
        self.level.blockSignals(False)
        self.level.setEnabled(bool(levels))
        self.filter.setEnabled(page.view!="viewer")
        self.problems.setText(self.ui("alpha.dungeon.problems")+"\n"+"\n".join(page.problems[:10]) if page.problems else "")
        self.problems.setVisible(bool(page.problems))
        getattr(self,"render_"+page.view)()

    def refresh_rows(self,*_):
        if self.page is not None and self.page.dungeon_id and self.page.view==self.view:
            getattr(self,"render_"+self.view)()

    # -- viewer ---------------------------------------------------------
    def build_viewer(self,host,_):
        root=QVBoxLayout(host)
        root.setContentsMargins(0,0,0,0)
        self.basic=plain_label()
        root.addWidget(self.basic)
        self.images_box=QGroupBox()
        self.images_row=QGridLayout(self.images_box)
        root.addWidget(self.images_box)
        self.plan_box=QGroupBox()
        box=QVBoxLayout(self.plan_box)
        self.plan_note=plain_label()
        box.addWidget(self.plan_note)
        self.cards=QGridLayout()
        box.addLayout(self.cards)
        root.addWidget(self.plan_box)
        self.quest_box=QGroupBox()
        box=QVBoxLayout(self.quest_box)
        self.quest_table=DungeonTableView(self,"viewer_quests")
        box.addWidget(self.quest_table)
        root.addWidget(self.quest_box)
        root.addStretch(1)

    def render_viewer(self):
        page=self.page
        basic=page.table("basic")
        self.basic.setText(" · ".join(f"{self.word('field',r.cells[0])}: {self.word('bool',r.cells[1])}" for r in basic.rows) if basic else "")
        self.basic.setVisible(bool(basic and basic.rows))
        self.clear_layout(self.images_row)
        shown=0
        for image in page.images:
            pixmap=preview(image.image,220,130)
            if pixmap is not None and shown<6:
                picture=QLabel()
                picture.setPixmap(pixmap)
                picture.setToolTip(image.path)
                self.images_row.addWidget(picture,shown//3,shown%3)
                shown+=1
        if not shown:
            self.images_row.addWidget(plain_label(self.ui("alpha.dungeon.no_images")))
        self.images_row.setColumnStretch(3,1)
        self.clear_layout(self.cards)
        links={}
        encounters=page.table("encounters")
        for r in encounters.rows if encounters else ():
            for link in r.links:
                links.setdefault(link.label,link)
        for r in page.table("props").rows if page.table("props") else ():
            if len(r.links)==1:
                links.setdefault(r.cells[2],r.links[0])
        for i,card in enumerate(place_cards(page,self.level.currentData())):
            self.cards.addWidget(self.place_card(card,links),i//3,i%3)
        self.quest_table.show_table(page.table("plot_quests"),"",self.level.currentData())
        self.quest_box.setVisible(page.table("plot_quests") is not None)

    def place_card(self,card,links):
        box=QGroupBox(self.ui("alpha.dungeon.place."+card.place))
        box.setObjectName("dungeonPlace_"+card.place)
        layout=QVBoxLayout(box)
        if card.groups:
            layout.addWidget(plain_label(self.ui("alpha.dungeon.card_rows",rows=card.groups,weight=card.weight) if card.weight
                else self.ui("alpha.dungeon.card_rows_plain",rows=card.groups)))
        items=QListWidget()
        items.setMinimumSize(150,190)
        items.itemClicked.connect(lambda item:item.data(Qt.ItemDataRole.UserRole) and self.shell.open_address(item.data(Qt.ItemDataRole.UserRole)))

        def add(text,name):
            item=QListWidgetItem(text)
            link=links.get(name)
            if link is not None:
                item.setData(Qt.ItemDataRole.UserRole,link.address)
                item.setToolTip(self.ui("alpha.dungeon.links"))
            items.addItem(item)
        for name,count in card.monsters[:CARD_ROWS]:
            add(self.ui("alpha.dungeon.card_in",name=name,rows=count),name)
        for pool,names in card.props:
            header=QListWidgetItem(self.word("kind",pool))
            header.setFlags(Qt.ItemFlag.NoItemFlags)
            items.addItem(header)
            for name in names:
                add("  "+name,name)
        layout.addWidget(items)
        return box

    # -- build / codex --------------------------------------------------
    def build_tables(self,host,view):
        root=QVBoxLayout(host)
        root.setContentsMargins(0,0,0,0)
        tabs=DetailTabs()
        tabs.setObjectName("dungeonTabs_"+view)
        if not hasattr(self,"table_tabs"):
            self.table_tabs={}
        self.table_tabs[view]=tabs
        self.tables[view]={}
        for name in TABLES[view]:
            table=DungeonTableView(self,name if view=="build" else view+"_"+name,height=460)
            self.tables[view][name]=table
            tabs.addTab(table,"")
        root.addWidget(tabs)

    def render_tables(self,view):
        tabs=self.table_tabs[view]
        for i,(name,widget) in enumerate(self.tables[view].items()):
            table=self.page.table(name)
            tabs.setTabVisible(i,table is not None)
            tabs.setTabText(i,self.ui("alpha.dungeon.table."+name)+(f" {len(table.rows)}" if table is not None else ""))
            if table is not None:
                widget.show_table(table,self.filter.text(),self.level.currentData())

    def render_build(self):
        self.render_tables("build")

    def render_codex(self):
        self.render_tables("codex")

    # -- skin -----------------------------------------------------------
    def build_skin(self,host,_):
        root=QHBoxLayout(host)
        root.setContentsMargins(0,0,0,0)
        left=QVBoxLayout()
        row=QHBoxLayout()
        self.skin_group_label=plain_label(wrap=False)
        self.skin_group=SelectField()
        self.skin_group.setObjectName("dungeonSkinGroup")
        self.skin_group.activated.connect(self.refresh_rows)
        row.addWidget(self.skin_group_label)
        row.addWidget(self.skin_group,1)
        left.addLayout(row)
        self.skin_list=QListWidget()
        self.skin_list.setObjectName("dungeonSkinList")
        self.skin_list.setMinimumSize(280,380)
        self.skin_list.currentRowChanged.connect(self.show_image)
        left.addWidget(self.skin_list,1)
        root.addLayout(left,1)
        right=QVBoxLayout()
        self.skin_info=plain_label()
        right.addWidget(self.skin_info)
        pictures=QHBoxLayout()
        self.skin_pictures=[]
        for _ in range(2):
            column=QVBoxLayout()
            caption,picture=plain_label(wrap=False),QLabel()
            picture.setMinimumSize(200,150)
            picture.setAlignment(Qt.AlignmentFlag.AlignTop|Qt.AlignmentFlag.AlignLeft)
            column.addWidget(caption)
            column.addWidget(picture,1)
            pictures.addLayout(column)
            self.skin_pictures.append((caption,picture))
        right.addLayout(pictures,1)
        row=QHBoxLayout()
        self.skin_replace=ActionButton(role="primary")
        self.skin_replace.setObjectName("dungeonSkinReplace")
        self.skin_replace.clicked.connect(self.choose_image)
        self.skin_settings=ActionButton()
        self.skin_settings.clicked.connect(lambda:self.open_view("settings"))
        row.addWidget(self.skin_replace)
        row.addWidget(self.skin_settings)
        row.addStretch(1)
        right.addLayout(row)
        self.skin_status=plain_label()
        self.skin_status.setObjectName("dungeonSkinStatus")
        right.addWidget(self.skin_status)
        root.addLayout(right,3)

    def render_skin(self):
        page=self.page
        groups=tuple(sorted({i.group for i in page.images}))
        chosen=self.skin_group.currentData()
        self.skin_group.clear()
        self.skin_group.addItem(self.ui("alpha.dungeon.all"),None)
        for g in groups:
            self.skin_group.addItem(g,g)
        self.skin_group.setCurrentIndex(max(0,self.skin_group.findData(chosen)))
        chosen=self.skin_group.currentData()
        needle=self.filter.text().strip().casefold()
        prior=self.current_image()
        self.image_index=tuple(i for i in page.images if (chosen is None or i.group==chosen) and needle in i.path.casefold())
        self.skin_list.blockSignals(True)
        self.skin_list.clear()
        for image in self.image_index:
            text=image.path.rsplit("/",1)[-1]
            if image.base_state in ("changed","added"):
                text+=" · "+self.ui("alpha.dungeon.skin."+image.base_state)
            item=QListWidgetItem(text)
            item.setToolTip(image.path)
            self.skin_list.addItem(item)
        if self.image_index:
            self.skin_list.setCurrentRow(next((n for n,i in enumerate(self.image_index) if prior and i.path==prior.path),0))
        self.skin_list.blockSignals(False)
        self.skin_status.setText("" if page.images else self.ui("alpha.dungeon.no_images"))
        self.show_image()

    def current_image(self):
        i=self.skin_list.currentRow()
        return self.image_index[i] if 0<=i<len(self.image_index) else None

    def show_image(self,*_):
        entry=self.current_image()
        self.skin_replace.setEnabled(entry is not None)
        for caption,picture in self.skin_pictures:
            caption.setText("");picture.clear()
        if entry is None:
            self.skin_info.setText("")
            return
        image=self.loaded_images.get(entry.path,entry.image)
        if image is not None and image.status in ("LIMIT","METADATA_READY") and entry.path not in self.loaded_images:
            self.submit(IMAGE_SCOPE,{"path":entry.path,"source":str(self.page.source_id)})
        size=image.dimensions if image is not None and image.dimensions else None
        lines=[self.ui("alpha.dungeon.skin.size",path=entry.path,width=size[0],height=size[1]) if size else entry.path]
        if entry.base_state:
            lines.append(self.ui("alpha.dungeon.skin."+entry.base_state))
        if entry.replaced_by:
            lines.append(self.ui("alpha.dungeon.skin.replaced_by",names=", ".join(entry.replaced_by)))
        self.skin_info.setText("\n".join(lines))
        both=entry.base_state=="changed"
        for (caption,picture),asset,key in zip(self.skin_pictures,(entry.base_image if both else image,image if both else None),
                ("alpha.dungeon.skin.original" if both or self.page.is_base else "alpha.dungeon.skin.current","alpha.dungeon.skin.current")):
            if asset is None:
                continue
            caption.setText(self.ui(key))
            pixmap=preview(asset,360 if both else 680,420)
            if pixmap is None:
                picture.setText(self.ui("alpha.dungeon.skin.unavailable"))
            else:
                picture.setPixmap(pixmap)

    def choose_image(self):
        path,_=QFileDialog.getOpenFileName(self,self.ui("alpha.dungeon.skin.replace"),"","PNG (*.png)")
        if path:
            self.stage_image(path)

    def stage_image(self,file):
        """Read the picked PNG and keep it as a pending change; its size must equal the original."""
        entry=self.current_image()
        try:
            source=Path(file)
            raw=source.read_bytes() if source.stat().st_size<=MAX_IMAGE_BYTES else b""
        except OSError:
            raw=b""
        size=entry.image.dimensions if entry.image is not None else None
        edit={"op":"image","path":entry.path,"png":raw,"size":size or ()}
        plan=self.service.plan(mod_id="check",dungeon_id=self.page.dungeon_id,documents=(),edits=[edit])
        errors=[self.shell.said(f.message) for f in plan.findings if f.level=="error"]
        if errors:
            self.skin_status.setText(" ".join(errors))
            return False
        self.start_edits()
        self.edits=[x for x in self.edits if x[0].get("op")!="image" or x[0]["path"]!=entry.path]
        self.add_edit(edit,self.ui("alpha.dungeon.set.edit_image",path=entry.path))
        self.skin_status.setText(self.ui("alpha.dungeon.skin.staged"))
        return True

    # -- settings: form -------------------------------------------------
    def build_settings(self,host,_):
        root=QVBoxLayout(host)
        root.setContentsMargins(0,0,0,0)
        self.set_intro=plain_label()
        root.addWidget(self.set_intro)
        self.set_tabs=DetailTabs()
        self.set_tabs.setObjectName("dungeonSettingsTabs")
        root.addWidget(self.set_tabs)
        # 1. groups and objects
        page=QWidget();box=QVBoxLayout(page)
        self.rows_table=DungeonTableView(self,"edit_rows")
        self.rows_table.grid.itemSelectionChanged.connect(self.fill_row_form)
        box.addWidget(self.rows_table)
        form=QHBoxLayout()
        self.kind=SelectField();self.kind.setObjectName("dungeonEditKind")
        self.kind.currentIndexChanged.connect(self.kind_changed)
        self.edit_level=SelectField();self.edit_level.setObjectName("dungeonEditLevel")
        for i in range(1,7):
            self.edit_level.addItem(str(i),str(i))
        self.weight=TextField();self.weight.setObjectName("dungeonEditWeight");self.weight.setMaximumWidth(100)
        self.kind_label,self.edit_level_label,self.weight_label=(plain_label(wrap=False) for _ in range(3))
        for widget in (self.kind_label,self.kind,self.edit_level_label,self.edit_level,self.weight_label,self.weight):
            form.addWidget(widget)
        form.addStretch(1)
        box.addLayout(form)
        form=QHBoxLayout()
        self.members_label=plain_label(wrap=False)
        form.addWidget(self.members_label)
        self.members=[]
        for i in range(MAX_SLOTS):
            field=SelectField()
            field.setObjectName(f"dungeonEditMember{i+1}")
            field.setEditable(True)
            field.setInsertPolicy(field.InsertPolicy.NoInsert)
            field.setMinimumWidth(90)
            field.setSizeAdjustPolicy(field.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            self.members.append(field)
            form.addWidget(field,1)
        box.addLayout(form)
        form=QHBoxLayout()
        self.add_button=ActionButton(role="primary");self.add_button.setObjectName("dungeonEditAdd")
        self.add_button.clicked.connect(self.add_row)
        self.change_button=ActionButton();self.change_button.setObjectName("dungeonEditChange")
        self.change_button.clicked.connect(self.change_row)
        self.remove_button=ActionButton();self.remove_button.setObjectName("dungeonEditRemove")
        self.remove_button.clicked.connect(self.remove_row)
        for widget in (self.add_button,self.change_button,self.remove_button):
            form.addWidget(widget)
        form.addStretch(1)
        box.addLayout(form)
        self.rows_note=plain_label()
        box.addWidget(self.rows_note)
        self.set_tabs.addTab(page,"")
        # 2. values
        page=QWidget();box=QVBoxLayout(page)
        self.values_table=DungeonTableView(self,"edit_values")
        self.values_table.grid.itemSelectionChanged.connect(self.fill_value_form)
        box.addWidget(self.values_table)
        form=QHBoxLayout()
        self.value_label=plain_label(wrap=False)
        self.value=TextField();self.value.setObjectName("dungeonEditValue")
        self.value_button=ActionButton(role="primary");self.value_button.setObjectName("dungeonEditValueApply")
        self.value_button.clicked.connect(self.change_value)
        form.addWidget(self.value_label);form.addWidget(self.value,1);form.addWidget(self.value_button)
        box.addLayout(form)
        self.set_tabs.addTab(page,"")
        # 3. new dungeon
        page=QWidget();box=QVBoxLayout(page)
        self.new_note=plain_label()
        box.addWidget(self.new_note)
        grid=QGridLayout()
        self.new_fields={}
        for i,name in enumerate(("new_id","new_index","name_ko","name_en")):
            caption,field=plain_label(wrap=False),TextField()
            field.setObjectName("dungeonNew_"+name)
            grid.addWidget(caption,i,0);grid.addWidget(field,i,1)
            self.new_fields[name]=(caption,field)
        box.addLayout(grid)
        self.new_button=ActionButton(role="primary");self.new_button.setObjectName("dungeonNewAdd")
        self.new_button.clicked.connect(self.add_new_dungeon)
        box.addWidget(self.new_button,0,Qt.AlignmentFlag.AlignLeft)
        box.addStretch(1)
        self.set_tabs.addTab(page,"")
        self.edit_status=plain_label();self.edit_status.setObjectName("dungeonEditStatus")
        root.addWidget(self.edit_status)
        # changes and output
        self.pending_box=QGroupBox()
        box=QVBoxLayout(self.pending_box)
        self.pending_note=plain_label()
        box.addWidget(self.pending_note)
        self.pending=QListWidget();self.pending.setObjectName("dungeonPending");self.pending.setMaximumHeight(120)
        box.addWidget(self.pending)
        form=QHBoxLayout()
        self.undo_button=ActionButton();self.undo_button.setObjectName("dungeonUndo");self.undo_button.clicked.connect(self.undo_edit)
        self.clear_button=ActionButton();self.clear_button.clicked.connect(self.clear_edits)
        form.addWidget(self.undo_button);form.addWidget(self.clear_button);form.addStretch(1)
        box.addLayout(form)
        root.addWidget(self.pending_box)
        self.make_box=QGroupBox()
        box=QVBoxLayout(self.make_box)
        grid=QGridLayout()
        self.mod_id=TextField();self.mod_id.setObjectName("dungeonModId");self.mod_id.setPlaceholderText("my_dungeon_mod")
        self.mod_title=TextField();self.mod_title.setObjectName("dungeonModTitle")
        self.output=TextField();self.output.setObjectName("dungeonModOutput")
        self.mod_id_label,self.mod_title_label,self.output_label=(plain_label(wrap=False) for _ in range(3))
        self.browse=ActionButton();self.browse.clicked.connect(self.choose_output)
        for i,(caption,field) in enumerate(((self.mod_id_label,self.mod_id),(self.mod_title_label,self.mod_title),(self.output_label,self.output))):
            grid.addWidget(caption,i,0);grid.addWidget(field,i,1)
        grid.addWidget(self.browse,2,2)
        box.addLayout(grid)
        form=QHBoxLayout()
        self.preview_button=ActionButton();self.preview_button.setObjectName("dungeonModPreview");self.preview_button.clicked.connect(self.preview_mod)
        self.make_button=ActionButton(role="primary");self.make_button.setObjectName("dungeonModMake");self.make_button.clicked.connect(self.make_mod)
        form.addWidget(self.preview_button);form.addWidget(self.make_button);form.addStretch(1)
        box.addLayout(form)
        self.make_status=plain_label();self.make_status.setObjectName("dungeonModStatus")
        self.make_status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.addWidget(self.make_status)
        self.findings=ReadOnlyText();self.findings.setObjectName("dungeonModFindings");self.findings.setMaximumHeight(120);self.findings.hide()
        box.addWidget(self.findings)
        self.files=QTableWidget(0,2);self.files.setObjectName("dungeonModFiles")
        self.files.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.files.verticalHeader().hide()
        self.files.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.files.setMinimumHeight(140);self.files.hide()
        box.addWidget(self.files)
        root.addWidget(self.make_box)

    def translate_settings(self):
        u=lambda key:self.ui("alpha.dungeon.set."+key)
        self.set_intro.setText(u("intro"))
        for i,key in enumerate(("tab_rows","tab_values","tab_new")):
            self.set_tabs.setTabText(i,u(key))
        for widget,key in ((self.kind_label,"kind"),(self.edit_level_label,"level"),(self.weight_label,"weight"),(self.members_label,"members"),
                (self.rows_note,"rows_note"),(self.value_label,"new_value"),(self.new_note,"new_note"),(self.mod_id_label,"mod_id"),
                (self.mod_title_label,"mod_title"),(self.output_label,"output")):
            widget.setText(u(key))
        for button,key in ((self.add_button,"add"),(self.change_button,"change"),(self.remove_button,"remove"),(self.value_button,"apply_value"),
                (self.new_button,"new_add"),(self.undo_button,"undo"),(self.clear_button,"clear"),(self.browse,"browse"),
                (self.preview_button,"preview"),(self.make_button,"make")):
            button.setText(u(key));button.setAccessibleName(u(key))
        for name,(caption,field) in self.new_fields.items():
            caption.setText(u(name));field.setAccessibleName(u(name))
        for field,key in ((self.weight,"weight"),(self.value,"new_value"),(self.mod_id,"mod_id"),(self.mod_title,"mod_title"),(self.output,"output"),
                (self.kind,"kind"),(self.edit_level,"level"),*((m,"members") for m in self.members)):
            field.setAccessibleName(u(key))
        self.pending_box.setTitle(u("pending"))
        self.make_box.setTitle(u("make"))
        self.files.setHorizontalHeaderLabels([u("col_file"),u("col_origin")])
        chosen=self.kind.currentData()
        self.kind.blockSignals(True)
        self.kind.clear()
        for k in (*(k for k in ENCOUNTER_KINDS if k!="named"),*PROP_POOLS):
            self.kind.addItem(self.word("kind",k),k)
        self.kind.setCurrentIndex(max(0,self.kind.findData(chosen)))
        self.kind.blockSignals(False)
        self.show_pending()

    def render_settings(self):
        page=self.page
        self.protected=page.protected
        if self.edits_for is not None and self.edits_for!=(page.dungeon_id,str(page.source_id)):
            self.clear_edits()
        self.edits_for=(page.dungeon_id,str(page.source_id))
        self.member_group=None
        self.rows_table.show_table(self.edit_rows(),self.filter.text(),self.level.currentData())
        self.values_table.show_table(page.table("values"),self.filter.text())
        self.kind_changed()
        self.show_pending()

    def edit_rows(self):
        """Encounters and objects in one table (objects have no difficulty)."""
        page=self.page
        encounters,props=page.table("encounters"),page.table("props")
        columns=("kind","difficulty","condition","weight","monsters")
        rows=[replace(r,cells=r.cells[:5]) for r in encounters.rows if r.cells[0]!="named"]
        rows+=[replace(r,cells=(r.cells[0],"","",r.cells[1],r.cells[2])) for r in props.rows]
        return replace(encounters,columns=columns,rows=tuple(rows))

    def kind_changed(self,*_):
        if self.page is None:
            return
        encounter=self.kind.currentData() in ENCOUNTER_KINDS
        self.edit_level.setEnabled(encounter)
        for field in self.members[1:]:
            field.setEnabled(encounter)
        group="monster" if encounter else "prop"
        if getattr(self,"member_group",None)==group:
            return
        self.member_group=group
        for field in self.members:
            field.clear()
            field.addItem("",None)
            for key,text in (self.page.known_monsters if encounter else self.page.known_props):
                field.addItem(text,key)
            completer=QCompleter(field.model(),field)
            completer.setFilterMode(Qt.MatchFlag.MatchContains)
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            field.setCompleter(completer)
            field.setCurrentIndex(0)

    def member_values(self):
        out=[]
        for field in self.members:
            text=field.currentText().strip()
            if text and field.isEnabled():
                index=field.findText(text)
                out.append(field.itemData(index) if index>0 else text)
        return out

    def fill_row_form(self):
        row=self.rows_table.current()
        if row is None:
            return
        self.kind.setCurrentIndex(max(0,self.kind.findData(row.cells[0])))
        if row.cells[1]:
            self.edit_level.setCurrentIndex(max(0,self.edit_level.findData(row.cells[1])))
        self.weight.setText(row.cells[3])
        types=row.key.split()
        for i,field in enumerate(self.members):
            index=field.findData(types[i]) if i<len(types) else 0
            field.setCurrentIndex(index if index>=0 else 0)
            if index<0:
                field.setEditText(types[i])

    def fill_value_form(self):
        row=self.values_table.current()
        if row is not None:
            self.value.setText(row.cells[2])

    # -- settings: edits ------------------------------------------------
    def start_edits(self):
        key=(self.page.dungeon_id,str(self.page.source_id))
        if self.edits_for!=key:
            self.clear_edits()
            self.edits_for=key

    def add_edit(self,edit,text):
        self.edits.append((edit,text))
        self.edit_status.setText("")
        self.show_pending()

    def check_and_add(self,edit,text):
        """Reject a bad edit right away with the reason instead of at the end."""
        plan=self.plan([edit])
        errors=[self.shell.said(f.message) for f in plan.findings if f.level=="error" and f.code!="no_changes"]
        if errors:
            self.edit_status.setText(" ".join(errors))
            return False
        self.add_edit(edit,text)
        report_content(self.shell,self.plan([e for e,_ in self.edits]).files)
        return True

    def names(self,types):
        known=dict(self.page.known_monsters)|dict(self.page.known_props)
        return ", ".join(known.get(t,t) for t in types)

    def add_row(self):
        kind,types,weight=self.kind.currentData(),self.member_values(),self.weight.text().strip()
        if kind in ENCOUNTER_KINDS:
            level=self.edit_level.currentData()
            return self.check_and_add({"op":"add_encounter","kind":kind,"difficulty":level,"weight":weight,"types":types},
                self.ui("alpha.dungeon.set.edit_add",kind=self.word("kind",kind),level=level,weight=weight,types=self.names(types)))
        return self.check_and_add({"op":"add_prop","kind":kind,"weight":weight,"types":types},
            self.ui("alpha.dungeon.set.edit_add_prop",kind=self.word("kind",kind),weight=weight,types=self.names(types)))

    def _row_or_hint(self,table):
        row=table.current()
        if row is None:
            self.edit_status.setText(self.ui("alpha.dungeon.set.pick_row"))
        return row

    def change_row(self):
        row=self._row_or_hint(self.rows_table)
        if row is None:
            return False
        self.drop_edits(row.path,row.line)
        types,weight=self.member_values(),self.weight.text().strip()
        return self.check_and_add({"op":"set_row","path":row.path,"line":row.line,"weight":weight,"types":types},
            self.ui("alpha.dungeon.set.edit_change",place=self.row_place(row),weight=weight,types=self.names(types)))

    def remove_row(self):
        row=self._row_or_hint(self.rows_table)
        if row is None:
            return False
        self.drop_edits(row.path,row.line)
        return self.check_and_add({"op":"remove_row","path":row.path,"line":row.line},
            self.ui("alpha.dungeon.set.edit_remove",place=self.row_place(row),types=row.cells[4]))

    def row_place(self,row):
        return " ".join(x for x in (self.word("kind",row.cells[0]),row.cells[1],row.cells[2]) if x)

    def drop_edits(self,path,handle):
        """One change per row or value: a new one replaces the earlier one."""
        self.edits=[x for x in self.edits if x[0].get("path")!=path or x[0].get("line",x[0].get("pointer"))!=handle]
        self.show_pending()

    def change_value(self):
        row=self._row_or_hint(self.values_table)
        if row is None:
            return False
        self.drop_edits(row.path,row.key)
        new=self.value.text()
        return self.check_and_add({"op":"set_value","path":row.path,"pointer":row.key,"value":new},
            self.ui("alpha.dungeon.set.edit_value",name=f"{row.cells[0]} {row.cells[1]}",old=row.cells[2],new=new))

    def add_new_dungeon(self):
        values={k:f.text().strip() for k,(_,f) in self.new_fields.items()}
        edit={"op":"new_dungeon","id":values["new_id"],"id_index":values["new_index"],"name_ko":values["name_ko"],"name_en":values["name_en"],
            "existing":[c.dungeon_id for c in self.page.choices],"used_indexes":list(self.page.used_indexes)}
        self.edits=[x for x in self.edits if x[0]["op"]!="new_dungeon"]
        return self.check_and_add(edit,self.ui("alpha.dungeon.set.edit_new",id=values["new_id"]))

    def show_pending(self):
        self.pending.clear()
        for _,text in self.edits:
            self.pending.addItem(text)
        self.pending_note.setText("" if self.edits else self.ui("alpha.dungeon.set.pending_none"))
        self.pending_note.setVisible(not self.edits)
        self.pending.setVisible(bool(self.edits))
        for button in (self.undo_button,self.clear_button,self.preview_button,self.make_button):
            button.setEnabled(bool(self.edits))

    def undo_edit(self):
        i=self.pending.currentRow()
        if self.edits:
            self.edits.pop(i if i>=0 else -1)
            self.show_pending()

    def clear_edits(self):
        self.edits=[]
        self.show_pending()

    # -- settings: make -------------------------------------------------
    def values(self,edits,mod_id):
        return {"mod_id":mod_id,"dungeon_id":self.page.dungeon_id,"documents":self.page.documents,"edits":edits,
            "title":self.mod_title.text(),"known_monsters":[k for k,_ in self.page.known_monsters],
            "known_props":[k for k,_ in self.page.known_props]}

    def plan(self,edits):
        return self.service.plan(**self.values(edits,self.mod_id.text().strip() or "check"))

    def choose_output(self):
        path=QFileDialog.getExistingDirectory(self,self.output_label.text())
        if path:
            self.output.setText(path)

    def show_plan(self,plan):
        self.findings.setPlainText("\n".join(f"[{self.ui('set.level_'+f.level)}] {self.shell.said(f.message)}" for f in plan.findings))
        self.findings.setVisible(bool(plan.findings))
        rows=[(f.path,f.origin) for f in plan.files]+[(p,"image") for p,_ in plan.images]
        self.files.setRowCount(len(rows))
        self.files.setVisible(bool(rows))
        for i,(path,origin) in enumerate(rows):
            self.files.setItem(i,0,QTableWidgetItem(path))
            self.files.setItem(i,1,QTableWidgetItem(self.ui("alpha.dungeon.set.origin_"+origin)))

    def preview_mod(self):
        plan=self.service.plan(**self.values([e for e,_ in self.edits],self.mod_id.text().strip()))
        self.show_plan(plan)
        report_content(self.shell,plan.files)
        self.make_status.setText(self.ui("alpha.dungeon.set.ready") if plan.ok else self.ui("alpha.dungeon.refused.plan_has_errors"))
        return plan

    def make_mod(self):
        """approved_write: only from this button press."""
        if not self.mod_id.text().strip() or not self.output.text().strip():
            self.make_status.setText(self.ui("alpha.dungeon.set.need_output"))
            return None
        made=self.service.write(self.output.text().strip(),**self.values([e for e,_ in self.edits],self.mod_id.text().strip()))
        self.show_plan(made["plan"])
        if made["refused"]:
            self.make_status.setText(self.ui("alpha.dungeon.set.not_made",reason=self.ui("alpha.dungeon.refused."+made["refused"])))
            return None
        result=made["result"]
        self.make_status.setText(self.ui("alpha.dungeon.set.made",path=result["destination"],count=len(result["written"])+len(result["borrowed_art"])))
        return result
