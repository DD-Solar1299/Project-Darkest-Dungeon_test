"""Translation tool screen (tools.translation, REQ-LOC-001 LOC-006/009/021/026), read only.

Pick a source (or all selected sources), the reference language and the target language; the
table shows every key side by side with a status from the existing checks. Filters: status and
text. Selecting a row shows both texts in full and, when the key names a known record, a
button that opens that record's screen through its internal address. Requests go through the
TaskBridge (TRANSLATION_TABLE); no edits here (Workspace editing is a later step).
"""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,QHeaderView,
    QAbstractItemView,QSplitter,QPlainTextEdit)
from dd_viewer.frontend.components.primitives import ActionButton,SelectField,TextField,label as plain_label
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.languages import GAME_LANGUAGE_VALUES,translation_target
from dd_viewer.shared.models.translation import STATUSES,MAX_TEXT,TranslationPage

ROUTE="tools.translation"
PAGE=200
LANGUAGES=GAME_LANGUAGE_VALUES
FILTERS=("ALL","UNTRANSLATED",*STATUSES)


class TranslationPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.setObjectName("translationPanel")
        self.shell,self.bridge=shell,bridge
        self.page=None
        self.task_id=None
        self.queued=None
        self.loaded=False
        self.offset=0
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        top=QHBoxLayout()
        self.source=SelectField()
        self.source.setObjectName("translationSource")
        self.reference=SelectField()
        self.reference.setObjectName("translationReference")
        self.target=SelectField()
        self.target.setObjectName("translationTarget")
        for box in (self.reference,self.target):
            for lang in LANGUAGES:
                box.addItem(lang,lang)
        self.reference.setCurrentIndex(LANGUAGES.index("english"))
        self.target.setCurrentIndex(LANGUAGES.index(translation_target(shell.language)))
        self.status_filter=SelectField()
        self.status_filter.setObjectName("translationStatusFilter")
        self.source_label=plain_label();self.reference_label=plain_label();self.target_label=plain_label()
        for label,box in ((self.source_label,self.source),(self.reference_label,self.reference),(self.target_label,self.target)):
            top.addWidget(label);top.addWidget(box)
        top.addWidget(self.status_filter)
        root.addLayout(top)
        row=QHBoxLayout()
        self.query=TextField()
        self.query.setObjectName("translationQuery")
        self.query.setMaxLength(MAX_TEXT)
        self.query.returnPressed.connect(self.run_search)
        self.search_button=ActionButton(role="primary")
        self.search_button.setObjectName("translationSearch")
        self.search_button.clicked.connect(self.run_search)
        self.prev_button=ActionButton();self.prev_button.setObjectName("translationPrev")
        self.next_button=ActionButton();self.next_button.setObjectName("translationNext")
        self.prev_button.clicked.connect(lambda:self.request(max(0,self.offset-PAGE)))
        self.next_button.clicked.connect(lambda:self.request(self.offset+PAGE))
        row.addWidget(self.query,1)
        for b in (self.search_button,self.prev_button,self.next_button):
            row.addWidget(b)
        root.addLayout(row)
        self.status=plain_label()
        self.status.setObjectName("translationStatus")
        self.status.setWordWrap(True)
        root.addWidget(self.status)
        split=QSplitter(Qt.Orientation.Vertical)
        self.table=QTableWidget(0,4)
        self.table.setObjectName("translationTable")
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        for column,width in enumerate((210,320,320)):
            self.table.setColumnWidth(column,width)
        self.table.currentCellChanged.connect(lambda r,*_:self.show_row(r))
        split.addWidget(self.table)
        detail=QWidget()
        dl=QVBoxLayout(detail)
        dl.setContentsMargins(0,0,0,0)
        self.detail_meta=plain_label();self.detail_meta.setWordWrap(True)
        self.detail_source=QPlainTextEdit();self.detail_source.setReadOnly(True);self.detail_source.setObjectName("translationSourceText")
        self.detail_target=QPlainTextEdit();self.detail_target.setReadOnly(True);self.detail_target.setObjectName("translationTargetText")
        self.link_button=ActionButton();self.link_button.setObjectName("translationLink");self.link_button.hide()
        self.link_button.clicked.connect(self.open_link)
        self.edit_button=ActionButton();self.edit_button.setObjectName("translationEdit");self.edit_button.hide()
        self.edit_button.clicked.connect(self.edit_in_workspace)
        texts=QHBoxLayout();texts.addWidget(self.detail_source);texts.addWidget(self.detail_target)
        dl.addWidget(self.detail_meta);dl.addLayout(texts);dl.addWidget(self.link_button);dl.addWidget(self.edit_button)
        split.addWidget(detail)
        split.setStretchFactor(0,3)
        split.setMinimumHeight(460)
        root.addWidget(split,1)
        for box in (self.source,self.reference,self.target,self.status_filter):
            box.currentIndexChanged.connect(lambda *_:self.run_search() if not self.isHidden() else None)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self.translate()

    def ui(self,key):
        return self.shell.ui(key)

    def translate(self):
        self.source_label.setText(self.ui("alpha.translation.source"))
        self.reference_label.setText(self.ui("alpha.translation.reference"))
        self.target_label.setText(self.ui("alpha.translation.target"))
        current=self.status_filter.currentData()
        self.status_filter.blockSignals(True)
        self.status_filter.clear()
        for value in FILTERS:
            self.status_filter.addItem(self.ui("alpha.translation.status."+value.lower()),value)
        self.status_filter.setCurrentIndex(max(0,FILTERS.index(current)) if current in FILTERS else 0)
        self.status_filter.blockSignals(False)
        self.query.setPlaceholderText(self.ui("alpha.translation.search_placeholder"))
        self.query.setAccessibleName(self.ui("alpha.translation.search_placeholder"))
        for button,key in ((self.search_button,"alpha.translation.search"),(self.prev_button,"alpha.translation.prev"),
                (self.next_button,"alpha.translation.next")):
            button.setText(self.ui(key));button.setAccessibleName(self.ui(key))
        self.table.setHorizontalHeaderLabels([self.ui(k) for k in ("alpha.translation.col.key","alpha.translation.col.reference",
            "alpha.translation.col.target","alpha.translation.col.status")])
        if self.page is not None:
            self.show_page(self.page)
        elif not self.status.text():
            self.status.setText(self.ui("alpha.translation.hint"))

    def show_route(self,route):
        visible=route==ROUTE
        self.setVisible(visible)
        if visible:
            self.fill_sources()
            if not self.loaded:
                self.request(0)

    def fill_sources(self):
        current=self.source.currentData()
        self.source.blockSignals(True)
        self.source.clear()
        self.source.addItem(self.ui("alpha.translation.all_sources"),None)
        panel=self.shell.read_panel
        for row in (panel.rows if panel is not None else ()):
            label=f"{row.ref.source_type.value} · {getattr(row,'display_name',None) or str(row.ref.source_id)[:8]}"
            self.source.addItem(label,str(row.ref.source_id))
        index=self.source.findData(current)
        self.source.setCurrentIndex(index if index>=0 else 0)
        self.source.blockSignals(False)

    def source_types(self):
        panel=self.shell.read_panel
        selected=tuple(panel.selected_types) if panel is not None else ()
        return selected or tuple(SOURCE_TYPES)

    def run_search(self):
        return self.request(0)

    def request(self,offset):
        if self.bridge is None:
            self.status.setText(self.ui("alpha.translation.no_data"))
            return False
        from uuid import UUID
        source=self.source.currentData()
        filters={"source_language":self.reference.currentData(),"status":self.status_filter.currentData() or "ALL","offset":offset}
        query=Query("translation",self.target.currentData(),source_filter=(UUID(source),) if source else None,
            text=self.query.text().strip() or None,filters=filters,page_request=PageRequest(PAGE))
        command=ReadCommand(ReadOperation.TRANSLATION_TABLE,query=query,source_types=self.source_types())
        if not self.bridge.accepting:
            self.queued=offset
            self.status.setText(self.ui("alpha.translation.waiting"))
            return False
        try:
            task=self.bridge.submit(command)
        except ValueError:
            self.status.setText(self.ui("status.task_request_rejected"))
            return False
        self.task_id=task.operation_id
        self.status.setText(self.ui("alpha.translation.loading"))
        return True

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.queued is not None and self.task_id is None and not self.isHidden():
                offset,self.queued=self.queued,None
                QTimer.singleShot(0,lambda:self.request(offset))
            return
        self.task_id=None
        if result.status is ResultStatus.OK and isinstance(result.data,TranslationPage):
            self.loaded=True
            self.show_page(result.data)
        elif result.status is ResultStatus.CANCELLED:
            self.status.setText(self.ui("state.taskstate.cancelled"))
        else:
            key=result.errors[0].message_key if result.errors else "alpha.translation.failed"
            self.status.setText(self.ui(key))
        if self.queued is not None:
            offset,self.queued=self.queued,None
            QTimer.singleShot(0,lambda:self.request(offset))

    def show_page(self,page):
        self.page=page
        self.offset=page.offset
        self.table.setRowCount(len(page.rows))
        for i,row in enumerate(page.rows):
            key=row.key+(f" [{row.occurrence+1}/{row.count}]" if row.count>1 else "")
            for col,text in enumerate((key,row.source_text,row.target_text,self.ui("alpha.translation.status."+row.status.lower()))):
                item=QTableWidgetItem(text.replace("\n"," ⏎ ")[:300])
                item.setToolTip(row.source_label)
                self.table.setItem(i,col,item)
        done,total=page.translated
        counts=", ".join(f"{self.ui('alpha.translation.status.'+s.lower())} {n}" for s,n in page.counts)
        self.status.setText(self.ui("alpha.translation.summary").format(shown=len(page.rows),matched=page.total,
            done=done,total=total,percent=(100*done//total) if total else 0,counts=counts))
        self.prev_button.setEnabled(page.offset>0)
        self.next_button.setEnabled(page.truncated)
        self.show_row(self.table.currentRow())

    def show_row(self,index):
        rows=self.page.rows if self.page is not None else ()
        if not 0<=index<len(rows):
            self.detail_meta.setText("");self.detail_source.clear();self.detail_target.clear();self.link_button.hide()
            self.edit_button.hide();self.edit_row=None
            return
        row=rows[index]
        # Editing needs an existing target entry in an XML string table (not .loc2, not MISSING).
        self.edit_row=row if row.status!="MISSING" and row.file_path.lower().endswith(".string_table.xml") else None
        self.edit_button.setText(self.ui("alpha.translation.edit_in_workspace"))
        self.edit_button.setAccessibleName(self.edit_button.text())
        self.edit_button.setVisible(self.edit_row is not None and getattr(self.shell,"workspace_page",None) is not None)
        self.detail_meta.setText(" · ".join((row.key,row.source_label,row.file_path)))
        self.detail_source.setPlainText(row.source_text)
        self.detail_target.setPlainText(row.target_text)
        if row.link is not None:
            self.link_button.setText(self.ui("alpha.translation.open_record").format(label=row.link.label))
            self.link_button.setProperty("translationAddress",row.link.address)
            self.link_button.show()
        else:
            self.link_button.hide()

    def edit_in_workspace(self):
        row=getattr(self,"edit_row",None)
        page=getattr(self.shell,"workspace_page",None)
        if row is None or page is None:
            return False
        self.shell.open_route("data.workspace")
        page.edit_translation(row.source_id,row.file_path,self.target.currentData(),row.key,row.occurrence)
        return True

    def open_link(self):
        address=self.link_button.property("translationAddress")
        return self.shell.open_address(address) if address else None
