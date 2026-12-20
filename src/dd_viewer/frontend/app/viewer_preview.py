"""Reusable P02 read-only inspector, not an implemented domain Viewer route."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QTabWidget,QPlainTextEdit,QListWidget,QListWidgetItem,QPushButton
from dd_viewer.frontend.components.primitives import ActionButton,DetailTabs,ReadOnlyText,label as plain_label
from dd_viewer.frontend.components.collection import ProjectionList
from dd_viewer.frontend.components.state import ViewStateLabel,Presentation,DataState,PermissionDisplay,from_result
from dd_viewer.shared.models.related import RelationStatus
from dd_viewer.frontend.ui_language import ui_text


def declaration_text(detail,ui=None):
    """Plain text only; consume A06 projection without interpreting game data."""
    description=detail.description
    if description is None:return ""
    ui=ui or (lambda key:ui_text("en",key))
    lines=[ui("alpha.declaration.observed_only"),ui("alpha.declaration.unverified")]
    def append(record):
        ref=record.ref
        lines.append(f"{ref.entity_type}: {ref.data_id} | {record.coverage}")
        lines.append(ui("field.source_value_value").format(source_value=ref.source.value,ref_source_id=ref.source_id)+" | "+ui("label.recordid_value").format(record_ref_record_id=ref.record_id)+" | "+ui("field.record_revision_value").format(record_ref_record_revision=ref.record_revision))
        for e in record.evidence[:8]:
            lines.append(ui("alpha.declaration.evidence")+f": {e.file_ref.path} | {e.span} | SHA-256: {e.fingerprint.digest if e.fingerprint else 'UNKNOWN'}")
        lines.append(ui("alpha.declaration.value_form")+": "+record.value_form+" ("+ui("alpha.declaration.json_spelling")+")")
        for field in record.fields:
            lines.append(f"{field.name}: {field.status}"+(" | "+" | ".join(field.values) if field.values else ""))
    append(description.record)
    lines.append(ui("alpha.declaration.buff_relations")+": "+description.buff_coverage)
    for link in description.buffs:
        e=link.relation.edge
        lines.append(ui("alpha.declaration.buff_reference")+f": {e.target_data_id} | {e.resolution.value} | {e.evidence.file_ref.path} | {e.evidence.span}")
        if link.declaration is not None:append(link.declaration)
        elif link.relation.other_ref is not None:lines.append(ui("alpha.declaration.target_unavailable"))
    return "\n".join(lines)


def declaration_preview_text(detail,ui):
    """Render the retained read-only detail; keep technical evidence verbatim."""
    summary=declaration_text(detail,ui)
    ref=detail.record.ref
    heading=(summary+"\n\n"+ui("alpha.declaration.original_preview")+"\n" if summary else f"{ref.data_id} | {ref.record_id}\n")
    return heading+"\n".join(f"{raw.file_ref.path} | {'TRUNCATED' if raw.truncated else 'FULL'}\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in detail.raw_files)


class ViewerPreview(QWidget):
    def __init__(self,panel):
        super().__init__()
        self.panel=panel
        self.result=None
        self.history=[]
        self.loading_ref=None
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.heading=ViewStateLabel(ui=panel.shell.ui)
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        self.heading.setWordWrap(True)
        root.addWidget(self.heading)
        controls=QHBoxLayout()
        self.back=ActionButton()
        self.back.clicked.connect(self.go_back)
        self.close_button=ActionButton()
        self.close_button.clicked.connect(panel.invalidate_detail)
        self.cancel=ActionButton()
        self.cancel.clicked.connect(panel.cancel_task)
        for w in (self.back,self.cancel,self.close_button):
            controls.addWidget(w)
        root.addLayout(controls)
        self.tabs=DetailTabs()
        self.texts=[]
        for i in range(5):
            field=ReadOnlyText()
            field.setReadOnly(True)
            self.texts.append(field)
            self.tabs.addTab(field,"")
        relation_box=QWidget()
        relation_layout=QVBoxLayout(relation_box)
        self.relation_note=plain_label()
        self.relation_note.setWordWrap(True)
        self.relation_note.setTextFormat(Qt.TextFormat.PlainText)
        self.relation_list=ProjectionList()
        self.relation_list.currentItemChanged.connect(self.show_relation)
        self.relation_list.itemActivated.connect(lambda *_:self.open_related())
        self.evidence=ReadOnlyText()
        self.evidence.setReadOnly(True)
        self.evidence.setMaximumHeight(150)
        self.related_button=ActionButton()
        self.related_button.clicked.connect(self.open_related)
        for w in (self.relation_note,self.relation_list,self.evidence,self.related_button):
            relation_layout.addWidget(w)
        self.tabs.addTab(relation_box,"")
        root.addWidget(self.tabs)
        self.translate()

    def t(self,ko,en):
        return self.panel.t(ko,en)

    def translate(self):
        for i,key in enumerate(("label.basic","label.source","label.raw","label.localization","label.user_changes","common.related_data")):
            self.tabs.setTabText(i,self.panel.shell.ui(key))
            if i<len(self.texts):
                self.texts[i].setAccessibleName(self.panel.shell.ui(key))
        for widget,key in ((self.back,"action.previous_detail"),(self.cancel,"action.cancel_inspection"),
            (self.close_button,"action.close_details"),(self.related_button,"label.inspect_related_record")):
            widget.setText(self.panel.shell.ui(key))
            widget.setAccessibleName(widget.text())
        self.relation_list.setAccessibleName(self.panel.shell.ui("hint.related_data"))
        self.evidence.setAccessibleName(self.panel.shell.ui("hint.relation_evidence"))
        if self.result is not None:
            self.render_texts(self.result)
            self.render_relation_note(self.result.data)
            self.show_relation()
        else:self.heading.translate_current()
        self.update_buttons()

    def clear(self):
        self.result=None
        self.history=[]
        self.loading_ref=None
        self.heading.present(Presentation(DataState.INITIAL),self.t)
        for field in self.texts:
            field.clear()
        self.relation_list.clear()
        self.evidence.clear()
        self.relation_note.clear()
        self.hide()
        self.update_buttons()

    def loading(self,ref):
        self.result=None
        self.loading_ref=ref
        self.heading.present(Presentation(DataState.LOADING,permission=PermissionDisplay.READ_ONLY),self.t,detail=ref.data_id)
        self.tabs.hide()
        self.show()
        self.update_buttons()

    def fail(self,key,*,result=None):
        self.result=None
        self.loading_ref=None
        self.tabs.hide()
        self.heading.present(from_result(result) if result is not None else Presentation(DataState.UNAVAILABLE),self.t,detail=key)
        self.show()
        self.update_buttons()

    def present(self,result):
        self.result=result
        self.loading_ref=None
        d=result.data
        ref=d.record.ref
        rev=result.revision.index_revision
        stale=d.record.metadata["stale"]
        self.render_texts(result)
        rows=[]
        for item in d.related.items:
            edge=item.edge
            other=item.other_ref
            label=f"{item.direction.value} | {edge.resolution.value} | {other.entity_type if other else edge.target_type} | {other.data_id if other else edge.target_data_id}"
            rows.append((label,item))
        self.relation_list.replace_rows(rows)
        self.show_relation()
        self.render_relation_note(d)
        self.tabs.show()
        self.show()
        self.update_buttons()

    def render_texts(self,result):
        d=result.data
        ref=d.record.ref
        rev=result.revision.index_revision
        stale=d.record.metadata["stale"]
        self.heading.present(from_result(result,stale=stale),self.t,
            detail=self.panel.shell.ui("label.common_read_only_inspector")+" · "+ref.data_id)
        fields=d.record.parsed_data
        ui=self.panel.shell.ui
        self.texts[0].setPlainText(ui("label.dataid_value_type_value_recordid_value").format(ref_data_id=ref.data_id,ref_entity_type=ref.entity_type,ref_record_id=ref.record_id)
            +ui("field.record_revision_value_index_revision_value").format(ref_record_revision=ref.record_revision,rev=rev)+(declaration_text(d,ui) if d.description is not None else str(dict(fields))))
        self.texts[1].setPlainText(ui("label.source_value_sourceid_value_mod_id_value").format(source_value=ref.source.value,ref_source_id=ref.source_id,value_1=ref.source_mod_id or "—")
            +"\n".join(f"{f.path}\nSHA-256: {f.fingerprint.digest if f.fingerprint else '—'}" for f in d.record.related_files))
        self.texts[2].setPlainText(self.panel.shell.ui("label.record_raw_fields")+"\n"+str(dict(d.record.raw_data))+"\n\n"+
            "\n\n".join(ui("status.value_value_bytes_value").format(file_ref_path=f.file_ref.path,parse_status_value=f.parse_status.value if f.parse_status else "UNKNOWN",f_byte_count=f.byte_count)
                +(self.panel.shell.ui("label.truncated_preview")+"\n" if f.truncated else "")+(f.text if f.text is not None else self.panel.shell.ui("label.raw_unsupported_or_unknown")) for f in d.raw_files))
        self.texts[3].setPlainText(ui("status.value_dataid_fallback_value").format(status_value=d.localization.status.value,ref_data_id=ref.data_id)+"\n"+
            self.panel.shell.ui("label.localization_binding_unverified_not_an_actual_translation"))
        self.texts[4].setPlainText(self.panel.shell.ui("label.original_read_only_workspace_user_changes_unavailable"))

    def render_relation_note(self,d):
        total="—" if d.related.total is None else str(d.related.total)
        self.relation_note.setText(self.panel.shell.ui("label.evidence_based_relations_not_a_domain_viewer_route")
            +f" | {len(d.related.items)} / {total}"+(" · "+self.panel.shell.ui("label.first_page_only") if d.related.next_cursor else ""))

    def selected_relation(self):
        item=self.relation_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def show_relation(self,*_):
        item=self.selected_relation()
        if item:
            e=item.edge
            ui=self.panel.shell.ui
            self.evidence.setPlainText(f"{e.resolution.value}\n{e.evidence.evidence_type.value} · {e.evidence.file_ref.path} · {e.evidence.span}\n"
                +ui("label.raw_value_sha_256_value").format(evidence_raw_value=e.evidence.raw_value,fingerprint_digest=e.evidence.fingerprint.digest if e.evidence.fingerprint else "—")
                +"\n".join(ui("label.candidate_value_value_rev_value").format(c_data_id=c.data_id,c_record_id=c.record_id,c_record_revision=c.record_revision) for c in e.candidates[:100])
                +("\n"+self.panel.shell.ui("label.candidate_display_limited") if len(e.candidates)>100 else ""))
        else:
            self.evidence.clear()
        self.update_buttons()

    def update_buttons(self):
        if not hasattr(self,"related_button"):
            return
        item=self.selected_relation()
        ready=self.panel.bridge.accepting
        self.related_button.setEnabled(bool(ready and self.result is not None and not self.result.data.record.metadata["stale"]
            and item is not None and item.other_ref is not None))
        self.back.setEnabled(bool(ready and self.history))
        self.cancel.setEnabled(bool(self.loading_ref is not None and self.panel.bridge.cancellable))

    def open_related(self):
        item=self.selected_relation()
        if not self.related_button.isEnabled() or item is None or self.result is None:
            return
        ref=self.result.data.record.ref
        revision=self.result.revision.index_revision
        if item.other_ref==ref:
            return
        self.history=(self.history+[(ref,revision)])[-100:]
        self.panel.request_detail(item.other_ref,revision)

    def go_back(self):
        if not self.back.isEnabled() or not self.history:
            return
        ref,rev=self.history.pop()
        self.panel.request_detail(ref,rev)
