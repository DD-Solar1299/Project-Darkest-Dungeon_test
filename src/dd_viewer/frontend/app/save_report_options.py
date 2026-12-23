"""What a play or challenge report is made from: save folders and, for a challenge, its rules."""
from PySide6.QtCore import Qt,Signal
from PySide6.QtWidgets import (QAbstractItemView,QCheckBox,QComboBox,QFileDialog,QGridLayout,QHBoxLayout,QListWidget,QListWidgetItem,QSpinBox,
    QVBoxLayout,QWidget)
from dd_viewer.frontend.components.primitives import ActionButton,TextField,label as plain_label
from dd_viewer.shared.models.play_report import MAX_SAVES,RULES,ChallengeRule

DEFAULTS={"weeks":100,"roster":28,"same_class":1,"deaths":0,"failures":0,"successes":50}


class SaveReportOptions(QWidget):
    said=Signal(str)                # a text key for the status line

    def __init__(self,text,service,first_folder=None):
        """``text(key)`` gives the words; ``first_folder`` is the save chosen on Continue Playing, if any."""
        super().__init__()
        self.setObjectName("saveReportOptions")
        self.text,self.service=text,service
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.saves_label=plain_label()
        root.addWidget(self.saves_label)
        self.saves=QListWidget()
        self.saves.setObjectName("reportSaves")
        self.saves.setMaximumHeight(96)
        self.saves.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        root.addWidget(self.saves)
        row=QHBoxLayout()
        self.buttons={}
        for name,slot in (("add_save",self.pick_save),("remove_save",self.remove_save)):
            self.buttons[name]=self._button(name,slot,row)
        row.addStretch(1)
        root.addLayout(row)
        self.rules=QWidget()
        grid=QGridLayout(self.rules)
        grid.setContentsMargins(0,0,0,0)
        self.rules_label=plain_label()
        grid.addWidget(self.rules_label,0,0,1,4)
        self.fields={}
        for i,(rule_id,(kind,_)) in enumerate(RULES.items()):
            use=QCheckBox()
            use.setObjectName("ruleUse_"+rule_id)
            if kind=="classes":
                value=TextField()
                value.textEdited.connect(lambda text,use=use:use.setChecked(bool(text.strip())))
            else:
                value=QSpinBox()
                value.setRange(0,99999)
                value.setValue(DEFAULTS[rule_id])
                value.valueChanged.connect(lambda _,use=use:use.setChecked(True))
            value.setObjectName("ruleValue_"+rule_id)
            self.fields[rule_id]=(use,value)
            line,side=1+i//2,2*(i%2)
            grid.addWidget(use,line,side)
            grid.addWidget(value,line,side+1)
        grid.setColumnStretch(1,1)
        grid.setColumnStretch(3,1)
        row=QHBoxLayout()
        self.sets=QComboBox()
        self.sets.setObjectName("ruleSets")
        self.sets.setMinimumWidth(180)
        self.sets.activated.connect(lambda *_:self.use_set())
        row.addWidget(self.sets)
        self.name=TextField()
        self.name.setObjectName("ruleSetName")
        self.name.setMaxLength(80)
        row.addWidget(self.name,1)
        for name,slot in (("keep_rules",self.keep_set),("drop_rules",self.drop_set)):
            self.buttons[name]=self._button(name,slot,row)
        grid.addLayout(row,1+(len(RULES)+1)//2,0,1,4)
        root.addWidget(self.rules)
        if first_folder:
            self.add_save(first_folder)
        self.translate()

    def _button(self,name,slot,layout):
        button=ActionButton()
        button.setObjectName("report_"+name)
        button.clicked.connect(lambda *_:slot())
        layout.addWidget(button)
        return button

    def translate(self):
        self.saves_label.setText(self.text("saves"))
        self.saves.setAccessibleName(self.text("saves"))
        self.rules_label.setText(self.text("rules"))
        for name,button in self.buttons.items():
            button.setText(self.text(name))
            button.setAccessibleName(self.text(name))
        for rule_id,(use,value) in self.fields.items():
            use.setText(self.text("rule."+rule_id))
            value.setAccessibleName(use.text())
            if isinstance(value,TextField):
                value.setPlaceholderText(self.text("rule.classes_hint"))
        self.name.setPlaceholderText(self.text("rule_set_name"))
        self.name.setAccessibleName(self.text("rule_set_name"))
        self.sets.setAccessibleName(self.text("rule_sets"))
        self.fill_sets()

    # -- saves ---------------------------------------------------------------
    def folders(self):
        return [self.saves.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.saves.count())]

    def pick_save(self):
        held=self.folders()
        folder=QFileDialog.getExistingDirectory(self,self.text("add_save"),held[-1] if held else "")
        if folder:
            self.add_save(folder)

    def add_save(self,folder):
        if folder in self.folders():
            return
        if self.saves.count()>=MAX_SAVES:
            self.said.emit("error.many_saves")
            return
        item=QListWidgetItem(folder)
        item.setData(Qt.ItemDataRole.UserRole,folder)
        item.setToolTip(folder)
        self.saves.addItem(item)

    def remove_save(self):
        if self.saves.currentRow()>=0:
            self.saves.takeItem(self.saves.currentRow())

    # -- rules ---------------------------------------------------------------
    def chosen_rules(self):
        """ValueError when a list of classes is ticked but empty."""
        out=[]
        for rule_id,(use,value) in self.fields.items():
            if use.isChecked():
                out.append(ChallengeRule(rule_id,value.value() if isinstance(value,QSpinBox)
                    else tuple(dict.fromkeys(v.strip() for v in value.text().split(",") if v.strip()))))
        return tuple(out)

    def fill_sets(self,current=None):
        self.sets.clear()
        self.sets.addItem(self.text("rule_sets"),None)
        for name in sorted(self.service.rule_sets(),key=str.casefold):
            self.sets.addItem(name,name)
        self.sets.setCurrentIndex(max(0,self.sets.findData(current)) if current else 0)

    def use_set(self):
        name=self.sets.currentData()
        if name is None:
            return
        held={r.rule_id:r.value for r in self.service.rule_sets()[name]}
        for rule_id,(use,value) in self.fields.items():
            if rule_id in held and isinstance(value,QSpinBox):
                value.setValue(held[rule_id])
            elif isinstance(value,TextField):
                value.setText(", ".join(held.get(rule_id,())))
            use.setChecked(rule_id in held)
        self.name.setText(name)

    def keep_set(self):
        try:
            rules=self.chosen_rules()
        except ValueError:
            rules=()
        if not rules or not self.name.text().strip():
            self.said.emit("error.rule_set")
            return
        name=self.name.text().strip()
        kept=self.service.keep_rules(name,rules)
        self.fill_sets(name)
        self.said.emit("rules_kept" if kept else "error.rules_not_kept")

    def drop_set(self):
        name=self.sets.currentData()
        if name is not None:
            kept=self.service.keep_rules(name,())
            self.fill_sets()
            self.said.emit("rules_dropped" if kept else "error.rules_not_kept")
