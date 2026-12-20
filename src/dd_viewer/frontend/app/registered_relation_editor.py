"""P02 user relation editor. Existing A11 and exact read-worker requests only."""
from PySide6.QtCore import Qt
from dd_viewer.frontend.ui_language import ui_text
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPlainTextEdit,QComboBox,QPushButton,QMessageBox
from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationDraft,RegisteredRelationKind,RegisteredRelationLookup
from dd_viewer.shared.models.build_library import hero_key
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus

def confirm(widget,message):
    return QMessageBox.question(widget,widget.panel.shell.ui("label.registered_relation"),widget.panel.shell.ui(message))==QMessageBox.StandardButton.Yes

def ref_label(ref):
    return f"{ref.data_id} | {ref.source.value} | {ref.source_id} | {ref.record_id} | r{ref.record_revision}"

def relation_text(item,ui=None):
    ui=ui or (lambda key:ui_text("en",key))
    r=item.record
    d=r.draft
    return (ui("field.value_value_value_relation_value_rvalue").format(d_name=d.name,kind_value=d.kind.value,r_authority=r.authority,r_relation_id=r.relation_id,r_revision=r.revision)
        +ui("label.first_value_second_value").format(value_1=ref_label(d.first),value_2=ref_label(d.second))
        +ui("label.value_value_description_value_evidence_value").format(item_selected_revision_status=item.selected_revision_status,item_destination_status=item.destination_status,d_description=d.description,d_evidence=d.evidence))

