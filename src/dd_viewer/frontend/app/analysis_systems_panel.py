"""Game system explorer screen (Analysis & Research > analysis.systems).

Left: systems, unclassified keys or calculation rules. Right: one system, one definition or one rule.
The panel only builds a Query (sent as MODULE_READ) and shows the result. Read only.
"""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QListWidget,QListWidgetItem,QSplitter,QComboBox,QSpinBox,
    QTreeWidget,QTreeWidgetItem,QHeaderView)
from dd_viewer.frontend.components.primitives import ActionButton,TextField,label as plain_label,present_toggle
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_systems import (MAX_TEXT,ROUTE,SCOPE_OVERVIEW,SCOPE_RECORD,SCOPE_RULES,SCOPE_SYSTEM,STATE_FIELDS,
    InteractionKind,RuleList,SystemDetail,SystemGroup,SystemOverview,SystemRecord)

PREFIX="alpha.analysis_systems."
NODE=Qt.ItemDataRole.UserRole
MODES=("systems","unclassified","rules")
STATE_COLUMNS=4


class AnalysisSystemsPanel(QWidget):
    routes=(ROUTE,)

    def __init__(self,shell,bridge):
        super().__init__()
        self.setObjectName("analysisSystemsPanel")
        self.shell,self.bridge=shell,bridge
        self.mode="systems"
        self.task_id=None
        self.queued=None
        self.overview=self.rules=self.shown=None   # shown: SystemDetail | SystemRecord | GameRule
        self.current=None                          # ("system", id) | ("record", type, id, source) | ("rule", GameRule)
        self.past=[]
        self.message=None
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label()
        root.addWidget(self.intro)
        modes=QHBoxLayout()
        self.mode_buttons={}
        for mode in MODES:
            button=self.mode_buttons[mode]=ActionButton()
            button.setObjectName("systemMode"+mode.title())
            button.clicked.connect(lambda _=False,m=mode:self.set_mode(m))
            modes.addWidget(button)
        modes.addStretch(1)
        root.addLayout(modes)
        row=QHBoxLayout()
        self.group_box=QComboBox()
        self.group_box.setObjectName("systemGroup")
        for group in (None,*SystemGroup):
            self.group_box.addItem("",group.value if group else None)
        self.group_box.currentIndexChanged.connect(lambda _:self._render_list())
        self.query=TextField()
        self.query.setObjectName("systemQuery")
        self.query.setMaxLength(MAX_TEXT)
        self.query.textChanged.connect(lambda _:self._render_list())
        row.addWidget(self.group_box)
        row.addWidget(self.query,1)
        root.addLayout(row)
        self.status=plain_label()
        self.status.setObjectName("systemStatus")
        root.addWidget(self.status)
        split=QSplitter(Qt.Orientation.Horizontal)
        self.list=QListWidget()
        self.list.setObjectName("systemList")
        self.list.setMinimumWidth(260)
        self.list.itemClicked.connect(self._picked)
        self.list.itemActivated.connect(self._picked)
        split.addWidget(self.list)
        right=QWidget()
        side=QVBoxLayout(right)
        side.setContentsMargins(0,0,0,0)
        self.heading=plain_label()
        self.heading.setObjectName("systemHeading")
        side.addWidget(self.heading)
        self.state_area=QWidget()
        self.state_area.setObjectName("systemState")
        grid=QGridLayout(self.state_area)
        grid.setContentsMargins(0,0,0,0)
        self.state_note=plain_label()
        grid.addWidget(self.state_note,0,0,1,STATE_COLUMNS*2)
        self.state_inputs,self.state_labels={},{}
        for i,(name,rule) in enumerate(STATE_FIELDS):
            if type(rule[0]) is int:
                box=QSpinBox()
                box.setRange(rule[0]-1,rule[1])     # the lowest step means "not known"
                box.setValue(rule[0]-1)
                box.setKeyboardTracking(False)
                box.valueChanged.connect(lambda _:self.refresh_record())
            else:
                box=QComboBox()
                for value in (None,*rule):
                    box.addItem("",value)
                box.currentIndexChanged.connect(lambda _:self.refresh_record())
            box.setObjectName("systemState_"+name)
            self.state_inputs[name],self.state_labels[name]=box,plain_label(wrap=False)
            line,column=divmod(i,STATE_COLUMNS)
            grid.addWidget(self.state_labels[name],line+1,column*2)
            grid.addWidget(box,line+1,column*2+1)
        side.addWidget(self.state_area)
        self.summary=plain_label()
        self.summary.setObjectName("systemSummary")
        side.addWidget(self.summary)
        self.tree=QTreeWidget()
        self.tree.setObjectName("systemTree")
        self.tree.setColumnCount(3)
        self.tree.itemSelectionChanged.connect(self._update_actions)
        self.tree.itemDoubleClicked.connect(lambda *_:self.open_detail())
        side.addWidget(self.tree,1)
        actions=QHBoxLayout()
        self.back_button,self.detail_button,self.relation_button,self.open_button=(ActionButton() for _ in range(4))
        for name,button,slot in (("systemBack",self.back_button,self.go_back),("systemDetail",self.detail_button,self.open_detail),
                ("systemRelations",self.relation_button,self.open_relations),("systemOpen",self.open_button,self.open_selected)):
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

    def _known(self,key,fallback):
        value=self.text(key)
        return fallback if value==key else value

    def system_name(self,system):
        return self._known("system."+system,system)

    def type_name(self,entity_type):
        """Record kinds are named once, by the relation explorer's strings."""
        key="alpha.analysis.type."+entity_type
        value=self.shell.ui(key)
        return entity_type if value==key else value

    def _source(self,label):
        kind,dot,rest=label.partition(" · ")
        key="alpha.analysis.source."+kind
        value=self.shell.ui(key)
        return (kind if value==key else value)+dot+rest

    def _title(self,node):
        name=node.name if node.name==node.data_id else f"{node.name} ({node.data_id})"
        return f"{name} · {self.type_name(node.entity_type)}"

    def translate(self):
        self.intro.setText(self.text("intro"))
        for button,key in ((self.back_button,"back"),(self.detail_button,"detail"),(self.relation_button,"relations"),(self.open_button,"open")):
            button.setText(self.text(key))
            button.setAccessibleName(self.text(key))
        self.query.setPlaceholderText(self.text("search_placeholder"))
        self.query.setAccessibleName(self.text("search_placeholder"))
        self.group_box.setAccessibleName(self.text("group"))
        for i in range(self.group_box.count()):
            value=self.group_box.itemData(i)
            self.group_box.setItemText(i,self.text("group.all" if value is None else "group."+value.casefold()))
        self.state_note.setText(self.text("state.note"))
        for name,box in self.state_inputs.items():
            self.state_labels[name].setText(self.text("state."+name))
            box.setAccessibleName(self.text("state."+name))
            if isinstance(box,QSpinBox):
                box.setSpecialValueText(self.text("state.unknown"))
            else:
                for i in range(box.count()):
                    value=box.itemData(i)
                    box.setItemText(i,self.text("state.unknown" if value is None else "state.value."+value))
        self.tree.setHeaderLabels([self.text("column."+c) for c in ("item","value","evidence")])
        self._render_mode()
        self._render_right()

    def _say(self,key):
        self.message=key
        self.status.setText(self.text(key) if key else "")

    # -- routing --------------------------------------------------------
    def show_route(self,route):
        self.setVisible(route==ROUTE)
        if route==ROUTE and self.overview is None and self.task_id is None and self.queued is None:
            self._load_list()

    def open_params(self,route,params):
        """?system= shows one system; ?type=&id=[&source=] one effect or buff."""
        params=dict(params)
        if route!=ROUTE or set(params)-{"system","type","id","source"}:
            return False
        if params.get("system"):
            self.show_target(("system",params["system"]))
            return True
        if params.get("type") and params.get("id"):
            self.show_target(("record",params["type"],params["id"],params.get("source")))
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

    def _query(self,scope,**filters):
        settings=self.shell.applied_settings
        return Query(scope,settings.game_language if settings is not None else self.shell.language,filters=filters)

    def _load_list(self):
        self._submit(self._query(SCOPE_RULES if self.mode=="rules" else SCOPE_OVERVIEW))

    def show_target(self,target,*,remember=True):
        if remember and self.current is not None and self.current!=target:
            self.past.append(self.current)
        self.current=target
        if target[0]=="rule":
            self.shown=target[1]                # already loaded
            self._render_right()
        elif target[0]=="system":
            self._submit(self._query(SCOPE_SYSTEM,system=target[1]))
        else:
            self.refresh_record()

    def state(self):
        """Only what the user filled in; the rest stays unknown."""
        out={}
        for name,box in self.state_inputs.items():
            if isinstance(box,QSpinBox):
                if box.value()>box.minimum():
                    out[name]=box.value()
            elif box.currentData() is not None:
                out[name]=box.currentData()
        return out

    def refresh_record(self):
        if self.current is None or self.current[0]!="record":
            return
        _,entity_type,data_id,source=self.current
        filters={"type":entity_type,"id":data_id,"state":self.state()}
        if source:
            filters["source"]=source
        self._submit(self._query(SCOPE_RECORD,**filters))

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
            if isinstance(result.data,SystemOverview):
                self.overview=result.data
            elif isinstance(result.data,RuleList):
                self.rules=result.data
            elif isinstance(result.data,(SystemDetail,SystemRecord)):
                self.shown=result.data
                self._render_right()
            self._render_list()
        if self.queued is not None:
            QTimer.singleShot(0,self._send_queued)

    def _send_queued(self):
        query,self.queued=self.queued,None
        if query is not None:
            self._submit(query)

    # -- left side ------------------------------------------------------
    def set_mode(self,mode):
        self.mode=mode
        self._render_mode()
        if (self.rules if mode=="rules" else self.overview) is None:
            self._load_list()

    def _render_mode(self):
        for mode,button in self.mode_buttons.items():
            button.setText(self.text("mode."+mode))
            present_toggle(button,self.mode==mode,self.text("mode."+mode))
        self.group_box.setVisible(self.mode=="systems")
        self._render_list()

    def _add_item(self,text,target,tip=""):
        item=QListWidgetItem(text)
        item.setData(NODE,target)
        item.setToolTip(tip or text)
        self.list.addItem(item)

    def _match(self,*values):
        text=self.query.text().strip().casefold()
        return not text or any(text in v.casefold() for v in values)

    def _render_list(self):
        self.list.clear()
        lines=[self.text(self.message)] if self.message else []
        data=self.overview
        if self.mode=="rules":
            for rule in self.rules.rules if self.rules is not None else ():
                name=self.text("rule."+rule.rule_id.casefold())
                if self._match(name,rule.rule_id,rule.formula):
                    self._add_item(f"{name}\n{self.text('check.game')}: {self.text('check.'+rule.game.value.casefold())}",("rule",rule))
            lines.append(self.text("rules.note"))
        elif data is not None and self.mode=="systems":
            group=self.group_box.currentData()
            for s in sorted(data.systems,key=lambda s:not (s.effects or s.buffs or s.through_buffs)):     # unused ones last
                name=self.system_name(s.system_id)
                if (group is None or group in {g.value for g in s.groups}) and self._match(name,s.system_id,*(k for k,_ in s.keys)):
                    groups=" · ".join(self.text("group."+g.value.casefold()) for g in s.groups)
                    self._add_item(f"{name}\n{groups} · {self.text('counts',effects=s.effects,buffs=s.buffs)}",("system",s.system_id),
                        ", ".join(k for k,_ in s.keys))
            lines.append(self.text("overview",count=data.definitions,unclassified=data.unclassified_total,none=data.no_action)
                if data.definitions else self.text("empty"))
            lines.extend(self._limits(data))
        elif data is not None:
            for u in data.unclassified:
                if self._match(u.key):
                    self._add_item(f"{u.key} · {u.count}\n{self.text('channel.'+u.channel)} · {self.text('in_base' if u.in_base else 'mod_only')}",
                        ("record",u.example.entity_type,u.example.data_id,str(u.example.ref.source_id)),self._title(u.example))
            lines.append(self.text("unclassified.note",count=len(data.unclassified),total=data.unclassified_total))
        self.status.setText("\n".join(lines))

    def _limits(self,data):
        lines=[]
        if data.base_missing:
            lines.append(self.text("limit.base"))
        if data.incomplete_sources:
            lines.append(self.text("limit.sources",sources=", ".join(data.incomplete_sources)))
        return lines

    def _picked(self,item):
        target=item.data(NODE)
        if target is not None:
            self.show_target(target)

    # -- right side -----------------------------------------------------
    def _section(self,key,count=None):
        item=QTreeWidgetItem(self.tree,[self.text("section."+key)+("" if count is None else f" ({count})")])
        item.setFirstColumnSpanned(True)
        return item

    def _row(self,parent,*texts,target=None,node=None):
        item=QTreeWidgetItem(parent,list(texts))
        item.setData(0,NODE,(target,node))
        for column,value in enumerate(texts):
            item.setToolTip(column,value)
        return item

    def _record_target(self,node):
        return ("record",node.entity_type,node.data_id,str(node.ref.source_id)) if node.entity_type in ("effect","buff") and node.ref else None

    def _systems(self,systems):
        return ", ".join(map(self.system_name,systems))

    def _render_right(self):
        self.tree.clear()
        data=self.shown
        self.state_area.setVisible(isinstance(data,SystemRecord))
        if data is None:
            self.heading.setText(self.text("hint"))
            self.summary.clear()
        elif isinstance(data,SystemDetail):
            self._render_system(data)
        elif isinstance(data,SystemRecord):
            self._render_record(data)
        else:
            self._render_rule(data)
        self.tree.expandAll()
        header=self.tree.header()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for column,width in enumerate((330,300)):
            header.resizeSection(column,width)
        self._update_actions()

    def _render_system(self,data):
        s=data.summary
        self.heading.setText(f"{self.system_name(s.system_id)}\n"+" · ".join(self.text("group."+g.value.casefold()) for g in s.groups))
        lines=[self.text("system.summary",effects=s.effects,buffs=s.buffs,through=s.through_buffs)]
        if data.member_total>len(data.members):
            lines.append(self.text("shown",count=len(data.members),total=data.member_total))
        self.summary.setText("\n".join(lines+self._limits(data)))
        if data.interactions:
            parent=self._section("interactions")
            for i in data.interactions:
                side="" if i.kind is InteractionKind.TOGETHER else ".out" if i.outgoing else ".in"
                self._row(parent,self.system_name(i.system_id),self.text(f"interaction.{i.kind.value.casefold()}{side}",count=i.count),
                    f"{self._title(i.example)} · {i.evidence_file} · {i.evidence_span}",target=("system",i.system_id),node=i.example)
        if data.scope:
            parent=self._section("scope")
            for r in data.scope:
                value=self.type_name(r.value) if r.kind=="used_by" else r.value or self.text("not_stated")
                self._row(parent,f"{self.text('scope.'+r.kind.casefold())}: {value}",self.text("times",count=r.count))
        if data.rules:
            parent=self._section("rules")
            for rule in data.rules:
                self._row(parent,self.text("rule."+rule.rule_id.casefold()),rule.formula,self._checks(rule),target=("rule",rule))
        parent=self._section("members",data.member_total)
        for m in data.members:
            how=self.text("through",buffs=", ".join(m.through)) if m.through else ", ".join(m.keys)
            self._row(parent,self._title(m.node),f"{how} · {self.text('users',count=m.users)}",
                f"{self._source(m.node.source_label)} · {m.evidence_file} · {m.evidence_span}",target=self._record_target(m.node),node=m.node)

    def _checks(self,data):
        return " · ".join(f"{self.text('check.'+k)}: {self.text('check.'+getattr(data,k).value.casefold())}" for k in ("static","virtual","game"))

    def _render_record(self,data):
        self.heading.setText(f"{self._title(data.node)}\n{self._source(data.node.source_label)} · {data.evidence_file} · {data.evidence_span}")
        self.summary.setText("\n".join([self.text("verdict",verdict=self.text("verdict."+data.verdict.value.casefold())),
            self.text("record.systems",systems=self._systems(data.systems) or self.text("unclassified")),self._checks(data),*self._limits(data)]))
        parent=self._section("conditions",len(data.conditions))
        for c in data.conditions:
            written=c.written or self.text("not_stated")
            self._row(parent,written+(f" ({self.text('inverted')})" if c.inverted else ""),
                self.text("verdict."+c.verdict.value.casefold()),self.text("reason."+c.reason.value.casefold()))
        role=None
        for p in data.parts:
            if p.role is not role:
                role,parent=p.role,self._section("role."+p.role.value.casefold())
            note=self._systems(p.systems)
            if p.status is not None:
                note=" · ".join(x for x in (self.shell.ui("alpha.analysis.status."+p.status.value.casefold()),note) if x)
            self._row(parent,p.key,p.value,note,target=self._record_target(p.target) if p.target else None,node=p.target)
        if data.users:
            parent=self._section("users",data.user_total)
            for node in data.users:
                self._row(parent,self._title(node),self._source(node.source_label),"",target=self._record_target(node),node=node)

    def _render_rule(self,rule):
        key="rule."+rule.rule_id.casefold()
        self.heading.setText(f"{self.text(key)}\n{rule.rule_id}")
        self.summary.setText(self.text("rules.note"))
        parent=self._section("rule")
        self._row(parent,self.text("rule.formula"),rule.formula,"")
        for name in ("static","virtual","game"):
            self._row(parent,self.text("check."+name),self.text("check."+getattr(rule,name).value.casefold()),"")
        if rule.has_open:
            self._row(parent,self.text("rule.open"),self.text(key+".open"),"")
        for system in rule.systems:
            self._row(parent,self.text("rule.system"),self.system_name(system),"",target=("system",system))

    # -- actions --------------------------------------------------------
    def _selected(self):
        items=self.tree.selectedItems()
        return (items[0].data(0,NODE) if items else None) or (None,None)

    def _node(self):
        return self._selected()[1] or (self.shown.node if isinstance(self.shown,SystemRecord) else None)

    def _update_actions(self):
        node=self._node()
        self.back_button.setEnabled(bool(self.past))
        self.detail_button.setEnabled(self._selected()[0] is not None)
        self.relation_button.setEnabled(node is not None and node.explore_address is not None)
        self.open_button.setEnabled(node is not None and node.address is not None)

    def open_detail(self):
        target=self._selected()[0]
        if target is not None:
            self.show_target(target)

    def go_back(self):
        if self.past:
            self.show_target(self.past.pop(),remember=False)

    def open_relations(self):
        node=self._node()
        if node is not None and node.explore_address is not None:
            self.shell.open_address(node.explore_address)

    def open_selected(self):
        node=self._node()
        if node is not None and node.address is not None:
            self.shell.open_address(node.address)
