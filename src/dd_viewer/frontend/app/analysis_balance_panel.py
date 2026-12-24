"""Balance analysis screen (Analysis & Research > analysis.balance).

Left: what to measure and under which conditions. Right: one row per skill, growth step or
trinket, one column per metric, and the grounds of the selected row. Read only; a saved profile
goes to the app's own data folder and never replaces an earlier one.
"""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QListWidget,QListWidgetItem,QSplitter,QComboBox,QSpinBox,
    QTreeWidget,QTreeWidgetItem,QHeaderView,QLineEdit,QCheckBox)
from dd_viewer.frontend.components.wrap_row import WrapRow
from dd_viewer.frontend.components.primitives import ActionButton,label as plain_label
from dd_viewer.modules import app_context,load
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_balance import (METRIC_REVISION,NOT_MEASURED,ROUTE,SCOPES,SCOPE_SKILLS,SCOPE_TRINKETS,Area,BalanceReport,
    CellState,Unit,difference)
from dd_viewer.shared.models.analysis_combat import DUMMY,SCOPE_ROSTER,CombatRoster

PREFIX="alpha.analysis_balance."
STORAGE="dd_viewer.backend.settings.balance_profile_storage:BalanceProfileStorage"
UNKNOWN=-1                                      # lowest torch step: not given
KEY=Qt.ItemDataRole.UserRole


class _Row(QTreeWidgetItem):
    """Sorts by the number of the clicked metric; rows without a number come last in either direction."""
    def __lt__(self,other):
        column=self.treeWidget().sortColumn()
        a,b=self.data(column,KEY),other.data(column,KEY)
        if column==0 or (a is None and b is None):
            return self.text(0).casefold()<other.text(0).casefold()
        if a is None or b is None:
            ascending=self.treeWidget().header().sortIndicatorOrder()==Qt.SortOrder.AscendingOrder
            return (b is None)==ascending
        return a<b


