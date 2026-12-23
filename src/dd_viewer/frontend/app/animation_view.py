"""Resource Manager > animation and effects.

The animation sets of the registered game and mods, finished sets that take their place in the book, and the
effects each skill shows. Sets are not played: only their pictures are shown.
"""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QDialog,QDialogButtonBox,QFileDialog,QHBoxLayout,QLabel,QListWidget,QListWidgetItem,QTableWidgetItem,
    QVBoxLayout,QWidget)
from dd_viewer.backend.parser.animations import skill_effects
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.app.text_colours_view import TextColoursView
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,SegmentChoice,SelectField,TextField,label as plain_label
from dd_viewer.shared.models.game_animations import (ANIMATIONS_SCOPE,FX_FIELDS,FX_NAME,OWN_FX,SET_FILES_SCOPE,SkillEffects,actor_of,
    set_name)
from dd_viewer.shared.models.resource_browser import DETAIL_SCOPE

MODES=("sets","skills")
SET_COLUMNS=("name","folder","source","version","state","book")
SKILL_COLUMNS=("skill","actor","source","anim",*FX_FIELDS)
BY_MODE={"sets":("put","replace","replace_pc","reset"),"skills":("effect","no_effect","reset_art")}
MAX_CHOICES=2000


class AnimationView(QWidget):
    """``ask(scope, filters)`` sends a read; ``named(text)`` gives a source its registered name;
    ``put(files)`` copies registered files, (source id, path) pairs, into the book."""
    def __init__(self,shell,book,service,ask,named,put):
        super().__init__()
        self.setObjectName("resourceAnimations")
        self.shell,self.book,self.service,self.ask,self.named,self.put_files=shell,book,service,ask,named,put
        self.page,self.rows=None,()
        self.waiting=None                   # (skeleton, source id, what to do with its SetFiles)
        self.picture_for=None               # (source id, path) of the picture that was asked for
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label();self.intro.setWordWrap(True)
        root.addWidget(self.intro)
        self.mode=SegmentChoice();self.mode.setObjectName("motionMode")
        for mode in MODES:
            self.mode.addItem("",mode)
        root.addWidget(self.mode)
        self.query=TextField();self.query.setObjectName("motionQuery")
        root.addWidget(self.query)
        actions=QHBoxLayout()
        self.buttons={}
        for key in (k for keys in BY_MODE.values() for k in keys):
            button=ActionButton(role="primary" if key in ("replace","effect") else None)
            button.setObjectName("motion_"+key)
            button.clicked.connect(lambda *_,run=getattr(self,key):run())
            actions.addWidget(button)
            self.buttons[key]=button
        actions.addStretch(1)
        root.addLayout(actions)
        self.status=plain_label();self.status.setObjectName("motionStatus");self.status.setWordWrap(True)
        root.addWidget(self.status)
        body=QHBoxLayout()
        self.table=TextColoursView._table("motionTable",len(SKILL_COLUMNS),())
        self.table.setMinimumHeight(420)
        body.addWidget(self.table,3)
        self.side=QWidget()
        side=QVBoxLayout(self.side);side.setContentsMargins(0,0,0,0)
        self.info=plain_label();self.info.setWordWrap(True);self.info.setMinimumWidth(260)
        side.addWidget(self.info)
        self.pages=SelectField();self.pages.setObjectName("motionPages")
        side.addWidget(self.pages)
        self.picture=QLabel();self.picture.setObjectName("motionPicture")
        side.addWidget(self.picture)
        side.addStretch(1)
        body.addWidget(self.side,2)
        root.addLayout(body,1)
        self.mode.currentIndexChanged.connect(lambda *_:self.render())
        self.query.textChanged.connect(lambda *_:self.render())
        self.pages.currentIndexChanged.connect(lambda *_:self.ask_picture())
        self.table.currentCellChanged.connect(lambda r,c,p,q:self.show_row() if r!=p else self.update_buttons() if c!=q else None)
        book.changed.connect(self.render)
        book.busy_changed.connect(self.update_buttons)

    def say(self,key,**values):
        text=self.shell.ui("alpha.resource.motion."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"))
        for i,mode in enumerate(MODES):
            self.mode.setItemText(i,self.say("mode."+mode))
        self.query.setPlaceholderText(self.say("query"));self.query.setAccessibleName(self.query.placeholderText())
        self.pages.setAccessibleName(self.say("picture"))
        for key,button in self.buttons.items():
            button.setText(self.say("button."+key));button.setAccessibleName(button.text())
        self.render()

    # -- reading ------------------------------------------------------------
    def present(self,reload):
        if reload:
            self.page=None
        if self.page is None:
            self.ask(ANIMATIONS_SCOPE,{})

    def show_page(self,page):
        self.page=page
        self.render()
        text=self.say("summary",sets=len(page.sets),broken=sum(not s.complete for s in page.sets),arts=len(page.arts)) \
            if page.sets or page.arts else self.say("empty")
        if page.unreadable:
            text+=" "+self.say("unreadable",names=", ".join(page.unreadable[:3]),count=len(page.unreadable))
        self.status.setText(text)

    def skills(self):
        """Every skill line; the book's version of an art file takes the place of the registered one."""
        mine,out,seen=self.book.arts,[],set()
        for art in (self.page.arts if self.page is not None else ()):
            own=mine.get(art.path.casefold())
            if own is None:
                out+=[SkillEffects(art.path,art.source_id,art.source_label,*s) for s in dict.fromkeys(skill_effects(art.raw))]
        for path,raw in mine.values():
            out+=[SkillEffects(path,None,"",*s) for s in dict.fromkeys(skill_effects(raw))]
        return [r for r in out if not (r in seen or seen.add(r))]

    def art_raw(self,row):
        if row.source_id is None:
            return self.book.arts[row.path.casefold()][1]
        return next(a.raw for a in self.page.arts if (a.source_id,a.path)==(row.source_id,row.path))

    def book_paths(self):
        return {f.path.casefold() for f in self.book.view.files} if self.book.view is not None else set()

    def selected(self):
        index=self.table.currentRow()
        return self.rows[index] if 0<=index<len(self.rows) else None

    @staticmethod
    def same(row):
        return (row.source_id,row.skel) if hasattr(row,"skel") else (row.path,row.skill)

    def render(self):
        mode,query,keep=self.mode.currentData(),self.query.text().strip().casefold(),self.selected()
        column=self.table.currentColumn()
        if mode=="sets":
            self.rows=tuple(s for s in (self.page.sets if self.page is not None else ()) if query in s.skel.casefold())
        else:
            self.rows=tuple(r for r in self.skills() if query in f"{r.path} {r.skill} {' '.join(v for _,v in r.fields)}".casefold())
        columns,mine=SET_COLUMNS if mode=="sets" else SKILL_COLUMNS,self.book_paths()
        self.table.blockSignals(True)
        self.table.setColumnCount(len(columns))
        self.table.setHorizontalHeaderLabels([self.say("col."+c) for c in columns])
        for i,width in enumerate((170,150,110,60,70) if mode=="sets" else (150,110,110,120,120,120,100)):
            self.table.setColumnWidth(i,width)
        self.table.setRowCount(len(self.rows))
        for i,row in enumerate(self.rows):
            for c,text in enumerate(self.cells(row,mine)):
                item=QTableWidgetItem(text)
                item.setToolTip(row.skel if mode=="sets" and c<2 else text)
                self.table.setItem(i,c,item)
        index=next((i for i,r in enumerate(self.rows) if keep is not None and self.same(r)==self.same(keep)),0 if self.rows else -1)
        self.table.setCurrentCell(index,(column if 0<=column<len(columns) else 0) if index>=0 else -1)
        self.table.blockSignals(False)
        for key,button in self.buttons.items():
            button.setVisible(key in BY_MODE[mode])
        self.side.setVisible(mode=="sets")
        self.show_row()

    def cells(self,row,mine):
        if isinstance(row,SkillEffects):
            source=self.say("in_book") if row.source_id is None else self.named(row.source_label)
            return row.skill,actor_of(row.path).rpartition("/")[2],source,row.anim,*(row.get(f) for f in FX_FIELDS)
        state=self.say("whole") if row.complete else self.say("no_atlas") if row.atlas is None else self.say("no_picture")
        return (row.skel.rpartition("/")[2][:-len(".skel")],row.skel.rpartition("/")[0],self.named(row.source_label),row.version or "?",state,
            self.say("in_book") if row.skel.casefold() in mine else "")

    def show_row(self):
        row=self.selected()
        self.picture.clear()
        self.picture_for=None
        self.pages.blockSignals(True)
        self.pages.clear()
        if row is not None and not isinstance(row,SkillEffects):
            for source,path in row.owners:
                if path.casefold().endswith(".png"):
                    self.pages.addItem(path,(str(source),path))
            lines=[row.skel.rpartition("/")[2],self.named(row.source_label),self.say("facts",version=row.version or "?",pages=len(row.pages))]
            lost=[name for name,found in row.pages if not found]
            if row.atlas is None:
                lines.append(self.say("lost_atlas"))
            if lost:
                lines.append(self.say("lost_pictures",names=", ".join(lost)))
            uses=self.users(row)
            if uses:
                lines.append(self.say("used_by",names=", ".join(uses[:12]),count=len(uses)))
            lines.append(self.say("not_played"))
            self.info.setText("\n".join(lines))
        else:
            self.info.setText("")
        self.pages.blockSignals(False)
        self.pages.setVisible(self.pages.count()>1)
        self.ask_picture()
        self.update_buttons()

    def users(self,row):
        """Skills of the same actor that show this effect."""
        actor,name=actor_of(row.skel),set_name(row.skel)
        if not row.effect or not actor:
            return []
        return list(dict.fromkeys(s.skill for s in self.skills() if actor_of(s.path)==actor and
            any(v.casefold()==name for f,v in s.fields if f in OWN_FX)))

    def ask_picture(self):
        """Only when nothing else is being read: a picture never pushes a change aside."""
        found,row=self.pages.currentData(),self.selected()
        self.picture.clear()
        if found is None or row is None or self.waiting is not None or self.isHidden():
            return
        self.picture_for=tuple(found)
        self.ask(DETAIL_SCOPE,{"source":found[0],"path":found[1]})

    def takes(self,detail):
        """True when this answer is the picture that was asked for here."""
        if self.isHidden() or self.picture_for is None or (str(detail.row.source_id),detail.row.path)!=self.picture_for:
            return False
        self.picture_for=None
        pixmap=preview(detail.image,360,300)
        if pixmap is not None:
            self.picture.setPixmap(pixmap)
        self.status.setText("" if pixmap is not None else self.say("picture_failed"))
        return True

    def update_buttons(self):
        row,idle=self.selected(),not self.book.edits.busy
        skill=isinstance(row,SkillEffects)
        whole=row is not None and not skill
        self.buttons["put"].setEnabled(idle and whole)
        for key in ("replace","replace_pc"):
            self.buttons[key].setEnabled(idle and whole and row.atlas is not None)
        self.buttons["reset"].setEnabled(idle and whole and row.skel.casefold() in self.book_paths())
        self.buttons["effect"].setEnabled(idle and skill)
        self.buttons["no_effect"].setEnabled(idle and skill and bool(row.get(self.field())))
        self.buttons["reset_art"].setEnabled(idle and skill and row.source_id is None)

    def field(self):
        """The effect field of the chosen cell; the first one when another column is chosen."""
        column=self.table.currentColumn()-(len(SKILL_COLUMNS)-len(FX_FIELDS))
        return FX_FIELDS[max(0,column)]

    # -- changes --------------------------------------------------------------
    def cancelled(self):
        self.status.setText(self.book.edits.say("cancelled"))
        return False

    def approve(self,title,question,message):
        def ask(change):
            lines=[question]+[self.say("warning."+key.lower(),detail=detail) for key,detail in change.warnings]
            lines.append(self.say("files",names="\n".join(change.paths[:12]),count=len(change.paths)))
            lines.append(self.book.edits.say("confirm.scope"))
            if not confirm(self,title,"\n\n".join(lines)):
                return self.cancelled()
            self.book.store(self.service.apply,change,message)
        return ask

    def read_set(self,row,then):
        """Ask for the bytes of a registered set, then call ``then(SetFiles)``."""
        self.waiting=(row.skel,then)
        self.picture_for=None
        self.ask(SET_FILES_SCOPE,{"path":row.skel,"source":str(row.source_id)})

    def show_set(self,files):
        if self.waiting is not None and self.waiting[0]==files.skel:
            then,self.waiting=self.waiting[1],None
            self.status.setText("")
            then(files)

    def read_failed(self):
        self.waiting=self.picture_for=None

    def put(self):
        one={}
        for source,path in self.selected().owners:      # one file for each path: the first source found
            one.setdefault(path.casefold(),(str(source),path))
        return self.put_files(tuple(one.values()))

    def replace(self):
        row=self.selected()
        choices=[(f"{s.skel} · {self.named(s.source_label)}",s) for s in self.page.sets if s.complete and s is not row]
        new=PickDialog(self,self.say,self.say("button.replace"),self.say("pick_set",name=row.skel.rpartition("/")[2]),choices).choose()
        if new is None:
            return self.cancelled()
        return self.read_set(new[0],lambda files:self.replace_with(row,files))

    def replace_pc(self):
        row=self.selected()
        picked,_=QFileDialog.getOpenFileName(self,self.say("button.replace_pc"),"","Spine (*.skel)")
        if not picked:
            return self.cancelled()
        return self.book.run(lambda:self.service.from_pc(picked),lambda files:self.replace_with(row,files,later=True))

    def replace_with(self,row,new,later=False):
        """``later``: the worker that read the files is free again only after this call."""
        def check(old):
            target=self.book.target()
            if target is None:
                return self.cancelled()
            copy_id,token,title=target
            name=row.skel.rpartition("/")[2]
            self.after(later and old is None,lambda:self.book.run(
                lambda:self.service.check_replace(copy_id,token,row,old,new,title=title),
                self.approve(self.say("button.replace"),self.say("confirm.replace",old=name,new=new.skel.rpartition("/")[2]),self.say("done.replace",name=name))))
        if row.complete:
            self.read_set(row,check)
        else:
            check(None)

    @staticmethod
    def after(later,call):
        QTimer.singleShot(0,call) if later else call()

    def reset(self):
        row,view=self.selected(),self.book.view
        name=row.skel.rpartition("/")[2]
        return self.book.run(lambda:self.service.check_reset(view.copy_id,view.token,name,row.files),
            self.approve(self.say("button.reset"),self.say("confirm.reset",name=name),self.say("done.reset",name=name)))

    def reset_art(self):
        row,view=self.selected(),self.book.view
        return self.book.run(lambda:self.service.check_reset(view.copy_id,view.token,row.path,(row.path,)),
            self.approve(self.say("button.reset_art"),self.say("confirm.reset_art",name=row.path),self.say("done.reset",name=row.path)))

    def effect_choices(self,row,field):
        """(text, (name, AnimationSet to copy in or None)). The actor's own effects first, then names its skills use,
        then the effects of the others. A chest effect is shared, so only names already in use are offered."""
        actor,out,names=actor_of(row.path),[],set()
        def add(name,where,bring=None):
            if FX_NAME.fullmatch(name) and (bring is not None or name not in names):
                if bring is None:
                    names.add(name)
                out.append((f"{name} · {where}",(name,bring)))
        effects=[s for s in (self.page.sets if self.page is not None else ()) if s.effect]
        if field in OWN_FX:
            for s in effects:
                if actor and actor_of(s.skel)==actor:
                    add(set_name(s.skel),self.say("own_effect"))
        for s in self.skills():
            if field not in OWN_FX or actor_of(s.path)==actor:
                if s.get(field):
                    add(s.get(field),self.say("in_use"))
        if field in OWN_FX and actor:
            for s in effects:
                if s.complete and actor_of(s.skel)!=actor:
                    add(set_name(s.skel),self.say("bring",place=f"{s.skel.rpartition('/')[0]} · {self.named(s.source_label)}"),s)
        return out

    def effect(self):
        row,field=self.selected(),self.field()
        found=PickDialog(self,self.say,self.say("button.effect"),self.say("pick_effect",skill=row.skill,field=self.say("col."+field)),
            self.effect_choices(row,field)).choose()
        if found is None:
            return self.cancelled()
        name,bring=found[0]
        if bring is None:
            return self.set_effect(row,field,name)
        taken={set_name(s.skel) for s in self.page.sets if s.effect and actor_of(s.skel)==actor_of(row.path)}
        base,n=name,2
        while name in taken:                # never over the actor's own effect of the same name
            name,n=f"{base}_{n}",n+1
        return self.read_set(bring,lambda files:self.set_effect(row,field,name,files))

    def no_effect(self):
        return self.set_effect(self.selected(),self.field(),"")

    def set_effect(self,row,field,name,bring=None):
        target=self.book.target()
        if target is None:
            return self.cancelled()
        copy_id,token,title=target
        raw=self.art_raw(row)
        question=self.say("confirm.effect",skill=row.skill,field=self.say("col."+field),name=name) if name else \
            self.say("confirm.no_effect",skill=row.skill,field=self.say("col."+field))
        return self.book.run(lambda:self.service.check_effect(copy_id,token,row.path,raw,row.skill,field,name,bring,title=title),
            self.approve(self.say("button.effect" if name else "button.no_effect"),question,self.say("done.effect",skill=row.skill)))


class PickDialog(QDialog):
    """One choice from a long list, with a search."""
    def __init__(self,parent,say,title,text,choices):
        super().__init__(parent)
        self.choices=choices
        self.setWindowTitle(title)
        self.setMinimumSize(640,480)
        root=QVBoxLayout(self)
        note=plain_label(text);note.setWordWrap(True)
        root.addWidget(note)
        self.query=TextField();self.query.setPlaceholderText(say("query"));self.query.setAccessibleName(say("query"))
        root.addWidget(self.query)
        self.list=QListWidget();self.list.setObjectName("motionChoices")
        root.addWidget(self.list,1)
        box=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        self.ok=box.button(QDialogButtonBox.StandardButton.Ok);self.ok.setText(say("choose"))
        box.button(QDialogButtonBox.StandardButton.Cancel).setText(say("cancel"))
        box.accepted.connect(self.accept);box.rejected.connect(self.reject)
        root.addWidget(box)
        self.query.textChanged.connect(lambda *_:self.fill())
        self.list.currentRowChanged.connect(lambda r:self.ok.setEnabled(r>=0))
        self.list.itemDoubleClicked.connect(lambda *_:self.accept())
        self.fill()

    def fill(self):
        words=self.query.text().casefold().split()
        self.list.clear()
        shown=0
        for i,(text,_) in enumerate(self.choices):
            if shown<MAX_CHOICES and all(w in text.casefold() for w in words):
                item=QListWidgetItem(text);item.setData(Qt.ItemDataRole.UserRole,i);item.setToolTip(text)
                self.list.addItem(item)
                shown+=1
        self.ok.setEnabled(False)

    def choose(self):
        """A tuple with the value, or None: a value may itself be a tuple."""
        if not self.exec() or self.list.currentItem() is None:
            return None
        return (self.choices[self.list.currentItem().data(Qt.ItemDataRole.UserRole)][1],)
