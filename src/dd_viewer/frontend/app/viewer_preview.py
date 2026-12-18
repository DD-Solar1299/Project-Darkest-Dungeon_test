"""Reusable P02 read-only inspector, not an implemented domain Viewer route."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QTabWidget,QPlainTextEdit,QListWidget,QListWidgetItem,QPushButton
from dd_viewer.frontend.components.primitives import ActionButton,DetailTabs,ReadOnlyText,label as plain_label
from dd_viewer.frontend.components.collection import ProjectionList
from dd_viewer.frontend.components.state import ViewStateLabel,Presentation,DataState,PermissionDisplay,from_result
from dd_viewer.shared.models.related import RelationStatus


def declaration_text(detail):
    """Plain text only; consume A06 projection without interpreting game data."""
    description=detail.description
    if description is None:return ""
    lines=["READ ONLY · observed declarations, not applied effects",
           "Units / localization binding / actual activation: UNVERIFIED"]
    def append(record):
        ref=record.ref
        lines.append(f"{ref.entity_type}: {ref.data_id} | {record.coverage}")
        lines.append(f"Source: {ref.source.value} | {ref.source_id} | RecordID: {ref.record_id} | revision {ref.record_revision}")
        for e in record.evidence[:8]:
            lines.append(f"Evidence: {e.file_ref.path} | {e.span} | SHA-256: {e.fingerprint.digest if e.fingerprint else 'UNKNOWN'}")
        lines.append("Value form: "+record.value_form+" (JSON values are not original number spellings)")
        for field in record.fields:
            lines.append(f"{field.name}: {field.status}"+(" | "+" | ".join(field.values) if field.values else ""))
    append(description.record)
    lines.append("Buff relations: "+description.buff_coverage)
    for link in description.buffs:
        e=link.relation.edge
        lines.append(f"Buff reference: {e.target_data_id} | {e.resolution.value} | {e.evidence.file_ref.path} | {e.evidence.span}")
        if link.declaration is not None:append(link.declaration)
        elif link.relation.other_ref is not None:lines.append("Target declaration: UNAVAILABLE")
    return "\n".join(lines)


class ViewerPreview(QWidget):
    def __init__(self,panel):
        super().__init__()
        self.panel=panel
        self.result=None
        self.history=[]
        self.loading_ref=None
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.heading=ViewStateLabel()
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
        for i,pair in enumerate((("기본","Basic"),("출처","Source"),("원문","Raw"),("현지화","Localization"),("사용자 변경","User Changes"),("연관 데이터","Related Data"))):
            self.tabs.setTabText(i,self.t(*pair))
            if i<len(self.texts):
                self.texts[i].setAccessibleName(self.t(*pair))
        for widget,ko,en in ((self.back,"이전 상세","Previous detail"),(self.cancel,"조회 취소","Cancel inspection"),
            (self.close_button,"상세 닫기","Close detail"),(self.related_button,"관련 레코드 조회","Inspect related record")):
            widget.setText(self.t(ko,en))
            widget.setAccessibleName(widget.text())
        self.relation_list.setAccessibleName(self.t("연관 데이터","Related data"))
        self.evidence.setAccessibleName(self.t("관계 근거","Relation evidence"))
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
        self.heading.present(from_result(result,stale=stale),self.t,
            detail=self.t("공통 읽기 전용 상세","Common read-only inspector")+" · "+ref.data_id)
        fields=d.record.parsed_data
        self.texts[0].setPlainText(f"DataID: {ref.data_id}\nType: {ref.entity_type}\nRecordID: {ref.record_id}\n"
            f"Record revision: {ref.record_revision}\nIndex revision: {rev}\n\n"+(declaration_text(d) if d.description is not None else str(dict(fields))))
        self.texts[1].setPlainText(f"Source: {ref.source.value}\nSourceID: {ref.source_id}\nMod ID: {ref.source_mod_id or '—'}\n"
            +"\n".join(f"{f.path}\nSHA-256: {f.fingerprint.digest if f.fingerprint else '—'}" for f in d.record.related_files))
        self.texts[2].setPlainText(self.t("레코드 원문 필드","Record raw fields")+"\n"+str(dict(d.record.raw_data))+"\n\n"+
            "\n\n".join(f"{f.file_ref.path} | {f.parse_status.value if f.parse_status else 'UNKNOWN'} | bytes={f.byte_count}\n"
                +(self.t("일부 미리보기","Truncated preview")+"\n" if f.truncated else "")+(f.text if f.text is not None else self.t("원문 미지원 또는 미확인","Raw unsupported or unknown")) for f in d.raw_files))
        self.texts[3].setPlainText(f"{d.localization.status.value}\nDataID fallback: {ref.data_id}\n"+
            self.t("번역 키 연결 미검증. 실제 번역값으로 간주하지 않음.","Localization binding unverified; not an actual translation."))
        self.texts[4].setPlainText(self.t("원본 읽기 전용 · Workspace 사용자 변경 조회 미지원","Original read only · Workspace user changes unavailable"))
        rows=[]
        for item in d.related.items:
            edge=item.edge
            other=item.other_ref
            label=f"{item.direction.value} | {edge.resolution.value} | {other.entity_type if other else edge.target_type} | {other.data_id if other else edge.target_data_id}"
            rows.append((label,item))
        self.relation_list.replace_rows(rows)
        self.show_relation()
        total="—" if d.related.total is None else str(d.related.total)
        self.relation_note.setText(self.t("관계 근거 기반 · 독립 Viewer 이동 아님","Evidence-based relations · not a domain Viewer route")
            +f" | {len(d.related.items)} / {total}"+(" · "+self.t("첫 페이지 일부만 표시","First page only") if d.related.next_cursor else ""))
        self.tabs.show()
        self.show()
        self.update_buttons()

    def selected_relation(self):
        item=self.relation_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def show_relation(self,*_):
        item=self.selected_relation()
        if item:
            e=item.edge
            self.evidence.setPlainText(f"{e.resolution.value}\n{e.evidence.evidence_type.value} · {e.evidence.file_ref.path} · {e.evidence.span}\n"
                f"Raw: {e.evidence.raw_value}\nSHA-256: {e.evidence.fingerprint.digest if e.evidence.fingerprint else '—'}\n"
                +"\n".join(f"Candidate: {c.data_id} / {c.record_id} / rev {c.record_revision}" for c in e.candidates[:100])
                +("\n"+self.t("후보 일부 표시","Candidate display limited") if len(e.candidates)>100 else ""))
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
