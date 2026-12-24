"""Project-local lexical editor on the existing Workspace route."""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QComboBox,QLineEdit,QPushButton
from dd_viewer.frontend.app.workspace_panel import WorkspaceStatusPanel
from dd_viewer.frontend.components.wrap_row import WrapRow
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton
from dd_viewer.frontend.components.state import DataState,present_status_badge,TaskProgress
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
        self.locate=None   # (copy path, language, key, occurrence) from the translation tool
        self.targets=QComboBox()
        self.tokens=QComboBox()
        self.input=QLineEdit()
        self.input.setMaxLength(256)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        self.state=WorkspaceStatusPanel(ui=shell.ui)
        layout=QVBoxLayout(self)
        for w in (self.note,self.targets,self.tokens,self.input):
            layout.addWidget(w)
        self.buttons={}
        row=WrapRow()
        for op in Op:
            b=ActionButton(role="primary" if op is Op.APPLY else "secondary" if op is Op.CANCEL else None)
            b.setObjectName("project_"+op.value.lower())
            b.clicked.connect(lambda checked=False,o=op:self.request(o))
            self.buttons[op]=b
            row.addWidget(b)
        layout.addLayout(row)
        self.task_progress=TaskProgress()
        layout.addWidget(self.task_progress)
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
        labels={Op.OPEN:"label.open_refresh_file",Op.PREVIEW:"action.preview",
            Op.APPLY:"label.approve_and_apply",Op.CANCEL:"common.cancel",
            Op.UNDO:"common.undo",Op.REDO:"common.redo",Op.VALIDATE:"label.validate_project"}
        for op,b in self.buttons.items():
            b.setText(self.shell.ui(labels[op]))
            b.setAccessibleName(b.text())
        self.input.setPlaceholderText(self.shell.ui("hint.exact_raw_token_json_strings_include_quotes"))
        self.targets.setAccessibleName(self.shell.ui("hint.project_copied_file"))
        self.tokens.setAccessibleName(self.shell.ui("hint.editable_value_token"))
        old=self.targets.blockSignals(True)
        try:
            for i in range(self.targets.count()):
                target=self.targets.itemData(i)
                self.targets.setItemText(i,self.target_text(target) if target is not None else self.shell.ui("field.select_project_file"))
        finally:self.targets.blockSignals(old)
        self.render()

    def show_route(self,active):
        self.active=active
        self.update_buttons()

    def target_text(self,t):
        return self.shell.ui("field.value_generation_value").format(draft_workspace_id=t.workspace_id,draft_generation=t.generation)+f" / {t.path} / {t.reason}"

    def offer(self,copy_view,*,auto=False):
        prev=self.targets.currentData()
        self.targets.blockSignals(True)
        self.targets.clear()
        self.targets.addItem(self.shell.ui("field.select_project_file"),None)
        # Successful copy result choices first, other draft files remain selectable.
        targets=list(copy_view.targets)
        keys={(t.workspace_id,t.file_id) for t in targets}
        for d in copy_view.drafts:
            for f in d.files:
                if (d.workspace_id,f.file_id) not in keys:
                    targets.append(ProjectTarget(d.workspace_id,d.generation,f.file_id,f.path,True,"inspect_exact_file"))
        for t in targets:
            self.targets.addItem(self.target_text(t),t)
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

    def open_located(self,workspace_id,path):
        """Open the copy of ``path`` in ``workspace_id`` (an existing draft) at the pending entry."""
        for i in range(1,self.targets.count()):
            t=self.targets.itemData(i)
            if t.workspace_id==workspace_id and t.path==path:
                self.targets.setCurrentIndex(i)
                self.request(Op.OPEN)
                return True
        return False

    def _auto_open(self):
        target,self._auto=self._auto,None
        if self.active and self.bridge.accepting and self.targets.currentData()==target and (self.view is None or self.view.target.workspace_id==target.workspace_id):
            self.request(Op.OPEN)

    def render(self):
        v=self.view
        text=self.shell.ui("status.workspace_internal_edit_viewer_domain_viewer_unavailable_original_and_")
        if self.stale:
            text+="\n"+self.shell.ui("label.historical_result_refresh_project_list_file")
        if v is not None:
            text+="\n"+v.target.path+" | "+self.shell.ui("field.value_generation_value").format(draft_workspace_id=v.target.workspace_id,draft_generation=v.state.generation)+" | "+v.target.reason
            if v.truncated:
                text+=" | "+self.shell.ui("label.partial_token_list")
            if v.proposed is not None:
                text+="\n"+v.proposed[0]+" → "+v.proposed[1]
        present_status_badge(self.note,text,state=DataState.STALE if self.stale and v is not None else DataState.PARTIAL if v is not None and v.truncated else None)
        previous_token=self.tokens.currentData()
        self.tokens.blockSignals(True)
        self.tokens.clear()
        if v is not None:
            for token in v.tokens:
                self.tokens.addItem(f"{token.start}:{token.end} | {token.raw}",token)
        if previous_token is not None:
            index=next((i for i in range(self.tokens.count()) if self.tokens.itemData(i)==previous_token),-1)
            if index>=0:self.tokens.setCurrentIndex(index)
        self.tokens.blockSignals(False)
        state=v.state if v else None
        if self.stale and state is not None:
            from dataclasses import replace
            state=replace(state,validation_stale=state.validation is not None,
                approval="STALE" if state.preview is not None else state.approval)
        self.state.render(state)
        self.update_buttons()

    def update_buttons(self,*_):
        self.task_progress.present_owned(self.bridge.active,self.task_id)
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
            message=self.shell.ui("status.physical_save_is_blocked_discard_the_entire_current_unregistered_draft")
            if not confirm(self,self.shell.ui("label.unsaved_project_switch_save_unavailable"),message):
                self.targets.setCurrentIndex(next((i for i in range(1,self.targets.count()) if
                    self.targets.itemData(i).workspace_id==v.target.workspace_id and self.targets.itemData(i).file_id==v.target.file_id),0))
                return
            if not self.bridge.accepting or self.view!=v or self.targets.currentData()!=target:
                return
            kw.update(discard_from=(v.target.workspace_id,v.state.generation),confirmed=True)
        if op is Op.OPEN and self.locate is not None and target.path==self.locate[0]:
            kw["locate"]=self.locate[1:]
            self.locate=None
        if op is Op.PREVIEW:
            kw.update(token=self.tokens.currentData(),fingerprint=v.fingerprint,replacement=self.input.text())
        if op in (Op.APPLY,Op.CANCEL):
            kw["preview_id"]=v.state.preview.preview_id
        if op is Op.APPLY:
            if not confirm(self,self.shell.ui("label.approve_project_change"),v.proposed[0]+" → "+v.proposed[1]):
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
