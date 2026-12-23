"""Resource Manager > saved copy > skins: hero skins and image sets of the copy chosen above.

Lives inside SavedResourcesView and uses its worker, status line and undo. Every action is checked by
the skin service first and stored only after the user approves the result of that check.
"""
from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QAbstractItemView,QDialog,QDialogButtonBox,QFileDialog,QFormLayout,QHBoxLayout,QHeaderView,
    QLabel,QTableWidget,QTableWidgetItem,QVBoxLayout,QWidget)
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.app.image_edit_dialog import ImageEditDialog
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,ChoiceField,SelectField,TextField,label as plain_label
from dd_viewer.frontend.components.window_frame import dress
from dd_viewer.shared.models.saved_skins import ORIGINAL_SLOTS,SLOTS

THUMBNAIL=48
MAX_NAMES=6
COLUMNS=("picture","kind","owner","slot","files","note")


def size_text(size):
    return f"{size/1048576:,.1f} MB" if size>=1048576 else f"{size/1024:,.1f} KB"


class SkinSlotDialog(QDialog):
    """Slot, and for a new skin the hero it belongs to. ``used(hero)`` gives the slots taken in the copy."""
    def __init__(self,parent,say,*,title,used,hero,slot=None,info="",ask_hero=False,ask_title=False,ask_recolour=False,allow_used=False):
        super().__init__(parent)
        self.setObjectName("skinSlotDialog")
        self.setModal(True)
        self.setWindowTitle(title)
        self.say,self.used,self.wanted,self.allow_used=say,used,slot,allow_used
        root=QVBoxLayout(self)
        if info:
            root.addWidget(plain_label(info))
        form=QFormLayout()
        self.title=TextField();self.hero=TextField(hero or "");self.slot=SelectField()
        self.recolour=ChoiceField(say("recolour_too"))
        for widget,key,shown in ((self.title,"new_title",ask_title),(self.hero,"hero",ask_hero),(self.slot,"slot",True)):
            widget.setAccessibleName(say(key))
            if shown:
                form.addRow(plain_label(say(key)),widget)
        root.addLayout(form)
        self.recolour.setVisible(ask_recolour)
        root.addWidget(self.recolour)
        self.buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        self.ok=self.buttons.button(QDialogButtonBox.StandardButton.Ok);self.ok.setText(say("next"))
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(say("cancel"))
        self.buttons.accepted.connect(self.accept);self.buttons.rejected.connect(self.reject)
        root.addWidget(self.buttons)
        self.hero.textChanged.connect(self.fill)
        self.fill()
        dress(self)

    def fill(self,*_):
        """Offer the wanted slot when it is free, else the first free one after the original game's."""
        taken=self.used(self.hero.text().strip())
        self.slot.clear()
        for slot in SLOTS:
            key="slot_used" if slot in taken else "slot_original" if slot in ORIGINAL_SLOTS else None
            self.slot.addItem(self.say(key,slot=slot) if key else slot,slot)
            if slot in taken and not self.allow_used:
                self.slot.model().item(self.slot.count()-1).setEnabled(False)
        free=[s for s in (self.wanted,*SLOTS[len(ORIGINAL_SLOTS):],*ORIGINAL_SLOTS) if s and s not in taken]
        self.slot.setCurrentIndex(self.slot.findData(free[0]) if free else -1)
        self.ok.setEnabled(bool(self.hero.text().strip()) and (bool(free) or self.allow_used))

    def choose(self):
        """(hero, slot, mod title, recolour) or None."""
        if self.exec()!=QDialog.DialogCode.Accepted or self.slot.currentData() is None:
            return None
        return self.hero.text().strip(),self.slot.currentData(),self.title.text().strip(),self.recolour.isChecked()


