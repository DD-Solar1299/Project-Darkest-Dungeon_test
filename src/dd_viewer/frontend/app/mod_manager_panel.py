"""Mod manager screen (tools.mod_manager, REQ-MOD-001 MOD-001~005, SDD-V2-MM-001).

Three tabs: mods and their order (this program's own plan, profiles), check results with one
plain explanation and the next step per problem, and a comparison with a game log. Reading runs
on the worker through MODULE_READ (mods.list, mods.check) and MOD_FOLDER; the plan service writes app data only.
The order can be exported as files into a folder the user picks. Nothing here changes the game, a mod
folder or a Save.
"""
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,QSignalBlocker
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,
    QTabWidget,QFileDialog,QInputDialog,QPlainTextEdit,QSplitter)
from dd_viewer.frontend.components.wrap_row import WrapRow
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,SelectField,TextField,label as plain_label
from dd_viewer.modules import load
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.mod_builder import MAX_MODS
from dd_viewer.shared.models.mod_manager import DEFAULT_PROFILE,MAX_NAME,MOD_SOURCE_TYPES,ModCheckReport,ModFolderView,ModList
from dd_viewer.shared.models.mod_rules import RULE_BY_ID

ROUTE="tools.mod_manager"
BUILDER_ROUTE="tools.mod_builder"
CONVERT_ROUTE="tools.br_convert"
DLL_ROUTE="tools.dll_edit"
TRANSLATION_ROUTE="tools.translation"
SOURCE_KEYS={SourceType.LOCAL_MOD:"menu.data.local",SourceType.STEAM_MOD:"menu.data.steam",SourceType.USER_CUSTOM:"menu.data.custom"}
MOD_COLUMNS=("order","mod","source","version","contents","tags","problems")
FINDING_COLUMNS=("severity","rule","mod","others","count")
LOG_COLUMNS=("rule","count","checked","samples")
FILTERS=("problems","serious","all")
RAISE_OTHER=frozenset(("C01","C02","C03","C04","C05","C08"))
MERGE=frozenset(("C01","C02","C03","P02","P03","T07","T07C"))


def read_mods(order=None):
    """List every mod, or check ``order`` (enabled mods, top first)."""
    scope="mods.list" if order is None else "mods.check"
    return ReadCommand(ReadOperation.MODULE_READ,query=Query(scope,"none",source_filter=order),
        source_types=(SourceType.BASE_GAME,*MOD_SOURCE_TYPES))


def is_check(command):
    return command.query is not None and command.query.scope=="mods.check"


