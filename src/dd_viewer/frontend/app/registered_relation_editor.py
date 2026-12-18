"""P02 user relation editor. Existing A11 and exact read-worker requests only."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPlainTextEdit,QComboBox,QPushButton,QMessageBox
from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationDraft,RegisteredRelationKind,RegisteredRelationLookup
from dd_viewer.shared.models.build_library import hero_key
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus

def confirm(widget,message):
    return QMessageBox.question(widget,"Registered relation",message)==QMessageBox.StandardButton.Yes

def ref_label(ref):
    return f"{ref.data_id} | {ref.source.value} | {ref.source_id} | {ref.record_id} | r{ref.record_revision}"

def relation_text(item):
    r=item.record
    d=r.draft
    return (f"{d.name} | {d.kind.value} | {r.authority}\nRelation: {r.relation_id} | r{r.revision}\n"
        f"First: {ref_label(d.first)}\nSecond: {ref_label(d.second)}\n"
        f"{item.selected_revision_status} | {item.destination_status}\nDescription: {d.description}\nEvidence: {d.evidence}")

class RegisteredRelationEditor(QWidget):
    def __init__(self,panel,service):
        super().__init__()
        self.panel,self.service=panel,service
        self.lookup=self.target_ref=self.target_page=self.target_expected=self.requested=self.editing=None
        layout=QVBoxLayout(self)
        self.status=QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.records=QComboBox()
        layout.addWidget(self.records)
        row=QHBoxLayout()
        self.target_search=QLineEdit()
        self.target_search.setMaxLength(256)
        self.target_search.setPlaceholderText("Other hero name / ID")
        self.target_source=QComboBox()
        self.target_source.addItem("All sources",None)
        for source in SOURCE_TYPES:self.target_source.addItem(source.value,source.value)
        self.target_load=QPushButton("Find other hero")
        self.target_next=QPushButton("Next")
        for w in (self.target_search,self.target_source,self.target_load,self.target_next):row.addWidget(w)
        layout.addLayout(row)
        row=QHBoxLayout()
        self.targets=QComboBox()
        self.target_check=QPushButton("Validate exact hero")
        row.addWidget(self.targets,1)
        row.addWidget(self.target_check)
        layout.addLayout(row)
        self.target_note=QLabel()
        self.target_note.setTextFormat(Qt.TextFormat.PlainText)
        self.target_note.setWordWrap(True)
        layout.addWidget(self.target_note)
        self.kind=QComboBox()
        self.kind.addItem("Select classification",None)
        for kind in RegisteredRelationKind:self.kind.addItem(kind.value+" (user claim)",kind.value)
        self.name=QLineEdit()
        self.name.setMaxLength(120)
        self.name.setPlaceholderText("Relation name")
        self.description=QPlainTextEdit()
        self.description.setPlaceholderText("Description (max 2048)")
        self.evidence=QPlainTextEdit()
        self.evidence.setPlaceholderText("Evidence / source explanation (max 2048)")
        for w in (self.kind,self.name,self.description,self.evidence):layout.addWidget(w)
        row=QHBoxLayout()
        self.new=QPushButton("New")
        self.save=QPushButton("Save relation")
        self.delete=QPushButton("Delete selected")
        for w in (self.new,self.save,self.delete):row.addWidget(w)
        layout.addLayout(row)
        self.records.currentIndexChanged.connect(self.select_record)
        self.target_search.textChanged.connect(self.invalidate_targets)
        self.target_source.currentIndexChanged.connect(self.invalidate_targets)
        self.targets.currentIndexChanged.connect(self.invalidate_target)
        self.target_load.clicked.connect(lambda:self.find_targets(None))
        self.target_next.clicked.connect(lambda:self.find_targets(self.target_page.next_cursor if self.target_page else None))
        self.target_check.clicked.connect(self.check_target)
        self.new.clicked.connect(self.new_record)
        self.save.clicked.connect(self.save_record)
        self.delete.clicked.connect(self.delete_record)
        self.update_buttons()

    def clear(self):
        self.lookup=None
        self.records.blockSignals(True)
        self.records.clear()
        self.records.blockSignals(False)
        self.new_record()
        self.status.setText("Select a current exact hero")

    def refresh(self,preferred=None):
        ref=self.panel.hero_ref
        if ref is None:
            self.clear()
            return
        result=self.service.relation_lookup(ref)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or not isinstance(result.data,RegisteredRelationLookup) or result.data.hero_ref!=ref:
            self.clear()
            self.status.setText("Relation lookup failed")
            return
        self.lookup=result.data
        self.records.blockSignals(True)
        self.records.clear()
        self.records.addItem("New relation",None)
        selected=0
        for item in self.lookup.items:
            r=item.record
            self.records.addItem(f"{r.draft.name} | {r.draft.kind.value} | {ref_label(item.other_endpoint)} | {item.selected_revision_status}",item)
            if r.relation_id==preferred:selected=self.records.count()-1
        self.records.setCurrentIndex(selected)
        self.records.blockSignals(False)
        self.select_record()
        self.status.setText(f"{ref_label(ref)} | {self.lookup.status} | Session only; user claims are not verified canon")

    def new_record(self,*_):
        self.records.blockSignals(True)
        if self.records.count():self.records.setCurrentIndex(0)
        self.records.blockSignals(False)
        self.editing=None
        self.invalidate_targets()
        self.kind.setCurrentIndex(0)
        self.name.clear()
        self.description.clear()
        self.evidence.clear()
        self.update_buttons()

    def select_record(self,*_):
        item=self.records.currentData()
        if item is None:
            self.new_record()
            return
        self.editing=item
        self.invalidate_targets()
        d=item.record.draft
        self.kind.setCurrentIndex(self.kind.findData(d.kind.value))
        self.name.setText(d.name)
        self.description.setPlainText(d.description)
        self.evidence.setPlainText(d.evidence)
        self.target_note.setText("Stored endpoint: "+ref_label(item.other_endpoint)+" | Recheck before saving")
        self.update_buttons()

    def invalidate_target(self,*_):
        self.target_ref=None
        self.target_note.clear()
        self.update_buttons()

    def invalidate_targets(self,*_):
        self.target_page=self.requested=None
        self.targets.clear()
        self.invalidate_target()

    def conditions(self):
        return self.target_search.text(),self.target_source.currentData(),self.panel.language()

    def find_targets(self,cursor):
        if not self.target_load.isEnabled():return
        self.target_ref=None
        self.requested=self.conditions()
        source=self.target_source.currentData()
        self.panel.submit(ReadCommand(R.VIEW_LIST,query=Query("hero_list",self.panel.language(),text=self.target_search.text(),
            page_request=PageRequest(24,cursor)),source_types=SOURCE_TYPES if source is None else tuple(s for s in SOURCE_TYPES if s.value==source)),"relation_targets")

    def check_target(self):
        if not self.target_check.isEnabled():return
        ref=self.targets.currentData()
        self.target_expected=(ref,self.panel.index_revision)
        self.panel.submit(ReadCommand(R.DETAIL,record_ref=ref,expected_index_revision=self.panel.index_revision,
            source_types=(ref.source,)),"relation_check")

    def completed(self,operation,result):
        valid=result.status in (ResultStatus.OK,ResultStatus.PARTIAL)
        if operation=="relation_targets":
            self.targets.clear()
            self.target_page=None
            if valid and self.requested==self.conditions() and isinstance(result.data,Page) and result.data.index_revision==self.panel.index_revision and all(isinstance(x,HeroCandidateItem) for x in result.data.items):
                self.target_page=result.data
                self.targets.addItem("Select exact other hero",None)
                for row in result.data.items:
                    ref=row.record_ref
                    if ref is not None and not row.candidate.stale and hero_key(ref)!=hero_key(self.panel.hero_ref):
                        if self.editing is None or ref==self.editing.other_endpoint:self.targets.addItem(ref_label(ref),ref)
                self.target_note.setText("Select and validate an exact other hero")
            else:self.target_note.setText("Other hero search failed or revision changed")
        elif operation=="relation_check":
            self.target_ref=None
            if valid and isinstance(result.data,ViewerDetail) and result.revision is not None and (
                result.data.record.ref,result.revision.index_revision)==self.target_expected and not result.data.record.metadata["stale"]:
                self.target_ref=result.data.record.ref
                self.target_note.setText("Exact current endpoint: "+ref_label(self.target_ref))
            else:self.target_note.setText("Other endpoint unavailable; no fallback")
        self.update_buttons()

    def update_buttons(self,*_):
        ready=self.panel.active and self.panel.task_id is None and self.panel.bridge.accepting and self.panel.hero_ref is not None and self.lookup is not None
        current=self.editing is None or self.editing.selected_revision_status=="EXACT_SELECTED_REVISION"
        for w in (self.records,self.new,self.target_search,self.target_source,self.target_load,self.targets,self.kind,self.name,self.description,self.evidence):
            w.setEnabled(ready and (current or w in (self.records,self.new)))
        self.target_next.setEnabled(ready and current and self.target_page is not None and self.target_page.next_cursor is not None)
        self.target_check.setEnabled(ready and current and self.targets.currentData() is not None)
        self.save.setEnabled(ready and current and self.target_ref is not None and (self.editing is None or self.target_ref==self.editing.other_endpoint))
        self.delete.setEnabled(ready and self.editing is not None and current)

    def save_record(self):
        if not self.save.isEnabled():return
        try:
            first,second=(self.panel.hero_ref,self.target_ref) if self.editing is None else self.editing.record.draft.endpoints
            draft=RegisteredRelationDraft(first,second,RegisteredRelationKind(self.kind.currentData()),self.name.text().strip(),self.description.toPlainText().strip(),self.evidence.toPlainText().strip())
        except (ValueError,TypeError):
            self.status.setText("Valid classification, name, description and evidence required")
            return
        if not confirm(self,"Save this user-registered relation in the current app session?"):return
        old=self.editing.record if self.editing else None
        result=self.service.save_relation(self.panel.hero_ref,draft,expected_revision=self.lookup.library_revision,confirmed=True,
            relation_id=old.relation_id if old else None,expected_relation_revision=old.revision if old else None)
        if result.status in (ResultStatus.OK,ResultStatus.PARTIAL):
            chosen=next((item.record.relation_id for item in result.data.items if item.record.draft==draft),None)
            self.refresh(chosen)
        else:self.status.setText(result.errors[0].message_key if result.errors else "Save failed; reload required")

    def delete_record(self):
        if not self.delete.isEnabled() or not confirm(self,"Delete this user-registered relation? Original game data is unchanged."):return
        old=self.editing.record
        result=self.service.delete_relation(self.panel.hero_ref,old.relation_id,expected_revision=self.lookup.library_revision,
            expected_relation_revision=old.revision,confirmed=True)
        if result.status in (ResultStatus.OK,ResultStatus.PARTIAL):self.refresh()
        else:self.status.setText(result.errors[0].message_key if result.errors else "Delete failed; reload required")
