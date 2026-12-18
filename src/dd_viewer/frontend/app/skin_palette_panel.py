"""P02 original-slot observation and pending palette configuration. No policy guessing."""
from PySide6.QtCore import Qt,Signal
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QTableWidget,QTableWidgetItem,QPushButton,QAbstractItemView
from dd_viewer.shared.models.skin_palette import project_palette
from dd_viewer.shared.models.skin_slot_allocation import allocate_slots
from dd_viewer.shared.models.skin_slot_edit import start_manual
from dd_viewer.shared.models.skin_slot_inspection import inspect_manual

class SkinPalettePanel(QWidget):
    portrait_requested=Signal(object)
    def __init__(self):
        super().__init__()
        self.draft=None
        self.allocation=None
        self.manual=None
        self.inspection=None
        self.current=False
        self.visible_ids=frozenset()
        layout=QVBoxLayout(self)
        self.status=QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.table=QTableWidget(0,9)
        self.table.setHorizontalHeaderLabels(("Original","Planned","Candidate / source","Selected","Default observation","Protection","State","Lock","Conflicts"))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table,1)
        buttons=QHBoxLayout()
        self.portrait=QPushButton("Open original portrait")
        self.assign=QPushButton("Assign slot — policy required")
        self.swap=QPushButton("Exchange slots — policy required")
        self.auto=QPushButton("Auto assign — policy required")
        for w in (self.portrait,self.assign,self.swap,self.auto):buttons.addWidget(w)
        layout.addLayout(buttons)
        manual_buttons=QHBoxLayout()
        self.lock=QPushButton("Lock slot — policy required")
        self.unlock=QPushButton("Unlock slot — policy required")
        self.reset_one=QPushButton("Reset selected — policy required")
        self.reset_all=QPushButton("Reset hero — policy required")
        for w in (self.lock,self.unlock,self.reset_one,self.reset_all):manual_buttons.addWidget(w)
        layout.addLayout(manual_buttons)
        self.table.itemSelectionChanged.connect(self.update_buttons)
        self.portrait.clicked.connect(self.request_portrait)
        self.present(None,(),())
    def present(self,report,selected,visible):
        old=self.selected_id()
        self.draft=None
        self.allocation=None
        self.manual=None
        self.inspection=None
        self.visible_ids=frozenset(c.candidate_id for c in visible)
        self.table.setRowCount(0)
        if report is None:
            self.status.setText("No current palette context")
            self.update_buttons()
            return
        try:self.draft=project_palette(report,selected)
        except (ValueError,TypeError):
            self.status.setText("Palette context invalid; reload")
            self.update_buttons()
            return
        d=self.draft
        self.allocation=allocate_slots(d)
        self.manual=start_manual(d,self.allocation.intents)
        self.inspection=inspect_manual(self.manual)
        usage=self.inspection.usage
        by_id={r.candidate.candidate_id:r for r in self.inspection.rows}
        self.status.setText(f"{d.hero_ref.data_id} | {d.hero_ref.source_id} | r{d.index_revision} | policy UNKNOWN | observed default: {d.observed_default or 'UNKNOWN'} ({d.default_reason}; not engine default) | selected {usage.selected} | unassigned {usage.unassigned_selected} | unresolved {usage.unresolved_selected} | locked selected {usage.locked_selected}, unselected {usage.locked_unselected} | capacity / used / remaining UNKNOWN | check {self.inspection.status} | auto {self.allocation.status} | manual {self.manual.gate} | export BLOCKED")
        self.table.setRowCount(len(d.rows))
        for i,row in enumerate(d.rows):
            c=row.candidate
            claim=by_id[c.candidate_id]
            values=(c.original_slot,claim.requested_slot or "—",f"{c.relative_folder.rsplit('/',1)[-1]} | {c.source.source_type.value} | {c.source.mod_id or c.source.source_id}",
                "YES" if row.selected else "NO","OBSERVED_DEFAULT" if c.observed_default else "UNKNOWN",
                "UNKNOWN",row.assignment_status,"LOCKED" if claim.locked else "—", " / ".join(claim.issues) or "—")
            for j,value in enumerate(values):
                item=QTableWidgetItem(value)
                if j==0:item.setData(Qt.ItemDataRole.UserRole,c.candidate_id)
                item.setToolTip(f"{c.relative_folder} | {c.source.source_id}")
                self.table.setItem(i,j,item)
            if c.candidate_id==old:self.table.selectRow(i)
        self.update_buttons()
    def selected_id(self):
        i=self.table.currentRow()
        item=self.table.item(i,0) if i>=0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None
    def selected_candidate(self):
        if self.draft is None:return None
        cid=self.selected_id()
        return next((r.candidate for r in self.draft.rows if r.candidate.candidate_id==cid and r.current_scope and cid in self.visible_ids),None)
    def set_current(self,value):
        self.current=value
        self.update_buttons()
    def update_buttons(self):
        c=self.selected_candidate()
        self.table.setEnabled(self.current and self.draft is not None)
        self.portrait.setEnabled(self.current and c is not None and c.portrait_ref is not None)
        # Production has no verified policy provider. Never enable assignment
        # based on observed slots or a self-declared UI policy.
        self.assign.setEnabled(False)
        self.swap.setEnabled(False)
        self.auto.setEnabled(False)
        for w in (self.lock,self.unlock,self.reset_one,self.reset_all):w.setEnabled(False)
    def request_portrait(self):
        if self.portrait.isEnabled():self.portrait_requested.emit(self.selected_candidate())
