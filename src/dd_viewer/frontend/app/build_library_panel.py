"""P02 app metadata and session Build CRUD; independent A11 calls."""
from dataclasses import replace
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPlainTextEdit,
    QCheckBox,QPushButton,QComboBox,QMessageBox,QGroupBox)
from PySide6.QtCore import Qt
from dd_viewer.frontend.components.wrap_row import WrapRow
from dd_viewer.shared.models.build_library import UserHeroMetadata,BuildDraft,ROLES,hero_key
from dd_viewer.shared.contracts.result import ResultStatus

class BuildLibraryPanel(QWidget):
    def __init__(self,panel,service):
        super().__init__()
        self.panel,self.service=panel,service
        self._message_key="label.session_only_restarting_discards_data_no_disk_writes"
        self._message_suffix=False
        self.library=None
        self.context=None
        self.meta_key=None
        self.check_target=None
        self.checked=None
        self.valid=False
        self.pending=False
        self.ready=False
        layout=QVBoxLayout(self)
        self.message=QLabel(self.panel.shell.ui(self._message_key))
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        box=QGroupBox()
        self.metadata_box=box
        group=QVBoxLayout(box)
        self.recommendation=QLabel()
        self.recommendation.setTextFormat(Qt.TextFormat.PlainText)
        self.recommendation.setWordWrap(True)
        group.addWidget(self.recommendation)
        self.roles={}
        row=QHBoxLayout()
        self.role_labels=[]
        for role in ROLES:
            combo=QComboBox()
            for label,value in (("—",""),("Primary","PRIMARY"),("Secondary","SECONDARY")):combo.addItem(label,value)
            col=QVBoxLayout()
            self.role_labels.append(QLabel())
            col.addWidget(self.role_labels[-1])
            col.addWidget(combo)
            row.addLayout(col)
            self.roles[role]=combo
        group.addLayout(row)
        row=QHBoxLayout()
        self.ranks_label=QLabel()
        row.addWidget(self.ranks_label)
        self.ranks=tuple(QCheckBox(str(n)) for n in range(1,5))
        for w in self.ranks:row.addWidget(w)
        group.addLayout(row)
        self.tags=QPlainTextEdit()
        self.tags.setPlaceholderText("User tags: one per line")
        self.tags.setMaximumHeight(80)
        group.addWidget(self.tags)
        self.hashtags=QLabel()
        self.hashtags.setTextFormat(Qt.TextFormat.PlainText)
        self.hashtags.setWordWrap(True)
        group.addWidget(self.hashtags)
        self.save_meta=QPushButton("Save user roles / tags (session)")
        group.addWidget(self.save_meta)
        layout.addWidget(box)
        row=QHBoxLayout()
        self.records=QComboBox()
        self.records.setMinimumWidth(180)
        self.name=QLineEdit()
        self.name.setMaxLength(120)
        self.name.setPlaceholderText("Build name")
        row.addWidget(self.records,1)
        row.addWidget(self.name,1)
        layout.addLayout(row)
        row=WrapRow()
        self.save_new=QPushButton("Save new")
        self.update_saved=QPushButton("Update selected")
        self.load_saved=QPushButton("Load / recheck")
        self.copy_saved=QPushButton("Duplicate")
        self.delete_saved=QPushButton("Delete")
        self.save_partial=QPushButton("Save checked partial copy")
        for w in (self.save_new,self.update_saved,self.load_saved,self.copy_saved,self.delete_saved,self.save_partial):row.addWidget(w)
        layout.addLayout(row)
        self.details=QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details,1)
        self.records.currentIndexChanged.connect(self.record_changed)
        self.name.textChanged.connect(self.refresh_buttons)
        self.save_meta.clicked.connect(self.commit_metadata)
        self.save_new.clicked.connect(lambda:self.commit_build(False))
        self.update_saved.clicked.connect(lambda:self.commit_build(True))
        self.load_saved.clicked.connect(self.load_record)
        self.copy_saved.clicked.connect(self.copy_record)
        self.delete_saved.clicked.connect(self.delete_record)
        self.save_partial.clicked.connect(self.commit_partial)
        self.refresh()
        self.translate()

    def translate(self):
        ui=self.panel.shell.ui
        self.metadata_box.setTitle(ui("label.hero_metadata_user_values_only"))
        self.ranks_label.setText(ui("label.user_recommended_ranks"))
        self.tags.setPlaceholderText(ui("hint.user_tags_one_per_line"))
        self.name.setPlaceholderText(ui("hint.build_name"))
        for widget,key in ((self.save_meta,"action.save_user_roles_tags_session"),(self.save_new,"action.save_new"),(self.update_saved,"action.update_selected"),(self.load_saved,"action.load_recheck"),(self.copy_saved,"action.duplicate"),(self.delete_saved,"action.delete"),(self.save_partial,"action.save_checked_partial_copy")):
            widget.setText(ui(key))
        for number,label in enumerate(self.role_labels,1):
            label.setText(ui(f"alpha.words.role.{number}"))
        for combo in self.roles.values():
            combo.setItemText(1,ui("field.primary"))
            combo.setItemText(2,ui("field.secondary"))
        if self.records.count():self.records.setItemText(0,ui("field.select_saved_build"))
        self.render_recommendation()
        self.render_message()
        self.show_record(self.selected())
        if self.checked is not None and self.check_target is not None:
            self.render_check(self.checked)

    def render_message(self):
        self.message.setText(self.panel.shell.ui(self._message_key)+(self.panel.shell.ui("label.session_only") if self._message_suffix else ""))

    def set_message(self,key,session=False):
        self._message_key,self._message_suffix=key,session
        self.render_message()

    def refresh(self):
        if self.service is None:return
        result=self.service.build_library()
        if result.status is ResultStatus.OK:
            previous=self.library
            self.library=result.data
            if previous!=self.library:self.populate_records()
        self.refresh_buttons()

    def populate_records(self):
        old=self.records.currentData()
        self.records.blockSignals(True)
        self.records.clear()
        self.records.addItem(self.panel.shell.ui("field.select_saved_build"),None)
        for record in self.library.records:
            d=record.draft
            self.records.addItem(f"{d.name} | {d.hero_ref.data_id} | {record.build_id} | r{record.revision} | {d.dependency_status}",record.build_id)
        pos=next((i for i in range(self.records.count()) if self.records.itemData(i)==old),0)
        self.records.setCurrentIndex(pos)
        self.records.blockSignals(False)
        self.record_changed()
        self.panel.refresh_compare_choices()

    def selected(self):
        value=self.records.currentData()
        return next((x for x in self.library.records if x.build_id==value),None) if self.library is not None else None

    def clear_context(self):
        self.context=None
        self.meta_key=None
        self.checked=None
        self.check_target=None
        self.recommendation.setText(self.panel.shell.ui("label.no_current_exact_hero"))
        self.load_meta_fields(None)
        self.refresh_buttons()

    def present_context(self,snapshot):
        self.context=snapshot
        key=hero_key(snapshot.hero_ref)
        if key!=self.meta_key:
            self.meta_key=key
            value=next((x for x in self.library.metadata if hero_key(x.hero_ref)==key),None) if self.library else None
            self.load_meta_fields(value)
        self.render_recommendation()

    def render_recommendation(self):
        snapshot=self.context
        if snapshot is None:
            self.recommendation.setText(self.panel.shell.ui("label.no_current_exact_hero"))
            return
        ui=self.panel.shell.ui
        rec=[ui(f"alpha.words.recommended.{snapshot.hero_ref.data_id}.{n}") for n in (1,2,3)] if snapshot.initial_recommendation else None
        label=self.panel.shell.ui("label.user_provided_initial_recommendation_not_official")+(" | ".join(rec) if rec else ui("alpha.words.recommended.none"))
        self.recommendation.setText(label+self.panel.shell.ui("status.original_game_tags")+snapshot.original_tags_status+self.panel.shell.ui("status.analysis")+snapshot.analysis_tags_status)

    def load_meta_fields(self,value):
        for role,combo in self.roles.items():
            mode="PRIMARY" if value is not None and role in value.primary else "SECONDARY" if value is not None and role in value.secondary else ""
            combo.setCurrentIndex(combo.findData(mode))
        for n,w in enumerate(self.ranks,1):w.setChecked(value is not None and n in value.recommended_ranks)
        self.tags.setPlainText("\n".join(value.tags) if value is not None else "")
        names={role:self.panel.shell.ui(f"alpha.words.role.{n}") for n,role in enumerate(ROLES,1)}
        labels=(*(names[r] for r in (*value.primary,*value.secondary)),*value.tags) if value is not None else ()
        self.hashtags.setText(self.panel.shell.ui("label.saved_user_tags")+" ".join("#"+x for x in labels))

    def record_changed(self,*_):
        self.checked=None
        self.check_target=None
        record=self.selected()
        if record is not None:self.name.setText(record.draft.name)
        self.show_record(record)
        self.refresh_buttons()

    def show_record(self,record):
        if record is None:self.details.clear();return
        d=record.draft
        ui=self.panel.shell.ui
        self.details.setPlainText(ui("status.session_only_value_value").format(record_storage_status=record.storage_status,d_dependency_status=d.dependency_status)
            +ui("field.build_value_revision_value_input_generation_value").format(record_build_id=record.build_id,record_revision=record.revision,selection_generation=d.selection.generation)
            +ui("field.observed_index_revision_value_must_recheck").format(d_observed_index_revision=d.observed_index_revision)
            +ui("label.virtual_resolve_value_direct_value").format(selection_resolve_level=d.selection.resolve_level,direct_mode=d.selection.direct_mode,selection_direct_mode=d.selection.direct_mode)
            +"\n".join(f"{r.entity_type} | {r.data_id} | {r.source_id} | {r.record_id} | r{r.record_revision}" for r in d.references)
            +"\n"+"\n".join(ui("label.unresolved_value_value").format(ref_data_id=i.ref.data_id,i_reason=i.reason) for i in d.issues)
            +ui("status.execution_blocked_no_calculated_values_stored"))

    def update_buttons(self,*,valid,pending,ready):
        self.valid,self.pending,self.ready=valid,pending,ready
        self.refresh_buttons()

    def refresh_buttons(self,*_):
        available=self.service is not None and self.library is not None and self.ready
        valid=available and self.valid and self.context is not None
        record=self.selected()
        named=bool(self.name.text().strip())
        self.records.setEnabled(available)
        self.name.setEnabled(available)
        self.save_new.setEnabled(valid and not self.pending and named)
        same=valid and record is not None and hero_key(record.draft.hero_ref)==hero_key(self.context.hero_ref)
        self.update_saved.setEnabled(same and not self.pending and named)
        self.load_saved.setEnabled(available and record is not None and not self.pending)
        self.copy_saved.setEnabled(available and record is not None and named)
        self.delete_saved.setEnabled(available and record is not None)
        self.save_partial.setEnabled(available and named and record is not None and self.check_target==record
            and self.checked is not None and bool(self.checked.issues))
        self.save_meta.setEnabled(valid)
        for w in (*self.roles.values(),*self.ranks,self.tags):w.setEnabled(valid)

    def accept_result(self,result,message):
        if result.status is ResultStatus.OK:
            self.library=result.data
            self.populate_records()
            self.set_message(message,session=True)
        else:
            self.set_message(result.errors[0].message_key if result.errors else result.status.value)
            self.refresh()
        self.refresh_buttons()

    def commit_metadata(self):
        if not self.save_meta.isEnabled():return
        try:
            value=UserHeroMetadata(self.context.hero_ref,
                tuple(r for r,w in self.roles.items() if w.currentData()=="PRIMARY"),
                tuple(r for r,w in self.roles.items() if w.currentData()=="SECONDARY"),
                tuple(n for n,w in enumerate(self.ranks,1) if w.isChecked()),
                tuple(line.strip() for line in self.tags.toPlainText().splitlines() if line.strip()))
        except ValueError as exc:self.set_message(str(exc));return
        result=self.service.save_hero_metadata(value,expected_revision=self.library.revision,confirmed=True)
        self.accept_result(result,"label.metadata_saved")
        if result.status is ResultStatus.OK:self.load_meta_fields(value)

    def commit_build(self,update):
        button=self.update_saved if update else self.save_new
        if not button.isEnabled():return
        record=self.selected() if update else None
        v=self.context
        try:draft=BuildDraft(self.name.text().strip(),v.hero_ref,v.selection,v.index_revision)
        except ValueError as exc:self.set_message(str(exc));return
        if record is not None and QMessageBox.question(self,self.panel.shell.ui("action.update_saved_build"),self.panel.shell.ui("action.replace_this_session_build"))!=QMessageBox.StandardButton.Yes:return
        result=self.service.save_build(draft,expected_revision=self.library.revision,confirmed=True,
            build_id=record.build_id if record else None,expected_build_revision=record.revision if record else None)
        self.accept_result(result,"label.build_stored_partial_recheck_required")

    def load_record(self):
        if self.load_saved.isEnabled():self.panel.load_saved_build(self.selected())

    def present_check(self,record,check):
        self.check_target=record
        self.checked=check
        self.show_record(record)
        self.render_check(check)
        self.refresh_buttons()

    def render_check(self,check):
        ui=self.panel.shell.ui
        self.details.appendPlainText(ui("label.current_check_r")+str(check.index_revision)+": "+
            ui("label.unresolved_all_saved_refs_retained" if check.issues else "status.exact_refs_observed_game_rules_still_unverified"))
        for issue in check.issues:self.details.appendPlainText(f"{issue.ref.entity_type} | {issue.ref.data_id} | {issue.ref.record_id}: {issue.reason}")

    def commit_partial(self):
        if not self.save_partial.isEnabled():return
        record=self.selected()
        try:draft=replace(record.draft,name=self.name.text().strip(),issues=self.checked.issues,
            observed_index_revision=self.checked.index_revision)
        except ValueError as exc:self.set_message(str(exc));return
        self.accept_result(self.service.save_build(draft,expected_revision=self.library.revision,confirmed=True),"action.partial_copy_stored_unresolved_refs_retained")

    def copy_record(self):
        if not self.copy_saved.isEnabled():return
        record=self.selected()
        self.accept_result(self.service.copy_build(record.build_id,self.name.text().strip(),expected_revision=self.library.revision,
            expected_build_revision=record.revision,confirmed=True),"action.independent_copy_stored")

    def delete_record(self):
        if not self.delete_saved.isEnabled():return
        record=self.selected()
        if QMessageBox.question(self,self.panel.shell.ui("action.delete_session_build"),self.panel.shell.ui("action.delete_this_app_only_session_build"))!=QMessageBox.StandardButton.Yes:return
        self.accept_result(self.service.delete_build(record.build_id,expected_revision=self.library.revision,
            expected_build_revision=record.revision,confirmed=True),"label.session_build_removed")
