"""Resource Manager > translation and fonts: the translation table and the text colours.

Colours of the registered game and mods are read through the panel's task; a change goes to the saved
copy chosen here, after the same check, question and undo as every other edit of a saved copy.
"""
from PySide6.QtCore import QSize,Qt,QTimer
from PySide6.QtGui import QColor,QIcon,QPixmap
from PySide6.QtWidgets import (QAbstractItemView,QColorDialog,QHBoxLayout,QHeaderView,QInputDialog,QLabel,QTableWidget,
    QTableWidgetItem,QVBoxLayout,QWidget)
from dd_viewer.frontend.app.translation_panel import ROUTE as TRANSLATION_ROUTE,TranslationPanel
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,ChoiceField,SegmentChoice,SelectField,TextField,label as plain_label
from dd_viewer.shared.models.preferences import UI_LANGUAGE_OPTIONS
from dd_viewer.shared.models.text_colours import COLOURS_SCOPE,NAME,USES_SCOPE,resolve

SWATCH=QSize(36,18)
START=(200,180,110,255)
COLUMNS=("name","value","uses","mine","where")
BUTTONS=("change","new","reset","uses","undo","open")


def swatch(rgba):
    pixmap=QPixmap(SWATCH)
    pixmap.fill(QColor(*rgba))
    icon=QIcon(pixmap)
    icon.addPixmap(pixmap,QIcon.Mode.Selected)          # no selection tint over the colour
    return icon


def value_text(rgba):
    text="#{:02X}{:02X}{:02X}".format(*rgba[:3])
    return text if rgba[3]==255 else f"{text} · {rgba[3]*100//255}%"


