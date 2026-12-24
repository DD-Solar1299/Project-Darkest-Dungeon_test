"""Resource Manager > texts > translation: the translation table with editing into the open book.

The text on the right is written straight into the book chosen above. Unsaved texts are kept while the
user looks at other rows. The preview shows the game's text colours, those of the book included.
"""
from html import escape
import re
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout,QLabel,QMenu,QTableWidgetItem
from dd_viewer.frontend.app.text_colours_view import swatch
from dd_viewer.frontend.app.translation_panel import PAGE,TranslationPanel
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton
from dd_viewer.shared.models.text_colours import resolve
from dd_viewer.frontend.ui_language import UiWords

MAX_MENU=40
BOOK="book"
MAX_WORDS=12
_TAG=re.compile(r"\{colour_start\|([^{}|]+)\}|\{colour_end\}")


def coloured(text,colours):
    """Rich text with the game's colour marks applied; an unknown name is underlined."""
    out,end,depth=[],0,0
    for m in _TAG.finditer(text):
        out.append(escape(text[end:m.start()]));end=m.end()
        if m[1]:
            rgba=resolve(m[1],colours)
            style="color:rgb({},{},{})".format(*rgba[:3]) if rgba else "text-decoration:underline"
            out.append(f'<span style="{style}">');depth+=1
        elif depth:
            out.append("</span>");depth-=1
    out.append(escape(text[end:])+"</span>"*depth)
    return "".join(out).replace("\\n","<br>").replace("\n","<br>")


