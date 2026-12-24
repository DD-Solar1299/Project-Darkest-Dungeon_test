"""Resource Manager > texts > tone: rules for how texts are translated, by kind, state of mind and speaker."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog,QHBoxLayout,QInputDialog,QListWidget,QListWidgetItem,QPlainTextEdit,QVBoxLayout,QWidget
from dd_viewer.frontend.app.translation_panel import LANGUAGES
from dd_viewer.shared.models.languages import translation_target
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,SelectField,label as plain_label
from dd_viewer.frontend.ui_language import UiWords

BUTTONS=("save","speaker","read","reset")


class TextGuideView(QWidget):
    def __init__(self,shell,desk):
        super().__init__()
        self.setObjectName("textGuide")
        self.shell,self.desk=shell,desk
        self.guide=None                         # the rules on screen, not always saved
        self.dirty=False
        self.filling=False
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label()
        root.addWidget(self.intro)
        top=QHBoxLayout()
        self.target_label=plain_label(wrap=False)
        self.target=SelectField();self.target.setObjectName("guideTarget")
        for language in LANGUAGES:
            self.target.addItem(language,language)
        self.target.setCurrentIndex(LANGUAGES.index(translation_target(shell.language)))
        top.addWidget(self.target_label);top.addWidget(self.target)
        self.buttons={}
        for key,slot in zip(BUTTONS,(self.save,self.add_speaker,self.read_file,self.reset)):
            button=ActionButton(role="primary" if key=="save" else None);button.setObjectName("guide_"+key)
            button.clicked.connect(lambda *_,run=slot:run())
            top.addWidget(button)
            self.buttons[key]=button
        top.addStretch(1)
        root.addLayout(top)
        self.status=plain_label();self.status.setObjectName("guideStatus")
        root.addWidget(self.status)
        body=QHBoxLayout()
        self.list=QListWidget();self.list.setObjectName("guideList");self.list.setMinimumHeight(380)
        self.editor=QPlainTextEdit();self.editor.setObjectName("guideEditor");self.editor.setTabChangesFocus(True)
        body.addWidget(self.list,2);body.addWidget(self.editor,3)
        root.addLayout(body,1)
        self.list.currentItemChanged.connect(lambda *_:self.show_rule())
        self.editor.textChanged.connect(self.edited)
        self.target.currentIndexChanged.connect(lambda *_:self.load())
        self.language=self.target.currentData()
        self.load()
        self.translate()

    def say(self,key,/,**values):
        text=self.shell.ui("alpha.texttools.guide."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"))
        self.target_label.setText(self.shell.ui("alpha.translation.target"));self.target.setAccessibleName(self.target_label.text())
        for key,button in self.buttons.items():
            button.setText(self.say(key));button.setAccessibleName(button.text())
        self.list.setAccessibleName(self.say("list"));self.editor.setAccessibleName(self.say("rule"))
        self.fill()

    def present(self,_reload=False):
        if self.desk.guides.unreadable:
            self.status.setText(self.say("unreadable"))

    def load(self):
        if self.dirty and self.target.currentData()!=self.language:
            self.save_as(self.language)           # leaving a language never loses what was typed
        self.language=self.target.currentData()
        found=self.desk.guides.get(self.language)
        self.guide={part:dict(rules) if isinstance(rules,dict) else rules for part,rules in found.items()}
        self.dirty=False
        self.fill()

    def rows(self):
        yield "common",""
        yield from (("styles",name) for name in self.desk.STYLES)
        yield from (("moods",name) for name in (*self.desk.AFFLICTIONS,*self.desk.VIRTUES))
        yield from (("speakers",name) for name in sorted(self.guide["speakers"]))

    def fill(self,want=None):
        """The list again; a filled rule is marked."""
        current=want or self.current()
        self.filling=True
        self.list.clear()
        for part,name in self.rows():
            title=self.say("common") if part=="common" else self.say("part."+part,name=self.desk.rule_name(part,name,UiWords(self.shell.language)))
            item=QListWidgetItem(("● " if self.rule(part,name).strip() else "○ ")+title)
            item.setData(Qt.ItemDataRole.UserRole,(part,name))
            self.list.addItem(item)
            if current and (part,name)==tuple(current):
                self.list.setCurrentItem(item)
        if self.list.currentRow()<0:
            self.list.setCurrentRow(0)
        self.filling=False
        self.show_rule()

    def current(self):
        item=self.list.currentItem()
        return tuple(item.data(Qt.ItemDataRole.UserRole)) if item is not None else None

    def rule(self,part,name):
        return self.guide[part] if part=="common" else self.guide[part].get(name,"")

    def show_rule(self):
        if self.filling or self.current() is None:
            return
        self.filling=True
        self.editor.setPlainText(self.rule(*self.current()))
        self.filling=False
        self.buttons["save"].setEnabled(self.dirty)

    def edited(self):
        if self.filling or self.current() is None:
            return
        (part,name),text=self.current(),self.editor.toPlainText()
        if part=="common":
            self.guide["common"]=text
        else:
            self.guide[part][name]=text
        self.dirty=True
        self.buttons["save"].setEnabled(True)
        item=self.list.currentItem()
        item.setText(("● " if text.strip() else "○ ")+item.text()[2:])

    # -- buttons --------------------------------------------------------
    def save(self):
        return self.save_as(self.language)

    def save_as(self,language):
        try:
            self.desk.guides.save(language,self.guide)
        except ValueError:                       # GuideError: too long, or the disk refused
            self.status.setText(self.say("not_saved"))
            return False
        self.dirty=False
        self.buttons["save"].setEnabled(False)
        self.status.setText(self.say("saved"))
        return True

    def add_speaker(self):
        name,ok=QInputDialog.getText(self,self.say("speaker"),self.say("speaker_id"))
        name=name.strip()
        if not ok or not name:
            return False
        self.guide["speakers"].setdefault(name,"")
        self.fill(("speakers",name))
        self.editor.setFocus()
        return True

    def read_file(self):
        """Add the text of a file the person picked to the general rules."""
        path,_=QFileDialog.getOpenFileName(self,self.say("read"),"",self.say("files")+" (*.md *.txt)")
        if not path:
            return False
        text=self.desk.read_guide_file(path)
        if text is None:
            self.status.setText(self.say("not_read"))
            return False
        self.guide["common"]=(self.guide["common"].rstrip()+"\n\n"+text).strip()
        self.dirty=True
        self.fill(("common",""))
        self.status.setText(self.say("read_done"))
        return True

    def reset(self):
        if not confirm(self,self.say("reset"),self.say("confirm_reset")):
            return False
        self.guide=self.desk.default_guide(self.language)
        self.dirty=True
        self.fill()
        return True
