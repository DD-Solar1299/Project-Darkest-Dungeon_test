"""Reports screen (Analysis & Research > analysis.reports).

One tab per part of the report: a table with, where it helps, one bar per row. The report can be
copied as text; document files are made by Document Export. Play and challenge reports read the save
folders the user picks, on a worker thread, and nothing else of the save is kept.
"""
from datetime import datetime
from PySide6.QtCore import QRectF,Qt,QThreadPool,QTimer,Signal
from PySide6.QtGui import QColor,QPainter,QPainterPath
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QComboBox,QTabWidget,QTreeWidget,QTreeWidgetItem,QHeaderView,
    QStyledItemDelegate,QStyleOptionViewItem,QStyle,QApplication)
from dd_viewer.frontend.app.save_report_options import SaveReportOptions
from dd_viewer.frontend.components.primitives import ActionButton,label as plain_label
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.document_export import DocEntry,DocSection,Document,ROUTE as DOCUMENT_ROUTE
from dd_viewer.shared.models.analysis_reports import (PLANNED,ROUTE,SAVE_KINDS,SCOPE_BUILD,SCOPE_SOURCES,Change,Name,Report,ReportKind,
    ReportSources,Size,Word)

PREFIX="alpha.analysis_reports."
SHARED={"type":"alpha.analysis.type.","status":"alpha.analysis.status.","kind_of":"alpha.analysis.kind.","kind":"alpha.analysis_performance.kind."}
VALUE,ADDRESS=Qt.ItemDataRole.UserRole,Qt.ItemDataRole.UserRole+1
BAR=10                                          # bar thickness in pixels
FILL=QColor("#3987e5")                          # one hue: the length carries the number


