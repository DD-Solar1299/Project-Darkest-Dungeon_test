"""P02 read-only skin candidate list. Committed inventory only; no renderer or plan mutation."""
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
        self.merge_notice=""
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
        layout=QVBoxLayout(self)
        self.heading=QLabel()
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        self.heading.setWordWrap(True)
        layout.addWidget(self.heading)
        picker=QHBoxLayout()
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.hero_source=QComboBox()
        self.hero_source.addItem("All sources",None)
        for kind in SOURCE_TYPES:self.hero_source.addItem(kind.value,kind.value)
        self.load=QPushButton()
        self.next=QPushButton()
        self.heroes=QComboBox()
        self.select=QPushButton()
        for w in (self.search,self.hero_source,self.load,self.next,self.heroes,self.select):picker.addWidget(w)
        layout.addLayout(picker)
        self.hero_label=QLabel()
        self.hero_label.setTextFormat(Qt.TextFormat.PlainText)
        self.hero_label.setWordWrap(True)
        layout.addWidget(self.hero_label)
        row=QHBoxLayout()
        self.scan_scope=QComboBox()
        self.scan_scope.addItem("All registered sources",("all",None))
        for kind in SOURCE_TYPES:self.scan_scope.addItem(kind.value,("type",kind.value))
        self.scan=QPushButton()
        self.cancel=QPushButton()
        for w in (self.scan_scope,self.scan,self.cancel):row.addWidget(w)
        layout.addLayout(row)
        self.status=QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.source_status=QPlainTextEdit()
        self.source_status.setReadOnly(True)
        self.source_status.setMaximumHeight(120)
        layout.addWidget(self.source_status)
        filters=QHBoxLayout()
        self.candidate_search=QLineEdit()
        self.candidate_search.setMaxLength(256)
        self.sort=QComboBox()
        for label,key in (("Name","name"),("Hero","hero"),("Source","source"),("Original slot","slot"),("Compatibility","compatibility")):
            self.sort.addItem(label,key)
        self.direction=QComboBox()
        self.direction.addItem("Ascending",False)
        self.direction.addItem("Descending",True)
        self.filter_source=QComboBox()
        self.filter_source.addItem("All scanned sources","")
        self.filter_compatibility=QComboBox()
        self.filter_compatibility.addItem("All classifications","")
        for value in CLASSIFICATIONS:self.filter_compatibility.addItem(value,value)
        for w in (self.candidate_search,self.sort,self.direction,self.filter_source,self.filter_compatibility):filters.addWidget(w)
        layout.addLayout(filters)
        row=QHBoxLayout()
        self.filter_selected=QComboBox()
        for label,key in (("All selections",""),("Selected","selected"),("Unselected","unselected")):self.filter_selected.addItem(label,key)
        self.filter_issue=QComboBox()
        self.filter_issue.addItem("All issues","")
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
        self.preview_tabs.addTab(self.details,"Details")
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
        self.preview_tabs.addTab(preview_page,"Original preview")
        self.palette=SkinPalettePanel()
        self.preview_tabs.addTab(self.palette,"Palette")
        self.resource_info=QPlainTextEdit()
        self.resource_info.setReadOnly(True)
        self.preview_tabs.addTab(self.resource_info,"Resource conflicts")
        review_page=QWidget()
        review_layout=QVBoxLayout(review_page)
        self.merge_review_info=QPlainTextEdit()
        self.merge_review_info.setReadOnly(True)
        review_layout.addWidget(self.merge_review_info,1)
        actions=QHBoxLayout()
        self.exclude_candidate=QPushButton("Exclude selected detail")
        self.restore_candidate=QPushButton("Restore automatic review")
        self.force_candidate=QPushButton("Request observed slot files")
        for w in (self.exclude_candidate,self.restore_candidate,self.force_candidate):actions.addWidget(w)
        review_layout.addLayout(actions)
        self.force_ack=QCheckBox("I acknowledge slot-only request; no shared overwrite or safety bypass")
        review_layout.addWidget(self.force_ack)
        self.preview_tabs.addTab(review_page,"Merge review")
        self.fx=SkinFxPanel()
        self.preview_tabs.addTab(self.fx,"FX providers")
        self.plan_info=QPlainTextEdit()
        self.plan_info.setReadOnly(True)
        self.preview_tabs.addTab(self.plan_info,"Merge plan")
        self.config_view=None
        self.config_preview=None
        self.config_preview_binding=None
        self.config_request_binding=None
        self.config_baseline=None
        self.config_baseline_row=None
        config_tab=QWidget()
        config_layout=QVBoxLayout(config_tab)
        self.config_targets=QComboBox()
        self.config_targets.addItem("New volatile configuration draft",None)
        config_layout.addWidget(self.config_targets)
        self.config_list=QPushButton("List Workspace configurations")
        self.config_save=QPushButton("Preview configuration save")
        self.config_apply=QPushButton("Apply to memory draft")
        self.config_load=QPushButton("Load / recheck selected configuration")
        self.config_confirm=QCheckBox("Confirm draft update / replace current pack requests")
        self.config_dirty_label=QLabel("Durable save: NOT_RUN")
        config_layout.addWidget(self.config_dirty_label)
        for w in (self.config_list,self.config_save,self.config_apply,self.config_load,self.config_confirm):config_layout.addWidget(w)
        self.config_info=QPlainTextEdit()
        self.config_info.setReadOnly(True)
        config_layout.addWidget(self.config_info)
        self.preview_tabs.addTab(config_tab,"Configuration")
        self.config_info.setPlainText("Workspace configuration v1. Volatile draft only; durable Save / Restore unavailable. No materialized pack or registry entry. Durable save outcome requires verified Workspace receipt and pointer.")
        self.config_list.clicked.connect(lambda:self.submit_config("LIST"))
        self.config_save.clicked.connect(lambda:self.submit_config("PREVIEW_SAVE"))
        self.config_apply.clicked.connect(lambda:self.submit_config("APPLY_SAVE"))
        self.config_load.clicked.connect(lambda:self.submit_config("LOAD"))
        self.config_confirm.toggled.connect(self.update_config_buttons)
        self.config_targets.currentIndexChanged.connect(self.config_target_changed)
        self.pack_tab=QWidget()
        pack_layout=QVBoxLayout(self.pack_tab)
        pack_layout.addWidget(QLabel("Pack name (local check only)"))
        self.pack_name=QLineEdit()
        self.pack_name.setMaxLength(257)
        pack_layout.addWidget(self.pack_name)
        pack_layout.addWidget(QLabel("Included heroes — session snapshots"))
        self.pack_heroes=QComboBox()
        pack_layout.addWidget(self.pack_heroes)
        hero_actions=QHBoxLayout()
        self.pack_add_hero=QPushButton("Add / update current hero")
        self.pack_remove_hero=QPushButton("Remove included hero")
        self.pack_clear_heroes=QPushButton("Clear included heroes")
        for w in (self.pack_add_hero,self.pack_remove_hero,self.pack_clear_heroes):hero_actions.addWidget(w)
        pack_layout.addLayout(hero_actions)
        self.pack_hero_notice=QLabel("No captured heroes; current hero preview only.")
        self.pack_hero_notice.setWordWrap(True)
        pack_layout.addWidget(self.pack_hero_notice)
        self.pack_add_hero.clicked.connect(self.capture_pack_hero)
        self.pack_remove_hero.clicked.connect(self.remove_pack_hero)
        self.pack_clear_heroes.clicked.connect(self.clear_pack_heroes)
        self.pack_heroes.currentIndexChanged.connect(self.update_pack_hero_buttons)
        pack_layout.addWidget(QLabel("File operation requests — review only"))
        self.pack_claims=QComboBox()
        pack_layout.addWidget(self.pack_claims)
        self.pack_reason=QLineEdit()
        self.pack_reason.setPlaceholderText("Explicit request reason")
        self.pack_reason.setMaxLength(512)
        pack_layout.addWidget(self.pack_reason)
        actions=QHBoxLayout()
        self.pack_copy=QPushButton("Request unchanged copy")
        self.pack_omit=QPushButton("Request omission")
        self.pack_reset=QPushButton("Clear selected request")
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
        self.build_pack=QPushButton("Build pack — validation required")
        self.build_pack.setEnabled(False)
        pack_layout.addWidget(self.build_pack)
        self.preview_tabs.addTab(self.pack_tab,"Pack preparation")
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

    def translate(self):
        self.heading.setText(self.t("영웅 스킨 — READ ONLY · 등록/갱신된 인덱스의 후보만 조회. 원본 변경은 데이터 파일에서 출처 갱신 후 다시 조회.","Hero Skins — READ ONLY · committed inventory candidates only. Refresh changed sources in Data Files, then reload heroes."))
        self.search.setPlaceholderText(self.t("영웅 이름 / ID","Hero name / ID"))
        self.load.setText(self.t("영웅 조회","Load heroes"))
        self.next.setText(self.t("다음","Next"))
        self.select.setText(self.t("영웅 선택 및 탐색","Select hero and scan"))
        self.scan.setText(self.t("후보 다시 조회","Reload candidates"))
        self.cancel.setText(self.t("취소","Cancel"))
        self.merge.setText(self.t("병합 — 검증 전 비활성","Merge — gated"))
        self.preview_load.setText(self.t("PNG / Atlas / Skeleton 조회","Inspect exact PNG / Atlas / Skeleton"))
        self.candidate_search.setPlaceholderText(self.t("스킨·영웅·출처 ID 검색","Skin / hero / source ID"))
        self.reset_filters.setText(self.t("조건 초기화","Reset filters"))
        self.select_visible.setText(self.t("검색 결과 선택","Select results"))
        self.deselect_visible.setText(self.t("검색 결과 해제","Deselect results"))
        self.clear_selection.setText(self.t("전체 선택 해제","Clear all selections"))
        self.update_counts()
        if self.observed_language!=self.language():
            self.observed_language=self.language()
            self.invalidate("Language changed; reload hero")
        self.update_buttons()

    def show_route(self,route):
        was_active=self.active
        self.active=route=="hero.skin"
        if was_active and not self.active:
            self.pack_session.clear()
            self.present_pack_heroes("Route changed; captured heroes cleared")
            self.picker_current=False
            self.clear_context("Route changed; reload heroes or restore a Workspace configuration")
        self.setVisible(self.active)
        if not self.active and self.task_id is not None:self.bridge.cancel(self.task_id)
        self.update_buttons()

    def picker_changed(self,*_):
        self.picker_current=False
        self.clear_context("Hero search changed; reload")
        self.update_buttons()

    def clear_report(self,message):
        self.report=None
        self.comparison=None
        self.compatibility_assessment=None
        self.resource_inspection=None
        self.resource_info.clear()
        self.merge_review=None
        self.merge_plan=None
        self.destination_inspection=None
        self.integrity_inspection=None
        self.reference_inspection=None
        self.clear_pack_review()
        self.plan_info.clear()
        self.merge_notice="Previous review requests cleared; reconfirm after scan" if self.merge_intents else ""
        self.merge_intents=()
        self.merge_review_info.clear()
        self.force_ack.setChecked(False)
        self.selection.suspend()
        self.visible_candidates=()
        self.palette.present(None,(),())
        self.fx.present(None)
        self.reset_preview(None)
        self.candidates.clear()
        self.details.clear()
        self.update_counts()
        self.source_status.clear()
        self.status.setText(message)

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
        self.selection_notice=f"{discarded} previous selection(s) cleared: hero or inventory context invalidated" if discarded else ""
        self.hero_label.clear()
        self.reset_catalog()
        self.clear_report(message)
        self.update_buttons()

    def invalidate(self,message):
        self.pack_session.clear()
        self.present_pack_heroes("Context invalidated; captured heroes cleared")
        self.picker_current=False
        self.clear_context(message)

    def scope_changed(self,*_):
        self.clear_report("Source scope changed; reload candidates")
        self.update_buttons()

    def submit(self,command,operation,requested):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        try:self.task_id=self.bridge.submit(command).operation_id
        except (ValueError,TypeError):
            self.invalidate("Request rejected")
            return
        self.operation=operation
        self.requested=requested
        self.status.setText("Loading committed inventory" if operation=="scan" else "Loading exact original preview" if operation=="preview" else "Loading hero choices")
        self.update_buttons()

    def load_choices(self,cursor):
        if not self.load.isEnabled():return
        source=self.hero_source.currentData()
        types=SOURCE_TYPES if source is None else tuple(s for s in SOURCE_TYPES if s.value==source)
        self.picker_current=False
        self.clear_context("Loading heroes")
        self.submit(ReadCommand(R.VIEW_LIST,query=Query("hero_list",self.language(),text=self.search.text(),page_request=PageRequest(24,cursor)),
            source_types=types),"list",self.conditions())

    def select_hero(self):
        if self.select.isEnabled():
            ref=self.heroes.currentData()
            self.open_exact(ref,self.page.index_revision,self.hero_name_catalog.get(ref,()))

    def open_exact(self,ref,revision,names=()):
        if not self.active or self.task_id is not None or not self.bridge.accepting or not isinstance(ref,RecordRef) or ref.entity_type!="hero_class" or ref.record_revision is None:return
        self.clear_context("Checking exact hero")
        if not self.pack_session.accept_revision(revision):
            self.present_pack_heroes("Index revision changed; captured heroes cleared")
        self.hero_ref,self.index_revision=ref,revision
        self.hero_names=tuple(v for v in names if isinstance(v,str) and v.strip())
        self.hero_label.setText(f"{self.hero_names[0] if self.hero_names else ref.data_id} | {ref.data_id} | {ref.source.value} | {ref.source_id} | {ref.record_id} | r{ref.record_revision}")
        self.scan_current()

    def scan_current(self):
        if not self.active or self.task_id is not None or not self.bridge.accepting or self.hero_ref is None:return
        try:types,sid=self.scope()
        except ValueError:
            self.invalidate("Source scope unavailable")
            return
        item=self.candidates.currentItem()
        self.preferred=item.data(Qt.ItemDataRole.UserRole).candidate_id if item is not None else None
        self.clear_report("Loading")
        self.expected=(self.hero_ref,self.index_revision,types,sid)
        self.submit(ReadCommand(R.HERO_SKINS,record_ref=self.hero_ref,expected_index_revision=self.index_revision,source_types=types,skin_source_id=sid),
            "scan",(self.conditions(),types,sid))

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            # Conservative invalidation: unknown external work could change
            # source registration, index or game language; no stale display.
            if self.page is not None or self.hero_ref is not None or self.pack_session.inputs:self.invalidate("Other task completed; reload heroes")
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
            self.invalidate(result.errors[0].message_key if result.errors else "Cancelled / unavailable")
            return
        if operation=="list" and self.requested==self.conditions() and isinstance(result.data,Page) and all(isinstance(r,HeroCandidateItem) for r in result.data.items):
            self.page=result.data
            if not self.pack_session.accept_revision(self.page.index_revision):
                self.present_pack_heroes("Index revision changed; captured heroes cleared")
            self.heroes.clear()
            self.hero_name_catalog={}
            self.heroes.addItem("Select exact hero",None)
            for row in self.page.items:
                if row.record_ref is not None and not row.candidate.stale:
                    ref=row.record_ref
                    self.heroes.addItem(f"{row.display_name or ref.data_id} | {ref.source.value} | {ref.source_id}",ref)
                    self.hero_name_catalog[ref]=tuple(v for v in (row.display_name,*row.search_names,*row.registered_names) if isinstance(v,str) and v)
            self.picker_current=True
            self.status.setText("Select exact hero | "+("partial hero coverage" if self.page.total is None else f"{self.page.total} hero candidates"))
        elif operation=="scan" and self.expected is not None and isinstance(result.data,SkinScanResult):
            ref,revision,types,sid=self.expected
            valid=(self.requested==(self.conditions(),types,sid) and self.scope()==(types,sid)
                and result.revision is not None and result.revision.index_revision==revision
                and (result.data.hero_ref,result.data.index_revision)==(ref,revision)
                and all(row.source.source_type in types and (sid is None or row.source.source_id==sid)
                    and all(c.target_hero==ref and c.source==row.source for c in row.candidates) for row in result.data.sources))
            if not valid:self.invalidate("Unexpected or stale skin response")
            else:self.present(result.data,types,sid)
        else:self.invalidate("Unexpected response")
        self.update_buttons()

    def present(self,report,types,sid):
        try:dropped=self.selection.accept(report)
        except (ValueError,TypeError):
            self.invalidate("Ambiguous skin candidate identities")
            return
        if dropped:self.selection_notice=f"{dropped} changed or missing selection(s) removed; review required"
        if not self.pack_session.accept_report(report):
            self.present_pack_heroes("Hero or source observation changed; captured heroes cleared")
        self.report=report
        self.fx.present(report)
        if types==SOURCE_TYPES and sid is None:
            self.reset_catalog()
            self.scan_scope.blockSignals(True)
            for row in report.sources:
                source=row.source
                self.source_catalog[str(source.source_id)]=source
                label=f"{source.source_type.value} | {source.mod_id or 'ID unavailable'} | {source.source_id}"
                self.scan_scope.addItem(label,("source",str(source.source_id)))
            self.scan_scope.blockSignals(False)
        self.status.setText(f"{len(report.candidates)} candidate(s) | {report.coverage} | observed default: {report.default_skin_id or 'UNKNOWN'} | {report.default_reason}")
        self.source_status.setPlainText("\n".join(
            f"{row.source.source_type.value} | {row.source.mod_id or 'ID unavailable'} | {row.source.source_id} | r{row.source.source_revision} | {row.inventory_status} | {len(row.candidates)} candidates\n"
            +" / ".join(row.diagnostics) for row in report.sources))
        previous=self.filter_source.currentData()
        self.filter_source.blockSignals(True)
        self.filter_source.clear()
        self.filter_source.addItem("All scanned sources","")
        for kind in SOURCE_TYPES:self.filter_source.addItem(kind.value,"type:"+kind.value)
        for row in report.sources:
            source=row.source
            self.filter_source.addItem(f"{source.source_type.value} | {source.mod_id or 'ID unavailable'} | {source.source_id}","source:"+str(source.source_id))
        idx=self.filter_source.findData(previous)
        self.filter_source.setCurrentIndex(max(0,idx))
        self.filter_source.blockSignals(False)
        self.render_candidates()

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
        self.counts.setText(self.t(f"전체 {total} · 검색 결과 {len(self.visible_candidates)} · 선택 {len(ids)} (표시 중 {visible})",
            f"Total {total} | Results {len(self.visible_candidates)} | Selected {len(ids)} (visible {visible})")
            +(" | "+self.selection_notice if self.selection_notice else ""))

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
        self.details.clear()
        self.comparison=None
        self.compatibility_assessment=None
        candidate=item.data(Qt.ItemDataRole.UserRole) if item is not None and self.report is not None else None
        if candidate is None or candidate not in self.report.candidates:
            self.reset_preview(None)
            return
        if self.preview_candidate!=candidate:self.reset_preview(candidate)
        row=next(s for s in self.report.sources if s.source==candidate.source)
        lines=[f"Candidate: {candidate.candidate_id}",f"Hero: {candidate.target_hero.data_id} | {candidate.target_hero.record_id}",
            f"Source: {candidate.source.source_type.value} | {candidate.source.source_id} | {candidate.source.mod_id or 'ID unavailable'}",
            f"Folder: {candidate.relative_folder}",f"Original slot: {candidate.original_slot} | prefix: {candidate.prefix}",
            f"Association: {candidate.association}",f"Portrait: {candidate.portrait_status} (preview not loaded)",
            f"Observed Viewer default: {candidate.observed_default}",f"Classification: {candidate.classification}",
            f"Effective files: {candidate.effective_files_status}",f"Runtime: {candidate.runtime_status}",
            f"Inventory issues: {issue_status(candidate,row)}",f"Selection intent: {'SELECTED' if candidate.candidate_id in self.selection.selected_ids else 'UNSELECTED'} (session only)",
            "Merge: BLOCKED — validation required","Candidate files (observations, not verified effective set)"]
        for resource in candidate.files:
            lines.append(f"{resource.role} | {resource.ref.path} | SHA-256 {resource.ref.fingerprint.digest}")
        lines.append("Shared source observations (not assigned to this candidate)")
        for resource in row.shared_resources:
            lines.append(f"{resource.role} | {resource.ref.path} | SHA-256 {resource.ref.fingerprint.digest}")
        lines.append("Spine inventory comparison — observed paths only; not live bytes or effective manifest")
        try:
            assessment=assess_compatibility(self.report,candidate)
            comparison=assessment.comparison
        except (ValueError,TypeError):
            lines.append("Comparison unavailable: exact inventory mismatch")
        else:
            self.comparison=comparison
            self.compatibility_assessment=assessment
            baseline=comparison.baseline_source
            lines.extend((f"Baseline: {comparison.baseline_status} | {baseline.source_type.value if baseline else 'UNKNOWN'} | {baseline.source_id if baseline else 'UNKNOWN'}",
                f"Baseline folder: {comparison.baseline_folder or 'UNKNOWN'}",
                f"Observed pattern: {comparison.observed_pattern}",
                f"Classification: {comparison.classification} | Runtime: {comparison.runtime_status} | Merge: BLOCKED",
                " / ".join(comparison.reasons),
                f"Effective scope: {assessment.scope_status} | Structure: {assessment.structure_status} | Visual: {assessment.visual_correctness}",
                " / ".join(assessment.reasons)))
            # Bound UI text; the full comparison remains in the current DTO.
            for change in comparison.rows[:200]:
                lines.append(f"{change.scope} | {change.path} | {change.status}")
                for label,resources in (("Baseline",change.baseline),("Observed",change.observed)):
                    for resource in resources[:4]:
                        ref=resource.ref
                        lines.append(f"  {label}: {ref.source_id} | {ref.path} | SHA-256 {ref.fingerprint.digest if ref.fingerprint else 'UNKNOWN'}")
                    if len(resources)>4:lines.append(f"  {label}: additional ambiguous refs not displayed")
            if len(comparison.rows)>200:lines.append(f"Showing first 200 of {len(comparison.rows)} comparison paths")
        self.details.setPlainText("\n".join(lines))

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
        self.plan_info.clear()
        self.resource_inspection=None
        self.resource_info.clear()
        self.merge_review=None
        self.merge_review_info.clear()
        if self.report is None:return
        try:
            report=inspect_skin_resources(self.report,self.selection.selected_candidates,preview=self.preview_result)
        except (ValueError,TypeError):
            self.resource_info.setPlainText("Inspection unavailable: exact evidence mismatch; merge BLOCKED")
            self.merge_review_info.setPlainText("Review unavailable; Merge / Export BLOCKED")
            return
        self.resource_inspection=report
        lines=[f"Original path observations | selected {len(report.selected)} | outside current scan {len(report.out_of_scope)}",
            "Potential conflicts only; no output path, effective membership or precedence inferred.",
            "Merge / Export: BLOCKED", " / ".join(report.blockers)]
        for row in report.collisions[:200]:
            lines.append(f"{row.status} | {row.path}")
            for claim in row.claims[:4]:
                ref=claim.resource.ref
                lines.append(f"  {claim.scope} | {claim.resource.role} | {claim.source.source_id} | {ref.path} | SHA-256 {ref.fingerprint.digest if ref.fingerprint else 'UNKNOWN'} | {len(claim.candidates)} candidate(s)")
            if len(row.claims)>4:lines.append("  Additional claims retained in current report")
        if len(report.collisions)>200:lines.append(f"Showing first 200 of {len(report.collisions)} paths")
        lines.append(f"Detail preview dependency evidence | {report.preview_candidate_id or 'NONE'} | {report.preview_status}")
        for d in report.dependencies:
            lines.append(f"{d.kind} | {d.origin.path} -> {d.target.path if d.target else 'UNKNOWN'} | {d.declaration} | {d.status} | {d.details}")
        lines.append("Unverified: "+" / ".join(report.unverified_checks))
        self.resource_info.setPlainText("\n".join(lines))
        self.update_merge_review()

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
            self.merge_notice="Request rejected; exact slot files and explicit risk confirmation required"
        else:
            self.merge_intents=previous+((intent,) if intent is not None else ())
            self.merge_notice="Session review intent recorded; no files or selection changed"
        self.update_merge_review()
        self.update_buttons()

    def update_merge_review(self):
        self.merge_plan=None
        self.destination_inspection=None
        self.integrity_inspection=None
        self.reference_inspection=None
        self.clear_pack_review()
        self.plan_info.clear()
        self.merge_review=None
        self.merge_review_info.clear()
        self.force_ack.blockSignals(True)
        self.force_ack.setChecked(False)
        self.force_ack.blockSignals(False)
        if self.report is None:return
        try:
            self.merge_intents,dropped=reconcile_intents(self.report,self.selection.selected_candidates,self.merge_intents)
            if dropped:self.merge_notice=f"{len(dropped)} stale review request(s) cleared; reconfirm"
            result=review_merge(self.report,self.selection.selected_candidates,self.merge_intents,preview=self.preview_result)
        except (ValueError,TypeError):
            self.merge_review_info.setPlainText("Review unavailable: exact evidence mismatch; Merge / Export BLOCKED")
            return
        self.merge_review=result
        lines=[f"Selected {len(result.selected)} | considered {len(result.considered)} | manually excluded {len(result.selected)-len(result.considered)}",
            "Session requests only; all Merge / Export BLOCKED until independent validation.",self.merge_notice]
        for r in result.rows[:200]:
            lines.append(f"{r.candidate.relative_folder} | {r.candidate.source.source_id} | {r.candidate.candidate_id} | {r.intent} | {r.classification} | {r.review_status} | {r.merge_status}")
            lines.append("  "+" / ".join(r.reasons))
            for f in r.requested_files[:200]:lines.append(f"  Requested: {f.path} | SHA-256 {f.fingerprint.digest}")
            if len(r.requested_files)>200:lines.append("  Additional requested files retained in report")
        if len(result.rows)>200:lines.append(f"Showing first 200 of {len(result.rows)} review rows")
        self.merge_review_info.setPlainText("\n".join(lines))
        self.refresh_merge_plan()

    def refresh_merge_plan(self):
        self.merge_plan=None
        self.destination_inspection=None
        self.integrity_inspection=None
        self.reference_inspection=None
        self.clear_pack_review()
        self.plan_info.clear()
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
            self.plan_info.setPlainText("Merge draft unavailable: current context mismatch; Staging / Export BLOCKED")
            return
        self.merge_plan=plan
        self.destination_inspection=destinations
        self.integrity_inspection=integrity
        self.reference_inspection=references
        lines=[f"{plan.hero_ref.data_id} | {plan.hero_ref.record_id} | index r{plan.index_revision} | {plan.status}",
            f"Selected {len(plan.review.selected)} | considered {len(plan.review.considered)} | FX requests {len(plan.fx.priority_result.selection.enabled)}",
            "Observation draft only; no destination, copy, or automatic skeleton conversion.",
            "Staging / Merge / Export BLOCKED"," / ".join(plan.blockers)]
        for r in plan.candidates[:200]:
            lines.append(f"Skin | {r.candidate.source.source_id} | {r.candidate.relative_folder} | original {r.original_slot} | requested {r.requested_slot or 'UNKNOWN'} | locally checked {r.checked_slot or 'UNKNOWN'} | {r.intent} | {r.review_status} | destination UNKNOWN")
            lines.append("  "+" / ".join(r.slot_issues+r.review_reasons))
        for o in plan.observations[:200]:
            f=o.resource.ref
            lines.append(f"{o.scope} | {o.source.source_id} | {f.path} | SHA-256 {f.fingerprint.digest if f.fingerprint else 'UNKNOWN'} | destination UNKNOWN")
        if len(plan.candidates)>200 or len(plan.observations)>200:lines.append("Additional rows retained in current draft")
        lines.append(f"FX original-path projection | {plan.fx.status} | {len(plan.fx.priority_result.paths)} paths")
        for row in plan.fx.priority_result.paths[:200]:
            lines.append(f"FX | {row.path} | {row.status} | destination UNKNOWN")
        if len(plan.fx.priority_result.paths)>200:lines.append("Additional FX rows retained")
        lines.extend(("",f"Destination inspection | {destinations.status} | mapped {sum(r.path is not None for r in destinations.rows)} / {len(destinations.rows)} | collisions {len(destinations.collisions)}",
            " / ".join(destinations.blockers),
            "No verified destination rule provider; unresolved paths are not collision-free.",
            "Reference review requires actual graph; no automatic rename or Skeleton conversion."))
        for d in destinations.rows[:200]:
            lines.append(f"Destination | {d.source.source_id} | {d.resource.ref.path} -> {d.path or 'UNKNOWN'} | {d.status}")
        for collision in destinations.collisions[:200]:
            lines.append(f"{collision.status} | {' / '.join(collision.paths)}")
        for ref in destinations.references[:200]:
            lines.append(f"{ref.status} | {ref.file.path} -> {ref.destination}")
        lines.extend(("",f"Reference change inspection | {references.status} | supplied edges {len(references.impacts)} | unexamined files {len(references.unexamined_files)}",
            " / ".join(references.blockers),
            "No verified reference graph provider; moved files are review candidates, not edits."))
        for impact in references.impacts[:200]:
            ev=impact.evidence
            lines.append(f"Reference | {ev.origin.source.source_id} | {ev.origin.file.path} -> {ev.target.source.source_id} | {ev.target.file.path} | {impact.status}")
            lines.append(f"  Owner destination {impact.owner_destination or 'UNKNOWN'} | Target destination {impact.target_destination or 'UNKNOWN'} | Existing declaration resolves to {impact.unchanged_resolution or 'UNKNOWN'}")
        if len(references.impacts)>200:lines.append("Additional reference impacts retained")
        lines.extend(("",f"Integrity inspection | {integrity.status} | {len(integrity.rows)} source observations",
            "No current live source-probe provider; recorded SHA-256 is not a fresh check.",
            " / ".join(integrity.blockers),
            f"Baseline invalidated by current evidence: {integrity.baseline_invalidated} | Recheck required: {integrity.recheck_required}"))
        for finding in integrity.findings[:200]:
            target=finding.target
            lines.append(f"Integrity finding | {finding.severity} | {finding.code}"+(f" | {target.source.source_id} | {target.file.path}" if target else ""))
        if len(integrity.findings)>200:lines.append("Additional integrity findings retained")
        for row in integrity.rows[:200]:
            t=row.target
            lines.append(f"Integrity | {t.source.source_id} | {t.file.path} | {row.existence} | {row.readability} | {row.digest} | {row.path_safety}")
        if len(integrity.rows)>200:lines.append("Additional integrity observations retained")
        self.plan_info.setPlainText("\n".join(lines))
        self.refresh_pack_preparation()

    def present_pack_heroes(self,message=None):
        previous=self.pack_heroes.currentData()
        self.pack_heroes.blockSignals(True)
        self.pack_heroes.clear()
        for inp in self.pack_session.inputs:
            ref=inp.report.hero_ref
            self.pack_heroes.addItem(f"{ref.data_id} | {ref.source_id} | {ref.record_id} | skins {len(inp.selected)} | FX {len(inp.fx_selection.enabled_ids)}",ref.record_id)
        idx=self.pack_heroes.findData(previous)
        if idx>=0:self.pack_heroes.setCurrentIndex(idx)
        self.pack_heroes.blockSignals(False)
        self.pack_hero_notice.setText(message or (f"{len(self.pack_session.inputs)} captured hero(s); current editor changes require Add / update."
            if self.pack_session.inputs else "No captured heroes; current hero preview only."))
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
            self.present_pack_heroes("Capture rejected; check exact hero, revision and selection")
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
        self.pack_info.clear()
        self.pack_claims.blockSignals(True)
        self.pack_claims.clear()
        self.pack_claims.blockSignals(False)
        self.pack_reason.clear()
        self.pack_decision_notice.clear()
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
            self.pack_decision_notice.setText("Request rejected: current claim or reason is not eligible. Previous review retained.")
            return
        self.file_plan_review=file_plan
        self.metadata_review=metadata
        self.artifact_preview=artifacts
        self.config_preview=None
        self.config_preview_binding=None
        self.config_confirm.setChecked(False)
        self.pack_decision_notice.setText("Review request updated; no files changed.")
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
            self.pack_info.setPlainText("Pack preparation unavailable: current context mismatch")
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
        lines=[f"Pack name | {pack.name.status}",
            f"Included heroes | {len(pack.heroes)} | "+("Explicit captured snapshots" if self.pack_session.inputs else "Current hero preview only"),
            "No Workspace binding or final copy list.",
            f"{pack.status} | Staging / Export BLOCKED"," / ".join(pack.blockers)]
        for review in pack.heroes:
            draft=review.draft
            lines.append(f"Hero {draft.hero_ref.data_id} | {draft.hero_ref.source_id} | {draft.hero_ref.record_id} | selected {len(draft.review.selected)} | considered {len(draft.review.considered)} | enabled FX requests {len(draft.inputs.fx_selection.enabled)}")
            for row in draft.candidates[:200]:
                lines.append(f"Skin {row.candidate.relative_folder} | requested {row.requested_slot or 'UNKNOWN'} | locally checked {row.checked_slot or 'UNKNOWN'} | {row.review_status}")
            if len(draft.candidates)>200:lines.append("Additional candidates retained")
        for source in pack.sources[:200]:
            lines.append(f"Source {source.source.source_id} | {source.source.source_type.value} | Mod ID {source.source.mod_id or 'UNKNOWN'} | {source.dependency_status} | {' / '.join(source.uses)}")
        if len(pack.sources)>200:lines.append("Additional sources retained")
        for claim in pack.claims[:200]:
            row=claim.observation
            lines.append(f"Observed claim | {row.scope} | {row.resource.role} | {row.source.source_id} | {row.resource.ref.path} -> {row.path or 'UNKNOWN'} | {row.status}")
        if len(pack.claims)>200:lines.append("Additional claims retained")
        lines.extend(("",f"File operation review | {file_plan.status} | {len(file_plan.rows)} observations",
            f"Explicit session requests: {len(file_plan.decisions)}; no copy requests inferred. Context changes clear requests.",
            " / ".join(file_plan.blockers)))
        for row in file_plan.rows[:200]:
            lines.append(f"File decision | {row.claim.observation.resource.ref.path} | {row.decision} | {row.status} | {row.reason}")
        if len(file_plan.rows)>200:lines.append("Additional file decisions retained")
        lines.append("Required resource coverage | supplied targets only; final required set UNVERIFIED")
        for row in file_plan.required_coverage[:200]:
            lines.append(f"Required coverage | {row.hero_id} | {row.target.file.path} | {row.status}")
        if len(file_plan.required_coverage)>200:lines.append("Additional required coverage retained")
        for hero in pack.heroes:
            lines.append(f"Validation detail | {hero.draft.hero_ref.data_id} | independent A14 NOT_RUN")
            for finding in hero.integrity.findings[:200]:
                path=finding.target.file.path if finding.target else "PACK_CONTEXT"
                lines.append(f"Validation finding | {finding.severity} | {finding.code} | {path}")
            if len(hero.integrity.findings)>200:lines.append("Additional validation findings retained")
            for collision in hero.integrity.request.destinations.collisions[:200]:
                lines.append(f"Destination collision | {collision.status} | {' / '.join(collision.paths)}")
            if len(hero.integrity.request.destinations.collisions)>200:lines.append("Additional destination collisions retained")
        for conflict in pack.cross_hero_conflicts[:200]:
            lines.append(f"Cross-hero collision | {conflict.code} | {conflict.path}")
        if len(pack.cross_hero_conflicts)>200:lines.append("Additional cross-hero collisions retained")
        lines.append(f"Metadata generation | {metadata.status}")
        for item in metadata.requirements:
            lines.append(f"{item.filename} | {item.purpose} | {item.status}")
        lines.append("Reference output formats (not materialized): "+", ".join(pack.reference_formats))
        lines.extend(("",f"Artifact review preview | {artifacts.status}",
            f"Manifest preview | {'IN_MEMORY_ONLY' if artifacts.manifest_preview is not None else 'UNAVAILABLE'}",
            f"Review log | {'IN_MEMORY_ONLY' if artifacts.log_preview is not None else 'UNAVAILABLE'} | {artifacts.event_count} review events",
            "Prior pack comparison | UNAVAILABLE: no bound prior inventory provider",
            "Actual file operations / staging / commit / Export / game recognition: NOT_RUN",
            " / ".join(artifacts.blockers)))
        self.pack_info.setPlainText("\n".join(lines))

    def clear_preview_result(self,message):
        self.preview_result=None
        self.preview_label.clear()
        self.preview_label.setText(message)
        self.preview_info.clear()
        self.update_resource_inspection()

    def reset_preview(self,candidate):
        self.preview_candidate=candidate
        self.preview_expected=None
        self.preview_files.blockSignals(True)
        self.preview_files.clear()
        self.preview_files.addItem("Select original PNG / Atlas / Skeleton",None)
        if candidate is not None:
            files=tuple(r.ref for r in candidate.files if r.role in ("PNG","FX_PNG","ATLAS","FX_ATLAS","SKEL","FX_SKEL"))
            for file in files:self.preview_files.addItem(file.path,file)
            if candidate.portrait_ref is not None and candidate.portrait_ref in files:
                self.preview_files.setCurrentIndex(files.index(candidate.portrait_ref)+1)
        self.preview_files.blockSignals(False)
        self.clear_preview_result("No original image loaded" if candidate is not None and candidate.portrait_ref is not None else "Portrait not observed — no substitute image")
        self.update_buttons()

    def preview_file_changed(self,*_):
        self.preview_expected=None
        self.clear_preview_result("Load selected original asset")
        self.update_buttons()

    def load_preview(self):
        if not self.preview_load.isEnabled():return
        candidate=self.preview_candidate
        file=self.preview_files.currentData()
        self.clear_preview_result("Loading exact original asset")
        self.preview_expected=(self.hero_ref,self.index_revision,candidate.candidate_id,candidate.source,file)
        self.submit(ReadCommand(R.HERO_SKIN_IMAGE,record_ref=self.hero_ref,expected_index_revision=self.index_revision,
            source_types=(candidate.source.source_type,),skin_source_id=candidate.source.source_id,
            skin_candidate_id=candidate.candidate_id,skin_image_file=file),"preview",self.conditions())

    def complete_preview(self,result):
        expected=self.preview_expected
        self.preview_expected=None
        if not self.active or self.report is None or expected is None or self.preview_candidate is None or self.requested!=self.conditions():
            self.clear_preview_result("Preview cancelled or context changed")
            return
        if result.revision is not None and result.revision.index_revision!=self.index_revision:
            self.invalidate("Preview index revision changed; reload")
            return
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or not isinstance(result.data,SkinPreview):
            reason=result.errors[0].message_key if result.errors else "Preview cancelled / unavailable"
            self.clear_preview_result(reason)
            self.status.setText(reason)
            return
        p=result.data
        if (result.revision is None or (p.hero_ref,p.index_revision,p.candidate_id,p.source,p.file)!=expected
            or self.preview_candidate.candidate_id!=p.candidate_id or self.preview_files.currentData()!=p.file
            or p.preview_kind!="ORIGINAL_CANDIDATE" or (p.image is not None and p.image.ref!=p.file)
            or (p.spine is not None and p.spine.skeleton!=p.file)):
            self.clear_preview_result("Preview response mismatch")
            return
        self.preview_result=p
        pixmap=preview(p.image,480,300)
        self.preview_label.clear()
        if pixmap is not None:self.preview_label.setPixmap(pixmap)
        else:self.preview_label.setText("PNG decode rejected" if p.status=="PNG_READY" else p.status)
        lines=[f"Original candidate | {p.source.source_type.value} | {p.source.source_id}",p.file.path,
            "SHA-256 "+p.file.fingerprint.digest,p.status,p.reason,"Raw asset, not assembled Spine image; merge remains blocked."]
        if p.image is not None and p.image.dimensions:lines.append(f"PNG: {p.image.dimensions[0]} × {p.image.dimensions[1]}")
        for name,size,status in p.atlas_pages:lines.append(f"Declared page {name} | {size[0]} × {size[1]} | {status}")
        if p.spine is not None:
            inspection=p.spine
            lines.extend((f"Spine header: {inspection.version or 'UNKNOWN'}",
                f"Atlas: {inspection.atlas.path if inspection.atlas else 'NOT_OBSERVED'}",
                "Playback: BLOCKED_A03 — no decoded animation or verified rendering"))
            for check in inspection.textures:
                lines.append(f"{check.page} | {check.file.path if check.file else 'NOT_OBSERVED'} | declared {check.declared_size} | actual {check.actual_size} | {check.status} | bounds in/out/unknown {check.region_counts}")
            lines.extend(inspection.diagnostics)
        self.preview_info.setPlainText("\n".join(lines))
        self.update_resource_inspection()
        self.status.setText("Original asset preview | "+p.status)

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
            dirty+="; file operation requests are not included in v1"
        self.config_dirty_label.setText("Changes since volatile configuration: "+dirty+" | Durable save: NOT_RUN")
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
            self.config_info.setPlainText("Invalid configuration request; no change")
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
            self.config_info.setPlainText("Configuration context changed; durable save NOT_RUN. List to reconcile any memory draft.")
            return
        if result.status is not ResultStatus.OK or not isinstance(result.data,SkinPlanView):
            self.config_view=None
            # Only use structured diagnostic keys, never paths or raw exceptions.
            keys=", ".join(e.message_key for e in result.errors)
            self.config_info.setPlainText(f"Configuration response {result.status.value}: {keys or 'unavailable'}; durable save NOT_RUN. List to reconcile any memory draft.")
            return
        view=result.data
        request=self.requested
        if (not isinstance(request,SkinPlanIntent)
                or (request.operation=="PREVIEW_SAVE" and (view.status!="SAVE_PREVIEW_ONLY" or view.preview_id is None))
                or (request.operation=="APPLY_SAVE" and (view.status!="VOLATILE_DRAFT_UPDATED" or view.selected not in view.rows))
                or (request.operation=="LOAD" and (view.selected!=request.target or view.restored is None))):
            self.config_view=None
            self.config_info.setPlainText("Unexpected configuration result; list and review again.")
            return
        self.config_view=view
        if not self.pack_session.accept_revision(view.index_revision):
            self.present_pack_heroes("Index revision changed; captured heroes cleared")
            self.clear_pack_review()
        if self.index_revision is not None and self.index_revision!=view.index_revision:
            self.picker_current=False
            self.clear_context("Index revision changed; reload hero editor")
        previous_selected=self.config_targets.currentIndex()>=0
        previous=self.config_targets.currentData()
        self.config_targets.blockSignals(True)
        self.config_targets.clear()
        self.config_targets.addItem("New volatile configuration draft",None)
        for row in view.rows:
            self.config_targets.addItem(f"{row.name} | {row.workspace_id} | g{row.generation} | schema {row.schema_version} | {row.read_status}",row)
        for target in view.workspace_targets:
            self.config_targets.addItem(f"Attach to existing Workspace | {target.workspace_id} | g{target.generation} | {target.original_copy_count} original copies",target)
        chosen=view.selected or previous
        # QVariant comparison of arbitrary Python dataclasses is not reliable.
        # Match the complete typed row in Python, never silently choose New.
        idx=next((i for i in range(self.config_targets.count()) if self.config_targets.itemData(i)==chosen),-1) if view.selected is not None or previous_selected else -1
        self.config_targets.setCurrentIndex(idx)
        self.config_targets.blockSignals(False)
        self.config_preview=view.preview_id
        self.config_preview_binding=self.config_binding() if view.preview_id is not None and idx>=0 else None
        lines=[view.status,"Volatile Workspace draft only; durable save / registry / staging / Export NOT_RUN.",
            f"Configuration format: v{view.config.schema_version}" if view.config else "Configuration format: v1"]
        if view.config is not None:
            lines.append(f"Plan {view.config.plan_id} | {view.config.pack_name} | {len(view.config.heroes)} heroes")
            if view.status=="SAVE_PREVIEW_ONLY" and isinstance(request.target,SkinPlanWorkspaceRow):
                lines.append(f"Attach configuration to {request.target.workspace_id} | g{request.target.generation} | {request.target.original_copy_count} existing original copies preserved")
        if view.restored is not None:
            lines.extend(f"{f.hero_id} | {f.kind} | {f.item_id} | {f.status}" for f in view.restored.review.findings)
            lines.extend(view.restored.blockers)
            if view.restored.draft is not None:
                self.pack_session.inputs=tuple(h.inputs for h in view.restored.draft.heroes)
                self.pack_name.setText(view.config.pack_name)
                self.present_pack_heroes("Restored requests only; fresh validation required")
                self.refresh_pack_preparation()
            else:lines.append("Historical review only; current pack requests retained")
        if view.status=="VOLATILE_DRAFT_UPDATED" or (view.restored is not None and view.restored.draft is not None):
            self.config_baseline=view.config
            self.config_baseline_row=view.selected
        if idx<0:lines.append("Previous target changed or disappeared; explicitly select a current row.")
        if self.file_plan_review is not None and self.file_plan_review.decisions:
            lines.append("File operation requests are session-only and not included in configuration v1.")
        self.config_info.setPlainText("\n".join(lines))
        self.update_config_buttons()

    def update_buttons(self,*_):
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
