"""Resource Manager > game UI > placement.

Where the game puts the parts of its screens, how large they are, their colours and alignment. A rough
drawing shows the positions; dragging one or typing other numbers changes it. Nothing is stored before Save.
"""
from PySide6.QtCore import QPointF,QRectF,Qt,Signal
from PySide6.QtGui import QColor,QPainter,QPen
from PySide6.QtWidgets import QColorDialog,QHBoxLayout,QSizePolicy,QTableWidgetItem,QVBoxLayout,QWidget
from dd_viewer.backend.parser.layouts import read_fields,write_values
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.app.text_colours_view import TextColoursView
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.frontend.components.primitives import ActionButton,SelectField,TextField,label as plain_label
from dd_viewer.shared.models.game_layouts import KINDS,LAYOUTS_SCOPE,SCREEN,places
from dd_viewer.shared.models.resource_browser import DETAIL_SCOPE

COLUMNS=("element","field","kind","values")
MAX_VALUES=8
GRAB=9                                      # pixels around a point that still take hold of it


class LayoutCanvas(QWidget):
    """The game screen, scaled down, with one mark for each position."""
    picked=Signal(int)                      # field number
    moved=Signal(int,int,int)               # field number, change to the right and down in screen units

    def __init__(self):
        super().__init__()
        self.setObjectName("layoutCanvas")
        self.setMinimumSize(384,216)
        policy=QSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self.setMouseTracking(True)
        self.places,self.names,self.current,self.background=(),{},None,None
        self.start=self.shift=None

    def heightForWidth(self,width):
        return width*SCREEN[1]//SCREEN[0]

    def scale(self):
        return min(self.width()/SCREEN[0],self.height()/SCREEN[1])

    def show_places(self,found,names,current):
        self.places,self.names,self.current=found,names,current
        self.update()

    def box(self,place):
        s=self.scale()
        dx,dy=self.shift if self.shift and place.field==self.current else (0,0)
        return QRectF((place.x+dx)*s,(place.y+dy)*s,place.width*s,place.height*s)

    def at(self,point):
        """The smallest mark under the pointer; the chosen one first."""
        hits=[(p.field!=self.current,p.width*p.height,p.field) for p in self.places
            if self.box(p).adjusted(-GRAB,-GRAB,GRAB,GRAB).contains(point)]
        return min(hits)[2] if hits else None

    def paintEvent(self,_event):
        painter=QPainter(self)
        s=self.scale()
        screen=QRectF(0,0,SCREEN[0]*s,SCREEN[1]*s)
        painter.fillRect(screen,QColor(16,17,24))
        if self.background is not None:
            painter.setOpacity(.6)
            painter.drawPixmap(screen,self.background,QRectF(self.background.rect()))
            painter.setOpacity(1)
        painter.setPen(QColor(90,94,120));painter.drawRect(screen.adjusted(0,0,-1,-1))
        for place in sorted(self.places,key=lambda p:p.field==self.current):
            chosen=place.field==self.current
            colour=QColor(240,170,90) if chosen else QColor(120,160,220)
            painter.setPen(QPen(colour,2 if chosen else 1))
            box=self.box(place)
            if place.width and place.height:
                painter.drawRect(box)
            painter.drawLine(box.topLeft()-QPointF(5,0),box.topLeft()+QPointF(5,0))
            painter.drawLine(box.topLeft()-QPointF(0,5),box.topLeft()+QPointF(0,5))
            if chosen:
                painter.drawText(box.topLeft()+QPointF(8,16),self.names.get(place.field,""))

    def mousePressEvent(self,event):
        hit=self.at(event.position())
        if event.button()==Qt.MouseButton.LeftButton and hit is not None:
            self.current,self.start,self.shift=hit,event.position(),(0,0)
            self.picked.emit(hit)

    def mouseMoveEvent(self,event):
        if self.start is None:
            hit=self.at(event.position())
            self.setToolTip(self.names.get(hit,"") if hit is not None else "")
            return
        way=(event.position()-self.start)/self.scale()
        self.shift=round(way.x()),round(way.y())
        self.update()

    def mouseReleaseEvent(self,_event):
        shift,self.start,self.shift=self.shift,None,None
        if shift and any(shift):
            self.moved.emit(self.current,*shift)
        self.update()