class ModManagerPanel(QWidget):
    def __init__(self,shell,bridge,service=None):
        super().__init__()
        self.setObjectName("modManagerPanel")
        self.shell,self.bridge=shell,bridge
        self.service=service if service is not None else load("dd_viewer.backend.services.modding.mod_plan:create")()
        self.mods=()
        self.base_ready=False
        self.roots=()                   # registered folders; an export never goes there
        self.report=None
        self.report_stale=False
        self.log=None
        self.task=None                  # (operation_id, kind)
        self.queued=[]                  # commands waiting for the single worker slot
        self.loaded=False
        self.shown=()                   # plan entries in table order
        self.found=()                   # findings in table order
        self.message=("alpha.mods.hint",{})
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.notice=plain_label()
        self.notice.setObjectName("modNotice")
        root.addWidget(self.notice)
        top=QHBoxLayout()
        self.profile_label=plain_label(wrap=False)
        self.profile=SelectField()
        self.profile.setObjectName("modProfile")
        self.profile.currentIndexChanged.connect(self.profile_chosen)
        top.addWidget(self.profile_label)
        top.addWidget(self.profile)
        self.buttons={}
        for name,slot in (("profile_new",self.new_profile),("profile_copy",self.copy_profile),("profile_rename",self.rename_profile),
                ("profile_delete",self.delete_profile)):
            top.addWidget(self._button(name,slot))
        top.addStretch(1)
        root.addLayout(top)
        top=QHBoxLayout()               # a second row: longer languages do not fit in one
        for name,slot in (("add_folder",self.add_folder),("from_save",self.from_save),("export_order",self.export_order)):
            top.addWidget(self._button(name,slot))
        top.addStretch(1)
        top.addWidget(self._button("check",self.check,role="primary"))
        root.addLayout(top)
        self.status=plain_label()
        self.status.setObjectName("modStatus")
        root.addWidget(self.status)
        self.tabs=QTabWidget()
        self.tabs.setObjectName("modTabs")
        self.tabs.setMinimumHeight(480)
        self.tabs.addTab(self._mods_tab(),"")
        self.tabs.addTab(self._findings_tab(),"")
        self.tabs.addTab(self._log_tab(),"")
        root.addWidget(self.tabs,1)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self.translate()

    def _button(self,name,slot,*,role=None):
        button=ActionButton(role=role)
        button.setObjectName("mod_"+name)
        button.clicked.connect(lambda *_:slot())
        self.buttons[name]=button
        return button

    def _table(self,name,columns,stretch):
        table=QTableWidget(0,len(columns))
        table.setObjectName(name)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().hide()
        header=table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(columns[-1]==stretch)
        if columns[-1]!=stretch:
            header.setSectionResizeMode(columns.index(stretch),QHeaderView.ResizeMode.Stretch)
        return table

    def _mods_tab(self):
        page=QWidget()
        layout=QVBoxLayout(page)
        self.search=TextField()
        self.search.setObjectName("modSearch")
        self.search.textChanged.connect(lambda *_:self.show_mods())
        layout.addWidget(self.search)
        self.table=self._table("modTable",MOD_COLUMNS,"mod")
        self.table.itemChanged.connect(self.item_changed)
        self.table.currentCellChanged.connect(lambda *_:self.show_mod())
        layout.addWidget(self.table,1)
        self.mod_detail=plain_label()
        self.mod_detail.setObjectName("modDetail")
        layout.addWidget(self.mod_detail)
        row=WrapRow()
        for name,slot in (("top",lambda:self.shift("top")),("up",lambda:self.shift("up")),("down",lambda:self.shift("down")),
                ("bottom",lambda:self.shift("bottom")),("all_on",lambda:self.switch_all(True)),("all_off",lambda:self.switch_all(False)),
                ("merge_enabled",lambda:self.merge(self.enabled())),("drop_missing",self.drop_missing)):
            row.addWidget(self._button(name,slot))
        row.addStretch(1)
        layout.addLayout(row)
        return page

    def _findings_tab(self):
        page=QWidget()
        layout=QVBoxLayout(page)
        row=QHBoxLayout()
        self.summary=plain_label()
        self.summary.setObjectName("modSummary")
        self.filter=SelectField()
        self.filter.setObjectName("modFilter")
        self.filter.currentIndexChanged.connect(lambda *_:self.show_findings())
        row.addWidget(self.summary,1)
        row.addWidget(self.filter)
        layout.addLayout(row)
        split=QSplitter(Qt.Orientation.Vertical)
        self.findings=self._table("modFindings",FINDING_COLUMNS,"rule")
        self.findings.currentCellChanged.connect(lambda *_:self.show_finding())
        split.addWidget(self.findings)
        detail=QWidget()
        inner=QVBoxLayout(detail)
        inner.setContentsMargins(0,0,0,0)
        self.explain=plain_label()
        self.explain.setObjectName("modExplain")
        self.places=QPlainTextEdit()
        self.places.setObjectName("modPlaces")
        self.places.setReadOnly(True)
        inner.addWidget(self.explain)
        actions=WrapRow()
        for name,slot in (("raise_other",self.raise_other),("to_top",lambda:self.act_move("top")),("to_bottom",lambda:self.act_move("bottom")),
                ("turn_off_other",self.turn_off_other),("open_builder",self.merge_finding),("open_convert",self.convert_finding),("open_dll",self.dll_finding),
                ("open_translation",lambda:self.shell.open_route(TRANSLATION_ROUTE))):
            actions.addWidget(self._button(name,slot))
        actions.addStretch(1)
        inner.addLayout(actions)
        inner.addWidget(self.places,1)
        split.addWidget(detail)
        split.setStretchFactor(0,3)
        split.setStretchFactor(1,2)
        layout.addWidget(split,1)
        return page

    def _log_tab(self):
        page=QWidget()
        layout=QVBoxLayout(page)
        self.log_hint=plain_label()
        layout.addWidget(self.log_hint)
        row=QHBoxLayout()
        row.addWidget(self._button("open_log",self.choose_log))
        self.log_status=plain_label()
        self.log_status.setObjectName("modLogStatus")
        row.addWidget(self.log_status,1)
        layout.addLayout(row)
        self.log_table=self._table("modLog",LOG_COLUMNS,"samples")
        layout.addWidget(self.log_table,1)
        return page

    # -- texts ---------------------------------------------------------
    def ui(self,key):
        return self.shell.ui(key)

    def say(self,key,**values):
        self.message=(key,values)
        self.status.setText(self.ui(key).format(**values))

    def translate(self):
        ui=self.ui
        self.notice.setText(ui("alpha.mods.notice"))
        self.profile_label.setText(ui("alpha.mods.profile"))
        self.profile.setAccessibleName(ui("alpha.mods.profile"))
        for name,button in self.buttons.items():
            if name not in ("raise_other","turn_off_other"):
                button.setText(ui("alpha.mods.button."+name))
                button.setAccessibleName(button.text())
        self.search.setPlaceholderText(ui("alpha.mods.search"))
        self.search.setAccessibleName(ui("alpha.mods.search"))
        for i,name in enumerate(("mods","results","log")):
            self.tabs.setTabText(i,ui("alpha.mods.tab."+name))
        self.table.setHorizontalHeaderLabels([ui("alpha.mods.col."+c) for c in MOD_COLUMNS])
        self.findings.setHorizontalHeaderLabels([ui("alpha.mods.col."+c) for c in FINDING_COLUMNS])
        self.log_table.setHorizontalHeaderLabels([ui("alpha.mods.col."+c) for c in LOG_COLUMNS])
        for table in (self.table,self.findings,self.log_table):
            self.fit_headers(table)
        self.log_hint.setText(ui("alpha.mods.log_hint"))
        current=self.filter.currentData()
        with QSignalBlocker(self.filter):
            self.filter.clear()
            for value in FILTERS:
                self.filter.addItem(ui("alpha.mods.filter."+value),value)
            self.filter.setCurrentIndex(FILTERS.index(current) if current in FILTERS else 0)
        self.filter.setAccessibleName(ui("alpha.mods.filter.label"))
        self.say(self.message[0],**self.message[1])
        self.render()

    def fit_headers(self,table):
        """A heading can be longer in the new language: widen its column, never narrow one the user set."""
        header=table.horizontalHeader()
        for column in range(table.columnCount()):
            if header.sectionResizeMode(column) is QHeaderView.ResizeMode.Interactive:
                needed=header.sectionSizeHint(column)
                if table.columnWidth(column)<needed:
                    table.setColumnWidth(column,needed)

    def severity(self,value):
        return self.ui(f"alpha.mods.severity.{value}")

    def rule_text(self,rule_id):
        return tuple(self.ui(f"rule.{rule_id}.{part}") for part in ("name","meaning","fix"))

    # -- requests --------------------------------------------------------
    def show_route(self,route):
        visible=route==ROUTE
        self.setVisible(visible)
        if visible:
            self.reload()

    def reload(self):
        return self.send(read_mods())

    def send(self,command):
        if self.bridge is None:
            self.say("alpha.mods.no_worker")
            return False
        if self.task is not None or not self.bridge.accepting:
            # Only the newest request of each kind matters.
            self.queued=[c for c in self.queued if (c.operation,is_check(c))!=(command.operation,is_check(command))]+[command]
            return False
        try:
            task=self.bridge.submit(command)
        except ValueError:
            self.say("status.task_request_rejected")
            return False
        self.task=(task.operation_id,command)
        if is_check(command):
            self.say("alpha.mods.checking")
        return True

    def send_next(self):
        if self.queued and self.task is None and self.bridge.accepting:
            self.send(self.queued.pop(0))

    def completed(self,event,result):
        if self.task is None or event.task.operation_id!=self.task[0]:
            if self.queued:
                QTimer.singleShot(0,self.send_next)
            return
        command=self.task[1]
        self.task=None
        data=result.data
        if result.status is ResultStatus.CANCELLED:
            self.say("state.taskstate.cancelled")
        elif isinstance(data,ModList):
            first=not self.loaded
            self.loaded=True
            changed={m.source_id for m in self.mods}!={m.source_id for m in data.mods}
            self.mods,self.base_ready,self.roots=data.mods,data.base_ready,data.roots
            if changed and self.report is not None:
                self.report_stale=True
            if first or changed or self.message[0] in ("alpha.mods.hint","alpha.mods.empty"):
                self.say("alpha.mods.ready" if data.mods else "alpha.mods.empty",count=len(data.mods))
            self.render()
        elif isinstance(data,ModCheckReport):
            self.report=data
            # The list may have been changed while the check ran.
            self.report_stale=command.query.source_filter!=self.enabled()
            self.say("alpha.mods.changed" if self.report_stale else "alpha.mods.checked",count=len(data.order))
            self.render()
            if not self.report_stale:
                self.tabs.setCurrentIndex(1)
        elif isinstance(data,ModFolderView):
            self.folder_done(data)
        else:
            self.say(result.errors[0].message_key if result.errors else "alpha.mods.failed")
        if self.queued:
            QTimer.singleShot(0,self.send_next)

    def enabled(self):
        known={m.source_id for m in self.mods}
        return tuple(i for i in self.service.view(self.mods).enabled if i in known)

    def check(self):
        order=self.enabled()
        if not order:
            self.say("alpha.mods.nothing_on")
            return False
        return self.send(read_mods(order))

    # -- plan edits --------------------------------------------------------
    def edited(self,result,*,recheck=False):
        if result.status is not ResultStatus.OK:
            self.say(result.errors[0].message_key)
        else:
            self.report_stale=self.report is not None
            if self.report is not None:
                self.say("alpha.mods.changed")
        self.render()
        if recheck and result.status is ResultStatus.OK:
            self.check()
        return result

    def selected(self):
        row=self.table.currentRow()
        return self.shown[row] if 0<=row<len(self.shown) else None

    def select(self,source_id):
        row=next((i for i,e in enumerate(self.shown) if e.source_id==source_id),None)
        if row is not None:
            self.table.selectRow(row)

    def shift(self,where):
        entry=self.selected()
        if entry is None:
            return None
        profile=self.service.view(self.mods)
        index=profile.index(entry.source_id)
        position={"top":0,"up":index-1,"down":index+1,"bottom":len(profile.entries)}[where]
        return self.edited(self.service.move(self.mods,entry.source_id,position))

    def item_changed(self,item):
        if item.column()!=1 or not 0<=item.row()<len(self.shown):
            return
        entry=self.shown[item.row()]
        enabled=item.checkState() is Qt.CheckState.Checked
        if enabled!=entry.enabled:
            # Rebuilding the table inside its own change signal would delete the item in use.
            QTimer.singleShot(0,lambda:self.edited(self.service.set_enabled(self.mods,(entry.source_id,),enabled)))

    def switch_all(self,enabled):
        return self.edited(self.service.set_enabled(self.mods,tuple(e.source_id for e in self.shown),enabled))

    def drop_missing(self):
        return self.edited(self.service.drop_missing(self.mods))

    def profile_name(self,name):
        return self.ui("alpha.mods.profile_default") if name==DEFAULT_PROFILE else name

    def profile_chosen(self,*_):
        name=self.profile.currentData()
        if name is not None and name!=self.service.plans().active:
            self.edited(self.service.select(name))

    def ask_name(self,key,text=""):
        name,ok=QInputDialog.getText(self,self.ui(key),self.ui("alpha.mods.profile_name"),text=text)
        return name.strip()[:MAX_NAME] if ok and name.strip() else None

    def new_profile(self):
        name=self.ask_name("alpha.mods.button.profile_new")
        return self.edited(self.service.create(name)) if name else None

    def copy_profile(self):
        name=self.ask_name("alpha.mods.button.profile_copy")
        return self.edited(self.service.create(name,self.mods,copy=True)) if name else None

    def rename_profile(self):
        name=self.ask_name("alpha.mods.button.profile_rename",self.profile_name(self.service.plans().active))
        return self.edited(self.service.rename(name)) if name else None

    def delete_profile(self):
        name=self.profile_name(self.service.plans().active)
        if confirm(self,self.ui("alpha.mods.button.profile_delete"),self.ui("alpha.mods.profile_delete_ask").format(name=name)):
            return self.edited(self.service.delete())
        return None

    # -- imports ------------------------------------------------------------
    def add_folder(self):
        folder=QFileDialog.getExistingDirectory(self,self.ui("alpha.mods.button.add_folder"))
        if folder:
            self.send(ReadCommand(ReadOperation.MOD_FOLDER,path=str(Path(folder))))

    def folder_done(self,view):
        if view.registered:
            self.say("alpha.mods.folder_added",count=len(view.new),rejected=len(view.rejected))
            panel=getattr(self.shell,"read_panel",None)
            if panel is not None:
                # Let the data source screens show the new registrations as well.
                QTimer.singleShot(0,lambda:panel.submit(ReadCommand(ReadOperation.LIST)))
            self.queued.append(read_mods())
            return
        if not view.new:
            self.say("alpha.mods.folder_nothing",known=view.known,rejected=len(view.rejected))
            return
        names="\n".join(view.new[:12])+("\n…" if len(view.new)>12 else "")
        text=self.ui("alpha.mods.folder_ask").format(count=len(view.new),known=view.known,rejected=len(view.rejected))
        if confirm(self,self.ui("alpha.mods.button.add_folder"),text+"\n\n"+names):
            QTimer.singleShot(0,lambda:self.send(ReadCommand(ReadOperation.MOD_FOLDER,path=view.path,confirmed=True)))

    def from_save(self):
        folder=QFileDialog.getExistingDirectory(self,self.ui("alpha.mods.button.from_save"))
        return self.import_save(folder) if folder else None

    def import_save(self,folder):
        result=self.service.read_save(folder,self.mods)
        if result.status is not ResultStatus.OK:
            self.say(result.errors[0].message_key)
            return result
        order=result.data
        if not order.matched:
            self.say("alpha.mods.save_no_match",missing=len(order.missing))
            return result
        text=self.ui("alpha.mods.save_ask").format(count=len(order.matched),missing=len(order.missing),
            profile=self.profile_name(self.service.plans().active))
        if order.missing:
            text+="\n\n"+"\n".join(order.missing[:12])+("\n…" if len(order.missing)>12 else "")
        if confirm(self,self.ui("alpha.mods.button.from_save"),text):
            self.edited(self.service.apply_order(self.mods,order))
            self.say("alpha.mods.save_done",count=len(order.matched),missing=len(order.missing))
        return result

    def skipped_text(self,skipped):
        lines=[f"{label}: {self.ui('alpha.mods.export_skipped.'+reason)}" for label,reason in skipped]
        return "\n".join(lines[:12])+("\n…" if len(lines)>12 else "")

    def export_guide(self,export):
        lines=[f"{i}. {r.label}" for i,r in enumerate(export.rows,1)]
        text=self.ui("alpha.mods.export_guide").format(profile=self.profile_name(self.service.plans().active),
            order="\n".join(lines),launch=export.launch_file)
        if export.skipped:
            text+="\n\n"+self.ui("alpha.mods.export_left_out")+"\n"+"\n".join(
                f"- {label}: {self.ui('alpha.mods.export_skipped.'+reason)}" for label,reason in export.skipped)
        return text+"\n"

    def export_order(self):
        rows,skipped=self.service.order_rows(self.mods)
        if not rows:
            self.say("alpha.mods.export_refused.nothing_on")
            return None
        title=self.ui("alpha.mods.button.export_order")
        text=self.ui("alpha.mods.export_ask").format(count=len(rows))
        if skipped:
            text+="\n\n"+self.ui("alpha.mods.export_left_out")+"\n"+self.skipped_text(skipped)
        if not confirm(self,title,text):
            return None
        folder=QFileDialog.getExistingDirectory(self,title)
        return self.export_to(folder) if folder else None

    def export_to(self,folder):
        result=self.service.export_order(self.mods,folder,name=self.profile_name(self.service.plans().active),
            guide=self.export_guide,roots=self.roots)
        if result.status is not ResultStatus.OK:
            self.say(result.errors[0].message_key)
        else:
            self.say("alpha.mods.export_done",count=len(result.data.rows),skipped=len(result.data.skipped),folder=result.data.folder)
        return result

    def choose_log(self):
        path,_=QFileDialog.getOpenFileName(self,self.ui("alpha.mods.button.open_log"),"","app.log (*.log *.txt)")
        return self.open_log(path) if path else None

    def open_log(self,path):
        result=self.service.read_log(path)
        self.log=result.data if result.status is ResultStatus.OK else None
        self.show_log()
        if self.log is None:
            self.log_status.setText(self.ui(result.errors[0].message_key))
        return result

    # -- finding actions ------------------------------------------------------
    def finding(self):
        row=self.findings.currentRow()
        return self.found[row] if 0<=row<len(self.found) else None

    def raise_other(self):
        """Put the mod that loses now directly above the one that wins."""
        f=self.finding()
        if f is None or not f.others:
            return None
        profile=self.service.view(self.mods)
        return self.edited(self.service.move(self.mods,f.others[0],profile.index(f.mod_id)),recheck=True)

    def act_move(self,where):
        f=self.finding()
        if f is None:
            return None
        position=0 if where=="top" else len(self.service.view(self.mods).entries)
        return self.edited(self.service.move(self.mods,f.mod_id,position),recheck=True)

    def turn_off_other(self):
        f=self.finding()
        return self.edited(self.service.set_enabled(self.mods,(f.others[0],),False),recheck=True) if f is not None and f.others else None

    def merge(self,ids):
        """Open the merge screen with these mods, highest first."""
        if not ids:
            self.say("alpha.mods.nothing_on")
            return None
        if len(ids)>MAX_MODS:
            self.say("alpha.mods.too_many_to_merge",count=len(ids),most=MAX_MODS)
            return None
        # Eight characters keep 32 mods inside the address length limit; the merge screen refuses a tie.
        return self.shell.open_address(Address(BUILDER_ROUTE,(("mods",".".join(str(i)[:8] for i in ids)),)).format())

    def merge_finding(self):
        """The mods of the problem. A patch that lost its mods is built again from all enabled ones."""
        f=self.finding()
        if f is None:
            return None
        order=self.enabled()
        return self.merge(order if f.rule_id=="P02" else tuple(i for i in order if i==f.mod_id or i in f.others))

    def convert_finding(self):
        """A copy of this mod for Black Reliquary, in its own screen."""
        f=self.finding()
        return self.shell.open_address(f"dd1://{CONVERT_ROUTE}?mod={f.mod_id}") if f is not None else None

    def dll_finding(self):
        """The DLLs of this mod in their own screen."""
        f=self.finding()
        return self.shell.open_address(f"dd1://{DLL_ROUTE}?mod={f.mod_id}") if f is not None else None

    # -- presentation -------------------------------------------------------
    def render(self):
        plans=self.service.plans()
        with QSignalBlocker(self.profile):
            self.profile.clear()
            for p in plans.profiles:
                self.profile.addItem(self.profile_name(p.name),p.name)
            self.profile.setCurrentIndex(self.profile.findData(plans.active))
        self.show_mods()
        self.show_findings()
        self.show_log()

    def contents(self,mod):
        return ", ".join(f"{self.ui('alpha.mods.content.'+k)} {n}" for k,n in mod.contents)

    def problem_text(self,source_id):
        """Worst severity and number of problems in the last check, information left out."""
        if self.report is None or source_id not in self.report.order:
            return ""
        levels=[RULE_BY_ID[f.rule_id].severity for f in self.report.findings if f.mod_id==source_id or source_id in f.others]
        levels=[v for v in levels if v>0]
        text=f"{self.severity(max(levels))} · {len(levels)}" if levels else self.ui("alpha.mods.no_problem")
        return "("+text+")" if self.report_stale else text

    def show_mods(self):
        current=self.selected()
        by_id={m.source_id:m for m in self.mods}
        text=self.search.text().strip().casefold()
        profile=self.service.view(self.mods)
        rows=[]
        for position,entry in enumerate(profile.entries,1):
            mod=by_id.get(entry.source_id)
            words=(entry.label,)+((mod.folder,mod.published_id or "",*mod.tags) if mod is not None else ())
            if not text or any(text in w.casefold() for w in words):
                rows.append((position,entry,mod))
        self.shown=tuple(e for _,e,_ in rows)
        with QSignalBlocker(self.table):
            self.table.setRowCount(len(rows))
            for row,(position,entry,mod) in enumerate(rows):
                missing=self.loaded and (mod is None or not mod.ready)
                values=(str(position),entry.label+(" — "+self.ui("alpha.mods.missing") if missing else ""),
                    self.ui(SOURCE_KEYS[mod.source_type]) if mod is not None else "",(mod.version or "") if mod is not None else "",
                    self.contents(mod) if mod is not None else "",", ".join(mod.tags) if mod is not None else "",
                    self.problem_text(entry.source_id))
                for column,value in enumerate(values):
                    item=QTableWidgetItem(value)
                    item.setToolTip(value)
                    if column==1:
                        item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
                        item.setCheckState(Qt.CheckState.Checked if entry.enabled else Qt.CheckState.Unchecked)
                    self.table.setItem(row,column,item)
            for column,width in ((0,50),(2,130),(3,60),(4,200),(5,130),(6,110)):
                if self.table.property("sized") is None:
                    self.table.setColumnWidth(column,max(width,self.table.horizontalHeader().sectionSizeHint(column)))
            self.table.setProperty("sized",True)
            if current is not None:
                self.select(current.source_id)
        self.buttons["drop_missing"].setVisible(self.loaded and any(e.source_id not in by_id for e in profile.entries))
        self.buttons["merge_enabled"].setVisible(self.supported(BUILDER_ROUTE))
        self.show_mod()

    def show_mod(self):
        entry=self.selected()
        mod=next((m for m in self.mods if entry is not None and m.source_id==entry.source_id),None)
        for name in ("top","up","down","bottom"):
            self.buttons[name].setEnabled(entry is not None)
        if entry is None:
            self.mod_detail.setText(self.ui("alpha.mods.order_help"))
        elif mod is None or not mod.ready:
            self.mod_detail.setText(self.ui("alpha.mods.missing_help"))
        else:
            self.mod_detail.setText(self.ui("alpha.mods.detail").format(folder=mod.folder,published=mod.published_id or "—",
                language=mod.language or "—",files=mod.files,data=mod.data_files))

    def show_findings(self):
        current=self.finding()
        key=(current.rule_id,current.mod_id,current.others) if current is not None else None
        report=self.report
        if report is None:
            self.found=()
            self.summary.setText(self.ui("alpha.mods.not_checked"))
        else:
            least={"serious":3,"problems":1,"all":0}[self.filter.currentData() or "problems"]
            self.found=tuple(f for f in report.findings if RULE_BY_ID[f.rule_id].severity>=least)
            counts=dict(report.counts)
            lines=[self.ui("alpha.mods.summary").format(count=len(report.order),serious=counts.get(3,0),warning=counts.get(2,0),
                caution=counts.get(1,0),info=counts.get(0,0))]
            if self.report_stale:
                lines.append(self.ui("alpha.mods.changed"))
            if not report.base_ready:
                lines.append(self.ui("alpha.mods.no_base"))
            if report.skipped:
                lines.append(self.ui("alpha.mods.skipped").format(names=", ".join(report.name_of(i) for i in report.skipped)))
            if report.unreadable:
                lines.append(self.ui("alpha.mods.unreadable").format(names=", ".join(f"{report.name_of(i)} {n}" for i,n in report.unreadable)))
            self.summary.setText("\n".join(lines))
        with QSignalBlocker(self.findings):
            self.findings.setRowCount(len(self.found))
            for row,f in enumerate(self.found):
                values=(self.severity(RULE_BY_ID[f.rule_id].severity),self.rule_text(f.rule_id)[0],report.name_of(f.mod_id),
                    ", ".join(report.name_of(i) for i in f.others),str(f.count))
                for column,value in enumerate(values):
                    item=QTableWidgetItem(value)
                    item.setToolTip(value)
                    self.findings.setItem(row,column,item)
            for column,width in ((0,70),(2,200),(3,220),(4,60)):
                if self.findings.property("sized") is None:
                    self.findings.setColumnWidth(column,width)
            self.findings.setProperty("sized",True)
            self.fit_headers(self.findings)
            again=next((i for i,f in enumerate(self.found) if (f.rule_id,f.mod_id,f.others)==key),0 if self.found else -1)
            if again>=0:
                self.findings.selectRow(again)
        self.show_finding()

    def supported(self,route):
        return self.shell.state.service.resolve_menu(route).supported

    def show_finding(self):
        f=self.finding()
        rule=f.rule_id if f is not None else None
        live=f is not None and not self.report_stale
        other=self.report.name_of(f.others[0]) if f is not None and f.others else ""
        visible={"raise_other":live and rule in RAISE_OTHER and bool(other),"to_top":live and rule=="P01",
            "to_bottom":live and rule in ("C06","T02"),"turn_off_other":live and rule in ("L05","C07") and bool(other),
            "open_builder":f is not None and rule in MERGE and self.supported(BUILDER_ROUTE),
            "open_convert":f is not None and rule=="L09" and self.supported(CONVERT_ROUTE),
            "open_dll":f is not None and rule in ("L04","L08") and self.supported(DLL_ROUTE),
            "open_translation":f is not None and rule=="E07" and self.supported(TRANSLATION_ROUTE)}
        for name,shown in visible.items():
            self.buttons[name].setVisible(shown)
        for name in ("raise_other","turn_off_other"):
            self.buttons[name].setText(self.ui("alpha.mods.button."+name).format(name=other))
            self.buttons[name].setAccessibleName(self.buttons[name].text())
        if f is None:
            self.explain.setText(self.ui("alpha.mods.nothing_found") if self.report is not None else "")
            self.places.clear()
            return
        name,meaning,fix=self.rule_text(rule)
        evidence=self.ui("alpha.mods.evidence."+RULE_BY_ID[rule].evidence.lower())
        self.explain.setText(f"{name}\n{meaning}\n→ {fix}\n{evidence}")
        lines=[path+(" · "+detail if detail else "") for path,detail in f.places]
        if f.count>len(f.places):
            lines.append(self.ui("alpha.mods.more").format(count=f.count-len(f.places)))
        self.places.setPlainText("\n".join(lines))

    def show_log(self):
        log=self.log
        self.log_table.setRowCount(len(log.lines) if log is not None else 0)
        if log is None:
            self.log_status.setText(self.ui("alpha.mods.log_none"))
            return
        self.log_status.setText(self.ui("alpha.mods.log_summary").format(file=log.file_name,problems=log.problems,linked=log.linked))
        found={f.rule_id for f in self.report.findings} if self.report is not None else set()
        for row,line in enumerate(log.lines):
            rule=RULE_BY_ID[line.rule_id] if line.rule_id is not None else None
            if rule is None:
                checked=""
            elif rule.method!="STATIC" or self.report is None:
                checked=self.ui("alpha.mods.log_only")
            else:
                checked=self.ui("alpha.mods.log_same" if line.rule_id in found else "alpha.mods.log_new")
            values=(self.rule_text(line.rule_id)[0] if rule is not None else self.ui("alpha.mods.log_other"),str(line.count),checked,
                ", ".join(line.samples))
            for column,value in enumerate(values):
                item=QTableWidgetItem(value[:300])
                item.setToolTip((self.rule_text(line.rule_id)[1]+"\n→ "+self.rule_text(line.rule_id)[2]) if rule is not None else value)
                self.log_table.setItem(row,column,item)
        if self.log_table.property("sized") is None:
            for column,width in ((0,230),(1,60),(2,170)):
                self.log_table.setColumnWidth(column,width)
            self.log_table.setProperty("sized",True)
            self.fit_headers(self.log_table)
