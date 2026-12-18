"""Project-local lexical editor on the existing Workspace route."""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QLineEdit,QPushButton
from dd_viewer.frontend.app.workspace_panel import WorkspaceStatusPanel
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.workspace_project import ProjectIntent,ProjectOperation as Op,ProjectEditView,ProjectTarget
from dd_viewer.shared.contracts.result import ResultStatus

class WorkspaceProjectPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.active=False
        self.stale=False
        self.task_id=None
        self.view=None
        self._auto=None
        self.targets=QComboBox()
        self.tokens=QComboBox()
        self.input=QLineEdit()
        self.input.setMaxLength(256)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        self.state=WorkspaceStatusPanel()
        layout=QVBoxLayout(self)
        for w in (self.note,self.targets,self.tokens,self.input):
            layout.addWidget(w)
        self.buttons={}
        row=QHBoxLayout()
        for op in Op:
            b=QPushButton()
            b.setObjectName("project_"+op.value.lower())
            b.clicked.connect(lambda checked=False,o=op:self.request(o))
            self.buttons[op]=b
            row.addWidget(b)
        layout.addLayout(row)
        layout.addWidget(self.state)
        self.targets.currentIndexChanged.connect(self.update_buttons)
        self.tokens.currentIndexChanged.connect(self.update_buttons)
        self.input.textChanged.connect(self.update_buttons)
        bridge.event.connect(self.update_buttons)
        bridge.completed.connect(self.completed)
        self.translate()

    def t(self,ko,en):
        return self.shell.tr_pair(ko,en)

    def translate(self):
        labels={Op.OPEN:("파일 열기 / 갱신","Open / refresh file"),Op.PREVIEW:("변경 미리보기","Preview"),
            Op.APPLY:("승인 및 적용","Approve and apply"),Op.CANCEL:("취소","Cancel"),
            Op.UNDO:("Undo","Undo"),Op.REDO:("Redo","Redo"),Op.VALIDATE:("프로젝트 검증","Validate project")}
        for op,b in self.buttons.items():
            b.setText(self.t(*labels[op]))
        self.input.setPlaceholderText(self.t("정확한 토큰 원문 (JSON 문자열은 따옴표 포함)","Exact raw token (JSON strings include quotes)"))
        self.targets.setAccessibleName(self.t("프로젝트 복사 파일","Project copied file"))
        self.tokens.setAccessibleName(self.t("편집 가능한 값 토큰","Editable value token"))
        self.render()

    def show_route(self,active):
        self.active=active
        self.update_buttons()

    def offer(self,copy_view,*,auto=False):
        prev=self.targets.currentData()
        self.targets.blockSignals(True)
        self.targets.clear()
        self.targets.addItem(self.t("프로젝트 파일 선택","Select project file"),None)
        # Successful copy result choices first, other draft files remain selectable.
        targets=list(copy_view.targets)
        keys={(t.workspace_id,t.file_id) for t in targets}
        for d in copy_view.drafts:
            for f in d.files:
                if (d.workspace_id,f.file_id) not in keys:
                    targets.append(ProjectTarget(d.workspace_id,d.generation,f.file_id,f.path,True,"inspect_exact_file"))
        for t in targets:
            self.targets.addItem(f"{t.workspace_id} / {t.path} / gen {t.generation} / {t.reason}",t)
        idx=next((i for i in range(1,self.targets.count()) if prev is not None and
            (self.targets.itemData(i).workspace_id,self.targets.itemData(i).file_id)==(prev.workspace_id,prev.file_id)),0)
        self.targets.setCurrentIndex(idx)
        self.targets.blockSignals(False)
        supported=[t for t in copy_view.targets if t.supported]
        if auto and self.active and len(supported)==1 and (self.view is None or self.view.target.workspace_id==supported[0].workspace_id):
            target=supported[0]
            self.targets.setCurrentIndex(next(i for i in range(1,self.targets.count()) if self.targets.itemData(i)==target))
            self._auto=target
            QTimer.singleShot(0,self._auto_open)
        self.render()

    def _auto_open(self):
        target,self._auto=self._auto,None
        if self.active and self.bridge.accepting and self.targets.currentData()==target and (self.view is None or self.view.target.workspace_id==target.workspace_id):
            self.request(Op.OPEN)

    def render(self):
        v=self.view
        text=self.t("Workspace 내부 편집 Viewer · 전용 Viewer 연결 미지원 · 원본/물리 저장 차단",
                    "Workspace internal edit viewer · domain Viewer unavailable · original and physical save blocked")
        if self.stale:
            text+="\n"+self.t("이전 결과 — 프로젝트 목록/파일 갱신 필요","Historical result — refresh project list/file")
        if v is not None:
            text+=f"\n{v.target.path} | {v.target.workspace_id} | gen {v.state.generation} | {v.target.reason}"
            if v.truncated:
                text+=" | "+self.t("일부 토큰","Partial token list")
            if v.proposed is not None:
                text+="\n"+v.proposed[0]+" → "+v.proposed[1]
        self.note.setText(text)
        self.tokens.blockSignals(True)
        self.tokens.clear()
        if v is not None:
            for token in v.tokens:
                self.tokens.addItem(f"{token.start}:{token.end} | {token.raw}",token)
        self.tokens.blockSignals(False)
        state=v.state if v else None
        if self.stale and state is not None:
            from dataclasses import replace
            state=replace(state,validation_stale=state.validation is not None,
                approval="STALE" if state.preview is not None else state.approval)
        self.state.render(state)
        self.update_buttons()

    def update_buttons(self,*_):
        v=self.view
        ready=self.active and self.task_id is None and self.bridge.accepting
        selected=self.targets.currentData()
        same=selected is not None and v is not None and (selected.workspace_id,selected.file_id)==(v.target.workspace_id,v.target.file_id)
        fresh=ready and not self.stale and same
        pending=v.state.preview if v else None
        self.buttons[Op.OPEN].setEnabled(ready and selected is not None and (pending is None or self.stale))
        self.buttons[Op.PREVIEW].setEnabled(fresh and pending is None and self.tokens.currentData() is not None and bool(self.input.text()))
        self.buttons[Op.APPLY].setEnabled(fresh and pending is not None and v.state.approval=="PENDING" and v.proposed is not None)
        self.buttons[Op.CANCEL].setEnabled(fresh and pending is not None)
        self.buttons[Op.UNDO].setEnabled(fresh and pending is None and v.state.can_undo)
        self.buttons[Op.REDO].setEnabled(fresh and pending is None and v.state.can_redo)
        self.buttons[Op.VALIDATE].setEnabled(fresh)
        self.targets.setEnabled(ready and (pending is None or self.stale))
        self.tokens.setEnabled(fresh and pending is None)
        self.input.setEnabled(fresh and pending is None)

    def request(self,op):
        self.update_buttons()
        if not self.buttons[op].isEnabled():
            return
        v=self.view
        target=self.targets.currentData() if op is Op.OPEN else v.target
        kw={}
        if op is Op.OPEN and v is not None and target.workspace_id!=v.target.workspace_id:
            if v.state.preview is not None:
                return
            # Save is unavailable until A01. No implicit discard on selection.
            message=self.t("실제 저장은 차단되어 있어. 현재 미등록 초안 전체와 편집 이력을 폐기하고 다른 프로젝트를 열까?",
                           "Physical save is blocked. Discard the entire current unregistered draft and edit history, then switch projects?")
            if not confirm(self,self.t("미저장 프로젝트 전환 (저장 불가)","Unsaved project switch (save unavailable)"),message):
                self.targets.setCurrentIndex(next((i for i in range(1,self.targets.count()) if
                    self.targets.itemData(i).workspace_id==v.target.workspace_id and self.targets.itemData(i).file_id==v.target.file_id),0))
                return
            if not self.bridge.accepting or self.view!=v or self.targets.currentData()!=target:
                return
            kw.update(discard_from=(v.target.workspace_id,v.state.generation),confirmed=True)
        if op is Op.PREVIEW:
            kw.update(token=self.tokens.currentData(),fingerprint=v.fingerprint,replacement=self.input.text())
        if op in (Op.APPLY,Op.CANCEL):
            kw["preview_id"]=v.state.preview.preview_id
        if op is Op.APPLY:
            if not confirm(self,self.t("프로젝트 변경 승인","Approve project change"),v.proposed[0]+" → "+v.proposed[1]):
                return
            if not self.bridge.accepting or self.stale or self.view!=v:
                return
            kw["confirmed"]=True
        try:
            task=self.bridge.submit(ReadCommand(ReadOperation.WORKSPACE,workspace=ProjectIntent(op,
                target.workspace_id,target.generation,target.file_id,**kw)))
            self.task_id=task.operation_id
        except (ValueError,TypeError):
            self.stale=True
        self.update_buttons()

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.view is not None:
                self.stale=True
            self.render()
            return
        self.task_id=None
        if result.status is ResultStatus.OK and isinstance(result.data,ProjectEditView):
            self.view=result.data
            self.stale=False
            # Update every target in this project's list to its current generation.
            from dataclasses import replace
            if self.view.discarded_workspace is not None:
                for i in range(self.targets.count()-1,0,-1):
                    if self.targets.itemData(i).workspace_id==self.view.discarded_workspace:
                        self.targets.removeItem(i)
            for i in range(1,self.targets.count()):
                t=self.targets.itemData(i)
                if t.workspace_id==self.view.target.workspace_id:
                    self.targets.setItemData(i,replace(t,generation=self.view.state.generation))
        else:
            self.stale=True
        self.render()
