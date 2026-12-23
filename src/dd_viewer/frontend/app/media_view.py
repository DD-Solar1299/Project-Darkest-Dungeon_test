"""Resource Manager > sound and video.

Videos, sound banks and sound files of the registered game and mods, what connects them, and finished
files that take their place in the book chosen above. Nothing is cut, mixed or encoded here.
"""
from dataclasses import dataclass
from PySide6.QtWidgets import (QDialog,QDialogButtonBox,QFileDialog,QFormLayout,QHBoxLayout,QPlainTextEdit,QTableWidgetItem,
    QVBoxLayout,QWidget)
from dd_viewer.frontend.app.saved_resources_view import size_text
from dd_viewer.frontend.app.text_colours_view import TextColoursView
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.media_player import MediaPlayer
from dd_viewer.frontend.components.primitives import ActionButton,SegmentChoice,SelectField,TextField,label as plain_label
from dd_viewer.shared.models.game_media import BANK_SCOPE,KINDS,LOAD_WHEN,MEDIA_LIST_SCOPE,kind_of
from dd_viewer.shared.models.resource_browser import MEDIA_SCOPE,PLAYABLE,VIDEO_SUFFIXES

MODES=(*KINDS,"EVENT")
FILE_COLUMNS=("file","source","size","links","book")
EVENT_COLUMNS=("event","guid","when","list","book")
SOUND_COLUMNS=("sound","length","channels")
BUTTONS=("play","play_mine","contents","replace","reset","add_bank","set_event","reset_event")
BY_MODE={"VIDEO":("play","play_mine","replace","reset"),"SOUND":("play","play_mine","replace","reset"),
    "BANK":("contents","replace","reset","add_bank"),"EVENT":("set_event","reset_event")}


@dataclass(frozen=True,slots=True)
class Line:
    """One row of the table: a registered file or event, or one only the book has."""
    name:str
    row:object=None
    mine:object=None                        # SavedFileRow, or (GUID, file) of an event


