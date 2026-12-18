"""P02 static read-only Codex; no filesystem, parser, generated lore or edit actions."""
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
        self.picker_stale=True
        self.stale=True
        self.message=""
        layout=QVBoxLayout(self)
        row=QHBoxLayout()
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.source=QComboBox()
        self.source.addItem("All sources",None)
        for source in SOURCE_TYPES:self.source.addItem(source.value,source.value)
        self.load=QPushButton()
        self.next=QPushButton()
        self.choices=QComboBox()
        self.select=QPushButton()
        for w in (self.search,self.source,self.load,self.next,self.choices,self.select):row.addWidget(w)
        layout.addLayout(row)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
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
        self.tabs.addTab(self.background_page,"Hero / Background")
        text_page=QWidget()
        col=QVBoxLayout(text_page)
        self.text_search=QLineEdit()
        self.text_search.setMaxLength(256)
        self.text_search.setPlaceholderText("Filter observed key or text")
        self.category=QComboBox()
        for label,value in (("All",""),("Combat candidate","COMBAT_KEY_CANDIDATE"),("Camping candidate","CAMPING_KEY_CANDIDATE"),("Mode bark ID","MODE_BARK_ID"),("Unclassified bark","BARK_UNCLASSIFIED"),("Journal candidate","JOURNAL_KEY_CANDIDATE"),("Unclassified","UNCLASSIFIED")):
            self.category.addItem(label,value)
        col.addWidget(self.category)
        col.addWidget(self.text_search)
        self.text_list=QListWidget()
        col.addWidget(self.text_list,1)
        self.text_detail=QPlainTextEdit()
        self.text_detail.setReadOnly(True)
        col.addWidget(self.text_detail,1)
        self.tabs.addTab(text_page,"Dialogue / journal evidence")
        self.mechanic=QPlainTextEdit()
        self.mechanic.setReadOnly(True)
        self.tabs.addTab(self.mechanic,"Shared mechanic evidence")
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
        self.tabs.addTab(content_page,"Party / Town / Buildings")
        from dd_viewer.frontend.app.special_event_panel import SpecialEventPanel
        self.special_panel=SpecialEventPanel()
        self.special_ref=None
        self.tabs.addTab(self.special_panel,"Special events")
        self.tabs.setTabVisible(self.tabs.indexOf(self.special_panel),False)
        self.special_panel.inspect_requested.connect(self.inspect_special_event)
        self.related_page=QWidget()
        related_layout=QVBoxLayout(self.related_page)
        filters=QHBoxLayout()
        self.related_category=QComboBox()
        self.related_category.addItem("All types",None)
        self.related_class=QComboBox()
        for label,value in (("All declarations",None),("Exclusive declaration","EXCLUSIVE_DECLARATION"),
                ("Related declaration","RELATED_DECLARATION"),("Unresolved reference","UNRESOLVED_REFERENCE")):
            self.related_class.addItem(label,value)
        self.related_search=QLineEdit()
        self.related_search.setMaxLength(256)
        self.related_search.setPlaceholderText("Filter ID / summary")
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
        self.tabs.addTab(self.related_page,"Related content / More")
        self.registered_page=QWidget()
        registered_layout=QVBoxLayout(self.registered_page)
        self.registered_mode=QComboBox()
        self.registered_mode.addItem("List","list")
        self.registered_mode.addItem("Graph","graph")
        registered_layout.addWidget(self.registered_mode)
        self.registered_list=QListWidget()
        from dd_viewer.frontend.app.registered_relation_graph import RegisteredRelationGraph
        self.registered_graph=RegisteredRelationGraph()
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
        self.tabs.addTab(self.registered_page,"Registered relations")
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
        self.tabs.addTab(self.coverage,"Coverage / limitations")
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
        if self.loaded_language is not None and self.loaded_language!=self.language():
            self.invalidate()
        self.search.setPlaceholderText(self.shell.tr_pair("영웅 이름 / ID","Hero name / ID"))
        self.load.setText(self.shell.tr_pair("목록 조회","Load heroes"))
        self.next.setText(self.shell.tr_pair("다음","Next"))
        self.select.setText(self.shell.tr_pair("선택 조회","Open selected"))
        self.update_buttons()

    def show_route(self,route):
        self.active=route=="hero.codex"
        self.setVisible(self.active)
        if not self.active and self.task_id is not None:self.bridge.cancel(self.task_id)
        if self.active:
            self.refresh_comic()
            self.refresh_registered()
        self.update_buttons()

    def conditions(self):
        return self.search.text(),self.source.currentData(),self.language()

    def invalidate_picker(self,*_):
        self.picker_stale=True
        self.update_buttons()

    def invalidate(self,reason="Reload required"):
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
        self.note.setText("READ ONLY · candidates are not verified dialogue/story associations"+(" | "+self.message if self.message else ""))

    def submit(self,command,op):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        try:self.task_id=self.bridge.submit(command).operation_id
        except (ValueError,TypeError):
            self.message="Request rejected"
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
        self.invalidate("Loading exact hero")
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
        self.special_panel.show_exact_detail("Checking exact event destination")
        self.submit(ReadCommand(R.DETAIL,record_ref=ref,expected_index_revision=self.snapshot.index_revision,
            source_types=(ref.source,)),"special")
        if self.task_id is None:
            self.special_ref=None
            self.special_panel.show_exact_detail("Exact detail request rejected")

    def close_related(self):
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
        self.related_note.setText(f"{report.coverage} | {self.related_list.count()} shown / {len(report.entries)} evidence entries | Name: Data ID fallback")
        self.update_buttons()

    def show_related(self,item,*_):
        self.close_related()
        self.related_evidence.clear()
        if item is None or self.snapshot is None or self.stale:return
        entry=item.data(Qt.ItemDataRole.UserRole)
        lines=[f"{entry.category} | {entry.data_id}",entry.classification,entry.summary,entry.resolution,
            "Native localized name / description: UNVERIFIED_MAPPING"]
        lines.extend(f"Path: {ref.entity_type} | {ref.data_id} | {ref.source_id} | {ref.record_id} | r{ref.record_revision}" for ref in entry.path)
        for evidence in entry.evidence:
            lines.append(f"{evidence.evidence_type.value} | {evidence.verification.value} | {evidence.file_ref.path}:{evidence.span} | SHA-256 {evidence.file_ref.fingerprint.digest if evidence.file_ref.fingerprint else 'UNKNOWN'} | {evidence.raw_value!r}")
        if entry.ref is None:lines.append("Exact destination unavailable")
        self.related_evidence.setPlainText("\n".join(lines))
        self.update_buttons()

    def inspect_related(self):
        if not self.related_open.isEnabled():return
        entry=self.related_list.currentItem().data(Qt.ItemDataRole.UserRole)
        self.related_ref=entry.ref
        self.related_detail.setPlainText("Loading exact record")
        self.related_detail.show()
        self.submit(ReadCommand(R.DETAIL,record_ref=entry.ref,expected_index_revision=self.snapshot.index_revision,
            source_types=(entry.ref.source,)),"related")
        self.update_buttons()

    def close_registered(self):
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
            self.registered_evidence.setPlainText(relation_text(item.data(Qt.ItemDataRole.UserRole)))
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
            self.registered_note.setText("Registered relation lookup unavailable")
            return
        result=service.relation_lookup(self.snapshot.hero_ref)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or not isinstance(result.data,RegisteredRelationLookup) or result.data.hero_ref!=self.snapshot.hero_ref:
            self.registered_note.setText("Registered relation lookup failed")
            return
        self.registered_lookup=result.data
        self.registered_graph.present(result.data)
        self.registered_note.setText(f"Registered relation status: {result.data.status} | session only")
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
            self.message="Relation changed; reselect"
            self.update_buttons()
            return
        self.registered_ref=entry.other_endpoint
        self.registered_detail.setPlainText("Checking exact related hero")
        self.registered_detail.show()
        self.submit(ReadCommand(R.DETAIL,record_ref=self.registered_ref,expected_index_revision=self.snapshot.index_revision,
            source_types=(self.registered_ref.source,)),"registered")

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            settings=getattr(self.shell,"hero_comic_settings_panel",None)
            if (settings is not None and event.task.operation_id==settings.task_id and self.snapshot is not None and
                result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and result.revision is not None and
                result.revision.index_revision==self.snapshot.index_revision):return
            if self.page is not None or self.snapshot is not None:self.invalidate("Other task completed; reload")
            return
        op=self.operation
        self.task_id=None
        self.operation=None
        if op=="special":
            if not self.active or self.snapshot is None or self.stale or self.requested!=self.conditions():
                self.invalidate("Special event request cancelled or stale; reload")
                return
            if result.revision is not None and result.revision.index_revision!=self.snapshot.index_revision:
                self.invalidate("Special event index revision changed; reload")
                return
            valid=(result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and isinstance(result.data,ViewerDetail)
                and result.revision is not None and result.revision.index_revision==self.snapshot.index_revision
                and result.data.record.ref==self.special_ref==self.special_panel.selected_ref()
                and not result.data.record.metadata["stale"])
            if valid:
                ref=self.special_ref
                self.special_panel.show_exact_detail(f"{ref.entity_type} | {ref.data_id} | {ref.source_id} | {ref.record_id} | r{ref.record_revision}\n"+
                    "\n".join(f"{raw.file_ref.path}\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in result.data.raw_files))
                self.message="Exact event destination (read-only)"
            else:
                self.special_panel.show_exact_detail(result.errors[0].message_key if result.errors else "Exact destination unavailable")
                self.message="Event detail unavailable; selection retained"
            self.special_ref=None
            self.update_buttons()
            return
        if op=="registered" and self.active and self.snapshot is not None and not self.stale and self.requested==self.conditions():
            valid=(result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and isinstance(result.data,ViewerDetail)
                and result.revision is not None and result.revision.index_revision==self.snapshot.index_revision
                and result.data.record.ref==self.registered_ref and not result.data.record.metadata["stale"])
            if valid:
                from dd_viewer.frontend.app.registered_relation_editor import ref_label
                self.registered_detail.setPlainText(ref_label(self.registered_ref)+"\n"+
                    "\n".join(f"{raw.file_ref.path}\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in result.data.raw_files))
                self.message="Exact related hero (read-only)"
            else:
                self.registered_detail.setPlainText(result.errors[0].message_key if result.errors else "Exact destination unavailable")
                self.message="Registered relation destination unavailable; selection retained"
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
                self.related_detail.setPlainText(f"{self.related_ref.entity_type} | {self.related_ref.data_id} | {self.related_ref.source_id} | {self.related_ref.record_id}\n"+
                    "\n".join(f"{raw.file_ref.path}\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in result.data.raw_files))
                self.message="Exact committed content (read-only)"
            else:
                self.related_detail.setPlainText(result.errors[0].message_key if result.errors else "Exact destination unavailable")
                self.message="Related detail unavailable; selection retained"
                if result.revision is not None and result.revision.index_revision!=self.snapshot.index_revision:
                    self.stale=True
                    self.picker_stale=True
                    self.message+=" | reload required"
            self.update_buttons()
            return
        if (not self.active or self.requested!=self.conditions() or result.status not in (ResultStatus.OK,ResultStatus.PARTIAL)):
            self.invalidate(result.errors[0].message_key if result.errors else "Cancelled / stale")
            return
        self.loaded_language=self.language()
        if op=="list" and isinstance(result.data,Page) and all(isinstance(x,HeroCandidateItem) for x in result.data.items):
            self.page=result.data
            self.choices.blockSignals(True)
            self.choices.clear()
            self.choices.addItem("Select exact hero",None)
            for row in self.page.items:
                if row.record_ref is not None and not row.candidate.stale:
                    ref=row.record_ref
                    self.choices.addItem(f"{row.display_name or ref.data_id} | {ref.source.value} | {ref.source_id}",ref)
            self.choices.blockSignals(False)
            self.picker_stale=False
            self.message="Select hero"
        elif op=="content" and isinstance(result.data,ViewerDetail) and self.snapshot is not None and not self.stale and result.revision is not None and result.revision.index_revision==self.snapshot.index_revision and result.data.record.ref==self.content_ref and not result.data.record.metadata["stale"]:
            self.content_detail.setPlainText(f"{self.content_ref.data_id} | {self.content_ref.record_id}\n"+
                "\n".join(f"{raw.file_ref.path}\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in result.data.raw_files))
            self.message="Exact committed content (read-only)"
        elif op=="detail" and isinstance(result.data,HeroCodex) and (result.data.hero_ref,result.data.index_revision)==self.expected and result.revision is not None and result.revision.index_revision==self.expected[1]:
            self.snapshot=result.data
            self.stale=False
            self.message="Static evidence only"
            self.present()
        else:self.invalidate("Unexpected response")
        self.update_buttons()

    def refresh_comic(self):
        self.comic_note.clear()
        if self.snapshot is None or self.stale:return
        service=self.shell.settings_service
        if service is None or not hasattr(service,"comic_lookup"):
            self.comic_note.setText("App comic lookup unavailable")
            return
        from dd_viewer.shared.models.comic_library import ComicLookup
        result=service.comic_lookup(self.snapshot.hero_ref)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or not isinstance(result.data,ComicLookup) or result.data.hero_ref!=self.snapshot.hero_ref:
            self.comic_note.setText("App comic lookup unavailable")
            return
        lookup=result.data
        # No candidate is presented as an official or viewable comic.
        self.comic_note.setText(f"Background comic — {lookup.status} | staged candidates {len(lookup.candidates)} | images unavailable until provenance and format verification")

    def present(self):
        v=self.snapshot
        ref=v.hero_ref
        loc=v.detail.localization
        lines=[f"Class ID: {ref.data_id}",f"Source: {ref.source.value} | {ref.source_id}",f"Record: {ref.record_id} | r{ref.record_revision}",
            f"Index revision: {v.index_revision}",f"Class localization: {loc.status.value} | {loc.language}"]
        lines.extend(f"{e.text} | {e.file_ref.path}:{e.span}" for e in loc.entries)
        if v.registered_names:
            ko,en,name_ko,name_en=v.registered_names
            lines.extend((f"User-registered class: {ko} / {en}",f"User-registered default name: {name_ko} / {name_en} (not a game/Save name)"))
        else:lines.append("User-registered default name: UNBOUND")
        lines.extend(("Background: "+v.background_status,"Journal: "+v.journal_status,"No generated lore or default hero relationship."))
        self.overview.setPlainText("\n".join(lines))
        self.refresh_comic()
        self.refresh_registered()
        self.present_special_events()
        self.coverage.setPlainText("\n".join((f"Text: {v.text_status} | truncated {v.truncated}",
            "Dialogue categories: KEY_CANDIDATES_ONLY | Runtime trigger: UNVERIFIED_MAPPING","Party: "+v.party_status,"Town event: "+v.town_event_status,
            "Special event: "+v.special_event_status,"Related content: "+v.related_content_status,"Native comic mapping: "+v.comic_status,
            "Native relationship mapping: "+v.relationship_status,"Unavailable is not proof of absence; editing belongs to Hero Settings.")))
        self.mechanic.setPlainText("\n".join(mechanic_lines(v.mechanics)))
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic),v.mechanics is None or v.mechanics.discovery_status!="NOT_OBSERVED_IN_SUPPORTED_FIELDS")
        content=[]
        self.content_choices.blockSignals(True)
        self.content_choices.clear()
        self.content_choices.addItem("Select exact content / relation",None)
        self.content_detail.clear()
        def link(ref):
            if ref is not None and not any(self.content_choices.itemData(i)==ref for i in range(self.content_choices.count())):
                self.content_choices.addItem(f"{ref.entity_type} | {ref.data_id} | {ref.source_id} | {ref.record_id}",ref)
        for heading,rows,state in (("Party definitions",v.parties,v.party_status),("Town recruitment declarations",v.town_events,v.town_event_status)):
            if state=="NOT_OBSERVED_IN_SUPPORTED_FIELDS":continue
            content.append(f"{heading} | {state}")
            for row in rows:
                link(row.ref)
                content.append(f"{row.ref.data_id} | {row.ref.source_id} | {row.ref.record_id} | r{row.ref.record_revision} | localized name UNVERIFIED_MAPPING")
                content.append(f"{row.file_ref.path}:{row.span} | SHA-256 {row.file_ref.fingerprint.digest}")
                if row.members:content.append("Authored member order (rank mapping unverified): "+", ".join(row.members))
                for member,kind,number,span in row.recruit_claims:
                    content.append(f"{kind} | {member} | raw number {number!r} | {span}")
                content.extend(f"  {key}: {value!r}" for key,value in row.definition)
                for item in row.relations:
                    edge=item.edge
                    link(item.other_ref)
                    content.append(f"  {edge.target_data_id} | {edge.resolution.value} | {edge.evidence.span} | {item.other_ref.record_id if item.other_ref else 'UNRESOLVED'}")
        content.append("Related building reference roles (same Build observations; not eligibility)")
        for building in v.buildings:
            content.append(f"{building.role} | {building.status}")
            content.extend(f"  {ref.data_id} | {ref.source_id} | {ref.record_id} | r{ref.record_revision}" for ref in building.tree_refs)
            for ref in building.tree_refs:link(ref)
        content.append("Special events are shown in their separate read-only tab; no inferred runtime events.")
        self.content_choices.blockSignals(False)
        self.content_pane.setPlainText("\n".join(content))
        report=v.related_content
        self.related_category.blockSignals(True)
        self.related_category.clear()
        self.related_category.addItem("All types",None)
        if report is not None:
            for kind in sorted(set(report.unsupported_categories)|{entry.category for entry in report.entries}):
                self.related_category.addItem(kind,kind)
            self.coverage.appendPlainText("Related native mappings unverified: "+", ".join(report.unsupported_categories))
            self.coverage.appendPlainText("Related limits: "+", ".join(report.limitations))
        self.related_category.blockSignals(False)
        self.related_class.setCurrentIndex(0)
        self.related_search.clear()
        self.filter_related()
        self.filter_text()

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
        lines=[row.key,row.association,row.category,row.trigger_status,f"{row.value.status.value} | language {row.value.language} | fallback {row.value.fallback_step}"]
        for claim in row.claims:
            lines.append(f"Declared .{claim.field} {claim.raw} | {claim.origin_ref.record_id} | {claim.file_ref.path}:{claim.line} | SHA-256 {claim.file_ref.fingerprint.digest}")
        for entry in row.value.entries:
            lines.extend((f"{entry.file_ref.path}:{entry.span} | occurrence {entry.occurrence} | SHA-256 {entry.fingerprint.digest}",entry.text))
        self.text_detail.setPlainText("\n".join(lines))
