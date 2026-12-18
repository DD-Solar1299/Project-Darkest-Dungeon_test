"""P02 app metadata and session Build CRUD; independent A11 calls."""
from dataclasses import replace
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPlainTextEdit,
    QCheckBox,QPushButton,QComboBox,QMessageBox,QGroupBox)
from PySide6.QtCore import Qt
from dd_viewer.shared.models.build_library import UserHeroMetadata,BuildDraft,ROLES,hero_key
from dd_viewer.shared.contracts.result import ResultStatus

class BuildLibraryPanel(QWidget):
    def __init__(self,panel,service):
        super().__init__()
        self.panel,self.service=panel,service
        self.library=None
        self.context=None
        self.meta_key=None
        self.check_target=None
        self.checked=None
        self.valid=False
        self.pending=False
        self.ready=False
        layout=QVBoxLayout(self)
        self.message=QLabel("Session only — restarting discards data; no disk writes")
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        box=QGroupBox("Hero metadata — user values only")
        group=QVBoxLayout(box)
        self.recommendation=QLabel()
        self.recommendation.setTextFormat(Qt.TextFormat.PlainText)
        self.recommendation.setWordWrap(True)
        group.addWidget(self.recommendation)
        self.roles={}
        row=QHBoxLayout()
        for role in ROLES:
            combo=QComboBox()
            for label,value in (("—",""),("Primary","PRIMARY"),("Secondary","SECONDARY")):combo.addItem(label,value)
            col=QVBoxLayout()
            col.addWidget(QLabel(role))
            col.addWidget(combo)
            row.addLayout(col)
            self.roles[role]=combo
        group.addLayout(row)
        row=QHBoxLayout()
        row.addWidget(QLabel("User recommended ranks"))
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
        row=QHBoxLayout()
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
        self.records.addItem("Select saved build",None)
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
        self.recommendation.setText("No current exact hero")
        self.load_meta_fields(None)
        self.refresh_buttons()

    def present_context(self,snapshot):
        self.context=snapshot
        key=hero_key(snapshot.hero_ref)
        if key!=self.meta_key:
            self.meta_key=key
            value=next((x for x in self.library.metadata if hero_key(x.hero_ref)==key),None) if self.library else None
            self.load_meta_fields(value)
        rec=snapshot.initial_recommendation
        label="User-provided initial recommendation (not official): "+(" | ".join(rec) if rec else "NO BOUND ROW")
        self.recommendation.setText(label+"\nOriginal game tags: "+snapshot.original_tags_status+" | Analysis: "+snapshot.analysis_tags_status)

    def load_meta_fields(self,value):
        for role,combo in self.roles.items():
            mode="PRIMARY" if value is not None and role in value.primary else "SECONDARY" if value is not None and role in value.secondary else ""
            combo.setCurrentIndex(combo.findData(mode))
        for n,w in enumerate(self.ranks,1):w.setChecked(value is not None and n in value.recommended_ranks)
        self.tags.setPlainText("\n".join(value.tags) if value is not None else "")
        labels=(*value.primary,*value.secondary,*value.tags) if value is not None else ()
        self.hashtags.setText("Saved user tags: "+" ".join("#"+x for x in labels))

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
        self.details.setPlainText(f"Session only | {record.storage_status} | {d.dependency_status}\n"
            f"Build {record.build_id} | revision {record.revision} | input generation {d.selection.generation}\n"
            f"Observed index revision {d.observed_index_revision} (must recheck)\n"
            f"Virtual Resolve {d.selection.resolve_level} | direct {d.selection.direct_mode}\n"
            +"\n".join(f"{r.entity_type} | {r.data_id} | {r.source_id} | {r.record_id} | r{r.record_revision}" for r in d.references)
            +"\n"+"\n".join(f"UNRESOLVED {i.ref.data_id}: {i.reason}" for i in d.issues)
            +"\nExecution BLOCKED; no calculated values stored.")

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
            self.message.setText(message+" — session only")
        else:
            self.message.setText(result.errors[0].message_key if result.errors else result.status.value)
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
        except ValueError as exc:self.message.setText(str(exc));return
        result=self.service.save_hero_metadata(value,expected_revision=self.library.revision,confirmed=True)
        self.accept_result(result,"Metadata saved")
        if result.status is ResultStatus.OK:self.load_meta_fields(value)

    def commit_build(self,update):
        button=self.update_saved if update else self.save_new
        if not button.isEnabled():return
        record=self.selected() if update else None
        v=self.context
        try:draft=BuildDraft(self.name.text().strip(),v.hero_ref,v.selection,v.index_revision)
        except ValueError as exc:self.message.setText(str(exc));return
        if record is not None and QMessageBox.question(self,"Update saved build","Replace this session build?")!=QMessageBox.StandardButton.Yes:return
        result=self.service.save_build(draft,expected_revision=self.library.revision,confirmed=True,
            build_id=record.build_id if record else None,expected_build_revision=record.revision if record else None)
        self.accept_result(result,"Build stored (partial / recheck required)")

    def load_record(self):
        if self.load_saved.isEnabled():self.panel.load_saved_build(self.selected())

    def present_check(self,record,check):
        self.check_target=record
        self.checked=check
        self.show_record(record)
        self.details.appendPlainText("\nCurrent check r"+str(check.index_revision)+": "+
            ("UNRESOLVED — all saved refs retained" if check.issues else "Exact refs observed; game rules still unverified"))
        for issue in check.issues:self.details.appendPlainText(f"{issue.ref.entity_type} | {issue.ref.data_id} | {issue.ref.record_id}: {issue.reason}")
        self.refresh_buttons()

    def commit_partial(self):
        if not self.save_partial.isEnabled():return
        record=self.selected()
        try:draft=replace(record.draft,name=self.name.text().strip(),issues=self.checked.issues,
            observed_index_revision=self.checked.index_revision)
        except ValueError as exc:self.message.setText(str(exc));return
        self.accept_result(self.service.save_build(draft,expected_revision=self.library.revision,confirmed=True),"Partial copy stored, unresolved refs retained")

    def copy_record(self):
        if not self.copy_saved.isEnabled():return
        record=self.selected()
        self.accept_result(self.service.copy_build(record.build_id,self.name.text().strip(),expected_revision=self.library.revision,
            expected_build_revision=record.revision,confirmed=True),"Independent copy stored")

    def delete_record(self):
        if not self.delete_saved.isEnabled():return
        record=self.selected()
        if QMessageBox.question(self,"Delete session build","Delete this app-only session build?")!=QMessageBox.StandardButton.Yes:return
        self.accept_result(self.service.delete_build(record.build_id,expected_revision=self.library.revision,
            expected_build_revision=record.revision,confirmed=True),"Session build removed")
