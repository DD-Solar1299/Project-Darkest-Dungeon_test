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
from dd_viewer.shared.contracts.workspace_store import StoreIntent,StoreOperation as Store
from dd_viewer.shared.contracts.result import ResultStatus

class WorkspaceCopyPanel(QWidget):
    projects_changed=Signal(object,bool)
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.view=None
        self.wanted=None   # (source_id, path) from the translation tool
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
        # Saved copies: app data folder only; reopening makes a new volatile draft.
        saved_row=QHBoxLayout()
        self.save_button=ActionButton(role="primary")
        self.save_button.setObjectName("workspace_store_save")
        self.saved=QComboBox()
        self.saved.setObjectName("workspace_store_list")
        self.restore_button=ActionButton()
        self.restore_button.setObjectName("workspace_store_restore")
        self.delete_button=ActionButton(role="secondary")
        self.delete_button.setObjectName("workspace_store_delete")
        self.save_button.clicked.connect(lambda:self.store_request(Store.SAVE))
        self.restore_button.clicked.connect(lambda:self.store_request(Store.RESTORE))
        self.delete_button.clicked.connect(lambda:self.store_request(Store.DELETE))
        self.saved.currentIndexChanged.connect(self.update_buttons)
        self.projects.currentIndexChanged.connect(self.update_buttons)
        for w in (self.save_button,self.saved,self.restore_button,self.delete_button):
            saved_row.addWidget(w)
        layout.addLayout(saved_row)
        self.saved_note=QLabel()
        self.saved_note.setWordWrap(True)
        layout.addWidget(self.saved_note)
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
        for b,key in ((self.save_button,"alpha.workspace.save_copy"),(self.restore_button,"alpha.workspace.open_saved"),(self.delete_button,"alpha.workspace.delete_saved")):
            b.setText(self.shell.ui(key))
            b.setAccessibleName(b.text())
        self.saved.setAccessibleName(self.shell.ui("alpha.workspace.saved_copies"))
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
        self.render_saved()
        self.update_buttons()

    def render_saved(self):
        v=self.view
        current=self.saved.currentData()
        self.saved.blockSignals(True)
        self.saved.clear()
        notes=[self.shell.ui("alpha.workspace.saved_copies")]
        if v is not None:
            for row in v.saved:
                if not row.opened:
                    self.saved.addItem(self.shell.ui("alpha.workspace.saved_row").format(paths=", ".join(row.paths),
                        generation=row.generation,saved_at=row.saved_at),row.workspace_id)
            if not v.saves_persistent:
                notes.append(self.shell.ui("alpha.workspace.saved_memory_only"))
            if v.save_load_errors:
                notes.append(self.shell.ui("alpha.workspace.saved_load_errors").format(count=v.save_load_errors))
        if self.saved.count()==0:
            self.saved.addItem(self.shell.ui("alpha.workspace.no_saved"),None)
        self.saved.setCurrentIndex(max(0,self.saved.findData(current)))
        self.saved.blockSignals(False)
        self.saved_note.setText(" · ".join(notes))

    def store_request(self,op):
        self.update_buttons()
        button={Store.SAVE:self.save_button,Store.RESTORE:self.restore_button,Store.DELETE:self.delete_button}[op]
        if not button.isEnabled():
            return
        if op is Store.SAVE:
            target=self.projects.currentData()
            if not confirm(self,self.shell.ui("alpha.workspace.save_copy"),self.shell.ui("alpha.workspace.save_confirm")):
                return
            kwargs=dict(workspace_id=target[0],generation=target[1],confirmed=True)
        else:
            ws=self.saved.currentData()
            if op is Store.DELETE and not confirm(self,self.shell.ui("alpha.workspace.delete_saved"),self.shell.ui("alpha.workspace.delete_confirm")):
                return
            kwargs=dict(workspace_id=ws,confirmed=op is Store.DELETE)
        if not self.bridge.accepting or self.task_id is not None:
            return
        try:
            task=self.bridge.submit(ReadCommand(ReadOperation.WORKSPACE,workspace=StoreIntent(op,**kwargs)))
            self.task_id=task.operation_id
        except (ValueError,TypeError):
            self.stale=True
            self.render()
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
        self.save_button.setEnabled(fresh and pending is None and self.projects.currentData() is not None)
        has_saved=self.saved.currentData() is not None
        self.saved.setEnabled(fresh and has_saved)
        self.restore_button.setEnabled(fresh and has_saved and pending is None)
        self.delete_button.setEnabled(fresh and has_saved)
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

    def request_list(self):
        self.update_buttons()
        if self.buttons[Op.LIST].isEnabled():
            self.request(Op.LIST)
            return True
        return False

    def _follow_wanted(self):
        """After a list: reuse an open copy of the wanted file, else select it and preview a copy."""
        source_id,path=self.wanted
        self.wanted=None
        for d in self.view.drafts:
            for f in d.files:
                if f.source is not None and f.source.source_id==source_id and f.source_path==path:
                    self.projects_changed.emit(self.view,False)
                    if self.shell.workspace_page.project_panel.open_located(d.workspace_id,f.path):
                        return
        for i in range(self.sources.count()):
            item=self.sources.item(i)
            row=next((r for r in self.view.sources if r.selection_id==item.data(Qt.ItemDataRole.UserRole)),None)
            if row is not None and row.source.source_id==source_id and row.path==path:
                self.sources.clearSelection()
                item.setSelected(True)
                self.sources.scrollToItem(item)
                self.projects.setCurrentIndex(0)
                self.request(Op.PREVIEW)   # the user still approves the copy
                return
        self.details.appendPlainText(self.shell.ui("alpha.workspace.translation_file_not_found").format(path=path))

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
            self.projects_changed.emit(self.view,self.view.outcome in ('STAGED','PARTIAL','RESTORED'))
        else:
            self.stale=True
            self.wanted=None
        self.render()
        if self.wanted is not None and self.view is not None and not self.stale and self.view.outcome!="PREVIEW":
            self._follow_wanted()
