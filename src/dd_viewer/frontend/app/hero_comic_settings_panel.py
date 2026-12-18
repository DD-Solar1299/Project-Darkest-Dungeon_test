"""P02 limited Hero Settings comic management. A11 session candidates only.

No native import, external path, rendering, persistent storage, or full editor.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,
    QPushButton,QPlainTextEdit,QListWidget,QMessageBox,QTabWidget)
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.comic_library import ComicLookup

def confirm(widget,message):
    return QMessageBox.question(widget,"Session comic",message)==QMessageBox.StandardButton.Yes

def claim_label(origin):
    return {"PUBLISHER_OFFICIAL":"Publisher-origin claim (unverified)",
        "HERO_MOD_INCLUDED":"Hero-mod included claim (unverified)"}.get(origin.value,"Unsupported claim")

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
        self.expected=None
        self.requested=None
        layout=QVBoxLayout(self)
        self.heading=QLabel()
        self.heading.setWordWrap(True)
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.heading)
        picker=QHBoxLayout()
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.source=QComboBox()
        self.source.addItem("All sources",None)
        for kind in SOURCE_TYPES:self.source.addItem(kind.value,kind.value)
        self.load=QPushButton("Load heroes")
        self.next=QPushButton("Next")
        self.heroes=QComboBox()
        self.select=QPushButton("Open exact hero")
        for w in (self.search,self.source,self.load,self.next,self.heroes,self.select):picker.addWidget(w)
        layout.addLayout(picker)
        self.sections=QTabWidget()
        comic_page=QWidget()
        comic_layout=QVBoxLayout(comic_page)
        self.status=QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        comic_layout.addWidget(self.status)
        self.records=QComboBox()
        comic_layout.addWidget(self.records)
        self.pages=QListWidget()
        comic_layout.addWidget(self.pages,1)
        row=QHBoxLayout()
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
        self.sections.addTab(comic_page,"Background comic")
        from dd_viewer.frontend.app.registered_relation_editor import RegisteredRelationEditor
        self.relation_editor=RegisteredRelationEditor(self,service)
        self.sections.addTab(self.relation_editor,"Registered relations")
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

    def translate(self):
        self.heading.setText(self.shell.tr_pair(
            "영웅 설정 — 배경 만화 및 사용자 등록 관계 (세션 한정). 공식 배포 또는 해당 영웅 모드 포함만 허용. 독립 만화 모드와 팬 만화 제외. 파일 가져오기·표시·영구 저장은 검증 전 차단.",
            "Hero Settings — background comic and registered relations (session only). Publisher or selected hero mod only. Standalone/fan comics excluded. Import, display and persistence gated."))
        self.search.setPlaceholderText(self.shell.tr_pair("영웅 이름 / ID","Hero name / ID"))
        if self.page is not None and self.requested!=self.conditions():self.page_current=False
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

    def clear_context(self,reason="Select a current exact hero"):
        self.hero_ref=None
        self.index_revision=None
        self.lookup=None
        self.records.clear()
        self.pages.clear()
        self.details.clear()
        self.status.setText(reason)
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
            self.status.setText("Request rejected")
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
                self.clear_context("Other task completed — reload exact hero")
            return
        operation=self.operation
        self.task_id=None
        self.operation=None
        if operation in ("relation_targets","relation_check") and self.active and self.requested==self.conditions() and self.hero_ref is not None:
            observed=result.revision.index_revision if result.revision is not None else None
            if observed is not None and observed!=self.index_revision:
                self.page_current=False
                self.clear_context("Index revision changed — reload exact hero")
            else:self.relation_editor.completed(operation,result)
            self.update_buttons()
            return
        if not self.active or self.requested!=self.conditions() or result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
            self.clear_context(result.errors[0].message_key if result.errors else "Cancelled / unavailable")
            return
        if operation=="list" and isinstance(result.data,Page) and all(isinstance(r,HeroCandidateItem) for r in result.data.items):
            self.page=result.data
            self.heroes.clear()
            self.heroes.addItem("Select exact hero",None)
            for row in self.page.items:
                if row.record_ref is not None and not row.candidate.stale:
                    ref=row.record_ref
                    self.heroes.addItem(f"{row.display_name or ref.data_id} | {ref.source.value} | {ref.source_id}",ref)
            self.page_current=True
            self.status.setText("Select exact hero")
        elif operation=="detail" and isinstance(result.data,ViewerDetail) and result.revision is not None and (
            result.data.record.ref,result.revision.index_revision)==self.expected and not result.data.record.metadata["stale"]:
            self.accept_context(*self.expected)
        else:self.clear_context("Unexpected response")
        self.update_buttons()

    def refresh(self,preferred=None,row=-1):
        if self.hero_ref is None or self.service is None:return
        result=self.service.comic_lookup(self.hero_ref)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or not isinstance(result.data,ComicLookup) or result.data.hero_ref!=self.hero_ref:
            self.lookup=None
            self.records.clear()
            self.pages.clear()
            self.details.clear()
            self.status.setText("Comic lookup unavailable")
            self.update_buttons()
            return
        previous=preferred or (self.records.currentData().comic_id if self.records.currentData() is not None else None)
        self.lookup=result.data
        self.records.blockSignals(True)
        self.records.clear()
        self.records.addItem("Select staged candidate",None)
        selected=0
        for candidate in self.lookup.candidates:
            self.records.addItem(f"{claim_label(candidate.origin)} | {candidate.status} | {candidate.page_count} pages",candidate)
            if candidate.comic_id==previous:selected=self.records.count()-1
        self.records.setCurrentIndex(selected)
        self.records.blockSignals(False)
        self.status.setText(f"{self.hero_ref.data_id} | {self.hero_ref.source_id} | r{self.hero_ref.record_revision} | {self.lookup.status} | session only")
        self.show_record()
        if row>=0 and row<self.pages.count():self.pages.setCurrentRow(row)

    def show_record(self,*_):
        self.pages.clear()
        self.details.clear()
        record=self.records.currentData()
        if record is not None:
            for i,digest in enumerate(record.page_digests):
                self.pages.addItem(f"Page {i+1} | SHA-256 {digest}")
            self.details.setPlainText(f"{claim_label(record.origin)}\n{record.status}\nRecord: {record.comic_id} | r{record.revision}\n"
                +("Publisher citation (not verification): "+record.publisher_url+"\n" if record.publisher_url else "")
                +"No image preview until provenance and decoder gates pass. No persistent copy.")
        self.update_buttons()

    def update_buttons(self,*_):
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
            w.setToolTip("Trusted ingestion and native format verification are not implemented")

    def move_page(self,delta):
        if not (self.up.isEnabled() if delta<0 else self.down.isEnabled()):return
        record=self.records.currentData()
        i=self.pages.currentRow()
        order=list(range(record.page_count))
        order[i],order[i+delta]=order[i+delta],order[i]
        if not confirm(self,"Reorder the staged session copy?"):return
        result=self.service.reorder_comic(self.hero_ref,record.comic_id,tuple(order),expected_revision=self.lookup.library_revision,
            expected_comic_revision=record.revision,confirmed=True)
        self.refresh(record.comic_id,i+delta)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):self.status.setText(result.errors[0].message_key if result.errors else "Reorder failed")

    def delete_record(self):
        if not self.delete.isEnabled():return
        record=self.records.currentData()
        if not confirm(self,"Delete the staged app session copy? Original files are not changed."):return
        result=self.service.delete_comic(self.hero_ref,record.comic_id,expected_revision=self.lookup.library_revision,
            expected_comic_revision=record.revision,confirmed=True)
        self.refresh()
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):self.status.setText(result.errors[0].message_key if result.errors else "Delete failed")