class SavedSkinsView(QWidget):
    def __init__(self,owner,service):
        super().__init__()
        self.setObjectName("savedSkins")
        self.owner,self.shell,self.service=owner,owner.shell,service
        self.view=None                         # SkinsView of the open copy
        self.pending=False
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label();self.intro.setWordWrap(True)
        root.addWidget(self.intro)
        actions=QHBoxLayout()
        self.buttons={}
        for key,slot,role in (("add",self.add,"primary"),("new_copy",self.new_copy,None),("copy",self.copy,None),
                ("recolour",self.recolour,None),("move",self.move_slot,None),("remove",self.remove,None)):
            button=ActionButton(role=role)
            button.setObjectName("skin_"+key)
            button.clicked.connect(lambda *_,run=slot:run())
            actions.addWidget(button)
            self.buttons[key]=button
        actions.addStretch(1)
        root.addLayout(actions)
        body=QHBoxLayout()
        self.table=QTableWidget(0,len(COLUMNS))
        self.table.setObjectName("skinTable")
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setIconSize(QSize(THUMBNAIL,THUMBNAIL))
        self.table.verticalHeader().hide()
        header=self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        for column,width in enumerate((64,64,130,44,190)):
            self.table.setColumnWidth(column,width)
        self.table.setMinimumHeight(420)
        body.addWidget(self.table,3)
        side=QVBoxLayout()
        self.image=QLabel();self.image.setObjectName("skinImage")
        self.info=plain_label();self.info.setWordWrap(True);self.info.setMinimumWidth(220)
        side.addWidget(self.image);side.addWidget(self.info);side.addStretch(1)
        body.addLayout(side,2)
        root.addLayout(body,1)
        self.table.currentCellChanged.connect(lambda r,_c,p,_p:self.render_selected() if r!=p else None)

    def say(self,key,**values):
        text=self.shell.ui("alpha.resource.skin."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"))
        for key,button in self.buttons.items():
            button.setText(self.say(key));button.setAccessibleName(button.text())
        self.table.setHorizontalHeaderLabels([self.say("col."+c) for c in COLUMNS])
        self.render()

    # -- list -----------------------------------------------------------
    def load(self):
        """Skins of the copy that is open now; called again when the running task ends."""
        copy=self.owner.view
        if copy is None:
            self.view=None
            self.render()
            return
        if self.view is not None and (self.view.copy_id,self.view.token)==(copy.copy_id,copy.token):
            self.update_buttons()
            return
        self.pending=not self.owner.run(lambda:self.service.list(copy.copy_id),self.show_sets)

    def show_sets(self,view):
        self.view=view
        self.render()
        if self.owner.view is not None and view.token!=self.owner.view.token:
            self.pending=True

    def render(self):
        keep=self.selected().folder if self.selected() is not None else None
        sets=self.view.sets if self.view is not None else ()
        self.table.blockSignals(True)
        self.table.setRowCount(len(sets))
        self.table.setCurrentCell(-1,-1)
        for i,row in enumerate(sets):
            values=("",self.say("kind."+row.kind.lower()),row.owner,(row.slot or "").upper(),
                self.say("files",files=row.files,images=row.images,size=size_text(row.size_bytes)),
                self.say("missing_count",count=len(row.missing)) if row.missing else "")
            for column,value in enumerate(values):
                item=QTableWidgetItem(value)
                item.setToolTip(value or row.folder)
                self.table.setItem(i,column,item)
            pixmap=preview(row.image,THUMBNAIL,THUMBNAIL) if row.image is not None else None
            if pixmap is not None:
                icon=QIcon(pixmap)
                icon.addPixmap(pixmap,QIcon.Mode.Selected)      # no selection tint over the colours
                self.table.item(i,0).setIcon(icon)
            self.table.setRowHeight(i,THUMBNAIL+6)
            if row.folder==keep:
                self.table.setCurrentCell(i,0)
        if sets and self.table.currentRow()<0:
            self.table.setCurrentCell(0,0)
        self.table.blockSignals(False)
        self.render_selected()

    def selected(self):
        row=self.table.currentRow()
        return self.view.sets[row] if self.view is not None and 0<=row<len(self.view.sets) else None

    def render_selected(self):
        row=self.selected()
        pixmap=preview(row.image,320,260) if row is not None and row.image is not None else None
        self.image.setVisible(pixmap is not None)
        if pixmap is not None:
            self.image.setPixmap(pixmap)
        if row is None:
            text=self.say("none") if self.view is not None else self.say("no_copy") if not self.owner.saved else ""
        else:
            text=row.folder+("\n"+self.say("missing",names=self.names(row.missing)) if row.missing else "")
        self.info.setText(text)
        self.update_buttons()

    def update_buttons(self):
        if self.pending and not self.owner.busy:
            self.pending=False
            self.load()
        idle=not self.owner.busy
        ready=idle and self.view is not None and self.owner.view is not None and not self.owner.opened_elsewhere() \
            and self.view.token==self.owner.view.token
        row=self.selected()
        self.buttons["new_copy"].setEnabled(idle)
        self.buttons["add"].setEnabled(ready)
        self.buttons["recolour"].setEnabled(ready and self.has_picture(row))
        for key in ("copy","move","remove"):
            self.buttons[key].setEnabled(ready and row is not None and row.kind=="HERO")

    @staticmethod
    def has_picture(row):
        return row is not None and row.image is not None and row.image.status=="PNG_READY"

    def names(self,values):
        shown=", ".join(values[:MAX_NAMES])
        return self.say("more",names=shown,count=len(values)-MAX_NAMES) if len(values)>MAX_NAMES else shown

    # -- actions --------------------------------------------------------
    def add(self):
        return self.pick(new=False)

    def new_copy(self):
        return self.pick(new=True)

    def pick(self,new):
        folder=QFileDialog.getExistingDirectory(self,self.say("pick_folder"))
        if not folder:
            return False
        return self.owner.run(lambda:self.service.inspect_folder(folder),lambda found:self.ask_add(found,new))

    def ask_add(self,found,new):
        view=None if new else self.view
        name=found.path.replace("\\","/").rsplit("/",1)[-1]
        picked=SkinSlotDialog(self,self.say,title=self.say("new_copy" if new else "add"),
            used=view.used_slots if view is not None else lambda _hero:frozenset(),hero=found.hero,slot=found.slot,
            info=self.say("folder_info",name=name,count=found.files,size=size_text(found.size_bytes)),
            ask_hero=True,ask_title=new).choose()
        if picked is None:
            return self.cancelled()
        hero,slot,title,_=picked
        copy_id,token=(view.copy_id,view.token) if view is not None else (None,None)
        self.check(lambda:self.service.check_add(copy_id,token,found.path,hero,slot,title))

    def copy(self):
        view,row=self.view,self.selected()
        picked=SkinSlotDialog(self,self.say,title=self.say("copy"),used=view.used_slots,hero=row.owner,info=row.folder,
            ask_recolour=self.has_picture(row)).choose()
        if picked is None:
            return self.cancelled()
        edit=None
        if picked[3]:
            edit=self.ask_colours(row,unchanged_ok=True)
            if edit is None:
                return self.cancelled()
        return self.check(lambda:self.service.check_copy(view.copy_id,view.token,row.folder,picked[1],edit))

    def move_slot(self):
        view,row=self.view,self.selected()
        picked=SkinSlotDialog(self,self.say,title=self.say("move"),used=view.used_slots,hero=row.owner,info=row.folder,
            allow_used=True).choose()
        if picked is None:
            return self.cancelled()
        return self.check(lambda:self.service.check_move(view.copy_id,view.token,row.folder,picked[1]))

    def recolour(self):
        view,row=self.view,self.selected()
        edit=self.ask_colours(row)
        if edit is None:
            return self.cancelled()
        return self.check(lambda:self.service.check_recolour(view.copy_id,view.token,row.folder,edit))

    def ask_colours(self,row,unchanged_ok=False):
        view=self.view
        return ImageEditDialog(self,self.shell,row.image,
            lambda edit:self.owner.service.edit_image(view.copy_id,view.token,row.picture,edit),
            colours_only=True,unchanged_ok=unchanged_ok).choose_edit()

    def remove(self):
        view,row=self.view,self.selected()
        return self.check(lambda:self.service.check_remove(view.copy_id,view.token,row.folder))

    def cancelled(self):
        self.owner.status.setText(self.owner.say("cancelled"))
        return False

    def check(self,call):
        started=self.owner.run(call,self.approve)
        if started:
            self.owner.status.setText(self.say("working"))
        return started

    def approve(self,change):
        values={"folder":change.folder,"target":change.target or "","count":change.count}
        action=change.action.lower()
        lines=[self.say("confirm."+action,**values)]
        lines+=[self.say("warning."+key.lower(),names=self.names(names)) for key,names in change.warnings]
        lines.append(self.owner.say("confirm.scope"))
        if not confirm(self,self.say("move" if action=="swap" else action),"\n\n".join(lines)):
            return self.cancelled()
        def stored(view):
            done=self.say("done."+action,**values)
            if change.token is None:             # a new copy: list the copies again and open this one
                self.owner.present(str(view.copy_id))
            else:
                self.owner.show_view(view,done)
        return self.owner.run(lambda:self.service.apply(change),stored)


