"""Read-only P02 event section, reusable by the existing Hero Codex.
No native parser or mutation. Actual Codex tab hookup follows PR #50 merge.
"""
from PySide6.QtCore import Qt,Signal
from dd_viewer.frontend.ui_language import ui_text
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QComboBox,QListWidget,QListWidgetItem,QPlainTextEdit,QPushButton
from dd_viewer.shared.models.hero_special_events import SpecialEventReport,SpecialEventCoverage
from dd_viewer.shared.models.identity import RecordRef

class SpecialEventPanel(QWidget):
    inspect_requested=Signal(object)
    def __init__(self,ui=None):
        super().__init__()
        self.ui=ui or (lambda key:ui_text("en",key))
        self.report=None
        self.exact_message_key=None
        layout=QVBoxLayout(self)
        self.status=QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.categories=QComboBox()
        layout.addWidget(self.categories)
        self.events=QListWidget()
        layout.addWidget(self.events,1)
        self.details=QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details,1)
        self.links=QComboBox()
        layout.addWidget(self.links)
        self.inspect=QPushButton("Inspect exact related record")
        layout.addWidget(self.inspect)
        self.close_detail=QPushButton("Close exact detail")
        layout.addWidget(self.close_detail)
        self.exact_detail=QPlainTextEdit()
        self.exact_detail.setReadOnly(True)
        self.exact_detail.hide()
        layout.addWidget(self.exact_detail,1)
        self.close_detail.clicked.connect(self.clear_detail)
        self.categories.currentIndexChanged.connect(self.show_category)
        self.events.currentItemChanged.connect(self.show_event)
        self.links.currentIndexChanged.connect(self.link_changed)
        self.inspect.clicked.connect(self.request)
        self.current=False
        self.present(None)
        self.translate()

    def translate(self):
        self.inspect.setText(self.ui("action.inspect_exact_related_record"))
        self.close_detail.setText(self.ui("action.close_exact_record_details"))
        if self.links.count():self.links.setItemText(0,self.ui("field.select_exact_related_record"))
        event=self.events.currentItem()
        if event is not None and self.links.count()>1:
            self.links.setItemText(1,self.ui("field.event_definition")+event.data(Qt.ItemDataRole.UserRole).ref.data_id)
        if self.exact_message_key is not None:self.exact_detail.setPlainText(self.ui(self.exact_message_key))
        self.render_status()

    def render_status(self):
        if self.report is not None:self.status.setText(self.ui("status.special_events")+self.report.coverage+self.ui("status.authored_declarations_only_runtime_unverified"))
        else:self.status.setText(self.ui("status.special_event_lookup_unavailable"))

    def present(self,report):
        self.report=report if isinstance(report,SpecialEventReport) else None
        self.current=self.report is not None
        self.categories.blockSignals(True)
        self.categories.clear()
        if self.report is not None:
            for section in self.report.sections:
                if not (section.hide_when_empty and section.coverage is SpecialEventCoverage.NOT_OBSERVED and not section.observations):
                    self.categories.addItem(section.category.value,section)
        self.render_status()
        self.categories.blockSignals(False)
        self.show_category()
        self.update_buttons()
    def show_category(self,*_):
        self.events.clear()
        section=self.categories.currentData()
        if section is not None:
            for event in section.observations:
                item=QListWidgetItem(event.ref.data_id+" | "+str(event.ref.source_id))
                item.setData(Qt.ItemDataRole.UserRole,event)
                self.events.addItem(item)
        self.show_event(None)
        if section is not None:
            self.details.setPlainText(section.coverage.value+"\n"+"\n".join(section.diagnostics))
    def show_event(self,item,*_):
        self.clear_detail()
        self.details.clear()
        self.links.clear()
        self.links.addItem(self.ui("field.select_exact_related_record"),None)
        if item is not None:
            event=item.data(Qt.ItemDataRole.UserRole)
            proof=event.association_evidence
            lines=[event.ref.data_id+" | "+str(event.ref.record_id),
                f"{proof.file_ref.path}:{proof.span} | {proof.raw_value}",
                *(f"{role} [{key}]: {value!r}" for role,key,value in event.fields),*event.limitations]
            self.details.setPlainText("\n".join(lines))
            self.links.addItem(self.ui("field.event_definition")+event.ref.data_id,event.ref)
            for link in event.links:
                edge=link.edge
                self.links.addItem(f"{edge.target_type} | {edge.target_data_id} | {edge.resolution.value}",link.other_ref)
        self.update_buttons()
    def link_changed(self,*_):
        self.clear_detail()
        self.update_buttons()
    def clear_detail(self,*_):
        self.exact_message_key=None
        self.exact_detail.clear()
        self.exact_detail.hide()
        self.update_buttons()
    def show_exact_message(self,key):
        self.show_exact_detail(self.ui(key))
        self.exact_message_key=key
    def show_exact_detail(self,text):
        self.exact_message_key=None
        self.exact_detail.setPlainText(text)
        self.exact_detail.show()
        self.update_buttons()
    def selected_ref(self):
        # Only the selected event's exact definition or direct resolved link.
        item=self.events.currentItem()
        ref=self.links.currentData()
        if self.report is None or item is None or not isinstance(ref,RecordRef) or ref.record_revision is None:
            return None
        section=self.categories.currentData()
        event=item.data(Qt.ItemDataRole.UserRole)
        if section not in self.report.sections or event not in section.observations:
            return None
        if ref.source_id!=self.report.hero_ref.source_id or ref.source!=self.report.hero_ref.source:
            return None
        return ref if ref==event.ref or any(link.other_ref==ref for link in event.links) else None
    def set_current(self,current):
        self.current=bool(current) and self.report is not None
        self.update_buttons()
    def update_buttons(self,*_):
        for widget in (self.categories,self.events,self.links):
            widget.setEnabled(self.current)
        self.inspect.setEnabled(self.current and self.selected_ref() is not None)
        self.close_detail.setEnabled(self.current and not self.exact_detail.isHidden())
    def request(self):
        if self.inspect.isEnabled():self.inspect_requested.emit(self.selected_ref())
