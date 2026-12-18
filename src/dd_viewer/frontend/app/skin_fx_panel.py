"""P02 FX provider session selection from the existing A06 scan."""
from PySide6.QtCore import Qt,Signal
from dd_viewer.frontend.ui_language import ui_text
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QListWidget,QListWidgetItem,QPlainTextEdit,QPushButton,QSpinBox,QHBoxLayout
from dd_viewer.shared.models.skin_fx import discover_fx,FxSelection,set_fx_enabled
from dd_viewer.shared.models.skin_fx_priority import FxPriority,set_priority,resolve_fx_priority,MAX_PRIORITY
from dd_viewer.shared.models.skin_fx_sets import inspect_fx_sets

class SkinFxPanel(QWidget):
    projection_changed=Signal()
    def __init__(self,ui=None):
        super().__init__()
        self.ui=ui or (lambda key:ui_text("en",key))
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
        self.priority_label=QLabel()
        self.priority_label.setWordWrap(True)
        priority_row.addWidget(self.priority_label)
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
        self.translate()

    def translate(self):
        self.priority_label.setText(self.ui("alpha.fx.priority"))
        self.runtime.setText(self.ui("alpha.fx.runtime_gated"))
        self.render_status()
        self.render_priority()
        self.show_details(self.providers.currentItem())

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
        self.notice="alpha.fx.requests_cleared" if previous else self.notice if report is not None else ""
        if report is not None:
            try:self.selection=FxSelection(discover_fx(report))
            except (ValueError,TypeError):self.notice="alpha.fx.inventory_mismatch"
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
        self.render_status()
        self.show_details(self.providers.currentItem())
        self.projection_changed.emit()

    def render_status(self):
        if self.selection is None:
            self.status.setText(self.ui(self.notice or "alpha.fx.no_context"))
            return
        s=self.selection
        ui=self.ui
        self.status.setText(" | ".join((str(s.catalog.hero_ref.data_id),f"r{s.catalog.index_revision}",
            ui("alpha.fx.providers")+f": {len(s.catalog.providers)}",ui("alpha.fx.enabled_requests")+f": {len(s.enabled_ids)}",
            s.catalog.coverage,ui("alpha.fx.effective_binding_required")+": UNKNOWN",
            ui("alpha.fx.merge_export_blocked")))+(" · "+ui(self.notice) if self.notice else ""))

    def changed(self,item):
        if not self.current or self.selection is None:return
        p=item.data(Qt.ItemDataRole.UserRole)
        try:self.selection=set_fx_enabled(self.selection,p,item.checkState()==Qt.CheckState.Checked)
        except (ValueError,TypeError):
            self.notice="alpha.fx.request_rejected"
            self.providers.blockSignals(True)
            item.setCheckState(Qt.CheckState.Checked if p.provider_id in self.selection.enabled_ids else Qt.CheckState.Unchecked)
            self.providers.blockSignals(False)
        else:self.notice="alpha.fx.session_intent"
        self.update_status()

    def change_priority(self,value):
        item=self.providers.currentItem()
        if not self.current or self.selection is None or item is None:return
        p=item.data(Qt.ItemDataRole.UserRole)
        try:self.priority=set_priority(self.selection,self.priority,p,value)
        except (ValueError,TypeError):self.notice="alpha.fx.priority_rejected"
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
            self.priority_info.setPlainText(self.ui("alpha.fx.priority_unavailable"))
            return
        self.priority_result=r
        self.set_inspection=inspection
        self.render_priority()

    def render_priority(self):
        ui=self.ui
        r=self.priority_result
        inspection=self.set_inspection
        if r is None or inspection is None:
            self.priority_info.setPlainText(ui("alpha.fx.priority_unavailable"))
            return
        lines=[ui("alpha.fx.original_paths_only"),ui("alpha.fx.pack_policy"),ui("alpha.fx.equal_top"),
            ui("alpha.fx.set_inspection")+f": {inspection.status} | "+ui("alpha.fx.checked_sets")+f": {inspection.inspected_sets} | "+ui("alpha.fx.unchecked_paths")+f": {len(inspection.unchecked_paths)}",
            ui("alpha.fx.no_reference_evidence")," / ".join(inspection.blockers),ui("alpha.fx.merge_export_blocked")]
        for issue in inspection.issues[:200]:
            lines.append(ui("alpha.fx.set_issue")+f": {issue.code} | {issue.path} | {issue.provider.source.source_id} | {issue.detail}")
        if len(inspection.issues)>200:lines.append(ui("alpha.fx.additional_issues"))
        for row in r.paths[:200]:
            lines.append(f"{row.status} | {row.path}")
            for label,claims in (("alpha.fx.tentative_top",row.winners),("alpha.fx.same_content_lower",row.duplicates),("alpha.fx.lower_excluded",row.excluded),("status.unresolved",row.claims if not row.winners else ())):
                for claim in claims[:4]:
                    ref=claim.observation.resource.ref
                    lines.append(f"  {ui(label)} | {claim.provider.source.source_id} | "+ui("alpha.fx.priority_value")+f" {claim.priority} | {ref.path} | SHA-256 {ref.fingerprint.digest}")
                if len(claims)>4:lines.append("  "+ui("alpha.fx.additional_claims"))
        if len(r.paths)>200:lines.append(ui("alpha.fx.first_paths").format(count=len(r.paths)))
        self.priority_info.setPlainText("\n".join(lines))

    def show_details(self,item,*_):
        self.priority_input.blockSignals(True)
        p=item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        self.priority_input.setValue(dict(self.priority.values).get(p.provider_id,0) if p is not None and self.priority is not None else 0)
        self.priority_input.blockSignals(False)
        self.priority_input.setEnabled(self.current and self.selection is not None and p is not None)
        self.details.clear()
        if self.selection is None:return
        ui=self.ui
        lines=[ui("alpha.fx.source_coverage")]
        for row in self.selection.catalog.sources:
            lines.append(f"{row.source.source_type.value} | {row.source.source_id} | r{row.source.source_revision} | {row.status} | {row.inventory_status} | {row.provider_count} "+ui("alpha.fx.providers"))
        p=item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        if p is not None:
            lines.extend(("",ui("alpha.fx.provider")+f": {p.provider_id}",ui("label.source")+f": {p.source.source_type.value} | {p.source.source_id} | r{p.source.source_revision} | "+str(p.source.mod_id or ui("alpha.skin.id_unavailable")),
                ui("alpha.fx.hero_folder")+f": {p.hero_folder}",ui("alpha.fx.origin")+f": {p.origin}; "+ui("alpha.fx.default_custom_unknown"),
                ui("alpha.fx.enabled_request")+f": {p.provider_id in self.selection.enabled_ids}",
                ui("alpha.fx.effective_files")+f": {p.effective_status} | "+ui("alpha.fx.binding")+f": {p.binding_status} | "+ui("alpha.fx.required")+f": {p.required_status} | "+ui("alpha.fx.runtime")+f": {p.runtime_status}",
                " / ".join(p.issues),ui("alpha.fx.observed_files")))
            for o in p.files[:200]:
                r=o.resource.ref
                lines.append(f"{o.scope} | {o.resource.role} | {o.candidate_id or 'NO_SLOT_BINDING'} | {r.path} | SHA-256 {r.fingerprint.digest if r.fingerprint else 'UNKNOWN'}")
            if len(p.files)>200:lines.append(ui("alpha.fx.first_observations").format(count=len(p.files)))
        self.details.setPlainText("\n".join(lines))
