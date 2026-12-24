"""Resource Manager > texts > AI: a translation request to copy, the answer to paste, and what to store.

The program sends nothing. The texts are the rows of the translation table on the first tab, so its source,
languages, status and search decide what is asked.
"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QAbstractItemView,QGroupBox,QHBoxLayout,QHeaderView,QPlainTextEdit,QTableWidget,QTableWidgetItem,QVBoxLayout,QWidget
from dd_viewer.shared.models.languages import translation_target
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,ChoiceField,ReadOnlyText,SelectField,label as plain_label
from dd_viewer.frontend.ui_language import UiWords

COLUMNS=("text","source","answer","check")


class TextAiView(QWidget):
    """``rows()`` → (reference language, target language, ((TranslationRow, text shown now, changed here), ...))."""
    def __init__(self,shell,book,desk,rows):
        super().__init__()
        self.setObjectName("textAi")
        self.shell,self.book,self.desk,self.rows=shell,book,desk,rows
        self.languages=("english",translation_target(shell.language))
        self.batches=()
        self.replies={}                         # batch → Reply
        self.answers={}                         # batch → what stands in the answer field
        self.shown=-1
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label()
        root.addWidget(self.intro)
        self.status=plain_label();self.status.setObjectName("aiStatus")
        root.addWidget(self.status)
        ask=self.ask_box=QGroupBox();box=QVBoxLayout(ask)
        row=QHBoxLayout()
        self.batch=SelectField();self.batch.setObjectName("aiBatch")
        self.undone=ChoiceField();self.undone.setObjectName("aiUndone");self.undone.setChecked(True)
        self.copy_button=ActionButton(role="primary");self.copy_button.setObjectName("aiCopy")
        self.copy_button.clicked.connect(lambda *_:self.copy())
        row.addWidget(self.batch);row.addWidget(self.undone);row.addWidget(self.copy_button);row.addStretch(1)
        box.addLayout(row)
        self.request=ReadOnlyText();self.request.setObjectName("aiRequest");self.request.setMinimumHeight(150)
        box.addWidget(self.request)
        root.addWidget(ask)
        self.answer_box=QGroupBox();box=QVBoxLayout(self.answer_box)
        self.answer=QPlainTextEdit();self.answer.setObjectName("aiAnswer");self.answer.setTabChangesFocus(True);self.answer.setFixedHeight(90)
        self.read_button=ActionButton(role="primary");self.read_button.setObjectName("aiRead")
        self.read_button.clicked.connect(lambda *_:self.read())
        box.addWidget(self.answer)
        row=QHBoxLayout();row.addWidget(self.read_button);row.addStretch(1);box.addLayout(row)
        root.addWidget(self.answer_box)
        self.choose_box=QGroupBox();box=QVBoxLayout(self.choose_box)
        self.table=QTableWidget(0,len(COLUMNS));self.table.setObjectName("aiTable")
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().hide()
        self.table.setMinimumHeight(220)
        header=self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive);header.setStretchLastSection(True)
        for column,width in enumerate((240,260,300)):
            self.table.setColumnWidth(column,width)
        self.table.itemChanged.connect(lambda *_:self.update_buttons())
        box.addWidget(self.table)
        row=QHBoxLayout()
        self.put_button=ActionButton(role="primary");self.put_button.setObjectName("aiPut")
        self.put_button.clicked.connect(lambda *_:self.put())
        row.addWidget(self.put_button);row.addStretch(1);box.addLayout(row)
        root.addWidget(self.choose_box,1)
        self.batch.currentIndexChanged.connect(lambda *_:self.show_batch())
        self.undone.toggled.connect(lambda *_:self.present())
        book.busy_changed.connect(self.update_buttons)
        self.translate()

    def say(self,key,/,**values):
        text=self.shell.ui("alpha.texttools.ask."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"))
        for box,key in ((self.ask_box,"box_request"),(self.answer_box,"box_answer"),(self.choose_box,"box_choose")):
            box.setTitle(self.say(key))
        self.undone.setText(self.say("undone"))
        for button,key in ((self.copy_button,"copy"),(self.read_button,"read"),(self.put_button,"put")):
            button.setText(self.say(key));button.setAccessibleName(button.text())
        self.batch.setAccessibleName(self.say("batch_name"));self.request.setAccessibleName(self.say("box_request"))
        self.answer.setAccessibleName(self.say("box_answer"));self.answer.setPlaceholderText(self.say("answer_hint"))
        self.table.setHorizontalHeaderLabels([self.say("col."+c) for c in COLUMNS])
        for i in range(self.batch.count()):
            self.batch.setItemText(i,self.batch_name(i))
        self.shown=-1
        self.show_batch()

    def batch_name(self,index):
        return self.say("batch",number=index+1,total=len(self.batches),count=len(self.batches[index]))

    # -- request --------------------------------------------------------
    def present(self,_reload=False):
        """Entering the tab: ask about the rows the translation table shows now."""
        reference,target,rows=self.rows()
        self.languages=(reference,target)
        wanted=self.desk.batches(self.desk.asks((r,now) for r,now,changed in rows if not (self.undone.isChecked() and changed)))
        if wanted==self.batches:
            self.show_batch()
            return
        self.batches,self.replies,self.answers,self.shown=wanted,{},{},-1
        self.batch.blockSignals(True)
        self.batch.clear()
        for i in range(len(self.batches)):
            self.batch.addItem(self.batch_name(i),i)
        self.batch.blockSignals(False)
        self.show_batch()

    def asks(self):
        index=self.batch.currentIndex()
        return self.batches[index] if 0<=index<len(self.batches) else ()

    def show_batch(self):
        index=self.batch.currentIndex()
        if self.shown>=0:
            self.answers[self.shown]=self.answer.toPlainText()
        asks=self.asks()
        self.request.setPlainText(self.desk.request(asks,*self.languages,UiWords(self.shell.language)) if asks else "")
        if index!=self.shown:
            self.answer.setPlainText(self.answers.get(index,""))
        self.shown=index
        self.status.setText(self.say("count",count=sum(map(len,self.batches)),batches=len(self.batches)) if asks else self.say("nothing"))
        self.show_reply()

    def copy(self):
        QGuiApplication.clipboard().setText(self.request.toPlainText())
        self.status.setText(self.say("copied"))

    # -- answer ---------------------------------------------------------
    def read(self):
        reply=self.desk.reply(self.asks(),*self.languages,self.answer.toPlainText())
        if reply is None:
            self.status.setText(self.say("bad_answer"))
            return False
        self.replies[self.batch.currentIndex()]=reply
        self.show_reply()
        text=self.say("answered",count=len(reply.candidates))
        if reply.missing:
            text+=" "+self.say("missing",numbers=", ".join(map(str,reply.missing[:20])))
        if reply.dropped:
            text+=" "+self.say("dropped",count=reply.dropped)
        self.status.setText(text)
        return True

    def warning(self,warning):
        return self.say("warning.term",word=warning[1],wanted=warning[2]) if isinstance(warning,tuple) else self.say("warning."+warning.lower())

    def show_reply(self):
        reply,asks=self.replies.get(self.batch.currentIndex()),self.asks()
        candidates=reply.candidates if reply is not None else ()
        self.table.blockSignals(True)
        self.table.setRowCount(len(candidates))
        for i,c in enumerate(candidates):
            ask=asks[c.number-1]
            about=self.desk.about(ask.key,UiWords(self.shell.language),[a.key for a in asks])
            cells=(f"{c.number}. {about}",ask.source,c.text,"\n".join(map(self.warning,c.warnings)) or self.say("fine"))
            for column,text in enumerate(cells):
                item=QTableWidgetItem(text);item.setToolTip(ask.key if column==0 else text)
                flags=Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsSelectable
                if column==0:
                    # Only an answer with changed marks or no text waits for a look before it is stored.
                    item.setCheckState(Qt.CheckState.Unchecked if {"TOKENS","EMPTY"}&set(w for w in c.warnings if isinstance(w,str)) else Qt.CheckState.Checked)
                    flags|=Qt.ItemFlag.ItemIsUserCheckable
                if column==2:
                    flags|=Qt.ItemFlag.ItemIsEditable
                item.setFlags(flags)
                self.table.setItem(i,column,item)
        self.table.blockSignals(False)
        self.update_buttons()

    def chosen(self):
        reply=self.replies.get(self.batch.currentIndex())
        return {c.number:self.table.item(i,2).text() for i,c in enumerate(reply.candidates if reply is not None else ())
            if self.table.item(i,0).checkState()==Qt.CheckState.Checked and self.table.item(i,2).text().strip()}

    def update_buttons(self):
        self.copy_button.setEnabled(bool(self.asks()))
        self.read_button.setEnabled(bool(self.asks()))
        self.put_button.setEnabled(not self.book.edits.busy and bool(self.chosen()))

    def put(self):
        chosen,asks,language=self.chosen(),self.asks(),self.languages[1]
        target=self.book.target() if chosen else None
        if target is None:
            return self.cancelled()
        copy_id,token,title=target
        def approve(change):
            if not confirm(self,self.say("put"),"\n\n".join((self.say("confirm",count=len(chosen)),self.book.edits.say("confirm.scope")))):
                return self.cancelled()
            self.book.store(self.desk.apply,change,self.say("done",count=len(chosen)))
        return self.book.run(lambda:self.desk.check_lines(copy_id,token,language,asks,chosen,title),approve)

    def cancelled(self):
        self.status.setText(self.book.edits.say("cancelled"))
        return False