class LayoutView(QWidget):
    """``ask(scope, filters)`` sends a read; ``named(text)`` gives a source its registered name."""
    def __init__(self,shell,book,service,ask,named):
        super().__init__()
        self.setObjectName("resourceLayouts")
        self.shell,self.book,self.service,self.ask,self.named=shell,book,service,ask,named
        self.page=None
        self.files=()                       # (key, name on screen, path, bytes, pictures)
        self.drafts={}                      # key → (bytes the changes were made on, {(field, value): text})
        self.fields,self.shown,self.waiting=(),(),None
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label();self.intro.setWordWrap(True)
        root.addWidget(self.intro)
        top=QHBoxLayout()
        self.file=SelectField();self.file.setObjectName("layoutFile")
        self.kind=SelectField();self.kind.setObjectName("layoutKind")
        self.query=TextField();self.query.setObjectName("layoutQuery")
        top.addWidget(self.file,3);top.addWidget(self.kind);top.addWidget(self.query,2)
        root.addLayout(top)
        actions=QHBoxLayout()
        self.buttons={}
        for key in ("save","drop","reset"):
            button=ActionButton(role="primary" if key=="save" else None)
            button.setObjectName("layout_"+key)
            button.clicked.connect(lambda *_,run=getattr(self,key):run())
            actions.addWidget(button)
            self.buttons[key]=button
        actions.addStretch(1)
        self.picture_label=plain_label();self.picture=SelectField();self.picture.setObjectName("layoutPicture");self.picture.setMinimumWidth(220)
        actions.addWidget(self.picture_label);actions.addWidget(self.picture)
        root.addLayout(actions)
        self.status=plain_label();self.status.setObjectName("layoutStatus");self.status.setWordWrap(True)
        root.addWidget(self.status)
        body=QHBoxLayout()
        self.table=TextColoursView._table("layoutTable",len(COLUMNS),(170,150,60))
        self.table.setMinimumHeight(420)
        body.addWidget(self.table,1)
        side=QVBoxLayout()
        self.canvas=LayoutCanvas()
        side.addWidget(self.canvas)
        self.rough=plain_label();self.rough.setWordWrap(True)
        side.addWidget(self.rough)
        self.title=plain_label();self.title.setWordWrap(True)
        side.addWidget(self.title)
        row=QHBoxLayout()
        self.boxes=[]
        for i in range(MAX_VALUES):
            box=TextField();box.setClearButtonEnabled(False);box.setObjectName(f"layoutValue{i}")
            box.editingFinished.connect(lambda n=i:self.typed(n))
            row.addWidget(box)
            self.boxes.append(box)
        self.colour=ActionButton();self.colour.setObjectName("layoutColour")
        self.colour.clicked.connect(lambda *_:self.pick_colour())
        row.addWidget(self.colour);row.addStretch(1)
        side.addLayout(row)
        side.addStretch(1)
        body.addLayout(side,1)
        root.addLayout(body,1)
        self.file.currentIndexChanged.connect(lambda *_:self.open_file())
        self.picture.currentIndexChanged.connect(lambda *_:self.ask_picture())
        self.kind.currentIndexChanged.connect(lambda *_:self.render())
        self.query.textChanged.connect(lambda *_:self.render())
        self.table.currentCellChanged.connect(lambda r,_c,p,_p:self.show_field() if r!=p else None)
        self.canvas.picked.connect(self.select_field)
        self.canvas.moved.connect(self.move_field)
        book.changed.connect(self.book_changed)
        book.busy_changed.connect(self.update_buttons)

    def say(self,key,**values):
        text=self.shell.ui("alpha.resource.layout."+key)
        return text.format(**values) if values else text

    def translate(self):
        self.intro.setText(self.say("intro"));self.rough.setText(self.say("rough"))
        for key,button in self.buttons.items():
            button.setText(self.say("button."+key));button.setAccessibleName(button.text())
        self.colour.setText(self.say("pick_colour"));self.colour.setAccessibleName(self.colour.text())
        self.query.setPlaceholderText(self.say("query"));self.query.setAccessibleName(self.query.placeholderText())
        self.file.setAccessibleName(self.say("file"));self.kind.setAccessibleName(self.say("col.kind"))
        self.picture_label.setText(self.say("picture"));self.picture.setAccessibleName(self.say("picture"))
        keep=self.kind.currentData()
        self.kind.blockSignals(True)
        self.kind.clear()
        self.kind.addItem(self.say("kind.all"),None)
        for kind in KINDS:
            self.kind.addItem(self.say("kind."+kind.lower()),kind)
        self.kind.setCurrentIndex(max(0,self.kind.findData(keep)) if keep else 0)
        self.kind.blockSignals(False)
        self.table.setHorizontalHeaderLabels([self.say("col."+c) for c in COLUMNS])
        self.fill_files()

    # -- files ------------------------------------------------------------
    def present(self,reload):
        if reload:
            self.page=None
        if self.page is None:
            self.ask(LAYOUTS_SCOPE,{})

    def show_page(self,page):
        self.page=page
        self.fill_files()
        text=self.say("summary",count=len(page.files)) if page.files else self.say("empty")
        if page.unreadable:
            text+=" "+self.say("unreadable",names=", ".join(page.unreadable[:3]),count=len(page.unreadable))
        self.status.setText(text)

    def book_changed(self):
        self.fill_files()

    def fill_files(self):
        """Registered files, and the ones only the book has. The book's version of a file is shown once it has one."""
        mine,keep=self.book.layouts,self.file.currentData()
        rows=[((str(f.source_id),f.path),f"{f.path} · {self.named(f.source_label)}",f.path,f.raw,f.pictures)
            for f in (self.page.files if self.page is not None else ())]
        known={r[2].casefold() for r in rows}
        rows+=[(("",path),f"{path} · {self.say('own')}",path,raw,()) for low,(path,raw) in mine.items() if low not in known]
        self.files=tuple(rows)
        self.file.blockSignals(True)
        self.file.clear()
        for key,name,path,_,_ in rows:
            self.file.addItem(("● " if path.casefold() in mine else "")+name,key)
        self.file.setCurrentIndex(max(0,next((i for i,r in enumerate(rows) if r[0]==keep),0)) if rows else -1)
        self.file.blockSignals(False)
        self.open_file(keep==self.file.currentData())

    def current(self):
        index=self.file.currentIndex()
        return self.files[index] if 0<=index<len(self.files) else None

    def base(self):
        """The bytes on screen before this session's unsaved changes."""
        row=self.current()
        return self.book.layouts.get(row[2].casefold(),(row[2],row[3]))[1]

    def draft(self):
        row=self.current()
        found=self.drafts.get(row[0]) if row is not None else None
        return found[1] if found is not None and found[0]==self.base() else {}

    def open_file(self,same=False):
        row=self.current()
        self.fields=read_fields(self.base()) if row is not None else ()
        if not same:
            self.canvas.background,self.waiting=None,None
            self.picture.blockSignals(True)
            self.picture.clear()
            self.picture.addItem(self.say("no_picture"),None)
            for path in row[4] if row is not None else ():
                self.picture.addItem(path.rsplit("/",1)[-1],path)
            self.picture.blockSignals(False)
        self.render()

    def ask_picture(self):
        path=self.picture.currentData()
        self.canvas.background=None
        self.canvas.update()
        self.waiting=(self.current()[0][0],path) if path else None
        if path:
            self.ask(DETAIL_SCOPE,{"path":path,"source":self.waiting[0]})

    def takes(self,detail):
        """True when this answer is the background that was asked for here."""
        if self.waiting!=(str(detail.row.source_id),detail.row.path):
            return False
        self.waiting=None
        self.canvas.background=preview(detail.image,960,540)
        self.canvas.update()
        self.status.setText("" if self.canvas.background is not None else self.say("picture_failed"))
        return True

    # -- values -------------------------------------------------------------
    def now(self):
        """The fields with the unsaved changes in them."""
        draft=self.draft()
        return read_fields(write_values(self.base(),draft)) if draft else self.fields

    def field_index(self):
        row=self.table.currentRow()
        return self.shown[row] if 0<=row<len(self.shown) else None

    def render(self):
        keep=self.field_index()
        fields,draft=self.now(),self.draft()
        query,kind=self.query.text().strip().casefold(),self.kind.currentData()
        self.shown=tuple(i for i,f in enumerate(fields) if (kind is None or f.kind==kind) and
            (query in f.element.casefold() or query in f.name.casefold()))
        changed={i for i,_ in draft}
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.shown))
        for r,i in enumerate(self.shown):
            f=fields[i]
            for c,text in enumerate((f.element,f.name,self.say("kind."+f.kind.lower()),
                    ("● " if i in changed else "")+" ".join(v.text for v in f.values))):
                item=QTableWidgetItem(text);item.setToolTip(text)
                self.table.setItem(r,c,item)
        self.table.setCurrentCell(self.shown.index(keep) if keep in self.shown else 0 if self.shown else -1,0 if self.shown else -1)
        self.table.blockSignals(False)
        self.show_field()

    def show_field(self):
        fields,index=self.now(),self.field_index()
        f=fields[index] if index is not None else None
        found=places(fields)
        self.canvas.show_places(found,{p.field:f"{fields[p.field].element} .{fields[p.field].name}" for p in found},index)
        self.title.setText("" if f is None else f"{f.element} .{f.name}"+(" · "+self.say("relative")
            if f.kind=="POSITION" and all(p.field!=index for p in found) else ""))
        for i,box in enumerate(self.boxes):
            box.setVisible(f is not None and i<len(f.values))
            if f is not None and i<len(f.values):
                box.setText(f.values[i].text)
                box.setReadOnly(not f.editable(i))
                box.setAccessibleName(f"{f.name} {i+1}")
        self.colour.setVisible(f is not None and f.rgb is not None)
        self.update_buttons()

    def select_field(self,index):
        if index not in self.shown:
            for box in (self.kind,self.query):
                box.blockSignals(True)
            self.kind.setCurrentIndex(0);self.query.clear()
            for box in (self.kind,self.query):
                box.blockSignals(False)
            self.render()
        self.table.setCurrentCell(self.shown.index(index),0)

    def change(self,index,values):
        """``values``: {value number: text}. A value typed back to what it was is no change."""
        row,draft=self.current(),dict(self.draft())
        fine=True
        for i,text in values.items():
            old=self.fields[index]
            if not old.allows(i,text):
                fine=False
            elif text==old.values[i].text:
                draft.pop((index,i),None)
            else:
                draft[(index,i)]=text
        self.drafts[row[0]]=(self.base(),draft)
        self.render()
        self.status.setText(self.say("changed",count=len(draft)) if fine else self.say("bad_value"))
        return fine

    def typed(self,number):
        index,box=self.field_index(),self.boxes[number]
        if index is None or box.isReadOnly() or number>=len(self.now()[index].values):
            return
        text=box.text().strip()
        if text!=self.now()[index].values[number].text:
            self.change(index,{number:text})

    def move_field(self,index,dx,dy):
        f=self.now()[index]
        values={}
        for i,way in ((0,dx),(1,dy)):
            text=f.values[i].text
            values[i]=str(int(text)+way) if "." not in text else f"{float(text)+way:.{len(text.rpartition('.')[2])}f}"
        self.change(index,values)

    def pick_colour(self):
        index=self.field_index()
        colour=QColorDialog.getColor(QColor(*self.now()[index].rgb),self,self.say("pick_colour"))
        if colour.isValid():
            self.change(index,{0:str(colour.red()),1:str(colour.green()),2:str(colour.blue())})

    # -- the book -------------------------------------------------------------
    def update_buttons(self):
        row,idle=self.current(),not self.book.edits.busy
        draft=self.draft() if row is not None else {}
        self.buttons["save"].setEnabled(idle and bool(draft))
        self.buttons["drop"].setEnabled(bool(draft))
        self.buttons["reset"].setEnabled(idle and row is not None and row[2].casefold() in self.book.layouts)

    def cancelled(self):
        self.status.setText(self.book.edits.say("cancelled"))
        return False

    def drop(self):
        self.drafts.pop(self.current()[0],None)
        self.render()
        self.status.setText(self.say("dropped"))

    def ask_store(self,title,question,message):
        def ask(change):
            if not confirm(self,title,question(change)+"\n\n"+self.book.edits.say("confirm.scope")):
                return self.cancelled()
            self.book.store(self.service.apply,change,message)
        return ask

    def save(self):
        target=self.book.target()
        if target is None:
            return self.cancelled()
        copy_id,token,title=target
        path,shown,draft=self.current()[2],self.base(),dict(self.draft())
        return self.book.run(lambda:self.service.check(copy_id,token,path,shown,draft,title=title),
            self.ask_store(self.say("button.save"),lambda c:self.say("confirm.save",path=c.path,count=c.count),self.say("done.save",path=path)))

    def reset(self):
        view,path=self.book.view,self.current()[2]
        return self.book.run(lambda:self.service.check_reset(view.copy_id,view.token,path),
            self.ask_store(self.say("button.reset"),lambda c:self.say("confirm.reset",path=c.path),self.say("done.reset",path=path)))