class TextTranslationView(TranslationPanel):
    def __init__(self,shell,bridge,book,service,colours,glossary,desk):
        self.book,self.service,self.colours,self.glossary,self.desk=book,service,colours,glossary,desk
        self.drafts={}                      # (language, source, file, key, occurrence) -> unsaved text
        self.current=None
        self.filling=True
        super().__init__(shell,bridge)
        self.setObjectName("textTranslation")
        self.detail_target.setReadOnly(False)
        self.preview=QLabel();self.preview.setObjectName("textPreview");self.preview.setWordWrap(True)
        self.preview.setTextFormat(Qt.TextFormat.RichText);self.preview.setMinimumHeight(40)
        self.preview.setStyleSheet("background:#17130f;color:#d8d0c4;font-size:16px;padding:8px;")
        self.words=QLabel();self.words.setObjectName("textWords");self.words.setWordWrap(True)
        self.words.setTextFormat(Qt.TextFormat.RichText)
        self.words.linkActivated.connect(self.put_word)
        self.save_button=ActionButton(role="primary");self.save_button.setObjectName("textSave")
        self.save_button.clicked.connect(lambda *_:self.save())
        self.colour_button=ActionButton();self.colour_button.setObjectName("textColour")
        self.colour_button.clicked.connect(lambda *_:self.choose_colour())
        self.reset_button=ActionButton();self.reset_button.setObjectName("textReset")
        self.reset_button.clicked.connect(lambda *_:self.reset())
        layout=self.detail_target.parentWidget().layout()
        actions=QHBoxLayout()
        for button in (self.save_button,self.colour_button,self.reset_button):
            actions.addWidget(button)
        actions.addStretch(1)
        layout.insertWidget(2,self.preview)
        layout.insertWidget(3,self.words)
        layout.insertLayout(4,actions)
        self.detail_target.textChanged.connect(self.edited)
        book.changed.connect(self.book_changed)
        glossary.changed=self.update_words
        book.busy_changed.connect(self.update_buttons)
        self.filling=False
        self.translate()

    def say(self,name,**values):
        text=self.ui("alpha.resource.edit_text."+name)
        return text.format(**values) if values else text

    def translate(self):
        super().translate()
        if hasattr(self,"save_button"):
            for button,key in ((self.save_button,"save"),(self.colour_button,"colour"),(self.reset_button,"reset")):
                button.setText(self.say(key));button.setAccessibleName(button.text())
            self.detail_source.setAccessibleName(self.ui("alpha.translation.col.reference"))
            self.detail_target.setAccessibleName(self.ui("alpha.translation.col.target"))

    # -- the book as a source -------------------------------------------
    def fill_sources(self):
        """The texts of the open book can be translated too, such as those made from a .loc2."""
        mine=self.source.currentData()==BOOK
        super().fill_sources()
        self.source.blockSignals(True)
        self.source.insertItem(1,self.ui("alpha.texttools.book_source"),BOOK)
        if mine:
            self.source.setCurrentIndex(1)
        self.source.blockSignals(False)

    def show_book(self,reference,target):
        self.fill_sources()
        self.query.clear()
        for box,value in ((self.reference,reference),(self.target,target),(self.source,BOOK),(self.status_filter,"ALL")):
            box.blockSignals(True)
            box.setCurrentIndex(max(0,box.findData(value)))
            box.blockSignals(False)
        self.loaded=False

    def request(self,offset):
        if self.source.currentData()!=BOOK:
            return super().request(offset)
        reference,target=self.reference.currentData(),self.target.currentData()
        if reference==target:
            self.status.setText(self.ui("alpha.translation.distinct_languages"))
            return False
        self.task_id=self.queued=None           # an answer for the registered sources comes too late now
        self.loaded=True
        self.show_page(self.desk.book_page(self.book.texts,reference,target,self.status_filter.currentData() or "ALL",
            self.query.text(),offset,PAGE,self.ui("alpha.texttools.book_source")))
        return True

    def shown_rows(self):
        """(reference, target, ((row, text now, changed here), ...)) of the page on screen."""
        page=self.page
        if page is None:
            return self.reference.currentData(),self.target.currentData(),()
        mine=self.source.currentData()==BOOK
        return page.source_language,page.target_language,tuple((r,self.text_of(r),self.draft_key(r) in self.drafts or
            (r.status in ("OK","MULTI") if mine else self.book_text(r) is not None)) for r in page.rows)

    # -- rows -----------------------------------------------------------
    def draft_key(self,row):
        return self.page.target_language,row.source_id,row.file_path,row.key,row.occurrence

    def book_text(self,row):
        texts=self.book.texts.get((self.page.target_language,row.key),())
        return texts[row.occurrence] if row.occurrence<len(texts) else None

    def text_of(self,row):
        draft,mine=self.drafts.get(self.draft_key(row)),self.book_text(row)
        return draft if draft is not None else row.target_text if mine is None else mine

    def show_page(self,page):
        super().show_page(page)
        for i in range(len(page.rows)):
            self.mark(i)

    def mark(self,index):
        """Show the text as it stands now and where it is from."""
        row=self.page.rows[index]
        state=self.ui("alpha.translation.status."+row.status.lower())
        if self.draft_key(row) in self.drafts:
            state=self.say("draft")
        elif self.source.currentData()!=BOOK and self.book_text(row) is not None:
            state=self.say("in_book")
        for column,text in ((2,self.text_of(row)),(3,state)):
            item=QTableWidgetItem(text.replace("\n"," ⏎ ")[:300])
            item.setToolTip(row.source_label)
            self.table.setItem(index,column,item)

    def show_row(self,index):
        self.filling=True
        super().show_row(index)
        self.edit_button.hide()             # the book is edited here, not in the Workspace editor
        rows=self.page.rows if self.page is not None else ()
        self.current=index if 0<=index<len(rows) else None
        if self.current is not None:
            self.detail_target.setPlainText(self.text_of(rows[index]))
            key=rows[index].key
            rules=self.desk.rules(key,self.page.target_language,UiWords(self.shell.language))
            self.detail_meta.setText("\n".join([self.desk.about(key,UiWords(self.shell.language),[r.key for r in rows]),self.detail_meta.text(),
                *([self.ui("alpha.texttools.rules").format(text=" ".join(rule for _,rule in rules))] if rules else [])]))
        self.filling=False
        self.update_preview()

    def edited(self):
        if self.filling or self.current is None:
            return
        row,text=self.page.rows[self.current],self.detail_target.toPlainText()
        key,mine=self.draft_key(row),self.book_text(row)
        if text==(row.target_text if mine is None else mine):
            self.drafts.pop(key,None)
        else:
            self.drafts[key]=text
        self.mark(self.current)
        self.update_preview()

    def update_preview(self):
        if not hasattr(self,"preview"):
            return
        text=self.detail_target.toPlainText() if self.current is not None else ""
        self.preview.setText(coloured(text,self.colours.effective))
        self.preview.setVisible(bool(text))
        self.update_words()
        self.update_buttons()

    def terms(self):
        """(words of the original in the word list, those the translation does not use)."""
        if self.current is None or self.page is None or self.page.source_language==self.page.target_language:
            return (),()
        finder=self.glossary.finder(self.page.source_language,self.page.target_language)
        text=self.page.rows[self.current].source_text
        return finder.find(text),finder.missing(text,self.detail_target.toPlainText())

    def update_words(self):
        found,missing=self.terms()
        self.found_words=found
        self.words.setVisible(bool(found))
        self.words.setText(self.say("words")+" "+" · ".join(
            f'{escape(t.source)} → <a href="{i}" style="color:#e8a95b">{escape(t.target)}</a>'
            +(" "+(self.say("word_fixed") if t.fixed else self.say("word_missing")) if t in missing else " ✓")
            for i,t in enumerate(found[:MAX_WORDS])))

    def put_word(self,index):
        self.detail_target.textCursor().insertText(self.found_words[int(index)].target)
        self.detail_target.setFocus()

    def update_buttons(self):
        row=self.page.rows[self.current] if self.current is not None else None
        idle=not self.book.edits.busy
        self.save_button.setEnabled(idle and row is not None and self.draft_key(row) in self.drafts)
        self.colour_button.setEnabled(row is not None and bool(self.colours.effective))
        self.reset_button.setEnabled(row is not None and (self.draft_key(row) in self.drafts
            or idle and self.book_text(row) is not None))

    def book_changed(self):
        if self.source.currentData()==BOOK and self.loaded:
            self.request(self.offset)
        if self.page is not None:
            for i in range(len(self.page.rows)):
                self.mark(i)
            self.show_row(self.table.currentRow())

    # -- changes --------------------------------------------------------
    def choose_colour(self):
        menu=QMenu(self)
        uses=dict(self.colours.page.uses) if self.colours.page is not None else {}
        names=sorted((n for n in self.colours.effective if resolve(n,self.colours.effective)),
            key=lambda n:(n not in self.book.colours,-uses.get(n,0),n.casefold()))
        for name in names[:MAX_MENU]:
            action=menu.addAction(swatch(resolve(name,self.colours.effective)),name)
            action.triggered.connect(lambda *_,n=name:self.put_colour(n))
        menu.exec(self.colour_button.mapToGlobal(self.colour_button.rect().bottomLeft()))

    def put_colour(self,name):
        """Wrap the selected words, or the place of the cursor, in the colour's marks."""
        cursor=self.detail_target.textCursor()
        words=cursor.selectedText().replace("\u2029","\n")
        cursor.insertText("{colour_start|"+name+"}"+words+"{colour_end}")
        self.detail_target.setFocus()

    def save(self):
        if self.current is None:
            return False
        row,language=self.page.rows[self.current],self.page.target_language
        text,key=self.detail_target.toPlainText(),self.draft_key(row)
        target=self.book.target()
        if target is None:
            self.status.setText(self.book.edits.say("cancelled"))
            return False
        copy_id,token,title=target
        unused=[t for t in self.terms()[1] if t.fixed]
        def approve(change):
            if (change.warnings or unused) and not confirm(self,self.say("save"),"\n\n".join(
                    [self.say("warning."+w.lower()) for w in change.warnings]+
                    [self.say("warning.words",words=", ".join(f"{t.source} → {t.target}" for t in unused[:MAX_WORDS]))]*bool(unused)+[self.say("save_anyway")])):
                self.status.setText(self.book.edits.say("cancelled"))
                return
            self.drafts.pop(key,None)
            self.book.store(self.service.apply,change,self.say("saved",key=row.key))
        return self.book.run(lambda:self.service.check_set(copy_id,token,language,row.key,row.occurrence,text,
            reference=row.source_text,others=row.siblings,title=title),approve)

    def reset(self):
        """First throw the unsaved text away; without one, take the book's text out."""
        row,language=self.page.rows[self.current],self.page.target_language
        if self.drafts.pop(self.draft_key(row),None) is not None:
            self.mark(self.current);self.show_row(self.current)
            return True
        view=self.book.view
        def approve(change):
            if confirm(self,self.say("reset"),self.say("confirm_reset",key=row.key)):
                self.book.store(self.service.apply,change,self.say("reset_done",key=row.key))
            else:
                self.status.setText(self.book.edits.say("cancelled"))
        return self.book.run(lambda:self.service.check_reset(view.copy_id,view.token,language,row.key),approve)
