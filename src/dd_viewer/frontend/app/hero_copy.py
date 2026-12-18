"""Card-local registered source Copy workflow; no disk access."""
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QPushButton,QPlainTextEdit
from PySide6.QtCore import Qt
from dd_viewer.shared.contracts.workspace_copy import CopyIntent,CopyOperation as Op,CopyProjectsView
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

class HeroCopyPanel(QWidget):
    def __init__(self,card,selected_file=None):
        super().__init__()
        self.card=card
        self.selected_file=selected_file
        self.view=None
        self.busy=False
        self.error=None
        self.operation=None
        self.uncertain=False
        layout=QVBoxLayout(self)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.scope=QComboBox()
        if selected_file is not None:
            self.scope.addItem(self.t("선택한 관련 파일","Selected related file"),"SELECTED_FILE")
        else:
            self.scope.addItem(self.t("관련 정의 파일","Related definition files"),"RELATED")
            if card.item.record_ref and card.item.record_ref.source is not SourceType.BASE_GAME:
                self.scope.addItem(self.t("전체 등록 모드","Whole registered mod"),"WHOLE_MOD")
        layout.addWidget(self.scope)
        self.target=QComboBox()
        layout.addWidget(self.target)
        self.details=QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details,1)
        row=QHBoxLayout()
        self.buttons={}
        for key,ko,en in (("scope","범위 조회","Load scope"),("preview","미리보기 / 재시도","Preview / retry"),
                          ("apply","승인 및 메모리 복사","Approve and stage"),("cancel","미리보기 취소","Cancel preview"),
                          ("workspace","Workspace 결과 보기","View Workspace result"),("back","카드로","Back to card")):
            b=QPushButton(self.t(ko,en))
            b.setObjectName("hero_copy_"+key)
            self.buttons[key]=b
            row.addWidget(b)
        layout.addLayout(row)
        self.scope.currentIndexChanged.connect(self.scope_changed)
        self.buttons["scope"].clicked.connect(self.load)
        self.buttons["preview"].clicked.connect(self.preview)
        self.buttons["apply"].clicked.connect(self.apply)
        self.buttons["cancel"].clicked.connect(self.cancel)
        self.buttons["back"].clicked.connect(self.back)
        self.buttons["workspace"].clicked.connect(self.open_workspace)
        self.render()

    def t(self,ko,en):return self.card.t(ko,en)

    def pending(self):
        return self.view is not None and self.view.plan_id is not None

    def blocks_close(self):
        return self.busy or self.pending() or self.uncertain

    def scope_changed(self,*_):
        if not self.busy and not self.pending():
            self.view=None
            self.error=None
            self.render()

    def request(self,intent):
        if self.busy or not self.card.bridge.accepting:
            return
        if self.card.panel.submit_hero_copy(self.card,intent):
            self.busy=True
            self.operation=intent.operation
            self.error=None
            self.render()

    def load(self):
        self.request(CopyIntent(Op.LIST,hero_ref=self.card.item.record_ref,hero_scope=self.scope.currentData(),
            expected_index_revision=self.card.context.index_revision,hero_file=self.selected_file))

    def preview(self):
        if self.view is None or self.pending() or self.view.scope_blocked:
            return
        kw={}
        target=self.target.currentData()
        if target is not None:
            kw["target_id"],kw["target_generation"]=target
        self.request(CopyIntent(Op.PREVIEW,selections=tuple(x.selection_id for x in self.view.sources),**kw))

    def apply(self):
        if not self.pending():
            return
        # The exact visible preview is the approval; no implicit second action.
        self.request(CopyIntent(Op.APPLY,plan_id=self.view.plan_id,confirmed=True))

    def cancel(self):
        if self.pending():
            self.request(CopyIntent(Op.CANCEL,plan_id=self.view.plan_id))

    def completed(self,result):
        op=self.operation
        self.operation=None
        self.busy=False
        if result.status is ResultStatus.OK and isinstance(result.data,CopyProjectsView) and result.data.hero_ref==self.card.item.record_ref:
            self.view=result.data
            self.uncertain=False
        else:
            self.error=result.errors[0].message_key if result.errors else result.status.value
            # A rejected APPLY consumes the plan in the worker in normal cases.
            # Cancel explicitly before closing if the worker may still own it.
            if op in (Op.APPLY,Op.CANCEL):
                self.uncertain=True
            elif op is Op.LIST:
                self.view=None
        self.render()

    def back(self):
        if not self.blocks_close():
            if self.selected_file is not None:
                self.card.accept()
            else:
                self.card.stack.setCurrentWidget(self.card.card_page)
                self.card.update_actions()

    def open_workspace(self):
        if self.blocks_close() or self.view is None or self.view.outcome not in ("STAGED","PARTIAL"):
            return
        self.card.accept()
        self.card.shell.open_route("data.workspace")

    def render(self):
        v=self.view
        self.note.setText(self.t("격리 메모리 초안 전용 · 실제 저장/Export 차단 · 기본 충돌 Skip",
                                 "Volatile draft only · save/export blocked · conflicts skipped by default")
                          + (" | "+self.error if self.error else ""))
        old=self.target.currentData()
        self.target.blockSignals(True)
        self.target.clear()
        self.target.addItem(self.t("새 미등록 초안","New unregistered draft"),None)
        if v:
            for draft in v.drafts:
                self.target.addItem(f"{draft.workspace_id} / generation {draft.generation}",(draft.workspace_id,draft.generation))
        self.target.setCurrentIndex(max(0,self.target.findData(old)))
        self.target.blockSignals(False)
        lines=[]
        if v:
            lines=[v.outcome,f"Source: {v.hero_ref.source_id} | {v.hero_scope}",*v.scope_notes]
            lines.extend(f"{s.path} | {s.size} bytes | SHA-256 {s.fingerprint.digest}" for s in v.sources)
            if v.preview_target_id is not None:
                lines.append(f"Preview target: {v.preview_target_id} / generation {v.preview_target_generation}")
            lines.extend(f"{r.status} | {r.path} | {r.reason}" for r in v.results)
            if v.outcome in ("STAGED","PARTIAL"):
                lines.append("Hero Settings unavailable; result retained. Workspace draft list is available.")
                lines.extend(f"Workspace {t.workspace_id} | {t.path} | {t.reason}" for t in v.targets)
        self.details.setPlainText("\n".join(lines))
        ready=not self.busy and self.card.bridge.accepting
        valid=ready and not self.card.invalid and not self.card.panel.stale
        pending=self.pending()
        self.scope.setEnabled(ready and not pending and not self.uncertain)
        self.target.setEnabled(ready and not pending and not self.uncertain)
        self.buttons["scope"].setEnabled(valid and not pending and not self.uncertain)
        self.buttons["preview"].setEnabled(valid and bool(v and v.sources and not v.scope_blocked and not pending and not self.uncertain and v.outcome not in ("STAGED","PARTIAL")))
        self.buttons["apply"].setEnabled(valid and pending and not self.uncertain and any(r.status=="READY" for r in v.results))
        self.buttons["cancel"].setEnabled(ready and pending)
        self.buttons["back"].setEnabled(ready and not self.blocks_close())
        self.buttons["workspace"].setEnabled(ready and not self.blocks_close() and bool(v and v.outcome in ("STAGED","PARTIAL") and self.card.shell.workspace_page is not None))