class AnalysisBalancePanel(QWidget):
    routes=(ROUTE,)

    def __init__(self,shell,bridge):
        super().__init__()
        self.setObjectName("analysisBalancePanel")
        self.shell,self.bridge=shell,bridge
        self.task_id=self.queued=self.roster=self.report=self.pending=self.asked=None
        self.sent=None                          # filters of the shown report
        self.checked_against=None               # saved profile the shown report is compared with
        self.filling=False
        self.message=None
        self.storage=load(STORAGE)(app_context().app_root)
        self.profiles=()
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label()
        root.addWidget(self.intro)
        self.status=plain_label()
        self.status.setObjectName("balanceStatus")
        root.addWidget(self.status)
        split=QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(self._build_left())
        split.addWidget(self._build_right())
        split.setStretchFactor(1,3)
        split.setMinimumHeight(600)
        root.addWidget(split,1)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self._load_profiles()
        self.translate()

    # -- layout ------------------------------------------------------------
    def _button(self,name,slot,layout,role=None):
        button=ActionButton(role=role) if role else ActionButton()
        button.setObjectName("balance"+name)
        button.clicked.connect(lambda *_:slot())
        layout.addWidget(button)
        return button

    def _named(self,name,widget,grid,row,column=0,span=1):
        widget.setObjectName("balance_"+name)
        text=self.field_labels[name]=(plain_label(wrap=False),widget)
        grid.addWidget(text[0],row,column)
        grid.addWidget(widget,row,column+1,1,span)
        return widget

    def _check_list(self,name,layout,height):
        """A searchable list with check boxes; nothing is checked at first and nothing means nothing."""
        search=QLineEdit()
        search.setObjectName("balance"+name+"Search")
        search.setClearButtonEnabled(True)
        box=QListWidget()
        box.setObjectName("balance"+name)
        box.setMinimumHeight(height)
        search.textChanged.connect(lambda text,b=box:[b.item(i).setHidden(text.casefold() not in b.item(i).text().casefold()) for i in range(b.count())])
        box.itemChanged.connect(lambda _:self._edited())
        layout.addWidget(search)
        layout.addWidget(box,1)
        row=QHBoxLayout()
        buttons=(self._button(name+"All",lambda:self._check_shown(box,True),row),self._button(name+"None",lambda:self._check_shown(box,False),row))
        row.addStretch(1)
        layout.addLayout(row)
        return search,box,buttons

    def _build_left(self):
        left=QWidget()
        side=QVBoxLayout(left)
        side.setContentsMargins(0,0,0,0)
        self.field_labels={}
        grid=QGridLayout()
        self.view_box=self._named("view",QComboBox(),grid,0)
        for scope in SCOPES:
            self.view_box.addItem("",scope)
        grid.setColumnStretch(1,1)
        side.addLayout(grid)
        self.hero_part=QWidget()
        part=QVBoxLayout(self.hero_part)
        part.setContentsMargins(0,0,0,0)
        self.hero_search,self.hero_list,self.hero_buttons=self._check_list("Heroes",part,130)
        side.addWidget(self.hero_part,1)
        self.trinket_part=QWidget()
        part=QVBoxLayout(self.trinket_part)
        part.setContentsMargins(0,0,0,0)
        grid=QGridLayout()
        self.hero_box=self._named("hero",QComboBox(),grid,0)
        self.skill_box=self._named("skill",QComboBox(),grid,1)
        grid.setColumnStretch(1,1)
        part.addLayout(grid)
        self.trinket_search,self.trinket_list,self.trinket_buttons=self._check_list("Trinkets",part,100)
        side.addWidget(self.trinket_part,1)
        grid=QGridLayout()
        self.target_box=self._named("target",QComboBox(),grid,0)
        grid.setColumnStretch(1,1)
        side.addLayout(grid)
        self.case_titles,self.cases={},{}
        for name in ("before","after"):
            title=self.case_titles[name]=QCheckBox() if name=="after" else plain_label()
            title.setObjectName("balance_"+name)
            side.addWidget(title)
            holder=QWidget()
            grid=QGridLayout(holder)
            grid.setContentsMargins(12,0,0,0)
            torch,step,place,first,source=QSpinBox(),QSpinBox(),QComboBox(),QComboBox(),QComboBox()
            torch.setRange(UNKNOWN,100)
            torch.setValue(UNKNOWN)
            step.setRange(0,0)
            for box,values in ((place,(None,"corridor","room")),(first,(None,"yes","no"))):
                for value in values:
                    box.addItem("",value)
            for i,(key,widget) in enumerate((("torch",torch),("step",step),("place",place),("first_round",first))):
                self._named(f"{name}.{key}",widget,grid,i//2,i%2*2)
            self._named(name+".source",source,grid,2,0,3)
            for widget in (torch,step):
                widget.setKeyboardTracking(False)
                widget.valueChanged.connect(lambda _:self._edited())
            for widget in (place,first,source):
                widget.currentIndexChanged.connect(lambda _:self._edited())
            self.cases[name]=dict(holder=holder,torch=torch,step=step,place=place,first_round=first,source=source)
            side.addWidget(holder)
        self.case_titles["after"].toggled.connect(lambda _:self._edited())
        row=QHBoxLayout()
        self.run_button=self._button("Run",self.run,row,"primary")
        row.addStretch(1)
        side.addLayout(row)
        self.view_box.currentIndexChanged.connect(lambda _:self._edited())
        self.target_box.currentIndexChanged.connect(lambda _:self._edited())
        self.hero_box.currentIndexChanged.connect(lambda _:self._fill_skills())
        self.skill_box.currentIndexChanged.connect(lambda _:self._edited())
        return left

    def _build_right(self):
        right=QWidget()
        side=QVBoxLayout(right)
        side.setContentsMargins(0,0,0,0)
        row=WrapRow()
        self.profile_box=QComboBox()
        self.profile_box.setObjectName("balanceProfiles")
        self.name_edit=QLineEdit()
        self.name_edit.setObjectName("balanceProfileName")
        self.name_edit.setMaxLength(80)
        row.addWidget(self.profile_box,1)
        self.open_button=self._button("Open",self.open_profile,row)
        row.addWidget(self.name_edit,1)
        self.save_button=self._button("Save",self.save_profile,row)
        side.addLayout(row)
        row=QHBoxLayout()
        self.role_label=plain_label(wrap=False)
        self.role_box=QComboBox()
        self.role_box.setObjectName("balanceRole")
        for area in (None,Area.ATTACK,Area.HEAL,Area.CONTROL,Area.SUPPORT):
            self.role_box.addItem("",area)
        self.role_box.currentIndexChanged.connect(lambda _:self._render())
        row.addWidget(self.role_label)
        row.addWidget(self.role_box)
        row.addStretch(1)
        side.addLayout(row)
        self.summary=plain_label()
        self.summary.setObjectName("balanceSummary")
        side.addWidget(self.summary)
        split=QSplitter(Qt.Orientation.Vertical)
        self.table=QTreeWidget()
        self.table.setObjectName("balanceTable")
        self.table.setRootIsDecorated(False)
        self.table.currentItemChanged.connect(lambda item,_:self._detail(item))
        self.detail=QTreeWidget()
        self.detail.setObjectName("balanceDetail")
        self.detail.setColumnCount(3)
        split.addWidget(self.table)
        split.addWidget(self.detail)
        split.setStretchFactor(0,3)
        split.setStretchFactor(1,2)
        side.addWidget(split,1)
        return right

    # -- text ----------------------------------------------------------------
    def text(self,key,**values):
        value=self.shell.ui(PREFIX+key).removeprefix(PREFIX)        # an unknown key comes back as the key
        return value.format(**values) if values else value

    def _shared(self,key):
        return self.shell.ui("alpha.analysis_systems."+key)

    def metric_name(self,key):
        """Stats already have a name on the combat screen."""
        name=self.shell.ui("alpha.analysis_combat.stat."+key)
        return self.text("metric."+key) if name.startswith("alpha.") else name

    def translate(self):
        self.filling=True
        self.intro.setText(self.text("intro"))
        for name,(label,widget) in self.field_labels.items():
            label.setText(self.text("field."+name.rsplit(".",1)[-1]))
            widget.setAccessibleName(" ".join((*((self.text("case."+name.split(".")[0]),) if "." in name else ()),label.text())))
        for i,scope in enumerate(SCOPES):
            self.view_box.setItemText(i,self.text("view."+scope.rsplit(".",1)[1]))
        self.case_titles["before"].setText(self.text("case.before"))
        self.case_titles["after"].setText(self.text("case.after"))
        for (every,none),search,box,key in ((self.hero_buttons,self.hero_search,self.hero_list,"heroes"),
                (self.trinket_buttons,self.trinket_search,self.trinket_list,"trinkets")):
            every.setText(self.text("all"))
            none.setText(self.text("none"))
            search.setPlaceholderText(self.text("find."+key))
            for widget in (search,box):
                widget.setAccessibleName(self.text("find."+key))
        for case in self.cases.values():
            case["torch"].setSpecialValueText(self._shared("state.unknown"))
            for box in (case["place"],case["first_round"]):
                for i in range(box.count()):
                    box.setItemText(i,self._shared("state.unknown" if box.itemData(i) is None else "state.value."+box.itemData(i)))
        for button,key in ((self.run_button,"run"),(self.open_button,"open"),(self.save_button,"save")):
            button.setText(self.text(key))
            button.setAccessibleName(self.text(key))
        self.name_edit.setPlaceholderText(self.text("profile.name"))
        self.name_edit.setAccessibleName(self.text("profile.name"))
        self.profile_box.setAccessibleName(self.text("profile.saved"))
        self.role_label.setText(self.text("role"))
        self.role_box.setAccessibleName(self.text("role"))
        for i in range(self.role_box.count()):
            area=self.role_box.itemData(i)
            self.role_box.setItemText(i,self.text("role.all") if area is None else self.text("area."+Area(area).value.casefold()))
        self.detail.setHeaderLabels([self.text("column."+c) for c in ("item","value","reason")])
        self.filling=False
        self._fill_profiles()
        self._fill_roster()
        self._render()
        self._show_parts()
        self._say(self.message)

    def _say(self,key):
        self.message=key
        lines=[self.text(key)] if key else []
        if self.report is not None and key is None and self.sent!=self.filters():
            lines.append(self.text("dirty"))
        source=self.report or self.roster
        if source is not None:
            if self.roster is not None and not self.roster.heroes:
                lines.append(self.text("no_heroes"))
            if source.base_missing:
                lines.append(self._shared("limit.base"))
            if source.incomplete_sources:
                lines.append(self._shared("limit.sources").format(sources=", ".join(source.incomplete_sources)))
        self.status.setText("\n".join(lines))
        self.status.setVisible(bool(lines))

    # -- routing and requests --------------------------------------------------
    def show_route(self,route):
        self.setVisible(route==ROUTE)
        if route==ROUTE:
            self._need_roster()

    def _need_roster(self):
        if self.roster is None and self.task_id is None and self.queued is None:
            self._submit(Query(SCOPE_ROSTER,self._language()))

    def open_params(self,route,params):
        """?type=hero_class|trinket&id= checks that entry; the user starts the analysis."""
        params=dict(params)
        if route!=ROUTE or set(params)-{"type","id","source"} or params.get("type") not in ("hero_class","trinket") or not params.get("id"):
            return False
        self.pending=(params["type"],params["id"])
        if self.roster is not None:
            self._apply_pending()
        else:
            self._need_roster()
        return True

    def _apply_pending(self):
        (kind,data_id),self.pending=self.pending,None
        box=self.hero_list if kind=="hero_class" else self.trinket_list
        item=next((box.item(i) for i in range(box.count()) if box.item(i).data(KEY)==data_id),None)
        if item is None:
            self._say("error.missing")
            return
        if kind=="trinket" or self.view_box.currentData()==SCOPE_TRINKETS:
            self.view_box.setCurrentIndex(self.view_box.findData(SCOPE_TRINKETS if kind=="trinket" else SCOPE_SKILLS))
        item.setCheckState(Qt.CheckState.Checked)
        box.scrollToItem(item)

    def _language(self):
        settings=self.shell.applied_settings
        return settings.game_language if settings is not None else self.shell.language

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
            self.report=None
            self._render()
            self._say(key.removeprefix(PREFIX) if key.startswith(PREFIX) else "rejected")
        elif isinstance(result.data,CombatRoster):
            self.roster=result.data
            self._fill_roster()
            self._say(None)
            if self.pending is not None:
                self._apply_pending()
        elif isinstance(result.data,BalanceReport):
            self.report,self.sent=result.data,self.asked
            self._render()
            self._say(None)
        if self.queued is not None:
            QTimer.singleShot(0,self._send_queued)

    def _send_queued(self):
        query,self.queued=self.queued,None
        if query is not None:
            self._submit(query)

    # -- input -------------------------------------------------------------
    @staticmethod
    def _checked(box):
        return tuple(box.item(i).data(KEY) for i in range(box.count()) if box.item(i).checkState()==Qt.CheckState.Checked)

    def _check_shown(self,box,on):
        """Checks what the search shows, so a name filter can pick a group."""
        self.filling=True
        for i in range(box.count()):
            if not box.item(i).isHidden():
                box.item(i).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
        self.filling=False
        self._edited()

    def _case(self,name):
        case,out=self.cases[name],{}
        if case["torch"].value()>UNKNOWN:
            out["torch"]=case["torch"].value()
        for key in ("place","first_round","source"):
            if case[key].currentData() is not None:
                out[key]=case[key].currentData()
        if case["step"].value():
            out.update(weapon=case["step"].value(),armour=case["step"].value(),skill_level=case["step"].value())
        return out

    def filters(self):
        scope=self.view_box.currentData()
        out={"scope":scope,"before":self._case("before")}
        if scope==SCOPE_TRINKETS:
            out.update(hero=self.hero_box.currentData(),skill=self.skill_box.currentData(),trinkets=self._checked(self.trinket_list))
        else:
            out["heroes"]=self._checked(self.hero_list)
            if self.case_titles["after"].isChecked():
                out["after"]=self._case("after")
        if self.target_box.currentData() is not None:
            out["target"]=dict(zip(("type","id","source"),self.target_box.currentData()))
        return out

    def run(self):
        self.checked_against=None
        self._request()

    def _request(self):
        self.asked=self.filters()
        if not self.asked.get("heroes" if "heroes" in self.asked else "trinkets"):
            self._say("error.empty")
            return
        self._submit(Query(self.asked["scope"],self._language(),filters={k:v for k,v in self.asked.items() if k!="scope"}))

    def _edited(self):
        if not self.filling:
            self._show_parts()
            self._say(None)

    def _show_parts(self):
        trinkets=self.view_box.currentData()==SCOPE_TRINKETS
        self.hero_part.setVisible(not trinkets)
        self.trinket_part.setVisible(trinkets)
        self.case_titles["after"].setVisible(not trinkets)
        self.cases["after"]["holder"].setVisible(not trinkets and self.case_titles["after"].isChecked())

    def _fill_roster(self):
        if self.roster is None:
            return
        self.filling=True
        name=lambda node:node.name if node.name==node.data_id else f"{node.name} ({node.data_id})"
        for box,nodes in ((self.hero_list,[o.node for o in self.roster.heroes]),
                (self.trinket_list,[n for n in self.roster.modifiers if n.entity_type=="trinket"])):
            held=set(self._checked(box))
            box.clear()
            for data_id,text in self._by_id(nodes):
                item=QListWidgetItem(text)
                item.setData(KEY,data_id)
                item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked if data_id in held else Qt.CheckState.Unchecked)
                box.addItem(item)
        for search in (self.hero_search,self.trinket_search):
            search.textChanged.emit(search.text())
        held=self.hero_box.currentData()
        self.hero_box.clear()
        for data_id,text in self._by_id([o.node for o in self.roster.heroes]):
            self.hero_box.addItem(text,data_id)
        self.hero_box.setCurrentIndex(max(0,self.hero_box.findData(held)) if self.hero_box.count() else -1)
        held=self.target_box.currentData()
        self.target_box.clear()
        self.target_box.addItem(self.shell.ui("alpha.analysis_combat.dummy"),None)
        for option in self.roster.monsters:
            node=option.node
            self.target_box.addItem(name(node)+(" · "+node.source_label if node.also_in else ""),("monster",node.data_id,str(node.ref.source_id)))
        self._pick(self.target_box,held)
        nodes=[o.node for o in (*self.roster.heroes,*self.roster.monsters)]+list(self.roster.modifiers)
        sources=dict(sorted({str(n.ref.source_id):n.source_label for n in nodes}.items(),key=lambda x:x[1]))
        for case in self.cases.values():
            held=case["source"].currentData()
            case["source"].clear()
            case["source"].addItem(self.text("source.default"),None)
            for source,label in sources.items():
                case["source"].addItem(label,source)
            self._pick(case["source"],held)
            case["step"].setRange(0,max((max(o.weapons,o.armours) for o in self.roster.heroes),default=1)-1 if self.roster.heroes else 0)
        self.filling=False
        self._fill_skills()

    @staticmethod
    def _by_id(nodes):
        """One line per id with every name it has; which source counts is chosen with the conditions."""
        names={}
        for node in nodes:
            names.setdefault(node.data_id,{})[node.name]=None
        return [(data_id," / ".join(found)+("" if data_id in found else f" ({data_id})")) for data_id,found in names.items()]

    @staticmethod
    def _pick(box,value):
        """Choose by value; tuples do not survive Qt's own lookup."""
        value=tuple(value) if isinstance(value,(tuple,list)) else value
        index=next((i for i in range(box.count()) if (tuple(d) if isinstance(d:=box.itemData(i),(tuple,list)) else d)==value),None)
        box.setCurrentIndex(index or 0)
        return index is not None

    def _fill_skills(self):
        if self.filling or self.roster is None:
            return
        self.filling=True
        held=self.skill_box.currentData()
        self.skill_box.clear()
        for option in self.roster.heroes:
            if option.node.data_id==self.hero_box.currentData():
                for skill in option.skills:
                    if self.skill_box.findData(skill.skill_id)<0:
                        self.skill_box.addItem(skill.skill_id,skill.skill_id)
        self.skill_box.setCurrentIndex(max(0,self.skill_box.findData(held)) if self.skill_box.count() else -1)
        self.filling=False
        self._edited()

    # -- profiles (BA-020) -------------------------------------------------------
    def _load_profiles(self):
        try:
            self.profiles=self.storage.list()
        except OSError:
            self.profiles=()

    def _fill_profiles(self):
        held=self.profile_box.currentData()
        self.profile_box.clear()
        self.profile_box.addItem(self.text("profile.saved"),None)
        for p in self.profiles:
            self.profile_box.addItem(self.text("profile.line",name=p["name"],revision=p["revision"],date=p["saved_at"][:16].replace("T"," ")),
                (p["profile_id"],p["revision"]))
        self._pick(self.profile_box,held)

    def _profile(self):
        held=self.profile_box.currentData()
        return next((p for p in self.profiles if held is not None and (p["profile_id"],p["revision"])==tuple(held)),None)

    @staticmethod
    def _numbers(report):
        def cells(side):
            return None if side is None else [c.state.value if c.value is None else [c.value.low,c.value.high,c.value.point] for c in side]
        return {r.key:[cells(r.before),cells(r.after)] for r in report.rows}

    def save_profile(self):
        """Same name = a new revision of that profile; the earlier one stays."""
        name=" ".join(self.name_edit.text().split())
        if self.report is None or self.sent is None:
            self._say("profile.nothing")
            return
        if not name:
            self._say("profile.need_name")
            return
        same=next((p["profile_id"] for p in self.profiles if p["name"]==name),None)
        try:
            saved=self.storage.save(name=name,scope=self.report.scope,filters={k:v for k,v in self.sent.items() if k!="scope"},
                metric_revision=self.report.metric_revision,metrics=[m.key for m in self.report.metrics],rules=self.report.rules,
                rows=self._numbers(self.report),profile_id=same)
        except (OSError,ValueError):
            self._say("profile.failed")
            return
        self._load_profiles()
        self._fill_profiles()
        self._pick(self.profile_box,(saved["profile_id"],saved["revision"]))
        self._say("profile.done" if self.storage.persistent else "profile.memory")

    def open_profile(self):
        """Put the saved conditions back and calculate again with the data that is loaded now."""
        profile=self._profile()
        if profile is None or self.roster is None:
            self._say("profile.pick")
            return
        if not self._restore(profile):
            self._say("profile.changed_data")
            return
        self.name_edit.setText(profile["name"])
        self.checked_against=profile
        self._request()

    def _restore(self,profile):
        filters,ok=profile["filters"],True
        self.filling=True
        self.view_box.setCurrentIndex(max(0,self.view_box.findData(profile["scope"])))
        for box,key in ((self.hero_list,"heroes"),(self.trinket_list,"trinkets")):
            wanted=set(filters.get(key) or ())
            for i in range(box.count()):
                box.item(i).setCheckState(Qt.CheckState.Checked if box.item(i).data(KEY) in wanted else Qt.CheckState.Unchecked)
            ok=ok and wanted==set(self._checked(box))
        self.case_titles["after"].setChecked(filters.get("after") is not None)
        for name,case in self.cases.items():
            held=filters.get(name) or {}
            case["torch"].setValue(held.get("torch",UNKNOWN))
            case["step"].setValue(held.get("weapon",0))
            ok=all([self._pick(case[k],held.get(k)) for k in ("place","first_round","source")]) and case["step"].value()==held.get("weapon",0) and ok
        target=filters.get("target")
        ok=self._pick(self.target_box,None if target is None else (target["type"],target["id"],target["source"])) and ok
        if profile["scope"]==SCOPE_TRINKETS:
            ok=self._pick(self.hero_box,filters.get("hero")) and ok
            self.filling=False
            self._fill_skills()
            self.filling=True
            ok=self._pick(self.skill_box,filters.get("skill")) and ok
        self.filling=False
        self._show_parts()
        return ok

    def _against_saved(self):
        """One sentence: does today's result still match the saved one?"""
        saved=self.checked_against
        if saved["metric_revision"]!=METRIC_REVISION or saved["metrics"]!=[m.key for m in self.report.metrics]:
            return self.text("saved.metrics",date=saved["saved_at"][:10])
        def same(a,b):
            if isinstance(a,list) and isinstance(b,list):
                return len(a)==len(b) and all(map(same,a,b))
            return abs(a-b)<1e-9 if type(a) in (int,float) and type(b) in (int,float) else a==b
        now,old=self._numbers(self.report),saved["rows"]
        changed=sum(1 for k in now.keys()|old.keys() if k not in now or k not in old or not same(now[k],old[k]))
        if changed:
            return self.text("saved.changed",date=saved["saved_at"][:10],count=changed)
        return self.text("saved.same" if set(saved["rules"])==set(self.report.rules) else "saved.rules",date=saved["saved_at"][:10])

    # -- result --------------------------------------------------------------
    def _number(self,value,unit,signed=False):
        sign="+" if signed else ""
        if unit is Unit.CHANCE:
            return f"{value*100:{sign}.3g}%"
        return f"{value:{sign},.0f}" if unit is Unit.GOLD else f"{value:{sign}.3g}"

    def _cell(self,cell,unit):
        if cell.state is CellState.NONE:
            return "-"
        if cell.value is None:
            return self.text("cannot")
        low,high,point=(self._number(v,unit) for v in (cell.value.low,cell.value.high,cell.value.point))
        return low if low==high else f"{point} ({low}~{high})"

    def _change(self,before,after,unit):
        change=difference(before,after)
        if change is None:
            return ""
        if change.point==0 and change.certain:
            return "="
        return self._number(change.point,unit,True)+("" if change.certain else "?")

    def _title(self,row):
        if row.combination:
            return self.text("row.set",name=row.label)
        if not row.label:
            return row.node.name
        if self.report.scope==SCOPE_TRINKETS:
            return self.text("row.set_only",name=row.label)
        return self.text("row.step",name=row.node.name,step=row.label) if self.report.scope.endswith(".stats") else f"{row.node.name} · {row.label}"

    def _shown_metrics(self,rows):
        """Columns with at least one number or an open question; the rest would be empty."""
        return [i for i in range(len(self.report.metrics)) if any(c.state is not CellState.NONE for r in rows for c in ((r.before[i],r.after[i]) if r.after else (r.before[i],)))]

    def _render(self):
        self.table.setSortingEnabled(False)
        self.table.clear()
        self.detail.clear()
        report=self.report
        skills=report is not None and report.scope==SCOPE_SKILLS
        self.role_label.setVisible(skills)
        self.role_box.setVisible(skills)
        self.save_button.setEnabled(report is not None)
        if report is None:
            self.table.setHeaderLabels([self.text("column.item")])
            self.table.setColumnCount(1)
            self.summary.setText(self.text("hint"))
            return
        role=self.role_box.currentData() if skills else None
        rows=[r for r in report.rows if role is None or Area(role) in r.roles]
        columns=self._shown_metrics(rows)
        first=2 if any(r.notes for r in rows) else 1        # a row whose effects were not applied must not look like "no change"
        self.table.setColumnCount(first+len(columns))
        self.table.setHeaderLabels([self.text("column.item"),*((self.text("column.notes"),) if first==2 else ()),*(self.metric_name(report.metrics[i].key) for i in columns)])
        if first==2:
            self.table.headerItem().setToolTip(1,self.text("section.notes"))
        for column,i in enumerate(columns,first):
            m=report.metrics[i]
            self.table.headerItem().setToolTip(column,"\n".join((self.metric_name(m.key),self.text("area."+m.area.value.casefold()),self.text("unit."+m.unit.value.casefold()),
                *((self.text("about."+m.key),) if self.text("about."+m.key)!="about."+m.key else ()))))
        for row in rows:
            item=_Row(self.table,[self._title(row)])
            item.setData(0,KEY,row.key)
            item.setToolTip(0,self._title(row))
            if first==2 and row.notes:
                item.setText(1,str(len(row.notes)))
                item.setTextAlignment(1,Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
                item.setData(1,KEY,len(row.notes))
                item.setToolTip(1,"\n".join(n.text for n in row.notes))
            for column,i in enumerate(columns,first):
                unit,before=report.metrics[i].unit,row.before[i]
                if row.after is None:
                    text,value=self._cell(before,unit),before.value.point if before.value else None
                else:
                    change=difference(before,row.after[i])
                    text,value=self._change(before,row.after[i],unit),change.point if change else None
                    if change is None:          # no difference can be given: show both sides as they are
                        a,b=self._cell(before,unit),self._cell(row.after[i],unit)
                        text=a if a==b else b if before.state is CellState.NONE else f"{a} → {b}"
                item.setText(column,text)
                item.setTextAlignment(column,Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
                item.setData(column,KEY,value)
                item.setToolTip(column,self._cell(before,unit) if row.after is None else f"{self._cell(before,unit)} → {self._cell(row.after[i],unit)}")
        target=self.shell.ui("alpha.analysis_combat.dummy") if report.target==DUMMY else report.target
        lines=[self.text("summary",rows=len(rows),target=target),
            " · ".join(f"{self._shared('check.'+k)}: {self._shared('check.'+getattr(report,k).value.casefold())}" for k in ("static","virtual","game"))]
        if rows and rows[0].after is not None:
            lines.insert(1,self.text("legend.trinkets" if report.scope==SCOPE_TRINKETS else "legend"))
            if len(report.factors)>1:
                lines.append(self.text("factors",names=", ".join(self.text("factor."+f) for f in report.factors)))
            elif not report.factors and report.scope!=SCOPE_TRINKETS:
                lines.append(self.text("factors.none"))
        if report.excluded:
            lines.append(self.text("excluded",count=len(report.excluded),names=", ".join(f"{e.subject} ({self.text('reason.'+e.reason)})" for e in report.excluded[:5])
                +(" …" if len(report.excluded)>5 else "")))
        if self.checked_against is not None:
            lines.append(self._against_saved())
        self.summary.setText("\n".join(lines))
        header=self.table.header()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setSortIndicator(-1,Qt.SortOrder.DescendingOrder)        # keep the given order until a column is clicked
        self.table.setSortingEnabled(True)
        header.resizeSection(0,230)
        for column in range(1,first+len(columns)):
            self.table.resizeColumnToContents(column)
            header.resizeSection(column,min(170,max(70,header.sectionSize(column))))
        if self.table.topLevelItemCount():
            self.table.setCurrentItem(self.table.topLevelItem(0))

    def _line(self,parent,*texts):
        item=QTreeWidgetItem(parent,list(texts))
        for column,value in enumerate(texts):
            item.setToolTip(column,value)
        return item

    def _section(self,title):
        item=QTreeWidgetItem(self.detail,[title])
        item.setFirstColumnSpanned(True)
        return item

    def _detail(self,item):
        self.detail.clear()
        row=next((r for r in self.report.rows if r.key==item.data(0,KEY)),None) if item is not None and self.report is not None else None
        if row is None:
            return
        parent=self._section(self._title(row))
        for place,side in ((row.before_source,"before"),(row.after_source,"after")):
            if place or (side=="after" and row.after is not None and self.report.scope!=SCOPE_TRINKETS):
                self._line(parent,self.text("source.trinket" if self.report.scope==SCOPE_TRINKETS else "source."+side),place or self.text("reason.missing"),"")
        for i,m in enumerate(self.report.metrics):
            cells=(row.before[i],) if row.after is None else (row.before[i],row.after[i])
            if all(c.state is CellState.NONE for c in cells):
                continue
            about=self.text("about."+m.key)
            values=" → ".join(self._cell(c,m.unit) for c in cells)
            change=self._change(*cells,m.unit) if len(cells)==2 else ""
            self._line(parent,self.metric_name(m.key),values+(f"  [{change}]" if change else ""),
                f"{self.text('area.'+m.area.value.casefold())} · {self.text('unit.'+m.unit.value.casefold())}"+("" if about.startswith("about.") else " · "+about))
        if row.combination:
            self._line(parent,self.text("combination"),self.text("combination.value"),"")
        if row.after is not None:
            ups=downs=0
            for i,m in enumerate(self.report.metrics):
                change=difference(row.before[i],row.after[i])
                if change is not None and change.certain and m.area is not Area.COST:
                    ups,downs=ups+(change.point>0),downs+(change.point<0)
            if ups and downs:
                self._line(parent,self.text("mixed"),self.text("mixed.value",up=ups,down=downs),"")
        if row.notes:
            parent=self._section(self.text("section.notes"))
            for note in row.notes:
                why=f"{note.check.written} · {self._shared('reason.'+note.check.reason.value.casefold())}" if note.check else ""
                self._line(parent,note.text,self.shell.ui("alpha.analysis_combat.note."+note.kind.value.casefold()),why)
        parent=self._section(self.text("section.limits"))
        for rule in self.report.rules:
            self._line(parent,self._shared("rule."+rule.casefold()),self.text("rule.open"),"")
        self._line(parent,", ".join(self.text("area."+a.value.casefold()) for a in NOT_MEASURED),self.text("not_measured"),"")
        self._line(parent,self.text("no_score"),"","")
        for i in range(self.detail.topLevelItemCount()):
            self.detail.topLevelItem(i).setExpanded(True)
        header=self.detail.header()
        for column,width in enumerate((230,230)):
            header.resizeSection(column,width)
