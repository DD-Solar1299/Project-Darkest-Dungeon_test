"""Data relation explorer screen (Analysis & Research > analysis.relations).

Left: find a record, or list reference problems. Right: the relation tree of one record.
The panel only builds a Query (sent as MODULE_READ) and shows the result. Read only.
"""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QListWidget,QListWidgetItem,QSplitter,QComboBox,QSpinBox,
    QTreeWidget,QTreeWidgetItem,QHeaderView)
from dd_viewer.frontend.components.wrap_row import WrapRow
from dd_viewer.frontend.components.primitives import ActionButton,TextField,label as plain_label,present_toggle
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_relations import (DEFAULT_DEPTH,KINDS_IN_USE,MAX_DEPTH,MAX_TEXT,ROUTE,SCOPE_EXPLORE,
    SCOPE_PROBLEMS,SCOPE_SEARCH,LinkStatus,RelationProblems,RelationSearch,RelationTree,RowMark)

PREFIX="alpha.analysis."
NODE=Qt.ItemDataRole.UserRole
COLUMNS=("target","kind","status","source","evidence")


class AnalysisRelationsPanel(QWidget):
    routes=(ROUTE,)

    def __init__(self,shell,bridge):
        super().__init__()
        self.setObjectName("analysisRelationsPanel")
        self.shell,self.bridge=shell,bridge
        self.mode="explore"
        self.task_id=None
        self.queued=None
        self.search_data=self.problem_data=self.tree_data=None
        self.current=None                       # (type, id, source) being explored
        self.past=[]
        self.message=None                       # status line key, kept so a language change can redraw it
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label()
        root.addWidget(self.intro)
        modes=QHBoxLayout()
        self.explore_button,self.problem_button=ActionButton(),ActionButton()
        self.explore_button.setObjectName("relationModeExplore")
        self.problem_button.setObjectName("relationModeProblems")
        self.explore_button.clicked.connect(lambda:self.set_mode("explore"))
        self.problem_button.clicked.connect(lambda:self.set_mode("problems"))
        modes.addWidget(self.explore_button)
        modes.addWidget(self.problem_button)
        modes.addStretch(1)
        root.addLayout(modes)
        row=QHBoxLayout()
        self.type_box=QComboBox()
        self.type_box.setObjectName("relationType")
        self.type_box.currentIndexChanged.connect(lambda _:self.run_search())
        self.query=TextField()
        self.query.setObjectName("relationQuery")
        self.query.setMaxLength(MAX_TEXT)
        self.query.returnPressed.connect(self.run_search)
        self.search_button=ActionButton(role="primary")
        self.search_button.setObjectName("relationSearch")
        self.search_button.clicked.connect(self.run_search)
        row.addWidget(self.type_box)
        row.addWidget(self.query,1)
        row.addWidget(self.search_button)
        root.addLayout(row)
        self.status=plain_label()
        self.status.setObjectName("relationStatus")
        root.addWidget(self.status)
        split=QSplitter(Qt.Orientation.Horizontal)
        self.list=QListWidget()
        self.list.setObjectName("relationList")
        self.list.setMinimumWidth(260)
        self.list.itemClicked.connect(self._picked)
        self.list.itemActivated.connect(self._picked)
        split.addWidget(self.list)
        right=QWidget()
        side=QVBoxLayout(right)
        side.setContentsMargins(0,0,0,0)
        self.heading=plain_label()
        self.heading.setObjectName("relationHeading")
        side.addWidget(self.heading)
        controls=WrapRow()
        self.labels={}
        self.direction_box,self.kind_box,self.status_box=QComboBox(),QComboBox(),QComboBox()
        self.depth_box=QSpinBox()
        self.depth_box.setRange(1,MAX_DEPTH)
        self.depth_box.setValue(DEFAULT_DEPTH)
        for name,widget in (("direction",self.direction_box),("depth",self.depth_box),("kind",self.kind_box),("status",self.status_box)):
            widget.setObjectName("relation"+name.title())
            self.labels[name]=plain_label(wrap=False)
            pair=QHBoxLayout()
            pair.addWidget(self.labels[name])
            pair.addWidget(widget,1)
            controls.addLayout(pair)
        for value in ("both","out","in"):
            self.direction_box.addItem("",value)
        for box,values in ((self.kind_box,KINDS_IN_USE),(self.status_box,tuple(LinkStatus))):
            box.addItem("",None)
            for value in values:
                box.addItem("",value.value)
        controls.addStretch(1)
        side.addLayout(controls)
        for box in (self.direction_box,self.kind_box,self.status_box):
            box.currentIndexChanged.connect(lambda _:self.refresh_tree())
        self.depth_box.valueChanged.connect(lambda _:self.refresh_tree())
        self.summary=plain_label()
        self.summary.setObjectName("relationSummary")
        side.addWidget(self.summary)
        self.tree=QTreeWidget()
        self.tree.setObjectName("relationTree")
        self.tree.setColumnCount(len(COLUMNS))
        self.tree.itemSelectionChanged.connect(self._update_actions)
        self.tree.itemDoubleClicked.connect(lambda *_:self.recenter())
        side.addWidget(self.tree,1)
        actions=QHBoxLayout()
        self.back_button,self.recenter_button,self.open_button=ActionButton(),ActionButton(),ActionButton()
        for name,button,slot in (("relationBack",self.back_button,self.go_back),("relationRecenter",self.recenter_button,self.recenter),
                ("relationOpen",self.open_button,self.open_selected)):
            button.setObjectName(name)
            button.clicked.connect(slot)
            actions.addWidget(button)
        actions.addStretch(1)
        side.addLayout(actions)
        split.addWidget(right)
        split.setStretchFactor(1,3)
        split.setMinimumHeight(420)
        root.addWidget(split,1)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self.translate()

    # -- text -----------------------------------------------------------
    def text(self,key,**values):
        value=self.shell.ui(PREFIX+key).removeprefix(PREFIX)        # an unknown key comes back as the key
        return value.format(**values) if values else value

    def type_name(self,entity_type):
        value=self.text("type."+entity_type)
        return entity_type if value=="type."+entity_type else value

    def _title(self,node):
        name=node.name if node.name==node.data_id else f"{node.name} ({node.data_id})"
        return f"{name} · {self.type_name(node.entity_type)}"

    def _source(self,label):
        """Service labels start with the source type value; show its name instead."""
        kind,dot,rest=label.partition(" · ")
        name=self.text("source."+kind)
        return (kind if name=="source."+kind else name)+dot+rest

    def _sources(self,labels):
        return ", ".join(map(self._source,labels))

    def translate(self):
        self.intro.setText(self.text("intro"))
        for button,key in ((self.explore_button,"mode.explore"),(self.problem_button,"mode.problems"),(self.search_button,"search"),
                (self.back_button,"back"),(self.recenter_button,"recenter"),(self.open_button,"open")):
            button.setText(self.text(key))
            button.setAccessibleName(self.text(key))
        self.query.setPlaceholderText(self.text("search_placeholder"))
        self.query.setAccessibleName(self.text("search_placeholder"))
        self.type_box.setAccessibleName(self.text("all_types"))
        for name,widget in (("direction",self.direction_box),("depth",self.depth_box),("kind",self.kind_box),("status",self.status_box)):
            self.labels[name].setText(self.text(name))
            widget.setAccessibleName(self.text(name))
        for box,prefix in ((self.direction_box,"direction."),(self.kind_box,"kind."),(self.status_box,"status.")):
            for i in range(box.count()):
                value=box.itemData(i)
                box.setItemText(i,self.text("all") if value is None else self.text(prefix+value.casefold()))
        self.tree.setHeaderLabels([self.text("column."+c) for c in COLUMNS])
        self._fill_types()
        self._render_mode()

    def _say(self,key):
        self.message=key
        self.status.setText(self.text(key) if key else "")

    # -- routing --------------------------------------------------------
    def show_route(self,route):
        self.setVisible(route==ROUTE)
        if route==ROUTE and self.search_data is None and self.task_id is None and self.queued is None and self.current is None:
            self.run_search()

    def open_params(self,route,params):
        """?type=&id=[&source=] explores one record; ?q= searches."""
        params=dict(params)
        if route!=ROUTE or set(params)-{"type","id","source","q"}:
            return False
        if params.get("type") and params.get("id"):
            self.set_mode("explore",load=False)
            self.explore(params["type"],params["id"],params.get("source"))
            return True
        if params.get("q"):
            self.set_mode("explore",load=False)
            self.query.setText(params["q"][:MAX_TEXT])
            self.run_search()
            return True
        return False

    # -- requests -------------------------------------------------------
    def _submit(self,query):
        if self.bridge is None:
            self._say("no_data")
            return
        if not self.bridge.accepting:
            self.queued=query                   # only the newest request matters
            self._say("waiting")
            return
        panel=self.shell.read_panel
        types=(tuple(panel.selected_types) if panel is not None else ()) or tuple(SOURCE_TYPES)
        try:
            self.task_id=self.bridge.submit(ReadCommand(ReadOperation.MODULE_READ,query=query,source_types=types)).operation_id
        except ValueError:
            self._say("rejected")
            return
        self._say("loading")

    def _language(self):
        settings=self.shell.applied_settings
        return settings.game_language if settings is not None else self.shell.language

    def run_search(self):
        text=self.query.text().strip() or None
        if self.mode=="problems":
            self._submit(Query(SCOPE_PROBLEMS,self._language(),text=text))
        else:
            kind=self.type_box.currentData()
            self._submit(Query(SCOPE_SEARCH,self._language(),text=text,filters={"type":kind} if kind else {}))

    def explore(self,entity_type,data_id,source=None,*,remember=True):
        target=(entity_type,data_id,source)
        if remember and self.current is not None and self.current!=target:
            self.past.append(self.current)
        self.current=target
        self.refresh_tree()

    def refresh_tree(self):
        if self.current is None:
            return
        entity_type,data_id,source=self.current
        filters={"type":entity_type,"id":data_id,"direction":self.direction_box.currentData(),"depth":self.depth_box.value()}
        if source:
            filters["source"]=source
        for name,box in (("kinds",self.kind_box),("statuses",self.status_box)):
            if box.currentData() is not None:
                filters[name]=(box.currentData(),)
        self._submit(Query(SCOPE_EXPLORE,self._language(),filters=filters))

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.queued is not None:
                QTimer.singleShot(0,self._send_queued)
            return
        self.task_id=None
        if result.status is ResultStatus.CANCELLED:
            self._say("cancelled")
        elif result.status is ResultStatus.ERROR or result.data is None:
            key=result.errors[0].message_key if result.errors else PREFIX+"no_data"
            self._say(key.removeprefix(PREFIX) if key.startswith(PREFIX) else "rejected")
        else:
            self._say(None)
            if isinstance(result.data,RelationSearch):
                self.search_data=result.data
                self._fill_types()
                self._render_list()
            elif isinstance(result.data,RelationProblems):
                self.problem_data=result.data
                self._render_list()
            elif isinstance(result.data,RelationTree):
                self.tree_data=result.data
                self._render_tree()
        if self.queued is not None:
            QTimer.singleShot(0,self._send_queued)

    def _send_queued(self):
        query,self.queued=self.queued,None
        if query is not None:
            self._submit(query)

    # -- left side ------------------------------------------------------
    def set_mode(self,mode,*,load=True):
        changed,self.mode=self.mode!=mode,mode
        self._render_mode()
        if changed and load:
            self.run_search()

    def _render_mode(self):
        present_toggle(self.explore_button,self.mode=="explore",self.text("mode.explore"))
        present_toggle(self.problem_button,self.mode=="problems",self.text("mode.problems"))
        self.type_box.setVisible(self.mode=="explore")
        self._render_list()
        self._render_tree()

    def _fill_types(self):
        selected=self.type_box.currentData()
        types=self.search_data.entity_types if self.search_data is not None else ()
        self.type_box.blockSignals(True)
        self.type_box.clear()
        self.type_box.addItem(self.text("all_types"),None)
        for value in sorted(types,key=self.type_name):
            self.type_box.addItem(self.type_name(value),value)
        self.type_box.setCurrentIndex(max(0,self.type_box.findData(selected)))
        self.type_box.blockSignals(False)

    def _add_item(self,text,node,tip=""):
        item=QListWidgetItem(text)
        item.setData(NODE,node)
        item.setToolTip(tip or text)
        self.list.addItem(item)

    def _render_list(self):
        self.list.clear()
        lines=[self.text(self.message)] if self.message else []
        if self.mode=="explore" and self.search_data is not None:
            data=self.search_data
            for node in data.items:
                self._add_item(f"{self._title(node)}\n{self._source(node.source_label)}",node)
            lines.append(self.text("found",count=len(data.items),total=data.total) if data.items else self.text("empty"))
        elif self.mode=="problems" and self.problem_data is not None:
            data=self.problem_data
            for p in data.items:
                text=f"{self.text('status.'+p.status.value.casefold())}: {p.target_id} · {self.type_name(p.target_type)}\n← {self._title(p.origin)}"
                tip=f"{self._source(p.origin.source_label)}\n{p.evidence_file} · {p.evidence_span}"
                if p.candidates:
                    tip+="\n"+self.text("candidates",sources=self._sources(p.candidates))
                self._add_item(text,p.origin,tip)
            if data.cycles:
                head=QListWidgetItem(self.text("problems.cycles"))
                head.setFlags(Qt.ItemFlag.NoItemFlags)
                self.list.addItem(head)
                for cycle in data.cycles:
                    self._add_item(" ↺ ".join(n.data_id for n in cycle)+f" · {self.type_name(cycle[0].entity_type)}",cycle[0])
            counts=dict(data.counts)
            lines.append(self.text("problems.summary",missing=counts[LinkStatus.MISSING],ambiguous=counts[LinkStatus.AMBIGUOUS],
                cross=counts[LinkStatus.CROSS_SOURCE],cycles=data.cycle_total))
            lines.append(self.text("problems.shown",count=len(data.items),total=data.total) if data.items or data.cycles else self.text("problems.none"))
            lines.extend(self._limits(data))
            lines.append(self.text("problems.note"))
        self.status.setText("\n".join(lines))

    def _limits(self,data):
        lines=[]
        if data.base_missing:
            lines.append(self.text("limit.base"))
        if data.incomplete_sources:
            lines.append(self.text("limit.sources",sources=", ".join(data.incomplete_sources)))
        return lines

    def _picked(self,item):
        node=item.data(NODE)
        if node is not None and node.ref is not None:
            self.explore(node.entity_type,node.data_id,str(node.ref.source_id))

    # -- right side -----------------------------------------------------
    def _render_tree(self):
        self.tree.clear()
        data=self.tree_data
        if data is None:
            self.heading.setText(self.text("hint"))
            self.summary.clear()
            self._update_actions()
            return
        self.heading.setText(f"{self._title(data.root)}\n{self._source(data.root.source_label)}")
        groups,items={},[]
        for incoming in dict.fromkeys(r.incoming for r in data.rows):
            groups[incoming]=QTreeWidgetItem(self.tree,[self.text("group.in" if incoming else "group.out")])
            groups[incoming].setFirstColumnSpanned(True)
        for row in data.rows:
            evidence=f"{row.evidence_file} · {row.evidence_span}"
            if row.evidence_count>1:
                evidence+=" "+self.text("evidence_count",count=row.evidence_count-1)
            title=self._title(row.node)
            if row.mark is not RowMark.NONE:
                title+="  "+self.text("mark."+row.mark.value.casefold())
            status=self.text("status."+row.status.value.casefold())
            if row.status is LinkStatus.RESOLVED and not row.confirmed:
                status+=f" ({self.text('path_unconfirmed')})"
            item=QTreeWidgetItem(groups[row.incoming] if row.parent<0 else items[row.parent],
                [title,self.text("kind."+row.kind.value.casefold()),status,self._source(row.node.source_label),evidence])
            item.setData(0,NODE,row.node)
            for column in range(len(COLUMNS)):
                item.setToolTip(column,item.text(column))
            if row.node.also_in:
                item.setToolTip(0,title+"\n"+self.text("also_in",sources=self._sources(row.node.also_in)))
            if not row.matches:
                item.setDisabled(True)          # shown only as the path to a match
            items.append(item)
        self.tree.expandAll()
        header=self.tree.header()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for column,width in enumerate((330,80,170,150)):
            header.resizeSection(column,width)
        lines=[self.text("summary",direct=data.direct,indirect=data.indirect,unconfirmed=data.unconfirmed,unresolved=data.unresolved)
            if data.rows else self.text("no_links")]
        if data.root.also_in:
            lines.append(self.text("also_in",sources=self._sources(data.root.also_in)))
        if data.hidden:
            lines.append(self.text("hidden",count=data.hidden))
        if data.depth_limited:
            lines.append(self.text("limit.depth",count=data.depth_limited))
        if data.row_limited:
            lines.append(self.text("limit.rows"))
        self.summary.setText("\n".join(lines+self._limits(data)))
        self._update_actions()

    def _selected(self):
        items=self.tree.selectedItems()
        node=items[0].data(0,NODE) if items else None
        return node if node is not None and node.ref is not None else None

    def _update_actions(self):
        node=self._selected()
        shown=node or (self.tree_data.root if self.tree_data is not None else None)
        self.back_button.setEnabled(bool(self.past))
        self.recenter_button.setEnabled(node is not None)
        self.open_button.setEnabled(shown is not None and shown.address is not None)

    def recenter(self):
        node=self._selected()
        if node is not None:
            self.explore(node.entity_type,node.data_id,str(node.ref.source_id))

    def go_back(self):
        if self.past:
            self.explore(*self.past.pop(),remember=False)

    def open_selected(self):
        node=self._selected() or (self.tree_data.root if self.tree_data is not None else None)
        if node is not None and node.address is not None:
            self.shell.open_address(node.address)
