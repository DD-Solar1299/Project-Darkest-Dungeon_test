"""P02 transient Build selection; all identity/rule decisions belong to A06."""
from dd_viewer.frontend.ui_language import relabel_choice
from dd_viewer.frontend.components.wrap_row import WrapRow
from dd_viewer.frontend.components.primitives import SegmentChoice,add_exact_picker_rows
from dd_viewer.frontend.components.state import DataState,present_status_badge,TaskProgress
from PySide6.QtCore import Qt
from PySide6.QtGui import QShortcut,QKeySequence
import html
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QLineEdit,QPlainTextEdit,QTabWidget,QCheckBox,QListWidget,QListWidgetItem,QTableWidget,QTableWidgetItem,QHeaderView,QSpinBox,QFileDialog,QMessageBox
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus,RecordSnapshot
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.hero_build import BuildSelection,BuildSnapshot,StatOverride,STAT_SLOTS
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.models.build_library import BuildReferenceCheck,BuildRecord
from dd_viewer.shared.models.build_comparison import BuildComparisonRequest,BuildComparison
from dd_viewer.shared.models.build_share import MATCH_SCOPE,ShareError,SharedBuildMatch,share
from dd_viewer.shared.models.hero_viewer import StaticHeroViewer
from dd_viewer.frontend.app.build_library_panel import BuildLibraryPanel
from dd_viewer.frontend.app.hero_mechanic_text import mechanic_lines
from dd_viewer.frontend.app.viewer_preview import declaration_preview_text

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
        self.exact_details={}
        self.comparison=None
        self.compare_request=None
        layout=QVBoxLayout(self)
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.source=QComboBox()
        self.load=QPushButton()
        self.next=QPushButton()
        self.heroes=QComboBox()
        self.open=QPushButton()
        add_exact_picker_rows(layout,self.search,self.source,self.load,self.next,self.heroes,self.open)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.task_progress=TaskProgress()
        layout.addWidget(self.task_progress)
        row=WrapRow()
        self.mode=SegmentChoice()
        self.mode.addItem(self.shell.ui("field.base"),"BASE")
        self.mode.addItem(self.shell.ui("field.user_preview"),"USER_PREVIEW")
        self.mode.addItem(self.shell.ui("field.save_blocked_a06"),"SAVE")
        self.mode.setTabEnabled(2,False)
        layout.addWidget(self.mode)
        self.resolve_level=QSpinBox()
        self.resolve_level.setRange(-1,999999)
        self.resolve_level.setSpecialValueText("Resolve unknown")
        self.resolve_level.setPrefix("Resolve: ")
        self.resolve_level.setValue(-1)
        self.resolve_level.setToolTip(self.shell.ui("hint.virtual_input_only_no_xp_or_automatic_rank_assignment"))
        self.weapon=QComboBox()
        self.armour=QComboBox()
        self.skill=QComboBox()
        self.preview=QPushButton()
        self.reset=QPushButton()
        for w in (self.resolve_level,self.weapon,self.armour,self.skill,self.preview,self.reset):row.addWidget(w)
        layout.addLayout(row)
        extra=QHBoxLayout()
        self.add_skill=QPushButton("Add selected skill")
        self.remove_skill=QPushButton("Remove selected")
        self.extra_skills=QListWidget()
        self.extra_skills.setMaximumHeight(95)
        self.additional_skills_label=QLabel()
        extra.addWidget(self.additional_skills_label)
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
        self.stat_table.setHorizontalHeaderLabels([self.shell.ui("field.stat_unit"),self.shell.ui("field.base_raw"),self.shell.ui("field.selected_equipment_raw"),self.shell.ui("field.normal_calculated"),self.shell.ui("field.direct_input")])
        self.stat_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.override_inputs={}
        for row,(name,unit) in enumerate(STAT_SLOTS):
            for column,value in enumerate((name+" / "+unit,"UNKNOWN","—","UNKNOWN")):
                item=QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.stat_table.setItem(row,column,item)
            field=QLineEdit()
            field.setMaxLength(49 if unit=="range" else 24)
            field.setPlaceholderText(self.shell.ui("hint.min_max") if unit=="range" else (self.shell.ui("hint.percentage_points") if unit=="percent" else self.shell.ui("alpha.common.integer")))
            self.stat_table.setCellWidget(row,4,field)
            self.override_inputs[name]=field
        self.tabs.insertTab(0,self.stat_table,"Stats / Resistances 8+8")
        modifiers=QWidget()
        mod_layout=QVBoxLayout(modifiers)
        mod_row=WrapRow()
        self.mod_kind=QComboBox()
        for kind in ("trinket","trinket_set","quirk","disease","effect","buff"):self.mod_kind.addItem(kind,kind)
        self.mod_search=QLineEdit()
        self.mod_search.setMaxLength(256)
        self.mod_search.setPlaceholderText(self.shell.ui("hint.data_id_search_all_registered_source_types"))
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
        self.tabs.addTab(modifiers,self.shell.ui("tab.trinkets_sets_quirks_effects"))
        upgrades=QWidget()
        upgrade_layout=QVBoxLayout(upgrades)
        self.upgrade_info=QPlainTextEdit()
        self.upgrade_info.setReadOnly(True)
        upgrade_layout.addWidget(self.upgrade_info,1)
        row=WrapRow()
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
        self.tabs.addTab(upgrades,self.shell.ui("tab.upgrade_buildings"))
        self.mechanic_page=QWidget()
        mech_layout=QVBoxLayout(self.mechanic_page)
        self.mechanic_mode=QComboBox()
        self.mechanic_mode.addItem(self.shell.ui("field.no_virtual_mode_selected"),None)
        mech_layout.addWidget(self.mechanic_mode)
        self.mechanic_text=QPlainTextEdit()
        self.mechanic_text.setReadOnly(True)
        mech_layout.addWidget(self.mechanic_text,1)
        self.tabs.addTab(self.mechanic_page,self.shell.ui("tab.special_mechanisms"))
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic_page),False)
        self.library=BuildLibraryPanel(self,shell.settings_service)
        self.tabs.addTab(self.library,self.shell.ui("tab.roles_tags_session_builds"))
        compare_page=QWidget()
        compare_layout=QVBoxLayout(compare_page)
        compare_row=QHBoxLayout()
        self.compare_left=QComboBox()
        self.compare_right=QComboBox()
        self.compare=QPushButton("Compare current definitions")
        for w in (self.compare_left,self.compare_right,self.compare):compare_row.addWidget(w,1)
        compare_layout.addLayout(compare_row)
        self.compare_note=QLabel()
        self.compare_note_spec=("label.exact_same_hero_and_current_index_only_unknown_final_values_are_not_eq",{})
        self.compare_note.setWordWrap(True)
        compare_layout.addWidget(self.compare_note)
        self.compare_table=QTableWidget(0,5)
        self.compare_table.setHorizontalHeaderLabels([self.shell.ui("field.category"),self.shell.ui("field.field_ref"),self.shell.ui("field.left"),self.shell.ui("field.right"),self.shell.ui("field.difference")])
        self.compare_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.compare_table.horizontalHeader().setMinimumSectionSize(64)
        for col,width in enumerate((110,170,200,200,120)):
            self.compare_table.setColumnWidth(col,width)
        self.compare_table.setWordWrap(True)
        compare_layout.addWidget(self.compare_table,1)
        self.tabs.addTab(compare_page,self.shell.ui("tab.compare_builds"))
        layout.addWidget(self.tabs)
        row=WrapRow()
        self.share_save=QPushButton()
        self.share_save.setObjectName("buildShareSave")
        self.share_open=QPushButton()
        self.share_open.setObjectName("buildShareOpen")
        self.share_job=None
        for w in (self.share_save,self.share_open):row.addWidget(w)
        self.send_viewer=QPushButton("Send applied snapshot to Viewer")
        row.addWidget(self.send_viewer)
        layout.addLayout(row)
        self.compare_left.currentIndexChanged.connect(self.clear_comparison)
        self.compare_right.currentIndexChanged.connect(self.clear_comparison)
        self.compare.clicked.connect(self.compare_selected)
        self.send_viewer.clicked.connect(self.handoff)
        self.share_save.clicked.connect(self.save_share_file)
        self.share_open.clicked.connect(self.open_share_file)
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

    def display_message(self):
        if isinstance(self.message,tuple):
            key,values=self.message
            return self.shell.ui(key).format(**values)
        return self.shell.ui(self.message)

    def translate(self):
        self.library.translate()
        ui=self.shell.ui
        for widget,key in ((self.add_skill,"action.add_selected_skill"),(self.remove_skill,"action.remove_selected"),(self.additional_skills_label,"label.additional_skills"),(self.direct,"label.direct_input_mode_not_calculated"),(self.clear_direct,"action.clear_direct_inputs_normal_mode"),(self.mod_load,"action.load_candidates"),(self.mod_next,"action.next"),(self.mod_add,"action.select_for_preview"),(self.mod_remove,"action.remove_selected"),(self.mod_open,"action.inspect_exact_candidate_relation"),(self.upgrade_open,"action.read_exact_tree_requirement"),(self.description_hover,"label.hover_description"),(self.description_click,"label.detailed_description"),(self.description_pin,"label.pin_description"),(self.compare,"action.compare_current_definitions"),(self.send_viewer,"action.send_applied_snapshot_to_viewer")):
            widget.setText(ui(key))
        self.resolve_level.setPrefix(ui("label.resolve"))
        for kind,key in (("trinket","menu.codex.trinket"),("trinket_set","alpha.report.trinket_set"),("quirk","menu.codex.quirk"),("disease","menu.codex.disease"),("effect","menu.codex.effect"),("buff","menu.codex.buff")):
            relabel_choice(self.mod_kind,kind,ui(key))
        key,values=self.compare_note_spec
        self.set_compare_note(key,**values)
        for w,name in ((self.share_save,"save"),(self.share_open,"open")):
            w.setText(ui("alpha.build_share."+name))
            w.setAccessibleName(w.text())
            w.setToolTip(ui("alpha.build_share."+name+".tip"))
        relabel_choice(self.mode,"BASE",self.shell.ui("field.base"))
        relabel_choice(self.mode,"USER_PREVIEW",self.shell.ui("field.user_preview"))
        relabel_choice(self.mode,"SAVE",self.shell.ui("field.save_blocked_a06"))
        self.mod_search.setPlaceholderText(self.shell.ui("hint.data_id_search_all_registered_source_types"))
        self.resolve_level.setToolTip(self.shell.ui("hint.virtual_input_only_no_xp_or_automatic_rank_assignment"))
        self.stat_table.setHorizontalHeaderLabels([self.shell.ui("field.stat_unit"),self.shell.ui("field.base_raw"),self.shell.ui("field.selected_equipment_raw"),self.shell.ui("field.normal_calculated"),self.shell.ui("field.direct_input")])
        for stat_name,unit in STAT_SLOTS:
            self.override_inputs[stat_name].setPlaceholderText(self.shell.ui("hint.min_max") if unit=="range" else (self.shell.ui("hint.percentage_points") if unit=="percent" else self.shell.ui("alpha.common.integer")))
        relabel_choice(self.mechanic_mode,None,self.shell.ui("field.no_virtual_mode_selected"))
        self.compare_table.setHorizontalHeaderLabels([self.shell.ui("field.category"),self.shell.ui("field.field_ref"),self.shell.ui("field.left"),self.shell.ui("field.right"),self.shell.ui("field.difference")])
        relabel_choice(self.heroes,None,self.shell.ui("field.select_hero"))
        relabel_choice(self.mod_choices,None,self.shell.ui("field.select_exact_definition"))
        relabel_choice(self.mod_links,None,self.shell.ui("field.candidate_or_select_related_record"))
        relabel_choice(self.upgrade_links,None,self.shell.ui("field.select_exact_record"))
        self.tabs.setTabText(1,self.shell.ui("label.base_stats"))
        self.tabs.setTabText(2,self.shell.ui("label.selected_equipment"))
        self.tabs.setTabText(3,self.shell.ui("label.skill"))
        self.tabs.setTabText(4,self.shell.ui("label.effects"))
        self.tabs.setTabText(5,self.shell.ui("label.final_validation"))
        self.tabs.setTabText(6,self.shell.ui("tab.trinkets_sets_quirks_effects"))
        self.tabs.setTabText(7,self.shell.ui("tab.upgrade_buildings"))
        self.tabs.setTabText(8,self.shell.ui("tab.special_mechanisms"))
        self.tabs.setTabText(9,self.shell.ui("tab.roles_tags_session_builds"))
        self.tabs.setTabText(10,self.shell.ui("tab.compare_builds"))
        if self.loaded_language is not None and self.loaded_language!=self.language():
            self.invalidate("action.language_changed_reload_exact_class")
        old=self.source.currentData()
        self.source.blockSignals(True)
        self.source.clear()
        self.source.addItem(self.shell.ui("field.all_sources"),None)
        for s in SOURCE_TYPES:self.source.addItem(s.value,s.value)
        self.source.setCurrentIndex(max(0,self.source.findData(old)))
        self.source.blockSignals(False)
        self.load.setText(self.shell.ui("action.load_heroes"))
        self.next.setText(self.shell.ui("action.next"))
        self.open.setText(self.shell.ui("action.open_selected"))
        self.preview.setText(self.shell.ui("action.preview_selection"))
        self.reset.setText(self.shell.ui("action.reset_base"))
        if self.snapshot is not None:
            self.translate_skill_choices()
            self.render_modifier_report(self.snapshot)
            self.render_stat_reports(self.snapshot)
            self.render_upgrade_evidence(self.snapshot)
            for kind,detail in self.exact_details.items():self.render_exact_detail(kind,detail)
            self.mechanic_text.setPlainText("\n".join(mechanic_lines(self.snapshot.mechanics,self.shell.ui)))
        self.update_buttons()

    def show_route(self,route):
        was_active=self.active
        self.active=route=="hero.build"
        self.setVisible(self.active)
        if self.active and not was_active:self.library.refresh()
        if not self.active:
            self.close_description()
            if self.task_id is not None:self.bridge.cancel(self.task_id)
        self.update_buttons()

    def invalidate_picker(self,*_):
        self.picker_stale=True
        self.update_buttons()

    def source_changed(self,*_):
        self.invalidate("action.source_changed_reload_exact_class")

    def invalidate(self,reason):
        self.stale=self.picker_stale=True
        self.snapshot=None
        self.exact_details.clear()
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

    def validate_direct_inputs(self,active):
        """Use the existing DTO syntax/arity contract; never infer game limits."""
        invalid=[]
        for name,field in self.override_inputs.items():
            raw=field.text().split()
            error=False
            if active and raw:
                try:
                    StatOverride(name,tuple(raw))
                except ValueError:
                    error=True
            hint=field.placeholderText()
            message=self.shell.ui("error.code.invalid_input")+" — "+hint if error else hint
            field.setAccessibleName(name+" / "+self.shell.ui("field.direct_input"))
            field.setAccessibleDescription(message)
            field.setToolTip(message)
            if error:invalid.append(name)
        return tuple(invalid)

    def update_buttons(self,*_):
        self.task_progress.present_owned(self.bridge.active,self.task_id)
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
        invalid=self.validate_direct_inputs(user and self.direct.isChecked())
        self.preview.setEnabled(user and not invalid)
        pending=False
        if valid:
            sel=self.snapshot.selection
            pending=(self.mode.currentData()!=self.snapshot.mode or
                (self.weapon.currentData(),self.armour.currentData(),self.skill.currentData(),self.extra_refs(),self.direct.isChecked())!=(sel.weapon,sel.armour,sel.skill,sel.extra_skills,sel.direct_mode)
                or self.mod_refs()!=sel.modifiers or self.virtual_level()!=sel.resolve_level or self.mechanic_mode.currentData()!=sel.mechanic_mode
                or (self.direct.isChecked() and any(self.override_inputs[name].text().strip()!=' '.join(next((o.values for o in sel.overrides if o.name==name),())) for name,_ in STAT_SLOTS)))
        self.library.update_buttons(valid=valid,pending=pending,ready=ready)
        self.send_viewer.setEnabled(bool(valid and not pending and self.shell.hero_viewer_panel is not None))
        self.share_save.setEnabled(valid and not pending and self.shell.settings_service is not None)
        self.share_open.setEnabled(ready and self.shell.settings_service is not None)
        for w in (self.compare_left,self.compare_right):w.setEnabled(valid and not pending)
        self.compare.setEnabled(bool(valid and not pending and self.comparison_request() is not None))
        present_status_badge(self.note,self.shell.ui("status.read_only_original_virtual_preview_calculation_disk_save_blocked")+
            (" | "+self.shell.ui("label.unapplied_selection") if pending else "")+(" | "+self.shell.ui("error.code.invalid_input")+": "+", ".join(invalid) if invalid else "")+(" | "+self.display_message() if self.message else ""),
            state=DataState.LOADING if self.task_id is not None else DataState.STALE if self.stale and self.snapshot is not None else None)

    def submit(self,command,op):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        try:self.task_id=self.bridge.submit(command).operation_id
        except (ValueError,TypeError):
            self.message="status.request_rejected"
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
            self.invalidate("label.loading_different_exact_class")
        self.expected=(ref,revision,selection)
        self.message="label.loading_exact_build_snapshot"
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
        self.exact_details.pop("upgrade_detail",None)
        self.description_pin.blockSignals(True)
        self.description_pin.setChecked(False)
        self.description_pin.blockSignals(False)
        self.upgrade_detail.hide()

    def pin_description(self,checked):
        self.exact_details.pop("upgrade_detail",None)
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
        self.exact_details.pop("upgrade_detail",None)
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
        self.exact_details.pop("modifier_detail",None)
        self.mod_detail.clear()
        self.submit(ReadCommand(R.DETAIL,record_ref=ref,expected_index_revision=self.snapshot.index_revision,
            source_types=(ref.source,)),"modifier_detail")

    def extra_refs(self):
        return tuple(self.extra_skills.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.extra_skills.count()))

    def add_extra(self):
        ref=self.skill.currentData()
        if not self.add_skill.isEnabled() or ref is None:return
        if any((r.entity_type,r.data_id)==(ref.entity_type,ref.data_id) for r in self.extra_refs()):
            self.message="field.one_selected_level_per_skill_identity"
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
            combo.addItem(self.shell.ui("field.base_current_index"),"BASE")
            combo.addItem(self.shell.ui("field.current_applied_configuration"),"CURRENT")
            if self.snapshot is not None and self.library.library is not None:
                for record in self.library.library.records:
                    if record.draft.hero_ref==self.snapshot.hero_ref:
                        combo.addItem(f"{record.draft.name} | {record.build_id} | r{record.revision}",record)
            pos=next((i for i in range(combo.count()) if combo.itemData(i)==old),None)
            combo.setCurrentIndex(pos if pos is not None else combo.findData(default))
            combo.blockSignals(False)
        self.clear_comparison()

    def set_compare_note(self,key,**values):
        self.compare_note_spec=(key,values)
        text=self.shell.ui(key)
        self.compare_note.setText(text.format(**values) if values else text)

    def clear_comparison(self,*_):
        self.comparison=None
        self.compare_table.setRowCount(0)
        self.set_compare_note("label.exact_same_hero_and_current_index_only_unknown_final_values_are_not_eq")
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
        self.set_compare_note("label.checking_current_definitions_for_both_selections")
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
        self.set_compare_note("label.index_value_value_changed_evidence_input_rows_value_unknown_execution_",result_index_revision=result.index_revision,changed=changed,unknown=unknown)

    def handoff(self):
        if self.send_viewer.isEnabled():self.shell.open_build_viewer(self.snapshot)

    # -- share file (HB-U03) ------------------------------------------------
    def save_share_file(self):
        """The applied build as one new file. The registered folders are asked for first: none of them is written."""
        if not self.share_save.isEnabled():return
        folder=QFileDialog.getExistingDirectory(self,self.shell.ui("alpha.build_share.pick_folder"))
        if not folder:return
        self.share_job=(share(self.snapshot,self.library.name.text().strip() or self.snapshot.hero_ref.data_id),folder)
        self.submit(ReadCommand(R.LIST),"share_save")

    def open_share_file(self):
        if not self.share_open.isEnabled():return
        path,_=QFileDialog.getOpenFileName(self,self.shell.ui("alpha.build_share.pick_file"),"",self.shell.ui("alpha.build_share.filter")+" (*.json)")
        if not path:return
        try:build=self.shell.settings_service.open_build_file(path)
        except ShareError as error:
            self.message="alpha.build_share.error."+error.reason
            self.update_buttons()
            return
        self.submit(ReadCommand(R.MODULE_READ,query=Query(MATCH_SCOPE,self.language(),filters={"build":build}),source_types=SOURCE_TYPES),"share_open")

    def share_completed(self,op,result):
        """These answers never touch the build on screen, so a failure keeps it."""
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
            self.message=result.errors[0].message_key if result.errors else "state.resultstatus."+result.status.value.lower()
        elif op=="share_save":
            (build,folder),self.share_job=self.share_job,None
            try:saved=self.shell.settings_service.save_build_file(build,folder,sources=tuple(row.path for row in result.data.rows))
            except OSError:self.message="alpha.build_share.save_failed"
            else:
                self.message=("alpha.build_share.saved",{"path":saved["path"]}) if saved["path"] else "alpha.document.refused."+saved["refused"]
        elif isinstance(result.data,SharedBuildMatch):
            self.add_shared(result.data)
        self.update_buttons()

    def add_shared(self,match):
        ui=self.shell.ui
        if match.draft is None:
            self.message=("alpha.build_share.hero_"+match.missing[0].reason,{"id":match.build.hero.data_id})
            return
        def names(lines):
            return lines[:20]+([ui("alpha.build_share.more").format(count=len(lines)-20)] if len(lines)>20 else [])
        other=ui("alpha.build_share.elsewhere").format(names=", ".join(names([p.data_id for p in match.elsewhere]))) if match.elsewhere else ""
        title=ui("alpha.build_share.partial.title")
        if match.missing:
            lines=names([f"{m.part.data_id}"+(f" {m.part.level}" if m.part.level is not None else "")+f" ({ui('alpha.build_share.reason.'+m.reason)})" for m in match.missing])
            text="\n".join((ui("alpha.build_share.partial.text"),"",*lines,*(("",other) if other else ())))
            if QMessageBox.question(self,title,text)!=QMessageBox.StandardButton.Yes:
                self.message=""
                return
        elif other:QMessageBox.information(self,ui("alpha.build_share.open"),other)
        service=self.shell.settings_service
        known={x.build_id for x in service.build_library().data.records}
        result=service.save_build(match.draft,expected_revision=service.build_library().data.revision,confirmed=True)
        self.library.accept_result(result,"label.build_stored_partial_recheck_required")
        record=next((x for x in result.data.records if x.build_id not in known),None) if result.status is ResultStatus.OK else None
        if record is None:
            self.message=result.errors[0].message_key
            return
        self.library.records.setCurrentIndex(self.library.records.findData(record.build_id))
        self.message=("alpha.build_share.opened",{"name":record.draft.name})
        self.library.check_target=record
        self.library.checked=None
        draft=record.draft
        self.submit(ReadCommand(R.HERO_BUILD,record_ref=draft.hero_ref,expected_index_revision=draft.observed_index_revision,
            hero_language=self.language(),source_types=SOURCE_TYPES,build_selection=draft.selection,build_check=True),"restore_build")

    def load_saved_build(self,record):
        if not self.active or not self.bridge.accepting or self.task_id is not None:return
        revision=self.snapshot.index_revision if self.snapshot is not None and not self.stale else (self.page.index_revision if self.page is not None and not self.picker_stale else None)
        if revision is None:
            self.library.message.setText(self.shell.ui("label.load_a_current_hero_list_or_exact_class_first"))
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
            if self.page is not None or self.snapshot is not None:self.invalidate("action.other_task_completed_reload")
            return
        self.task_id=None
        op,self.operation=self.operation,None
        if not self.active or self.request_conditions[2]!=self.language():
            self.invalidate("label.selection_no_longer_current")
            return
        if op in ("share_save","share_open"):
            self.share_completed(op,result)
            return
        self.loaded_language=self.language()
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
            if op=="compare" and self.snapshot is not None and result.revision is not None and result.revision.index_revision==self.snapshot.index_revision:
                self.set_compare_note(result.errors[0].message_key if result.errors else "state.resultstatus."+result.status.value.lower())
                self.update_buttons()
                return
            self.invalidate(result.errors[0].message_key if result.errors else result.status.value)
            return
        if op=="list" and isinstance(result.data,Page) and all(isinstance(x,HeroCandidateItem) for x in result.data.items):
            if self.snapshot is not None and self.snapshot.index_revision!=result.data.index_revision:
                self.invalidate("action.index_changed_reload_exact_class")
            self.page=result.data
            self.heroes.clear()
            self.heroes.addItem(self.shell.ui("field.select_hero"),None)
            for item in self.page.items:
                if item.record_ref is not None and not item.candidate.stale:
                    self.heroes.addItem(f"{item.display_name or item.record_ref.data_id} | {item.record_ref.source_id}",item.record_ref)
            self.picker_stale=self.request_conditions!=self.conditions()
            self.message=("label.candidates_value_value",{"page_items_count":len(self.page.items),"page_total":self.page.total if self.page.total is not None else "?"})
        elif op=="modifiers" and isinstance(result.data,Page) and all(isinstance(x,RecordSnapshot) for x in result.data.items):
            if self.snapshot is None or result.data.index_revision!=self.snapshot.index_revision or self.mod_conditions!=self.mod_query():
                self.invalidate("label.modifier_page_no_longer_current")
                return
            self.mod_page=result.data
            self.mod_choices.clear()
            self.mod_choices.addItem(self.shell.ui("field.select_exact_definition"),None)
            for row in self.mod_page.items:
                if not row.metadata["stale"]:
                    ref=row.ref
                    self.mod_choices.addItem(f"{ref.data_id} | {ref.source.value} | {ref.source_id} | {ref.record_id}",ref)
            self.message=("label.modifier_page_value_value",{"mod_page_items_count":len(self.mod_page.items),"mod_page_total":self.mod_page.total if self.mod_page.total is not None else "?"})
        elif op in ("modifier_detail","upgrade_detail") and isinstance(result.data,ViewerDetail):
            if (self.snapshot is None or result.data.record.ref!=self.mod_detail_ref or result.revision is None
                or result.revision.index_revision!=self.snapshot.index_revision or result.data.record.metadata["stale"]):
                self.invalidate("label.modifier_detail_no_longer_current")
                return
            self.exact_details[op]=result.data
            self.render_exact_detail(op,result.data)
            if op=="upgrade_detail":self.upgrade_detail.show()
        elif op=="compare" and isinstance(result.data,BuildComparison):
            v=result.data
            if (self.snapshot is None or v.hero_ref!=self.snapshot.hero_ref or v.index_revision!=self.snapshot.index_revision
                or v.request!=self.compare_request or v.request!=self.comparison_request()):
                self.invalidate("label.mismatched_comparison")
                return
            self.present_comparison(v)
        elif op=="restore_build" and isinstance(result.data,BuildReferenceCheck):
            check=result.data
            record=self.library.check_target
            if (record is None or check.hero_ref!=record.draft.hero_ref or check.selection!=record.draft.selection
                or result.revision is None or check.index_revision!=result.revision.index_revision):
                self.invalidate("label.mismatched_saved_build_response")
                return
            self.library.present_check(record,check)
            if check.snapshot is not None and not check.issues:
                v=check.snapshot
                if v.hero_ref!=check.hero_ref or v.selection!=check.selection or v.index_revision!=check.index_revision:
                    self.invalidate("label.mismatched_restored_build_snapshot")
                    return
                self.snapshot=v
                self.expected=(v.hero_ref,v.index_revision,v.selection)
                self.stale=False
                self.generation=max(self.generation,v.selection.generation)
                self.message="status.restored_session_build_rules_remain_unverified"
                self.present()
            else:
                self.message="label.saved_build_unresolved_original_saved_inputs_retained"
        elif op=="build" and isinstance(result.data,BuildSnapshot):
            v=result.data
            ref,revision,selection=self.expected
            if (v.hero_ref,v.index_revision)!=(ref,revision) or (selection is not None and v.selection!=selection):
                self.invalidate("label.mismatched_build_snapshot")
                return
            self.snapshot=v
            self.stale=False
            loc=v.localization
            name=loc.entries[0].text if loc.status.value=='OK' and len(loc.entries)==1 else loc.display_id or ref.data_id
            self.message=("field.value_value_value_value_index_value",{"v_mode":v.mode,"name":name,"ref_data_id":ref.data_id,"ref_source_id":ref.source_id,"revision":revision})
            self.present()
        else:self.invalidate("label.unexpected_response")
        self.update_buttons()

    def present_mechanics(self,report):
        self.mechanic_mode.blockSignals(True)
        self.mechanic_mode.clear()
        self.mechanic_mode.addItem(self.shell.ui("field.no_virtual_mode_selected"),None)
        if report is not None and report.mode_selection_supported:
            for option in report.mode_options:
                self.mechanic_mode.addItem(f"{option.ref.data_id} | {option.ref.record_id}",option.ref)
            self.mechanic_mode.setCurrentIndex(self.ref_index(self.mechanic_mode,report.selected_mode))
        self.mechanic_mode.blockSignals(False)
        self.mechanic_text.setPlainText("\n".join(mechanic_lines(report,self.shell.ui)))
        visible=report is None or report.discovery_status!="NOT_OBSERVED_IN_SUPPORTED_FIELDS"
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic_page),visible)

    def translate_skill_choices(self):
        for skill in self.snapshot.skills:
            for level in skill.levels:
                if level.record_ref is None:continue
                label=self.shell.ui("field.value_value_level_value").format(skill_kind=skill.kind,skill_data_id=skill.data_id,level_level=level.level)
                index=self.ref_index(self.skill,level.record_ref)
                if index>0:self.skill.setItemText(index,label)
                for i in range(self.extra_skills.count()):
                    item=self.extra_skills.item(i)
                    if item.data(Qt.ItemDataRole.UserRole)==level.record_ref:item.setText(label)

    def render_upgrade_evidence(self,v):
        lines=[self.shell.ui("status.virtual_resolve_level_value").format(selection_resolve_level=v.selection.resolve_level if v.selection.resolve_level is not None else 'UNKNOWN'),
            self.shell.ui("label.authored_conditions_only_not_unlock_eligibility_effective_cost_or_purc")]
        for obs in v.upgrade_observations:
            lines.append(self.shell.ui("label.value_value_value_value_code_value").format(component_data_id=obs.component.data_id,component_record_id=obs.component.record_id,info_ref_path=obs.info_ref.path,obs_line=obs.line,value_1=repr(obs.code)))
            lines.append(f"{obs.tree_id} | {obs.status}")
            for req in obs.requirements:
                lines.append(self.shell.ui("status.value_authored_gold_value_prerequisite_resolve_value_value").format(ref_data_id=req.ref.data_id,req_gold=req.gold if req.gold is not None else 'UNKNOWN',req_minimum_resolve=req.minimum_resolve if req.minimum_resolve is not None else 'UNKNOWN',req_level_status=req.level_status))
                lines.append(f"  {req.file_ref.path}:{req.span} | {req.ref.record_id}")
                lines.extend(f"  {key}: {value!r}" for key,value in req.definition)
        for building in v.buildings:
            lines.append(self.shell.ui("status.value_value_cost_recovery_unlock_unknown_value").format(building_role=building.role,building_status=building.status,building_evidence_url=building.evidence_url))
        self.upgrade_info.setPlainText("\n".join(lines))
        if self.description_pin.isChecked():self.upgrade_detail.setPlainText(self.upgrade_info.toPlainText())
        self.refresh_description_hover()

    def render_exact_detail(self,kind,detail):
        target=self.upgrade_detail if kind=="upgrade_detail" else self.mod_detail
        target.setPlainText(declaration_preview_text(detail,self.shell.ui))

    def present(self):
        self.exact_details.clear()
        v=self.snapshot
        self.library.present_context(v)
        self.present_mechanics(v.mechanics)
        self.refresh_compare_choices()
        for w in (self.mode,self.weapon,self.armour,self.skill):w.blockSignals(True)
        self.mode.setCurrentIndex(self.mode.findData(v.mode))
        self.resolve_level.setValue(-1 if v.selection.resolve_level is None else v.selection.resolve_level)
        for w in (self.weapon,self.armour,self.skill):
            w.clear()
            w.addItem(self.shell.ui("field.unknown_not_selected"),None)
        for opt in v.equipment:
            w=self.weapon if opt.ref.entity_type=="weapon" else self.armour
            w.addItem(self.shell.ui("field.value_name_suffix_value").format(ref_data_id=opt.ref.data_id,opt_name_suffix=opt.name_suffix if opt.name_suffix is not None else "?"),opt.ref)
        for skill in v.skills:
            for level in skill.levels:
                if level.record_ref is not None:
                    self.skill.addItem(self.shell.ui("field.value_value_level_value").format(skill_kind=skill.kind,skill_data_id=skill.data_id,level_level=level.level),level.record_ref)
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
        self.mod_links.addItem(self.shell.ui("field.candidate_or_select_related_record"),None)
        self.mod_detail.clear()
        self.render_modifier_report(v,rebuild_links=True)
        pinned=self.description_pin.isChecked()
        self.upgrade_links.blockSignals(True)
        self.upgrade_links.clear()
        self.upgrade_links.addItem(self.shell.ui("field.select_exact_record"),None)
        def upgrade_link(ref):
            if ref is not None and not any(self.upgrade_links.itemData(i)==ref for i in range(self.upgrade_links.count())):
                self.upgrade_links.addItem(f"{ref.entity_type} | {ref.data_id} | {ref.source_id} | {ref.record_id}",ref)
        for obs in v.upgrade_observations:
            upgrade_link(obs.tree)
            for req in obs.requirements:upgrade_link(req.ref)
        for building in v.buildings:
            for ref in building.tree_refs:upgrade_link(ref)
        self.upgrade_links.blockSignals(False)
        self.render_upgrade_evidence(v)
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
        self.render_stat_reports(v)

    def render_modifier_report(self,v,rebuild_links=False):
        lines=[self.shell.ui("status.virtual_selections_only_actual_active_effects_unknown")]
        def link(ref):
            if rebuild_links and ref is not None and not any(self.mod_links.itemData(i)==ref for i in range(self.mod_links.count())):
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
            lines.append(self.shell.ui("label.set_value_value_value_value_selected_refs").format(observed_data_id=observed.data_id,observed_source_id=observed.source_id,observed_status=observed.status,observed_members_count=len(observed.members)))
            link(observed.ref)
            describe_edges(observed.relations)
        self.mod_info.setPlainText("\n".join(lines))

    def render_stat_reports(self,v):
        ui=self.shell.ui
        rows=[ui("field.rank_zero_source_observations_not_final_stats")]
        rows.extend(f"{label}: {' / '.join(vals) or 'UNKNOWN'} | {field} | {unit} | {status}" for label,field,vals,unit,status in v.base_stat_fields)
        self.panes["Base stats"].setPlainText("\n".join(rows))
        rows=[ui("status.selected_raw_equipment_not_applied_to_final_values")]
        for opt in v.equipment:
            if opt.ref not in (v.selection.weapon,v.selection.armour):continue
            rows.append(f"{opt.ref.data_id} | {opt.ref.record_id} | {opt.file_ref.path}:{opt.line}")
            rows.extend(f".{value.name}: {' / '.join(t.raw for field in value.fields for t in field.values) or '—'} | {value.status}" for value in opt.values)
        self.panes["Selected equipment"].setPlainText("\n".join(rows))
        rows=[ui("label.selected_skill_references_not_a_validated_equipped_loadout_conditions_")]
        for skill in v.skills:
            for level in skill.levels:
                if level.record_ref is None or level.record_ref not in v.selection.skill_refs:continue
                rows.append(ui("field.value_level_value_value").format(skill_data_id=skill.data_id,level_level=level.level,record_ref_record_id=level.record_ref.record_id))
                for key,obs in ((ui('label.launch'),level.launch),(ui('label.target'),level.target)):
                    rows.append(f'{key}: {obs.status} | {obs.ranks} | {obs.faction} | {obs.selection}')
                rows.extend(f".{field.name} {' '.join(t.raw for t in field.values)} | {level.info_ref.path}:{field.line}:{field.column}" for field in level.node.fields)
                rows.extend(f"{e.edge.target_data_id}: {e.edge.resolution.value}" for e in level.effects)
        self.panes["Skill"].setPlainText("\n".join(rows))
        effects=[ui("label.active_effects")+v.active_effects_status,ui("label.potential_references")+v.effect_coverage]
        for item in v.potential_effects:
            edge=item.relation.edge
            effects.append(f"{item.skill_ref.data_id} | {item.skill_ref.record_id} → {edge.target_data_id} | {edge.resolution.value} | {item.application_status} | {edge.evidence.file_ref.path}:{edge.evidence.span}")
        self.panes["Effects"].setPlainText("\n".join(effects))
        final=[ui("status.final_stats_unknown"),ui("status.execution_blocked"),ui("label.calculation_mode")+("DIRECT_INPUT" if v.selection.direct_mode else "NORMAL")]
        final.extend(ui("status.value_normal_unknown_direct_value").format(stat_name=stat.name,value_1=' / '.join(stat.direct_values) if stat.direct_values is not None else '—') for stat in v.stats)
        self.panes["Final / validation"].setPlainText("\n".join((*final,*v.blockers)))
