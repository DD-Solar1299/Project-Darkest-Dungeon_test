"""Data Files > Export Mod screen (data.export, requirement 1 Export).

Lists saved Workspace copies, runs the final check and writes the copy to a new folder under
the app data ``exports`` folder (never a game, mod or Save folder). All work goes through the
TaskBridge as StoreIntent LIST / EXPORT; this screen holds no file logic of its own.
"""
from dataclasses import replace
from pathlib import Path
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QPlainTextEdit,QFileDialog
from dd_viewer.frontend.app.br_compat_bar import report_content
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,SelectField,label as plain_label
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.contracts.workspace_copy import CopyProjectsView
from dd_viewer.shared.contracts.workspace_store import StoreIntent,StoreOperation as Store

ROUTE="data.export"


class ExportPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.setObjectName("exportPanel")
        self.shell,self.bridge=shell,bridge
        self.view=None
        self.task_id=None
        self.folder=None
        self.destination=None   # None = app data exports folder
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.notice=plain_label("")
        self.notice.setWordWrap(True)
        root.addWidget(self.notice)
        row=QHBoxLayout()
        self.saved=SelectField()
        self.saved.setObjectName("exportSaved")
        self.refresh_button=ActionButton()
        self.refresh_button.setObjectName("exportRefresh")
        self.export_button=ActionButton(role="primary")
        self.export_button.setObjectName("exportRun")
        self.open_button=ActionButton()
        self.open_button.setObjectName("exportOpenFolder")
        for w in (self.saved,self.refresh_button,self.export_button,self.open_button):
            row.addWidget(w)
        root.addLayout(row)
        target=QHBoxLayout()
        self.destination_label=plain_label("")
        self.destination_label.setWordWrap(True)
        self.pick_button=ActionButton()
        self.pick_button.setObjectName("exportPickFolder")
        self.default_button=ActionButton(role="secondary")
        self.default_button.setObjectName("exportDefaultFolder")
        target.addWidget(self.destination_label,1)
        target.addWidget(self.pick_button)
        target.addWidget(self.default_button)
        root.addLayout(target)
        self.status=plain_label("")
        self.status.setWordWrap(True)
        root.addWidget(self.status)
        self.details=QPlainTextEdit()
        self.details.setReadOnly(True)
        root.addWidget(self.details,1)
        self.refresh_button.clicked.connect(self.refresh)
        self.export_button.clicked.connect(self.run_export)
        self.open_button.clicked.connect(self.open_folder)
        self.pick_button.clicked.connect(self.pick_folder)
        self.default_button.clicked.connect(self.default_folder)
        self.saved.currentIndexChanged.connect(self.update_buttons)
        self.saved.currentIndexChanged.connect(self.report)
        if bridge is not None:
            bridge.completed.connect(self.completed)
            bridge.event.connect(self.update_buttons)
        self.hide()
        self.translate()

    def ui(self,key):
        return self.shell.ui(key)

    def translate(self):
        self.notice.setText(self.ui("alpha.export.notice"))
        for b,key in ((self.refresh_button,"alpha.export.refresh"),(self.export_button,"alpha.export.run"),
                (self.open_button,"alpha.export.open_folder"),(self.pick_button,"alpha.export.pick_folder"),
                (self.default_button,"alpha.export.default_folder")):
            b.setText(self.ui(key))
            b.setAccessibleName(b.text())
        self.saved.setAccessibleName(self.ui("alpha.workspace.saved_copies"))
        self.render()

    def show_route(self,route):
        visible=route==ROUTE
        self.setVisible(visible)
        if visible and self.view is None and self.task_id is None:
            self.refresh()
        self.update_buttons()

    def report(self,*_):
        """The chosen copy is what the Black Reliquary notice above this screen talks about."""
        chosen=self.saved.currentData()
        report_content(self.shell,saved=str(chosen) if chosen is not None else None,page=ROUTE)

    def submit(self,intent):
        if self.bridge is None or not self.bridge.accepting or self.task_id is not None:
            return False
        try:
            self.task_id=self.bridge.submit(ReadCommand(ReadOperation.WORKSPACE,workspace=intent)).operation_id
        except (ValueError,TypeError):
            self.status.setText(self.ui("status.task_request_rejected"))
            return False
        self.update_buttons()
        return True

    def refresh(self):
        self.submit(StoreIntent(Store.LIST))

    def run_export(self):
        ws=self.saved.currentData()
        if ws is None or not confirm(self,self.ui("alpha.export.run"),self.ui("alpha.export.confirm")):
            return
        self.submit(StoreIntent(Store.EXPORT,workspace_id=ws,confirmed=True,destination=self.destination))

    def pick_folder(self):
        folder=QFileDialog.getExistingDirectory(self,self.ui("alpha.export.pick_folder"),self.destination or "")
        if folder:
            # The worker re-checks the folder (game, original mod, Save folders are refused).
            self.destination=folder
            self.render()

    def default_folder(self):
        self.destination=None
        self.render()

    def open_folder(self):
        if self.folder:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder))

    def render(self):
        current=self.saved.currentData()
        self.saved.blockSignals(True)
        self.saved.clear()
        for row in (self.view.saved if self.view else ()):
            self.saved.addItem(self.ui("alpha.workspace.saved_row").format(paths=", ".join(row.paths),
                generation=row.generation,saved_at=row.saved_at),row.workspace_id)
        if self.saved.count()==0:
            self.saved.addItem(self.ui("alpha.workspace.no_saved"),None)
        self.saved.setCurrentIndex(max(0,self.saved.findData(current)))
        self.saved.blockSignals(False)
        self.report()
        self.destination_label.setText(self.ui("alpha.export.destination").format(
            folder=self.destination or self.ui("alpha.export.app_data_folder")))
        receipt=self.view.export if self.view else None
        lines=[]
        if receipt is not None:
            if receipt.folder:
                self.status.setText(self.ui("alpha.export.done").format(count=len(receipt.files)))
                lines.append(receipt.folder)
                lines.extend("  "+p for p in receipt.files)
                if receipt.loc2_skipped:
                    lines.append(self.ui("alpha.export.loc2_note").format(count=len(receipt.loc2_skipped)))
                    lines.extend(f"  {path} | {reason}" for path,reason in receipt.loc2_skipped)
            else:
                self.status.setText(self.ui("alpha.export.blocked"))
                lines.extend(f"{path} | {reason}" for path,reason in receipt.blocked)
        self.details.setPlainText("\n".join(lines))
        self.update_buttons()

    def update_buttons(self,*_):
        idle=self.bridge is not None and self.bridge.accepting and self.task_id is None
        self.refresh_button.setEnabled(idle)
        self.export_button.setEnabled(idle and self.saved.currentData() is not None)
        self.pick_button.setEnabled(idle)
        self.default_button.setEnabled(idle and self.destination is not None)
        self.open_button.setEnabled(bool(self.folder) and Path(self.folder).is_dir())

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            return
        self.task_id=None
        if result.status is ResultStatus.OK and isinstance(result.data,CopyProjectsView):
            self.view=result.data
            if result.data.export is not None and result.data.export.folder:
                self.folder=result.data.export.folder
            if result.data.outcome=="SAVES_LISTED":
                self.status.setText("" if result.data.saved else self.ui("alpha.export.save_first"))
        else:
            if self.view is not None:
                self.view=replace(self.view,export=None)   # keep the error visible, not the old receipt
            error=result.errors[0] if result.errors else None
            # A refused picked folder comes back as access denied.
            if error is not None and error.message_key=="session.access_denied" and self.destination:
                self.status.setText(self.ui("alpha.export.folder_refused"))
            else:
                self.status.setText(self.ui(error.message_key if error else "status.task_request_rejected"))
        self.render()