class _Bar(QStyledItemDelegate):
    """One bar per row from a common zero; the number stands beside it in its own column."""
    def paint(self,painter,option,index):
        option=QStyleOptionViewItem(option)
        self.initStyleOption(option,index)
        option.text=""
        option.widget.style().drawControl(QStyle.ControlElement.CE_ItemViewItem,option,painter,option.widget)
        share=index.data(VALUE)
        if not share:
            return
        area=option.rect.adjusted(2,0,-8,0)
        width=max(2.0,area.width()*share)
        box=QRectF(area.left(),area.top()+(area.height()-BAR)//2,width,BAR)
        radius=min(4.0,width/2)
        end,square=QPainterPath(),QPainterPath()
        end.addRoundedRect(box,radius,radius)
        square.addRect(QRectF(box.left(),box.top(),width-radius,BAR))      # square at the zero line, round at the end
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillPath(end.united(square),FILL)
        painter.restore()


class _Row(QTreeWidgetItem):
    def __lt__(self,other):
        column=self.treeWidget().sortColumn()
        a,b=self.data(column,VALUE),other.data(column,VALUE)
        return a<b if a is not None and b is not None else self.text(column).casefold()<other.text(column).casefold()


class AnalysisReportsPanel(QWidget):
    routes=(ROUTE,)
    _done=Signal(object,object)     # (Report, error) from the worker thread

    def __init__(self,shell,bridge,saves=None):
        """``saves``: makes the reports that read save folders; without it only the data reports are offered."""
        super().__init__()
        self.setObjectName("analysisReportsPanel")
        self.shell,self.bridge=shell,bridge
        self.task_id=self.queued=self.sources=self.report=self.message=None
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label()
        root.addWidget(self.intro)
        grid=QGridLayout()
        self.labels={}
        for i,name in enumerate(("report","base","other")):
            box=QComboBox()
            box.setObjectName("report_"+name)
            box.setMinimumWidth(240)
            self.labels[name]=(plain_label(wrap=False),box)
            grid.addWidget(self.labels[name][0],0,i)
            grid.addWidget(box,1,i)
        self.kind_box,self.base_box,self.other_box=(self.labels[n][1] for n in ("report","base","other"))
        for kind in ReportKind:
            if kind in SAVE_KINDS and saves is None:
                continue
            self.kind_box.addItem("",kind)
        self.kind_box.currentIndexChanged.connect(lambda _:self._show_parts())
        grid.setColumnStretch(3,1)
        root.addLayout(grid)
        self.save_service,self.options,self.reading=saves,None,False
        if saves is not None:
            resume=getattr(shell,"resume_service",None)
            self.options=SaveReportOptions(self.text,saves,resume.notes().data.save_folder if resume is not None else None)
            self.options.said.connect(self._say)
            root.addWidget(self.options)
            self.pool=QThreadPool(self)
            self.pool.setMaxThreadCount(1)
            self._done.connect(self._saves_read)
        row=QHBoxLayout()
        self.make_button=self._button("Make",self.make,row,"primary")
        self.copy_button=self._button("Copy",self.copy,row)
        self.document_button=self._button("Document",self.make_document,row)
        self.open_button=self._button("Open",self.open_row,row)
        row.addStretch(1)
        root.addLayout(row)
        self.status=plain_label()
        self.status.setObjectName("reportStatus")
        root.addWidget(self.status)
        self.summary=plain_label()
        self.summary.setObjectName("reportSummary")
        root.addWidget(self.summary)
        self.tabs=QTabWidget()
        self.tabs.setObjectName("reportTabs")
        self.tabs.setMinimumHeight(440)
        self.tabs.currentChanged.connect(lambda _:self._selection())
        root.addWidget(self.tabs,1)
        self.planned=plain_label()
        self.planned.setObjectName("reportPlanned")
        root.addWidget(self.planned)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self.translate()

    def _button(self,name,slot,layout,role=None):
        button=ActionButton(role=role) if role else ActionButton()
        button.setObjectName("report"+name)
        button.clicked.connect(lambda *_:slot())
        layout.addWidget(button)
        return button

    # -- text ----------------------------------------------------------------
    def text(self,key,**values):
        value=self.shell.ui(PREFIX+key).removeprefix(PREFIX)        # an unknown key comes back as the key
        return value.format(**values) if values else value

    def word(self,key):
        """Kinds and states already have names on the other analysis screens."""
        group,_,name=key.partition(".")
        if group not in SHARED:
            return self.text(key)
        value=self.shell.ui(SHARED[group]+name)
        return name if value.startswith("alpha.") else value

    @staticmethod
    def _bytes(value):
        for name,size in (("GB",1<<30),("MB",1<<20),("KB",1<<10)):
            if value>=size:
                return f"{value/size:,.1f} {name}"
        return f"{value:,} B"

    def cell(self,value):
        if isinstance(value,Word):
            return self.word(value.key)
        if isinstance(value,Change):
            return f"{value.value:,} ({value.difference:+,})" if value.difference else f"{value.value:,} (=)"
        return self._bytes(value.value) if isinstance(value,Size) else f"{value:,}" if isinstance(value,int) else value

    def column(self,name):
        return name.text if isinstance(name,Name) else self.text("column."+name)

    def translate(self):
        if self.options is not None:
            self.options.translate()
        self.intro.setText(self.text("intro"))
        for name,(label,box) in self.labels.items():
            label.setText(self.text("field."+name))
            box.setAccessibleName(self.text("field."+name))
        for i in range(self.kind_box.count()):
            self.kind_box.setItemText(i,self.text("report."+ReportKind(self.kind_box.itemData(i)).value))
        for button,key in ((self.make_button,"make"),(self.copy_button,"copy"),(self.document_button,"document"),(self.open_button,"open")):
            button.setText(self.text(key))
            button.setAccessibleName(self.text(key))
        self.planned.setText(" ".join((self.text("planned"),*(self.text("planned."+p) for p in PLANNED))))
        self._fill_sources()
        self._render()
        self._show_parts()
        self._say(self.message)

    def _say(self,key):
        self.message=key
        lines=[self.text(key)] if key else []
        if self.sources is not None and not self.sources.sources and ReportKind(self.kind_box.currentData()) not in SAVE_KINDS:
            lines.append(self.text("no_sources"))
        self.status.setText("\n".join(lines))
        self.status.setVisible(bool(lines))

    # -- requests ------------------------------------------------------------
    def show_route(self,route):
        self.setVisible(route==ROUTE)
        if route==ROUTE and self.task_id is None and self.queued is None:
            self._submit(Query(SCOPE_SOURCES,self._language()))     # sources may have changed on another screen

    def _language(self):
        settings=self.shell.applied_settings
        return settings.game_language if settings is not None else self.shell.language

    def _submit(self,query):
        if self.bridge is None:
            self._say("no_data")
            return
        if not self.bridge.accepting:
            self.queued=query                   # only the newest request matters
            self._say("waiting")
            return
        panel=self.shell.read_panel
        types=(tuple(panel.selected_types) if panel is not None else ()) or tuple(SOURCE_TYPES)
        try:
            self.task_id=self.bridge.submit(ReadCommand(ReadOperation.MODULE_READ,query=query,source_types=types)).operation_id
        except ValueError:
            self._say("rejected")
            return
        self._say("loading")

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.queued is not None:
                QTimer.singleShot(0,self._send_queued)
            return
        self.task_id=None
        if result.status is ResultStatus.CANCELLED:
            self._say("cancelled")
        elif result.status is ResultStatus.ERROR or result.data is None:
            key=result.errors[0].message_key if result.errors else PREFIX+"no_data"
            self._say(key.removeprefix(PREFIX) if key.startswith(PREFIX) else "rejected")
        elif isinstance(result.data,ReportSources):
            self.sources=result.data
            self._fill_sources()
            self._say(None)
        elif isinstance(result.data,Report):
            self.report=result.data
            self._render()
            self._say(None)
        if self.queued is not None:
            QTimer.singleShot(0,self._send_queued)

    def _send_queued(self):
        query,self.queued=self.queued,None
        if query is not None:
            self._submit(query)

    def make(self):
        kind=ReportKind(self.kind_box.currentData())
        if kind in SAVE_KINDS:
            self._read_saves(kind)
            return
        filters={"kind":kind.value}
        if kind is ReportKind.COMPARE:
            base,other=self.base_box.currentData(),self.other_box.currentData()
            if base is None or other is None or base==other:
                self._say("error.two_sources")
                return
            filters.update(base=base,other=other)
        self._submit(Query(SCOPE_BUILD,self._language(),filters=filters))

    def _read_saves(self,kind):
        folders,rules=self.options.folders(),()
        if self.reading:
            return
        if not folders:
            self._say("error.no_saves")
            return
        if kind is ReportKind.CHALLENGE:
            try:
                rules=self.options.chosen_rules()
            except ValueError:
                rules=()
            if not rules:
                self._say("error.no_rules")
                return
        self.reading=True
        self._say("reading_saves")

        def run():
            try:
                report,error=self.save_service.make(kind,folders,rules),None
            except Exception as exc:            # shown to the user; a worker must never end silently
                report,error=None,exc
            self._done.emit(report,error)
        self.pool.start(run)

    def _saves_read(self,report,error):
        self.reading=False
        if error is not None:
            self._say("error.save_folder")
            return
        self.report=report
        self._render()
        self._say(None)

    # -- view ----------------------------------------------------------------
    def _show_parts(self):
        kind=ReportKind(self.kind_box.currentData())
        if self.options is not None:
            self.options.setVisible(kind in SAVE_KINDS)
            self.options.rules.setVisible(kind is ReportKind.CHALLENGE)
        compare=ReportKind(self.kind_box.currentData()) is ReportKind.COMPARE
        for name in ("base","other"):
            for widget in self.labels[name]:
                widget.setVisible(compare)

    def _fill_sources(self):
        if self.sources is None:
            return
        for i,box in enumerate((self.base_box,self.other_box)):
            held=box.currentData()
            box.clear()
            for s in self.sources.sources:
                if s.ready:
                    box.addItem(s.label,s.source_id)
            found=box.findData(held) if held is not None else -1
            box.setCurrentIndex(found if found>=0 else min(i,box.count()-1))

    def _render(self):
        report=self.report
        held=self.tabs.currentIndex()
        while self.tabs.count():
            page=self.tabs.widget(0)
            self.tabs.removeTab(0)
            page.deleteLater()
        self.tabs.setVisible(report is not None)
        self.copy_button.setEnabled(report is not None)
        self.document_button.setEnabled(report is not None and self._document_panel() is not None)
        if report is None:
            self.summary.setText(self.text("hint"))
            self._selection()
            return
        self.summary.setText("\n".join(self._heading()))
        for section in report.sections:
            self.tabs.addTab(self._page(section),f"{self.text('section.'+section.name)} ({section.total:,})")
        self.tabs.setCurrentIndex(max(0,min(held,self.tabs.count()-1)))
        self._selection()

    def _heading(self):
        report=self.report
        made=datetime.fromisoformat(report.made_at).astimezone().strftime("%Y-%m-%d %H:%M")
        name=self.text("report."+report.kind.value)
        saves=report.kind in SAVE_KINDS
        lines=[self.text("made_from_saves",name=name,time=made) if saves else self.text("made",name=name,time=made,revision=report.index_revision),
            self.text("read_saves" if saves else "read_from",sources=", ".join(report.sources) or "-"),self.text("note."+report.kind.value)]
        if report.base_missing:
            lines.append(self.shell.ui("alpha.analysis.limit.base"))
        if report.incomplete_sources:
            lines.append(self.shell.ui("alpha.analysis.limit.sources").format(sources=", ".join(report.incomplete_sources)))
        return lines

    def _page(self,section):
        page=QWidget()
        side=QVBoxLayout(page)
        side.setContentsMargins(0,8,0,0)
        note=self.text("section."+section.name+".note")
        if section.total>len(section.rows):
            note+="\n"+self.text("shortened",shown=f"{len(section.rows):,}",total=f"{section.total:,}")
        side.addWidget(plain_label(note))
        tree=QTreeWidget()
        tree.setObjectName("reportTable_"+section.name)
        tree.setRootIsDecorated(False)
        columns=[self.column(c) for c in section.columns]+([""] if section.bar is not None else [])
        tree.setColumnCount(len(columns))
        tree.setHeaderLabels(columns)
        top=max((r.cells[section.bar] for r in section.rows),default=0) if section.bar is not None else 0
        for row in section.rows:
            item=_Row(tree,[self.cell(c) for c in row.cells])
            item.setData(0,ADDRESS,row.address)
            for i,value in enumerate(row.cells):
                item.setToolTip(i,item.text(i))
                if isinstance(value,(int,Size,Change)):
                    item.setData(i,VALUE,value if isinstance(value,int) else value.value)
                    item.setTextAlignment(i,Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
            if section.bar is not None and top:
                item.setData(len(row.cells),VALUE,row.cells[section.bar]/top)
                item.setToolTip(len(row.cells),f"{item.text(0)}: {item.text(section.bar)}")
        if not section.rows:
            QTreeWidgetItem(tree,[self.text("empty")])
        if section.bar is not None:
            tree.setItemDelegateForColumn(len(columns)-1,_Bar(tree))
        numbers=section.bar is None and any(isinstance(r.cells[-1],(int,Size,Change)) for r in section.rows)
        tree.header().setStretchLastSection(not numbers)        # a right-aligned number stays next to its row
        for i in range(tree.columnCount()):
            tree.resizeColumnToContents(i)
            tree.setColumnWidth(i,min(420,max(110,tree.columnWidth(i)+16)))
            if i<len(section.columns) and section.rows and isinstance(section.rows[0].cells[i],(int,Size,Change)):
                tree.headerItem().setTextAlignment(i,Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        tree.header().setSortIndicator(-1,Qt.SortOrder.AscendingOrder)      # keep the report's own order until a column is clicked
        tree.setSortingEnabled(True)
        tree.currentItemChanged.connect(lambda *_:self._selection())
        tree.itemDoubleClicked.connect(lambda *_:self.open_row())
        side.addWidget(tree,1)
        return page

    def _tree(self):
        page=self.tabs.currentWidget()
        return page.findChild(QTreeWidget) if page is not None else None

    def _address(self):
        tree=self._tree()
        item=tree.currentItem() if tree is not None else None
        return item.data(0,ADDRESS) if item is not None else None

    def _selection(self):
        self.open_button.setEnabled(self._address() is not None)

    def open_row(self):
        address=self._address()
        if address:
            self.shell.open_address(address)

    # -- text copy -------------------------------------------------------------
    def as_text(self):
        """The whole report as Markdown tables, which also read well as plain text."""
        clean=lambda value:" ".join(value.replace("|","/").split())
        out=["# "+self._heading()[0],"",*self._heading()[1:]]
        for section in self.report.sections:
            out+=["","## "+self.text("section."+section.name),"",self.text("section."+section.name+".note")]
            if section.total>len(section.rows):
                out.append(self.text("shortened",shown=f"{len(section.rows):,}",total=f"{section.total:,}"))
            if not section.rows:
                out+=["",self.text("empty")]
                continue
            out+=["","| "+" | ".join(self.column(c) for c in section.columns)+" |","|"+" --- |"*len(section.columns)]
            out+=["| "+" | ".join(clean(self.cell(c)) for c in row.cells)+" |" for row in section.rows]
        return "\n".join(out)+"\n"

    # -- document --------------------------------------------------------------
    def _document_panel(self):
        return getattr(self.shell,"module_panels",{}).get("document")

    def as_document(self):
        """The report as Document Export prints it: one entry per part, in the words on this screen."""
        entries=[]
        for section in self.report.sections:
            note=self.text("section."+section.name+".note")
            if section.total>len(section.rows):
                note+="\n"+self.text("shortened",shown=f"{len(section.rows):,}",total=f"{section.total:,}")
            table=DocSection("",tuple(tuple(str(self.cell(c)) for c in row.cells) for row in section.rows),
                tuple(self.column(c) for c in section.columns),"" if section.rows else self.text("empty"))
            entries.append(DocEntry(self.text("section."+section.name),description=note,sections=(table,)))
        return Document(self.text("report."+self.report.kind.value),tuple(self._heading()),tuple(entries))

    def make_document(self):
        panel=self._document_panel()
        if self.report is not None and panel is not None:
            panel.take(self.as_document())
            self.shell.open_address("dd1://"+DOCUMENT_ROUTE)

    def copy(self):
        if self.report is not None:
            QApplication.clipboard().setText(self.as_text())
            self._say("copied")
