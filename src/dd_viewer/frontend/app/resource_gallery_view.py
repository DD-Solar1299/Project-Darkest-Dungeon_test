"""Resource Manager > pictures: look, compare, pick and edit in one place.

Left the contents (menu > owner), in the middle a board, one large page or a comparison, right what is being made.
A picked picture is a copy in the working book (work_book); the game and the mods are only read. The pictures are
made by quiet reads (TaskBridge.submit_quiet) for what is on screen.
"""
from collections import defaultdict
import re

from PySide6.QtCore import QObject,QSize,Qt,QTimer,Signal
from PySide6.QtGui import QIcon,QKeySequence,QPixmap,QShortcut
from PySide6.QtWidgets import (QAbstractItemView,QBoxLayout,QFrame,QGridLayout,QHBoxLayout,QListWidget,QListWidgetItem,QStackedWidget,
    QToolButton,QTreeWidget,QTreeWidgetItem,QVBoxLayout,QWidget)

from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.app.image_edit_dialog import ImageEditDialog
from dd_viewer.frontend.app.saved_book_view import ask_change
from dd_viewer.frontend.components.picture_board import PictureBoard,PicturePage,Section,Tile
from dd_viewer.frontend.components.primitives import ActionButton,SegmentChoice,SelectField,TextField,label as plain_label
from dd_viewer.frontend.components.wrap_row import WrapRow
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.resource_browser import CATEGORIES,MAX_TEXT,resource_address
from dd_viewer.shared.models.resource_gallery import (GALLERY_SCOPE,LARGE,NUMBERS,PICTURES_SCOPE,POSES,SECTIONS,SHARED,SHELVES,SMALL,
    owner_of,picture_key,section_of,short_name,skin_of,to_skin)

VIEWS=("board","page","compare")
MAX_COMPARED=4
AT_ONCE=6                # few enough that the first ones show quickly
SOON,LATER=40,300        # ms: after a scroll, and while something else is read
MAX_FAILED=3
MAX_PIXMAPS=2500
NARROW=820


class LookPixmaps(QObject):
    """Brings the pictures the screen asks for, and only while nothing else is read."""
    arrived=Signal()

    def __init__(self,parent,bridge,wanted):
        super().__init__(parent)
        self.bridge,self.wanted=bridge,wanted        # wanted() → keys (files, size), the most important first
        self.pixmaps,self.asked,self.failures={},None,0
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.ask)
        self.works=getattr(bridge,"submit_quiet",None) is not None
        if self.works:
            bridge.quiet_completed.connect(self.completed)

    def wake(self,delay=SOON):
        if self.works and not self.timer.isActive():
            self.timer.start(delay)

    def reset(self):
        self.pixmaps.clear()
        self.failures=0

    def ask(self):
        if self.asked is not None or self.failures>=MAX_FAILED:
            return
        missing=list(dict.fromkeys(k for k in self.wanted() if k not in self.pixmaps))
        if not missing:
            return
        size=missing[0][1]
        looks=tuple(files for files,s in missing if s==size)[:1 if size==LARGE else AT_ONCE]
        command=ReadCommand(ReadOperation.MODULE_READ,query=Query(PICTURES_SCOPE,"english",filters={"looks":looks,"size":size}),
            source_types=tuple(SOURCE_TYPES))
        if self.bridge.submit_quiet(command):
            self.asked=command
        else:
            self.wake(LATER)

    def completed(self,command,result):
        if command is not self.asked:
            return
        self.asked=None
        if result.status is ResultStatus.OK:
            if len(self.pixmaps)>MAX_PIXMAPS:
                self.pixmaps.clear()
            size=command.query.filters["size"]
            for files,image in result.data.items:
                self.pixmaps[files,size]=preview(image,size,size)
            self.failures=0
            self.arrived.emit()
            self.wake(0)
        else:
            self.failures+=result.status is not ResultStatus.CANCELLED
            self.wake(LATER)


class CompareCard(QFrame):
    """One picture of the comparison with its buttons."""
    def __init__(self,view,entry):
        super().__init__()
        self.setProperty("component","summaryCard")
        plate,look=entry
        column=QVBoxLayout(self)
        column.setContentsMargins(10,8,10,10)
        title=plain_label(view.look_name(plate,look),wrap=True);title.setObjectName("compareTitle")
        top=QHBoxLayout()
        top.addWidget(title,1)
        self.away=QToolButton();self.away.setText("✕");self.away.setAccessibleName(view.say("compare_remove"));self.away.setToolTip(view.say("compare_remove"))
        self.away.clicked.connect(lambda *_:view.drop_compared(entry))
        top.addWidget(self.away)
        column.addLayout(top)
        source=plain_label(view.source_text(look),wrap=True);source.setProperty("tone","muted")
        column.addWidget(source)
        self.page=PicturePage(210)
        self.page.setAccessibleName(title.text()+", "+source.text())
        column.addWidget(self.page,1)
        self.size_text=plain_label();self.size_text.setProperty("tone","muted")
        column.addWidget(self.size_text)
        buttons=WrapRow()
        self.use=ActionButton(role="primary");self.use.setObjectName("compareUse")
        self.edit=ActionButton(view.say("edit"))
        self.use.clicked.connect(lambda *_:view.use(plate,look))
        self.edit.clicked.connect(lambda *_:view.edit_look(plate,look))
        for button in (self.use,self.edit):
            buttons.addWidget(button)
        column.addLayout(buttons)


