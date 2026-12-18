"""P02 transient Build selection; all identity/rule decisions belong to A06."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QLineEdit,QPlainTextEdit,QTabWidget
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.hero_build import BuildSelection,BuildSnapshot
from dd_viewer.shared.models.hero_list import HeroCandidateItem

class HeroBuildPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.active=False
        self.task_id=None
        self.operation=None
        self.expected=None
        self.page=None
        self.snapshot=None
        self.stale=True
        self.picker_stale=True
        self.generation=0
        self.request_conditions=None
        self.loaded_language=None
        self.message=""
        layout=QVBoxLayout(self)
        row=QHBoxLayout()
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.source=QComboBox()
        self.load=QPushButton()
        self.next=QPushButton()
        self.heroes=QComboBox()
        self.open=QPushButton()
        for w in (self.search,self.source,self.load,self.next,self.heroes,self.open):row.addWidget(w)
        layout.addLayout(row)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        row=QHBoxLayout()
        self.mode=QComboBox()
        self.mode.addItem("Base","BASE")
        self.mode.addItem("User preview","USER_PREVIEW")
        self.mode.addItem("Save — BLOCKED_A06","SAVE")
        self.mode.model().item(2).setEnabled(False)
        self.weapon=QComboBox()
        self.armour=QComboBox()
        self.skill=QComboBox()
        self.preview=QPushButton()
        self.reset=QPushButton()
        for w in (self.mode,self.weapon,self.armour,self.skill,self.preview,self.reset):row.addWidget(w)
        layout.addLayout(row)
        self.tabs=QTabWidget()
        self.panes={}
        for name in ("Base stats","Selected equipment","Skill","Final / validation"):
            w=QPlainTextEdit()
            w.setReadOnly(True)
            self.panes[name]=w
            self.tabs.addTab(w,name)
        layout.addWidget(self.tabs)
        row=QHBoxLayout()
        self.pending_buttons=[]
        for name in ("Trinkets / Sets","Quirks / Disease","Direct override","Save / Share","Compare","Send to Viewer"):
            w=QPushButton(name)
            w.setEnabled(False)
            w.setToolTip("Pending verified rules or app Build persistence contract")
            self.pending_buttons.append(w)
            row.addWidget(w)
        layout.addLayout(row)
        self.load.clicked.connect(lambda:self.load_heroes(None))
        self.next.clicked.connect(lambda:self.load_heroes(self.page.next_cursor if self.page else None))
        self.search.returnPressed.connect(lambda:self.load_heroes(None))
        self.search.textChanged.connect(self.invalidate_picker)
        self.source.currentIndexChanged.connect(self.source_changed)
        self.heroes.currentIndexChanged.connect(self.update_buttons)
        self.open.clicked.connect(self.open_selected)
        self.mode.currentIndexChanged.connect(self.update_buttons)
        for w in (self.weapon,self.armour,self.skill):w.currentIndexChanged.connect(self.update_buttons)
        self.preview.clicked.connect(self.preview_selection)
        self.reset.clicked.connect(self.reset_base)
        bridge.event.connect(self.update_buttons)
        bridge.completed.connect(self.completed)
        self.translate()
        self.hide()

    def t(self,ko,en):return self.shell.tr_pair(ko,en)
    def language(self):return self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language
    def conditions(self):return self.search.text(),self.source.currentData(),self.language()

    def translate(self):
        if self.loaded_language is not None and self.loaded_language!=self.language():
            self.invalidate("Language changed; reload exact class")
        old=self.source.currentData()
        self.source.blockSignals(True)
        self.source.clear()
        self.source.addItem(self.t("전체 출처","All sources"),None)
        for s in SOURCE_TYPES:self.source.addItem(s.value,s.value)
        self.source.setCurrentIndex(max(0,self.source.findData(old)))
        self.source.blockSignals(False)
        self.load.setText(self.t("영웅 목록","Load heroes"))
        self.next.setText(self.t("다음","Next"))
        self.open.setText(self.t("선택 조회","Open selected"))
        self.preview.setText(self.t("가상 선택 적용","Preview selection"))
        self.reset.setText(self.t("기본값 복귀","Reset base"))
        self.update_buttons()

    def show_route(self,route):
        self.active=route=="hero.build"
        self.setVisible(self.active)
        if not self.active and self.task_id is not None:self.bridge.cancel(self.task_id)
        self.update_buttons()

    def invalidate_picker(self,*_):
        self.picker_stale=True
        self.update_buttons()

    def source_changed(self,*_):
        self.invalidate("Source changed; reload exact class")

    def invalidate(self,reason):
        self.stale=self.picker_stale=True
        self.snapshot=None
        self.message=reason
        for pane in self.panes.values():pane.clear()
        for w in (self.weapon,self.armour,self.skill):
            w.blockSignals(True)
            w.clear()
            w.blockSignals(False)
        self.update_buttons()

    def update_buttons(self,*_):
        ready=self.active and self.task_id is None and self.bridge.accepting
        valid=ready and self.snapshot is not None and not self.stale
        self.load.setEnabled(ready)
        self.next.setEnabled(ready and not self.picker_stale and self.page is not None and self.page.next_cursor is not None)
        self.open.setEnabled(ready and not self.picker_stale and self.heroes.currentData() is not None)
        for w in (self.search,self.source,self.heroes):w.setEnabled(ready)
        self.mode.setEnabled(valid)
        user=valid and self.mode.currentData()=="USER_PREVIEW"
        for w in (self.weapon,self.armour,self.skill,self.preview):w.setEnabled(user)
        self.reset.setEnabled(valid)
        pending=False
        if valid:
            sel=self.snapshot.selection
            pending=(self.mode.currentData()!=self.snapshot.mode or
                (self.weapon.currentData(),self.armour.currentData(),self.skill.currentData())!=(sel.weapon,sel.armour,sel.skill))
        self.note.setText(self.t("원본 읽기 전용 · 가상 선택 미리보기 · 실제 계산/저장/Save 차단",
            "READ ONLY original · virtual selection preview · calculation/save blocked")+
            (" | unapplied selection" if pending else "")+(" | "+self.message if self.message else ""))

    def submit(self,command,op):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        try:self.task_id=self.bridge.submit(command).operation_id
        except (ValueError,TypeError):
            self.message="request rejected"
            self.update_buttons()
            return
        self.operation=op
        self.request_conditions=self.conditions()
        self.update_buttons()

    def load_heroes(self,cursor):
        s=self.source.currentData()
        types=SOURCE_TYPES if s is None else tuple(t for t in SOURCE_TYPES if t.value==s)
        self.picker_stale=True
        self.submit(ReadCommand(R.VIEW_LIST,query=Query("hero_list",self.language(),text=self.search.text(),
            page_request=PageRequest(24,cursor)),source_types=types),"list")

    def open_selected(self):
        if self.open.isEnabled():self.open_exact(self.heroes.currentData(),self.page.index_revision)

    def open_exact(self,ref,revision,selection=None):
        if not self.active or not self.bridge.accepting or self.task_id is not None:return
        if self.snapshot is not None and self.snapshot.hero_ref!=ref:
            self.invalidate('Loading different exact class')
        self.expected=(ref,revision,selection)
        self.message='Loading exact Build snapshot'
        self.stale=True
        self.submit(ReadCommand(R.HERO_BUILD,record_ref=ref,expected_index_revision=revision,
            hero_language=self.language(),source_types=(ref.source,),build_selection=selection),"build")

    def preview_selection(self):
        if self.preview.isEnabled():
            self.generation+=1
            self.open_exact(self.snapshot.hero_ref,self.snapshot.index_revision,
                BuildSelection(self.generation,self.weapon.currentData(),self.armour.currentData(),self.skill.currentData()))

    def reset_base(self):
        if self.reset.isEnabled():self.open_exact(self.snapshot.hero_ref,self.snapshot.index_revision)

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.page is not None or self.snapshot is not None:self.invalidate("Other task completed; reload")
            return
        self.task_id=None
        op,self.operation=self.operation,None
        if not self.active or self.request_conditions[2]!=self.language():
            self.invalidate("Selection no longer current")
            return
        self.loaded_language=self.language()
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
            self.invalidate(result.errors[0].message_key if result.errors else result.status.value)
            return
        if op=="list" and isinstance(result.data,Page) and all(isinstance(x,HeroCandidateItem) for x in result.data.items):
            if self.snapshot is not None and self.snapshot.index_revision!=result.data.index_revision:
                self.invalidate('Index changed; reload exact class')
            self.page=result.data
            self.heroes.clear()
            self.heroes.addItem("Select hero",None)
            for item in self.page.items:
                if item.record_ref is not None and not item.candidate.stale:
                    self.heroes.addItem(f"{item.display_name or item.record_ref.data_id} | {item.record_ref.source_id}",item.record_ref)
            self.picker_stale=self.request_conditions!=self.conditions()
            self.message="Candidates: "+str(len(self.page.items))
        elif op=="build" and isinstance(result.data,BuildSnapshot):
            v=result.data
            ref,revision,selection=self.expected
            if (v.hero_ref,v.index_revision)!=(ref,revision) or (selection is not None and v.selection!=selection):
                self.invalidate("Mismatched build snapshot")
                return
            self.snapshot=v
            self.stale=False
            loc=v.localization
            name=loc.entries[0].text if loc.status.value=='OK' and len(loc.entries)==1 else ref.data_id
            self.message=f"{v.mode} | {name} | {ref.data_id} | {ref.source_id} | index {revision}"
            self.present()
        else:self.invalidate("Unexpected response")
        self.update_buttons()

    def present(self):
        v=self.snapshot
        for w in (self.mode,self.weapon,self.armour,self.skill):w.blockSignals(True)
        self.mode.setCurrentIndex(self.mode.findData(v.mode))
        for w in (self.weapon,self.armour,self.skill):
            w.clear()
            w.addItem("Unknown / not selected",None)
        for opt in v.equipment:
            w=self.weapon if opt.ref.entity_type=="weapon" else self.armour
            w.addItem(opt.ref.data_id,opt.ref)
        for skill in v.skills:
            for level in skill.levels:
                if level.record_ref is not None:
                    self.skill.addItem(f"{skill.kind} | {skill.data_id} | level {level.level}",level.record_ref)
        for w,ref in ((self.weapon,v.selection.weapon),(self.armour,v.selection.armour),(self.skill,v.selection.skill)):
            w.setCurrentIndex(max(0,w.findData(ref)))
        for w in (self.mode,self.weapon,self.armour,self.skill):w.blockSignals(False)
        rows=["Rank-zero source observations (not final stats)"]
        rows.extend(f"{label}: {' / '.join(vals) or 'UNKNOWN'} | {field} | {unit} | {status}" for label,field,vals,unit,status in v.base_stat_fields)
        self.panes["Base stats"].setPlainText("\n".join(rows))
        rows=["Selected raw equipment; not applied to final values"]
        for opt in v.equipment:
            if opt.ref not in (v.selection.weapon,v.selection.armour):continue
            rows.append(f"{opt.ref.data_id} | {opt.ref.record_id} | {opt.file_ref.path}:{opt.line}")
            rows.extend(f".{value.name}: {' / '.join(t.raw for field in value.fields for t in field.values) or '—'} | {value.status}" for value in opt.values)
        self.panes["Selected equipment"].setPlainText("\n".join(rows))
        rows=["Single selected skill inspection, not a validated equipped loadout"]
        for skill in v.skills:
            for level in skill.levels:
                if level.record_ref is None or level.record_ref!=v.selection.skill:continue
                rows.append(f"{skill.data_id} | level {level.level} | {level.record_ref.record_id}")
                for key,obs in (('Launch',level.launch),('Target',level.target)):
                    rows.append(f'{key}: {obs.status} | {obs.ranks} | {obs.faction} | {obs.selection}')
                rows.extend(f".{field.name} {' '.join(t.raw for t in field.values)}" for field in level.node.fields)
                rows.extend(f"{e.edge.target_data_id}: {e.edge.resolution.value}" for e in level.effects)
        self.panes["Skill"].setPlainText("\n".join(rows))
        self.panes["Final / validation"].setPlainText("Final stats: UNKNOWN\nExecution: BLOCKED\n"+"\n".join(v.blockers))
