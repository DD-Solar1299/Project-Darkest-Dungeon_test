"""Resource Manager > texts > word list: how words and names are always translated.

The list is the user's own and is shared by every book. The translation tab shows its words under a
text; here it is edited, filled from a file or from the game's own names, and compared with the
translations of the registered game and mods.
"""
import csv
from pathlib import Path
from PySide6.QtWidgets import QCheckBox,QFileDialog,QHBoxLayout,QTableWidgetItem,QVBoxLayout,QWidget
from dd_viewer.frontend.app.text_colours_view import TextColoursView
from dd_viewer.frontend.app.translation_panel import LANGUAGES
from dd_viewer.shared.models.languages import translation_target
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,SelectField,TextField,label as plain_label
from dd_viewer.shared.models.glossary import CHECK_SCOPE,MAX_NOTE,MAX_WORD,NAMES_SCOPE,Term,TermFinder

COLUMNS=("source","target","fixed","note")
FOUND=("source","expected","text","key")
BUTTONS=("save","new","delete","names","check","import","export")
MAX_CSV=16*1024*1024


class TextGlossaryView(QWidget):
    def __init__(self,shell,service,ask,show_text):
        super().__init__()
        self.setObjectName("textGlossary")
        self.shell,self.service,self.ask=shell,service,ask
        self.shown=()                           # terms in the table
        self.changed=lambda:None                # the translation tab shows the words too
        self.finders={}
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label();self.intro.setWordWrap(True)
        root.addWidget(self.intro)
        top=QHBoxLayout()
        self.reference_label,self.language_label=plain_label(),plain_label()
        self.reference=SelectField();self.reference.setObjectName("glossaryReference")
        self.language=SelectField();self.language.setObjectName("glossaryLanguage")
        for box,start in ((self.reference,"english"),(self.language,translation_target(shell.language))):
            for language in LANGUAGES:
                box.addItem(language,language)
            box.setCurrentIndex(LANGUAGES.index(start))
            box.currentIndexChanged.connect(lambda *_:self.render())
        self.query=TextField();self.query.setObjectName("glossaryQuery")
        self.query.textChanged.connect(lambda *_:self.render())
        for widget in (self.reference_label,self.reference,self.language_label,self.language):
            top.addWidget(widget)
        top.addWidget(self.query,1)
        root.addLayout(top)
        edit=QHBoxLayout()
        self.word=TextField();self.word.setObjectName("glossaryWord");self.word.setMaxLength(MAX_WORD)
        self.translation=TextField();self.translation.setObjectName("glossaryTranslation");self.translation.setMaxLength(MAX_WORD)
        self.note=TextField();self.note.setObjectName("glossaryNote");self.note.setMaxLength(MAX_NOTE)
        self.fixed=QCheckBox();self.fixed.setObjectName("glossaryFixed")
        for widget,stretch in ((self.word,2),(self.translation,2),(self.note,2),(self.fixed,0)):
            edit.addWidget(widget,stretch)
        root.addLayout(edit)
        actions=QHBoxLayout()
        slots=dict(zip(BUTTONS,(self.save,self.clear,self.delete,self.ask_names,self.ask_check,self.load_file,self.save_file)))
        self.buttons={}
        for key in BUTTONS:
            button=ActionButton(role="primary" if key=="save" else None)
            button.setObjectName("glossary_"+key)
            button.clicked.connect(lambda *_,run=slots[key]:run())
            actions.addWidget(button)
            self.buttons[key]=button
        actions.addStretch(1)
        root.addLayout(actions)
        self.status=plain_label();self.status.setObjectName("glossaryStatus");self.status.setWordWrap(True)
        root.addWidget(self.status)
        self.table=TextColoursView._table("glossaryTable",len(COLUMNS),(260,260,70))
        self.table.setMinimumHeight(260)
        self.table.currentCellChanged.connect(lambda r,_c,p,_p:self.pick() if r!=p else None)
        root.addWidget(self.table,3)
        self.found=TextColoursView._table("glossaryFound",len(FOUND),(170,170,420))
        self.found.setMinimumHeight(180);self.found.hide()
        self.found.cellDoubleClicked.connect(lambda r,_c:show_text(self.found.item(r,3).text()))
        root.addWidget(self.found,2)
        self.word.textChanged.connect(lambda *_:self.update_buttons())
        self.translation.textChanged.connect(lambda *_:self.update_buttons())

    def say(self,name,**values):
        text=self.shell.ui("alpha.resource.glossary."+name)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"))
        self.reference_label.setText(self.say("reference"));self.language_label.setText(self.say("language"))
        self.reference.setAccessibleName(self.reference_label.text());self.language.setAccessibleName(self.language_label.text())
        for field,key in ((self.query,"query"),(self.word,"col.source"),(self.translation,"col.target"),(self.note,"col.note")):
            field.setPlaceholderText(self.say(key));field.setAccessibleName(field.placeholderText())
        self.fixed.setText(self.say("fixed"));self.fixed.setToolTip(self.say("fixed_help"))
        for key,button in self.buttons.items():
            button.setText(self.say("button."+key));button.setAccessibleName(button.text())
        self.buttons["check"].setToolTip(self.say("check_help"))
        self.table.setHorizontalHeaderLabels([self.say("col."+c) for c in COLUMNS])
        self.found.setHorizontalHeaderLabels([self.say("found."+c) for c in FOUND])
        self.render()

    def pair(self):
        return self.reference.currentData(),self.language.currentData()

    def finder(self,reference,language):
        """The words of a language pair, ready to look for; kept until the list changes."""
        pair=reference,language
        if pair not in self.finders:
            self.finders[pair]=TermFinder(self.service.terms(*pair),reference)
        return self.finders[pair]

    # -- the list -------------------------------------------------------
    def present(self,_reload):
        self.render()

    def selected(self):
        index=self.table.currentRow()
        return self.shown[index] if 0<=index<len(self.shown) else None

    def render(self,keep=None):
        terms,query=self.service.terms(*self.pair()),self.query.text().strip().casefold()
        self.shown=tuple(t for t in terms if query in t.source.casefold() or query in t.target.casefold() or query in t.note.casefold())
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.shown))
        for i,term in enumerate(self.shown):
            for column,text in enumerate((term.source,term.target,self.say("yes") if term.fixed else "",term.note)):
                item=QTableWidgetItem(text)
                item.setToolTip(text)
                self.table.setItem(i,column,item)
        index=next((i for i,t in enumerate(self.shown) if keep is not None and t.key==keep.key),-1)
        self.table.setCurrentCell(index,0 if index>=0 else -1)
        self.table.blockSignals(False)
        same=self.pair()[0]==self.pair()[1]
        self.status.setText(self.say("unreadable") if self.service.load_failed else self.say("same_language") if same
            else self.say("count",shown=len(self.shown),total=len(terms)))
        self.update_buttons()

    def update_buttons(self):
        usable=not self.service.load_failed and self.pair()[0]!=self.pair()[1]
        self.buttons["save"].setEnabled(usable and bool(self.word.text().strip() and self.translation.text().strip()))
        self.buttons["delete"].setEnabled(usable and self.selected() is not None)
        for key in ("names","import"):
            self.buttons[key].setEnabled(usable)
        for key in ("check","export"):
            self.buttons[key].setEnabled(usable and bool(self.service.terms(*self.pair())))

    def pick(self):
        term=self.selected()
        if term is not None:
            self.word.setText(term.source);self.translation.setText(term.target)
            self.note.setText(term.note);self.fixed.setChecked(term.fixed)
        self.update_buttons()

    def clear(self):
        self.table.setCurrentCell(-1,-1)
        for field in (self.word,self.translation,self.note):
            field.clear()
        self.fixed.setChecked(False)
        self.word.setFocus()

    # -- changes --------------------------------------------------------
    def write(self,change,message,keep=None):
        try:
            result=change()
        except (OSError,ValueError):
            self.status.setText(self.say("not_saved"))
            return False
        self.finders.clear()
        self.render(keep)
        self.status.setText(message(result))
        self.changed()
        return True

    def save(self):
        term=Term(*self.pair(),self.word.text().strip(),self.translation.text().strip(),self.fixed.isChecked(),self.note.text().strip())
        before=self.selected()
        other=next((t for t in self.service.terms(*self.pair()) if t.key==term.key and (before is None or before.key!=t.key)),None)
        if other is not None and other.target!=term.target and not confirm(self,self.say("button.save"),
                self.say("confirm_replace",word=other.source,old=other.target,new=term.target)):
            return False
        return self.write(lambda:self.service.put(term,before),lambda _:self.say("saved",word=term.source),term)

    def delete(self):
        term=self.selected()
        if not confirm(self,self.say("button.delete"),self.say("confirm_delete",word=term.source)):
            return False
        return self.write(lambda:self.service.remove((term,)),lambda _:self.say("deleted",word=term.source))

    def add_all(self,terms,**values):
        """Words the list already has stay as the user wrote them."""
        return self.write(lambda:self.service.add_new(terms),
            lambda added:self.say("added",added=added,kept=len(terms)-added,**values))

    # -- files ----------------------------------------------------------
    def load_file(self):
        picked,_=QFileDialog.getOpenFileName(self,self.say("button.import"),"","CSV (*.csv)")
        if not picked:
            return False
        try:
            if Path(picked).stat().st_size>MAX_CSV:
                raise ValueError("file too large")
            terms,bad=self.service.read_csv(Path(picked).read_bytes(),*self.pair())
        except (OSError,ValueError,csv.Error):
            self.status.setText(self.say("bad_file"))
            return False
        return self.add_all(terms,left=bad)

    def save_file(self):
        from dd_viewer.backend.settings.new_file import refused_folder,write_new
        from dd_viewer.modules import app_context
        folder=QFileDialog.getExistingDirectory(self,self.say("button.export"))
        if not folder:
            return False
        try:
            if refused_folder(folder,guard=app_context().protected_roots):
                self.status.setText(self.say("bad_folder"))
                return False
            path=write_new(folder,"glossary_{}_{}".format(*self.pair()),".csv",self.service.export_csv(*self.pair()))
        except OSError:
            self.status.setText(self.say("not_saved"))
            return False
        self.status.setText(self.say("exported",path=path))
        return True

    # -- the registered game and mods -------------------------------------
    def ask_names(self):
        return self.ask(NAMES_SCOPE,{"reference":self.pair()[0]},self.pair()[1])

    def show_names(self,names):
        if not names.terms:
            self.status.setText(self.say("no_names"))
            return False
        have={t.key for t in self.service.terms(*self.pair())}
        new=[t for t in names.terms if t.key not in have]
        if not new:
            self.status.setText(self.say("names_known"))
            return False
        if not confirm(self,self.say("button.names"),self.say("confirm_names",count=len(new),
                examples=", ".join(f"{t.source} → {t.target}" for t in new[:5]),several=names.several)):
            return False
        return self.add_all(names.terms,left=names.several)

    def ask_check(self):
        """Compare the list, or only its selected word, with every translated text."""
        term=self.selected()
        return self.ask(CHECK_SCOPE,{"reference":self.pair()[0],"terms":(term,) if term is not None else self.service.terms(*self.pair())},
            self.pair()[1])

    def show_check(self,check):
        self.found.setVisible(bool(check.rows))
        self.found.setRowCount(len(check.rows))
        for i,row in enumerate(check.rows):
            for column,text in enumerate((row.term.source,row.term.target,row.target_text.replace("\n"," ⏎ ")[:300],row.key)):
                item=QTableWidgetItem(text)
                item.setToolTip(row.source_text[:600]+"\n\n"+row.target_text[:600] if column==2 else row.source_label if column==3 else text)
                self.found.setItem(i,column,item)
        self.status.setText(self.say("checked",texts=check.texts,total=check.total,shown=len(check.rows)) if check.total
            else self.say("check_ok",texts=check.texts))
