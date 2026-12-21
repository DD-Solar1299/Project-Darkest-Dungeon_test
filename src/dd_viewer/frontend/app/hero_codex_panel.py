"""P02 static read-only Codex; no filesystem, parser, generated lore or edit actions."""
from dd_viewer.frontend.ui_language import relabel_choice
from dd_viewer.frontend.components.state import DataState,present_status_badge,TaskProgress
from dd_viewer.frontend.components.primitives import add_exact_picker_rows
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QLineEdit,QPlainTextEdit,QTabWidget,QListWidget,QListWidgetItem,QStackedWidget
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.hero_codex import HeroCodex
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.frontend.app.hero_mechanic_text import mechanic_lines

class HeroCodexPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.active=False
        self.task_id=None
        self.operation=None
        self.page=None
        self.snapshot=None
        self.expected=None
        self.requested=None
        self.loaded_language=None
        self.content_ref=None
        self.related_ref=None
        self.detail_messages={}
        self.picker_stale=True
        self.stale=True
        self.message=""
        layout=QVBoxLayout(self)
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.source=QComboBox()
        self.source.addItem(self.shell.ui("field.all_sources"),None)
        for source in SOURCE_TYPES:self.source.addItem(source.value,source.value)
        self.load=QPushButton()
        self.next=QPushButton()
        self.choices=QComboBox()
        self.select=QPushButton()
        add_exact_picker_rows(layout,self.search,self.source,self.load,self.next,self.choices,self.select)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.task_progress=TaskProgress()
        layout.addWidget(self.task_progress)
        self.tabs=QTabWidget()
        self.overview=QPlainTextEdit()
        self.overview.setReadOnly(True)
        self.background_page=QWidget()
        background_layout=QVBoxLayout(self.background_page)
        background_layout.addWidget(self.overview,1)
        self.comic_note=QLabel()
        self.comic_note.setTextFormat(Qt.TextFormat.PlainText)
        self.comic_note.setWordWrap(True)
        background_layout.addWidget(self.comic_note)
        self.comic_manage=QPushButton("Open Hero Settings — comic management")
        self.comic_manage.clicked.connect(lambda:self.shell.open_comic_settings())
        background_layout.addWidget(self.comic_manage)
        self.tabs.addTab(self.background_page,self.shell.ui("tab.hero_background"))
        text_page=QWidget()
        col=QVBoxLayout(text_page)
        self.text_search=QLineEdit()
        self.text_search.setMaxLength(256)
        self.text_search.setPlaceholderText(self.shell.ui("hint.filter_observed_key_or_text"))
        self.category=QComboBox()
        for key,value in (("field.all",""),("label.combat_candidate","COMBAT_KEY_CANDIDATE"),("label.camping_candidate","CAMPING_KEY_CANDIDATE"),("label.mode_bark_id","MODE_BARK_ID"),("label.unclassified_bark","BARK_UNCLASSIFIED"),("label.journal_candidate","JOURNAL_KEY_CANDIDATE"),("label.unclassified","UNCLASSIFIED")):
            self.category.addItem(self.shell.ui(key),value)
        col.addWidget(self.category)
        col.addWidget(self.text_search)
        self.text_list=QListWidget()
        col.addWidget(self.text_list,1)
        self.text_detail=QPlainTextEdit()
        self.text_detail.setReadOnly(True)
        col.addWidget(self.text_detail,1)
        self.tabs.addTab(text_page,self.shell.ui("tab.dialogue_journal_evidence"))
        self.mechanic=QPlainTextEdit()
        self.mechanic.setReadOnly(True)
        self.tabs.addTab(self.mechanic,self.shell.ui("tab.shared_mechanic_evidence"))
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic),False)
        self.content_pane=QPlainTextEdit()
        self.content_pane.setReadOnly(True)
        content_page=QWidget()
        content_layout=QVBoxLayout(content_page)
        content_layout.addWidget(self.content_pane,1)
        content_row=QHBoxLayout()
        self.content_choices=QComboBox()
        self.content_open=QPushButton("Inspect exact record")
        content_row.addWidget(self.content_choices,1)
        content_row.addWidget(self.content_open)
        content_layout.addLayout(content_row)
        self.content_detail=QPlainTextEdit()
        self.content_detail.setReadOnly(True)
        content_layout.addWidget(self.content_detail,1)
        self.tabs.addTab(content_page,self.shell.ui("tab.party_town_buildings"))
        from dd_viewer.frontend.app.special_event_panel import SpecialEventPanel
        self.special_panel=SpecialEventPanel(self.shell.ui)
        self.special_ref=None
        self.tabs.addTab(self.special_panel,self.shell.ui("tab.special_events"))
        self.tabs.setTabVisible(self.tabs.indexOf(self.special_panel),False)
        self.special_panel.inspect_requested.connect(self.inspect_special_event)
        self.related_page=QWidget()
        related_layout=QVBoxLayout(self.related_page)
        filters=QHBoxLayout()
        self.related_category=QComboBox()
        self.related_category.addItem(self.shell.ui("field.all_types"),None)
        self.related_class=QComboBox()
        for key,value in (("label.all_declarations",None),("label.exclusive_declaration","EXCLUSIVE_DECLARATION"),("label.related_declaration","RELATED_DECLARATION"),("label.unresolved_reference","UNRESOLVED_REFERENCE")):
            self.related_class.addItem(self.shell.ui(key),value)
        self.related_search=QLineEdit()
        self.related_search.setMaxLength(256)
        self.related_search.setPlaceholderText(self.shell.ui("hint.filter_id_summary"))
        for widget in (self.related_category,self.related_class,self.related_search):filters.addWidget(widget)
        related_layout.addLayout(filters)
        self.related_note=QLabel()
        self.related_note.setTextFormat(Qt.TextFormat.PlainText)
        self.related_note.setWordWrap(True)
        related_layout.addWidget(self.related_note)
        self.related_list=QListWidget()
        related_layout.addWidget(self.related_list,1)
        self.related_evidence=QPlainTextEdit()
        self.related_evidence.setReadOnly(True)
        related_layout.addWidget(self.related_evidence,1)
        actions=QHBoxLayout()
        self.related_open=QPushButton("Inspect exact record")
        self.related_close=QPushButton("Close detail")
        actions.addWidget(self.related_open)
        actions.addWidget(self.related_close)
        related_layout.addLayout(actions)
        self.related_detail=QPlainTextEdit()
        self.related_detail.setReadOnly(True)
        self.related_detail.hide()
        related_layout.addWidget(self.related_detail,1)
        self.tabs.addTab(self.related_page,self.shell.ui("tab.related_content_more"))
        self.registered_page=QWidget()
        registered_layout=QVBoxLayout(self.registered_page)
        self.registered_mode=QComboBox()
        self.registered_mode.addItem(self.shell.ui("field.list"),"list")
        self.registered_mode.addItem(self.shell.ui("field.graph"),"graph")
        registered_layout.addWidget(self.registered_mode)
        self.registered_list=QListWidget()
        from dd_viewer.frontend.app.registered_relation_graph import RegisteredRelationGraph
        self.registered_graph=RegisteredRelationGraph(self.shell.ui)
        self.registered_views=QStackedWidget()
        self.registered_views.addWidget(self.registered_list)
        self.registered_views.addWidget(self.registered_graph)
        registered_layout.addWidget(self.registered_views,1)
        self.registered_evidence=QPlainTextEdit()
        self.registered_evidence.setReadOnly(True)
        registered_layout.addWidget(self.registered_evidence,1)
        self.registered_open=QPushButton("Inspect exact related hero")
        self.registered_close=QPushButton("Close detail")
        row=QHBoxLayout()
        row.addWidget(self.registered_open)
        row.addWidget(self.registered_close)
        registered_layout.addLayout(row)
        self.registered_detail=QPlainTextEdit()
        self.registered_detail.setReadOnly(True)
        self.registered_detail.hide()
        registered_layout.addWidget(self.registered_detail,1)
        self.tabs.addTab(self.registered_page,self.shell.ui("tab.registered_relations"))
        self.tabs.setTabVisible(self.tabs.indexOf(self.registered_page),False)
        self.registered_ref=None
        self.registered_lookup=None
        self.registered_manage=QPushButton("Open Hero Settings — registered relations")
        self.registered_manage.clicked.connect(lambda:self.shell.open_comic_settings(relations=True))
        background_layout.addWidget(self.registered_manage)
        self.registered_note=QLabel()
        self.registered_note.setTextFormat(Qt.TextFormat.PlainText)
        background_layout.addWidget(self.registered_note)
        self.coverage=QPlainTextEdit()
        self.coverage.setReadOnly(True)
        self.tabs.addTab(self.coverage,self.shell.ui("tab.coverage_limitations"))
        layout.addWidget(self.tabs,1)
        self.load.clicked.connect(lambda:self.load_choices(None))
        self.next.clicked.connect(lambda:self.load_choices(self.page.next_cursor if self.page else None))
        self.select.clicked.connect(self.select_choice)
        self.search.returnPressed.connect(lambda:self.load_choices(None))
        self.search.textChanged.connect(self.invalidate_picker)
        self.source.currentIndexChanged.connect(self.invalidate_picker)
        self.choices.currentIndexChanged.connect(self.update_buttons)
        self.text_search.textChanged.connect(self.filter_text)
        self.category.currentIndexChanged.connect(self.filter_text)
        self.content_choices.currentIndexChanged.connect(self.content_choice_changed)
        self.content_open.clicked.connect(self.inspect_content)
        self.text_list.currentItemChanged.connect(self.show_text)
        self.related_category.currentIndexChanged.connect(self.filter_related)
        self.related_class.currentIndexChanged.connect(self.filter_related)
        self.related_search.textChanged.connect(self.filter_related)
        self.related_list.currentItemChanged.connect(self.show_related)
        self.related_open.clicked.connect(self.inspect_related)
        self.related_close.clicked.connect(self.close_related)
        self.registered_mode.currentIndexChanged.connect(self.registered_views.setCurrentIndex)
        self.registered_graph.relation_selected.connect(self.select_registered_id)
        self.registered_list.currentItemChanged.connect(self.show_registered)
        self.registered_open.clicked.connect(self.inspect_registered)
        self.registered_close.clicked.connect(self.close_registered)
        bridge.event.connect(self.update_buttons)
        bridge.completed.connect(self.completed)
        self.translate()
        self.hide()

    def language(self):
        return self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language

    def translate(self):
        self.special_panel.translate()
        ui=self.shell.ui
        for widget,key in ((self.comic_manage,"action.open_hero_settings_comic_management"),(self.content_open,"action.inspect_exact_record"),(self.related_open,"action.inspect_exact_record"),(self.related_close,"action.close_details"),(self.registered_open,"action.inspect_exact_related_hero"),(self.registered_close,"action.close_details"),(self.registered_manage,"action.open_hero_settings_registered_relations")):
            widget.setText(ui(key))
        for combo,pairs in ((self.category,(("field.all",""),("label.combat_candidate","COMBAT_KEY_CANDIDATE"),("label.camping_candidate","CAMPING_KEY_CANDIDATE"),("label.mode_bark_id","MODE_BARK_ID"),("label.unclassified_bark","BARK_UNCLASSIFIED"),("label.journal_candidate","JOURNAL_KEY_CANDIDATE"),("label.unclassified","UNCLASSIFIED"))),(self.related_class,(("label.all_declarations",None),("label.exclusive_declaration","EXCLUSIVE_DECLARATION"),("label.related_declaration","RELATED_DECLARATION"),("label.unresolved_reference","UNRESOLVED_REFERENCE")))):
            for key,value in pairs:relabel_choice(combo,value,self.shell.ui(key))
        relabel_choice(self.source,None,self.shell.ui("field.all_sources"))
        self.text_search.setPlaceholderText(self.shell.ui("hint.filter_observed_key_or_text"))
        relabel_choice(self.related_category,None,self.shell.ui("field.all_types"))
        self.related_search.setPlaceholderText(self.shell.ui("hint.filter_id_summary"))
        relabel_choice(self.registered_mode,"list",self.shell.ui("field.list"))
        relabel_choice(self.registered_mode,"graph",self.shell.ui("field.graph"))
        relabel_choice(self.choices,None,self.shell.ui("field.select_exact_hero"))
        relabel_choice(self.content_choices,None,self.shell.ui("field.select_exact_content_relation"))
        self.tabs.setTabText(0,self.shell.ui("tab.hero_background"))
        self.tabs.setTabText(1,self.shell.ui("tab.dialogue_journal_evidence"))
        self.tabs.setTabText(2,self.shell.ui("tab.shared_mechanic_evidence"))
        self.tabs.setTabText(3,self.shell.ui("tab.party_town_buildings"))
        self.tabs.setTabText(4,self.shell.ui("tab.special_events"))
        self.tabs.setTabText(5,self.shell.ui("tab.related_content_more"))
        self.tabs.setTabText(6,self.shell.ui("tab.registered_relations"))
        self.tabs.setTabText(7,self.shell.ui("tab.coverage_limitations"))
        if self.loaded_language is not None and self.loaded_language!=self.language():
            self.invalidate()
        self.search.setPlaceholderText(self.shell.ui("hint.hero_name_or_id"))
        self.load.setText(self.shell.ui("action.load_heroes"))
        self.next.setText(self.shell.ui("action.next"))
        self.select.setText(self.shell.ui("action.open_selected"))
        if self.snapshot is not None:
            self.render_overview(self.snapshot)
            self.render_coverage(self.snapshot)
            self.render_content_report(self.snapshot)
            self.show_text(self.text_list.currentItem())
            self.render_related_evidence(self.related_list.currentItem())
            self.mechanic.setPlainText("\n".join(mechanic_lines(self.snapshot.mechanics,self.shell.ui)))
        if self.registered_lookup is not None:
            self.registered_graph.present(self.registered_lookup)
            item=self.registered_list.currentItem()
            if item is not None:
                from dd_viewer.frontend.app.registered_relation_editor import relation_text
                entry=item.data(Qt.ItemDataRole.UserRole)
                self.registered_graph.select_id(entry.record.relation_id)
                self.registered_evidence.setPlainText(relation_text(entry,self.shell.ui))
            self.registered_note.setText(self.shell.ui("status.registered_relation_status_value_session_only").format(data_status=self.registered_lookup.status))
        for widget,key in tuple(self.detail_messages.items()):widget.setPlainText(ui(key))
        self.update_buttons()

    def set_detail_message(self,widget,key):
        self.detail_messages[widget]=key
        widget.setPlainText(self.shell.ui(key))

    def show_route(self,route):
        was_active=self.active
        self.active=route=="hero.codex"
        self.setVisible(self.active)
        if not self.active and self.task_id is not None:self.bridge.cancel(self.task_id)
        # Shell retranslation calls show_route for the already active route.
        # Refresh on entry, not when only the UI language changes.
        if self.active and not was_active:
            self.refresh_comic()
            self.refresh_registered()
        self.update_buttons()

    def conditions(self):
        return self.search.text(),self.source.currentData(),self.language()

    def invalidate_picker(self,*_):
        self.picker_stale=True
        self.update_buttons()

    def invalidate(self,reason="action.reload_required"):
        self.stale=True
        self.picker_stale=True
        self.snapshot=None
        self.message=reason
        self.overview.clear()
        self.comic_note.clear()
        self.registered_note.clear()
        self.registered_lookup=None
        self.registered_graph.present(None)
        self.registered_mode.setCurrentIndex(0)
        self.registered_list.clear()
        self.registered_evidence.clear()
        self.close_registered()
        self.tabs.setTabVisible(self.tabs.indexOf(self.registered_page),False)
        self.coverage.clear()
        self.content_pane.clear()
        self.content_detail.clear()
        self.content_choices.clear()
        self.content_ref=None
        self.special_ref=None
        self.special_panel.present(None)
        self.special_panel.set_current(False)
        self.tabs.setTabVisible(self.tabs.indexOf(self.special_panel),False)
        self.related_ref=None
        self.related_list.clear()
        self.related_evidence.clear()
        self.related_note.clear()
        self.close_related()
        self.mechanic.clear()
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic),False)
        self.text_list.clear()
        self.text_detail.clear()
        self.update_buttons()

    def update_buttons(self,*_):
        self.task_progress.present_owned(self.bridge.active,self.task_id)
        ready=self.active and self.task_id is None and self.bridge.accepting
        self.load.setEnabled(ready)
        self.next.setEnabled(ready and not self.picker_stale and self.page is not None and self.page.next_cursor is not None)
        self.select.setEnabled(ready and not self.picker_stale and self.choices.currentData() is not None)
        for w in (self.search,self.source,self.choices):w.setEnabled(ready)
        self.text_search.setEnabled(ready and self.snapshot is not None and not self.stale)
        self.category.setEnabled(self.text_search.isEnabled())
        self.comic_manage.setEnabled(self.text_search.isEnabled() and getattr(self.shell,'hero_comic_settings_panel',None) is not None)
        self.registered_manage.setEnabled(self.comic_manage.isEnabled())
        self.registered_list.setEnabled(self.text_search.isEnabled())
        self.registered_graph.setEnabled(self.text_search.isEnabled())
        self.registered_mode.setEnabled(self.text_search.isEnabled())
        item=self.registered_list.currentItem()
        entry=item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        self.registered_open.setEnabled(self.text_search.isEnabled() and entry is not None and entry.selected_revision_status=="EXACT_SELECTED_REVISION")
        self.registered_close.setEnabled(self.task_id is None and not self.registered_detail.isHidden())
        self.special_panel.set_current(self.text_search.isEnabled())
        self.content_choices.setEnabled(self.text_search.isEnabled())
        self.content_open.setEnabled(self.text_search.isEnabled() and self.content_choices.currentData() is not None)
        related_ready=self.text_search.isEnabled() and self.snapshot.related_content is not None
        for widget in (self.related_category,self.related_class,self.related_search,self.related_list):widget.setEnabled(related_ready)
        selected=self.related_list.currentItem()
        entry=selected.data(Qt.ItemDataRole.UserRole) if selected is not None else None
        self.related_open.setEnabled(related_ready and entry is not None and entry.ref is not None)
        self.related_close.setEnabled(self.task_id is None and not self.related_detail.isHidden())
        present_status_badge(self.note,self.shell.ui("label.read_only_candidates_are_not_verified_dialogue_story_associations")+(" | "+("".join(self.shell.ui(k) for k in self.message) if isinstance(self.message,tuple) else self.shell.ui(self.message)) if self.message else ""),state=DataState.LOADING if self.task_id is not None else DataState.STALE if self.stale and self.snapshot is not None else None)

    def submit(self,command,op):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        try:self.task_id=self.bridge.submit(command).operation_id
        except (ValueError,TypeError):
            self.message="status.request_rejected"
            self.update_buttons()
            return
        self.operation=op
        self.requested=self.conditions()
        self.update_buttons()

    def load_choices(self,cursor):
        if not self.load.isEnabled():return
        source=self.source.currentData()
        types=SOURCE_TYPES if source is None else tuple(x for x in SOURCE_TYPES if x.value==source)
        self.picker_stale=True
        self.submit(ReadCommand(R.VIEW_LIST,query=Query("hero_list",self.language(),text=self.search.text(),page_request=PageRequest(24,cursor)),source_types=types),"list")

    def select_choice(self):
        if self.select.isEnabled():self.open_exact(self.choices.currentData(),self.page.index_revision)

    def open_exact(self,ref,revision):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        picker_current=not self.picker_stale and self.page is not None and self.page.index_revision==revision
        self.invalidate("label.loading_exact_hero")
        self.picker_stale=not picker_current
        self.expected=(ref,revision)
        self.submit(ReadCommand(R.HERO_CODEX,record_ref=ref,expected_index_revision=revision,
            hero_language=self.language(),source_types=(ref.source,)),"detail")

    def content_choice_changed(self,*_):
        self.content_detail.clear()
        self.update_buttons()

    def inspect_content(self):
        if not self.content_open.isEnabled():return
        self.content_ref=self.content_choices.currentData()
        self.content_detail.clear()
        self.submit(ReadCommand(R.DETAIL,record_ref=self.content_ref,expected_index_revision=self.snapshot.index_revision,
            source_types=(self.content_ref.source,)),"content")

    def present_special_events(self):
        from dd_viewer.shared.models.hero_special_events import SpecialEventReport
        self.special_ref=None
        v=self.snapshot
        report=v.special_events if v is not None and not self.stale else None
        if not isinstance(report,SpecialEventReport) or (report.hero_ref,report.index_revision)!=(v.hero_ref,v.index_revision):
            report=None
        self.special_panel.present(report)
        self.tabs.setTabVisible(self.tabs.indexOf(self.special_panel),
            v is not None and not self.stale and (report is None or self.special_panel.categories.count()>0))
        self.special_panel.set_current(self.active and self.task_id is None and not self.stale and self.bridge.accepting)

    def inspect_special_event(self,ref):
        if (not self.active or self.stale or self.snapshot is None or self.task_id is not None
            or not self.bridge.accepting or not self.special_panel.inspect.isEnabled()
            or ref!=self.special_panel.selected_ref() or self.special_panel.report!=self.snapshot.special_events):
            return
        self.special_ref=ref
        self.special_panel.show_exact_message("label.checking_exact_event_destination")
        self.submit(ReadCommand(R.DETAIL,record_ref=ref,expected_index_revision=self.snapshot.index_revision,
            source_types=(ref.source,)),"special")
        if self.task_id is None:
            self.special_ref=None
            self.special_panel.show_exact_message("status.exact_detail_request_rejected")

    def close_related(self):
        self.detail_messages.pop(self.related_detail,None)
        self.related_detail.clear()
        self.related_detail.hide()
        self.related_ref=None
        self.update_buttons()

    def filter_related(self,*_):
        self.close_related()
        self.related_list.clear()
        self.related_evidence.clear()
        if self.snapshot is None or self.stale or self.snapshot.related_content is None:return
        report=self.snapshot.related_content
        kind=self.related_category.currentData()
        classification=self.related_class.currentData()
        needle=self.related_search.text().casefold()
        for entry in report.entries:
            if kind is not None and entry.category!=kind:continue
            if classification is not None and entry.classification!=classification:continue
            if needle not in (entry.data_id+" "+entry.summary).casefold():continue
            item=QListWidgetItem(f"{entry.category} | {entry.data_id} | {entry.classification}")
            item.setData(Qt.ItemDataRole.UserRole,entry)
            self.related_list.addItem(item)
        self.related_note.setText(self.shell.ui("label.value_value_shown_value_evidence_entries_name_data_id_fallback").format(report_coverage=report.coverage,value_1=self.related_list.count(),report_entries_count=len(report.entries)))
        self.update_buttons()

    def show_related(self,item,*_):
        self.close_related()
        self.render_related_evidence(item)

    def render_related_evidence(self,item):
        self.related_evidence.clear()
        if item is None or self.snapshot is None or self.stale:return
        entry=item.data(Qt.ItemDataRole.UserRole)
        lines=[f"{entry.category} | {entry.data_id}",entry.classification,entry.summary,entry.resolution,
            self.shell.ui("label.native_localized_name_description_unverified_mapping")]
        lines.extend(self.shell.ui("label.path_value_value_value_value_rvalue").format(ref_entity_type=ref.entity_type,ref_data_id=ref.data_id,ref_source_id=ref.source_id,ref_record_id=ref.record_id,ref_record_revision=ref.record_revision) for ref in entry.path)
        for evidence in entry.evidence:
            lines.append(f"{evidence.evidence_type.value} | {evidence.verification.value} | {evidence.file_ref.path}:{evidence.span} | SHA-256 {evidence.file_ref.fingerprint.digest if evidence.file_ref.fingerprint else 'UNKNOWN'} | {evidence.raw_value!r}")
        if entry.ref is None:lines.append(self.shell.ui("status.exact_destination_unavailable"))
        self.related_evidence.setPlainText("\n".join(lines))
        self.update_buttons()

    def inspect_related(self):
        if not self.related_open.isEnabled():return
        entry=self.related_list.currentItem().data(Qt.ItemDataRole.UserRole)
        self.related_ref=entry.ref
        self.set_detail_message(self.related_detail,"label.loading_exact_record")
        self.related_detail.show()
        self.submit(ReadCommand(R.DETAIL,record_ref=entry.ref,expected_index_revision=self.snapshot.index_revision,
            source_types=(entry.ref.source,)),"related")
        self.update_buttons()

    def close_registered(self):
        self.detail_messages.pop(self.registered_detail,None)
        self.registered_ref=None
        self.registered_detail.clear()
        self.registered_detail.hide()
        self.update_buttons()

    def select_registered_id(self,rid):
        if not self.registered_list.isEnabled():return
        for i in range(self.registered_list.count()):
            item=self.registered_list.item(i)
            if item.data(Qt.ItemDataRole.UserRole).record.relation_id==rid:
                self.registered_list.setCurrentItem(item)
                return

    def show_registered(self,item,*_):
        self.registered_graph.select_id(item.data(Qt.ItemDataRole.UserRole).record.relation_id if item is not None else None)
        self.close_registered()
        self.registered_evidence.clear()
        if item is not None:
            from dd_viewer.frontend.app.registered_relation_editor import relation_text
            self.registered_evidence.setPlainText(relation_text(item.data(Qt.ItemDataRole.UserRole),self.shell.ui))
        self.update_buttons()

    def refresh_registered(self):
        from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationLookup
        previous=self.registered_list.currentItem()
        old_id=previous.data(Qt.ItemDataRole.UserRole).record.relation_id if previous is not None else None
        self.registered_graph.present(None)
        self.registered_lookup=None
        self.registered_list.clear()
        self.registered_evidence.clear()
        self.close_registered()
        self.tabs.setTabVisible(self.tabs.indexOf(self.registered_page),False)
        self.registered_note.clear()
        if self.snapshot is None or self.stale:return
        service=self.shell.settings_service
        if service is None or not hasattr(service,"relation_lookup"):
            self.registered_note.setText(self.shell.ui("label.registered_relation_lookup_unavailable"))
            return
        result=service.relation_lookup(self.snapshot.hero_ref)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or not isinstance(result.data,RegisteredRelationLookup) or result.data.hero_ref!=self.snapshot.hero_ref:
            self.registered_note.setText(self.shell.ui("error.registered_relation_lookup_failed"))
            return
        self.registered_lookup=result.data
        self.registered_graph.present(result.data)
        self.registered_note.setText(self.shell.ui("status.registered_relation_status_value_session_only").format(data_status=result.data.status))
        for entry in result.data.items:
            item=QListWidgetItem(f"{entry.record.draft.name} | {entry.record.draft.kind.value} | {entry.other_endpoint.data_id} | {entry.other_endpoint.source_id}")
            item.setData(Qt.ItemDataRole.UserRole,entry)
            self.registered_list.addItem(item)
            if entry.record.relation_id==old_id:self.registered_list.setCurrentItem(item)
        if not result.data.items:self.registered_mode.setCurrentIndex(0)
        self.tabs.setTabVisible(self.tabs.indexOf(self.registered_page),bool(result.data.items))
        self.update_buttons()

    def inspect_registered(self):
        if not self.registered_open.isEnabled():return
        entry=self.registered_list.currentItem().data(Qt.ItemDataRole.UserRole)
        # Recheck the user library before resolving the exact current game record.
        result=self.shell.settings_service.relation_lookup(self.snapshot.hero_ref)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or result.data!=self.registered_lookup:
            self.refresh_registered()
            self.message="label.relation_changed_reselect"
            self.update_buttons()
            return
        self.registered_ref=entry.other_endpoint
        self.set_detail_message(self.registered_detail,"label.checking_exact_related_hero")
        self.registered_detail.show()
        self.submit(ReadCommand(R.DETAIL,record_ref=self.registered_ref,expected_index_revision=self.snapshot.index_revision,
            source_types=(self.registered_ref.source,)),"registered")

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            settings=getattr(self.shell,"hero_comic_settings_panel",None)
            if (settings is not None and event.task.operation_id==settings.task_id and self.snapshot is not None and
                result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and result.revision is not None and
                result.revision.index_revision==self.snapshot.index_revision):return
            if self.page is not None or self.snapshot is not None:self.invalidate("action.other_task_completed_reload")
            return
        op=self.operation
        self.task_id=None
        self.operation=None
        if op=="special":
            if not self.active or self.snapshot is None or self.stale or self.requested!=self.conditions():
                self.invalidate("status.special_event_request_cancelled_or_stale_reload")
                return
            if result.revision is not None and result.revision.index_revision!=self.snapshot.index_revision:
                self.invalidate("action.special_event_index_revision_changed_reload")
                return
            valid=(result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and isinstance(result.data,ViewerDetail)
                and result.revision is not None and result.revision.index_revision==self.snapshot.index_revision
                and result.data.record.ref==self.special_ref==self.special_panel.selected_ref()
                and not result.data.record.metadata["stale"])
            if valid:
                ref=self.special_ref
                self.special_panel.show_exact_detail(f"{ref.entity_type} | {ref.data_id} | {ref.source_id} | {ref.record_id} | r{ref.record_revision}\n"+
                    "\n".join(f"{raw.file_ref.path}\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in result.data.raw_files))
                self.message="label.exact_event_destination_read_only"
            else:
                self.special_panel.show_exact_message(result.errors[0].message_key if result.errors else "status.exact_destination_unavailable")
                self.message="status.event_detail_unavailable_selection_retained"
            self.special_ref=None
            self.update_buttons()
            return
        if op=="registered" and self.active and self.snapshot is not None and not self.stale and self.requested==self.conditions():
            valid=(result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and isinstance(result.data,ViewerDetail)
                and result.revision is not None and result.revision.index_revision==self.snapshot.index_revision
                and result.data.record.ref==self.registered_ref and not result.data.record.metadata["stale"])
            if valid:
                from dd_viewer.frontend.app.registered_relation_editor import ref_label
                self.detail_messages.pop(self.registered_detail,None)
                self.registered_detail.setPlainText(ref_label(self.registered_ref)+"\n"+
                    "\n".join(f"{raw.file_ref.path}\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in result.data.raw_files))
                self.message="label.exact_related_hero_read_only"
            else:
                self.set_detail_message(self.registered_detail,result.errors[0].message_key if result.errors else "status.exact_destination_unavailable")
                self.message="status.registered_relation_destination_unavailable_selection_retained"
                if result.revision is not None and result.revision.index_revision!=self.snapshot.index_revision:
                    self.stale=True
                    self.picker_stale=True
            self.update_buttons()
            return
        if op=="related" and self.active and self.requested==self.conditions() and self.snapshot is not None and not self.stale:
            valid=(result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and isinstance(result.data,ViewerDetail)
                and result.revision is not None and result.revision.index_revision==self.snapshot.index_revision
                and result.data.record.ref==self.related_ref and not result.data.record.metadata["stale"])
            if valid:
                self.detail_messages.pop(self.related_detail,None)
                self.related_detail.setPlainText(f"{self.related_ref.entity_type} | {self.related_ref.data_id} | {self.related_ref.source_id} | {self.related_ref.record_id}\n"+
                    "\n".join(f"{raw.file_ref.path}\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in result.data.raw_files))
                self.message="label.exact_committed_content_read_only"
            else:
                self.set_detail_message(self.related_detail,result.errors[0].message_key if result.errors else "status.exact_destination_unavailable")
                self.message="status.related_detail_unavailable_selection_retained"
                if result.revision is not None and result.revision.index_revision!=self.snapshot.index_revision:
                    self.stale=True
                    self.picker_stale=True
                    self.message=(self.message,"label.reload_required")
            self.update_buttons()
            return
        if (not self.active or self.requested!=self.conditions() or result.status not in (ResultStatus.OK,ResultStatus.PARTIAL)):
            self.invalidate(result.errors[0].message_key if result.errors else "status.cancelled_stale")
            return
        self.loaded_language=self.language()
        if op=="list" and isinstance(result.data,Page) and all(isinstance(x,HeroCandidateItem) for x in result.data.items):
            self.page=result.data
            self.choices.blockSignals(True)
            self.choices.clear()
            self.choices.addItem(self.shell.ui("field.select_exact_hero"),None)
            for row in self.page.items:
                if row.record_ref is not None and not row.candidate.stale:
                    ref=row.record_ref
                    self.choices.addItem(f"{row.display_name or ref.data_id} | {ref.source.value} | {ref.source_id}",ref)
            self.choices.blockSignals(False)
            self.picker_stale=False
            self.message="action.select_hero"
        elif op=="content" and isinstance(result.data,ViewerDetail) and self.snapshot is not None and not self.stale and result.revision is not None and result.revision.index_revision==self.snapshot.index_revision and result.data.record.ref==self.content_ref and not result.data.record.metadata["stale"]:
            self.content_detail.setPlainText(f"{self.content_ref.data_id} | {self.content_ref.record_id}\n"+
                "\n".join(f"{raw.file_ref.path}\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in result.data.raw_files))
            self.message="label.exact_committed_content_read_only"
        elif op=="detail" and isinstance(result.data,HeroCodex) and (result.data.hero_ref,result.data.index_revision)==self.expected and result.revision is not None and result.revision.index_revision==self.expected[1]:
            self.snapshot=result.data
            self.stale=False
            self.message="label.static_evidence_only"
            self.present()
        else:self.invalidate("label.unexpected_response")
        self.update_buttons()

    def refresh_comic(self):
        self.comic_note.clear()
        if self.snapshot is None or self.stale:return
        service=self.shell.settings_service
        if service is None or not hasattr(service,"comic_lookup"):
            self.comic_note.setText(self.shell.ui("label.app_comic_lookup_unavailable"))
            return
        from dd_viewer.shared.models.comic_library import ComicLookup
        result=service.comic_lookup(self.snapshot.hero_ref)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or not isinstance(result.data,ComicLookup) or result.data.hero_ref!=self.snapshot.hero_ref:
            self.comic_note.setText(self.shell.ui("label.app_comic_lookup_unavailable"))
            return
        lookup=result.data
        # No candidate is presented as an official or viewable comic.
        self.comic_note.setText(self.shell.ui("status.background_comic_value_staged_candidates_value_images_unavailable_unti").format(lookup_status=lookup.status,lookup_candidates_count=len(lookup.candidates)))

    def render_overview(self,v):
        ui=self.shell.ui
        ref=v.hero_ref
        loc=v.detail.localization
        lines=[ui("field.class_id_value").format(ref_data_id=ref.data_id),
            ui("field.source_value_value").format(source_value=ref.source.value,ref_source_id=ref.source_id),
            ui("label.record_value_rvalue").format(ref_record_id=ref.record_id,ref_record_revision=ref.record_revision),
            ui("field.index_revision_value.a26896af").format(v_index_revision=v.index_revision),
            ui("label.class_localization_value_value").format(status_value=loc.status.value,loc_language=loc.language)]
        lines.extend(f"{e.text} | {e.file_ref.path}:{e.span}" for e in loc.entries)
        if v.registered_names:
            ko,en,name_ko,name_en=v.registered_names
            lines.extend((ui("label.user_registered_class_value_value").format(ko=ko,en=en),
                ui("label.user_registered_default_name_value_value_not_a_game_save_name").format(name_ko=name_ko,name_en=name_en)))
        else:lines.append(ui("label.user_registered_default_name_unbound"))
        lines.extend((ui("label.background.d72d9bf")+v.background_status,ui("label.journal")+v.journal_status,ui("label.no_generated_lore_or_default_hero_relationship")))
        self.overview.setPlainText("\n".join(lines))

    def render_coverage(self,v):
        ui=self.shell.ui
        lines=[ui("status.text_value_truncated_value").format(v_text_status=v.text_status,v_truncated=v.truncated),
            ui("label.dialogue_categories_key_candidates_only_runtime_trigger_unverified_map"),ui("label.party")+v.party_status,
            ui("label.town_event")+v.town_event_status,ui("label.special_event")+v.special_event_status,
            ui("label.related_content")+v.related_content_status,ui("label.native_comic_mapping")+v.comic_status,
            ui("label.native_relationship_mapping")+v.relationship_status,
            ui("status.unavailable_is_not_proof_of_absence_editing_belongs_to_hero_settings")]
        report=v.related_content
        if report is not None:
            lines.extend((ui("status.related_native_mappings_unverified")+", ".join(report.unsupported_categories),
                ui("label.related_limits")+", ".join(report.limitations)))
        self.coverage.setPlainText("\n".join(lines))

    def present(self):
        v=self.snapshot
        ref=v.hero_ref
        self.render_overview(v)
        self.refresh_comic()
        self.refresh_registered()
        self.present_special_events()
        self.render_coverage(v)
        self.mechanic.setPlainText("\n".join(mechanic_lines(v.mechanics,self.shell.ui)))
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic),v.mechanics is None or v.mechanics.discovery_status!="NOT_OBSERVED_IN_SUPPORTED_FIELDS")
        self.render_content_report(v,rebuild_links=True)
        report=v.related_content
        self.related_category.blockSignals(True)
        self.related_category.clear()
        self.related_category.addItem(self.shell.ui("field.all_types"),None)
        if report is not None:
            for kind in sorted(set(report.unsupported_categories)|{entry.category for entry in report.entries}):
                self.related_category.addItem(kind,kind)
        self.related_category.blockSignals(False)
        self.related_class.setCurrentIndex(0)
        self.related_search.clear()
        self.filter_related()
        self.filter_text()

    def render_content_report(self,v,rebuild_links=False):
        ui=self.shell.ui
        content=[]
        if rebuild_links:
            self.content_choices.blockSignals(True)
            self.content_choices.clear()
            self.content_choices.addItem(ui("field.select_exact_content_relation"),None)
            self.content_detail.clear()
        def link(ref):
            if rebuild_links and ref is not None and not any(self.content_choices.itemData(i)==ref for i in range(self.content_choices.count())):
                self.content_choices.addItem(f"{ref.entity_type} | {ref.data_id} | {ref.source_id} | {ref.record_id}",ref)
        for heading,rows,state in ((ui("label.party_definitions"),v.parties,v.party_status),(ui("label.town_recruitment_declarations"),v.town_events,v.town_event_status)):
            if state=="NOT_OBSERVED_IN_SUPPORTED_FIELDS":continue
            content.append(f"{heading} | {state}")
            for row in rows:
                link(row.ref)
                content.append(ui("label.value_value_value_rvalue_localized_name_unverified_mapping").format(ref_data_id=row.ref.data_id,ref_source_id=row.ref.source_id,ref_record_id=row.ref.record_id,ref_record_revision=row.ref.record_revision))
                content.append(f"{row.file_ref.path}:{row.span} | SHA-256 {row.file_ref.fingerprint.digest}")
                if row.members:content.append(ui("status.authored_member_order_rank_mapping_unverified")+", ".join(row.members))
                for member,kind,number,span in row.recruit_claims:
                    content.append(ui("label.value_value_raw_number_value_value").format(kind=kind,member=member,value_1=repr(number),span=span))
                content.extend(f"  {key}: {value!r}" for key,value in row.definition)
                for item in row.relations:
                    edge=item.edge
                    link(item.other_ref)
                    content.append(f"  {edge.target_data_id} | {edge.resolution.value} | {edge.evidence.span} | {item.other_ref.record_id if item.other_ref else 'UNRESOLVED'}")
        content.append(ui("label.related_building_reference_roles_same_build_observations_not_eligibili"))
        for building in v.buildings:
            content.append(f"{building.role} | {building.status}")
            content.extend(f"  {ref.data_id} | {ref.source_id} | {ref.record_id} | r{ref.record_revision}" for ref in building.tree_refs)
            for ref in building.tree_refs:link(ref)
        content.append(ui("label.special_events_are_shown_in_their_separate_read_only_tab_no_inferred_r"))
        if rebuild_links:self.content_choices.blockSignals(False)
        self.content_pane.setPlainText("\n".join(content))

    def filter_text(self,*_):
        self.text_list.clear()
        self.text_detail.clear()
        if self.snapshot is None or self.stale:return
        needle=self.text_search.text().casefold()
        category=self.category.currentData()
        for row in self.snapshot.text_candidates:
            if category and row.category!=category:continue
            if needle not in row.key.casefold() and not any(needle in entry.text.casefold() for entry in row.value.entries):continue
            item=QListWidgetItem(f"{row.key} | {row.value.status.value} | {row.category}")
            item.setData(Qt.ItemDataRole.UserRole,row)
            self.text_list.addItem(item)

    def show_text(self,item,*_):
        self.text_detail.clear()
        if item is None or self.snapshot is None or self.stale:return
        row=item.data(Qt.ItemDataRole.UserRole)
        lines=[row.key,row.association,row.category,row.trigger_status,self.shell.ui("label.value_language_value_fallback_value").format(status_value=row.value.status.value,value_language=row.value.language,value_fallback_step=row.value.fallback_step)]
        for claim in row.claims:
            lines.append(self.shell.ui("field.declared_value_value_value_value_value_sha_256_value").format(claim_field=claim.field,claim_raw=claim.raw,origin_ref_record_id=claim.origin_ref.record_id,file_ref_path=claim.file_ref.path,claim_line=claim.line,fingerprint_digest=claim.file_ref.fingerprint.digest))
        for entry in row.value.entries:
            lines.extend((self.shell.ui("field.value_value_occurrence_value_sha_256_value").format(file_ref_path=entry.file_ref.path,entry_span=entry.span,entry_occurrence=entry.occurrence,fingerprint_digest=entry.fingerprint.digest),entry.text))
        self.text_detail.setPlainText("\n".join(lines))
