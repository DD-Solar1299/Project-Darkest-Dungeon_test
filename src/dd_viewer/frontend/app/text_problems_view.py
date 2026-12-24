"""Resource Manager > texts > problems: texts the game would show as a blue id, and the XML that fixes them.

Reading runs through the TaskBridge (MODULE_READ, scopes texttools.scan / texttools.make). A row shows the XML
that would go into the open book; nothing is stored before the button and its question.
"""
from PySide6.QtCore import QTimer,Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QAbstractItemView,QHBoxLayout,QHeaderView,QSplitter,QTableWidget,QTableWidgetItem,QVBoxLayout,QWidget
from dd_viewer.frontend.app.translation_panel import LANGUAGES
from dd_viewer.shared.models.languages import translation_target
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,ReadOnlyText,SelectField,label as plain_label
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.text_tools import MAKE_SCOPE,SCAN_SCOPE,MadeTexts,TextScan
from dd_viewer.frontend.ui_language import UiWords

COLUMNS=("problem","source","file","count")
MAX_FIXES=30


class TextProblemsView(QWidget):
    """``show_book(reference, target)`` opens the translation table on the texts of the book."""
    def __init__(self,shell,bridge,book,desk,show_book):
        super().__init__()
        self.setObjectName("textProblems")
        self.shell,self.bridge,self.book,self.desk,self.show_book=shell,bridge,book,desk,show_book
        self.scan=self.made=None
        self.task_id=self.queued=None
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label()
        root.addWidget(self.intro)
        top=QHBoxLayout()
        self.reference=SelectField();self.reference.setObjectName("problemReference")
        self.target=SelectField();self.target.setObjectName("problemTarget")
        self.reference_label,self.target_label=plain_label(wrap=False),plain_label(wrap=False)
        for label,box,start in ((self.reference_label,self.reference,"english"),(self.target_label,self.target,translation_target(shell.language))):
            for language in LANGUAGES:
                box.addItem(language,language)
            box.setCurrentIndex(LANGUAGES.index(start))
            top.addWidget(label);top.addWidget(box)
        self.find_button=ActionButton(role="primary");self.find_button.setObjectName("problemFind")
        self.find_button.clicked.connect(lambda *_:self.find())
        top.addWidget(self.find_button);top.addStretch(1)
        root.addLayout(top)
        self.status=plain_label();self.status.setObjectName("problemStatus")
        root.addWidget(self.status)
        split=QSplitter(Qt.Orientation.Vertical)
        split.setChildrenCollapsible(False)
        self.table=QTableWidget(0,len(COLUMNS));self.table.setObjectName("problemTable")
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        header=self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive);header.setStretchLastSection(True)
        for column,width in enumerate((250,200,330)):
            self.table.setColumnWidth(column,width)
        self.table.setMinimumHeight(170)
        self.table.currentCellChanged.connect(lambda r,_c,p,_p:self.make() if r!=p else None)
        split.addWidget(self.table)
        detail=QWidget()
        side=QVBoxLayout(detail);side.setContentsMargins(0,0,0,0)
        self.info=plain_label();self.info.setObjectName("problemInfo")
        side.addWidget(self.info)
        self.code=ReadOnlyText();self.code.setObjectName("problemCode");self.code.setMinimumHeight(180)
        self.code.setLineWrapMode(ReadOnlyText.LineWrapMode.NoWrap)
        side.addWidget(self.code,1)
        actions=QHBoxLayout()
        self.put_button=ActionButton(role="primary");self.put_button.setObjectName("problemPut")
        self.put_button.clicked.connect(lambda *_:self.put())
        self.copy_button=ActionButton();self.copy_button.setObjectName("problemCopy")
        self.copy_button.clicked.connect(lambda *_:QGuiApplication.clipboard().setText(self.code.toPlainText()))
        self.open_button=ActionButton();self.open_button.setObjectName("problemOpenBook")
        self.open_button.clicked.connect(lambda *_:self.show_book(self.reference.currentData(),self.target.currentData()))
        for button in (self.put_button,self.copy_button,self.open_button):
            actions.addWidget(button)
        actions.addStretch(1)
        side.addLayout(actions)
        split.addWidget(detail)
        root.addWidget(split,1)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        book.changed.connect(self.update_buttons)
        book.busy_changed.connect(self.update_buttons)
        self.translate()

    def say(self,key,/,**values):
        text=self.shell.ui("alpha.texttools."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("problems.intro"))
        self.reference_label.setText(self.shell.ui("alpha.translation.reference"));self.reference.setAccessibleName(self.reference_label.text())
        self.target_label.setText(self.shell.ui("alpha.translation.target"));self.target.setAccessibleName(self.target_label.text())
        for button,key in ((self.find_button,"problems.find"),(self.put_button,"problems.put"),(self.copy_button,"problems.copy"),(self.open_button,"problems.open")):
            button.setText(self.say(key));button.setAccessibleName(button.text())
        self.code.setAccessibleName(self.say("problems.code"))
        self.table.setHorizontalHeaderLabels([self.say("problems.col."+c) for c in COLUMNS])
        self.render()

    def present(self,reload=False):
        if reload:
            self.scan=self.made=None
            self.render()

    # -- reading --------------------------------------------------------
    def find(self):
        if self.reference.currentData()==self.target.currentData():
            self.status.setText(self.shell.ui("alpha.translation.distinct_languages"))
            return False
        self.scan=self.made=None
        self.render()
        return self.ask(SCAN_SCOPE,{})

    def make(self):
        self.made=None
        problem=self.problem()
        self.render_made()
        return problem is not None and self.ask(MAKE_SCOPE,{"kind":problem.kind,"source":str(problem.source_id),"path":problem.path})

    def ask(self,scope,filters):
        if self.bridge is None:
            self.status.setText(self.shell.ui("alpha.translation.no_data"))
            return False
        if not self.bridge.accepting or self.task_id is not None:
            self.queued=(scope,filters)          # only the latest wish counts
            return False
        self.queued=None
        languages=(self.scan.reference,self.scan.target) if scope==MAKE_SCOPE else (self.reference.currentData(),self.target.currentData())
        query=Query(scope,languages[1],filters={"reference":languages[0],**filters})
        try:
            self.task_id=self.bridge.submit(ReadCommand(ReadOperation.MODULE_READ,query=query,source_types=tuple(SOURCE_TYPES))).operation_id
        except ValueError:
            self.status.setText(self.shell.ui("status.task_request_rejected"))
            return False
        self.status.setText(self.say("problems.reading"))
        return True

    def completed(self,event,result):
        if event.task.operation_id==self.task_id:
            self.task_id=None
            if result.status is ResultStatus.OK and isinstance(result.data,TextScan):
                self.scan=result.data
                self.render()
            elif result.status is ResultStatus.OK and isinstance(result.data,MadeTexts):
                if self.scan is not None and result.data.problem==self.problem():
                    self.made=result.data
                self.render_made();self.summary()
            else:
                key="state.taskstate.cancelled" if result.status is ResultStatus.CANCELLED else \
                    result.errors[0].message_key if result.errors else "alpha.translation.failed"
                self.status.setText(self.shell.ui(key))
        if self.queued is not None and self.task_id is None:
            QTimer.singleShot(0,lambda:self.queued is not None and self.ask(*self.queued))

    # -- drawing --------------------------------------------------------
    def problem(self):
        rows=self.scan.problems if self.scan is not None else ()
        return rows[self.table.currentRow()] if 0<=self.table.currentRow()<len(rows) else None

    def source_name(self,source_id):
        panel=self.shell.read_panel
        row=next((r for r in (panel.rows if panel is not None else ()) if r.ref.source_id==source_id),None)
        return getattr(row,"display_name",None) or str(source_id)[:8]

    def render(self):
        rows=self.scan.problems if self.scan is not None else ()
        current=self.table.currentRow()
        self.table.blockSignals(True)
        self.table.setRowCount(len(rows))
        for i,p in enumerate(rows):
            for column,text in enumerate((self.say("problem."+p.kind.lower()),self.source_name(p.source_id),p.path or self.say("problems.data"),f"{p.count:,}" if p.count else "")):
                item=QTableWidgetItem(text);item.setToolTip(text)
                self.table.setItem(i,column,item)
        if not rows:
            self.table.setCurrentCell(-1,-1)
        elif current<0:
            self.table.clearSelection()
        self.table.blockSignals(False)
        self.summary()
        self.render_made()

    def summary(self):
        if self.scan is None:
            self.status.setText(self.say("problems.hint"))
            return
        text=self.say("problems.summary",count=len(self.scan.problems),mods=self.scan.sources) if self.scan.problems else \
            self.say("problems.none",mods=self.scan.sources) if self.scan.sources else self.say("problems.no_mods")
        if self.scan.unreadable:
            text+="\n"+self.say("problems.unreadable",names=", ".join(self.scan.unreadable[:5]))
        if self.scan.sources and not self.scan.base_game:
            text+="\n"+self.say("problems.no_base")
        self.status.setText(text)

    def render_made(self):
        problem=self.problem()
        lines=[]
        if problem is not None:
            lines.append(self.say("problem."+problem.kind.lower()+".help",language=self.desk.language(self.scan.target,UiWords(self.shell.language))))
        if self.made is not None:
            notes=dict(self.made.notes)
            lines+=[self.say("note."+code.lower(),count=f"{count:,}") for code,count in self.made.notes]
            if self.made.fixes:
                shown=[self.say("fix."+code.lower(),line=line,key=key or "?") for code,line,key in self.made.fixes[:MAX_FIXES]]
                left=notes.get("FIXES",0)-len(shown)
                lines+=shown+([self.say("fix.more",count=left)] if left>0 else [])
        self.info.setText("\n".join(lines))
        self.code.setPlainText(self.made.preview if self.made is not None else "")
        self.update_buttons()

    def update_buttons(self):
        idle=not self.book.edits.busy
        self.put_button.setEnabled(idle and self.made is not None)
        self.copy_button.setEnabled(self.made is not None)
        self.open_button.setEnabled(bool(self.book.texts))

    # -- storing --------------------------------------------------------
    def put(self):
        """Put the made XML into the book after one question."""
        made=self.made
        target=self.book.target() if made is not None else None
        if target is None:
            return self.cancelled()
        copy_id,token,title=target
        def approve(change):
            warnings=change.warnings if made.files else ()
            exists=any(code=="EXISTS" for code,_ in warnings)
            lines=[self.say("problems.confirm.files" if made.files else "problems.confirm.lines",
                path=made.files[0][0] if made.files else change.path,count=len(made.lines))]
            if exists:
                lines.append(self.say("problems.confirm.exists"))
            lines.append(self.book.edits.say("confirm.scope"))
            if not confirm(self,self.say("problems.put"),"\n\n".join(lines)):
                return self.cancelled()
            self.book.store(self.desk.apply,change,self.say("problems.done"))
        return self.book.run(lambda:self.desk.check_made(copy_id,token,made,title),approve)

    def cancelled(self):
        self.status.setText(self.book.edits.say("cancelled"))
        return False
