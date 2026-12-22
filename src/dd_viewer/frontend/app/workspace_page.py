"""Live P02 local sample page, existing single-flight worker, no backend imports."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton
from dd_viewer.frontend.app.workspace_panel import WorkspaceStatusPanel
from dd_viewer.frontend.app.workspace_copy_panel import WorkspaceCopyPanel
from dd_viewer.frontend.app.workspace_project_panel import WorkspaceProjectPanel
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton
from dd_viewer.frontend.components.state import DataState,present_status_badge,TaskProgress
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
                b = ActionButton(role="primary" if op is Op.APPLY else "secondary" if op is Op.CANCEL else None)
                b.setObjectName("workspace_"+op.value.lower())
                b.clicked.connect(lambda checked=False,o=op:self.request(o))
                self.buttons[op] = b
                row.addWidget(b)
            layout.addLayout(row)
        self.message = QLabel()
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.task_progress=TaskProgress()
        layout.addWidget(self.task_progress)
        self.panel = WorkspaceStatusPanel(ui=shell.ui)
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

    def edit_translation(self, source_id, path, language, key, occurrence):
        """Translation tool handoff: copy that string table (preview, user approves) or reuse an
        open copy, then open the editor at that entry. Never writes the source."""
        self.project_panel.locate=(path,language,key,occurrence)
        self.copy_panel.wanted=(source_id,path)
        self.copy_panel.request_list()

    def translate(self):
        self.note.setText(self.shell.ui("label.volatile_sample_only_no_real_workspace_registration_or_save_lost_on_ex"))
        self.input.setPlaceholderText(self.shell.ui("hint.change_sample_string"))
        self.input.setAccessibleName(self.input.placeholderText())
        labels = {Op.START:"status.create_temporary_sample",Op.STATUS:"status.refresh_status",
                  Op.VALIDATE:"common.validate",Op.PREVIEW:"action.preview",
                  Op.APPLY:"label.approve_and_apply",Op.CANCEL:"label.cancel_preview",
                  Op.UNDO:"common.undo",Op.REDO:"common.redo"}
        for op,b in self.buttons.items():
            b.setText(self.shell.ui(labels[op]))
            b.setAccessibleName(b.text())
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
            text = self.shell.ui("label.no_sample_created")
        else:
            text = self.shell.ui("label.current_sample_value") + v.value
            if v.proposed is not None:
                text += "\n" + self.shell.ui("label.preview.ebcffb5") + v.value + " → " + v.proposed
        if self.needs_refresh:
            text += "\n" + self.shell.ui("label.refresh_required_historical_results_only")
        present_status_badge(self.current,text,state=DataState.STALE if self.needs_refresh and v.state is not None else None)
        from dataclasses import replace
        state = v.state
        if state is not None and self.needs_refresh:
            state = replace(state, validation_stale=state.validation is not None,
                            approval="STALE" if state.preview is not None else state.approval)
        self.panel.render(state)
        self.update_buttons()

    def update_buttons(self,*_):
        self.task_progress.present_owned(self.bridge.active,self.task_id)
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
            message = self.shell.ui("label.apply_to_temporary_sample_only")
            message += self.view.value + " → " + self.view.proposed
            if not confirm(self,self.shell.ui("label.approve_change"),message):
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
            self.message.setText(self.shell.ui("label.task_running"))
        except (ValueError,TypeError):
            self.message.setText(self.shell.ui("status.request_rejected"))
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
            self.message.setText(self.shell.ui("label.task_finished_volatile_memory_only"))
        else:
            self.needs_refresh = True
            self.message.setText(self.shell.ui("error.task_failed_refresh_required"))
        self.render()

    def can_close(self):
        if not self.possibly_dirty and not self.copy_panel.possibly_dirty:
            return True
        return confirm(self,self.shell.ui("label.unsaved_workspace_drafts"),
            self.shell.ui("status.physical_save_is_blocked_discard_temporary_changes_and_exit"))
