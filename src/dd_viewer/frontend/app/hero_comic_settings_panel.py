"""P02 limited Hero Settings comic management. A11 session candidates only.

No native import, external path, rendering, persistent storage, or full editor.
"""
from dd_viewer.frontend.ui_language import relabel_choice
from dd_viewer.frontend.components.wrap_row import WrapRow
from dd_viewer.frontend.components.state import DataState,present_status_badge,TaskProgress
from dd_viewer.frontend.components.primitives import add_exact_picker_rows
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QLabel,QLineEdit,QComboBox,
    QPushButton,QPlainTextEdit,QListWidget,QMessageBox,QTabWidget)
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.comic_library import ComicLookup

def confirm(widget,message):
    return QMessageBox.question(widget,widget.shell.ui("label.session_comic"),widget.shell.ui(message))==QMessageBox.StandardButton.Yes

def claim_label(origin,ui=None):
    from dd_viewer.frontend.ui_language import ui_text
    ui=ui or (lambda key:ui_text("en",key))
    return ui({"PUBLISHER_OFFICIAL":"status.publisher_origin_claim_unverified",
        "HERO_MOD_INCLUDED":"status.hero_mod_included_claim_unverified"}.get(origin.value,"status.unsupported_claim"))

class HeroComicSettingsPanel(QWidget):
    def __init__(self,shell,bridge,service):
        super().__init__()
        self.shell,self.bridge,self.service=shell,bridge,service
        self.active=False
        self.task_id=None
        self.operation=None
        self.page=None
        self.page_current=False
        self.hero_ref=None
        self.index_revision=None
        self.lookup=None
        self._status_spec=None
        self.expected=None
        self.requested=None
        layout=QVBoxLayout(self)
        self.heading=QLabel()
        self.heading.setWordWrap(True)
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.heading)
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.source=QComboBox()
        self.source.addItem(self.shell.ui("field.all_sources"),None)
        for kind in SOURCE_TYPES:self.source.addItem(kind.value,kind.value)
        self.load=QPushButton("Load heroes")
        self.next=QPushButton("Next")
        self.heroes=QComboBox()
        self.select=QPushButton("Open exact hero")
        add_exact_picker_rows(layout,self.search,self.source,self.load,self.next,self.heroes,self.select)
        self.sections=QTabWidget()
        comic_page=QWidget()
        comic_layout=QVBoxLayout(comic_page)
        self.status=QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        comic_layout.addWidget(self.status)
        self.task_progress=TaskProgress()
        comic_layout.addWidget(self.task_progress)
        self.records=QComboBox()
        comic_layout.addWidget(self.records)
        self.pages=QListWidget()
        comic_layout.addWidget(self.pages,1)
        row=WrapRow()
        self.add=QPushButton("Import / register")
        self.replace=QPushButton("Replace")
        self.up=QPushButton("Move page up")
        self.down=QPushButton("Move page down")
        self.delete=QPushButton("Delete staged copy")
        for w in (self.add,self.replace,self.up,self.down,self.delete):row.addWidget(w)
        comic_layout.addLayout(row)
        self.details=QPlainTextEdit()
        self.details.setReadOnly(True)
        comic_layout.addWidget(self.details,1)
        self.sections.addTab(comic_page,self.shell.ui("tab.background_comic"))
        from dd_viewer.frontend.app.registered_relation_editor import RegisteredRelationEditor
        self.relation_editor=RegisteredRelationEditor(self,service)
        self.sections.addTab(self.relation_editor,self.shell.ui("tab.registered_relations"))
        layout.addWidget(self.sections,1)
        self.load.clicked.connect(lambda:self.load_choices(None))
        self.next.clicked.connect(lambda:self.load_choices(self.page.next_cursor if self.page else None))
        self.select.clicked.connect(self.select_hero)
        self.search.returnPressed.connect(lambda:self.load_choices(None))
        self.search.textChanged.connect(self.invalidate_picker)
        self.source.currentIndexChanged.connect(self.invalidate_picker)
        self.heroes.currentIndexChanged.connect(self.update_buttons)
        self.records.currentIndexChanged.connect(self.show_record)
        self.pages.currentRowChanged.connect(self.update_buttons)
        self.up.clicked.connect(lambda:self.move_page(-1))
        self.down.clicked.connect(lambda:self.move_page(1))
        self.delete.clicked.connect(self.delete_record)
        self.bridge.event.connect(self.update_buttons)
        self.bridge.completed.connect(self.completed)
        self.translate()
        self.clear_context()
        self.hide()

    def language(self):
        return self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language

    def conditions(self):
        return self.search.text(),self.source.currentData(),self.language()

    def set_status(self,key,**values):
        self._status_spec=(key,values)
        message=self.shell.ui(key).format(**values) if values else self.shell.ui(key)
        present_status_badge(self.status,message,state=DataState.LOADING if self.task_id is not None else None)

    def translate(self):
        self.relation_editor.translate()
        for widget,key in ((self.load,"action.load_heroes"),(self.next,"action.next"),(self.select,"action.open_exact_hero")):
            widget.setText(self.shell.ui(key))
        if self._status_spec is not None:
            key,values=self._status_spec
            self.set_status(key,**values)
        for widget,key in ((self.add,"action.import_register"),(self.replace,"action.replace"),(self.up,"action.move_page_up"),(self.down,"action.move_page_down"),(self.delete,"action.delete_staged_copy")):
            widget.setText(self.shell.ui(key))
        relabel_choice(self.source,None,self.shell.ui("field.all_sources"))
        relabel_choice(self.heroes,None,self.shell.ui("field.select_exact_hero"))
        relabel_choice(self.records,None,self.shell.ui("field.select_staged_candidate"))
        self.sections.setTabText(0,self.shell.ui("tab.background_comic"))
        self.sections.setTabText(1,self.shell.ui("tab.registered_relations"))
        self.heading.setText(self.shell.ui("label.hero_settings_background_comic_and_registered_relations_session_only_p"))
        self.search.setPlaceholderText(self.shell.ui("hint.hero_name_or_id"))
        if self.page is not None and self.requested!=self.conditions():self.page_current=False
        prior=self.records.blockSignals(True)
        try:
            for i in range(1,self.records.count()):
                candidate=self.records.itemData(i)
                self.records.setItemText(i,self.shell.ui("status.value_value_value_pages").format(value_1=claim_label(candidate.origin,self.shell.ui),candidate_status=candidate.status,candidate_page_count=candidate.page_count))
        finally:self.records.blockSignals(prior)
        if self.records.currentData() is not None:
            row=self.pages.currentRow()
            self.show_record()
            if row>=0 and row<self.pages.count():self.pages.setCurrentRow(row)
        self.update_buttons()

    def show_route(self,route):
        self.active=route=="hero.settings"
        self.setVisible(self.active)
        if not self.active and self.task_id is not None:self.bridge.cancel(self.task_id)
        if self.active and self.hero_ref is not None:
            self.refresh()
            self.relation_editor.refresh()
        self.update_buttons()

    def invalidate_picker(self,*_):
        self.page_current=False
        self.update_buttons()

    def clear_context(self,reason="status.select_a_current_exact_hero"):
        self.hero_ref=None
        self.index_revision=None
        self.lookup=None
        self.records.clear()
        self.pages.clear()
        self.details.clear()
        self.set_status(reason)
        self.relation_editor.clear()
        self.update_buttons()

    def accept_context(self,ref,revision):
        # Called only by shell from current Codex or validated exact DETAIL.
        self.hero_ref=ref
        self.index_revision=revision
        self.refresh()
        self.relation_editor.refresh()

    def submit(self,command,operation):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        try:self.task_id=self.bridge.submit(command).operation_id
        except (ValueError,TypeError):
            self.set_status("status.request_rejected")
            self.update_buttons()
            return
        self.operation=operation
        self.requested=self.conditions()
        self.update_buttons()

    def load_choices(self,cursor):
        if not self.load.isEnabled():return
        types=SOURCE_TYPES if self.source.currentData() is None else tuple(s for s in SOURCE_TYPES if s.value==self.source.currentData())
        self.page_current=False
        self.clear_context()
        self.submit(ReadCommand(R.VIEW_LIST,query=Query("hero_list",self.language(),text=self.search.text(),page_request=PageRequest(24,cursor)),source_types=types),"list")

    def select_hero(self):
        if not self.select.isEnabled():return
        ref=self.heroes.currentData()
        revision=self.page.index_revision
        self.clear_context()
        self.expected=(ref,revision)
        self.submit(ReadCommand(R.DETAIL,record_ref=ref,expected_index_revision=revision,source_types=(ref.source,)),"detail")

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.hero_ref is not None or self.page is not None:
                self.page_current=False
                self.clear_context("action.other_task_completed_reload_exact_hero")
            return
        operation=self.operation
        self.task_id=None
        self.operation=None
        if operation in ("relation_targets","relation_check") and self.active and self.requested==self.conditions() and self.hero_ref is not None:
            observed=result.revision.index_revision if result.revision is not None else None
            if observed is not None and observed!=self.index_revision:
                self.page_current=False
                self.clear_context("action.index_revision_changed_reload_exact_hero")
            else:self.relation_editor.completed(operation,result)
            self.update_buttons()
            return
        if not self.active or self.requested!=self.conditions() or result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
            self.clear_context(result.errors[0].message_key if result.errors else "status.cancelled_unavailable")
            return
        if operation=="list" and isinstance(result.data,Page) and all(isinstance(r,HeroCandidateItem) for r in result.data.items):
            self.page=result.data
            self.heroes.clear()
            self.heroes.addItem(self.shell.ui("field.select_exact_hero"),None)
            for row in self.page.items:
                if row.record_ref is not None and not row.candidate.stale:
                    ref=row.record_ref
                    self.heroes.addItem(f"{row.display_name or ref.data_id} | {ref.source.value} | {ref.source_id}",ref)
            self.page_current=True
            self.set_status("status.select_exact_hero")
        elif operation=="detail" and isinstance(result.data,ViewerDetail) and result.revision is not None and (
            result.data.record.ref,result.revision.index_revision)==self.expected and not result.data.record.metadata["stale"]:
            self.accept_context(*self.expected)
        else:self.clear_context("label.unexpected_response")
        self.update_buttons()

    def refresh(self,preferred=None,row=-1):
        if self.hero_ref is None or self.service is None:return
        result=self.service.comic_lookup(self.hero_ref)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or not isinstance(result.data,ComicLookup) or result.data.hero_ref!=self.hero_ref:
            self.lookup=None
            self.records.clear()
            self.pages.clear()
            self.details.clear()
            self.set_status("status.comic_lookup_unavailable")
            self.update_buttons()
            return
        previous=preferred or (self.records.currentData().comic_id if self.records.currentData() is not None else None)
        self.lookup=result.data
        self.records.blockSignals(True)
        self.records.clear()
        self.records.addItem(self.shell.ui("field.select_staged_candidate"),None)
        selected=0
        for candidate in self.lookup.candidates:
            self.records.addItem(self.shell.ui("status.value_value_value_pages").format(value_1=claim_label(candidate.origin,self.shell.ui),candidate_status=candidate.status,candidate_page_count=candidate.page_count),candidate)
            if candidate.comic_id==previous:selected=self.records.count()-1
        self.records.setCurrentIndex(selected)
        self.records.blockSignals(False)
        self.set_status("status.value_value_rvalue_value_session_only",hero_ref_data_id=self.hero_ref.data_id,hero_ref_source_id=self.hero_ref.source_id,hero_ref_record_revision=self.hero_ref.record_revision,lookup_status=self.lookup.status)
        self.show_record()
        if row>=0 and row<self.pages.count():self.pages.setCurrentRow(row)

    def show_record(self,*_):
        self.pages.clear()
        self.details.clear()
        record=self.records.currentData()
        if record is not None:
            for i,digest in enumerate(record.page_digests):
                self.pages.addItem(self.shell.ui("field.page_value_sha_256_value").format(page_number=i+1,digest=digest))
            self.details.setPlainText(f"{claim_label(record.origin,self.shell.ui)}\n{record.status}\n"+self.shell.ui("label.record_value_rvalue").format(ref_record_id=record.comic_id,ref_record_revision=record.revision)+"\n"
                +(self.shell.ui("label.publisher_citation_not_verification")+record.publisher_url+"\n" if record.publisher_url else "")
                +self.shell.ui("label.no_image_preview_until_provenance_and_decoder_gates_pass_no_persistent"))
        self.update_buttons()

    def update_buttons(self,*_):
        self.task_progress.present_owned(self.bridge.active,self.task_id)
        present_status_badge(self.status,self.status.text(),state=DataState.LOADING if self.task_id is not None else None)
        ready=self.active and self.task_id is None and self.bridge.accepting
        for w in (self.search,self.source,self.heroes,self.load):w.setEnabled(ready)
        self.next.setEnabled(ready and self.page_current and self.page is not None and self.page.next_cursor is not None)
        self.select.setEnabled(ready and self.page_current and self.heroes.currentData() is not None)
        valid=ready and self.lookup is not None and self.hero_ref is not None
        self.records.setEnabled(valid)
        self.pages.setEnabled(valid)
        record=self.records.currentData()
        mutable=valid and record is not None and record.status=="PROVENANCE_AND_FORMAT_UNVERIFIED"
        i=self.pages.currentRow()
        self.up.setEnabled(mutable and i>0)
        self.down.setEnabled(mutable and 0<=i<self.pages.count()-1)
        self.delete.setEnabled(mutable)
        if hasattr(self,'relation_editor'):self.relation_editor.update_buttons()
        for w in (self.add,self.replace):
            w.setEnabled(False)
            w.setToolTip(self.shell.ui("hint.trusted_ingestion_and_native_format_verification_are_not_implemented"))

    def move_page(self,delta):
        if not (self.up.isEnabled() if delta<0 else self.down.isEnabled()):return
        record=self.records.currentData()
        i=self.pages.currentRow()
        order=list(range(record.page_count))
        order[i],order[i+delta]=order[i+delta],order[i]
        if not confirm(self,"action.reorder_the_staged_session_copy"):return
        result=self.service.reorder_comic(self.hero_ref,record.comic_id,tuple(order),expected_revision=self.lookup.library_revision,
            expected_comic_revision=record.revision,confirmed=True)
        self.refresh(record.comic_id,i+delta)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):self.set_status(result.errors[0].message_key if result.errors else "error.reorder_failed")

    def delete_record(self):
        if not self.delete.isEnabled():return
        record=self.records.currentData()
        if not confirm(self,"label.delete_the_staged_app_session_copy_original_files_are_not_changed"):return
        result=self.service.delete_comic(self.hero_ref,record.comic_id,expected_revision=self.lookup.library_revision,
            expected_comic_revision=record.revision,confirmed=True)
        self.refresh()
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):self.set_status(result.errors[0].message_key if result.errors else "error.delete_failed")
