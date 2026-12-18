"""P02 FX provider session selection from the existing A06 scan."""
from PySide6.QtCore import Qt,Signal
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QListWidget,QListWidgetItem,QPlainTextEdit,QPushButton,QSpinBox,QHBoxLayout
from dd_viewer.shared.models.skin_fx import discover_fx,FxSelection,set_fx_enabled
from dd_viewer.shared.models.skin_fx_priority import FxPriority,set_priority,resolve_fx_priority,MAX_PRIORITY
from dd_viewer.shared.models.skin_fx_sets import inspect_fx_sets

class SkinFxPanel(QWidget):
    projection_changed=Signal()
    def __init__(self):
        super().__init__()
        self.selection=None
        self.priority=None
        self.priority_result=None
        self.set_inspection=None
        self.current=False
        self.notice=""
        layout=QVBoxLayout(self)
        self.status=QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.providers=QListWidget()
        layout.addWidget(self.providers,1)
        priority_row=QHBoxLayout()
        priority_row.addWidget(QLabel("Pack priority (lower wins; equal content may share)"))
        self.priority_input=QSpinBox()
        self.priority_input.setRange(0,MAX_PRIORITY)
        priority_row.addWidget(self.priority_input)
        layout.addLayout(priority_row)
        self.priority_info=QPlainTextEdit()
        self.priority_info.setReadOnly(True)
        layout.addWidget(self.priority_info,1)
        self.details=QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details,1)
        self.runtime=QPushButton("FX Runtime — A03 required")
        self.runtime.setEnabled(False)
        layout.addWidget(self.runtime)
        self.providers.currentItemChanged.connect(self.show_details)
        self.providers.itemChanged.connect(self.changed)
        self.priority_input.valueChanged.connect(self.change_priority)
        self.present(None)

    def present(self,report):
        previous=bool(self.selection and self.selection.enabled_ids)
        self.selection=None
        self.priority=None
        self.priority_result=None
        self.set_inspection=None
        self.priority_info.clear()
        self.providers.blockSignals(True)
        self.providers.clear()
        self.details.clear()
        self.notice="Previous FX requests cleared; reconfirm after scan" if previous else self.notice if report is not None else ""
        if report is not None:
            try:self.selection=FxSelection(discover_fx(report))
            except (ValueError,TypeError):self.notice="FX inventory mismatch; reload"
        if self.selection:
            self.priority=FxPriority(self.selection.catalog)
            for p in self.selection.catalog.providers:
                item=QListWidgetItem(f"{p.source.source_type.value} | {p.source.mod_id or p.source.source_id} | {p.hero_folder} | {len(p.files)} FX")
                item.setData(Qt.ItemDataRole.UserRole,p)
                usable=p.complete and p.inventory_status=="COMMITTED_INVENTORY" and not any(i in p.issues for i in ("AMBIGUOUS_FX_PATH","UNREADABLE_OR_UNHASHED"))
                if usable:
                    item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(Qt.CheckState.Unchecked)
                self.providers.addItem(item)
        self.providers.blockSignals(False)
        if self.providers.count():self.providers.setCurrentRow(0)
        self.update_status()
        self.set_current(self.current)

    def set_current(self,value):
        self.current=value
        self.providers.setEnabled(value and self.selection is not None)
        self.priority_input.setEnabled(value and self.selection is not None and self.providers.currentItem() is not None)
        self.runtime.setEnabled(False)

    def update_status(self):
        self.refresh_priority()
        if self.selection is None:
            self.status.setText(self.notice or "No current FX context")
            self.projection_changed.emit()
            return
        s=self.selection
        self.status.setText(f"{s.catalog.hero_ref.data_id} | r{s.catalog.index_revision} | providers {len(s.catalog.providers)} | enabled requests {len(s.enabled_ids)} | {s.catalog.coverage} | effective / binding / required UNKNOWN | merge BLOCKED. {self.notice}")
        self.show_details(self.providers.currentItem())
        self.projection_changed.emit()

    def changed(self,item):
        if not self.current or self.selection is None:return
        p=item.data(Qt.ItemDataRole.UserRole)
        try:self.selection=set_fx_enabled(self.selection,p,item.checkState()==Qt.CheckState.Checked)
        except (ValueError,TypeError):
            self.notice="FX request rejected; exact complete observations required"
            self.providers.blockSignals(True)
            item.setCheckState(Qt.CheckState.Checked if p.provider_id in self.selection.enabled_ids else Qt.CheckState.Unchecked)
            self.providers.blockSignals(False)
        else:self.notice="Session FX intent only; skin selection unchanged"
        self.update_status()

    def change_priority(self,value):
        item=self.providers.currentItem()
        if not self.current or self.selection is None or item is None:return
        p=item.data(Qt.ItemDataRole.UserRole)
        try:self.priority=set_priority(self.selection,self.priority,p,value)
        except (ValueError,TypeError):self.notice="Priority request rejected"
        self.update_status()

    def refresh_priority(self):
        self.priority_result=None
        self.set_inspection=None
        self.priority_info.clear()
        if self.selection is None:return
        try:
            r=resolve_fx_priority(self.selection,self.priority)
            inspection=inspect_fx_sets(r)
        except (ValueError,TypeError):
            self.priority_info.setPlainText("Priority unavailable; Export BLOCKED")
            return
        self.priority_result=r
        self.set_inspection=inspection
        lines=["Observed original paths ONLY — not final destinations or game load order",
            "Pack policy: lower number wins; default 0 for every provider",
            "Equal top content: equivalent claims, not unique winner; different top content: resolve priority",
            f"FX set inspection: {inspection.status} | checked sets {inspection.inspected_sets} | unchecked paths {len(inspection.unchecked_paths)}",
            "No verified reference evidence provider; no structural or runtime acceptance.",
            " / ".join(inspection.blockers),"Merge / Export BLOCKED"]
        for issue in inspection.issues[:200]:
            lines.append(f"Set issue: {issue.code} | {issue.path} | {issue.provider.source.source_id} | {issue.detail}")
        if len(inspection.issues)>200:lines.append("Additional set issues retained in report")
        for row in r.paths[:200]:
            lines.append(f"{row.status} | {row.path}")
            for label,claims in (("Tentative top",row.winners),("Same-content lower",row.duplicates),("Lower excluded",row.excluded),("Unresolved",row.claims if not row.winners else ())):
                for claim in claims[:4]:
                    ref=claim.observation.resource.ref
                    lines.append(f"  {label} | {claim.provider.source.source_id} | priority {claim.priority} | {ref.path} | SHA-256 {ref.fingerprint.digest}")
                if len(claims)>4:lines.append("  Additional claims retained")
        if len(r.paths)>200:lines.append(f"Showing first 200 of {len(r.paths)} paths")
        self.priority_info.setPlainText("\n".join(lines))

    def show_details(self,item,*_):
        self.priority_input.blockSignals(True)
        p=item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        self.priority_input.setValue(dict(self.priority.values).get(p.provider_id,0) if p is not None and self.priority is not None else 0)
        self.priority_input.blockSignals(False)
        self.priority_input.setEnabled(self.current and self.selection is not None and p is not None)
        self.details.clear()
        if self.selection is None:return
        lines=["Source coverage (absence of observation is not required-file absence)"]
        for row in self.selection.catalog.sources:
            lines.append(f"{row.source.source_type.value} | {row.source.source_id} | r{row.source.source_revision} | {row.status} | {row.inventory_status} | {row.provider_count} providers")
        p=item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        if p is not None:
            lines.extend(("",f"Provider: {p.provider_id}",f"Source: {p.source.source_type.value} | {p.source.source_id} | r{p.source.source_revision} | {p.source.mod_id or 'ID unavailable'}",
                f"Hero folder: {p.hero_folder}",f"Origin: {p.origin}; default/custom behavior UNKNOWN",
                f"Enabled request: {p.provider_id in self.selection.enabled_ids}",
                f"Effective files: {p.effective_status} | Skill / Action: {p.binding_status} | Required: {p.required_status} | Runtime: {p.runtime_status}",
                " / ".join(p.issues),"Observed files (not an applied FX set)"))
            for o in p.files[:200]:
                r=o.resource.ref
                lines.append(f"{o.scope} | {o.resource.role} | {o.candidate_id or 'NO_SLOT_BINDING'} | {r.path} | SHA-256 {r.fingerprint.digest if r.fingerprint else 'UNKNOWN'}")
            if len(p.files)>200:lines.append(f"Showing first 200 of {len(p.files)} observations")
        self.details.setPlainText("\n".join(lines))
