"""Under the top search box: the suggestion list and the detailed search options."""
from dataclasses import dataclass
from PySide6.QtCore import QEvent,QObject,QPoint,QRect,QSize,Qt,QTimer
from PySide6.QtGui import QColor,QFont,QFontMetrics
from PySide6.QtWidgets import QFrame,QListWidget,QListWidgetItem,QStyle,QStyledItemDelegate,QVBoxLayout
from dd_viewer.frontend.components.icons import icon
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.navigation import RouteSupport

MAX_RECENT,MAX_RECENT_TYPED,MAX_MENUS,MAX_HITS=8,3,4,7
ROW_HEIGHT,HEADING_HEIGHT,EDGE=34,30,6
ENTRY=Qt.ItemDataRole.UserRole
HIT_ICONS={"hero_class":"shield","combat_skill":"bolt","monster":"skull","curio":"box","trinket":"box",
    "dungeon":"map","dungeon_mash":"map","dungeon_props":"map","town_building":"home"}


@dataclass(frozen=True,slots=True)
class Entry:
    kind: str              # search, recent, menu, hit, action, heading or note
    text: str
    detail: str=""
    icon: str=""
    value: object=None     # what the row opens

    @property
    def active(self):
        return self.kind not in ("heading","note")


def emphasis(text,typed):
    """(part, bold) pairs: as on search pages, what the user did not type yet is bold."""
    low,needle=text.lower(),typed.strip().lower()
    if not needle or len(low)!=len(text) or needle not in low:
        return ((text,False),)
    parts,at=[],0
    while (found:=low.find(needle,at))>=0:
        parts+=[(text[at:found],True),(text[found:found+len(needle)],False)]
        at=found+len(needle)
    return tuple(part for part in (*parts,(text[at:],True)) if part[0])


