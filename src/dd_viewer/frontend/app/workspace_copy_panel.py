"""Live project list and registered-copy intent UI; no direct storage access."""
from PySide6.QtCore import Qt,Signal
from dataclasses import replace
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QListWidget,QListWidgetItem,QAbstractItemView,QComboBox,QPlainTextEdit)
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,ReadOnlyText
from dd_viewer.frontend.components.state import DataState,present_status_badge,TaskProgress
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.workspace_copy import CopyIntent,CopyOperation as Op,CopyProjectsView
from dd_viewer.shared.contracts.result import ResultStatus

class WorkspaceCopyPanel(QWidget):
    projects_changed=Signal(object,bool)
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.view=None
        self.task_id=None
        self.active=False
        self.stale=True
        self.possibly_dirty=False
        layout=QVBoxLayout(self)
        self.heading=QLabel()
        self.heading.setWordWrap(True)
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.heading)
        self.task_progress=TaskProgress()
        layout.addWidget(self.task_progress)
        self.projects=QComboBox()
        layout.addWidget(self.projects)
        self.sources=QListWidget()
        self.sources.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        layout.addWidget(self.sources)
        row=QHBoxLayout()
        self.buttons={}
        for op in Op:
            button=ActionButton(role="primary" if op is Op.APPLY else "secondary" if op is Op.CANCEL else None)
            button.setObjectName("workspace_copy_"+op.value.lower())
            button.clicked.connect(lambda checked=False,o=op:self.request(o))
            self.buttons[op]=button
            row.addWidget(button)
        layout.addLayout(row)
        self.details=ReadOnlyText()
        layout.addWidget(self.details)
        self.sources.itemSelectionChanged.connect(self.update_buttons)
        bridge.event.connect(self.update_buttons)
        bridge.completed.connect(self.completed)
        self.translate()

    def t(self,ko,en):
        return self.shell.tr_pair(ko,en)

    def translate(self):
        labels={Op.LIST:"label.refresh_lists",Op.PREVIEW:"label.preview_copy",
            Op.APPLY:"label.approve_and_stage",Op.CANCEL:"common.cancel",Op.IMPORT_STATUS:"status.import_status"}
        for op,b in self.buttons.items():
            b.setText(self.shell.ui(labels[op]))
            b.setAccessibleName(b.text())
        self.projects.setAccessibleName(self.shell.ui("hint.target_workspace_draft"))
        self.sources.setAccessibleName(self.shell.ui("hint.indexed_text_files_from_registered_sources"))
        self.render()

    def show_route(self,active):
        self.active=active
        self.update_buttons()

    def render(self):
        v=self.view
        msg=self.shell.ui("label.projects_copy_import_registered_projects_separate_from_unsaved_drafts")
        if self.stale:
            msg+="\n"+self.shell.ui("label.refresh_required")
        if v is not None:
            msg+=self.shell.ui("field.registered_value_drafts_value_index_value").format(v_registered_count=len(v.registered),v_drafts_count=len(v.drafts),v_index_revision=v.index_revision)
            if v.truncated:
                msg+=" | "+self.shell.ui("label.partial_list_250_limit")
        present_status_badge(self.heading,msg,state=DataState.STALE if self.stale and v is not None else DataState.PARTIAL if v is not None and v.truncated else None)
        target=self.projects.currentData()
        selected={item.data(Qt.ItemDataRole.UserRole) for item in self.sources.selectedItems()}
        self.projects.blockSignals(True)
        self.sources.blockSignals(True)
        self.projects.clear()
        self.projects.addItem(self.shell.ui("field.new_unregistered_draft"),None)
        self.sources.clear()
        lines=[self.shell.ui("status.external_import_a01_unverified_archive_creation_ro_registration_blocke")]
        if v is not None:
            for d in v.drafts:
                self.projects.addItem(self.shell.ui("field.value_draft_value_dirty_value_files").format(d_workspace_id=d.workspace_id,d_generation=d.generation,d_files_count=len(d.files)),(d.workspace_id,d.generation))
                if d.editing_opened:
                    lines.append(self.shell.ui("label.value_editor_opened_cancel_edit_preview_before_append").format(d_workspace_id=d.workspace_id))
                lines.append(self.shell.ui("field.unregistered_draft_value_generation_value").format(d_workspace_id=d.workspace_id,d_generation=d.generation))
                lines.extend(f"  {f.path} ← "+(f"{f.source.source_type.value}/{f.source.source_id}/{f.source_path}" if f.source else self.shell.ui("alpha.workspace.internal_config"))+f" [{f.fingerprint.digest}]" for f in d.files)
            for ref in v.registered:
                lines.append(self.shell.ui("field.registered_value_revision_value").format(ref_workspace_id=ref.workspace_id,ref_revision=ref.revision))
            for source in v.sources:
                item=QListWidgetItem(self.shell.ui("label.value_value_value_value_bytes").format(source_type_value=source.source.source_type.value,source_source_id=source.source.source_id,source_path=source.path,source_size=source.size))
                item.setData(Qt.ItemDataRole.UserRole,source.selection_id)
                self.sources.addItem(item)
                item.setSelected(source.selection_id in selected)
            lines.append(v.outcome)
            lines.extend(f"{r.status} | {r.source_id} | {r.path} | {r.reason}" for r in v.results)
        idx=self.projects.findData(target)
        self.projects.setCurrentIndex(max(0,idx))
        self.projects.blockSignals(False)
        self.sources.blockSignals(False)
        self.details.setPlainText("\n".join(lines))
        self.update_buttons()

    def update_buttons(self,*_):
        self.task_progress.present_owned(self.bridge.active,self.task_id)
        ready=self.active and self.task_id is None and self.bridge.accepting
        fresh=ready and not self.stale and self.view is not None
        pending=self.view.plan_id if self.view else None
        count=len(self.sources.selectedItems())
        self.buttons[Op.LIST].setEnabled(ready)
        self.buttons[Op.IMPORT_STATUS].setEnabled(ready and pending is None)
        self.buttons[Op.PREVIEW].setEnabled(fresh and pending is None and 0<count<=16)
        self.buttons[Op.APPLY].setEnabled(fresh and pending is not None and any(r.status=="READY" for r in self.view.results))
        self.buttons[Op.CANCEL].setEnabled(fresh and pending is not None)
        self.projects.setEnabled(fresh and pending is None)
        self.sources.setEnabled(fresh and pending is None)

    def request(self,op):
        self.update_buttons()
        if not self.buttons[op].isEnabled():
            return
        kwargs={}
        if op is Op.PREVIEW:
            kwargs["selections"]=tuple(i.data(Qt.ItemDataRole.UserRole) for i in self.sources.selectedItems())
            target=self.projects.currentData()
            if target is not None:
                kwargs["target_id"],kwargs["target_generation"]=target
        if op in (Op.APPLY,Op.CANCEL):
            kwargs["plan_id"]=self.view.plan_id
        if op is Op.APPLY:
            before=self.view
            message=self.shell.ui("label.copy_selected_files_into_an_unregistered_memory_draft_only_conflicts_a")
            message+="\n".join(f"{r.status} | {r.path}" for r in before.results)
            if not confirm(self,self.shell.ui("label.approve_copy"),message):
                return
            if not self.bridge.accepting or self.stale or self.view!=before:
                return
            kwargs["confirmed"]=True
        try:
            task=self.bridge.submit(ReadCommand(ReadOperation.WORKSPACE,workspace=CopyIntent(op,**kwargs)))
            self.task_id=task.operation_id
            if op is Op.APPLY:
                self.possibly_dirty=True
        except (ValueError,TypeError):
            self.stale=True
            self.render()
        self.update_buttons()

    def adopt_hero_copy(self,result):
        # Card and Workspace share the same worker. Never reset dirty state
        # from an uncertain failed apply; refresh generic inventory explicitly.
        if result.status is ResultStatus.OK and isinstance(result.data,CopyProjectsView):
            self.view=replace(result.data,sources=(),plan_id=None)
            self.possibly_dirty=any(d.dirty for d in self.view.drafts)
            self.projects_changed.emit(self.view,False)
        self.stale=True
        self.render()

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.view is not None:
                self.stale=True
            self.render()
            return
        self.task_id=None
        if result.status is ResultStatus.OK and isinstance(result.data,CopyProjectsView):
            self.view=result.data
            self.stale=False
            self.possibly_dirty=any(d.dirty for d in self.view.drafts)
            self.projects_changed.emit(self.view,self.view.outcome in ('STAGED','PARTIAL'))
        else:
            self.stale=True
        self.render()
