"""P02 transient Build selection; all identity/rule decisions belong to A06."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QShortcut,QKeySequence
import html
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QLineEdit,QPlainTextEdit,QTabWidget,QCheckBox,QListWidget,QListWidgetItem,QTableWidget,QTableWidgetItem,QHeaderView,QSpinBox
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus,RecordSnapshot
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.hero_build import BuildSelection,BuildSnapshot,StatOverride,STAT_SLOTS
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.models.build_library import BuildReferenceCheck,BuildRecord
from dd_viewer.shared.models.build_comparison import BuildComparisonRequest,BuildComparison
from dd_viewer.shared.models.hero_viewer import StaticHeroViewer
from dd_viewer.frontend.app.build_library_panel import BuildLibraryPanel
from dd_viewer.frontend.app.hero_mechanic_text import mechanic_lines
from dd_viewer.frontend.app.viewer_preview import declaration_text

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
        self.mod_page=None
        self.mod_conditions=None
        self.mod_detail_ref=None
        self.comparison=None
        self.compare_request=None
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
        self.resolve_level=QSpinBox()
        self.resolve_level.setRange(-1,999999)
        self.resolve_level.setSpecialValueText("Resolve unknown")
        self.resolve_level.setPrefix("Resolve: ")
        self.resolve_level.setValue(-1)
        self.resolve_level.setToolTip("Virtual input only; no XP or automatic rank assignment")
        self.weapon=QComboBox()
        self.armour=QComboBox()
        self.skill=QComboBox()
        self.preview=QPushButton()
        self.reset=QPushButton()
        for w in (self.mode,self.resolve_level,self.weapon,self.armour,self.skill,self.preview,self.reset):row.addWidget(w)
        layout.addLayout(row)
        extra=QHBoxLayout()
        self.add_skill=QPushButton("Add selected skill")
        self.remove_skill=QPushButton("Remove selected")
        self.extra_skills=QListWidget()
        self.extra_skills.setMaximumHeight(95)
        extra.addWidget(QLabel("Additional skills"))
        extra.addWidget(self.extra_skills,1)
        extra.addWidget(self.add_skill)
        extra.addWidget(self.remove_skill)
        layout.addLayout(extra)
        self.direct=QCheckBox("Direct input mode (not calculated)")
        self.clear_direct=QPushButton("Clear direct inputs / normal mode")
        direct_row=QHBoxLayout()
        direct_row.addWidget(self.direct)
        direct_row.addWidget(self.clear_direct)
        layout.addLayout(direct_row)
        self.tabs=QTabWidget()
        self.panes={}
        for name in ("Base stats","Selected equipment","Skill","Effects","Final / validation"):
            w=QPlainTextEdit()
            w.setReadOnly(True)
            self.panes[name]=w
            self.tabs.addTab(w,name)
        self.stat_table=QTableWidget(len(STAT_SLOTS),5)
        self.stat_table.setHorizontalHeaderLabels(["Stat / unit","Base raw","Selected equipment raw","Normal calculated","Direct input"])
        self.stat_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.override_inputs={}
        for row,(name,unit) in enumerate(STAT_SLOTS):
            for column,value in enumerate((name+" / "+unit,"UNKNOWN","—","UNKNOWN")):
                item=QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.stat_table.setItem(row,column,item)
            field=QLineEdit()
            field.setMaxLength(49 if unit=="range" else 24)
            field.setPlaceholderText("min max" if unit=="range" else ("percentage points" if unit=="percent" else "integer"))
            self.stat_table.setCellWidget(row,4,field)
            self.override_inputs[name]=field
        self.tabs.insertTab(0,self.stat_table,"Stats / Resistances 8+8")
        modifiers=QWidget()
        mod_layout=QVBoxLayout(modifiers)
        mod_row=QHBoxLayout()
        self.mod_kind=QComboBox()
        for kind in ("trinket","trinket_set","quirk","disease","effect","buff"):self.mod_kind.addItem(kind,kind)
        self.mod_search=QLineEdit()
        self.mod_search.setMaxLength(256)
        self.mod_search.setPlaceholderText("DataID search — all registered source types")
        self.mod_load=QPushButton("Load candidates")
        self.mod_next=QPushButton("Next")
        self.mod_choices=QComboBox()
        self.mod_add=QPushButton("Select for preview")
        for w in (self.mod_kind,self.mod_search,self.mod_load,self.mod_next,self.mod_choices,self.mod_add):mod_row.addWidget(w)
        mod_layout.addLayout(mod_row)
        self.mod_selected=QListWidget()
        self.mod_selected.setMaximumHeight(100)
        mod_layout.addWidget(self.mod_selected)
        self.mod_remove=QPushButton("Remove selected")
        mod_layout.addWidget(self.mod_remove)
        self.mod_info=QPlainTextEdit()
        self.mod_info.setReadOnly(True)
        mod_layout.addWidget(self.mod_info,1)
        detail_row=QHBoxLayout()
        self.mod_links=QComboBox()
        self.mod_open=QPushButton("Inspect exact candidate / relation")
        detail_row.addWidget(self.mod_links,1)
        detail_row.addWidget(self.mod_open)
        mod_layout.addLayout(detail_row)
        self.mod_detail=QPlainTextEdit()
        self.mod_detail.setReadOnly(True)
        mod_layout.addWidget(self.mod_detail,1)
        self.tabs.addTab(modifiers,"Trinkets / Sets / Quirks / Effects")
        upgrades=QWidget()
        upgrade_layout=QVBoxLayout(upgrades)
        self.upgrade_info=QPlainTextEdit()
        self.upgrade_info.setReadOnly(True)
        upgrade_layout.addWidget(self.upgrade_info,1)
        row=QHBoxLayout()
        self.upgrade_links=QComboBox()
        self.upgrade_open=QPushButton("Read exact tree / requirement")
        self.description_hover=QCheckBox("Hover description")
        self.description_hover.setChecked(True)
        self.description_click=QPushButton("Detailed description")
        self.description_pin=QCheckBox("Pin description")
        for w in (self.upgrade_links,self.upgrade_open,self.description_hover,self.description_click,self.description_pin):row.addWidget(w)
        upgrade_layout.addLayout(row)
        self.upgrade_detail=QPlainTextEdit()
        self.upgrade_detail.setReadOnly(True)
        self.upgrade_detail.hide()
        upgrade_layout.addWidget(self.upgrade_detail,1)
        self.tabs.addTab(upgrades,"Upgrade / Buildings")
        self.mechanic_page=QWidget()
        mech_layout=QVBoxLayout(self.mechanic_page)
        self.mechanic_mode=QComboBox()
        self.mechanic_mode.addItem("No virtual mode selected",None)
        mech_layout.addWidget(self.mechanic_mode)
        self.mechanic_text=QPlainTextEdit()
        self.mechanic_text.setReadOnly(True)
        mech_layout.addWidget(self.mechanic_text,1)
        self.tabs.addTab(self.mechanic_page,"Special mechanisms")
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic_page),False)
        self.library=BuildLibraryPanel(self,shell.settings_service)
        self.tabs.addTab(self.library,"Roles / Tags / Session Builds")
        compare_page=QWidget()
        compare_layout=QVBoxLayout(compare_page)
        compare_row=QHBoxLayout()
        self.compare_left=QComboBox()
        self.compare_right=QComboBox()
        self.compare=QPushButton("Compare current definitions")
        for w in (self.compare_left,self.compare_right,self.compare):compare_row.addWidget(w,1)
        compare_layout.addLayout(compare_row)
        self.compare_note=QLabel("Exact same hero and current index only; unknown final values are not equal.")
        self.compare_note.setWordWrap(True)
        compare_layout.addWidget(self.compare_note)
        self.compare_table=QTableWidget(0,5)
        self.compare_table.setHorizontalHeaderLabels(["Category","Field / ref","Left","Right","Difference"])
        self.compare_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        compare_layout.addWidget(self.compare_table,1)
        self.tabs.addTab(compare_page,"Compare builds")
        layout.addWidget(self.tabs)
        row=QHBoxLayout()
        self.pending_buttons=[]
        for name in ("Share file — BLOCKED_A01",):
            w=QPushButton(name)
            w.setEnabled(False)
            w.setToolTip("Pending verified rules or app Build persistence contract")
            self.pending_buttons.append(w)
            row.addWidget(w)
        self.send_viewer=QPushButton("Send applied snapshot to Viewer")
        row.addWidget(self.send_viewer)
        layout.addLayout(row)
        self.compare_left.currentIndexChanged.connect(self.clear_comparison)
        self.compare_right.currentIndexChanged.connect(self.clear_comparison)
        self.compare.clicked.connect(self.compare_selected)
        self.send_viewer.clicked.connect(self.handoff)
        self.load.clicked.connect(lambda:self.load_heroes(None))
        self.next.clicked.connect(lambda:self.load_heroes(self.page.next_cursor if self.page else None))
        self.search.returnPressed.connect(lambda:self.load_heroes(None))
        self.search.textChanged.connect(self.invalidate_picker)
        self.source.currentIndexChanged.connect(self.source_changed)
        self.heroes.currentIndexChanged.connect(self.update_buttons)
        self.open.clicked.connect(self.open_selected)
        self.mode.currentIndexChanged.connect(self.update_buttons)
        for w in (self.weapon,self.armour,self.skill):w.currentIndexChanged.connect(self.update_buttons)
        self.add_skill.clicked.connect(self.add_extra)
        self.remove_skill.clicked.connect(self.remove_extra)
        self.extra_skills.itemSelectionChanged.connect(self.update_buttons)
        self.direct.toggled.connect(self.update_buttons)
        self.clear_direct.clicked.connect(self.reset_direct)
        for field in self.override_inputs.values():field.textChanged.connect(self.update_buttons)
        self.mod_kind.currentIndexChanged.connect(self.invalidate_mod_picker)
        self.mod_search.textChanged.connect(self.invalidate_mod_picker)
        self.mod_load.clicked.connect(lambda:self.load_modifiers(None))
        self.mod_next.clicked.connect(lambda:self.load_modifiers(self.mod_page.next_cursor if self.mod_page else None))
        self.mod_choices.currentIndexChanged.connect(self.update_buttons)
        self.mod_selected.itemSelectionChanged.connect(self.update_buttons)
        self.mod_links.currentIndexChanged.connect(self.update_buttons)
        self.mod_add.clicked.connect(self.add_modifier)
        self.mod_remove.clicked.connect(self.remove_modifier)
        self.mod_open.clicked.connect(self.inspect_modifier)
        self.resolve_level.valueChanged.connect(self.update_buttons)
        self.mechanic_mode.currentIndexChanged.connect(self.update_buttons)
        self.upgrade_links.currentIndexChanged.connect(self.upgrade_choice_changed)
        self.upgrade_open.clicked.connect(self.inspect_upgrade)
        self.description_hover.toggled.connect(self.refresh_description_hover)
        self.description_click.clicked.connect(self.toggle_description)
        self.description_pin.toggled.connect(self.pin_description)
        self.description_escape=QShortcut(QKeySequence("Esc"),self)
        self.description_escape.activated.connect(self.close_description)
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
        if self.active:self.library.refresh()
        if not self.active:
            self.close_description()
            if self.task_id is not None:self.bridge.cancel(self.task_id)
        self.update_buttons()

    def invalidate_picker(self,*_):
        self.picker_stale=True
        self.update_buttons()

    def source_changed(self,*_):
        self.invalidate("Source changed; reload exact class")

    def invalidate(self,reason):
        self.stale=self.picker_stale=True
        self.snapshot=None
        self.library.clear_context()
        self.refresh_compare_choices()
        self.message=reason
        for pane in self.panes.values():pane.clear()
        self.extra_skills.clear()
        self.mod_selected.clear()
        self.mod_links.clear()
        self.resolve_level.setValue(-1)
        self.mechanic_mode.clear()
        self.mechanic_text.clear()
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic_page),False)
        self.upgrade_links.clear()
        self.upgrade_info.clear()
        self.upgrade_detail.clear()
        self.close_description()
        self.refresh_description_hover()
        self.mod_info.clear()
        self.mod_detail.clear()
        self.invalidate_mod_picker()
        self.direct.setChecked(False)
        for row,(name,_) in enumerate(STAT_SLOTS):
            for col in (1,2,3):self.stat_table.item(row,col).setText('UNKNOWN')
            self.override_inputs[name].clear()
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
        self.resolve_level.setEnabled(user)
        report=self.snapshot.mechanics if valid else None
        self.mechanic_mode.setEnabled(bool(user and report is not None and report.mode_selection_supported))
        self.upgrade_links.setEnabled(valid)
        self.upgrade_open.setEnabled(valid and self.upgrade_links.currentData() is not None)
        self.description_click.setEnabled(valid)
        self.description_pin.setEnabled(valid)
        self.description_hover.setEnabled(valid)
        self.extra_skills.setEnabled(user)
        self.add_skill.setEnabled(user and self.skill.currentData() is not None and self.extra_skills.count()<127)
        self.remove_skill.setEnabled(user and self.extra_skills.currentRow()>=0)
        self.direct.setEnabled(user)
        for w in (self.mod_kind,self.mod_search,self.mod_load,self.mod_choices,self.mod_selected,self.mod_links):w.setEnabled(valid)
        current=self.mod_choices.currentData()
        mod_current=valid and self.mod_page is not None and self.mod_conditions==self.mod_query() and self.mod_page.index_revision==self.snapshot.index_revision
        self.mod_next.setEnabled(mod_current and self.mod_page.next_cursor is not None)
        self.mod_add.setEnabled(user and mod_current and current is not None and current.entity_type!="trinket_set"
            and current not in self.mod_refs() and self.mod_selected.count()<128)
        self.mod_remove.setEnabled(user and self.mod_selected.currentRow()>=0)
        self.mod_open.setEnabled(valid and (self.mod_links.currentData() is not None or (mod_current and current is not None)))
        self.clear_direct.setEnabled(user and (self.direct.isChecked() or self.snapshot.selection.direct_mode))
        for field in self.override_inputs.values():field.setEnabled(user and self.direct.isChecked())
        pending=False
        if valid:
            sel=self.snapshot.selection
            pending=(self.mode.currentData()!=self.snapshot.mode or
                (self.weapon.currentData(),self.armour.currentData(),self.skill.currentData(),self.extra_refs(),self.direct.isChecked())!=(sel.weapon,sel.armour,sel.skill,sel.extra_skills,sel.direct_mode)
                or self.mod_refs()!=sel.modifiers or self.virtual_level()!=sel.resolve_level or self.mechanic_mode.currentData()!=sel.mechanic_mode
                or (self.direct.isChecked() and any(self.override_inputs[name].text().strip()!=' '.join(next((o.values for o in sel.overrides if o.name==name),())) for name,_ in STAT_SLOTS)))
        self.library.update_buttons(valid=valid,pending=pending,ready=ready)
        self.send_viewer.setEnabled(bool(valid and not pending and self.shell.hero_viewer_panel is not None))
        for w in (self.compare_left,self.compare_right):w.setEnabled(valid and not pending)
        self.compare.setEnabled(bool(valid and not pending and self.comparison_request() is not None))
        self.note.setText(self.t("원본 읽기 전용 · 가상 선택 미리보기 · 실제 계산/디스크 저장/Save 차단",
            "READ ONLY original · virtual preview · calculation/disk save blocked")+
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
        self.refresh_description_hover()
        self.submit(ReadCommand(R.HERO_BUILD,record_ref=ref,expected_index_revision=revision,
            hero_language=self.language(),source_types=SOURCE_TYPES,build_selection=selection),"build")

    @staticmethod
    def ref_index(combo,ref):
        # QVariant equality for arbitrary Python DTOs is not reliable.
        return next((i for i in range(combo.count()) if combo.itemData(i)==ref),0)

    def virtual_level(self):
        return None if self.resolve_level.value()<0 else self.resolve_level.value()

    def refresh_description_hover(self,*_):
        if self.snapshot is None or self.stale or not self.description_hover.isChecked():
            tip=""
        else:
            lines=self.upgrade_info.toPlainText().splitlines()
            tip="<pre>"+html.escape("\n".join(lines[:12])[:1500])+"</pre>"
        self.upgrade_links.setToolTip(tip)
        self.weapon.setToolTip(tip)
        self.armour.setToolTip(tip)
        self.skill.setToolTip(tip)

    def upgrade_choice_changed(self,*_):
        if not self.description_pin.isChecked():self.close_description()
        self.update_buttons()

    def close_description(self):
        self.description_pin.blockSignals(True)
        self.description_pin.setChecked(False)
        self.description_pin.blockSignals(False)
        self.upgrade_detail.hide()

    def pin_description(self,checked):
        if checked:
            self.upgrade_detail.setPlainText(self.upgrade_info.toPlainText())
            self.upgrade_detail.show()
        else:self.upgrade_detail.hide()

    def toggle_description(self):
        if not self.description_click.isEnabled():return
        if not self.upgrade_detail.isHidden():self.close_description()
        else:
            self.upgrade_detail.setPlainText(self.upgrade_info.toPlainText())
            self.upgrade_detail.show()

    def inspect_upgrade(self):
        if not self.upgrade_open.isEnabled():return
        self.mod_detail_ref=self.upgrade_links.currentData()
        self.submit(ReadCommand(R.DETAIL,record_ref=self.mod_detail_ref,expected_index_revision=self.snapshot.index_revision,
            source_types=(self.mod_detail_ref.source,)),"upgrade_detail")

    def mod_query(self):
        return self.mod_kind.currentData(),self.mod_search.text(),self.language()

    def invalidate_mod_picker(self,*_):
        self.mod_page=None
        self.mod_conditions=None
        self.mod_choices.blockSignals(True)
        self.mod_choices.clear()
        self.mod_choices.blockSignals(False)
        self.update_buttons()

    def load_modifiers(self,cursor):
        if not self.mod_load.isEnabled():return
        self.mod_conditions=self.mod_query()
        kind,term,language=self.mod_conditions
        self.mod_page=None
        self.submit(ReadCommand(R.VIEW_LIST,query=Query(kind,language,text=term,page_request=PageRequest(50,cursor)),
            source_types=SOURCE_TYPES),"modifiers")

    def mod_refs(self):
        return tuple(self.mod_selected.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.mod_selected.count()))

    def append_modifier(self,ref):
        item=QListWidgetItem(f"{ref.entity_type} | {ref.data_id} | {ref.source.value} | {ref.source_id} | {ref.record_id}")
        item.setData(Qt.ItemDataRole.UserRole,ref)
        self.mod_selected.addItem(item)

    def add_modifier(self):
        if not self.mod_add.isEnabled():return
        self.append_modifier(self.mod_choices.currentData())
        self.update_buttons()

    def remove_modifier(self):
        if self.mod_remove.isEnabled():self.mod_selected.takeItem(self.mod_selected.currentRow())
        self.update_buttons()

    def inspect_modifier(self):
        if not self.mod_open.isEnabled():return
        ref=self.mod_links.currentData() or self.mod_choices.currentData()
        self.mod_detail_ref=ref
        self.mod_detail.clear()
        self.submit(ReadCommand(R.DETAIL,record_ref=ref,expected_index_revision=self.snapshot.index_revision,
            source_types=(ref.source,)),"modifier_detail")

    def extra_refs(self):
        return tuple(self.extra_skills.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.extra_skills.count()))

    def add_extra(self):
        ref=self.skill.currentData()
        if not self.add_skill.isEnabled() or ref is None:return
        if any((r.entity_type,r.data_id)==(ref.entity_type,ref.data_id) for r in self.extra_refs()):
            self.message="One selected level per skill identity"
            self.update_buttons()
            return
        item=QListWidgetItem(self.skill.currentText())
        item.setData(Qt.ItemDataRole.UserRole,ref)
        self.extra_skills.addItem(item)
        self.skill.setCurrentIndex(0)
        self.update_buttons()

    def remove_extra(self):
        row=self.extra_skills.currentRow()
        if self.remove_skill.isEnabled() and row>=0:self.extra_skills.takeItem(row)
        self.update_buttons()

    def reset_direct(self):
        if not self.clear_direct.isEnabled():return
        self.direct.setChecked(False)
        for field in self.override_inputs.values():field.clear()
        self.preview_selection()

    def preview_selection(self):
        if self.preview.isEnabled():
            self.generation+=1
            try:
                overrides=tuple(StatOverride(name,tuple(self.override_inputs[name].text().split()))
                    for name,_ in STAT_SLOTS if self.direct.isChecked() and self.override_inputs[name].text().strip())
                selection=BuildSelection(self.generation,self.weapon.currentData(),self.armour.currentData(),
                    self.skill.currentData(),self.extra_refs(),self.direct.isChecked(),overrides,self.mod_refs(),self.virtual_level(),self.mechanic_mode.currentData())
            except ValueError as exc:
                self.message=str(exc)
                self.update_buttons()
                return
            self.open_exact(self.snapshot.hero_ref,self.snapshot.index_revision,selection)

    def refresh_compare_choices(self):
        if not hasattr(self,"compare_left"):return
        for combo,default in ((self.compare_left,"BASE"),(self.compare_right,"CURRENT")):
            old=combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem("Base (current index)","BASE")
            combo.addItem("Current applied configuration","CURRENT")
            if self.snapshot is not None and self.library.library is not None:
                for record in self.library.library.records:
                    if record.draft.hero_ref==self.snapshot.hero_ref:
                        combo.addItem(f"{record.draft.name} | {record.build_id} | r{record.revision}",record)
            pos=next((i for i in range(combo.count()) if combo.itemData(i)==old),None)
            combo.setCurrentIndex(pos if pos is not None else combo.findData(default))
            combo.blockSignals(False)
        self.clear_comparison()

    def clear_comparison(self,*_):
        self.comparison=None
        self.compare_table.setRowCount(0)
        self.compare_note.setText("Exact same hero and current index only; unknown final values are not equal.")
        self.update_buttons()

    def comparison_request(self):
        if self.snapshot is None:return None
        def selected(combo):
            choice=combo.currentData()
            if choice=="BASE":return None
            if choice=="CURRENT":return None if self.snapshot.mode=="BASE" else self.snapshot.selection
            if isinstance(choice,BuildRecord) and choice.draft.hero_ref==self.snapshot.hero_ref:return choice.draft.selection
            raise ValueError("exact comparison choice required")
        try:return BuildComparisonRequest(selected(self.compare_left),selected(self.compare_right))
        except ValueError:return None

    def compare_selected(self):
        if not self.compare.isEnabled():return
        request=self.comparison_request()
        if request is None:return
        self.comparison=None
        self.compare_table.setRowCount(0)
        self.compare_note.setText('Checking current definitions for both selections')
        self.compare_request=request
        v=self.snapshot
        self.submit(ReadCommand(R.HERO_BUILD,record_ref=v.hero_ref,expected_index_revision=v.index_revision,
            hero_language=self.language(),source_types=SOURCE_TYPES,build_compare=request),"compare")

    def present_comparison(self,result):
        self.comparison=result
        self.compare_table.setRowCount(len(result.rows))
        for i,row in enumerate(result.rows):
            for j,value in enumerate((row.category,row.label,row.left,row.right,row.status)):
                item=QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setToolTip(value)
                self.compare_table.setItem(i,j,item)
        self.compare_table.resizeRowsToContents()
        changed=sum(row.status=="CHANGED" for row in result.rows)
        unknown=sum(row.status=="UNKNOWN" for row in result.rows)
        self.compare_note.setText(f"Index {result.index_revision} | {changed} changed evidence/input rows | {unknown} unknown | Execution BLOCKED")

    def handoff(self):
        if self.send_viewer.isEnabled():self.shell.open_build_viewer(self.snapshot)

    def load_saved_build(self,record):
        if not self.active or not self.bridge.accepting or self.task_id is not None:return
        revision=self.snapshot.index_revision if self.snapshot is not None and not self.stale else (self.page.index_revision if self.page is not None and not self.picker_stale else None)
        if revision is None:
            self.library.message.setText("Load a current hero list or exact class first")
            return
        self.library.check_target=record
        self.library.checked=None
        draft=record.draft
        self.submit(ReadCommand(R.HERO_BUILD,record_ref=draft.hero_ref,expected_index_revision=revision,
            hero_language=self.language(),source_types=SOURCE_TYPES,build_selection=draft.selection,build_check=True),"restore_build")

    def reset_base(self):
        if self.reset.isEnabled():self.open_exact(self.snapshot.hero_ref,self.snapshot.index_revision)

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            # Only the exact revalidated handoff response may preserve a hidden Build.
            if (not self.active and isinstance(result.data,StaticHeroViewer) and self.snapshot is not None
                and result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and result.data.build_snapshot==self.snapshot
                and result.revision is not None and result.revision.index_revision==self.snapshot.index_revision):
                return
            if self.page is not None or self.snapshot is not None:self.invalidate("Other task completed; reload")
            return
        self.task_id=None
        op,self.operation=self.operation,None
        if not self.active or self.request_conditions[2]!=self.language():
            self.invalidate("Selection no longer current")
            return
        self.loaded_language=self.language()
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
            if op=="compare" and self.snapshot is not None and result.revision is not None and result.revision.index_revision==self.snapshot.index_revision:
                self.compare_note.setText(result.errors[0].message_key if result.errors else result.status.value)
                self.update_buttons()
                return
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
        elif op=="modifiers" and isinstance(result.data,Page) and all(isinstance(x,RecordSnapshot) for x in result.data.items):
            if self.snapshot is None or result.data.index_revision!=self.snapshot.index_revision or self.mod_conditions!=self.mod_query():
                self.invalidate("Modifier page no longer current")
                return
            self.mod_page=result.data
            self.mod_choices.clear()
            self.mod_choices.addItem("Select exact definition",None)
            for row in self.mod_page.items:
                if not row.metadata["stale"]:
                    ref=row.ref
                    self.mod_choices.addItem(f"{ref.data_id} | {ref.source.value} | {ref.source_id} | {ref.record_id}",ref)
            self.message=f"Modifier page: {len(self.mod_page.items)} / {self.mod_page.total if self.mod_page.total is not None else '?'}"
        elif op in ("modifier_detail","upgrade_detail") and isinstance(result.data,ViewerDetail):
            if (self.snapshot is None or result.data.record.ref!=self.mod_detail_ref or result.revision is None
                or result.revision.index_revision!=self.snapshot.index_revision or result.data.record.metadata["stale"]):
                self.invalidate("Modifier detail no longer current")
                return
            target=self.upgrade_detail if op=="upgrade_detail" else self.mod_detail
            summary=declaration_text(result.data)
            target.setPlainText((summary+"\n\nOriginal file preview (bounded)\n" if summary else f"{self.mod_detail_ref.data_id} | {self.mod_detail_ref.record_id}\n")+
                "\n".join(f"{raw.file_ref.path} | {'TRUNCATED' if raw.truncated else 'FULL'}\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in result.data.raw_files))
            if op=='upgrade_detail':self.upgrade_detail.show()
        elif op=="compare" and isinstance(result.data,BuildComparison):
            v=result.data
            if (self.snapshot is None or v.hero_ref!=self.snapshot.hero_ref or v.index_revision!=self.snapshot.index_revision
                or v.request!=self.compare_request or v.request!=self.comparison_request()):
                self.invalidate("Mismatched comparison")
                return
            self.present_comparison(v)
        elif op=="restore_build" and isinstance(result.data,BuildReferenceCheck):
            check=result.data
            record=self.library.check_target
            if (record is None or check.hero_ref!=record.draft.hero_ref or check.selection!=record.draft.selection
                or result.revision is None or check.index_revision!=result.revision.index_revision):
                self.invalidate("Mismatched saved build response")
                return
            self.library.present_check(record,check)
            if check.snapshot is not None and not check.issues:
                v=check.snapshot
                if v.hero_ref!=check.hero_ref or v.selection!=check.selection or v.index_revision!=check.index_revision:
                    self.invalidate("Mismatched restored build snapshot")
                    return
                self.snapshot=v
                self.expected=(v.hero_ref,v.index_revision,v.selection)
                self.stale=False
                self.generation=max(self.generation,v.selection.generation)
                self.message="Restored session build — rules remain unverified"
                self.present()
            else:
                self.message="Saved build unresolved; original saved inputs retained"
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

    def present_mechanics(self,report):
        self.mechanic_mode.blockSignals(True)
        self.mechanic_mode.clear()
        self.mechanic_mode.addItem("No virtual mode selected",None)
        if report is not None and report.mode_selection_supported:
            for option in report.mode_options:
                self.mechanic_mode.addItem(f"{option.ref.data_id} | {option.ref.record_id}",option.ref)
            self.mechanic_mode.setCurrentIndex(self.ref_index(self.mechanic_mode,report.selected_mode))
        self.mechanic_mode.blockSignals(False)
        self.mechanic_text.setPlainText("\n".join(mechanic_lines(report)))
        visible=report is None or report.discovery_status!="NOT_OBSERVED_IN_SUPPORTED_FIELDS"
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic_page),visible)

    def present(self):
        v=self.snapshot
        self.library.present_context(v)
        self.present_mechanics(v.mechanics)
        self.refresh_compare_choices()
        for w in (self.mode,self.weapon,self.armour,self.skill):w.blockSignals(True)
        self.mode.setCurrentIndex(self.mode.findData(v.mode))
        self.resolve_level.setValue(-1 if v.selection.resolve_level is None else v.selection.resolve_level)
        for w in (self.weapon,self.armour,self.skill):
            w.clear()
            w.addItem("Unknown / not selected",None)
        for opt in v.equipment:
            w=self.weapon if opt.ref.entity_type=="weapon" else self.armour
            w.addItem(f"{opt.ref.data_id} | name suffix {opt.name_suffix if opt.name_suffix is not None else '?'}",opt.ref)
        for skill in v.skills:
            for level in skill.levels:
                if level.record_ref is not None:
                    self.skill.addItem(f"{skill.kind} | {skill.data_id} | level {level.level}",level.record_ref)
        for w,ref in ((self.weapon,v.selection.weapon),(self.armour,v.selection.armour),(self.skill,v.selection.skill)):
            w.setCurrentIndex(self.ref_index(w,ref))
        self.extra_skills.clear()
        for ref in v.selection.extra_skills:
            item=QListWidgetItem(self.skill.itemText(self.ref_index(self.skill,ref)))
            item.setData(Qt.ItemDataRole.UserRole,ref)
            self.extra_skills.addItem(item)
        self.mod_selected.clear()
        for ref in v.selection.modifiers:self.append_modifier(ref)
        self.mod_links.clear()
        self.mod_links.addItem("Candidate or select related record",None)
        self.mod_detail.clear()
        lines=["Virtual selections only — actual active effects UNKNOWN"]
        def link(ref):
            if ref is not None and not any(self.mod_links.itemData(i)==ref for i in range(self.mod_links.count())):
                self.mod_links.addItem(f"{ref.entity_type} | {ref.data_id} | {ref.source_id} | {ref.record_id}",ref)
        def describe_edges(edges):
            for rel in edges:
                edge=rel.edge
                lines.append(f"  {edge.target_type} | {edge.target_data_id} | {edge.resolution.value} | {edge.evidence.file_ref.path}:{edge.evidence.span}")
                link(rel.other_ref)
        for obs in v.modifier_observations:
            lines.append(f"{obs.ref.entity_type} | {obs.ref.data_id} | {obs.ref.source_id} | {obs.ref.record_id}")
            lines.append(f"{obs.status} | {obs.file_ref.path}:{obs.span} | {obs.relation_coverage}")
            lines.extend(obs.conditions)
            link(obs.ref)
            describe_edges(obs.relations)
        for observed in v.set_observations:
            lines.append(f"Set {observed.data_id} | {observed.source_id} | {observed.status} | {len(observed.members)} selected refs")
            link(observed.ref)
            describe_edges(observed.relations)
        self.mod_info.setPlainText("\n".join(lines))
        pinned=self.description_pin.isChecked()
        self.upgrade_links.blockSignals(True)
        self.upgrade_links.clear()
        self.upgrade_links.addItem("Select exact record",None)
        def upgrade_link(ref):
            if ref is not None and not any(self.upgrade_links.itemData(i)==ref for i in range(self.upgrade_links.count())):
                self.upgrade_links.addItem(f"{ref.entity_type} | {ref.data_id} | {ref.source_id} | {ref.record_id}",ref)
        lines=[f"Virtual Resolve level: {v.selection.resolve_level if v.selection.resolve_level is not None else 'UNKNOWN'}",
            "Authored conditions only — not unlock eligibility, effective cost or purchased rank"]
        for obs in v.upgrade_observations:
            lines.append(f"{obs.component.data_id} | {obs.component.record_id} | {obs.info_ref.path}:{obs.line} | code {obs.code!r}")
            lines.append(f"{obs.tree_id} | {obs.status}")
            upgrade_link(obs.tree)
            for req in obs.requirements:
                lines.append(f"  {req.ref.data_id} | authored gold {req.gold if req.gold is not None else 'UNKNOWN'} | prerequisite Resolve {req.minimum_resolve if req.minimum_resolve is not None else 'UNKNOWN'} | {req.level_status}")
                lines.append(f"  {req.file_ref.path}:{req.span} | {req.ref.record_id}")
                lines.extend(f"  {key}: {value!r}" for key,value in req.definition)
                upgrade_link(req.ref)
        for building in v.buildings:
            lines.append(f"{building.role} | {building.status} | cost/recovery/unlock UNKNOWN | {building.evidence_url}")
            for ref in building.tree_refs:upgrade_link(ref)
        self.upgrade_links.blockSignals(False)
        self.upgrade_info.setPlainText("\n".join(lines))
        self.refresh_description_hover()
        if pinned:
            self.upgrade_detail.setPlainText(self.upgrade_info.toPlainText())
            self.upgrade_detail.show()
        else:self.close_description()
        self.direct.setChecked(v.selection.direct_mode)
        for row,stat in enumerate(v.stats):
            source='\n'.join(f"{label}: {' / '.join(vals) if vals else '—'} [{status}]" for label,field,vals,unit,status in stat.base_fields)
            selected='\n'.join(f"{x.ref.data_id} .{x.observation.name}: {' / '.join(t.raw for field in x.observation.fields for t in field.values) or '—'} [{x.observation.status}]" for x in stat.selected_equipment)
            for col,val in ((1,source or 'UNKNOWN'),(2,selected or '—'),(3,'UNKNOWN / '+stat.normal_status)):
                item=self.stat_table.item(row,col)
                item.setText(val)
                item.setToolTip(val)
            self.override_inputs[stat.name].setText(' '.join(stat.direct_values or ()))
        self.stat_table.resizeRowsToContents()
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
        rows=["Selected skill references, not a validated equipped loadout; conditions are raw evidence"]
        for skill in v.skills:
            for level in skill.levels:
                if level.record_ref is None or level.record_ref not in v.selection.skill_refs:continue
                rows.append(f"{skill.data_id} | level {level.level} | {level.record_ref.record_id}")
                for key,obs in (('Launch',level.launch),('Target',level.target)):
                    rows.append(f'{key}: {obs.status} | {obs.ranks} | {obs.faction} | {obs.selection}')
                rows.extend(f".{field.name} {' '.join(t.raw for t in field.values)} | {level.info_ref.path}:{field.line}:{field.column}" for field in level.node.fields)
                rows.extend(f"{e.edge.target_data_id}: {e.edge.resolution.value}" for e in level.effects)
        self.panes["Skill"].setPlainText("\n".join(rows))
        effects=["Active effects: "+v.active_effects_status,"Potential references: "+v.effect_coverage]
        for item in v.potential_effects:
            edge=item.relation.edge
            effects.append(f"{item.skill_ref.data_id} | {item.skill_ref.record_id} → {edge.target_data_id} | {edge.resolution.value} | {item.application_status} | {edge.evidence.file_ref.path}:{edge.evidence.span}")
        self.panes["Effects"].setPlainText("\n".join(effects))
        final=["Final stats: UNKNOWN","Execution: BLOCKED","Calculation mode: "+("DIRECT_INPUT" if v.selection.direct_mode else "NORMAL")]
        final.extend(f"{stat.name}: normal UNKNOWN | direct {' / '.join(stat.direct_values) if stat.direct_values is not None else '—'}" for stat in v.stats)
        self.panes["Final / validation"].setPlainText("\n".join((*final,*v.blockers)))
