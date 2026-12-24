"""Resource Manager > texts > fonts: the game's fonts per language, missing letters, and replacing one.

A finished font (.fnt with its .tga pages) made in another program can take the place of a font file
of the game. It goes to the book chosen above; no letters are made here.
"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFileDialog,QHBoxLayout,QLabel,QTableWidgetItem,QVBoxLayout,QWidget
from dd_viewer.frontend.app.text_colours_view import TextColoursView
from dd_viewer.frontend.app.translation_panel import LANGUAGES
from dd_viewer.shared.models.languages import translation_target
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,SelectField,TextField,label as plain_label
from dd_viewer.shared.models.game_fonts import FONTS_SCOPE,MAX_SAMPLE,SAMPLE_SCOPE

COLUMNS=("font","role","face","letters","missing","mine","file")
BUTTONS=("sample","replace","reset")
MAX_NAMES=60


class TextFontsView(QWidget):
    def __init__(self,shell,book,service,ask,show_text):
        super().__init__()
        self.setObjectName("textFonts")
        self.shell,self.book,self.service,self.ask=shell,book,service,ask
        self.page=None
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label();self.intro.setWordWrap(True)
        root.addWidget(self.intro)
        top=QHBoxLayout()
        self.language_label=plain_label()
        self.language=SelectField();self.language.setObjectName("fontLanguage")
        for language in LANGUAGES:
            self.language.addItem(language,language)
        self.language.setCurrentIndex(LANGUAGES.index(translation_target(shell.language)))
        self.sample_text=TextField();self.sample_text.setObjectName("fontSampleText");self.sample_text.setMaxLength(MAX_SAMPLE)
        self.sample_text.returnPressed.connect(self.show_sample)
        top.addWidget(self.language_label);top.addWidget(self.language);top.addWidget(self.sample_text,1)
        root.addLayout(top)
        actions=QHBoxLayout()
        self.buttons={}
        for key,slot in zip(BUTTONS,(self.show_sample,self.replace,self.reset)):
            button=ActionButton(role="primary" if key=="replace" else None)
            button.setObjectName("font_"+key)
            button.clicked.connect(lambda *_,run=slot:run())
            actions.addWidget(button)
            self.buttons[key]=button
        actions.addStretch(1)
        root.addLayout(actions)
        self.status=plain_label();self.status.setObjectName("fontStatus");self.status.setWordWrap(True)
        root.addWidget(self.status)
        self.sample=QLabel();self.sample.setObjectName("fontSample");self.sample.setMinimumHeight(64)
        self.sample.setStyleSheet("background:#17130f;padding:8px;")
        root.addWidget(self.sample)
        body=QHBoxLayout()
        self.table=TextColoursView._table("fontTable",len(COLUMNS),(120,105,130,70,85,55))
        self.table.setMinimumHeight(330)
        self.missing=TextColoursView._table("fontMissing",3,(60,70))
        side=QVBoxLayout()
        self.info=plain_label();self.info.setWordWrap(True);self.info.setMinimumWidth(240)
        side.addWidget(self.info);side.addWidget(self.missing,1)
        body.addWidget(self.table,3);body.addLayout(side,2)
        root.addLayout(body,1)
        self.language.currentIndexChanged.connect(lambda *_:self.request())
        self.table.currentCellChanged.connect(lambda r,_c,p,_p:self.show_row() if r!=p else None)
        self.missing.cellDoubleClicked.connect(lambda r,_c:show_text(self.missing.item(r,2).text()))
        book.changed.connect(self.render)
        book.busy_changed.connect(self.update_buttons)
        self.render()

    def say(self,name,**values):
        text=self.shell.ui("alpha.resource.font."+name)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"))
        self.language_label.setText(self.say("language"));self.language.setAccessibleName(self.language_label.text())
        self.sample_text.setPlaceholderText(self.say("sample_text"));self.sample_text.setAccessibleName(self.sample_text.placeholderText())
        if not self.sample_text.text():
            self.sample_text.setText(self.say("sample_default"))
        for key,button in self.buttons.items():
            button.setText(self.say("button."+key));button.setAccessibleName(button.text())
        self.table.setHorizontalHeaderLabels([self.say("col."+c) for c in COLUMNS])
        self.missing.setHorizontalHeaderLabels([self.say("col."+c) for c in ("letter","texts","key")])
        self.render()

    # -- reading --------------------------------------------------------
    def present(self,reload):
        if reload or self.page is None:
            self.request()

    def request(self):
        return self.ask(FONTS_SCOPE,{},self.language.currentData())

    def show_page(self,page):
        self.page=page
        self.sample.clear()
        self.render()
        lost=sum(1 for _,_,total in page.missing if total)
        self.status.setText(self.say("summary",files=len(page.rows),texts=page.texts,fonts=lost) if page.rows else self.say("empty"))

    def rows(self):
        return self.page.rows if self.page is not None else ()

    def selected(self):
        index=self.table.currentRow()
        return self.rows()[index] if 0<=index<len(self.rows()) else None

    def mine(self,row):
        """The font the book has in place of this file."""
        return next((font for path,font in self.book.fonts.items() if path.casefold()==row.path.casefold()),None)

    def render(self):
        keep=max(0,self.table.currentRow())
        missing={font:total for font,_,total in (self.page.missing if self.page is not None else ())}
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows()))
        for i,row in enumerate(self.rows()):
            for column,text in enumerate((self.say("name."+row.font) if row.font in NAMES else row.font,self.say("role."+row.role.lower()),
                    self.say("problem."+row.problem.lower()) if row.problem else f"{row.face} {row.size}",
                    f"{row.letters:,}",str(missing.get(row.font,0)),self.say("changed") if self.mine(row) else "",row.path)):
                item=QTableWidgetItem(text)
                item.setToolTip(text)
                self.table.setItem(i,column,item)
        if self.rows():
            self.table.setCurrentCell(min(keep,len(self.rows())-1),0)
        self.table.blockSignals(False)
        self.show_row()

    def show_row(self):
        row=self.selected()
        letters,total=next(((l,t) for font,l,t in self.page.missing if font==row.font),((),0)) if row is not None else ((),0)
        lines=[]
        if row is not None:
            lines=[row.font,self.say("places",count=len(row.places),names=", ".join(row.places[:12])+(" …" if len(row.places)>12 else ""))]
            if row.lost_pages:
                lines.append(self.say("lost_pages",names=", ".join(row.lost_pages[:5])))
            mine=self.mine(row)
            if mine:
                lines.append(self.say("in_book",face=mine.face,size=mine.size,letters=len(mine.letters)))
            lines.append(self.say("missing",count=total) if total else self.say("complete"))
        self.info.setText("\n".join(lines))
        self.missing.setVisible(bool(letters))
        self.missing.setRowCount(len(letters))
        for i,found in enumerate(letters):
            for column,text in enumerate((found.letter,str(found.texts),found.key)):
                self.missing.setItem(i,column,QTableWidgetItem(text))
        self.update_buttons()

    def update_buttons(self):
        row,idle=self.selected(),not self.book.edits.busy
        self.buttons["sample"].setEnabled(row is not None and not row.problem and (idle or not self.mine(row)))
        self.buttons["replace"].setEnabled(idle and row is not None)
        self.buttons["reset"].setEnabled(idle and row is not None and self.mine(row) is not None)

    # -- sample ---------------------------------------------------------
    def show_sample(self):
        """The line as the book's font draws it, else as the game's files of this font do."""
        row,text=self.selected(),self.sample_text.text()
        if row is None or not text.strip():
            return False
        if self.mine(row):
            view=self.book.view
            return self.book.run(lambda:self.service.sample(view.copy_id,row.path,text),self.show_png)
        paths=tuple(r.path for r in self.rows() if r.font==row.font and not r.problem)
        return self.ask(SAMPLE_SCOPE,{"paths":paths,"text":text},self.language.currentData())

    def show_drawn(self,found):
        self.show_png(found.png)
        self.status.setText(self.say("sample_missing",letters=found.missing) if found.missing else self.say("sample_done"))

    def show_png(self,png):
        pixmap=QPixmap()
        pixmap.loadFromData(png)
        self.sample.setPixmap(pixmap.scaledToWidth(self.sample.width()-20,Qt.TransformationMode.SmoothTransformation)
            if pixmap.width()>self.sample.width()-20>0 else pixmap)

    # -- changes --------------------------------------------------------
    def replace(self):
        row=self.selected()
        picked,_=QFileDialog.getOpenFileName(self,self.say("button.replace"),"",self.say("filter")+" (*.fnt)")
        target=self.book.target() if picked else None
        if target is None:
            return self.cancelled()
        copy_id,token,title=target
        missing="".join(l.letter for font,letters,_ in self.page.missing if font==row.font for l in letters)
        def approve(change):
            lines=[self.say("confirm",path=row.path,face=change.face,letters=change.letters)]
            if change.filled:
                lines.append(self.say("filled",count=change.filled))
            lines+=[self.say("warning."+w.lower(),count=len(change.lost),letters=change.lost[:MAX_NAMES]) for w in change.warnings]
            lines.append(self.book.edits.say("confirm.scope"))
            if not confirm(self,self.say("button.replace"),"\n\n".join(lines)):
                return self.cancelled()
            self.book.store(self.service.apply,change,self.say("done",path=row.path))
        return self.book.run(lambda:self.service.check_replace(copy_id,token,row.path,picked,
            needed=row.needed,missing=missing,title=title),approve)

    def reset(self):
        row,view=self.selected(),self.book.view
        def approve(change):
            if not confirm(self,self.say("button.reset"),self.say("confirm_reset",path=row.path)):
                return self.cancelled()
            self.book.store(self.service.apply,change,self.say("reset_done",path=row.path))
        return self.book.run(lambda:self.service.check_reset(view.copy_id,view.token,row.path),approve)

    def cancelled(self):
        self.status.setText(self.book.edits.say("cancelled"))
        return False


NAMES=("ubuntu_small","ubuntu_medium","dwarven_axe_medium","dwarven_axe_large","popup","pips")