class MediaView(QWidget):
    """``ask(scope, filters)`` sends a read; ``named(text)`` gives a source its registered name."""
    def __init__(self,shell,book,service,ask,named):
        super().__init__()
        self.setObjectName("resourceMedia")
        self.shell,self.book,self.service,self.ask,self.named=shell,book,service,ask,named
        self.media,self.lines,self.bank=None,(),None
        self.player,self.waiting=None,None
        self.events={}                      # the book's own event lines
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label();self.intro.setWordWrap(True)
        root.addWidget(self.intro)
        self.mode=SegmentChoice();self.mode.setObjectName("mediaMode")
        for mode in MODES:
            self.mode.addItem("",mode)
        root.addWidget(self.mode)
        self.query=TextField();self.query.setObjectName("mediaQuery")
        root.addWidget(self.query)
        actions=QHBoxLayout()
        self.buttons={}
        for key in BUTTONS:
            button=ActionButton(role="primary" if key in ("replace","set_event") else None)
            button.setObjectName("media_"+key)
            button.clicked.connect(lambda *_,run=getattr(self,key):run())
            actions.addWidget(button)
            self.buttons[key]=button
        actions.addStretch(1)
        root.addLayout(actions)
        self.status=plain_label();self.status.setObjectName("mediaStatus");self.status.setWordWrap(True)
        root.addWidget(self.status)
        body=QHBoxLayout()
        self.table=TextColoursView._table("mediaTable",len(FILE_COLUMNS),(270,130,75,50))
        self.table.setMinimumHeight(420)
        body.addWidget(self.table,3)
        side=QVBoxLayout()
        self.info=plain_label();self.info.setWordWrap(True);self.info.setMinimumWidth(260)
        side.addWidget(self.info)
        self.stage=QVBoxLayout()
        side.addLayout(self.stage)
        self.sounds=TextColoursView._table("mediaSounds",len(SOUND_COLUMNS),(230,70))
        side.addWidget(self.sounds,1)
        side.addStretch(0)
        body.addLayout(side,2)
        root.addLayout(body,1)
        self.mode.currentIndexChanged.connect(lambda *_:self.render())
        self.query.textChanged.connect(lambda *_:self.render())
        self.table.currentCellChanged.connect(lambda r,_c,p,_p:self.show_line() if r!=p else None)
        book.changed.connect(self.book_changed)
        book.busy_changed.connect(self.update_buttons)

    def say(self,key,**values):
        text=self.shell.ui("alpha.resource.sound."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"))
        for i,mode in enumerate(MODES):
            self.mode.setItemText(i,self.say("mode."+mode.lower()))
        self.query.setPlaceholderText(self.say("query"));self.query.setAccessibleName(self.query.placeholderText())
        for key,button in self.buttons.items():
            button.setText(self.say("button."+key));button.setAccessibleName(button.text())
        self.sounds.setHorizontalHeaderLabels([self.say("col."+c) for c in SOUND_COLUMNS])
        self.render()

    # -- reading ----------------------------------------------------------
    def present(self,reload):
        if reload:
            self.media=None
        if self.media is None:
            self.ask(MEDIA_LIST_SCOPE,{})

    def show_media(self,media):
        self.media=media
        self.render()
        text=self.say("summary",videos=sum(r.kind=="VIDEO" for r in media.rows),banks=sum(r.kind=="BANK" for r in media.rows),
            sounds=sum(r.kind=="SOUND" for r in media.rows),events=len(media.events)) if media.rows or media.events else self.say("empty")
        if media.unreadable:
            text+=" "+self.say("unreadable",names=", ".join(media.unreadable[:3]),count=len(media.unreadable))
        self.status.setText(text)

    def book_changed(self):
        self.events=self.book.events
        self.render()

    def book_files(self):
        view=self.book.view
        return {f.path.casefold():f for f in view.files if kind_of(f.path)} if view is not None else {}

    def selected(self):
        index=self.table.currentRow()
        return self.lines[index] if 0<=index<len(self.lines) else None

    def render(self):
        mode,query,keep=self.mode.currentData(),self.query.text().strip().casefold(),self.selected()
        if mode=="EVENT":
            known=[Line(e.event,e,self.events.get(e.event)) for e in (self.media.events if self.media is not None else ())]
            extra=[Line(e,None,m) for e,m in self.events.items() if all(l.name!=e for l in known)]
        else:
            files=self.book_files()
            known=[Line(r.path,r,files.get(r.path.casefold())) for r in (self.media.rows if self.media is not None else ()) if r.kind==mode]
            names={l.name.casefold() for l in known}
            extra=[Line(f.path,None,f) for name,f in files.items() if kind_of(name)==mode and name not in names]
        self.lines=tuple(l for l in (*extra,*known) if query in l.name.casefold())
        self.table.blockSignals(True)
        self.table.setHorizontalHeaderLabels([self.say("col."+c) for c in (EVENT_COLUMNS if mode=="EVENT" else FILE_COLUMNS)])
        self.table.setRowCount(len(self.lines))
        for i,line in enumerate(self.lines):
            for column,text in enumerate(self.cells(line,mode)):
                item=QTableWidgetItem(text)
                item.setToolTip(text)
                self.table.setItem(i,column,item)
        same=lambda l:keep is not None and l.name==keep.name and (l.row is None or keep.row is None or l.row==keep.row)
        index=next((i for i,l in enumerate(self.lines) if same(l)),0 if self.lines else -1)
        self.table.setCurrentCell(index,0 if index>=0 else -1)
        self.table.blockSignals(False)
        for key,button in self.buttons.items():
            button.setVisible(key in BY_MODE[mode])
        self.show_line()

    def cells(self,line,mode):
        row,mine=line.row,self.say("in_book") if line.mine else ""
        if mode=="EVENT":
            guid=line.mine[0] if line.mine else row.guid
            return line.name,guid,row.when if row else "",row.path if row else line.mine[1],mine
        if row is None:
            return line.name,self.say("own"),size_text(line.mine.size_bytes),"",mine
        return line.name,self.named(row.source_label),size_text(row.size_bytes),str(len(row.lists)) if row.lists else "",mine

    def show_line(self):
        self.stop()
        self.bank=None
        self.sounds.hide()
        line=self.selected()
        self.info.setText("\n".join(self.facts(line)) if line is not None else "")
        self.update_buttons()

    def facts(self,line):
        row,mine=line.row,line.mine
        if self.mode.currentData()=="EVENT":
            return [line.name]+([self.say("event_now",guid=row.guid,path=row.path)] if row else [])+(
                [self.say("event_mine",guid=mine[0],path=mine[1])] if mine else [])
        lines=[line.name.rsplit("/",1)[-1]]
        if row is not None:
            lines.append(self.named(row.source_label)+" · "+size_text(row.size_bytes))
            if row.lists:
                lines.append(self.say("subtitles" if row.kind=="VIDEO" else "loaded_by",names=", ".join(row.lists)))
            elif row.kind=="BANK":
                lines.append(self.say("not_listed"))
            if row.others:
                lines.append(self.shell.ui("alpha.resource.same_path_count").format(count=row.others))
            if not row.playable and row.kind!="BANK":
                lines.append(self.shell.ui("alpha.resource.media_unsupported"))
        if mine:
            lines.append(self.say("mine_size",size=size_text(mine.size_bytes)))
        return lines

    def update_buttons(self):
        line,idle=self.selected(),not self.book.edits.busy
        row,mine=(line.row,line.mine) if line is not None else (None,None)
        event=self.mode.currentData()=="EVENT"
        self.buttons["play"].setEnabled(row is not None and not event and row.playable)
        self.buttons["play_mine"].setEnabled(idle and bool(mine) and not event and line.name.casefold().endswith(PLAYABLE))
        self.buttons["contents"].setEnabled(line is not None and (row is not None or idle))
        self.buttons["replace"].setEnabled(idle and line is not None)
        self.buttons["reset"].setEnabled(idle and bool(mine))
        self.buttons["add_bank"].setEnabled(idle)
        self.buttons["set_event"].setEnabled(idle)
        self.buttons["reset_event"].setEnabled(idle and bool(mine))

    # -- playing ----------------------------------------------------------
    def stop(self):
        self.waiting=None
        if self.player is not None:
            self.player.stop()
            self.player.hide()
            self.player.deleteLater()
            self.player=None

    def play(self):
        row=self.selected().row
        self.stop()
        self.waiting=row.source_id,row.path
        return self.ask(MEDIA_SCOPE,{"path":row.path,"source":str(row.source_id)})

    def show_file(self,media):
        """The registered file that was asked for; dropped when the user moved on."""
        if self.waiting==(media.source_id,media.path):
            self.start(media.path,media.data)

    def play_mine(self):
        line,view=self.selected(),self.book.view
        self.stop()
        self.waiting=line.name
        return self.book.run(lambda:self.service.content(view.copy_id,line.mine.path),
            lambda data:self.start(line.mine.path,data) if self.waiting==line.name else None)

    def start(self,path,data):
        self.waiting=None
        texts={k:self.shell.ui("alpha.resource.media."+k) for k in ("play","pause","position","volume")}
        try:
            self.player=MediaPlayer(path.rsplit("/",1)[-1],data,path.casefold().endswith(VIDEO_SUFFIXES),texts)
        except (ImportError,RuntimeError):
            self.failed()
            return
        self.player.failed.connect(self.failed)
        self.stage.addWidget(self.player)
        self.status.setText(self.say("ready"))
        if not self.isHidden():
            self.player.play_pause()

    def failed(self):
        self.status.setText(self.shell.ui("alpha.resource.media_failed"))

    # -- banks --------------------------------------------------------------
    def contents(self):
        """The sounds of the book's bank when it has one, else of the registered bank."""
        line,view=self.selected(),self.book.view
        self.waiting=line.name
        if line.mine:
            return self.book.run(lambda:self.service.bank(view.copy_id,line.mine.path),
                lambda bank:self.show_contents(bank) if self.waiting==line.name else None)
        return self.ask(BANK_SCOPE,{"path":line.row.path,"source":str(line.row.source_id)})

    def show_bank(self,answer):
        line=self.selected()
        if line is not None and line.row is not None and (line.row.source_id,line.row.path)==(answer.source_id,answer.path):
            self.show_contents(answer.bank)

    def show_contents(self,bank):
        self.waiting,self.bank=None,bank
        self.sounds.setVisible(bool(bank.sounds))
        self.sounds.setRowCount(len(bank.sounds))
        for i,sound in enumerate(bank.sounds):
            for column,text in enumerate((sound.name or f"#{i+1}",f"{sound.seconds:.1f}",str(sound.channels))):
                item=QTableWidgetItem(text)
                item.setToolTip(text)
                self.sounds.setItem(i,column,item)
        self.status.setText(self.say("bank_holds",count=bank.total,codec=bank.codec,version=bank.version or "?") if bank.sounds
            else self.say("bank_empty"))

    # -- changes ----------------------------------------------------------
    def cancelled(self):
        self.status.setText(self.book.edits.say("cancelled"))
        return False

    def approve(self,title,question,message):
        """After a check: tell what it means, ask, and store it in the book."""
        def ask(change):
            lines=[question(change)]+[self.say("warning."+key.lower(),detail=detail) for key,detail in change.warnings]
            if len(change.paths)>1:
                lines.append(self.say("files",names="\n".join(change.paths)))
            lines.append(self.book.edits.say("confirm.scope"))
            if not confirm(self,title,"\n\n".join(lines)):
                return self.cancelled()
            self.book.store(self.service.apply,change,message)
        return ask

    def replace(self):
        line=self.selected()
        suffix="*."+line.name.rpartition(".")[2]
        picked,_=QFileDialog.getOpenFileName(self,self.say("button.replace"),"",f"{suffix} ({suffix})")
        target=self.book.target() if picked else None
        if target is None:
            return self.cancelled()
        copy_id,token,title=target
        version=self.bank.version if self.bank is not None else None
        return self.book.run(lambda:self.service.check_replace(copy_id,token,line.name,picked,version=version,title=title),
            self.approve(self.say("button.replace"),lambda c:self.say("confirm.replace",path=c.path,size=size_text(c.size_bytes)),
                self.say("done.replace",path=line.name)))

    def reset(self):
        line,view=self.selected(),self.book.view
        return self.book.run(lambda:self.service.check_reset(view.copy_id,view.token,line.mine.path),
            self.approve(self.say("button.reset"),lambda c:self.say("confirm.reset",path=c.path),self.say("done.reset",path=line.name)))

    def add_bank(self):
        found=BankDialog(self,self.say).choose()
        target=self.book.target() if found is not None else None
        if target is None:
            return self.cancelled()
        (name,when,picked,events),(copy_id,token,title)=found,target
        version=self.bank.version if self.bank is not None else None
        return self.book.run(lambda:self.service.check_bank(copy_id,token,name,when,picked,events,version=version,title=title),
            self.approve(self.say("button.add_bank"),lambda c:self.say("confirm.add_bank",path=c.path,size=size_text(c.size_bytes)),
                self.say("done.add_bank",name=name)))

    def set_event(self):
        line=self.selected()
        guid=(line.mine[0] if line.mine else line.row.guid) if line is not None else ""
        when=line.row.when if line is not None and line.row is not None else ""
        found=EventDialog(self,self.say,line.name if line is not None else "",guid,when).choose()
        target=self.book.target() if found is not None else None
        if target is None:
            return self.cancelled()
        (event,guid,when),(copy_id,token,title)=found,target
        return self.book.run(lambda:self.service.check_event(copy_id,token,event,guid,when,title=title),
            self.approve(self.say("button.set_event"),lambda c:self.say("confirm.set_event",event=c.path),self.say("done.set_event",event=event)))

    def reset_event(self):
        line,view=self.selected(),self.book.view
        return self.book.run(lambda:self.service.check_event_reset(view.copy_id,view.token,line.name),
            self.approve(self.say("button.reset_event"),lambda c:self.say("confirm.reset_event",event=c.path),self.say("done.reset",path=line.name)))


class _Dialog(QDialog):
    def __init__(self,parent,say,title,help_key):
        super().__init__(parent)
        self.say=say
        self.setWindowTitle(title)
        self.setMinimumWidth(560)
        self.root=QVBoxLayout(self)
        text=plain_label(say(help_key));text.setWordWrap(True)
        self.root.addWidget(text)
        self.form=QFormLayout()
        self.root.addLayout(self.form)
        self.when=SelectField();self.when.setObjectName("mediaWhen")
        for when in LOAD_WHEN:
            self.when.addItem(say("when."+when),when)
        self.when.setCurrentIndex(LOAD_WHEN.index("campaign"))

    def finish(self):
        box=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        box.accepted.connect(self.accept);box.rejected.connect(self.reject)
        self.ok=box.button(QDialogButtonBox.StandardButton.Ok);self.ok.setText(self.say("dialog.ok"))
        box.button(QDialogButtonBox.StandardButton.Cancel).setText(self.say("dialog.cancel"))
        self.root.addWidget(box)

    def choose(self):
        return self.found() if self.exec() else None


class BankDialog(_Dialog):
    def __init__(self,parent,say):
        super().__init__(parent,say,say("button.add_bank"),"dialog.bank_help")
        self.name=TextField();self.name.setPlaceholderText("my_sounds")
        self.file=TextField();self.file.setReadOnly(True)
        pick=ActionButton(say("dialog.pick"));pick.clicked.connect(lambda *_:self.pick())
        row=QHBoxLayout();row.addWidget(self.file,1);row.addWidget(pick)
        self.events=QPlainTextEdit();self.events.setPlaceholderText("event:/vo/my/line_01 {xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx}")
        for key,field in (("file",row),("name",self.name),("when",self.when),("events",self.events)):
            self.form.addRow(say("dialog."+key),field)
        self.finish()
        self.name.textChanged.connect(lambda *_:self.check())
        self.check()

    def check(self):
        self.ok.setEnabled(bool(self.name.text().strip() and self.file.text()))

    def pick(self):
        picked,_=QFileDialog.getOpenFileName(self,self.say("dialog.pick"),"","FMOD Bank (*.bank)")
        if picked:
            self.file.setText(picked)
            if not self.name.text():
                self.name.setText(picked.replace("\\","/").rsplit("/",1)[-1].rpartition(".")[0].casefold())
        self.check()

    def found(self):
        rows=[line.split() for line in self.events.toPlainText().splitlines() if line.strip()]
        return self.name.text(),self.when.currentData(),self.file.text(),tuple((r[0],r[1] if len(r)>1 else "") for r in rows)


class EventDialog(_Dialog):
    def __init__(self,parent,say,event,guid,when):
        super().__init__(parent,say,say("button.set_event"),"dialog.event_help")
        self.event,self.guid=TextField(),TextField()
        self.event.setText(event);self.guid.setText(guid)
        if when in LOAD_WHEN:
            self.when.setCurrentIndex(LOAD_WHEN.index(when))
        for key,field in (("event",self.event),("guid",self.guid),("when",self.when)):
            self.form.addRow(say("dialog."+key),field)
        self.finish()

    def found(self):
        return self.event.text(),self.guid.text(),self.when.currentData()
