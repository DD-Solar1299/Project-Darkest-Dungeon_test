"""Live P02 local sample page, existing single-flight worker, no backend imports."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton
from dd_viewer.frontend.app.workspace_panel import WorkspaceStatusPanel
from dd_viewer.frontend.app.workspace_copy_panel import WorkspaceCopyPanel
from dd_viewer.frontend.app.workspace_project_panel import WorkspaceProjectPanel
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation
from dd_viewer.shared.contracts.workspace_session import WorkspaceIntent, WorkspaceOperation as Op, WorkspaceView
from dd_viewer.shared.contracts.result import ResultStatus

class WorkspacePage(QWidget):
    def __init__(self, shell, bridge):
        super().__init__()
        self.shell, self.bridge = shell, bridge
        self.view = WorkspaceView()
        self.task_id = None
        self.needs_refresh = False
        self.possibly_dirty = False
        self.active = False
        self._foreign = False
        layout = QVBoxLayout(self)
        self.note = QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.current = QLabel()
        self.current.setTextFormat(Qt.TextFormat.PlainText)
        self.current.setWordWrap(True)
        layout.addWidget(self.current)
        self.input = QLineEdit()
        self.input.setMaxLength(256)
        layout.addWidget(self.input)
        self.buttons = {}
        for ops in ((Op.START, Op.STATUS, Op.VALIDATE), (Op.PREVIEW, Op.APPLY, Op.CANCEL), (Op.UNDO, Op.REDO)):
            row = QHBoxLayout()
            for op in ops:
                b = QPushButton()
                b.setObjectName("workspace_"+op.value.lower())
                b.clicked.connect(lambda checked=False,o=op:self.request(o))
                self.buttons[op] = b
                row.addWidget(b)
            layout.addLayout(row)
        self.message = QLabel()
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.panel = WorkspaceStatusPanel()
        layout.addWidget(self.panel)
        self.copy_panel=WorkspaceCopyPanel(shell,bridge)
        layout.insertWidget(0,self.copy_panel)
        self.project_panel=WorkspaceProjectPanel(shell,bridge)
        layout.insertWidget(1,self.project_panel)
        self.copy_panel.projects_changed.connect(lambda v,auto:self.project_panel.offer(v,auto=auto))
        self.input.textChanged.connect(self.update_buttons)
        bridge.event.connect(self.task_event)
        bridge.completed.connect(self.completed)
        self.translate()
        self.hide()

    def t(self, ko, en):
        return self.shell.tr_pair(ko,en)

    def translate(self):
        self.note.setText(self.t("임시 샘플 전용 · 실제 Workspace 등록/저장 없음 · 종료 시 소실",
                                 "Volatile sample only · no real Workspace registration or save · lost on exit"))
        self.input.setPlaceholderText(self.t("샘플 문자열 변경", "Change sample string"))
        self.input.setAccessibleName(self.input.placeholderText())
        labels = {Op.START:("임시 샘플 생성","Create temporary sample"),Op.STATUS:("상태 갱신","Refresh status"),
                  Op.VALIDATE:("검증","Validate"),Op.PREVIEW:("변경 미리보기","Preview"),
                  Op.APPLY:("승인 및 적용","Approve and apply"),Op.CANCEL:("미리보기 취소","Cancel preview"),
                  Op.UNDO:("실행 취소","Undo"),Op.REDO:("다시 실행","Redo")}
        for op,b in self.buttons.items():
            b.setText(self.t(*labels[op]))
        self.copy_panel.translate()
        self.project_panel.translate()
        self.render()

    def show_route(self, route):
        self.active = route == "data.workspace"
        self.setVisible(self.active)
        self.copy_panel.show_route(self.active)
        self.project_panel.show_route(self.active)
        self.update_buttons()

    def render(self):
        v = self.view
        if v.state is None:
            text = self.t("등록된 샘플 없음", "No sample created")
        else:
            text = self.t("현재 샘플 값: ", "Current sample value: ") + v.value
            if v.proposed is not None:
                text += "\n" + self.t("미리보기: ", "Preview: ") + v.value + " → " + v.proposed
        if self.needs_refresh:
            text += "\n" + self.t("상태 재조회 필요 — 이전 결과만 표시", "Refresh required — historical results only")
        self.current.setText(text)
        from dataclasses import replace
        state = v.state
        if state is not None and self.needs_refresh:
            state = replace(state, validation_stale=state.validation is not None,
                            approval="STALE" if state.preview is not None else state.approval)
        self.panel.render(state)
        self.update_buttons()

    def update_buttons(self,*_):
        s = self.view.state
        ready = self.active and self.task_id is None and self.bridge.accepting
        fresh = ready and not self.needs_refresh and s is not None
        preview = s.preview if s else None
        self.buttons[Op.START].setEnabled(ready and s is None and not self.needs_refresh)
        self.buttons[Op.STATUS].setEnabled(ready)
        self.buttons[Op.PREVIEW].setEnabled(fresh and preview is None and bool(self.input.text()) and self.input.text()!=self.view.value)
        self.buttons[Op.APPLY].setEnabled(fresh and preview is not None and s.approval=="PENDING" and self.view.proposed is not None)
        self.buttons[Op.CANCEL].setEnabled(fresh and preview is not None)
        self.buttons[Op.UNDO].setEnabled(fresh and preview is None and s.can_undo)
        self.buttons[Op.REDO].setEnabled(fresh and preview is None and s.can_redo)
        self.buttons[Op.VALIDATE].setEnabled(fresh)
        self.input.setEnabled(fresh and preview is None)

    def request(self, op):
        self.update_buttons()
        if not self.buttons[op].isEnabled():
            return
        s = self.view.state
        kwargs = {}
        if op not in (Op.START,Op.STATUS):
            kwargs["generation"] = s.generation
        if op is Op.PREVIEW:
            kwargs["value"] = self.input.text()
        if op in (Op.APPLY,Op.CANCEL):
            kwargs["preview_id"] = s.preview.preview_id
        if op is Op.APPLY:
            message = self.t("임시 샘플에만 적용할까?\n","Apply to temporary sample only?\n")
            message += self.view.value + " → " + self.view.proposed
            if not confirm(self,self.t("변경 승인","Approve change"),message):
                return
            kwargs["confirmed"] = True
            # Modal may have processed events; exact worker checks are still required.
            if not self.bridge.accepting or self.needs_refresh or self.view.state != s:
                return
        try:
            self._foreign = False
            task = self.bridge.submit(ReadCommand(ReadOperation.WORKSPACE,workspace=WorkspaceIntent(op,**kwargs)))
            self.task_id = task.operation_id
            if op is Op.START:
                self.possibly_dirty = True
            self.message.setText(self.t("작업 진행 중","Task running"))
        except (ValueError,TypeError):
            self.message.setText(self.t("요청 거부","Request rejected"))
        self.update_buttons()

    def task_event(self,event):
        # submit emits QUEUED synchronously before task_id is assigned; only
        # foreign completions invalidate the previous projection.
        self.update_buttons()

    def completed(self,event,result):
        if event.task.operation_id != self.task_id:
            if self.view.state is not None:
                self.needs_refresh = True
            self.render()
            return
        self.task_id = None
        if result.status is ResultStatus.OK and isinstance(result.data,WorkspaceView):
            self.view = result.data
            self.possibly_dirty = self.view.state is not None and self.view.state.dirty
            self.needs_refresh = False
            self.message.setText(self.t("작업 완료 — 임시 메모리만","Task finished — volatile memory only"))
        else:
            self.needs_refresh = True
            self.message.setText(self.t("작업 실패 — 상태 갱신 필요","Task failed — refresh required"))
        self.render()

    def can_close(self):
        if not self.possibly_dirty and not self.copy_panel.possibly_dirty:
            return True
        return confirm(self,self.t("미저장 Workspace 초안","Unsaved Workspace drafts"),
            self.t("실제 저장은 차단되어 있어. 임시 변경을 버리고 종료할까?",
                   "Physical save is blocked. Discard temporary changes and exit?"))