class TextColoursView(QWidget):
    """``ask(scope, filters)`` sends a read; ``edits`` is the saved-copy view whose worker stores changes."""
    def __init__(self,shell,edits,service,ask,open_copy):
        super().__init__()
        self.setObjectName("textColours")
        self.shell,self.edits,self.service,self.ask,self.open_copy=shell,edits,service,ask,open_copy
        self.page=self.uses=self.copy_view=None
        self.mine={}                            # name -> ColourDef of the saved copy
        self.rows=()                            # names in the table
        self.wanted=None                        # copy to choose when the list arrives
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label();self.intro.setWordWrap(True)
        root.addWidget(self.intro)
        top=QHBoxLayout()
        self.copy_label=plain_label()
        self.copy=SelectField();self.copy.setObjectName("colourCopy")
        self.query=TextField();self.query.setObjectName("colourQuery")
        self.used_only=ChoiceField();self.used_only.setObjectName("colourUsedOnly");self.used_only.setChecked(True)
        top.addWidget(self.copy_label);top.addWidget(self.copy,2);top.addWidget(self.query,1);top.addWidget(self.used_only)
        root.addLayout(top)
        actions=QHBoxLayout()
        slots={"change":self.change,"new":self.new,"reset":self.reset,"uses":self.find_uses,"undo":self.undo,
            "open":lambda:self.open_copy(self.copy.currentData())}
        self.buttons={}
        for key in BUTTONS:
            button=ActionButton(role="primary" if key=="change" else None)
            button.setObjectName("colour_"+key)
            button.clicked.connect(lambda *_,run=slots[key]:run())
            actions.addWidget(button)
            self.buttons[key]=button
        actions.addStretch(1)
        root.addLayout(actions)
        self.status=plain_label();self.status.setObjectName("colourStatus");self.status.setWordWrap(True)
        root.addWidget(self.status)
        body=QHBoxLayout()
        self.table=self._table("colourTable",len(COLUMNS),(190,130,80,70))
        self.table.setIconSize(SWATCH)
        self.table.setMinimumHeight(420)
        body.addWidget(self.table,3)
        side=QVBoxLayout()
        self.sample=QLabel();self.sample.setObjectName("colourSample");self.sample.setTextFormat(Qt.TextFormat.PlainText)
        self.sample.setAlignment(Qt.AlignmentFlag.AlignCenter);self.sample.setFixedHeight(64)
        self.info=plain_label();self.info.setWordWrap(True);self.info.setMinimumWidth(240)
        self.info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.use_table=self._table("colourUses",2,(180,))
        side.addWidget(self.sample);side.addWidget(self.info);side.addWidget(self.use_table,1);side.addStretch(0)
        body.addLayout(side,2)
        root.addLayout(body,1)
        self.copy.currentIndexChanged.connect(lambda *_:self.load_copy())
        self.query.textChanged.connect(lambda *_:self.render())
        self.used_only.toggled.connect(lambda *_:self.render())
        self.table.currentCellChanged.connect(lambda r,_c,p,_p:self.render_selected() if r!=p else None)
        self.table.cellDoubleClicked.connect(lambda *_:self.change() if self.buttons["change"].isEnabled() else None)
        self.render()

    @staticmethod
    def _table(name,columns,widths):
        table=QTableWidget(0,columns)
        table.setObjectName(name)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setWordWrap(False)
        table.verticalHeader().hide()
        header=table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        for column,width in enumerate(widths):
            table.setColumnWidth(column,width)
        return table

    def say(self,key,**values):
        text=self.shell.ui("alpha.resource.colour."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"))
        self.copy_label.setText(self.say("copy"));self.copy.setAccessibleName(self.copy_label.text())
        self.query.setPlaceholderText(self.say("search"));self.query.setAccessibleName(self.query.placeholderText())
        self.used_only.setText(self.say("used_only"))
        for key,button in self.buttons.items():
            button.setText(self.say("button."+key));button.setAccessibleName(button.text())
        self.table.setHorizontalHeaderLabels([self.say("col."+c) for c in COLUMNS])
        self.use_table.setHorizontalHeaderLabels([self.say("col.key"),self.say("col.text")])
        if self.copy.count():
            self.copy.setItemText(0,self.say("new_copy"))
        self.render()

    # -- data -----------------------------------------------------------
    def present(self,reload):
        """Entering the screen: the copies may have changed elsewhere, the colours only with the sources."""
        self.edits.list_for(self.show_copies)
        if reload or self.page is None:
            self.ask(COLOURS_SCOPE,{})

    def show_copies(self,saved):
        keep=self.wanted or self.copy.currentData()
        self.wanted=None
        self.copy.blockSignals(True)
        self.copy.clear()
        self.copy.addItem(self.say("new_copy"),None)
        for row in saved:
            if not row.opened:
                self.copy.addItem(self.edits.copy_name(row),str(row.workspace_id))
        self.copy.setCurrentIndex(max(0,self.copy.findData(keep)) if keep else 0)
        self.copy.blockSignals(False)
        QTimer.singleShot(0,self.load_copy)

    def load_copy(self,message=None):
        copy_id=self.copy.currentData()
        if copy_id is None:
            self.copy_view,self.mine=None,{}
            self.render()
            return
        def show(found):
            self.copy_view,own=found
            self.mine={d.name:d for d in own}
            self.render()
            if message:
                self.status.setText(message)
        self.edits.run(lambda:self.service.colours(copy_id),show,self.status.setText)

    def show_page(self,page):
        self.page,self.uses=page,None
        self.render()
        text=self.say("summary",count=len({d.name for d in page.defs}),used=len(page.uses),language=dict(UI_LANGUAGE_OPTIONS).get(page.language,page.language)) if page.defs \
            else self.say("empty")
        if page.unreadable:
            text+="\n"+self.say("unreadable",names=", ".join(page.unreadable[:5]))
        self.status.setText(text)

    def show_uses(self,uses):
        self.uses=uses
        self.status.setText(self.say("uses_found",name=uses.name,count=uses.total,shown=len(uses.rows)))
        self.render_selected()

    # -- table ----------------------------------------------------------
    def original(self):
        """name -> ColourDef: the game's value, else the first mod's."""
        out={}
        for d in sorted(self.page.defs if self.page is not None else (),key=lambda d:not d.base):
            if d.base or d.name not in out:
                out[d.name]=d
        return out

    def render(self,*_):
        keep=self.selected()
        original=self.original()
        effective={**original,**self.mine}
        uses=dict(self.page.uses) if self.page is not None else {}
        places={}
        for d in self.page.defs if self.page is not None else ():
            places.setdefault(d.name,[]).append(d)
        text=self.query.text().strip().casefold()
        self.rows=tuple(sorted((n for n in effective if text in n.casefold()
            and (not self.used_only.isChecked() or n in uses or n in self.mine)),key=lambda n:(-uses.get(n,0),n.casefold())))
        self.effective,self.places=effective,places
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        self.table.setCurrentCell(-1,-1)
        for i,name in enumerate(self.rows):
            d,rgba=effective[name],resolve(name,effective)
            value=value_text(rgba) if rgba else self.say("no_value")
            if d.kind=="SHARED":
                value+=" ← "+d.shared
            where=places.get(name,())
            cells=(name,value,str(uses.get(name,0)),
                self.say("changed") if name in self.mine else "",
                self.say("places",count=len(where)) if len(where)>1 else self.edits.named(where[0].source_label) if where else "")
            for column,cell in enumerate(cells):
                item=QTableWidgetItem(cell)
                item.setToolTip(cell)
                self.table.setItem(i,column,item)
            if rgba:
                self.table.item(i,1).setIcon(swatch(rgba))
            if name==keep:
                self.table.setCurrentCell(i,0)
        if self.rows and self.table.currentRow()<0:
            self.table.setCurrentCell(0,0)
        self.table.blockSignals(False)
        self.render_selected()

    def selected(self):
        row=self.table.currentRow()
        return self.rows[row] if 0<=row<len(self.rows) else None

    def render_selected(self):
        name=self.selected()
        rgba=resolve(name,self.effective) if name else None
        self.sample.setVisible(rgba is not None)
        if rgba:
            self.sample.setText(self.say("sample"))
            # The game's text stands on dark panels, so the sample does too in either theme.
            self.sample.setStyleSheet("background:#17130f;font-size:20px;color:rgba({},{},{},{});".format(*rgba))
        lines=[]
        if name:
            lines.append(name)
            for d in self.places.get(name,()):
                value=value_text(d.rgba) if d.rgba else "← "+d.shared if d.shared else self.say("no_value")
                lines.append(f"{value} · {self.edits.named(d.source_label)} · {d.path}")
            borrowed=sorted(n for n,d in self.effective.items() if d.shared==name)
            if borrowed:
                lines.append(self.say("borrowed",names=", ".join(borrowed[:8])+(" …" if len(borrowed)>8 else "")))
        self.info.setText("\n".join(lines))
        rows=self.uses.rows if self.uses is not None and self.uses.name==name else ()
        self.use_table.setVisible(bool(rows))
        self.use_table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for column,cell in enumerate((row.key,row.text.replace("\n"," ⏎ "))):
                item=QTableWidgetItem(cell[:300])
                item.setToolTip(cell[:2000]+"\n"+row.path)
                self.use_table.setItem(i,column,item)
        self.update_buttons()

    def update_buttons(self):
        name,idle=self.selected(),not self.edits.busy
        self.buttons["change"].setEnabled(idle and name is not None)
        self.buttons["new"].setEnabled(idle and self.page is not None)
        self.buttons["reset"].setEnabled(idle and name in self.mine)
        self.buttons["uses"].setEnabled(name is not None and self.page is not None)
        self.buttons["undo"].setEnabled(idle and self.copy_view is not None and self.copy_view.can_undo)
        self.buttons["open"].setEnabled(self.copy_view is not None)

    # -- changes --------------------------------------------------------
    def find_uses(self):
        return self.ask(USES_SCOPE,{"name":self.selected()})

    def pick(self,start):
        colour=QColorDialog.getColor(QColor(*start),self,self.say("pick"),QColorDialog.ColorDialogOption.ShowAlphaChannel)
        return colour.getRgb() if colour.isValid() else None

    def change(self):
        name=self.selected()
        return self.store(name,self.pick(resolve(name,self.effective) or START))

    def new(self):
        name,ok=QInputDialog.getText(self,self.say("button.new"),self.say("name"))
        name=name.strip()
        if not ok or not name:
            return self.cancelled()
        if name in self.effective or not NAME.fullmatch(name):
            self.status.setText(self.say("name_taken" if name in self.effective else "name_rule",name=name))
            return False
        return self.store(name,self.pick(START))

    def store(self,name,rgba):
        if rgba is None:
            return self.cancelled()
        view,title=self.copy_view,""
        if view is None:
            title,ok=QInputDialog.getText(self,self.say("new_copy"),self.shell.ui("alpha.resource.book.title"))
            if not ok or not title.strip():
                return self.cancelled()
        copy_id,token=(view.copy_id,view.token) if view is not None else (None,None)
        return self.run(lambda:self.service.check_set(copy_id,token,name,rgba,title),self.approve)

    def reset(self):
        view,name=self.copy_view,self.selected()
        return self.run(lambda:self.service.check_reset(view.copy_id,view.token,name),self.approve)

    def undo(self):
        view=self.copy_view
        return self.run(lambda:self.edits.service.undo(view.copy_id,view.token),lambda _:self.reload(self.edits.say("done.undo")))

    def approve(self,change):
        action=change.action.lower()
        lines=[self.say("confirm."+action,name=change.name,value=value_text(change.rgba) if change.rgba else "",path=change.path),
            self.edits.say("confirm.scope")]
        if not confirm(self,self.say("button.change" if action=="set" else "button.reset"),"\n\n".join(lines)):
            return self.cancelled()
        def stored(view):
            done=self.say("done."+action,name=change.name)
            if change.token is None:
                self.wanted=str(view.copy_id)
                self.edits.list_for(self.show_copies)
                self.status.setText(done)
            else:
                self.reload(done)
        return self.run(lambda:self.service.apply(change),stored)

    def reload(self,message):
        # The worker is free again only after this result was handled.
        QTimer.singleShot(0,lambda:self.load_copy(message))

    def run(self,call,finish):
        started=self.edits.run(call,finish,self.status.setText)
        self.update_buttons()
        return started

    def cancelled(self):
        self.status.setText(self.edits.say("cancelled"))
        return False


class TextView(QWidget):
    """Translation | colours. The translation table is the same screen as Tools > Translation."""
    def __init__(self,shell,bridge,edits,service,ask,open_copy):
        super().__init__()
        self.setObjectName("resourceText")
        self.shell=shell
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.mode=SegmentChoice();self.mode.setObjectName("textMode")
        self.mode.addItem("","translation");self.mode.addItem("","colours")
        root.addWidget(self.mode)
        self.translation=TranslationPanel(shell,bridge)
        self.colours=TextColoursView(shell,edits,service,ask,open_copy)
        root.addWidget(self.translation,1);root.addWidget(self.colours,1)
        self.reload=False
        self.mode.currentIndexChanged.connect(lambda *_:self.show_mode())
        self.colours.hide()

    def translate(self):
        for i,key in enumerate(("translation","colours")):
            self.mode.setItemText(i,self.shell.ui("alpha.resource.text."+key))
        self.translation.translate();self.colours.translate()

    def show_mode(self,reload=False):
        self.reload=self.reload or reload
        colours=self.mode.currentData()=="colours"
        self.colours.setVisible(colours)
        if self.reload:
            self.translation.loaded=False
        self.translation.show_route("" if colours else TRANSLATION_ROUTE)
        if colours:
            again,self.reload=self.reload,False
            self.colours.present(again)