class RowPainter(QStyledItemDelegate):
    def __init__(self,owner):
        super().__init__(owner.list)
        self.owner=owner

    def sizeHint(self,option,index):
        entry=index.data(ENTRY)
        return QSize(0,HEADING_HEIGHT if entry is not None and entry.kind=="heading" else ROW_HEIGHT)

    @staticmethod
    def remove_area(row):
        return QRect(row.right()-37,row.top(),38,row.height())

    def paint(self,painter,option,index):
        entry,colors,area=index.data(ENTRY),self.owner.shell.colors,option.rect
        painter.save()
        hovered=bool(option.state&QStyle.StateFlag.State_MouseOver)
        if entry.active and (hovered or option.state&QStyle.StateFlag.State_Selected):
            painter.fillRect(area,QColor(colors["surface_hover"]))
        size,left=16,area.left()+7               # in line with the icon and text of the box
        if entry.icon:
            icon(entry.icon,colors["text_muted"]).paint(painter,left,area.center().y()-size//2+1,size,size)
        left=left+size+18 if entry.kind!="heading" else left+1
        right=area.right()-14
        if entry.kind=="recent":
            box=self.remove_area(area)
            icon("close",colors["text_muted"]).paint(painter,box.center().x()-6,box.center().y()-5,12,12)
            right=box.left()
        plain=QFont(option.font)
        bold=QFont(plain)
        bold.setWeight(QFont.Weight.Bold)
        flags=Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft|Qt.TextFlag.TextSingleLine
        parts=emphasis(entry.text,self.owner.typed()) if entry.active and entry.kind not in ("search","action") else ((entry.text,False),)
        needed=sum(QFontMetrics(bold if strong else plain).horizontalAdvance(part) for part,strong in parts)
        if entry.detail:
            metrics=QFontMetrics(plain)
            room=max(0,right-left-min(needed,(right-left)*2//3)-24)
            detail=metrics.elidedText(entry.detail,Qt.TextElideMode.ElideRight,room)
            width=metrics.horizontalAdvance(detail)
            painter.setFont(plain)
            painter.setPen(QColor(colors["text_muted"]))
            painter.drawText(QRect(right-width,area.top(),width+1,area.height()),flags,detail)
            right-=width+(24 if width else 0)
        painter.setPen(QColor(colors["text_primary" if entry.active else "text_muted"]))
        for part,strong in parts:
            font=(bold if strong or entry.kind=="heading" else plain)
            metrics=QFontMetrics(font)
            shown=metrics.elidedText(part,Qt.TextElideMode.ElideRight,max(0,right-left))
            painter.setFont(font)
            painter.drawText(QRect(left,area.top(),max(0,right-left)+1,area.height()),flags,shown)
            left+=metrics.horizontalAdvance(shown)
            if shown!=part:
                break
        painter.restore()


class SearchDropdown(QObject):
    """One panel with the search box, as on web search pages.

    Empty box: recent searches. While typing: this search, matching recent searches, menus and
    the things found so far. The list is a plain child of the window, so the search box keeps
    the keyboard (and Korean input) while it is open."""
    def __init__(self,shell):
        super().__init__(shell)
        self.shell,self.field,self.panel=shell,shell.search,shell.read_panel
        self.hits,self.hits_revision=(),None      # the last answer; stays until the next one arrives
        self.waiting=None
        self.list=QListWidget(shell.centralWidget())
        self.list.setObjectName("searchSuggestions")
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setFocusProxy(self.field)       # else a click here gives the page behind it the keyboard
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.list.setMouseTracking(True)
        self.list.setItemDelegate(RowPainter(self))
        self.list.viewport().installEventFilter(self)
        self.list.hide()
        self.field.installEventFilter(self)
        if self.panel is not None:
            self.field.textEdited.connect(self.show)
            self.field.compositionChanged.connect(lambda _:self.show() if self.field.hasFocus() and self.field.preedit else None)
            self.panel.suggestionsChanged.connect(self.refresh)
            self.panel.searchEntered.connect(self.hide)

    def typed(self):
        return self.field.typed_text().strip()

    # -- what is listed -------------------------------------------------
    def recent(self):
        service,settings=self.shell.settings_service,self.shell.applied_settings
        if service is None or not settings.history_enabled:
            return ()
        return tuple(service.history().data)

    def entries(self):
        ui,typed=self.shell.ui,self.typed()
        def recent_row(text):
            return Entry("recent",text,icon="history",value=text)
        if not typed:
            recent=self.recent()[:MAX_RECENT]
            if not recent:
                return [Entry("note",ui("alpha.topbar.no_recent"),icon="search")]
            return [Entry("heading",ui("label.recent_searches")),*map(recent_row,recent)]
        needle=typed.casefold()
        rows=[Entry("search",ui("alpha.topbar.search_for").format(text=typed),"Enter","search",typed)]
        rows+=[recent_row(t) for t in self.recent() if needle in t.casefold() and t.casefold()!=needle][:MAX_RECENT_TYPED]
        menus=[Entry("menu",label,icon="menu",value=key) for key,label in self.panel.menu_hits(typed)
            if self.shell.state.service.route(key).support is RouteSupport.READY][:MAX_MENUS]
        if menus:
            rows+=[Entry("heading",ui("alpha.topbar.menus")),*menus]
        done=self.panel.current_page is not None
        if done:
            self.hits,self.hits_revision=tuple(self.panel.hit_items),self.panel.current_page.index_revision
        found=[]
        for hit in self.hits:
            name,detail=self.panel.hit_parts(hit)
            if done or needle in name.casefold():
                found.append(Entry("hit",name,detail,HIT_ICONS.get(hit.record_ref.entity_type,"book"),hit))
        if found:
            rows+=[Entry("heading",ui("alpha.topbar.hits")),*found[:MAX_HITS]]
        note,action=self.panel.source_message()
        if action:
            rows.append(Entry("action",action,note,"folder"))
        elif note:
            rows.append(Entry("note",note,icon="folder"))
        elif not found and not menus:
            if done:
                rows.append(Entry("note",ui("alpha.topbar.found_none")))
            elif self.panel.searching():
                rows.append(Entry("note",ui("alpha.topbar.op.search")+"…"))
        return rows

    # -- opening and closing --------------------------------------------
    def show(self,*_):
        if self.panel is None or not self.field.isEnabled() or not self.field.hasFocus():
            return
        self.list.setVisible(True)
        self.refresh()
        self.list.raise_()
        self.join(True)

    def hide(self,*_):
        self.list.hide()
        self.join(False)

    def join(self,joined):
        """The box and the list look like one panel while the list is open."""
        if bool(self.field.property("joined"))!=joined:
            self.field.setProperty("joined",joined)
            self.field.style().unpolish(self.field)
            self.field.style().polish(self.field)
            self.paint_icon()

    def paint_icon(self):
        colors,joined=self.shell.colors,bool(self.field.property("joined"))
        self.shell.search_icon.setIcon(icon("search",colors["text_muted" if joined else "on_brand"],colors["on_brand_muted"]))

    def refresh(self,*_):
        if self.waiting is not None and not self.shell.bridge.busy:
            QTimer.singleShot(0,self.open_waiting)
        if not self.list.isVisible():
            return
        current=self.current()
        kept=(current.kind,current.text) if current is not None else None
        self.list.clear()
        self.list.setAccessibleName(self.shell.ui("label.recent_searches" if not self.typed() else "hint.search_results"))
        for entry in self.entries():
            item=QListWidgetItem(entry.text)
            item.setData(ENTRY,entry)
            item.setToolTip(entry.detail if entry.kind=="action" else "")
            item.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsSelectable if entry.active else Qt.ItemFlag.NoItemFlags)
            self.list.addItem(item)
            if (entry.kind,entry.text)==kept:
                self.list.setCurrentItem(item)
        self.place()

    def place(self):
        parent=self.list.parentWidget()
        corner=self.field.mapTo(parent,QPoint(0,self.field.height()-1))
        height=sum(self.list.sizeHintForRow(i) for i in range(self.list.count()))+2*self.list.frameWidth()+EDGE
        self.list.setGeometry(corner.x(),corner.y(),self.field.width(),min(height,max(ROW_HEIGHT,parent.height()-corner.y()-EDGE)))

    # -- choosing -------------------------------------------------------
    def current(self):
        item=self.list.currentItem()
        return item.data(ENTRY) if item is not None else None

    def step(self,by):
        rows=[i for i in range(self.list.count()) if self.list.item(i).data(ENTRY).active]
        if rows:
            now=self.list.currentRow()
            at=rows.index(now)+by if now in rows else 0 if by>0 else len(rows)-1
            self.list.setCurrentRow(rows[at%len(rows)])

    def choose(self,entry):
        if entry.kind=="action":
            self.panel.run_source_action()       # the list stays open and shows the progress
            self.refresh()
            return
        self.hide()
        if entry.kind in ("search","recent"):
            self.shell.use_history(entry.value)
        elif entry.kind=="menu":
            self.panel.remember(self.typed())
            self.shell.open_route(entry.value)
        elif entry.kind=="hit":
            self.panel.remember(self.typed())
            self.waiting=(entry.value,self.hits_revision)
            if not self.shell.bridge.busy:
                self.open_waiting()

    def open_waiting(self):
        """Open the chosen result; a search for newer text may have been running when it was chosen."""
        if self.waiting is not None and not self.shell.bridge.busy:
            chosen,self.waiting=self.waiting,None
            self.panel.open_hit_now(*chosen)

    def forget(self,entry):
        result=self.shell.settings_service.remove_history(entry.value)
        if result.status is ResultStatus.OK and self.shell.preference_panel is not None:
            self.shell.preference_panel.render_history()
        self.refresh()

    def clicked(self,position):
        item=self.list.itemAt(position)
        entry=item.data(ENTRY) if item is not None else None
        if entry is None or not entry.active:
            return
        if entry.kind=="recent" and RowPainter.remove_area(self.list.visualItemRect(item)).contains(position):
            self.forget(entry)
        else:
            self.choose(entry)

    def eventFilter(self,watched,event):
        kind=event.type()
        if watched is not self.field:
            if kind==QEvent.Type.MouseButtonRelease and event.button()==Qt.MouseButton.LeftButton:
                self.clicked(event.position().toPoint())
                return True
            return False
        if kind==QEvent.Type.MouseButtonRelease:
            self.show()
        elif kind==QEvent.Type.FocusOut:
            self.hide()
        elif kind==QEvent.Type.Resize and self.list.isVisible():
            self.place()
        elif kind==QEvent.Type.KeyPress and not self.field.composing:
            key=event.key()
            if key in (Qt.Key.Key_Down,Qt.Key.Key_Up):
                if not self.list.isVisible():
                    self.show()
                else:
                    self.step(1 if key==Qt.Key.Key_Down else -1)
                return True
            if self.list.isVisible():
                if key in (Qt.Key.Key_Return,Qt.Key.Key_Enter) and self.current() is not None:
                    self.choose(self.current())
                    return True
                if key==Qt.Key.Key_Escape:
                    self.hide()
                    return True
        return False


class OptionsPopup(QFrame):
    """Keeps the search options for the whole run. (A menu deletes the widget it shows.)"""
    def __init__(self,shell,content):
        super().__init__(shell,Qt.WindowType.Popup)
        self.setObjectName("searchOptions")
        layout=QVBoxLayout(self)
        layout.setContentsMargins(4,4,4,4)
        layout.addWidget(content)
        content.show()

    def open_under(self,anchor):
        self.adjustSize()
        corner=anchor.mapToGlobal(anchor.rect().bottomRight())
        self.move(corner.x()-self.width(),corner.y()+2)
        self.show()
