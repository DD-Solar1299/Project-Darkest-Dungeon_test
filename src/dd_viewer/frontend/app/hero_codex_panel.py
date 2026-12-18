"""P02 static read-only Codex; no filesystem, parser, generated lore or edit actions."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QLineEdit,QPlainTextEdit,QTabWidget,QListWidget,QListWidgetItem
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
        self.tabs.addTab(self.overview,"Hero / Background")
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
        self.coverage.clear()
        self.content_pane.clear()
        self.content_detail.clear()
        self.content_choices.clear()
        self.content_ref=None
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
        self.content_choices.setEnabled(self.text_search.isEnabled())
        self.content_open.setEnabled(self.text_search.isEnabled() and self.content_choices.currentData() is not None)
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

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.page is not None or self.snapshot is not None:self.invalidate("Other task completed; reload")
            return
        op=self.operation
        self.task_id=None
        self.operation=None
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
        self.coverage.setPlainText("\n".join((f"Text: {v.text_status} | truncated {v.truncated}",
            "Dialogue categories: KEY_CANDIDATES_ONLY | Runtime trigger: UNVERIFIED_MAPPING","Party: "+v.party_status,"Town event: "+v.town_event_status,
            "Special event: "+v.special_event_status,"Related content: "+v.related_content_status,"Comic: "+v.comic_status,
            "Registered relationships: "+v.relationship_status,"Unavailable is not proof of absence; editing belongs to Hero Settings.")))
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
        content.append("Special events: "+v.special_event_status+" — no inferred nightmare or other runtime event")
        self.content_choices.blockSignals(False)
        self.content_pane.setPlainText("\n".join(content))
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
