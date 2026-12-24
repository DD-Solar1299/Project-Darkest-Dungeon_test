"""Combat simulation screen (Analysis & Research > analysis.combat).

Left: the two virtual parties and the selected unit. Right: one skill use and its forecast.
The party lives in this panel only; every change sends a new Query (MODULE_READ). Read only.
"""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QListWidget,QSplitter,QComboBox,QSpinBox,QTreeWidget,
    QTreeWidgetItem,QHeaderView)
from dd_viewer.frontend.components.wrap_row import WrapRow
from dd_viewer.frontend.components.primitives import ActionButton,label as plain_label
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_combat import (DUMMY,MAX_ITEMS,MODIFIER_TYPES,RANKS,ROUTE,SCOPE_ACTION,SCOPE_ROSTER,SIDES,
    ActionStatus,CombatAction,CombatRoster,TargetKind)

PREFIX="alpha.analysis_combat."
DUMMY_UNIT={"type":"dummy","id":DUMMY}
UNKNOWN=-1                                      # lowest spin step: not given
LEVELS=("weapon","armour","skill_level")


class AnalysisCombatPanel(QWidget):
    routes=(ROUTE,)

    def __init__(self,shell,bridge):
        super().__init__()
        self.setObjectName("analysisCombatPanel")
        self.shell,self.bridge=shell,bridge
        self.task_id=None
        self.queued=None
        self.roster=self.action=None
        self.pending=None                       # (type, id, source) to add once the roster is here
        self.parties={"heroes":[],"monsters":[dict(DUMMY_UNIT)]}
        self.selected=("monsters",0)
        self.actor=None                         # (side, index)
        self.seed=None
        self.filling=False
        self.message=None
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label()
        root.addWidget(self.intro)
        self.status=plain_label()
        self.status.setObjectName("combatStatus")
        root.addWidget(self.status)
        split=QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(self._build_left())
        split.addWidget(self._build_right())
        split.setStretchFactor(1,3)
        split.setMinimumHeight(560)
        root.addWidget(split,1)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self.translate()

    def _button(self,name,slot,layout,role=None):
        button=ActionButton(role=role) if role else ActionButton()
        button.setObjectName("combat"+name)
        button.clicked.connect(lambda *_:slot())
        layout.addWidget(button)
        return button

    def _searchable(self,name):
        box=QComboBox()
        box.setObjectName("combat"+name)
        box.setEditable(True)
        box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        box.setMinimumContentsLength(14)
        box.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        box.completer().setCompletionMode(box.completer().CompletionMode.PopupCompletion)
        return box

    def _build_left(self):
        left=QWidget()
        side=QVBoxLayout(left)
        side.setContentsMargins(0,0,0,0)
        self.party_labels,self.party_boxes,self.party_lists,self.add_buttons={},{},{},{}
        for name in SIDES:
            self.party_labels[name]=plain_label()
            side.addWidget(self.party_labels[name])
            row=QHBoxLayout()
            self.party_boxes[name]=self._searchable(name.title()+"Choice")
            row.addWidget(self.party_boxes[name],1)
            self.add_buttons[name]=self._button(name.title()+"Add",lambda n=name:self.add_unit(n),row)
            side.addLayout(row)
            box=self.party_lists[name]=QListWidget()
            box.setObjectName("combat"+name.title())
            box.setMaximumHeight(108)
            box.currentRowChanged.connect(lambda i,n=name:self._select(n,i))
            box.itemClicked.connect(lambda _,n=name:self._select(n,self.party_lists[n].currentRow()))
            side.addWidget(box)
        row=QHBoxLayout()
        self.forward_button=self._button("Forward",lambda:self.move(-1),row)
        self.backward_button=self._button("Backward",lambda:self.move(1),row)
        self.remove_button=self._button("Remove",self.remove_unit,row)
        row.addStretch(1)
        side.addLayout(row)
        self.unit_label=plain_label()
        self.unit_label.setObjectName("combatUnit")
        side.addWidget(self.unit_label)
        grid=QGridLayout()
        self.unit_labels,self.unit_inputs={},{}
        for i,name in enumerate(("hp",*LEVELS)):
            spin=self.unit_inputs[name]=QSpinBox()
            spin.setObjectName("combat_"+name)
            spin.setRange(UNKNOWN if name=="hp" else 0,9999 if name=="hp" else 0)
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(lambda value,n=name:self._unit_value(n,value))
            self.unit_labels[name]=plain_label(wrap=False)
            grid.addWidget(self.unit_labels[name],i//2,i%2*2)
            grid.addWidget(spin,i//2,i%2*2+1)
        side.addLayout(grid)
        row=WrapRow()
        self.kind_box=QComboBox()
        self.kind_box.setObjectName("combatItemKind")
        for kind in MODIFIER_TYPES:
            self.kind_box.addItem("",kind)
        self.kind_box.currentIndexChanged.connect(lambda _:self._fill_items())
        self.item_box=self._searchable("ItemChoice")
        row.addWidget(self.kind_box)
        row.addWidget(self.item_box,1)
        self.item_add=self._button("ItemAdd",self.add_item,row)
        side.addLayout(row)
        self.item_list=QListWidget()
        self.item_list.setObjectName("combatItems")
        self.item_list.setMaximumHeight(90)
        side.addWidget(self.item_list)
        row=QHBoxLayout()
        self.item_remove=self._button("ItemRemove",self.remove_item,row)
        row.addStretch(1)
        side.addLayout(row)
        side.addStretch(1)
        return left

    def _build_right(self):
        right=QWidget()
        side=QVBoxLayout(right)
        side.setContentsMargins(0,0,0,0)
        grid=QGridLayout()
        self.field_labels={}
        self.actor_box,self.skill_box,self.target_box=QComboBox(),QComboBox(),QComboBox()
        self.place_box,self.round_box=QComboBox(),QComboBox()
        self.torch_spin,self.seed_spin=QSpinBox(),QSpinBox()
        self.torch_spin.setRange(UNKNOWN,100)
        self.torch_spin.setValue(UNKNOWN)
        self.seed_spin.setRange(0,2**31-1)
        self.seed_spin.setValue(1)
        for value in (None,"corridor","room"):
            self.place_box.addItem("",value)
        for value in (None,"yes","no"):
            self.round_box.addItem("",value)
        for i,(name,widget) in enumerate((("actor",self.actor_box),("skill",self.skill_box),("target",self.target_box),
                ("torch",self.torch_spin),("place",self.place_box),("first_round",self.round_box))):
            widget.setObjectName("combat_"+name)
            self.field_labels[name]=plain_label(wrap=False)
            grid.addWidget(self.field_labels[name],i//2,i%2*2)
            grid.addWidget(widget,i//2,i%2*2+1)
            grid.setColumnStretch(i%2*2+1,1)
        side.addLayout(grid)
        self.actor_box.currentIndexChanged.connect(lambda _:self._actor_changed())
        for box in (self.skill_box,self.target_box,self.place_box,self.round_box):
            box.currentIndexChanged.connect(lambda _:self.calculate())
        self.torch_spin.setKeyboardTracking(False)
        self.torch_spin.valueChanged.connect(lambda _:self.calculate())
        row=QHBoxLayout()
        self.field_labels["seed"]=plain_label(wrap=False)
        self.seed_spin.setObjectName("combat_seed")
        self.roll_button=self._button("Roll",self.roll,row,"primary")
        row.addWidget(self.field_labels["seed"])
        row.addWidget(self.seed_spin)
        row.addStretch(1)
        side.addLayout(row)
        self.summary=plain_label()
        self.summary.setObjectName("combatSummary")
        side.addWidget(self.summary)
        self.tree=QTreeWidget()
        self.tree.setObjectName("combatTree")
        self.tree.setColumnCount(3)
        side.addWidget(self.tree,1)
        return right

    # -- text -----------------------------------------------------------
    def text(self,key,**values):
        value=self.shell.ui(PREFIX+key).removeprefix(PREFIX)        # an unknown key comes back as the key
        return value.format(**values) if values else value

    def _shared(self,key):
        """Words already named by the system explorer (verdicts, reasons, checks, rules)."""
        return self.shell.ui("alpha.analysis_systems."+key)

    def translate(self):
        self.intro.setText(self.text("intro"))
        for button,key in ((self.forward_button,"forward"),(self.backward_button,"backward"),(self.remove_button,"remove"),(self.item_add,"add"),
                (self.item_remove,"item_remove"),(self.roll_button,"roll"),*((b,"add") for b in self.add_buttons.values())):
            button.setText(self.text(key))
            button.setAccessibleName(self.text(key))
        for name in SIDES:
            self.party_labels[name].setText(self.text("party."+name))
            self.party_boxes[name].setAccessibleName(self.text("party."+name))
            self.party_lists[name].setAccessibleName(self.text("party."+name))
        for name,spin in self.unit_inputs.items():
            self.unit_labels[name].setText(self.text("unit."+name))
            spin.setAccessibleName(self.text("unit."+name))
        self.unit_inputs["hp"].setSpecialValueText(self.text("full"))
        self.torch_spin.setSpecialValueText(self._shared("state.unknown"))
        for name,label in self.field_labels.items():
            label.setText(self.text("field."+name))
        for name,widget in (("actor",self.actor_box),("skill",self.skill_box),("target",self.target_box),("torch",self.torch_spin),
                ("place",self.place_box),("first_round",self.round_box),("seed",self.seed_spin)):
            widget.setAccessibleName(self.text("field."+name))
        for box in (self.place_box,self.round_box):
            for i in range(box.count()):
                box.setItemText(i,self._shared("state.unknown" if box.itemData(i) is None else "state.value."+box.itemData(i)))
        for i,kind in enumerate(MODIFIER_TYPES):
            self.kind_box.setItemText(i,self.shell.ui("alpha.analysis.type."+kind))
        self.kind_box.setAccessibleName(self.text("items"))
        self.item_box.setAccessibleName(self.text("items"))
        self.item_list.setAccessibleName(self.text("items"))
        self.tree.setHeaderLabels([self.text("column."+c) for c in ("item","value","reason")])
        self._fill_choices()
        self._refresh()
        self._render()
        self._say(self.message)

    def _say(self,key):
        self.message=key
        lines=[self.text(key)] if key else []
        if self.roster is not None:
            if not self.roster.heroes and not self.roster.monsters:
                lines.append(self.text("empty"))
            if self.roster.base_missing:
                lines.append(self._shared("limit.base"))
            if self.roster.incomplete_sources:
                lines.append(self.shell.ui("alpha.analysis_systems.limit.sources").format(sources=", ".join(self.roster.incomplete_sources)))
        self.status.setText("\n".join(lines))
        self.status.setVisible(bool(lines))

    # -- routing and requests ---------------------------------------------
    def show_route(self,route):
        self.setVisible(route==ROUTE)
        if route==ROUTE and self.roster is None and self.task_id is None and self.queued is None:
            self._submit(Query(SCOPE_ROSTER,self._language()))

    def open_params(self,route,params):
        """?type=hero_class|monster&id=[&source=] adds that unit; it never runs an action by itself."""
        params=dict(params)
        if route!=ROUTE or set(params)-{"type","id","source"} or params.get("type") not in ("hero_class","monster") or not params.get("id"):
            return False
        self.pending=(params["type"],params["id"],params.get("source"))
        if self.roster is not None:
            self._add_pending()
        elif self.task_id is None and self.queued is None:
            self._submit(Query(SCOPE_ROSTER,self._language()))
        return True

    def _add_pending(self):
        (kind,data_id,source),self.pending=self.pending,None
        side="heroes" if kind=="hero_class" else "monsters"
        option=next((o for o in getattr(self.roster,side) if o.node.data_id==data_id and source in (None,str(o.node.ref.source_id))),None)
        if option is None:
            self._say("error.unit_missing")
        else:
            self._add(side,option)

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
            self.action=None
            self._render()
            self._say(key.removeprefix(PREFIX) if key.startswith(PREFIX) else "rejected")
        elif isinstance(result.data,CombatRoster):
            self.roster=result.data
            self._say(None)
            self._fill_choices()
            self._refresh()
            if self.pending is not None:
                self._add_pending()
        elif isinstance(result.data,CombatAction):
            self.action=result.data
            self._say(None)
            self._fill_targets()
            self._render()
        if self.queued is not None:
            QTimer.singleShot(0,self._send_queued)

    def _send_queued(self):
        query,self.queued=self.queued,None
        if query is not None:
            self._submit(query)

    def calculate(self,seed=None):
        if self.filling:
            return
        self.seed=seed
        skill=self.skill_box.currentData()
        if self.actor is None or skill is None or self.roster is None:
            self.action=None
            self._render()
            return
        environment={}
        if self.torch_spin.value()>UNKNOWN:
            environment["torch"]=self.torch_spin.value()
        for name,box in (("place",self.place_box),("first_round",self.round_box)):
            if box.currentData() is not None:
                environment[name]=box.currentData()
        filters={**{side:tuple(self.parties[side]) for side in SIDES},"actor":self.actor,"skill":skill,"environment":environment}
        if self.target_box.currentData() is not None:
            filters["target"]=self.target_box.currentData()
        if seed is not None:
            filters["seed"]=seed
        self._submit(Query(SCOPE_ACTION,self._language(),filters=filters))

    def roll(self):
        self.calculate(self.seed_spin.value())

    # -- parties -----------------------------------------------------------
    def _option(self,side,unit):
        if self.roster is None or unit["type"]=="dummy":
            return None
        return next((o for o in getattr(self.roster,side) if o.node.data_id==unit["id"] and str(o.node.ref.source_id)==unit["source"]),None)

    def unit_name(self,side,unit):
        option=self._option(side,unit)
        return self.text("dummy") if unit["type"]=="dummy" else option.node.name if option else unit["id"]

    def _size(self,side):
        return sum(o.size if (o:=self._option(side,u)) else 1 for u in self.parties[side])

    def _fill_choices(self):
        for side in SIDES:
            box=self.party_boxes[side]
            box.clear()
            if side=="monsters":
                box.addItem(self.text("dummy"),DUMMY)
            for option in getattr(self.roster,side) if self.roster is not None else ():
                node=option.node
                box.addItem((node.name if node.name==node.data_id else f"{node.name} ({node.data_id})")+(" · "+node.source_label if node.also_in else ""),
                    option)
        self._fill_items()

    def _fill_items(self):
        self.item_box.clear()
        for node in self.roster.modifiers if self.roster is not None else ():
            if node.entity_type==self.kind_box.currentData():
                self.item_box.addItem(node.name if node.name==node.data_id else f"{node.name} ({node.data_id})",node.data_id)

    @staticmethod
    def _chosen(box):
        """The entry whose text is in the box; half-typed text picks nothing."""
        i=box.findText(box.currentText(),Qt.MatchFlag.MatchExactly)
        return None if i<0 else box.itemData(i)

    def add_unit(self,side):
        option=self._chosen(self.party_boxes[side])
        if option is None:
            self._say("pick_first")
        else:
            self._add(side,option)

    def _add(self,side,option):
        units=self.parties[side]
        size=1 if option==DUMMY else option.size
        if side=="monsters" and option!=DUMMY and units==[DUMMY_UNIT]:
            units.clear()                       # the starting dummy makes way for a real choice
        if self._size(side)+size>RANKS:
            self._say("party_full")
            return
        units.append(dict(DUMMY_UNIT) if option==DUMMY else {"type":option.node.entity_type,"id":option.node.data_id,"source":str(option.node.ref.source_id)})
        self.selected=(side,len(units)-1)
        if self.actor is None and option!=DUMMY:
            self.actor=self.selected
        self._changed()

    def _current(self):
        side,index=self.selected
        return self.parties[side][index] if 0<=index<len(self.parties[side]) else None

    def move(self,step):
        side,index=self.selected
        units,other=self.parties[side],index+step
        if self._current() is None or not 0<=other<len(units):
            return
        units[index],units[other]=units[other],units[index]
        if self.actor in ((side,index),(side,other)):
            self.actor=(side,other if self.actor[1]==index else index)
        self.selected=(side,other)
        self._changed()

    def remove_unit(self):
        side,index=self.selected
        if self._current() is None:
            return
        del self.parties[side][index]
        if self.actor is not None and self.actor[0]==side and self.actor[1]>=index:
            self.actor=None if self.actor[1]==index else (side,self.actor[1]-1)
        self.selected=(side,min(index,len(self.parties[side])-1))
        self._changed()

    def _select(self,side,index):
        if not self.filling and index>=0:
            self.selected=(side,index)
            self._refresh()

    def _unit_value(self,name,value):
        unit=self._current()
        if self.filling or unit is None:
            return
        unit.pop(name,None)
        if value>UNKNOWN and (name=="hp" or value):
            unit[name]=value
        self._changed()

    def add_item(self):
        unit,data_id=self._current(),self._chosen(self.item_box)
        items=unit.get("items",()) if unit else ()
        if unit is None or data_id is None:
            self._say("pick_first")
        elif len(items)>=MAX_ITEMS:
            self._say("items_full")
        else:
            unit["items"]=(*items,(self.kind_box.currentData(),data_id))
            self._changed()

    def remove_item(self):
        unit,row=self._current(),self.item_list.currentRow()
        if unit is not None and row>=0:
            unit["items"]=tuple(x for i,x in enumerate(unit.get("items",())) if i!=row)
            self._changed()

    def _changed(self):
        self._refresh()
        self.calculate()

    def _refresh(self):
        """Redraw the party side from ``parties``; no request is sent."""
        self.filling=True
        for side in SIDES:
            box=self.party_lists[side]
            box.clear()
            rank=1
            for unit in self.parties[side]:
                option=self._option(side,unit)
                last=rank+(option.size if option else 1)-1
                box.addItem(self.text("rank",rank=str(rank) if last==rank else f"{rank}~{last}",name=self.unit_name(side,unit)))
                rank=last+1
            box.setCurrentRow(self.selected[1] if self.selected[0]==side else -1)
        unit=self._current()
        option=self._option(self.selected[0],unit) if unit else None
        self.unit_label.setText(self.text("selected",name=self.unit_name(self.selected[0],unit)) if unit else self.text("select_hint"))
        steps={"weapon":option.weapons if option else 0,"armour":option.armours if option else 0,
            "skill_level":max((s.levels for s in option.skills),default=0) if option else 0}
        for name,spin in self.unit_inputs.items():
            if name!="hp":
                spin.setRange(0,max(0,steps[name]-1))
            spin.setValue(unit.get(name,UNKNOWN if name=="hp" else 0) if unit else spin.minimum())
            spin.setEnabled(unit is not None and (name=="hp" or steps[name]>1))
        self.item_list.clear()
        for kind,data_id in (unit or {}).get("items",()):
            self.item_list.addItem(f"{self.shell.ui('alpha.analysis.type.'+kind)}: {data_id}")
        for button in (self.forward_button,self.backward_button,self.remove_button,self.item_add,self.item_remove):
            button.setEnabled(unit is not None)
        self.actor_box.clear()
        for side in SIDES:
            for i,unit in enumerate(self.parties[side]):
                if unit["type"]!="dummy":
                    self.actor_box.addItem(f"{self.text('side.'+side)} · {self.unit_name(side,unit)} ({i+1})",(side,i))
        self.actor_box.setCurrentIndex(next((i for i in range(self.actor_box.count()) if tuple(self.actor_box.itemData(i))==self.actor),-1))
        self._fill_skills()
        self.filling=False

    def _fill_skills(self):
        held=self.skill_box.currentData()
        self.skill_box.clear()
        option=self._option(self.actor[0],self.parties[self.actor[0]][self.actor[1]]) if self.actor else None
        for skill in option.skills if option else ():
            self.skill_box.addItem(skill.skill_id,skill.skill_id)
        self.skill_box.setCurrentIndex(max(0,self.skill_box.findData(held)) if self.skill_box.count() else -1)

    def _fill_targets(self):
        """Targets the service calls valid for this skill."""
        self.filling=True
        held=self.target_box.currentData()
        self.target_box.clear()
        self.target_box.addItem(self.text("target.auto"),None)
        if self.action.target_kind is TargetKind.SINGLE:
            for i in self.action.valid_targets:
                self.target_box.addItem(self._unit_title(self.action.units[i]),self.action.units[i].index)
        self.target_box.setCurrentIndex(max(0,self.target_box.findData(held)))
        self.filling=False

    def _actor_changed(self):
        if self.filling:
            return
        data=self.actor_box.currentData()
        self.actor=tuple(data) if data else None
        self.filling=True
        self._fill_skills()
        self.target_box.clear()
        self.filling=False
        self.calculate()

    # -- result ------------------------------------------------------------
    def _unit_title(self,unit):
        name=self.text("dummy") if unit.unit_id==DUMMY else unit.name
        return self.text("rank",rank="~".join(map(str,dict.fromkeys((unit.ranks[0],unit.ranks[-1])))),name=name)

    @staticmethod
    def _number(value,percent):
        return f"{value*100:.4g}%" if percent else f"{value:.4g}"

    def _span(self,estimate,percent=False):
        if estimate is None:
            return self.text("cannot")
        low,high=self._number(estimate.low,percent),self._number(estimate.high,percent)
        return low if low==high else f"{low} ~ {high}"

    def _row(self,parent,*texts):
        item=QTreeWidgetItem(parent,list(texts))
        for column,value in enumerate(texts):
            item.setToolTip(column,value)
        return item

    def _section(self,title):
        item=QTreeWidgetItem(self.tree,[title])
        item.setFirstColumnSpanned(True)
        return item

    def _effect(self,parent,effect):
        actions=", ".join(f"{k} {v}" for k,v in effect.actions)
        why=[]
        if effect.written_chance is not None:
            why.append(self.text("effect.written",chance=self._number(effect.written_chance,True)))
        if effect.resist:
            why.append(self.text("effect.resist",name=self.text("stat.resist."+effect.resist)))
        why.extend(f"{c.written}: {self._shared('verdict.'+c.verdict.value.casefold())}" for c in effect.checks)
        item=self._row(parent,f"{self.text('effect')}: {effect.effect_id}",self.text("effect.chance",chance=self._span(effect.chance,True))
            if effect.file else self.text("effect.missing")," · ".join(why))
        if actions:
            self._row(item,self.text("effect.does"),actions,"")
        return item

    def _render(self):
        self.tree.clear()
        data=self.action
        self.roll_button.setEnabled(data is not None and data.status is ActionStatus.READY)
        if data is None:
            self.summary.setText(self.text("hint"))
            return
        ranks=lambda values:", ".join(map(str,values)) or "-"
        lines=[self.text("status."+data.status.value.casefold()),
            self.text("ranges",launch=ranks(data.launch),target=ranks(data.target_ranks) if data.target_kind is not TargetKind.SELF else self.text("kind.self"),
                kind=self.text("kind."+data.target_kind.value.casefold())),
            " · ".join(f"{self._shared('check.'+k)}: {self._shared('check.'+getattr(data,k).value.casefold())}" for k in ("static","virtual","game"))]
        self.summary.setText("\n".join(lines))
        by_place={(u.side,u.index):u for u in data.units}
        if data.rolls:
            parent=self._section(self.text("section.rolls",seed=data.seed))
            for r in data.rolls:
                value=(f"{r.amount:g}" if r.amount is not None else self.text("roll.open") if r.success is None
                    else self.text("roll.yes" if r.success else "roll.no"))
                why=self.text("roll.compare",rolled=self._number(r.rolled,True),needed=self._number(r.needed,True)) if r.rolled is not None else ""
                self._row(parent,f"{self._unit_title(by_place[(r.side,r.index)])} · {self.text('roll.'+r.key)}{' '+r.subject if r.subject else ''}",value,why)
        for t in data.targets:
            unit=by_place[(t.side,t.index)]
            parent=self._section(self.text("section.target",name=self._unit_title(unit)))
            for key,value,percent in (("hit",t.hit,True),("crit",t.crit,True),("damage",t.damage,False),("crit_damage",t.crit_damage,False),
                    ("heal",t.heal,False),("hp_after",t.hp_after,False)):
                if value is not None:
                    self._row(parent,self.text("result."+key),self._span(value,percent),self.text("hp_now",hp=f"{unit.hp:g}") if key=="hp_after" else "")
            for effect in t.effects:
                self._effect(parent,effect)
        if data.other_effects:
            parent=self._section(self.text("section.other"))
            for effect in data.other_effects:
                item=self._effect(parent,effect)
                item.setText(0,f"{item.text(0)} ({effect.recipient or self._shared('not_stated')})")
        if data.steps:
            parent=self._section(self.text("section.steps"))
            for step in data.steps:
                self._row(parent,self.text("step."+step.key),step.text,self._rule(step.rule))
        if data.notes:
            parent=self._section(self.text("section.limits"))
            for note in data.notes:
                self._row(parent,note.text,self.text("note."+note.kind.value.casefold()),"")
        for unit in data.units:
            parent=self._section(f"{self.text('side.'+unit.side)} · {self._unit_title(unit)}")
            for line in unit.stats:
                if line.base is None and line.value is None:
                    self._row(parent,self.text("stat."+line.stat),self.text("cannot"),"")
                    continue
                percent=line.stat not in ("max_hp","speed_rating","damage_low","damage_high")
                base,value=self._number(line.base,percent),self._span(line.value,percent)
                if line.sources or line.base:
                    self._row(parent,self.text("stat."+line.stat),value if not line.sources else f"{base} → {value}",", ".join(line.sources))
            for note in unit.notes:
                why=self._shared("reason."+note.check.reason.value.casefold()) if note.check else ""
                self._row(parent,note.text,self.text("note."+note.kind.value.casefold()),f"{note.check.written} · {why}" if note.check else "")
        for i in range(self.tree.topLevelItemCount()):
            self.tree.topLevelItem(i).setExpanded(True)
        header=self.tree.header()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for column,width in enumerate((280,220)):
            header.resizeSection(column,width)

    def _rule(self,rule):
        if rule is None:
            return ""
        return self.text("rule",name=self._shared("rule."+rule.casefold()))
