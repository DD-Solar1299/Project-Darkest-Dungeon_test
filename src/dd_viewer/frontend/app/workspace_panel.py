"""PLAN06-08 display foundation. Consumes redacted DTO only, not an effect API."""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPlainTextEdit, QPushButton
from PySide6.QtCore import Qt
from dd_viewer.shared.models.workspace_status import WorkspaceStatus
from dd_viewer.frontend.ui_language import ui_text

class WorkspaceStatusPanel(QWidget):
    def __init__(self, parent=None,ui=None):
        super().__init__(parent)
        self.ui=ui or (lambda key:ui_text("en",key))
        layout = QVBoxLayout(self)
        self.summary = QLabel()
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details)
        self.save_button = QPushButton("Save / 저장")
        self.export_button = QPushButton("Export / 내보내기")
        self.restore_button = QPushButton("Restore / 복구")
        for button in (self.save_button, self.export_button, self.restore_button):
            button.setEnabled(False)
            button.setToolTip("A01 / physical safety not verified")
            layout.addWidget(button)
        self.render(None)

    def render(self, state):
        ui=self.ui
        for button,key in ((self.save_button,"common.save"),(self.export_button,"common.export"),(self.restore_button,"alpha.workspace.restore")):
            button.setText(ui(key))
            button.setToolTip(ui("hint.a01_physical_safety_not_verified"))
        if state is None:
            self.summary.setText(ui("label.workspace_not_run_read_only"))
            self.details.clear()
            return
        if not isinstance(state, WorkspaceStatus):
            raise TypeError("redacted workspace status required")
        base = ui("alpha.workspace.uncommitted") if state.base_ref is None else str(state.base_ref.revision)
        tx = state.transaction.value if state.transaction else "NOT_RUN"
        self.summary.setText(ui("label.workspace_value_revision_value_draft_value").format(state_workspace_id=state.workspace_id,base=base,state_generation=state.generation)
            +ui("status.value_read_only_physical_effects_blocked").format(value_1="DIRTY" if state.dirty else "CLEAN")
            +ui("label.approval_value_transaction_value").format(state_approval=state.approval,tx=tx)
            +ui("label.recovery_required_value_recovery_drafts_value").format(state_recovery_required=state.recovery_required,state_recovery_count=state.recovery_count)
            +ui("label.backups_value_undo_value_redo_value").format(state_backup_count=state.backup_count,state_can_undo=state.can_undo,state_can_redo=state.can_redo))
        lines = []
        if state.preview is not None:
            lines.append(ui("label.change_preview_approval_must_be_rechecked"))
            lines.extend(ui("label.value_value_value_value_bytes.6b8f86d9").format(operation_value=c.operation.value,c_path=c.path,c_before_size=c.before_size,c_after_size=c.after_size) for c in state.preview.changes)
        report = state.validation
        if report is None:
            lines.append(ui("label.validation_not_run"))
        else:
            lines.append(ui("status.validation_stale_historical_only" if state.validation_stale else "label.validation_candidate_report"))
            lines.append(ui("field.generation_value_index_revision_value").format(context_draft_generation=report.context.draft_generation,context_index_revision=report.context.index_revision))
            lines.extend(ui("label.save_block")+s for s in report.save_blockers)
            lines.extend(ui("label.export_block")+s for s in report.export_blockers)
            for row in report.results:
                evidence = ", ".join(e.digest for e in row.evidence)
                lines.append(f"{row.verification.value} | {row.spec.policy.value} | {row.spec.rule_id} | "
                             f"{row.spec.target} | {row.reason or '-'} | {evidence}")
        self.details.setPlainText("\n".join(lines))