class RegisteredRelationEditor(QWidget):
    def __init__(self,panel,service):
        super().__init__()
        self.panel,self.service=panel,service
        self.lookup=self.target_ref=self.target_page=self.target_expected=self.requested=self.editing=None
        self._lookup_status_text=None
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
        self.input_note=QLabel()
        self.input_note.setTextFormat(Qt.TextFormat.PlainText)
        self.input_note.setWordWrap(True)
        layout.addWidget(self.input_note)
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
        for field in (self.name,self.description,self.evidence):field.textChanged.connect(self.update_buttons)
        self.kind.currentIndexChanged.connect(self.update_buttons)
        self.new.clicked.connect(self.new_record)
        self.save.clicked.connect(self.save_record)
        self.delete.clicked.connect(self.delete_record)
        self.update_buttons()
        self.translate()

    def translate(self):
        ui=self.panel.shell.ui
        self.target_search.setPlaceholderText(ui("hint.other_hero_name_or_id"))
        self.name.setPlaceholderText(ui("hint.relation_name"))
        self.description.setPlaceholderText(ui("hint.description_max_2048"))
        self.evidence.setPlaceholderText(ui("hint.evidence_source_explanation_max_2048"))
        for field in (self.name,self.description,self.evidence):field.setAccessibleName(field.placeholderText())
        self.update_buttons()
        for widget,key in ((self.target_load,"action.find_other_hero"),(self.target_next,"action.next"),(self.target_check,"action.validate_exact_hero"),(self.new,"action.new"),(self.save,"action.save_relation"),(self.delete,"action.delete_selected")):
            widget.setText(ui(key))
        self.target_source.setItemText(0,ui("field.all_sources"))
        for i in range(1,self.target_source.count()):
            value=self.target_source.itemData(i)
            self.target_source.setItemText(i,ui({"base_game":"label.base_game","local_mod":"label.local_mods","steam_mod":"label.steam_workshop_mods","user_custom":"label.user_custom_mods"}.get(value,value)))
        self.kind.setItemText(0,ui("field.select_classification"))
        for i in range(1,self.kind.count()):self.kind.setItemText(i,self.kind.itemData(i)+ui("field.user_claim"))
        if self.records.count():self.records.setItemText(0,ui("field.new_relation"))
        if self.targets.count():self.targets.setItemText(0,ui("field.select_exact_other_hero"))
        if self.lookup is not None and self.status.text()==self._lookup_status_text:self.render_lookup_status()

    def clear(self):
        self.lookup=None
        self.records.blockSignals(True)
        self.records.clear()
        self.records.blockSignals(False)
        self.new_record()
        self.status.setText(self.panel.shell.ui("status.select_a_current_exact_hero"))

    def refresh(self,preferred=None):
        ref=self.panel.hero_ref
        if ref is None:
            self.clear()
            return
        result=self.service.relation_lookup(ref)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or not isinstance(result.data,RegisteredRelationLookup) or result.data.hero_ref!=ref:
            self.clear()
            self.status.setText(self.panel.shell.ui("error.relation_lookup_failed"))
            return
        self.lookup=result.data
        self.records.blockSignals(True)
        self.records.clear()
        self.records.addItem(self.panel.shell.ui("field.new_relation"),None)
        selected=0
        for item in self.lookup.items:
            r=item.record
            self.records.addItem(f"{r.draft.name} | {r.draft.kind.value} | {ref_label(item.other_endpoint)} | {item.selected_revision_status}",item)
            if r.relation_id==preferred:selected=self.records.count()-1
        self.records.setCurrentIndex(selected)
        self.records.blockSignals(False)
        self.select_record()
        self.render_lookup_status()

    def render_lookup_status(self):
        self._lookup_status_text=self.panel.shell.ui("status.value_value_session_only_user_claims_are_not_verified_canon").format(value_1=ref_label(self.lookup.hero_ref),lookup_status=self.lookup.status)
        self.status.setText(self._lookup_status_text)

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
        self.target_note.setText(self.panel.shell.ui("label.stored_endpoint")+ref_label(item.other_endpoint)+self.panel.shell.ui("label.recheck_before_saving"))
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
                self.targets.addItem(self.panel.shell.ui("field.select_exact_other_hero"),None)
                for row in result.data.items:
                    ref=row.record_ref
                    if ref is not None and not row.candidate.stale and hero_key(ref)!=hero_key(self.panel.hero_ref):
                        if self.editing is None or ref==self.editing.other_endpoint:self.targets.addItem(ref_label(ref),ref)
                self.target_note.setText(self.panel.shell.ui("label.select_and_validate_an_exact_other_hero"))
            else:self.target_note.setText(self.panel.shell.ui("error.other_hero_search_failed_or_revision_changed"))
        elif operation=="relation_check":
            self.target_ref=None
            if valid and isinstance(result.data,ViewerDetail) and result.revision is not None and (
                result.data.record.ref,result.revision.index_revision)==self.target_expected and not result.data.record.metadata["stale"]:
                self.target_ref=result.data.record.ref
                self.target_note.setText(self.panel.shell.ui("label.exact_current_endpoint")+ref_label(self.target_ref))
            else:self.target_note.setText(self.panel.shell.ui("label.other_endpoint_unavailable_no_fallback"))
        self.update_buttons()

    def draft_input(self):
        """Validate the same immutable draft contract used by the save service."""
        first,second=(self.panel.hero_ref,self.target_ref) if self.editing is None else self.editing.record.draft.endpoints
        return RegisteredRelationDraft(first,second,RegisteredRelationKind(self.kind.currentData()),self.name.text().strip(),self.description.toPlainText().strip(),self.evidence.toPlainText().strip())

    def update_buttons(self,*_):
        ready=self.panel.active and self.panel.task_id is None and self.panel.bridge.accepting and self.panel.hero_ref is not None and self.lookup is not None
        current=self.editing is None or self.editing.selected_revision_status=="EXACT_SELECTED_REVISION"
        for w in (self.records,self.new,self.target_search,self.target_source,self.target_load,self.targets,self.kind,self.name,self.description,self.evidence):
            w.setEnabled(ready and (current or w in (self.records,self.new)))
        self.target_next.setEnabled(ready and current and self.target_page is not None and self.target_page.next_cursor is not None)
        self.target_check.setEnabled(ready and current and self.targets.currentData() is not None)
        target_ready=ready and current and self.target_ref is not None and (self.editing is None or self.target_ref==self.editing.other_endpoint)
        valid=False
        if target_ready:
            try:
                self.draft_input()
                valid=True
            except (ValueError,TypeError):
                pass
        message=self.panel.shell.ui("status.valid_classification_name_description_and_evidence_required") if target_ready and not valid else ""
        self.input_note.setText(message)
        self.input_note.setAccessibleName(message)
        self.save.setEnabled(valid)
        self.delete.setEnabled(ready and self.editing is not None and current)

    def save_record(self):
        if not self.save.isEnabled():return
        try:
            draft=self.draft_input()
        except (ValueError,TypeError):
            self.status.setText(self.panel.shell.ui("status.valid_classification_name_description_and_evidence_required"))
            return
        if not confirm(self,"label.save_this_user_registered_relation_in_the_current_app_session"):return
        old=self.editing.record if self.editing else None
        result=self.service.save_relation(self.panel.hero_ref,draft,expected_revision=self.lookup.library_revision,confirmed=True,
            relation_id=old.relation_id if old else None,expected_relation_revision=old.revision if old else None)
        if result.status in (ResultStatus.OK,ResultStatus.PARTIAL):
            chosen=next((item.record.relation_id for item in result.data.items if item.record.draft==draft),None)
            self.refresh(chosen)
        else:self.status.setText(self.panel.shell.ui(result.errors[0].message_key) if result.errors else self.panel.shell.ui("error.save_failed_reload_required"))

    def delete_record(self):
        if not self.delete.isEnabled() or not confirm(self,"label.delete_this_user_registered_relation_original_game_data_is_unchanged"):return
        old=self.editing.record
        result=self.service.delete_relation(self.panel.hero_ref,old.relation_id,expected_revision=self.lookup.library_revision,
            expected_relation_revision=old.revision,confirmed=True)
        if result.status in (ResultStatus.OK,ResultStatus.PARTIAL):self.refresh()
        else:self.status.setText(self.panel.shell.ui(result.errors[0].message_key) if result.errors else self.panel.shell.ui("error.delete_failed_reload_required"))