class GalleryView(QWidget):
    def __init__(self,shell,bridge,work,books,ask,read_files,named):
        """``ask(command)`` submits a read; ``read_files(pairs, take)`` gives the bytes of files to ``take``;
        ``named`` turns source labels into the user's names."""
        super().__init__()
        self.setObjectName("resourceGallery")
        self.shell,self.work,self.books,self.ask,self.read_files,self.named=shell,work,books,ask,read_files,named
        self.page,self.category,self.owner,self.searched=None,"",None,""
        self.plate=self.look=None
        self.known={}                    # SHA-256 of a sheet → files that draw it, for the list of picked pictures
        self.drawn=set()                 # those shown there as a figure instead of a sheet of parts
        self.compared=[]                 # [(plate, look)], the first one says which place of the game it is about
        self.after_store=None            # (path, sheet) to edit as soon as the book holds it
        self.pictures=LookPixmaps(self,bridge,self.wanted)
        self.pictures.arrived.connect(self.repaint_pictures)
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        top=WrapRow()
        self.query=TextField();self.query.setObjectName("galleryQuery");self.query.setMaxLength(MAX_TEXT)
        self.query.setMinimumWidth(180)
        self.query.returnPressed.connect(self.search)
        self.query.textChanged.connect(lambda text:self.search() if not text and self.searched else None)
        self.source=SelectField();self.source.setObjectName("gallerySource")
        self.source.setSizeAdjustPolicy(SelectField.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.source.setMinimumWidth(190)
        self.source.currentIndexChanged.connect(lambda *_:self.request())
        self.views=SegmentChoice();self.views.setObjectName("galleryViews")
        for name in VIEWS:
            self.views.addItem("",name)
        self.views.currentChanged.connect(lambda *_:self.show_view())
        top.addWidget(self.views);top.addStretch(1);top.addWidget(self.query,1);top.addWidget(self.source)
        root.addLayout(top)
        self.body=QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.body.setSpacing(12)
        root.addLayout(self.body,1)
        self.contents=QTreeWidget();self.contents.setObjectName("galleryContents")
        self.contents.setHeaderHidden(True);self.contents.setIndentation(14)
        self.contents.setMinimumWidth(150)
        self.contents.setStyleSheet("QTreeWidget { show-decoration-selected:0; }")      # no marks left of the chosen row
        self.contents.currentItemChanged.connect(self.contents_chosen)
        self.contents.itemClicked.connect(self.contents_clicked)
        self.body.addWidget(self.contents,2)
        middle=QVBoxLayout()
        self.body.addLayout(middle,8)
        self.heading=plain_label(wrap=True);self.heading.setObjectName("galleryHeading");self.heading.setProperty("tone","heading")
        self.status=plain_label(wrap=True);self.status.setObjectName("galleryStatus");self.status.setProperty("tone","muted")
        middle.addWidget(self.heading);middle.addWidget(self.status)
        self.stack=QStackedWidget()
        self.stack.setMinimumHeight(520)
        middle.addWidget(self.stack,1)
        self.stack.addWidget(self._board_page())
        self.stack.addWidget(self._single_page())
        self.stack.addWidget(self._compare_page())
        self.tray=self._tray()
        self.body.addWidget(self.tray,3)
        for board in (self.board,self.others,self.more):
            board.moved.connect(self.pictures.wake)
        work.changed.connect(self.book_changed)
        work.busy_changed.connect(self.update_buttons)
        self.translate()

    # -- parts ----------------------------------------------------------
    def _button(self,name,slot,role=None):
        button=ActionButton(role=role);button.setObjectName(name)
        button.clicked.connect(lambda *_:slot())
        return button

    def _board_page(self):
        host=QWidget();column=QVBoxLayout(host);column.setContentsMargins(0,0,0,0)
        self.board_row=QWidget();row=WrapRow(self.board_row);row.setContentsMargins(0,0,0,0)
        self.board_use=self._button("galleryUse",self.use_chosen,"primary")
        self.board_open=self._button("galleryOpen",lambda:self.open_plate(self.board.keys()[0]))
        self.board_compare=self._button("galleryCompare",self.compare_chosen)
        for button in (self.board_use,self.board_open,self.board_compare):
            row.addWidget(button)
        row.addStretch(1)
        column.addWidget(self.board_row)
        self.board=PictureBoard(self.pictures.pixmaps);self.board.setObjectName("galleryBoard")
        self.board.opened.connect(self.open_plate)
        self.board.chosen.connect(self.update_buttons)
        column.addWidget(self.board,1)
        return host

    def _single_page(self):
        host=QWidget();column=QVBoxLayout(host);column.setContentsMargins(0,0,0,0)
        row=QHBoxLayout()
        self.back=self._button("galleryPrev",lambda:self.turn(-1));self.forward=self._button("galleryNext",lambda:self.turn(1))
        self.large=PicturePage(280);self.large.setObjectName("galleryPage")
        row.addWidget(self.back);row.addWidget(self.large,1);row.addWidget(self.forward)
        column.addLayout(row,1)
        actions=WrapRow()
        self.slot_label=plain_label(wrap=False);self.slot=SelectField();self.slot.setObjectName("gallerySlot")
        self.page_use=self._button("galleryPageUse",lambda:self.use(self.plate,self.look),"primary")
        self.page_edit=self._button("galleryPageEdit",lambda:self.edit_look(self.plate,self.look))
        self.page_compare=self._button("galleryPageCompare",lambda:self.add_compared(self.plate,self.look,show=True))
        self.page_file=self._button("galleryPageFile",self.show_file)
        for widget in (self.slot_label,self.slot,self.page_use,self.page_edit,self.page_compare,self.page_file):
            actions.addWidget(widget)
        actions.addStretch(1)
        column.addLayout(actions)
        self.slot.currentIndexChanged.connect(lambda *_:self.update_buttons())
        self.others_label=plain_label();self.others_label.setProperty("tone","heading")
        column.addWidget(self.others_label)
        self.others=PictureBoard(self.pictures.pixmaps,picture=QSize(92,84),many=False,strip=True)
        self.others.setObjectName("galleryOthers")
        self.others.chosen.connect(lambda:self.show_look(self.others.keys()[0]) if self.others.keys() else None)
        column.addWidget(self.others)
        for key,step in ((Qt.Key.Key_PageUp,-1),(Qt.Key.Key_PageDown,1)):
            shortcut=QShortcut(QKeySequence(key),host);shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(lambda s=step:self.turn(s))
        return host

    def _compare_page(self):
        host=QWidget();column=QVBoxLayout(host);column.setContentsMargins(0,0,0,0)
        row=WrapRow()
        self.place_label=plain_label(wrap=False);self.place=SelectField();self.place.setObjectName("comparePlace")
        self.place.currentIndexChanged.connect(lambda *_:self.update_buttons())
        self.compare_add=self._button("compareAdd",lambda:self.views.setCurrentIndex(0))
        self.compare_clear=self._button("compareClear",self.clear_compared)
        for widget in (self.place_label,self.place,self.compare_add,self.compare_clear):
            row.addWidget(widget)
        row.addStretch(1)
        column.addLayout(row)
        self.compare_empty=plain_label();self.compare_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(self.compare_empty,1)
        self.cards_row=QHBoxLayout();self.cards=[]
        column.addLayout(self.cards_row,1)
        self.more_label=plain_label();self.more_label.setProperty("tone","heading")
        column.addWidget(self.more_label)
        self.more=PictureBoard(self.pictures.pixmaps,picture=QSize(92,84),many=False,strip=True,open_on_click=True)
        self.more.setObjectName("compareMore")
        self.more.opened.connect(lambda look:self.add_compared(self.compared[0][0],look,show=True))
        column.addWidget(self.more)
        return host

    def _tray(self):
        tray=QFrame();tray.setProperty("component","summaryCard");tray.setObjectName("galleryTray");tray.setMinimumWidth(200)
        column=QVBoxLayout(tray)
        column.setContentsMargins(12,10,12,12)
        self.tray_title=plain_label();self.tray_title.setProperty("tone","heading")
        column.addWidget(self.tray_title)
        self.copy=SelectField();self.copy.setObjectName("galleryBook")
        self.copy.setSizeAdjustPolicy(SelectField.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.copy.setModel(self.work.copy.model())
        self.copy.activated.connect(self.work.copy.setCurrentIndex)
        column.addWidget(self.copy)
        self.purpose=SegmentChoice();self.purpose.setObjectName("galleryPurpose")
        for name in ("mod","theme"):
            self.purpose.addItem("",name)
        self.purpose.currentChanged.connect(lambda *_:self.show_tray())
        column.addWidget(self.purpose)
        self.tray_note=plain_label();self.tray_note.setProperty("tone","muted")
        column.addWidget(self.tray_note)
        self.coverage=QWidget();rows=QGridLayout(self.coverage);rows.setContentsMargins(0,0,0,0);rows.setSpacing(4)
        self.shelf_buttons={}
        for shelf in CATEGORIES:
            button=self._button("galleryShelf_"+shelf,lambda s=shelf:self.go(s,None))
            rows.addWidget(button,len(self.shelf_buttons)//2,len(self.shelf_buttons)%2)
            self.shelf_buttons[shelf]=button
        column.addWidget(self.coverage)
        self.picked=QListWidget();self.picked.setObjectName("galleryPicked")
        self.picked.setIconSize(QSize(44,44));self.picked.setMinimumHeight(120)
        self.picked.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.picked.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.picked.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.picked.itemSelectionChanged.connect(self.update_buttons)
        self.picked.itemDoubleClicked.connect(lambda *_:self.edit_picked())
        column.addWidget(self.picked,1)
        row=WrapRow()
        self.tray_edit=self._button("trayEdit",self.edit_picked)
        self.tray_remove=self._button("trayRemove",self.remove_picked)
        self.tray_undo=self._button("trayUndo",self.work.undo)
        self.tray_open=self._button("trayOpen",lambda:self.work.buttons["open"].click())
        for button in (self.tray_edit,self.tray_remove,self.tray_undo,self.tray_open):
            row.addWidget(button)
        column.addLayout(row)
        self.tray_make=self._button("trayMake",lambda:self.work.buttons["export"].click(),"primary")
        column.addWidget(self.tray_make)
        return tray

    def resizeEvent(self,event):
        super().resizeEvent(event)
        narrow=self.width()<NARROW
        self.body.setDirection(QBoxLayout.Direction.TopToBottom if narrow else QBoxLayout.Direction.LeftToRight)
        self.contents.setMaximumSize(16777215 if narrow else 240,170 if narrow else 16777215)
        self.tray.setMaximumWidth(16777215 if narrow else 270)

    # -- words ----------------------------------------------------------
    def say(self,key,**values):
        text=self.shell.ui("alpha.resource.gallery."+key)
        return text.format(**values) if values else text

    def translate(self):
        for i,name in enumerate(VIEWS):
            self.views.setItemText(i,self.say("view."+name))
        for i,name in enumerate(("mod","theme")):
            self.purpose.setItemText(i,self.say("purpose."+name))
        self.query.setPlaceholderText(self.say("search"));self.query.setAccessibleName(self.say("search"))
        self.source.setAccessibleName(self.shell.ui("alpha.resource.source"))
        self.contents.setAccessibleName(self.say("contents"));self.board.setAccessibleName(self.say("view.board"))
        self.tray_title.setText(self.say("making"));self.copy.setAccessibleName(self.say("making"))
        self.slot_label.setText(self.say("slot"));self.place_label.setText(self.say("slot"))
        self.slot.setAccessibleName(self.say("slot"));self.place.setAccessibleName(self.say("slot"))
        self.compare_empty.setText(self.say("compare_empty"));self.board.empty=self.say("nothing")
        for button,key in ((self.board_open,"view.page"),(self.page_edit,"edit"),
                (self.page_compare,"compare_add"),(self.page_file,"file"),(self.compare_add,"compare_more"),(self.compare_clear,"compare_clear"),
                (self.tray_edit,"edit"),(self.tray_remove,"remove"),(self.tray_undo,"undo"),(self.tray_open,"open_book"),
                (self.back,"back"),(self.forward,"forward")):
            button.setText(self.say(key));button.setAccessibleName(button.text())
        self.back.setText("◀");self.forward.setText("▶")
        for button,key in ((self.back,"back"),(self.forward,"forward")):
            button.setAccessibleName(self.say(key));button.setToolTip(self.say(key))
        self.others.setAccessibleName(self.say("others"));self.more.setAccessibleName(self.say("others"))
        self.fill_sources()
        if self.page is not None:
            self.fill_contents()
            self.show_view()
        self.show_tray()

    def owner_name(self,category,owner):
        for row in (self.page.owners if self.page is not None else ()):
            if (row.category,row.owner)==(category,owner) and row.name:
                return row.name
        return owner.rpartition("/")[2].replace("_"," ") if owner else self.say("loose")

    def shelf_name(self,shelf):
        return self.say("shared") if shelf==SHARED else self.shell.ui("menu."+shelf)

    def plain_name(self,section,name):
        """What a file name says, in the program's language where the names are the game's fixed ones."""
        low=name.casefold()
        if section=="POSE":
            if low in POSES:
                return self.say("pose."+low)
            if low.startswith("attack_"):
                return self.say("pose.attack")+" · "+name[7:].replace("_"," ")
        if section=="PORTRAIT" and low in ("portrait_roster","portrait"):
            return self.say("section.portrait")
        if low.startswith("ability.") and low[8:] in NUMBERS:
            return self.say("ability",number=NUMBERS[low[8:]])
        found=re.fullmatch(r"eqp_(weapon|armour)_(\d+)",low)
        if found:
            return self.say(found.group(1),number=int(found.group(2))+1)
        return re.sub(r"[._+]+"," ",name).strip() or name

    def plate_name(self,plate):
        name=self.plain_name(plate.section,plate.name)
        return f"{name} · {plate.skin}" if plate.skin else name

    def skin_name(self,letter):
        return self.say("skin",letter=letter) if letter else ""

    def source_text(self,look):
        """The mod's own name, or what the source is."""
        kind,_,folder=self.named(look.source_label).partition(" · ")
        return kind if look.base else folder or kind

    def look_name(self,plate,look):
        return self.skin_name(look.skin) or self.plain_name(plate.section,plate.name)

    # -- reading --------------------------------------------------------
    def fill_sources(self):
        panel=self.shell.read_panel
        keep=self.source.currentData()
        self.source.blockSignals(True)
        self.source.clear()
        self.source.addItem(self.say("all_sources"),None)
        for row in (panel.rows if panel is not None else ()):
            self.source.addItem(self.named(f"{row.ref.source_type.value} · {str(row.ref.source_id)[:8]}"),str(row.ref.source_id))
        self.source.setCurrentIndex(max(0,self.source.findData(keep)) if keep else 0)
        self.source.view().setMinimumWidth(min(700,self.source.view().sizeHintForColumn(0)+40))
        self.source.blockSignals(False)

    def present(self,changed):
        """Shown. ``changed``: the registered sources are not the ones the page was made from."""
        self.fill_sources()
        if changed:
            self.pictures.reset()
        if changed or self.page is None:
            self.request()
        else:
            self.pictures.wake()

    def request(self):
        from uuid import UUID
        source=self.source.currentData()
        filters={"category":self.category}
        if self.owner is not None:
            filters["owner"]=self.owner
        self.status.setText(self.shell.ui("alpha.resource.loading"))
        self.ask(ReadCommand(ReadOperation.MODULE_READ,query=Query(GALLERY_SCOPE,self.shell.language,
            source_filter=(UUID(source),) if source else None,text=self.searched or None,filters=filters),source_types=tuple(SOURCE_TYPES)))

    def search(self):
        self.searched=self.query.text().strip()
        if self.searched:                   # a search looks everywhere; the contents narrow it afterwards
            self.category,self.owner=self.category if self.owner is None else "",None
        self.views.setCurrentIndex(0)
        self.request()

    def go(self,category,owner):
        """Open a menu or one of its owners."""
        self.category,self.owner=category,owner
        self.plate=self.look=None
        if self.views.currentIndex():
            self.views.blockSignals(True);self.views.setCurrentIndex(0);self.views.blockSignals(False)
        self.request()

    def show_page(self,page):
        self.page=page
        self.pictures.failures=0
        self.known.update((look.digest,look.files) for plate in page.plates for look in plate.looks if look.animated)
        if self.plate is not None and self.plate not in page.plates:
            self.plate=next((p for p in page.plates if (p.category,p.owner,p.key,p.skin)==
                (self.plate.category,self.plate.owner,self.plate.key,self.plate.skin)),None)
            self.look=self.plate.looks[0] if self.plate is not None else None
        self.fill_contents()
        self.show_view()

    # -- contents -------------------------------------------------------
    def fill_contents(self):
        page,tree=self.page,self.contents
        opened={tree.topLevelItem(i).data(0,Qt.ItemDataRole.UserRole)[0] for i in range(tree.topLevelItemCount()) if tree.topLevelItem(i).isExpanded()}
        bar=tree.verticalScrollBar().value()
        tree.blockSignals(True)
        tree.clear()
        everything=QTreeWidgetItem([self.say("all")]);everything.setData(0,Qt.ItemDataRole.UserRole,("",None))
        tree.addTopLevelItem(everything)
        current=everything
        owners=defaultdict(list)
        for row in page.owners:
            owners[row.category].append(row)
        for shelf,count in page.shelves:
            top=QTreeWidgetItem([f"{self.shelf_name(shelf)}  {count:,}"]);top.setData(0,Qt.ItemDataRole.UserRole,(shelf,None))
            tree.addTopLevelItem(top)
            if shelf==self.category:
                current=top
            for row in owners[shelf]:
                item=QTreeWidgetItem([self.owner_name(shelf,row.owner)]);item.setData(0,Qt.ItemDataRole.UserRole,(shelf,row.owner))
                item.setToolTip(0,f"{item.text(0)} · {row.count:,}"+(f" · {row.owner}" if row.owner else ""))
                top.addChild(item)
                if (shelf,row.owner)==(self.category,self.owner):
                    current=item
            top.setExpanded(shelf in opened or shelf==self.category)
        tree.setCurrentItem(current)
        tree.verticalScrollBar().setValue(bar)
        tree.scrollToItem(current)
        tree.blockSignals(False)

    def contents_chosen(self,item,_previous=None):
        if item is not None:
            category,owner=item.data(0,Qt.ItemDataRole.UserRole)
            if (category,owner)!=(self.category,self.owner):
                self.go(category,owner)

    def contents_clicked(self,item,_column=0):
        """The open one again: from a page or a comparison back to its board."""
        if tuple(item.data(0,Qt.ItemDataRole.UserRole))==(self.category,self.owner) and self.views.currentIndex():
            self.views.setCurrentIndex(0)

    # -- the three views ------------------------------------------------
    def show_view(self):
        name=self.views.currentData()
        self.stack.setCurrentIndex(VIEWS.index(name))
        if self.page is None:
            return
        {"board":self.show_board,"page":self.show_single,"compare":self.show_compare}[name]()
        self.update_buttons()
        self.pictures.wake()

    def place_text(self,plate=None):
        category,owner=(plate.category,plate.owner) if plate is not None else (self.category,self.owner)
        parts=[self.shelf_name(category)] if category else [self.say("all")]
        if owner is not None:
            parts.append(self.owner_name(category,owner))
        if plate is not None:
            parts.append(self.plate_name(plate))
        return " · ".join(parts)

    def listing(self):
        """True when plates are shown, False when it is the owners of a menu."""
        return bool(self.searched) or self.owner is not None

    def show_board(self):
        page=self.page
        self.heading.setText(self.place_text()+(f" · “{self.searched}”" if self.searched else ""))
        if self.listing():
            groups=defaultdict(list)
            for plate in page.plates:
                whose=(plate.category,plate.owner) if self.owner is None else None
                groups[whose,plate.section if whose is None else ""].append(self.plate_tile(plate))
            order=sorted(groups,key=lambda g:SECTIONS.index(g[1])) if self.owner is not None else list(groups)
            sections=[Section(self.say("section."+section.lower()) if whose is None else
                f"{self.shelf_name(whose[0])} · {self.owner_name(*whose)}",tuple(groups[whose,section]),
                self.say("still") if section in ("POSE","EFFECT") else "") for whose,section in order]
            text=self.say("count",count=page.total)
            if len(page.plates)<page.total:
                text+=" · "+self.say("cut",count=len(page.plates))
            if page.plates:
                text+=" · "+self.say("board_hint")
        else:
            by_shelf=defaultdict(list)
            for row in page.owners:
                if self.category in ("",row.category):
                    by_shelf[row.category].append(Tile((row.category,row.owner),self.owner_name(row.category,row.owner),
                        self.say("pictures",count=row.count),(row.cover.files,SMALL),tip=row.owner))
            sections=[Section(self.shelf_name(s),tuple(by_shelf[s])) for s in SHELVES if by_shelf[s]]
            text=self.say("owners_hint") if sections else ""
        self.board.empty=self.say("nothing" if self.shell.read_panel is not None and self.shell.read_panel.rows else "no_sources")
        self.board_row.setVisible(self.listing())
        self.status.setText(text)
        self.board.open_on_click=not self.listing()
        self.board.set_sections(sections)

    def plate_tile(self,plate):
        look=self.shown_look(plate)
        others=len(plate.looks)
        return Tile(plate,self.plate_name(plate),self.say("looks",count=others) if others>1 else self.source_text(look),
            (look.files,SMALL),self.say("picked") if self.picked_look(plate,plate.skin or look.skin) is not None or self.in_book(plate) else "",
            tip=f"{self.plate_name(plate)}\n{look.path}")

    def shown_look(self,plate):
        """The picked look when the book holds one of this plate, else the first."""
        return next((look for skin in self.skins(plate) if not plate.skin or skin==plate.skin
            for look in (self.picked_look(plate,skin),) if look is not None),plate.looks[0])

    def open_plate(self,key):
        if isinstance(key,tuple):           # an owner
            self.go(*key)
            return
        self.plate,self.look=key,self.shown_look(key)
        self.views.setCurrentIndex(1)
        self.show_view()

    def show_single(self):
        plates=self.page.plates
        if self.plate is None and plates:
            chosen=[k for k in self.board.keys() if k in plates]
            self.plate=chosen[0] if chosen else plates[0]
            self.look=self.shown_look(self.plate)
        plate,look=self.plate,self.look
        for widget in (self.slot_label,self.slot,self.others_label,self.others):
            widget.setVisible(plate is not None)
        if plate is None:
            self.heading.setText(self.place_text());self.status.setText("")
            self.large.show_picture(None,self.say("page_empty"))
            return
        self.heading.setText(self.place_text(plate))
        at=plates.index(plate)+1 if plate in plates else 1
        parts=[f"{at} / {len(plates)}",self.skin_name(look.skin),self.source_text(look)]
        if look.dimensions:
            parts.append(self.say("file_size",width=look.dimensions[0],height=look.dimensions[1]))
        self.status.setText(" · ".join(p for p in parts if p))
        self.show_large()
        self.fill_slots(self.slot,plate,plate.skin or look.skin)
        many=len(self.skins(plate))>1
        self.slot.setVisible(many);self.slot_label.setVisible(many)
        self.others_label.setText(f"{self.say('others')}  {len(plate.looks)}")
        self.others.set_sections((Section("",tuple(self.look_tile(plate,each) for each in plate.looks)),),keep=False)
        self.others.select((look,))
        self.large.setAccessibleName(self.heading.text()+" · "+self.status.text())

    def look_tile(self,plate,look):
        picked=any(self.picked_look(plate,skin)==look for skin in self.skins(plate))
        return Tile(look,self.look_name(plate,look),self.source_text(look),(look.files,SMALL),self.say("picked") if picked else "",tip=look.path)

    def show_look(self,look):
        """Another look of the same plate; the place to use it in stays as chosen."""
        place=self.slot.currentData()
        self.look=look
        self.show_single()
        if self.slot.findData(place)>=0:
            self.slot.setCurrentIndex(self.slot.findData(place))
        self.update_buttons();self.pictures.wake()

    def show_large(self):
        self._fill_page(self.large,self.look)

    def _fill_page(self,page,look):
        key=(look.files,LARGE)
        pixmap=self.pictures.pixmaps.get(key) or self.pictures.pixmaps.get((look.files,SMALL))
        page.show_picture(pixmap,"" if pixmap is not None else self.say("no_picture") if key in self.pictures.pixmaps else self.shell.ui("alpha.resource.loading"))

    def turn(self,step):
        plates=self.page.plates if self.page is not None else ()
        if self.plate in plates:
            self.plate=plates[(plates.index(self.plate)+step)%len(plates)]
            self.look=self.shown_look(self.plate)
            self.show_view()

    @staticmethod
    def skins(plate):
        return sorted({look.skin for look in plate.looks})

    def fill_slots(self,box,plate,wanted):
        box.blockSignals(True)
        box.clear()
        for letter in self.skins(plate):
            box.addItem(self.skin_name(letter) or self.say("no_skin"),letter)
        box.setCurrentIndex(max(0,box.findData(wanted)))
        box.blockSignals(False)

    # -- comparing ------------------------------------------------------
    def compare_chosen(self):
        for plate in self.board.keys()[:MAX_COMPARED]:
            self.add_compared(plate,self.shown_look(plate))
        self.views.setCurrentIndex(2)
        self.show_view()

    def add_compared(self,plate,look,show=False):
        if (plate,look) not in self.compared:
            if len(self.compared)>=MAX_COMPARED:
                self.compared.pop()             # the last place is the one that changes
            self.compared.append((plate,look))
        if show:
            self.views.setCurrentIndex(2)
            self.show_view()

    def drop_compared(self,entry):
        self.compared=[e for e in self.compared if e!=entry]
        self.show_view()

    def clear_compared(self):
        self.compared=[]
        self.show_view()

    def show_compare(self):
        for card in self.cards:
            self.cards_row.removeWidget(card);card.hide();card.deleteLater()
        self.cards=[]
        some=bool(self.compared)
        self.compare_empty.setVisible(not some)
        self.compare_clear.setVisible(some)
        for widget in (self.more,self.more_label,self.place,self.place_label):
            widget.setVisible(some)
        self.status.setText(self.say("compare_hint") if some else "")
        if not some:
            self.heading.setText(self.say("view.compare"))
            return
        plate=self.compared[0][0]
        self.heading.setText(self.say("compare_title",place=self.place_text(plate)))
        keep=self.place.currentData() if getattr(self,"placed",None)==plate else plate.skin or self.compared[0][1].skin
        self.placed=plate
        self.fill_slots(self.place,plate,keep)
        many=len(self.skins(plate))>1
        self.place.setVisible(many);self.place_label.setVisible(many)
        first=self.compared[0][1].dimensions
        for entry in self.compared:
            card=CompareCard(self,entry)
            size=entry[1].dimensions
            if size:
                card.size_text.setText(self.say("file_size",width=size[0],height=size[1])+("" if size==first else " · "+self.say("other_size")))
            self.cards_row.addWidget(card,1)
            self.cards.append(card)
        self.fill_cards()
        shown={look for _,look in self.compared}
        rest=[look for look in plate.looks if look not in shown]
        self.more.set_sections((Section("",tuple(self.look_tile(plate,look) for look in rest)),),keep=False)
        self.more_label.setText(f"{self.say('compare_rest')}  {len(rest)}")
        self.more.setVisible(bool(rest));self.more_label.setVisible(bool(rest))

    def fill_cards(self):
        for card,(_,look) in zip(self.cards,self.compared):
            self._fill_page(card.page,look)

    # -- pictures -------------------------------------------------------
    def wanted(self):
        if not self.isVisible():
            return []
        view=self.views.currentData()
        first=self.board.missing() if view=="board" else [(self.look.files,LARGE)]*(self.look is not None)+self.others.missing() \
            if view=="page" else [(look.files,LARGE) for _,look in self.compared]+self.more.missing()
        return first+[(self.known[page[2]],SMALL) for page in self.book_files().values() if page[2] in self.known]

    def repaint_pictures(self):
        if any((self.known.get(page[2]),SMALL) in self.pictures.pixmaps and page[2] not in self.drawn for page in self.book_files().values()):
            self.show_tray()
        for board in (self.board,self.others,self.more):
            board.viewport().update()
        if self.views.currentData()=="page" and self.look is not None:
            self.show_large()
        elif self.views.currentData()=="compare":
            self.fill_cards()

    # -- using a picture ------------------------------------------------
    def book_files(self):
        """{path in small letters: (path, group, digest, QImage or None)} of the open book."""
        return self.work.pages

    def target(self,plate,skin):
        """The look that says where the picture of this skin is: the base game's if it has one."""
        return next((look for look in plate.looks if look.skin==skin),plate.looks[0])

    def picked_look(self,plate,skin):
        """The look of this plate the book holds for a skin, or None (also when the picture was edited)."""
        held=[self.book_files().get(to_skin(look.path,plate.owner,skin).casefold()) for look in plate.looks]
        digests={h[2] for h in held if h is not None}
        found=[look for look in plate.looks if look.digest in digests]
        return next((look for look in found if look.skin==skin),found[0] if found else None)

    def in_book(self,plate):
        return any(self.book_files().get(to_skin(look.path,plate.owner,skin).casefold()) is not None
            for skin in ((plate.skin,) if plate.skin else self.skins(plate)) for look in plate.looks)

    def goal(self,plate,look):
        """(plate, skin) of the place in the game a picture is used for."""
        if self.views.currentData()=="compare" and self.compared:
            return self.compared[0][0],self.place.currentData() or ""
        if self.views.currentData()=="page":
            return plate,self.slot.currentData() or ""
        return plate,plate.skin or look.skin

    def fits(self,plate,look):
        """An animation's sheet only fits the same animation; a still picture can take any still place."""
        goal,_=self.goal(plate,look)
        return goal.key==plate.key and goal.owner==plate.owner or not look.animated and not goal.looks[0].animated

    def places(self,plate,look):
        """[((source id, path), path in the mod)] for one picture."""
        goal,skin=self.goal(plate,look)
        if goal.key==plate.key and goal.owner==plate.owner:
            return [(pair,to_skin(pair[1],plate.owner,skin)) for pair in look.copies]
        return [(look.copies[0],self.target(goal,skin).path)]

    def use(self,plate,look,then_edit=False):
        if plate is None or look is None or not self.fits(plate,look):
            return False
        places=self.places(plate,look)
        goal,skin=self.goal(plate,look)
        own=self.target(goal,skin)
        sheet=next(target for (_,path),target in places if path.casefold().endswith(".png"))
        sizes={sheet:own.dimensions} if own.dimensions and not look.animated else None
        if then_edit:
            self.after_store=(sheet,look.animated)
        return self.store([places],sizes,self.place_text(goal))

    def use_chosen(self):
        chosen=self.board.keys()
        groups=[self.places(plate,self.shown_look(plate)) for plate in chosen]
        return self.store(groups,None,self.plate_name(chosen[0]) if len(chosen)==1 else self.say("count",count=len(chosen))) if groups else False

    def store(self,groups,sizes,name):
        """Read the files as registered, check them against the book and keep them there."""
        if self.work.edits.busy:
            self.say_status(self.shell.ui("alpha.resource.waiting"))
            return False
        places=dict(pair for group in groups for pair in group)
        target=self.work.target()
        if target is None:
            self.after_store=None
            self.say_status(self.work.edits.say("cancelled"))
            return False
        copy_id,token,title=target
        targets=list(dict.fromkeys(places.items()))
        shared=any(path.casefold().endswith(".skel") for (_,path),_ in targets)
        def take(found):
            contents=defaultdict(list)
            for path,content in found.files:
                contents[path.casefold()].append(content)
            items=[(goal,contents[path.casefold()].pop(0)) for (_,path),goal in targets if contents[path.casefold()]]
            def approve(change):
                ask=[w for w in change.warnings if w[0]!="REPLACED"]      # picking again is meant to replace; undo takes it back
                if ask and not ask_change(self,self.work.edits.book_view.say,self.work.edits.say("confirm.scope"),change):
                    self.after_store=None
                    self.say_status(self.work.edits.say("cancelled"))
                    return
                self.work.store(self.books.apply,change,self.say("done",name=name))
            started=self.work.edits.run(lambda:self.books.check_use(copy_id,token,items,title,found.failed,sizes,shared),approve,self.refused)
            if not started:
                self.refused(self.shell.ui("alpha.resource.waiting"))
        self.read_files(tuple(source for source,_ in targets),take,self.refused)
        return True

    def refused(self,text):
        self.after_store=None
        self.say_status(text)

    def say_status(self,text):
        self.status.setText(text)

    # -- editing --------------------------------------------------------
    def edit_look(self,plate,look):
        """The book's copy is edited: put it there first when it is not the one it holds."""
        if plate is None or look is None or not self.fits(plate,look):
            return False
        sheet=next(target for (_,path),target in self.places(plate,look) if path.casefold().endswith(".png"))
        held=self.book_files().get(sheet.casefold())
        if held is not None and held[2]==look.digest:
            return self.edit_file(sheet,look.animated)
        return self.use(plate,look,then_edit=True)

    def edit_file(self,path,sheet=False):
        """``sheet``: parts of an animation; only its colours can change, places on it are fixed."""
        view,edits=self.work.view,self.work.edits
        if view is None:
            return False
        def show(content):
            if content.image is None or content.image.status!="PNG_READY":
                self.say_status(self.shell.ui("alpha.resource.preview_limit"))
                return
            others={} if sheet else edits.other_pictures(view.copy_id,view.files,content.row.path)
            change=ImageEditDialog(self,self.shell,content.image,
                lambda edit:edits.service.edit_image(view.copy_id,view.token,content.row.path,edit),colours_only=sheet,**others).choose()
            if change is None:
                self.say_status(edits.say("cancelled"))
            else:
                self.work.store(edits.service.apply,change,self.say("edited"))
        return edits.run(lambda:edits.service.file(view.copy_id,path),show,self.say_status)

    # -- what is being made ---------------------------------------------
    def book_changed(self):
        if self.page is not None and not self.isHidden():
            self.show_view()
        self.show_tray()
        if self.after_store is not None:
            wanted,self.after_store=self.after_store,None
            if wanted[0].casefold() in self.book_files():
                QTimer.singleShot(0,lambda:self.edit_file(*wanted))

    def entries(self):
        """{(menu, owner, picture key, skin): [paths]}: the files of one picture together."""
        groups=defaultdict(list)
        for path,_,_,_ in self.book_files().values():
            category,owner=owner_of(path)
            key=picture_key(path,owner)
            stem=key.rpartition(".")[0] if key.endswith((".png",".skel",".atlas")) else key
            if "/anim/" in key or key.endswith((".skel",".atlas")):
                stem=stem.replace("/*/","/")            # the sheet lies in the skin folder, the skeleton beside it
            groups[category,owner,stem].append(path)
        out={}
        for whose,paths in groups.items():
            pictures=[p for p in paths if p.casefold().endswith(".png")]
            for picture in pictures or paths[:1]:
                rest=[p for p in paths if p not in pictures] if picture==(pictures or paths)[-1] else []
                out[(*whose,picture)]=[picture,*(p for p in rest if p!=picture)]
        return out

    def show_tray(self):
        self.copy.setCurrentIndex(self.work.copy.currentIndex())
        self.copy.setToolTip(self.copy.currentText())
        keep=[i.data(Qt.ItemDataRole.UserRole)[0] for i in self.picked.selectedItems()]
        entries=self.entries()
        theme=self.purpose.currentData()=="theme"
        self.coverage.setVisible(theme)
        counts=defaultdict(int)
        self.drawn={page[2] for page in self.book_files().values() if (self.known.get(page[2]),SMALL) in self.pictures.pixmaps}
        self.picked.blockSignals(True)
        self.picked.clear()
        for (category,owner,_,shown),paths in entries.items():
            counts[category]+=1
            page=self.book_files()[shown.casefold()]
            section=next((section_of(p) for p in paths if p.casefold().endswith((".skel",".atlas"))),
                "POSE" if "/anim/" in shown.casefold() else section_of(shown))
            name=self.plain_name(section,short_name(shown,owner)) if page[1]=="IMAGE" else shown.rpartition("/")[2]
            title=f"{self.shelf_name(category)} · {self.owner_name(category,owner)}" if owner else self.shelf_name(category)
            letter=skin_of(shown,owner)
            item=QListWidgetItem(name+(f" · {letter}" if letter else "")+"\n"+title)
            item.setToolTip("\n".join(paths))
            item.setData(Qt.ItemDataRole.UserRole,tuple(paths))
            pixmap=self.pictures.pixmaps.get((self.known.get(page[2]),SMALL)) or (QPixmap.fromImage(page[3]) if page[3] is not None else None)
            if pixmap is not None:
                icon=QIcon(pixmap);icon.addPixmap(pixmap,QIcon.Mode.Selected)
                item.setIcon(icon)
            self.picked.addItem(item)
            item.setSelected(shown in keep)
        self.picked.blockSignals(False)
        if theme:
            for shelf,button in self.shelf_buttons.items():
                button.setText(f"{self.shelf_name(shelf)}  {counts[shelf]}")
                button.setAccessibleName(button.text())
            missing=sum(not counts[s] for s in CATEGORIES)
            self.tray_note.setText(self.say("theme_note",done=len(CATEGORIES)-missing,all=len(CATEGORIES)))
        else:
            self.tray_note.setText(self.say("tray_count",count=len(entries)) if entries else self.say("tray_empty"))
        self.tray_make.setText(self.say("make_theme" if theme else "make_mod"));self.tray_make.setAccessibleName(self.tray_make.text())
        self.update_buttons()

    def edit_picked(self):
        items=self.picked.selectedItems()
        if len(items)!=1 or not self.tray_edit.isEnabled():
            return False
        path=items[0].data(Qt.ItemDataRole.UserRole)[0]
        return self.edit_file(path,"/anim/" in path.casefold() or len(items[0].data(Qt.ItemDataRole.UserRole))>1)

    def remove_picked(self):
        view=self.work.view
        paths=[p for i in self.picked.selectedItems() for p in i.data(Qt.ItemDataRole.UserRole)]
        if view is None or not paths:
            return False
        return self.work.edits.run(lambda:self.books.check_remove(view.copy_id,view.token,paths),
            lambda change:self.work.store(self.books.apply,change,self.say("removed",count=change.count)),self.say_status)

    def show_file(self):
        """The file in the list of all files: where it is, what names it, the same file elsewhere."""
        source,path=self.look.files[2 if self.look.animated else 0]
        address=resource_address(path,source)
        if address is not None:
            self.shell.open_address(address)

    def update_buttons(self):
        idle=not self.work.edits.busy
        self.copy.setEnabled(idle)
        chosen=self.board.keys() if self.listing() else []
        self.board_use.setText(self.say("use_many",count=len(chosen)) if len(chosen)>1 else self.say("use"))
        self.board_use.setAccessibleName(self.board_use.text())
        self.board_use.setEnabled(idle and bool(chosen))
        self.board_open.setEnabled(len(chosen)==1)
        self.board_compare.setEnabled(bool(chosen))
        self.board_compare.setText(self.say("compare_add" if not self.compared else "compare_with",count=len(self.compared)));self.board_compare.setAccessibleName(self.board_compare.text())
        plate,look=self.plate,self.look
        for button in (self.page_use,self.page_edit,self.page_compare,self.page_file,self.back,self.forward):
            button.setEnabled(plate is not None and (idle or button not in (self.page_use,self.page_edit)))
        if plate is not None:
            self.mark_use(self.page_use,plate,look,plate,self.slot.currentData() or "",idle)
        if self.compared:
            goal,skin=self.compared[0][0],self.place.currentData() or ""
            for card,(plate,look) in zip(self.cards,self.compared):
                self.mark_use(card.use,plate,look,goal,skin,idle)
                card.edit.setEnabled(idle and self.fits(plate,look))
        items=self.picked.selectedItems()
        one=items[0].data(Qt.ItemDataRole.UserRole)[0] if len(items)==1 else ""
        self.tray_edit.setEnabled(idle and one.casefold().endswith(".png"))
        self.tray_remove.setEnabled(idle and bool(items))
        self.tray_undo.setEnabled(idle and self.work.view is not None and self.work.view.can_undo)
        self.tray_open.setEnabled(self.work.copy_id is not None)
        self.tray_make.setEnabled(idle and self.work.copy_id is not None and bool(self.book_files()))

    def mark_use(self,button,plate,look,goal,skin,idle):
        same=goal.key==plate.key and goal.owner==plate.owner
        path=to_skin(look.path,plate.owner,skin) if same else self.target(goal,skin).path
        held=self.book_files().get(path.casefold())
        picked=held is not None and held[2]==look.digest
        fits=same or not look.animated and not goal.looks[0].animated
        button.setText("✓ "+self.say("picked") if picked else self.say("use"))
        button.setAccessibleName(button.text())
        button.setToolTip("" if fits else self.say("does_not_fit"))
        button.setEnabled(idle and fits and not picked)
