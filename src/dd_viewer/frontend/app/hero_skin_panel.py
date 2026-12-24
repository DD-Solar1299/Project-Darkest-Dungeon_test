"""P02 read-only skin candidate list. Committed inventory only; no renderer or plan mutation."""
from dd_viewer.frontend.ui_language import relabel_choice
from dd_viewer.frontend.components.wrap_row import LongCheckBox,WrapRow
from dd_viewer.frontend.components.state import DataState,present_status_badge,TaskProgress
from dd_viewer.frontend.components.primitives import add_exact_picker_rows
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,
    QPushButton,QListWidget,QListWidgetItem,QPlainTextEdit,QSplitter,QTabWidget,QCheckBox)
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.models.hero_skins import SkinScanResult,SkinPreview
from dd_viewer.shared.models.skin_effective_scope import assess_compatibility
from dd_viewer.shared.models.skin_resource_inspection import inspect_skin_resources
from dd_viewer.shared.models.skin_merge_review import (review_merge,reconcile_intents,request_exclusion,request_force,slot_request_files)
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.app.skin_palette_panel import SkinPalettePanel
from dd_viewer.frontend.app.skin_fx_panel import SkinFxPanel
from dd_viewer.shared.models.skin_merge_plan import HeroPlanInput,project_hero_merge
from dd_viewer.shared.models.skin_integrity import make_integrity_request,inspect_integrity
from dd_viewer.shared.models.skin_reference_changes import inspect_reference_changes
from dd_viewer.shared.models.skin_pack_preparation import prepare_pack,HeroBuildEvidence
from dd_viewer.shared.models.skin_pack_file_plan import FileDecision,review_file_plan,review_metadata_generation
from dd_viewer.shared.models.skin_pack_artifacts import prepare_artifact_preview
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.frontend.app.skin_pack_session import PackSession
from dd_viewer.shared.contracts.skin_plan_session import SkinPlanIntent,SkinPlanView,SkinPlanRow,SkinPlanWorkspaceRow
from dd_viewer.shared.models.skin_config import capture_skin_config,config_dirty
from dd_viewer.frontend.app.skin_list_state import SkinListSelection,SkinListFilter,folder_name,issue_status,CLASSIFICATIONS,ISSUES

class HeroSkinPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.active=False
        self.task_id=None
        self.operation=None
        self.requested=None
        self.expected=None
        self.page=None
        self.picker_current=False
        self.hero_ref=None
        self.index_revision=None
        self.report=None
        self.comparison=None
        self.compatibility_assessment=None
        self.resource_inspection=None
        self.merge_review=None
        self.merge_plan=None
        self.pack_session=PackSession()
        self.pack_preparation=None
        self.file_plan_review=None
        self.metadata_review=None
        self.artifact_preview=None
        self.destination_inspection=None
        self.integrity_inspection=None
        self.reference_inspection=None
        self.merge_intents=()
        self.source_catalog={}
        self.preferred=None
        self.hero_names=()
        self.hero_name_catalog={}
        self.selection=SkinListSelection()
        self.visible_candidates=()
        self.selection_notice=""
        self.rendering=False
        self.message=""
        self.observed_language=self.language()
        self._localized_messages={}
        self._report_messages={}
        self.merge_notice_spec=None
        layout=QVBoxLayout(self)
        self.heading=QLabel()
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        self.heading.setWordWrap(True)
        layout.addWidget(self.heading)
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.hero_source=QComboBox()
        self.hero_source.addItem(self.shell.ui("field.all_sources"),None)
        for kind in SOURCE_TYPES:self.hero_source.addItem(kind.value,kind.value)
        self.load=QPushButton()
        self.next=QPushButton()
        self.heroes=QComboBox()
        self.select=QPushButton()
        add_exact_picker_rows(layout,self.search,self.hero_source,self.load,self.next,self.heroes,self.select)
        self.hero_label=QLabel()
        self.hero_label.setTextFormat(Qt.TextFormat.PlainText)
        self.hero_label.setWordWrap(True)
        layout.addWidget(self.hero_label)
        row=QHBoxLayout()
        self.scan_scope=QComboBox()
        self.scan_scope.addItem(self.shell.ui("alpha.skin.all_registered_sources"),("all",None))
        for kind in SOURCE_TYPES:self.scan_scope.addItem(self.source_type_text(kind.value),("type",kind.value))
        self.scan=QPushButton()
        self.cancel=QPushButton()
        for w in (self.scan_scope,self.scan,self.cancel):row.addWidget(w)
        layout.addLayout(row)
        self.status=QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.task_progress=TaskProgress()
        layout.addWidget(self.task_progress)
        self.source_status=QPlainTextEdit()
        self.source_status.setReadOnly(True)
        self.source_status.setMaximumHeight(120)
        layout.addWidget(self.source_status)
        filters=WrapRow()
        self.candidate_search=QLineEdit()
        self.candidate_search.setMaxLength(256)
        self.candidate_search.setMinimumWidth(300)
        self.sort=QComboBox()
        for label_key,key in (("label.name","name"),("alpha.skin.sort_hero","hero"),("label.source","source"),("alpha.skin.sort_original_slot","slot"),("alpha.skin.sort_compatibility","compatibility")):
            self.sort.addItem(self.shell.ui(label_key),key)
        self.direction=QComboBox()
        self.direction.addItem(self.shell.ui("alpha.skin.ascending"),False)
        self.direction.addItem(self.shell.ui("alpha.skin.descending"),True)
        self.filter_source=QComboBox()
        self.filter_source.addItem(self.shell.ui("alpha.skin.all_scanned_sources"),"")
        self.filter_compatibility=QComboBox()
        self.filter_compatibility.addItem(self.shell.ui("alpha.skin.all_classifications"),"")
        for value in CLASSIFICATIONS:self.filter_compatibility.addItem(value,value)
        for w in (self.candidate_search,self.sort,self.direction,self.filter_source,self.filter_compatibility):filters.addWidget(w)
        layout.addLayout(filters)
        row=WrapRow()
        self.filter_selected=QComboBox()
        for label_key,key in (("alpha.skin.all_selections",""),("alpha.skin.selected","selected"),("alpha.skin.unselected","unselected")):self.filter_selected.addItem(self.shell.ui(label_key),key)
        self.filter_issue=QComboBox()
        self.filter_issue.addItem(self.shell.ui("alpha.skin.all_issues"),"")
        for value in ISSUES:self.filter_issue.addItem(value,value)
        self.reset_filters=QPushButton()
        self.select_visible=QPushButton()
        self.deselect_visible=QPushButton()
        self.clear_selection=QPushButton()
        for w in (self.filter_selected,self.filter_issue,self.reset_filters,self.select_visible,self.deselect_visible,self.clear_selection):row.addWidget(w)
        layout.addLayout(row)
        self.counts=QLabel()
        self.counts.setTextFormat(Qt.TextFormat.PlainText)
        self.counts.setWordWrap(True)
        layout.addWidget(self.counts)
        split=QSplitter(Qt.Orientation.Horizontal)
        self.candidates=QListWidget()
        split.addWidget(self.candidates)
        self.details=QPlainTextEdit()
        self.details.setReadOnly(True)
        self.preview_expected=None
        self.preview_result=None
        self.preview_candidate=None
        self.preview_tabs=QTabWidget()
        self.preview_tabs.addTab(self.details,self.shell.ui("alpha.skin.tab_details"))
        preview_page=QWidget()
        preview_layout=QVBoxLayout(preview_page)
        self.preview_files=QComboBox()
        self.preview_load=QPushButton("Inspect exact PNG / Atlas / Skeleton")
        preview_layout.addWidget(self.preview_files)
        preview_layout.addWidget(self.preview_load)
        self.preview_label=QLabel()
        self.preview_label.setTextFormat(Qt.TextFormat.PlainText)
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(150)
        self.preview_label.setWordWrap(True)
        preview_layout.addWidget(self.preview_label,1)
        self.preview_info=QPlainTextEdit()
        self.preview_info.setReadOnly(True)
        preview_layout.addWidget(self.preview_info,1)
        self.preview_tabs.addTab(preview_page,self.shell.ui("alpha.skin.tab_original_preview"))
        self.palette=SkinPalettePanel(self.shell.ui)
        self.preview_tabs.addTab(self.palette,self.shell.ui("alpha.skin.tab_palette"))
        self.resource_info=QPlainTextEdit()
        self.resource_info.setReadOnly(True)
        self.preview_tabs.addTab(self.resource_info,self.shell.ui("alpha.skin.tab_resource_conflicts"))
        review_page=QWidget()
        review_layout=QVBoxLayout(review_page)
        self.merge_review_info=QPlainTextEdit()
        self.merge_review_info.setReadOnly(True)
        review_layout.addWidget(self.merge_review_info,1)
        actions=WrapRow()
        self.exclude_candidate=QPushButton(self.shell.ui("alpha.skin.exclude_candidate"))
        self.restore_candidate=QPushButton(self.shell.ui("alpha.skin.restore_auto_review"))
        self.force_candidate=QPushButton(self.shell.ui("alpha.skin.request_slot_files"))
        for w in (self.exclude_candidate,self.restore_candidate,self.force_candidate):actions.addWidget(w)
        review_layout.addLayout(actions)
        self.force_ack=LongCheckBox(self.shell.ui("alpha.skin.slot_only_ack"))
        review_layout.addWidget(self.force_ack)
        self.preview_tabs.addTab(review_page,self.shell.ui("alpha.skin.tab_merge_review"))
        self.fx=SkinFxPanel(self.shell.ui)
        self.preview_tabs.addTab(self.fx,self.shell.ui("alpha.skin.tab_fx_providers"))
        self.plan_info=QPlainTextEdit()
        self.plan_info.setReadOnly(True)
        self.preview_tabs.addTab(self.plan_info,self.shell.ui("alpha.skin.tab_merge_plan"))
        self.config_view=None
        self.config_report_context=None
        self.config_preview=None
        self.config_preview_binding=None
        self.config_request_binding=None
        self.config_baseline=None
        self.config_baseline_row=None
        config_tab=QWidget()
        config_layout=QVBoxLayout(config_tab)
        self.config_targets=QComboBox()
        self.config_targets.addItem(self.shell.ui("alpha.skin.new_volatile_configuration"),None)
        config_layout.addWidget(self.config_targets)
        self.config_list=QPushButton(self.shell.ui("alpha.skin.list_configs"))
        self.config_save=QPushButton(self.shell.ui("alpha.skin.preview_config_save"))
        self.config_apply=QPushButton(self.shell.ui("alpha.skin.apply_memory_draft"))
        self.config_load=QPushButton(self.shell.ui("alpha.skin.load_recheck_config"))
        self.config_confirm=LongCheckBox(self.shell.ui("alpha.skin.confirm_draft_update"))
        self.config_dirty_label=QLabel(self.shell.ui("alpha.skin.durable_save_not_run"))
        self.config_dirty_label.setWordWrap(True)
        config_layout.addWidget(self.config_dirty_label)
        for w in (self.config_list,self.config_save,self.config_apply,self.config_load,self.config_confirm):config_layout.addWidget(w)
        self.config_info=QPlainTextEdit()
        self.config_info.setReadOnly(True)
        config_layout.addWidget(self.config_info)
        self.preview_tabs.addTab(config_tab,self.shell.ui("alpha.skin.tab_configuration"))
        self.report_notice(self.config_info,"alpha.report.config_initial")
        self.config_list.clicked.connect(lambda:self.submit_config("LIST"))
        self.config_save.clicked.connect(lambda:self.submit_config("PREVIEW_SAVE"))
        self.config_apply.clicked.connect(lambda:self.submit_config("APPLY_SAVE"))
        self.config_load.clicked.connect(lambda:self.submit_config("LOAD"))
        self.config_confirm.toggled.connect(self.update_config_buttons)
        self.config_targets.currentIndexChanged.connect(self.config_target_changed)
        self.pack_tab=QWidget()
        pack_layout=QVBoxLayout(self.pack_tab)
        self.pack_name_label=QLabel(self.shell.ui("alpha.skin.pack_name_local"))
        pack_layout.addWidget(self.pack_name_label)
        self.pack_name=QLineEdit()
        self.pack_name.setMaxLength(257)
        pack_layout.addWidget(self.pack_name)
        self.pack_heroes_label=QLabel(self.shell.ui("alpha.skin.included_heroes"))
        pack_layout.addWidget(self.pack_heroes_label)
        self.pack_heroes=QComboBox()
        pack_layout.addWidget(self.pack_heroes)
        hero_actions=WrapRow()
        self.pack_add_hero=QPushButton(self.shell.ui("alpha.skin.add_update_hero"))
        self.pack_remove_hero=QPushButton(self.shell.ui("alpha.skin.remove_hero"))
        self.pack_clear_heroes=QPushButton(self.shell.ui("alpha.skin.clear_heroes"))
        for w in (self.pack_add_hero,self.pack_remove_hero,self.pack_clear_heroes):hero_actions.addWidget(w)
        pack_layout.addLayout(hero_actions)
        self.pack_hero_notice=QLabel()
        self.set_message(self.pack_hero_notice,"alpha.skin.no_captured_heroes")
        self.pack_hero_notice.setWordWrap(True)
        pack_layout.addWidget(self.pack_hero_notice)
        self.pack_add_hero.clicked.connect(self.capture_pack_hero)
        self.pack_remove_hero.clicked.connect(self.remove_pack_hero)
        self.pack_clear_heroes.clicked.connect(self.clear_pack_heroes)
        self.pack_heroes.currentIndexChanged.connect(self.update_pack_hero_buttons)
        self.pack_requests_label=QLabel(self.shell.ui("alpha.skin.file_requests_review"))
        pack_layout.addWidget(self.pack_requests_label)
        self.pack_claims=QComboBox()
        pack_layout.addWidget(self.pack_claims)
        self.pack_reason=QLineEdit()
        self.pack_reason.setPlaceholderText(self.shell.ui("alpha.skin.request_reason"))
        self.pack_reason.setMaxLength(512)
        pack_layout.addWidget(self.pack_reason)
        actions=WrapRow()
        self.pack_copy=QPushButton(self.shell.ui("alpha.skin.request_unchanged_copy"))
        self.pack_omit=QPushButton(self.shell.ui("alpha.skin.request_omission"))
        self.pack_reset=QPushButton(self.shell.ui("alpha.skin.clear_selected_request"))
        for w in (self.pack_copy,self.pack_omit,self.pack_reset):actions.addWidget(w)
        pack_layout.addLayout(actions)
        self.pack_decision_notice=QLabel()
        self.pack_decision_notice.setWordWrap(True)
        pack_layout.addWidget(self.pack_decision_notice)
        self.pack_claims.currentIndexChanged.connect(self.update_pack_request_buttons)
        self.pack_reason.textChanged.connect(self.update_pack_request_buttons)
        self.pack_copy.clicked.connect(lambda:self.edit_pack_request("COPY_UNCHANGED"))
        self.pack_omit.clicked.connect(lambda:self.edit_pack_request("OMIT"))
        self.pack_reset.clicked.connect(lambda:self.edit_pack_request("CLEAR"))
        self.pack_info=QPlainTextEdit()
        self.pack_info.setReadOnly(True)
        pack_layout.addWidget(self.pack_info)
        self.build_pack=QPushButton(self.shell.ui("alpha.skin.build_pack_gated"))
        self.build_pack.setEnabled(False)
        pack_layout.addWidget(self.build_pack)
        self.preview_tabs.addTab(self.pack_tab,self.shell.ui("alpha.skin.tab_pack_preparation"))
        self.pack_name.textChanged.connect(self.refresh_pack_preparation)
        self.fx.projection_changed.connect(self.refresh_merge_plan)
        self.exclude_candidate.clicked.connect(lambda:self.edit_merge_intent("EXCLUDE"))
        self.restore_candidate.clicked.connect(lambda:self.edit_merge_intent("RESTORE"))
        self.force_candidate.clicked.connect(lambda:self.edit_merge_intent("FORCE_REQUEST"))
        self.force_ack.toggled.connect(self.update_buttons)
        self.palette.portrait_requested.connect(self.open_palette_portrait)
        split.addWidget(self.preview_tabs)
        split.setSizes([360,480])
        layout.addWidget(split,1)
        self.merge=QPushButton()
        self.merge.setEnabled(False)
        layout.addWidget(self.merge)
        self.load.clicked.connect(lambda:self.load_choices(None))
        self.next.clicked.connect(lambda:self.load_choices(self.page.next_cursor if self.page else None))
        self.search.returnPressed.connect(lambda:self.load_choices(None))
        self.search.textChanged.connect(self.picker_changed)
        self.hero_source.currentIndexChanged.connect(self.picker_changed)
        self.heroes.currentIndexChanged.connect(self.update_buttons)
        self.select.clicked.connect(self.select_hero)
        self.scan_scope.currentIndexChanged.connect(self.scope_changed)
        self.scan.clicked.connect(self.scan_current)
        self.cancel.clicked.connect(lambda:self.bridge.cancel(self.task_id))
        self.candidates.currentItemChanged.connect(self.show_candidate)
        self.candidates.itemChanged.connect(self.check_changed)
        self.preview_files.currentIndexChanged.connect(self.preview_file_changed)
        self.preview_load.clicked.connect(self.load_preview)
        self.candidate_search.textChanged.connect(self.render_candidates)
        for widget in (self.sort,self.direction,self.filter_source,self.filter_compatibility,self.filter_selected,self.filter_issue):
            widget.currentIndexChanged.connect(self.render_candidates)
        self.reset_filters.clicked.connect(self.reset_list_filters)
        self.select_visible.clicked.connect(lambda:self.bulk(True))
        self.deselect_visible.clicked.connect(lambda:self.bulk(False))
        self.clear_selection.clicked.connect(self.clear_selected)
        bridge.event.connect(self.update_buttons)
        bridge.completed.connect(self.completed)
        self.translate()
        self.hide()

    def language(self):
        return self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language

    def t(self,ko,en):return self.shell.tr_pair(ko,en)

    def conditions(self):
        return self.search.text(),self.hero_source.currentData(),self.language()

    def scope(self):
        value=self.scan_scope.currentData()
        kind,choice=value if isinstance(value,(list,tuple)) and len(value)==2 else ("all",None)
        if kind=="source":
            source=self.source_catalog.get(str(choice))
            if source is None:raise ValueError("source selection unavailable")
            return (source.source_type,),source.source_id
        return (SOURCE_TYPES if kind=="all" else tuple(s for s in SOURCE_TYPES if s.value==choice)),None

    def set_message(self,widget,key,**values):
        self._localized_messages[widget]=(key,values)
        text=self.shell.ui(key)
        message=text.format(**values) if values else text
        if widget is self.status:
            present_status_badge(widget,message,state=DataState.LOADING if self.task_id is not None else None)
        else:
            widget.setText(message)

    def clear_message(self,widget):
        self._localized_messages.pop(widget,None)
        widget.clear()

    def report_notice(self,widget,key,**values):
        self._report_messages[widget]=(key,values)
        text=self.shell.ui(key)
        widget.setPlainText(text.format(**values) if values else text)

    def report_text(self,widget,lines):
        self._report_messages.pop(widget,None)
        widget.setPlainText("\n".join(lines))

    def clear_report_text(self,widget):
        self._report_messages.pop(widget,None)
        widget.clear()

    def source_type_text(self,value):
        return self.shell.ui({"base_game":"label.base_game","local_mod":"label.local_mods","steam_mod":"label.steam_workshop_mods","user_custom":"label.user_custom_mods"}.get(value,value))

    def source_row_text(self,source):
        return f"{source.source_type.value} | {source.mod_id or self.shell.ui('alpha.skin.id_unavailable')} | {source.source_id}"

    def pack_row_text(self,inp):
        ref=inp.report.hero_ref
        return self.shell.ui("alpha.skin.pack_hero_row").format(data_id=ref.data_id,source_id=ref.source_id,record_id=ref.record_id,skins=len(inp.selected),fx=len(inp.fx_selection.enabled_ids))

    def config_row_text(self,row):
        if isinstance(row,SkinPlanRow):
            return self.shell.ui("alpha.skin.config_row").format(name=row.name,workspace_id=row.workspace_id,generation=row.generation,schema=row.schema_version,status=row.read_status)
        if isinstance(row,SkinPlanWorkspaceRow):
            return self.shell.ui("alpha.skin.attach_workspace").format(workspace_id=row.workspace_id,generation=row.generation,count=row.original_copy_count)
        return self.shell.ui("alpha.skin.new_volatile_configuration")

    def translate(self):
        self.palette.translate()
        self.fx.translate()
        for widget,(key,values) in tuple(self._report_messages.items()):self.report_notice(widget,key,**values)
        item=self.candidates.currentItem()
        candidate=item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        if self.report is not None and candidate in self.report.candidates:self.render_candidate_report(candidate)
        if self.resource_inspection is not None:self.render_resource_report()
        if self.merge_review is not None:self.render_merge_review()
        if all(x is not None for x in (self.merge_plan,self.destination_inspection,self.integrity_inspection,self.reference_inspection)):self.render_merge_plan()
        if self.preview_result is not None:self.render_original_preview(self.preview_result)
        if self.config_report_context is not None:self.render_config_report(*self.config_report_context)
        if all(x is not None for x in (self.pack_preparation,self.file_plan_review,self.metadata_review,self.artifact_preview)):
            self.present_pack_review()
        for inp in self.pack_session.inputs:
            relabel_choice(self.pack_heroes,inp.report.hero_ref.record_id,self.pack_row_text(inp))
        for kind in SOURCE_TYPES:relabel_choice(self.hero_source,kind.value,self.source_type_text(kind.value))
        for combo in (self.config_targets,self.filter_source,self.scan_scope):
            previous=combo.blockSignals(True)
            try:
                for i in range(combo.count()):
                    row=combo.itemData(i)
                    if combo is self.config_targets and isinstance(row,(SkinPlanRow,SkinPlanWorkspaceRow)):
                        combo.setItemText(i,self.config_row_text(row))
                    elif combo is self.filter_source and isinstance(row,str):
                        if row.startswith("type:"):combo.setItemText(i,self.source_type_text(row[5:]))
                        elif row.startswith("source:"):
                            source=next((r.source for r in self.report.sources if str(r.source.source_id)==row[7:]),None) if self.report is not None else None
                            if source is not None:combo.setItemText(i,self.source_row_text(source))
                    elif combo is self.scan_scope and isinstance(row,(tuple,list)) and len(row)==2:
                        if row[0]=="type":combo.setItemText(i,self.source_type_text(row[1]))
                        elif row[0]=="source" and row[1] in self.source_catalog:combo.setItemText(i,self.source_row_text(self.source_catalog[row[1]]))
            finally:combo.blockSignals(previous)
        for widget,(key,values) in tuple(self._localized_messages.items()):
            self.set_message(widget,key,**values)
        for widget,key in ((self.exclude_candidate,"alpha.skin.exclude_candidate"),(self.restore_candidate,"alpha.skin.restore_auto_review"),(self.force_candidate,"alpha.skin.request_slot_files"),(self.force_ack,"alpha.skin.slot_only_ack"),(self.config_list,"alpha.skin.list_configs"),(self.config_save,"alpha.skin.preview_config_save"),(self.config_apply,"alpha.skin.apply_memory_draft"),(self.config_load,"alpha.skin.load_recheck_config"),(self.config_confirm,"alpha.skin.confirm_draft_update"),(self.pack_add_hero,"alpha.skin.add_update_hero"),(self.pack_remove_hero,"alpha.skin.remove_hero"),(self.pack_clear_heroes,"alpha.skin.clear_heroes"),(self.pack_copy,"alpha.skin.request_unchanged_copy"),(self.pack_omit,"alpha.skin.request_omission"),(self.pack_reset,"alpha.skin.clear_selected_request"),(self.build_pack,"alpha.skin.build_pack_gated"),(self.pack_name_label,"alpha.skin.pack_name_local"),(self.pack_heroes_label,"alpha.skin.included_heroes"),(self.pack_requests_label,"alpha.skin.file_requests_review")):
            widget.setText(self.shell.ui(key))
        self.scan_scope.setItemText(0,self.shell.ui("alpha.skin.all_registered_sources"))
        for value,key in (("name","label.name"),("hero","alpha.skin.sort_hero"),("source","label.source"),("slot","alpha.skin.sort_original_slot"),("compatibility","alpha.skin.sort_compatibility")):
            relabel_choice(self.sort,value,self.shell.ui(key))
        for combo,value,key in ((self.direction,False,"alpha.skin.ascending"),(self.direction,True,"alpha.skin.descending"),
                (self.filter_source,"","alpha.skin.all_scanned_sources"),(self.filter_compatibility,"","alpha.skin.all_classifications"),
                (self.filter_selected,"","alpha.skin.all_selections"),(self.filter_selected,"selected","alpha.skin.selected"),
                (self.filter_selected,"unselected","alpha.skin.unselected"),(self.filter_issue,"","alpha.skin.all_issues"),
                (self.config_targets,None,"alpha.skin.new_volatile_configuration"),(self.preview_files,None,"alpha.skin.select_original_asset")):
            relabel_choice(combo,value,self.shell.ui(key))
        for index,key in enumerate(("alpha.skin.tab_details","alpha.skin.tab_original_preview","alpha.skin.tab_palette","alpha.skin.tab_resource_conflicts",
                "alpha.skin.tab_merge_review","alpha.skin.tab_fx_providers","alpha.skin.tab_merge_plan","alpha.skin.tab_configuration","alpha.skin.tab_pack_preparation")):
            self.preview_tabs.setTabText(index,self.shell.ui(key))
        self.pack_reason.setPlaceholderText(self.shell.ui("alpha.skin.request_reason"))
        relabel_choice(self.hero_source,None,self.shell.ui("field.all_sources"))
        relabel_choice(self.heroes,None,self.shell.ui("field.select_exact_hero"))
        self.heading.setText(self.shell.ui("alpha.skin.inventory_notice"))
        self.search.setPlaceholderText(self.shell.ui("hint.hero_name_or_id"))
        self.load.setText(self.shell.ui("action.load_heroes"))
        self.next.setText(self.shell.ui("action.next"))
        self.select.setText(self.shell.ui("alpha.skin.select_and_scan"))
        self.scan.setText(self.shell.ui("alpha.skin.reload_candidates"))
        self.cancel.setText(self.shell.ui("common.cancel"))
        self.merge.setText(self.shell.ui("alpha.skin.merge_gated"))
        self.preview_load.setText(self.shell.ui("alpha.skin.inspect_assets"))
        self.candidate_search.setPlaceholderText(self.shell.ui("alpha.skin.search_ids"))
        self.reset_filters.setText(self.shell.ui("alpha.skin.reset_filters"))
        self.select_visible.setText(self.shell.ui("alpha.skin.select_results"))
        self.deselect_visible.setText(self.shell.ui("alpha.skin.deselect_results"))
        self.clear_selection.setText(self.shell.ui("alpha.skin.clear_selection"))
        self.render_source_status()
        self.update_counts()
        if self.observed_language!=self.language():
            self.observed_language=self.language()
            self.invalidate("alpha.skin.language_reload")
        self.update_buttons()

    def show_route(self,route):
        was_active=self.active
        self.active=route=="hero.skin"
        if was_active and not self.active:
            self.pack_session.clear()
            self.present_pack_heroes("alpha.skin.route_clear")
            self.picker_current=False
            self.clear_context("alpha.skin.route_reload")
        self.setVisible(self.active)
        if not self.active and self.task_id is not None:self.bridge.cancel(self.task_id)
        self.update_buttons()

    def picker_changed(self,*_):
        self.picker_current=False
        self.clear_context("alpha.skin.search_reload")
        self.update_buttons()

    def clear_report(self,message):
        self.report=None
        self.comparison=None
        self.compatibility_assessment=None
        self.resource_inspection=None
        self.clear_report_text(self.resource_info)
        self.merge_review=None
        self.merge_plan=None
        self.destination_inspection=None
        self.integrity_inspection=None
        self.reference_inspection=None
        self.clear_pack_review()
        self.clear_report_text(self.plan_info)
        self.merge_notice_spec=("alpha.report.review_cleared",{}) if self.merge_intents else None
        self.merge_intents=()
        self.clear_report_text(self.merge_review_info)
        self.force_ack.setChecked(False)
        self.selection.suspend()
        self.visible_candidates=()
        self.palette.present(None,(),())
        self.fx.present(None)
        self.reset_preview(None)
        self.candidates.clear()
        self.clear_report_text(self.details)
        self.update_counts()
        self.source_status.clear()
        self.set_message(self.status,message)

    def reset_catalog(self):
        self.source_catalog={}
        self.scan_scope.blockSignals(True)
        while self.scan_scope.count()>1+len(SOURCE_TYPES):self.scan_scope.removeItem(self.scan_scope.count()-1)
        self.scan_scope.setCurrentIndex(0)
        self.scan_scope.blockSignals(False)

    def clear_context(self,message):
        self.hero_ref=None
        self.index_revision=None
        self.hero_names=()
        discarded=len(self.selection.selected_ids)
        self.selection.clear()
        self.selection_notice=("alpha.skin.previous_selection_cleared",discarded) if discarded else ""
        self.hero_label.clear()
        self.reset_catalog()
        self.clear_report(message)
        self.update_buttons()

    def invalidate(self,message):
        self.pack_session.clear()
        self.present_pack_heroes("alpha.skin.context_clear")
        self.picker_current=False
        self.clear_context(message)

    def scope_changed(self,*_):
        self.clear_report("alpha.skin.scope_reload")
        self.update_buttons()

    def submit(self,command,operation,requested):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        try:self.task_id=self.bridge.submit(command).operation_id
        except (ValueError,TypeError):
            self.invalidate("status.request_rejected")
            return
        self.operation=operation
        self.requested=requested
        self.set_message(self.status,"alpha.skin.loading_inventory" if operation=="scan" else "alpha.skin.loading_preview" if operation=="preview" else "alpha.skin.loading_heroes")
        self.update_buttons()

    def load_choices(self,cursor):
        if not self.load.isEnabled():return
        source=self.hero_source.currentData()
        types=SOURCE_TYPES if source is None else tuple(s for s in SOURCE_TYPES if s.value==source)
        self.picker_current=False
        self.clear_context("alpha.skin.loading_heroes")
        self.submit(ReadCommand(R.VIEW_LIST,query=Query("hero_list",self.language(),text=self.search.text(),page_request=PageRequest(24,cursor)),
            source_types=types),"list",self.conditions())

    def select_hero(self):
        if self.select.isEnabled():
            ref=self.heroes.currentData()
            self.open_exact(ref,self.page.index_revision,self.hero_name_catalog.get(ref,()))

    def open_exact(self,ref,revision,names=()):
        if not self.active or self.task_id is not None or not self.bridge.accepting or not isinstance(ref,RecordRef) or ref.entity_type!="hero_class" or ref.record_revision is None:return
        self.clear_context("label.loading_exact_hero")
        if not self.pack_session.accept_revision(revision):
            self.present_pack_heroes("alpha.skin.index_clear")
        self.hero_ref,self.index_revision=ref,revision
        self.hero_names=tuple(v for v in names if isinstance(v,str) and v.strip())
        self.hero_label.setText(f"{self.hero_names[0] if self.hero_names else ref.data_id} | {ref.data_id} | {ref.source.value} | {ref.source_id} | {ref.record_id} | r{ref.record_revision}")
        self.scan_current()

    def scan_current(self):
        if not self.active or self.task_id is not None or not self.bridge.accepting or self.hero_ref is None:return
        try:types,sid=self.scope()
        except ValueError:
            self.invalidate("alpha.skin.scope_unavailable")
            return
        item=self.candidates.currentItem()
        self.preferred=item.data(Qt.ItemDataRole.UserRole).candidate_id if item is not None else None
        self.clear_report("status.loading")
        self.expected=(self.hero_ref,self.index_revision,types,sid)
        self.submit(ReadCommand(R.HERO_SKINS,record_ref=self.hero_ref,expected_index_revision=self.index_revision,source_types=types,skin_source_id=sid),
            "scan",(self.conditions(),types,sid))

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            # Conservative invalidation: unknown external work could change
            # source registration, index or game language; no stale display.
            if self.page is not None or self.hero_ref is not None or self.pack_session.inputs:self.invalidate("alpha.skin.other_task_reload")
            return
        operation=self.operation
        self.task_id=None
        self.operation=None
        if operation=="config":
            self.complete_config(result)
            self.update_buttons()
            return
        if operation=="preview":
            self.complete_preview(result)
            self.update_buttons()
            return
        if not self.active or result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
            self.invalidate(result.errors[0].message_key if result.errors else "status.cancelled_unavailable")
            return
        if operation=="list" and self.requested==self.conditions() and isinstance(result.data,Page) and all(isinstance(r,HeroCandidateItem) for r in result.data.items):
            self.page=result.data
            if not self.pack_session.accept_revision(self.page.index_revision):
                self.present_pack_heroes("alpha.skin.index_clear")
            self.heroes.clear()
            self.hero_name_catalog={}
            self.heroes.addItem(self.shell.ui("field.select_exact_hero"),None)
            for row in self.page.items:
                if row.record_ref is not None and not row.candidate.stale:
                    ref=row.record_ref
                    self.heroes.addItem(f"{row.display_name or ref.data_id} | {ref.source.value} | {ref.source_id}",ref)
                    self.hero_name_catalog[ref]=tuple(v for v in (row.display_name,*row.search_names,*row.registered_names) if isinstance(v,str) and v)
            self.picker_current=True
            if self.page.total is None:self.set_message(self.status,"alpha.skin.partial_hero_coverage")
            else:self.set_message(self.status,"alpha.skin.hero_candidates",count=self.page.total)
        elif operation=="scan" and self.expected is not None and isinstance(result.data,SkinScanResult):
            ref,revision,types,sid=self.expected
            valid=(self.requested==(self.conditions(),types,sid) and self.scope()==(types,sid)
                and result.revision is not None and result.revision.index_revision==revision
                and (result.data.hero_ref,result.data.index_revision)==(ref,revision)
                and all(row.source.source_type in types and (sid is None or row.source.source_id==sid)
                    and all(c.target_hero==ref and c.source==row.source for c in row.candidates) for row in result.data.sources))
            if not valid:self.invalidate("alpha.skin.stale_response")
            else:self.present(result.data,types,sid)
        else:self.invalidate("label.unexpected_response")
        self.update_buttons()

    def present(self,report,types,sid):
        try:dropped=self.selection.accept(report)
        except (ValueError,TypeError):
            self.invalidate("alpha.skin.ambiguous_candidates")
            return
        if dropped:self.selection_notice=("alpha.skin.changed_selection_removed",dropped)
        if not self.pack_session.accept_report(report):
            self.present_pack_heroes("alpha.skin.hero_source_clear")
        self.report=report
        self.fx.present(report)
        if types==SOURCE_TYPES and sid is None:
            self.reset_catalog()
            self.scan_scope.blockSignals(True)
            for row in report.sources:
                source=row.source
                self.source_catalog[str(source.source_id)]=source
                label=self.source_row_text(source)
                self.scan_scope.addItem(label,("source",str(source.source_id)))
            self.scan_scope.blockSignals(False)
        self.set_message(self.status,"alpha.skin.scan_summary",count=len(report.candidates),coverage=report.coverage,default_id=report.default_skin_id or "UNKNOWN",reason=report.default_reason)
        self.render_source_status()
        previous=self.filter_source.currentData()
        self.filter_source.blockSignals(True)
        self.filter_source.clear()
        self.filter_source.addItem(self.shell.ui("alpha.skin.all_scanned_sources"),"")
        for kind in SOURCE_TYPES:self.filter_source.addItem(self.source_type_text(kind.value),"type:"+kind.value)
        for row in report.sources:
            source=row.source
            self.filter_source.addItem(self.source_row_text(source),"source:"+str(source.source_id))
        idx=self.filter_source.findData(previous)
        self.filter_source.setCurrentIndex(max(0,idx))
        self.filter_source.blockSignals(False)
        self.render_candidates()

    def render_source_status(self):
        if self.report is None:return
        ui=self.shell.ui
        self.source_status.setPlainText("\n".join(self.source_row_text(row.source)+f" | r{row.source.source_revision} | {row.inventory_status} | "+ui("label.candidates")+str(len(row.candidates))+"\n"+" / ".join(row.diagnostics) for row in self.report.sources))

    def list_filters(self):
        source=self.filter_source.currentData() or ""
        return SkinListFilter(self.candidate_search.text(),self.sort.currentData(),bool(self.direction.currentData()),
            source_type=source[5:] if source.startswith("type:") else "",
            source_id=source[7:] if source.startswith("source:") else "",
            compatibility=self.filter_compatibility.currentData() or "",selection=self.filter_selected.currentData() or "",
            issue=self.filter_issue.currentData() or "")

    def render_candidates(self,*_):
        if self.rendering:return
        self.rendering=True
        try:
            current=self.candidates.currentItem()
            preferred=current.data(Qt.ItemDataRole.UserRole).candidate_id if current is not None else self.preferred
            self.visible_candidates=self.selection.visible(self.list_filters(),self.hero_names)
            self.candidates.blockSignals(True)
            self.candidates.clear()
            chosen=None
            ids=self.selection.selected_ids
            sources={row.source.source_id:row for row in self.report.sources} if self.report else {}
            for candidate in self.visible_candidates:
                item=QListWidgetItem(f"{folder_name(candidate)} | {candidate.original_slot} | {candidate.source.source_type.value} | {candidate.source.mod_id or candidate.source.source_id} | {candidate.classification} | {issue_status(candidate,sources[candidate.source.source_id])}")
                item.setData(Qt.ItemDataRole.UserRole,candidate)
                item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked if candidate.candidate_id in ids else Qt.CheckState.Unchecked)
                self.candidates.addItem(item)
                if candidate.candidate_id==preferred:chosen=item
            if chosen is not None:self.candidates.setCurrentItem(chosen)
        finally:
            self.candidates.blockSignals(False)
            self.rendering=False
        self.show_candidate(self.candidates.currentItem())
        self.palette.present(self.report,self.selection.selected_candidates,self.visible_candidates)
        self.update_resource_inspection()
        self.update_counts()
        self.update_buttons()

    def update_counts(self):
        total=len(self.report.candidates) if self.report else 0
        ids=self.selection.selected_ids
        visible=sum(c.candidate_id in ids for c in self.visible_candidates)
        self.counts.setText(self.shell.ui("alpha.skin.selection_counts").format(total=total,results=len(self.visible_candidates),selected=len(ids),visible=visible)
            +(" | "+self.shell.ui(self.selection_notice[0]).format(count=self.selection_notice[1]) if self.selection_notice else ""))

    def selection_ready(self):
        return self.active and self.task_id is None and self.bridge.accepting and self.report is not None and self.selection.report==self.report

    def check_changed(self,item):
        if self.rendering or not self.selection_ready():return
        candidate=item.data(Qt.ItemDataRole.UserRole)
        if candidate not in self.visible_candidates:return
        self.selection.set_selected((candidate.candidate_id,),item.checkState()==Qt.CheckState.Checked)
        self.selection_notice=""
        self.render_candidates()

    def bulk(self,checked):
        if not self.selection_ready():return
        # Snapshot current result once. Selection filter can change after action.
        self.selection.set_selected(tuple(c.candidate_id for c in self.visible_candidates),checked)
        self.selection_notice=""
        self.render_candidates()

    def clear_selected(self):
        if not self.selection_ready():return
        self.selection.clear_selected()
        self.selection_notice=""
        self.render_candidates()

    def reset_list_filters(self):
        widgets=(self.candidate_search,self.sort,self.direction,self.filter_source,self.filter_compatibility,self.filter_selected,self.filter_issue)
        for w in widgets:w.blockSignals(True)
        try:
            self.candidate_search.clear()
            for w in widgets[1:]:w.setCurrentIndex(0)
        finally:
            for w in widgets:w.blockSignals(False)
        self.render_candidates()

    def show_candidate(self,item,*_):
        self.clear_report_text(self.details)
        self.comparison=None
        self.compatibility_assessment=None
        candidate=item.data(Qt.ItemDataRole.UserRole) if item is not None and self.report is not None else None
        if candidate is None or candidate not in self.report.candidates:
            self.reset_preview(None)
            return
        if self.preview_candidate!=candidate:self.reset_preview(candidate)
        try:
            assessment=assess_compatibility(self.report,candidate)
        except (ValueError,TypeError):
            pass
        else:
            self.comparison=assessment.comparison
            self.compatibility_assessment=assessment
        self.render_candidate_report(candidate)

    def render_candidate_report(self,candidate):
        ui=self.shell.ui
        row=next(s for s in self.report.sources if s.source==candidate.source)
        lines=[ui("alpha.source.candidate")+f": {candidate.candidate_id}",ui("alpha.skin.sort_hero")+f": {candidate.target_hero.data_id} | {candidate.target_hero.record_id}",
            ui("label.source")+f": {candidate.source.source_type.value} | {candidate.source.source_id} | "+str(candidate.source.mod_id or ui("alpha.skin.id_unavailable")),
            ui("alpha.report.folder")+f": {candidate.relative_folder}",ui("alpha.palette.original")+f": {candidate.original_slot} | "+ui("label.prefix")+f": {candidate.prefix}",
            ui("alpha.report.association")+f": {candidate.association}",ui("alpha.report.portrait")+f": {candidate.portrait_status} ("+ui("alpha.report.preview_not_loaded")+")",
            ui("alpha.palette.default_observation")+f": {candidate.observed_default}",ui("alpha.report.classification")+f": {candidate.classification}",
            ui("alpha.fx.effective_files")+f": {candidate.effective_files_status}",ui("alpha.fx.runtime")+f": {candidate.runtime_status}",
            ui("alpha.report.inventory_issues")+f": {issue_status(candidate,row)}",ui("alpha.report.selection_intent")+f": {'SELECTED' if candidate.candidate_id in self.selection.selected_ids else 'UNSELECTED'}"+ui("label.session_only"),
            ui("alpha.skin.merge_gated")+" | BLOCKED",ui("alpha.report.candidate_files")]
        for resource in candidate.files:
            lines.append(f"{resource.role} | {resource.ref.path} | SHA-256 {resource.ref.fingerprint.digest}")
        lines.append(ui("alpha.report.shared"))
        for resource in row.shared_resources:
            lines.append(f"{resource.role} | {resource.ref.path} | SHA-256 {resource.ref.fingerprint.digest}")
        lines.append(ui("alpha.report.spine_comparison"))
        comparison=self.comparison
        assessment=self.compatibility_assessment
        if comparison is None or assessment is None:
            lines.append(ui("alpha.report.comparison_mismatch"))
        else:
            baseline=comparison.baseline_source
            lines.extend((ui("alpha.report.baseline")+f": {comparison.baseline_status} | {baseline.source_type.value if baseline else 'UNKNOWN'} | {baseline.source_id if baseline else 'UNKNOWN'}",
                ui("alpha.report.baseline_folder")+f": {comparison.baseline_folder or 'UNKNOWN'}",
                ui("alpha.report.pattern")+f": {comparison.observed_pattern}",
                ui("alpha.report.classification")+f": {comparison.classification} | "+ui("alpha.fx.runtime")+f": {comparison.runtime_status} | "+ui("alpha.skin.merge_gated")+" | BLOCKED",
                " / ".join(comparison.reasons),
                ui("alpha.report.scope")+f": {assessment.scope_status} | "+ui("alpha.report.structure")+f": {assessment.structure_status} | "+ui("alpha.report.visual")+f": {assessment.visual_correctness}",
                " / ".join(assessment.reasons)))
            # Bound UI text; the full comparison remains in the current DTO.
            for change in comparison.rows[:200]:
                lines.append(f"{change.scope} | {change.path} | {change.status}")
                for label,resources in ((ui("alpha.report.baseline"),change.baseline),(ui("alpha.pack.observations"),change.observed)):
                    for resource in resources[:4]:
                        ref=resource.ref
                        lines.append(f"  {label}: {ref.source_id} | {ref.path} | SHA-256 {ref.fingerprint.digest if ref.fingerprint else 'UNKNOWN'}")
                    if len(resources)>4:lines.append(f"  {label}: "+ui("alpha.report.ambiguous_refs"))
            if len(comparison.rows)>200:lines.append(ui("alpha.fx.first_paths").format(count=len(comparison.rows)))
        self.report_text(self.details,lines)

    def open_palette_portrait(self,candidate):
        if not self.selection_ready() or candidate not in self.visible_candidates or candidate.portrait_ref is None:return
        for i in range(self.candidates.count()):
            item=self.candidates.item(i)
            if item.data(Qt.ItemDataRole.UserRole)==candidate:
                self.candidates.setCurrentItem(item)
                self.reset_preview(candidate)
                self.preview_tabs.setCurrentIndex(1)
                self.load_preview()
                return

    def update_resource_inspection(self):
        self.merge_plan=None
        self.destination_inspection=None
        self.integrity_inspection=None
        self.reference_inspection=None
        self.clear_pack_review()
        self.clear_report_text(self.plan_info)
        self.resource_inspection=None
        self.clear_report_text(self.resource_info)
        self.merge_review=None
        self.clear_report_text(self.merge_review_info)
        if self.report is None:return
        try:
            report=inspect_skin_resources(self.report,self.selection.selected_candidates,preview=self.preview_result)
        except (ValueError,TypeError):
            self.report_notice(self.resource_info,"alpha.report.review_unavailable")
            self.report_notice(self.merge_review_info,"alpha.report.review_unavailable")
            return
        self.resource_inspection=report
        self.render_resource_report()
        self.update_merge_review()

    def render_resource_report(self):
        report=self.resource_inspection
        ui=self.shell.ui
        lines=[ui("alpha.fx.original_paths_only")+f" | "+ui("alpha.skin.selected")+f" {len(report.selected)} | "+ui("alpha.report.outside_scan")+f" {len(report.out_of_scope)}",
            ui("alpha.report.potential_only"),
            ui("alpha.fx.merge_export_blocked"), " / ".join(report.blockers)]
        for row in report.collisions[:200]:
            lines.append(f"{row.status} | {row.path}")
            for claim in row.claims[:4]:
                ref=claim.resource.ref
                lines.append(f"  {claim.scope} | {claim.resource.role} | {claim.source.source_id} | {ref.path} | SHA-256 {ref.fingerprint.digest if ref.fingerprint else 'UNKNOWN'} | {len(claim.candidates)} "+ui("alpha.source.candidate"))
            if len(row.claims)>4:lines.append("  "+ui("alpha.fx.additional_claims"))
        if len(report.collisions)>200:lines.append(ui("alpha.fx.first_paths").format(count=len(report.collisions)))
        lines.append(ui("alpha.report.dependency")+f" | {report.preview_candidate_id or 'NONE'} | {report.preview_status}")
        for d in report.dependencies:
            lines.append(f"{d.kind} | {d.origin.path} -> {d.target.path if d.target else 'UNKNOWN'} | {d.declaration} | {d.status} | {d.details}")
        lines.append(ui("display.state.unverified")+": "+" / ".join(report.unverified_checks))
        self.report_text(self.resource_info,lines)

    def current_review_candidate(self):
        item=self.candidates.currentItem()
        c=item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        return c if c is not None and self.report is not None and c in self.report.candidates and c.candidate_id in self.selection.selected_ids else None

    def edit_merge_intent(self,mode):
        c=self.current_review_candidate()
        if c is None or not self.active or self.task_id is not None or not self.bridge.accepting:return
        previous=tuple(i for i in self.merge_intents if i.candidate!=c)
        try:
            if mode=="EXCLUDE":intent=request_exclusion(self.report,self.selection.selected_candidates,c)
            elif mode=="FORCE_REQUEST":intent=request_force(self.report,self.selection.selected_candidates,c,
                slot_request_files(c),confirmed=self.force_ack.isChecked())
            elif mode=="RESTORE":intent=None
            else:raise ValueError("unsupported request")
        except (ValueError,TypeError):
            self.merge_notice_spec=("alpha.report.review_rejected",{})
        else:
            self.merge_intents=previous+((intent,) if intent is not None else ())
            self.merge_notice_spec=("alpha.report.review_recorded",{})
        self.update_merge_review()
        self.update_buttons()

    def update_merge_review(self):
        self.merge_plan=None
        self.destination_inspection=None
        self.integrity_inspection=None
        self.reference_inspection=None
        self.clear_pack_review()
        self.clear_report_text(self.plan_info)
        self.merge_review=None
        self.clear_report_text(self.merge_review_info)
        self.force_ack.blockSignals(True)
        self.force_ack.setChecked(False)
        self.force_ack.blockSignals(False)
        if self.report is None:return
        try:
            self.merge_intents,dropped=reconcile_intents(self.report,self.selection.selected_candidates,self.merge_intents)
            if dropped:self.merge_notice_spec=("alpha.report.review_stale",{"count":len(dropped)})
            result=review_merge(self.report,self.selection.selected_candidates,self.merge_intents,preview=self.preview_result)
        except (ValueError,TypeError):
            self.report_notice(self.merge_review_info,"alpha.report.review_unavailable")
            return
        self.merge_review=result
        self.render_merge_review()
        self.refresh_merge_plan()

    def render_merge_review(self):
        result=self.merge_review
        ui=self.shell.ui
        lines=[ui("alpha.skin.selected")+f" {len(result.selected)} | "+ui("alpha.pack.considered")+f" {len(result.considered)} | "+ui("alpha.report.excluded")+f" {len(result.selected)-len(result.considered)}",
            ui("alpha.report.session_review")]
        if self.merge_notice_spec is not None:
            key,values=self.merge_notice_spec
            lines.append(ui(key).format(**values))
        for r in result.rows[:200]:
            lines.append(f"{r.candidate.relative_folder} | {r.candidate.source.source_id} | {r.candidate.candidate_id} | {r.intent} | {r.classification} | {r.review_status} | {r.merge_status}")
            lines.append("  "+" / ".join(r.reasons))
            for f in r.requested_files[:200]:lines.append("  "+ui("alpha.pack.requested")+f": {f.path} | SHA-256 {f.fingerprint.digest}")
            if len(r.requested_files)>200:lines.append("  "+ui("alpha.pack.additional_rows"))
        if len(result.rows)>200:lines.append(ui("alpha.fx.first_observations").format(count=len(result.rows)))
        self.report_text(self.merge_review_info,lines)

    def refresh_merge_plan(self):
        self.merge_plan=None
        self.destination_inspection=None
        self.integrity_inspection=None
        self.reference_inspection=None
        self.clear_pack_review()
        self.clear_report_text(self.plan_info)
        if self.report is None or self.palette.manual is None or self.merge_review is None or self.fx.selection is None or self.fx.priority is None:
            return
        try:
            plan=project_hero_merge(HeroPlanInput(self.report,self.selection.selected_candidates,self.palette.manual,
                self.merge_intents,self.fx.selection,self.fx.priority,self.preview_result))
            request=make_integrity_request(plan)
            destinations=request.destinations
            integrity=inspect_integrity(request)
            references=inspect_reference_changes(request)
        except (ValueError,TypeError):
            self.report_notice(self.plan_info,"alpha.report.merge_draft_unavailable")
            return
        self.merge_plan=plan
        self.destination_inspection=destinations
        self.integrity_inspection=integrity
        self.reference_inspection=references
        self.render_merge_plan()
        self.refresh_pack_preparation()

    def render_merge_plan(self):
        plan=self.merge_plan
        destinations=self.destination_inspection
        integrity=self.integrity_inspection
        references=self.reference_inspection
        ui=self.shell.ui
        lines=[f"{plan.hero_ref.data_id} | {plan.hero_ref.record_id} | "+ui("common.index_revision")+f" r{plan.index_revision} | {plan.status}",
            ui("alpha.skin.selected")+f" {len(plan.review.selected)} | "+ui("alpha.pack.considered")+f" {len(plan.review.considered)} | FX "+ui("alpha.fx.enabled_requests")+f" {len(plan.fx.priority_result.selection.enabled)}",
            ui("alpha.report.observation_draft"),
            ui("alpha.pack.staging_blocked")+" | "+ui("alpha.fx.merge_export_blocked")," / ".join(plan.blockers)]
        for r in plan.candidates[:200]:
            lines.append(f"{r.candidate.source.source_id} | {r.candidate.relative_folder} | "+ui("alpha.palette.original")+f" {r.original_slot} | "+ui("alpha.pack.requested")+f" {r.requested_slot or 'UNKNOWN'} | "+ui("alpha.pack.checked")+f" {r.checked_slot or 'UNKNOWN'} | {r.intent} | {r.review_status} | "+ui("alpha.report.destination_unknown"))
            lines.append("  "+" / ".join(r.slot_issues+r.review_reasons))
        for o in plan.observations[:200]:
            f=o.resource.ref
            lines.append(f"{o.scope} | {o.source.source_id} | {f.path} | SHA-256 {f.fingerprint.digest if f.fingerprint else 'UNKNOWN'} | "+ui("alpha.report.destination_unknown"))
        if len(plan.candidates)>200 or len(plan.observations)>200:lines.append(ui("alpha.pack.additional_rows"))
        lines.append("FX | "+ui("alpha.fx.original_paths_only")+f" | {plan.fx.status} | {len(plan.fx.priority_result.paths)}")
        for row in plan.fx.priority_result.paths[:200]:
            lines.append(f"FX | {row.path} | {row.status} | "+ui("alpha.report.destination_unknown"))
        if len(plan.fx.priority_result.paths)>200:lines.append(ui("alpha.pack.additional_rows"))
        lines.extend(("",ui("alpha.report.destination_inspection")+f" | {destinations.status} | "+ui("alpha.report.mapped")+f" {sum(r.path is not None for r in destinations.rows)} / {len(destinations.rows)} | "+ui("alpha.report.collisions")+f" {len(destinations.collisions)}",
            " / ".join(destinations.blockers),
            ui("alpha.report.no_rule"),
            ui("alpha.report.graph_required")))
        for d in destinations.rows[:200]:
            lines.append(ui("alpha.report.destination")+f" | {d.source.source_id} | {d.resource.ref.path} -> {d.path or 'UNKNOWN'} | {d.status}")
        for collision in destinations.collisions[:200]:
            lines.append(f"{collision.status} | {' / '.join(collision.paths)}")
        for ref in destinations.references[:200]:
            lines.append(f"{ref.status} | {ref.file.path} -> {ref.destination}")
        lines.extend(("",ui("alpha.report.reference_inspection")+f" | {references.status} | "+ui("alpha.report.supplied_edges")+f" {len(references.impacts)} | "+ui("alpha.report.unexamined")+f" {len(references.unexamined_files)}",
            " / ".join(references.blockers),
            ui("alpha.report.no_graph")))
        for impact in references.impacts[:200]:
            ev=impact.evidence
            lines.append(ui("alpha.report.reference_inspection")+f" | {ev.origin.source.source_id} | {ev.origin.file.path} -> {ev.target.source.source_id} | {ev.target.file.path} | {impact.status}")
            lines.append("  "+ui("alpha.report.owner_destination")+f" {impact.owner_destination or 'UNKNOWN'} | "+ui("alpha.report.target_destination")+f" {impact.target_destination or 'UNKNOWN'} | "+ui("alpha.report.resolves_to")+f" {impact.unchanged_resolution or 'UNKNOWN'}")
        if len(references.impacts)>200:lines.append(ui("alpha.pack.additional_rows"))
        lines.extend(("",ui("alpha.report.integrity")+f" | {integrity.status} | {len(integrity.rows)} "+ui("alpha.pack.observations"),
            ui("alpha.report.no_live_probe"),
            " / ".join(integrity.blockers),
            ui("alpha.report.baseline_invalidated")+f": {integrity.baseline_invalidated} | "+ui("alpha.report.recheck")+f": {integrity.recheck_required}"))
        for finding in integrity.findings[:200]:
            target=finding.target
            lines.append(ui("alpha.report.integrity")+": "+ui("alpha.pack.validation_finding")+f" | {finding.severity} | {finding.code}"+(f" | {target.source.source_id} | {target.file.path}" if target else ""))
        if len(integrity.findings)>200:lines.append(ui("alpha.pack.additional_rows"))
        for row in integrity.rows[:200]:
            t=row.target
            lines.append(ui("alpha.report.integrity")+f" | {t.source.source_id} | {t.file.path} | {row.existence} | {row.readability} | {row.digest} | {row.path_safety}")
        if len(integrity.rows)>200:lines.append(ui("alpha.pack.additional_rows"))
        self.report_text(self.plan_info,lines)

    def present_pack_heroes(self,message=None):
        previous=self.pack_heroes.currentData()
        self.pack_heroes.blockSignals(True)
        self.pack_heroes.clear()
        for inp in self.pack_session.inputs:
            ref=inp.report.hero_ref
            self.pack_heroes.addItem(self.pack_row_text(inp),ref.record_id)
        idx=self.pack_heroes.findData(previous)
        if idx>=0:self.pack_heroes.setCurrentIndex(idx)
        self.pack_heroes.blockSignals(False)
        if message:self.set_message(self.pack_hero_notice,message)
        elif self.pack_session.inputs:self.set_message(self.pack_hero_notice,"alpha.skin.captured_heroes",count=len(self.pack_session.inputs))
        else:self.set_message(self.pack_hero_notice,"alpha.skin.no_captured_heroes")
        self.update_pack_hero_buttons()

    def update_pack_hero_buttons(self,*_):
        if not hasattr(self,"pack_clear_heroes"):return
        ready=self.active and self.task_id is None and self.bridge.accepting
        current=ready and self.merge_plan is not None and self.report is not None and self.merge_plan.inputs.report==self.report
        inp=self.merge_plan.inputs if current else None
        eligible=bool(inp and (inp.selected or inp.fx_selection.enabled_ids)
            and all(c in inp.report.candidates for c in inp.selected))
        self.pack_add_hero.setEnabled(eligible)
        self.pack_heroes.setEnabled(ready and bool(self.pack_session.inputs))
        self.pack_remove_hero.setEnabled(ready and self.pack_heroes.currentData() is not None)
        self.pack_clear_heroes.setEnabled(ready and bool(self.pack_session.inputs))

    def capture_pack_hero(self):
        self.update_pack_hero_buttons()
        if not self.pack_add_hero.isEnabled():return
        try:self.pack_session.capture(self.merge_plan.inputs)
        except (ValueError,TypeError):
            self.present_pack_heroes("alpha.skin.capture_rejected")
            self.refresh_pack_preparation()
            return
        self.present_pack_heroes()
        self.refresh_pack_preparation()

    def remove_pack_hero(self):
        self.update_pack_hero_buttons()
        if not self.pack_remove_hero.isEnabled():return
        self.pack_session.remove(self.pack_heroes.currentData())
        self.present_pack_heroes()
        self.refresh_pack_preparation()

    def clear_pack_heroes(self):
        self.update_pack_hero_buttons()
        if not self.pack_clear_heroes.isEnabled():return
        self.pack_session.clear()
        self.present_pack_heroes()
        self.refresh_pack_preparation()

    def clear_pack_review(self):
        self.config_preview=None
        self.config_preview_binding=None
        self.config_confirm.setChecked(False)
        self.pack_preparation=None
        self.file_plan_review=None
        self.metadata_review=None
        self.artifact_preview=None
        self.clear_report_text(self.pack_info)
        self.pack_claims.blockSignals(True)
        self.pack_claims.clear()
        self.pack_claims.blockSignals(False)
        self.pack_reason.clear()
        self.clear_message(self.pack_decision_notice)
        self.update_pack_request_buttons()
        self.update_pack_hero_buttons()
        self.update_config_buttons()

    def update_pack_request_buttons(self,*_):
        if not hasattr(self,"pack_reset"):return
        ready=(self.active and self.task_id is None and self.bridge.accepting
               and self.file_plan_review is not None and self.pack_preparation is not None)
        claim=self.pack_claims.currentData()
        current=ready and claim is not None and claim in self.pack_preparation.claims
        reason=self.pack_reason.text()
        valid_reason=bool(reason.strip()) and not any(ord(ch)<32 for ch in reason)
        row=claim.observation if current else None
        mapped=bool(row and row.path is not None and row.status in ("HYPOTHETICAL_DESTINATION","FX_TENTATIVE_TOP"))
        self.pack_claims.setEnabled(ready and self.pack_claims.count()>0)
        self.pack_reason.setEnabled(current)
        self.pack_copy.setEnabled(current and valid_reason and mapped)
        self.pack_omit.setEnabled(current and valid_reason)
        self.pack_reset.setEnabled(current and any(d.claim==claim for d in self.file_plan_review.decisions))

    def edit_pack_request(self,mode):
        self.update_pack_request_buttons()
        controls={"COPY_UNCHANGED":self.pack_copy,"OMIT":self.pack_omit,"CLEAR":self.pack_reset}
        if mode not in controls or not controls[mode].isEnabled():return
        claim=self.pack_claims.currentData()
        decisions=tuple(d for d in self.file_plan_review.decisions if d.claim!=claim)
        if mode!="CLEAR":decisions+=(FileDecision(claim,mode,self.pack_reason.text()),)
        try:
            file_plan=review_file_plan(self.pack_preparation,decisions)
            metadata=review_metadata_generation(file_plan)
            artifacts=prepare_artifact_preview(metadata)
        except (ValueError,TypeError):
            self.set_message(self.pack_decision_notice,"alpha.skin.claim_rejected")
            return
        self.file_plan_review=file_plan
        self.metadata_review=metadata
        self.artifact_preview=artifacts
        self.config_preview=None
        self.config_preview_binding=None
        self.config_confirm.setChecked(False)
        self.set_message(self.pack_decision_notice,"alpha.skin.review_updated")
        self.present_pack_review()
        self.update_pack_request_buttons()
        self.update_config_buttons()

    def refresh_pack_preparation(self,*_):
        self.clear_pack_review()
        if not self.pack_session.inputs and (self.merge_plan is None or self.integrity_inspection is None):return
        try:
            inputs=self.pack_session.inputs or (self.merge_plan.inputs,)
            evidence=() if self.pack_session.inputs else (HeroBuildEvidence(self.integrity_inspection.request),)
            pack=prepare_pack(self.pack_name.text(),inputs,evidence=evidence)
            file_plan=review_file_plan(pack)
            metadata=review_metadata_generation(file_plan)
            artifacts=prepare_artifact_preview(metadata)
        except (ValueError,TypeError):
            self.report_notice(self.pack_info,"alpha.pack.unavailable")
            return
        self.pack_preparation=pack
        self.file_plan_review=file_plan
        self.metadata_review=metadata
        self.artifact_preview=artifacts
        self.pack_claims.blockSignals(True)
        for claim in pack.claims:
            row=claim.observation
            self.pack_claims.addItem(f"{claim.hero_id} | {row.scope} | {row.resource.ref.path} | {row.source.source_id} -> {row.path or 'UNKNOWN'}",claim)
        self.pack_claims.blockSignals(False)
        self.present_pack_review()
        self.update_pack_request_buttons()
        self.update_pack_hero_buttons()
        self.update_config_buttons()

    def present_pack_review(self):
        pack=self.pack_preparation
        file_plan=self.file_plan_review
        metadata=self.metadata_review
        artifacts=self.artifact_preview
        ui=self.shell.ui
        lines=[ui("alpha.pack.name")+f" | {pack.name.status}",
            ui("alpha.skin.included_heroes")+f" | {len(pack.heroes)} | "+ui("alpha.pack.captured" if self.pack_session.inputs else "alpha.pack.current"),
            ui("alpha.pack.no_binding"),
            f"{pack.status} | "+ui("alpha.pack.staging_blocked")," / ".join(pack.blockers)]
        for review in pack.heroes:
            draft=review.draft
            lines.append(f"{draft.hero_ref.data_id} | {draft.hero_ref.source_id} | {draft.hero_ref.record_id} | "+ui("alpha.skin.selected")+f" {len(draft.review.selected)} | "+ui("alpha.pack.considered")+f" {len(draft.review.considered)} | FX "+ui("alpha.fx.enabled_requests")+f" {len(draft.inputs.fx_selection.enabled)}")
            for row in draft.candidates[:200]:
                lines.append(f"{row.candidate.relative_folder} | "+ui("alpha.pack.requested")+f" {row.requested_slot or 'UNKNOWN'} | "+ui("alpha.pack.checked")+f" {row.checked_slot or 'UNKNOWN'} | {row.review_status}")
            if len(draft.candidates)>200:lines.append(ui("alpha.pack.additional_rows"))
        for source in pack.sources[:200]:
            lines.append(ui("label.source")+f" {source.source.source_id} | {source.source.source_type.value} | Mod ID {source.source.mod_id or 'UNKNOWN'} | {source.dependency_status} | {' / '.join(source.uses)}")
        if len(pack.sources)>200:lines.append(ui("alpha.pack.additional_rows"))
        for claim in pack.claims[:200]:
            row=claim.observation
            lines.append(ui("alpha.pack.observed_claim")+f" | {row.scope} | {row.resource.role} | {row.source.source_id} | {row.resource.ref.path} -> {row.path or 'UNKNOWN'} | {row.status}")
        if len(pack.claims)>200:lines.append(ui("alpha.pack.additional_rows"))
        lines.extend(("",ui("alpha.pack.file_review")+f" | {file_plan.status} | {len(file_plan.rows)} "+ui("alpha.pack.observations"),
            ui("alpha.pack.session_requests").format(count=len(file_plan.decisions)),
            " / ".join(file_plan.blockers)))
        for row in file_plan.rows[:200]:
            lines.append(ui("alpha.pack.file_decision")+f" | {row.claim.observation.resource.ref.path} | {row.decision} | {row.status} | {row.reason}")
        if len(file_plan.rows)>200:lines.append(ui("alpha.pack.additional_rows"))
        lines.append(ui("alpha.pack.required_coverage"))
        for row in file_plan.required_coverage[:200]:
            lines.append(ui("alpha.pack.required_row")+f" | {row.hero_id} | {row.target.file.path} | {row.status}")
        if len(file_plan.required_coverage)>200:lines.append(ui("alpha.pack.additional_rows"))
        for hero in pack.heroes:
            lines.append(ui("alpha.pack.validation_detail")+f" | {hero.draft.hero_ref.data_id} | "+ui("alpha.pack.independent_a14"))
            for finding in hero.integrity.findings[:200]:
                path=finding.target.file.path if finding.target else "PACK_CONTEXT"
                lines.append(ui("alpha.pack.validation_finding")+f" | {finding.severity} | {finding.code} | {path}")
            if len(hero.integrity.findings)>200:lines.append(ui("alpha.pack.additional_rows"))
            for collision in hero.integrity.request.destinations.collisions[:200]:
                lines.append(ui("alpha.pack.destination_collision")+f" | {collision.status} | {' / '.join(collision.paths)}")
            if len(hero.integrity.request.destinations.collisions)>200:lines.append(ui("alpha.pack.additional_rows"))
        for conflict in pack.cross_hero_conflicts[:200]:
            lines.append(ui("alpha.pack.cross_collision")+f" | {conflict.code} | {conflict.path}")
        if len(pack.cross_hero_conflicts)>200:lines.append(ui("alpha.pack.additional_rows"))
        lines.append(ui("alpha.pack.metadata")+f" | {metadata.status}")
        # Translate only known DTO wording; preserve unknown producer evidence verbatim.
        purpose_keys={("project.xml","Custom Mod metadata reference format"):"alpha.pack.purpose_project",
            ("modfiles.txt","Mod file-list reference format"):"alpha.pack.purpose_modfiles",
            ("manifest.json","Configuration restoration reference format"):"alpha.pack.purpose_manifest",
            ("build_log.txt","Build operation log reference format"):"alpha.pack.purpose_build_log"}
        for item in metadata.requirements:
            key=purpose_keys.get((item.filename,item.purpose))
            purpose=ui(key) if key is not None else item.purpose
            lines.append(f"{item.filename} | {purpose} | {item.status}")
        lines.append(ui("alpha.pack.reference_formats")+": "+", ".join(pack.reference_formats))
        lines.extend(("",ui("alpha.pack.artifact_preview")+f" | {artifacts.status}",
            ui("alpha.pack.manifest_preview")+f" | {'IN_MEMORY_ONLY' if artifacts.manifest_preview is not None else 'UNAVAILABLE'}",
            ui("alpha.pack.review_log")+f" | {'IN_MEMORY_ONLY' if artifacts.log_preview is not None else 'UNAVAILABLE'} | {artifacts.event_count} "+ui("alpha.pack.review_events"),
            ui("alpha.pack.prior_comparison"),
            ui("alpha.pack.actual_operations"),
            " / ".join(artifacts.blockers)))
        self.report_text(self.pack_info,lines)

    def clear_preview_result(self,message):
        self.preview_result=None
        self.clear_message(self.preview_label)
        self.set_message(self.preview_label,message)
        self.clear_report_text(self.preview_info)
        self.update_resource_inspection()

    def reset_preview(self,candidate):
        self.preview_candidate=candidate
        self.preview_expected=None
        self.preview_files.blockSignals(True)
        self.preview_files.clear()
        self.preview_files.addItem(self.shell.ui("alpha.skin.select_original_asset"),None)
        if candidate is not None:
            files=tuple(r.ref for r in candidate.files if r.role in ("PNG","FX_PNG","ATLAS","FX_ATLAS","SKEL","FX_SKEL"))
            for file in files:self.preview_files.addItem(file.path,file)
            if candidate.portrait_ref is not None and candidate.portrait_ref in files:
                self.preview_files.setCurrentIndex(files.index(candidate.portrait_ref)+1)
        self.preview_files.blockSignals(False)
        self.clear_preview_result("alpha.skin.no_original_loaded" if candidate is not None and candidate.portrait_ref is not None else "alpha.skin.no_portrait")
        self.update_buttons()

    def preview_file_changed(self,*_):
        self.preview_expected=None
        self.clear_preview_result("alpha.skin.load_selected_asset")
        self.update_buttons()

    def load_preview(self):
        if not self.preview_load.isEnabled():return
        candidate=self.preview_candidate
        file=self.preview_files.currentData()
        self.clear_preview_result("alpha.skin.loading_preview")
        self.preview_expected=(self.hero_ref,self.index_revision,candidate.candidate_id,candidate.source,file)
        self.submit(ReadCommand(R.HERO_SKIN_IMAGE,record_ref=self.hero_ref,expected_index_revision=self.index_revision,
            source_types=(candidate.source.source_type,),skin_source_id=candidate.source.source_id,
            skin_candidate_id=candidate.candidate_id,skin_image_file=file),"preview",self.conditions())

    def complete_preview(self,result):
        expected=self.preview_expected
        self.preview_expected=None
        if not self.active or self.report is None or expected is None or self.preview_candidate is None or self.requested!=self.conditions():
            self.clear_preview_result("alpha.skin.preview_context_cancel")
            return
        if result.revision is not None and result.revision.index_revision!=self.index_revision:
            self.invalidate("alpha.skin.preview_index_reload")
            return
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or not isinstance(result.data,SkinPreview):
            reason=result.errors[0].message_key if result.errors else "alpha.skin.preview_unavailable"
            self.clear_preview_result(reason)
            self.set_message(self.status,reason)
            return
        p=result.data
        if (result.revision is None or (p.hero_ref,p.index_revision,p.candidate_id,p.source,p.file)!=expected
            or self.preview_candidate.candidate_id!=p.candidate_id or self.preview_files.currentData()!=p.file
            or p.preview_kind!="ORIGINAL_CANDIDATE" or (p.image is not None and p.image.ref!=p.file)
            or (p.spine is not None and p.spine.skeleton!=p.file)):
            self.clear_preview_result("alpha.skin.preview_mismatch")
            return
        self.preview_result=p
        pixmap=preview(p.image,480,300)
        self.clear_message(self.preview_label)
        if pixmap is not None:self.preview_label.setPixmap(pixmap)
        else:self.set_message(self.preview_label,"alpha.skin.png_decode_rejected" if p.status=="PNG_READY" else p.status)
        self.render_original_preview(p)
        self.update_resource_inspection()
        self.set_message(self.status,"alpha.skin.preview_status",status=p.status)

    def render_original_preview(self,p):
        ui=self.shell.ui
        lines=[ui("alpha.skin.tab_original_preview")+f" | {p.source.source_type.value} | {p.source.source_id}",p.file.path,
            "SHA-256 "+p.file.fingerprint.digest,p.status,p.reason,ui("alpha.report.raw_asset")]
        if p.image is not None and p.image.dimensions:lines.append(f"PNG: {p.image.dimensions[0]} × {p.image.dimensions[1]}")
        for name,size,status in p.atlas_pages:lines.append(ui("alpha.report.declared_page")+f" {name} | {size[0]} × {size[1]} | {status}")
        if p.spine is not None:
            inspection=p.spine
            lines.extend((ui("alpha.report.spine_header")+f": {inspection.version or 'UNKNOWN'}",
                f"Atlas: {inspection.atlas.path if inspection.atlas else 'NOT_OBSERVED'}",
                ui("alpha.report.playback_block")))
            for check in inspection.textures:
                lines.append(f"{check.page} | {check.file.path if check.file else 'NOT_OBSERVED'} | "+ui("alpha.report.declared")+f" {check.declared_size} | "+ui("alpha.report.actual")+f" {check.actual_size} | {check.status} | "+ui("alpha.report.bounds")+f" {check.region_counts}")
            lines.extend(inspection.diagnostics)
        self.report_text(self.preview_info,lines)

    def config_target_changed(self,*_):
        self.config_preview=None
        self.config_preview_binding=None
        self.config_confirm.setChecked(False)
        self.update_config_buttons()

    def config_inputs(self):
        return self.pack_session.inputs or ((self.merge_plan.inputs,) if self.merge_plan is not None else ())

    def config_binding(self):
        # Bind the exact local editor snapshot, including non-persisted file requests.
        return (self.config_targets.currentIndex()>=0,self.config_targets.currentData(),
            self.pack_name.text(),self.config_inputs(),self.language(),self.hero_ref,self.index_revision,
            self.file_plan_review.decisions if self.file_plan_review is not None else ())

    def update_config_buttons(self,*_):
        if not hasattr(self,"config_apply") or not hasattr(self,"pack_name"):return
        ready=self.active and self.task_id is None and self.bridge.accepting
        row=self.config_targets.currentData()
        valid=isinstance(row,SkinPlanRow) and row.read_status=="PARSED_RECHECK_REQUIRED" and not row.editing_opened
        attach=isinstance(row,SkinPlanWorkspaceRow)
        inputs=self.config_inputs()
        self.config_targets.setEnabled(ready)
        self.pack_name.setEnabled(ready)
        self.config_list.setEnabled(ready)
        self.config_save.setEnabled(ready and self.config_targets.currentIndex()>=0 and bool(inputs) and bool(self.pack_name.text().strip()) and (row is None or valid or attach))
        self.config_apply.setEnabled(ready and self.config_preview is not None
            and self.config_preview_binding==self.config_binding() and self.config_confirm.isChecked())
        self.config_load.setEnabled(ready and valid and self.config_confirm.isChecked())
        self.config_confirm.setEnabled(ready and (self.config_preview is not None or valid))
        # A draft update never clears the unsaved durable state. Compare only the
        # exact known volatile baseline, not an arbitrary selected row.
        baseline=self.config_baseline
        dirty="UNKNOWN"
        if baseline is not None and inputs and isinstance(row,SkinPlanRow) and row==self.config_baseline_row:
            try:
                current=capture_skin_config(baseline.workspace_id,baseline.plan_id,None,row.generation,self.pack_name.text(),inputs)
                dirty="YES" if config_dirty(current,baseline) else "NO (volatile only)"
            except (ValueError,TypeError):dirty="YES / RECHECK"
        if self.file_plan_review is not None and self.file_plan_review.decisions:
            dirty+="; "+self.shell.ui("alpha.skin.config_requests_not_included")
        self.config_dirty_label.setText(self.shell.ui("alpha.skin.config_dirty_summary").format(dirty=dirty))
        self.config_confirm.setToolTip(self.config_dirty_label.text())

    def submit_config(self,op):
        self.update_config_buttons()
        control={"LIST":self.config_list,"PREVIEW_SAVE":self.config_save,"APPLY_SAVE":self.config_apply,"LOAD":self.config_load}[op]
        if not control.isEnabled():return
        row=self.config_targets.currentData()
        try:
            if op=="PREVIEW_SAVE":intent=SkinPlanIntent(op,target=row,pack_name=self.pack_name.text(),inputs=self.config_inputs())
            elif op=="APPLY_SAVE":intent=SkinPlanIntent(op,preview_id=self.config_preview,confirmed=True)
            elif op=="LOAD":intent=SkinPlanIntent(op,target=row,confirmed=True)
            else:intent=SkinPlanIntent(op)
        except (ValueError,TypeError):
            self.config_report_context=None
            self.report_notice(self.config_info,"alpha.report.config_invalid")
            return
        self.config_request_binding=self.config_binding()
        self.config_preview=None
        self.config_preview_binding=None
        self.config_confirm.setChecked(False)
        self.submit(ReadCommand(R.WORKSPACE,workspace=intent),"config",intent)

    def complete_config(self,result):
        binding=self.config_request_binding
        self.config_request_binding=None
        self.config_preview=None
        self.config_preview_binding=None
        if not self.active or binding is None or binding!=self.config_binding():
            self.config_view=None
            self.config_report_context=None
            self.report_notice(self.config_info,"alpha.report.config_changed")
            return
        if result.status is not ResultStatus.OK or not isinstance(result.data,SkinPlanView):
            self.config_view=None
            # Only use structured diagnostic keys, never paths or raw exceptions.
            keys=", ".join(e.message_key for e in result.errors)
            self.config_report_context=None
            self.report_notice(self.config_info,"alpha.report.config_response",status=result.status.value,keys=keys or "UNAVAILABLE")
            return
        view=result.data
        request=self.requested
        if (not isinstance(request,SkinPlanIntent)
                or (request.operation=="PREVIEW_SAVE" and (view.status!="SAVE_PREVIEW_ONLY" or view.preview_id is None))
                or (request.operation=="APPLY_SAVE" and (view.status!="VOLATILE_DRAFT_UPDATED" or view.selected not in view.rows))
                or (request.operation=="LOAD" and (view.selected!=request.target or view.restored is None))):
            self.config_view=None
            self.config_report_context=None
            self.report_notice(self.config_info,"alpha.report.config_unexpected")
            return
        self.config_view=view
        if not self.pack_session.accept_revision(view.index_revision):
            self.present_pack_heroes("alpha.skin.index_clear")
            self.clear_pack_review()
        if self.index_revision is not None and self.index_revision!=view.index_revision:
            self.picker_current=False
            self.clear_context("alpha.skin.editor_index_reload")
        previous_selected=self.config_targets.currentIndex()>=0
        previous=self.config_targets.currentData()
        self.config_targets.blockSignals(True)
        self.config_targets.clear()
        self.config_targets.addItem(self.shell.ui("alpha.skin.new_volatile_configuration"),None)
        for row in view.rows:
            self.config_targets.addItem(self.config_row_text(row),row)
        for target in view.workspace_targets:
            self.config_targets.addItem(self.config_row_text(target),target)
        chosen=view.selected or previous
        # QVariant comparison of arbitrary Python dataclasses is not reliable.
        # Match the complete typed row in Python, never silently choose New.
        idx=next((i for i in range(self.config_targets.count()) if self.config_targets.itemData(i)==chosen),-1) if view.selected is not None or previous_selected else -1
        self.config_targets.setCurrentIndex(idx)
        self.config_targets.blockSignals(False)
        self.config_preview=view.preview_id
        self.config_preview_binding=self.config_binding() if view.preview_id is not None and idx>=0 else None
        if view.restored is not None and view.restored.draft is not None:
            self.pack_session.inputs=tuple(h.inputs for h in view.restored.draft.heroes)
            self.pack_name.setText(view.config.pack_name)
            self.present_pack_heroes("alpha.skin.restored_requests_only")
            self.refresh_pack_preparation()
        if view.status=="VOLATILE_DRAFT_UPDATED" or (view.restored is not None and view.restored.draft is not None):
            self.config_baseline=view.config
            self.config_baseline_row=view.selected
        self.config_report_context=(view,request,idx<0,bool(self.file_plan_review is not None and self.file_plan_review.decisions))
        self.render_config_report(*self.config_report_context)
        self.update_config_buttons()

    def render_config_report(self,view,request,target_missing,has_decisions):
        ui=self.shell.ui
        lines=[view.status,ui("alpha.report.config_volatile"),
            ui("alpha.report.config_format").format(version=view.config.schema_version if view.config else 1)]
        if view.config is not None:
            lines.append(ui("alpha.report.config_plan").format(id=view.config.plan_id,name=view.config.pack_name,count=len(view.config.heroes)))
            if view.status=="SAVE_PREVIEW_ONLY" and isinstance(request.target,SkinPlanWorkspaceRow):
                lines.append(ui("alpha.report.config_attach").format(workspace_id=request.target.workspace_id,generation=request.target.generation,count=request.target.original_copy_count))
        if view.restored is not None:
            lines.extend(f"{f.hero_id} | {f.kind} | {f.item_id} | {f.status}" for f in view.restored.review.findings)
            lines.extend(view.restored.blockers)
            if view.restored.draft is None:lines.append(ui("alpha.report.config_historical"))
        if target_missing:lines.append(ui("alpha.report.config_target_missing"))
        if has_decisions:lines.append(ui("alpha.report.config_session_requests"))
        self.report_text(self.config_info,lines)

    def update_buttons(self,*_):
        self.task_progress.present_owned(self.bridge.active,self.task_id)
        present_status_badge(self.status,self.status.text(),state=DataState.LOADING if self.task_id is not None else None)
        ready=self.active and self.task_id is None and self.bridge.accepting
        for widget in (self.search,self.hero_source,self.heroes,self.load):widget.setEnabled(ready)
        self.next.setEnabled(ready and self.picker_current and self.page is not None and self.page.next_cursor is not None)
        self.select.setEnabled(ready and self.picker_current and self.heroes.currentData() is not None)
        self.scan_scope.setEnabled(ready and self.hero_ref is not None)
        self.scan.setEnabled(ready and self.hero_ref is not None)
        self.cancel.setEnabled(self.active and self.task_id is not None and self.bridge.cancellable)
        current=ready and self.report is not None
        self.candidates.setEnabled(current)
        self.palette.set_current(current)
        self.fx.set_current(current)
        for widget in (self.candidate_search,self.sort,self.direction,self.filter_source,self.filter_compatibility,self.filter_selected,self.filter_issue,self.reset_filters):
            widget.setEnabled(current)
        self.select_visible.setEnabled(current and bool(self.visible_candidates))
        self.deselect_visible.setEnabled(current and any(c.candidate_id in self.selection.selected_ids for c in self.visible_candidates))
        self.clear_selection.setEnabled(current and bool(self.selection.selected_ids))
        if hasattr(self,"preview_files"):
            file=self.preview_files.currentData()
            valid=current and self.preview_candidate is not None and self.preview_candidate in self.visible_candidates
            self.preview_files.setEnabled(valid)
            self.preview_load.setEnabled(valid and file is not None and any(r.ref==file and r.role in ("PNG","FX_PNG","ATLAS","FX_ATLAS","SKEL","FX_SKEL") for r in self.preview_candidate.files))
        if hasattr(self,"force_ack"):
            target=self.current_review_candidate()
            valid_review=current and target is not None and self.merge_review is not None
            self.exclude_candidate.setEnabled(valid_review)
            self.restore_candidate.setEnabled(valid_review and any(i.candidate==target for i in self.merge_intents))
            self.force_ack.setEnabled(valid_review)
            self.force_candidate.setEnabled(valid_review and self.force_ack.isChecked())
        self.update_pack_request_buttons()
        self.update_pack_hero_buttons()
        self.update_config_buttons()
        self.merge.setEnabled(False)
