"""PLAN06-08 display foundation. Consumes redacted DTO only, not an effect API."""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPlainTextEdit, QPushButton
from PySide6.QtCore import Qt
from dd_viewer.shared.models.workspace_status import WorkspaceStatus

class WorkspaceStatusPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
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
        if state is None:
            self.summary.setText("Workspace: NOT_RUN | READ ONLY")
            self.details.clear()
            return
        if not isinstance(state, WorkspaceStatus):
            raise TypeError("redacted workspace status required")
        base = "uncommitted" if state.base_ref is None else str(state.base_ref.revision)
        tx = state.transaction.value if state.transaction else "NOT_RUN"
        self.summary.setText(f"Workspace {state.workspace_id} | Revision {base} | Draft {state.generation}\n"
            f"{'DIRTY' if state.dirty else 'CLEAN'} | READ ONLY / physical effects blocked | "
            f"Approval: {state.approval} | Transaction: {tx}\n"
            f"Recovery required: {state.recovery_required} | Recovery drafts: {state.recovery_count} | "
            f"Backups: {state.backup_count} | Undo: {state.can_undo} | Redo: {state.can_redo}")
        lines = []
        if state.preview is not None:
            lines.append("Change preview (approval must be rechecked)")
            lines.extend(f"{c.operation.value} {c.path}: {c.before_size} → {c.after_size} bytes" for c in state.preview.changes)
        report = state.validation
        if report is None:
            lines.append("Validation: NOT_RUN")
        else:
            lines.append("Validation: STALE (historical only)" if state.validation_stale else "Validation: candidate report")
            lines.append(f"Generation: {report.context.draft_generation} | Index revision: {report.context.index_revision}")
            lines.extend("SAVE_BLOCK: "+s for s in report.save_blockers)
            lines.extend("EXPORT_BLOCK: "+s for s in report.export_blockers)
            for row in report.results:
                evidence = ", ".join(e.digest for e in row.evidence)
                lines.append(f"{row.verification.value} | {row.spec.policy.value} | {row.spec.rule_id} | "
                             f"{row.spec.target} | {row.reason or '-'} | {evidence}")
        self.details.setPlainText("\n".join(lines))
