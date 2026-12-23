"""DIR-02 (+) shortcut window: buttons that open internal addresses.

Each button carries one Address; pressing it calls AppShell.open_address, the same entry point
external callers will use. Only routes the NavigationService reports as supported are shown.
The pin beside a button keeps that shortcut in the bar on the main window (pinned_bar.py).
The list and the pins are saved in the app data folder when the shell is given a storage.
"""
from dataclasses import replace
from PySide6.QtCore import Qt,QPointF
from PySide6.QtGui import QColor,QIcon,QPainter,QPen,QPixmap,QPolygonF
from PySide6.QtWidgets import QDialog,QVBoxLayout,QGridLayout,QHBoxLayout,QWidget,QMenu,QSizePolicy
from dd_viewer.frontend.components.primitives import ActionButton,IntentToolButton,TextField,label as plain_label,present_toggle
from dd_viewer.frontend.components.window_frame import dress
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.shortcuts import DEFAULT_SHORTCUTS,ShortcutSet,MAX_SHORTCUTS,MAX_PINNED

COLUMNS=3


def shortcut_label(shell,address):
    route=shell.state.service.route(address.route_id)
    if route is None:
        return address.route_id
    group=shell.state.service.route(route.group_id) if route.group_id else None
    text=shell.route_label(route)
    return shell.route_label(group)+" > "+text if group else text


def _pin_icon(filled,color):
    pix=QPixmap(24,24)
    pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    color=QColor(color)
    p.setPen(QPen(color,1.8,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
    if filled:
        p.setBrush(color)
    p.drawPolygon(QPolygonF([QPointF(x,y) for x,y in ((8,3),(16,3),(15,5),(15,10),(18,14),(6,14),(9,10),(9,5))]))
    p.drawLine(QPointF(12,14),QPointF(12,21))
    p.end()
    return QIcon(pix)


class ShortcutBoard:
    """Ordered, de-duplicated addresses and pins. A change that cannot be saved is not applied."""

    def __init__(self,routes=DEFAULT_SHORTCUTS,*,storage=None):
        self.storage=storage
        self._value=storage.load() if storage is not None else ShortcutSet(tuple(dict.fromkeys(Address(r) for r in routes)))
        self.problem=None      # why the last change was refused: "full", "not_saved" or None
        self.on_change=None

    @property
    def items(self):
        return self._value.items

    @property
    def pinned(self):
        return self._value.pinned

    def contains(self,address):
        return address in self.items

    def is_pinned(self,address):
        return address in self.pinned

    def _set(self,**changes):
        self.problem=None
        updated=replace(self._value,**changes)
        if self.storage is not None:
            try:
                self.storage.save(updated)
            except (OSError,ValueError):
                self.problem="not_saved"
                return False
        self._value=updated
        if self.on_change is not None:
            self.on_change()
        return True

    def _refuse(self,problem=None):
        self.problem=problem
        return False

    def add(self,address):
        if not isinstance(address,Address):
            raise TypeError("address required")
        if address in self.items:
            return self._refuse()
        if len(self.items)>=MAX_SHORTCUTS:
            return self._refuse("full")
        return self._set(items=(*self.items,address))

    def remove(self,address):
        if address not in self.items:
            return self._refuse()
        return self._set(items=tuple(a for a in self.items if a!=address),pinned=tuple(a for a in self.pinned if a!=address))

    def move(self,address,target):
        """Put a shortcut where another one stands; the ones between shift by one."""
        if address==target or address not in self.items or target not in self.items:
            return self._refuse()
        items=list(self.items)
        index=items.index(target)
        items.remove(address)
        items.insert(index,address)
        return self._set(items=tuple(items))

    def pin(self,address):
        """Pin a shortcut; an address that is not in the list yet is added too."""
        if not isinstance(address,Address):
            raise TypeError("address required")
        if address in self.pinned:
            return self._refuse()
        items=self.items if address in self.items else (*self.items,address)
        if len(self.pinned)>=MAX_PINNED or len(items)>MAX_SHORTCUTS:
            return self._refuse("full")
        return self._set(items=items,pinned=(*self.pinned,address))

    def unpin(self,address):
        if address not in self.pinned:
            return self._refuse()
        return self._set(pinned=tuple(a for a in self.pinned if a!=address))

    def swap_pins(self,first,second):
        if first==second or first not in self.pinned or second not in self.pinned:
            return self._refuse()
        other={first:second,second:first}
        return self._set(pinned=tuple(other.get(a,a) for a in self.pinned))


class ShortcutDialog(QDialog):
    def __init__(self,shell,board):
        super().__init__(shell)
        self.shell,self.board=shell,board
        self.setObjectName("shortcutDialog")
        self.setModal(False)
        self.setMinimumWidth(620)
        layout=QVBoxLayout(self)
        self.filter=TextField()
        self.filter.setObjectName("shortcutFilter")
        self.filter.setMaxLength(64)
        self.filter.textChanged.connect(self.render)
        layout.addWidget(self.filter)
        self.grid_host=QWidget()
        self.grid=QGridLayout(self.grid_host)
        self.grid.setContentsMargins(0,0,0,0)
        for column in range(COLUMNS):
            self.grid.setColumnStretch(column,1)
        layout.addWidget(self.grid_host)
        self.empty=plain_label()
        layout.addWidget(self.empty)
        row=QHBoxLayout()
        self.add_current=ActionButton("")
        self.add_current.setObjectName("shortcutAddCurrent")
        self.add_current.clicked.connect(self.add_current_page)
        row.addWidget(self.add_current)
        self.pin_current=ActionButton("")
        self.pin_current.setObjectName("shortcutPinCurrent")
        self.pin_current.clicked.connect(lambda:self.toggle_pin(self.shell.current_address()))
        row.addWidget(self.pin_current)
        row.addStretch(1)
        layout.addLayout(row)
        self.status=plain_label()
        layout.addWidget(self.status)
        dress(self)
        self.buttons={}
        self.pins={}
        self.render()

    def label_for(self,address):
        return shortcut_label(self.shell,address)

    def visible_items(self):
        needle=self.filter.text().strip().casefold()
        service=self.shell.state.service
        return tuple(a for a in self.board.items if service.resolve_menu(a.route_id).supported
            and (not needle or needle in self.label_for(a).casefold()))

    def render(self,*_):
        colors=self.shell.colors
        self.pin_icons=(_pin_icon(False,colors["text_muted"]),_pin_icon(True,colors["accent"]))
        self.setWindowTitle(self.shell.ui("alpha.shortcut.title"))
        self.filter.setPlaceholderText(self.shell.ui("alpha.shortcut.search"))
        self.filter.setAccessibleName(self.shell.ui("alpha.shortcut.search"))
        while self.grid.count():
            item=self.grid.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self.buttons={}
        self.pins={}
        items=self.visible_items()
        for index,address in enumerate(items):
            text=self.label_for(address)
            button=IntentToolButton(text,lambda checked=False,a=address:self.activate(a))
            button.setObjectName("shortcut_"+address.route_id)
            button.setAccessibleName(text)
            button.setToolTip(text)
            button.setMinimumHeight(40)
            button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
            button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            button.customContextMenuRequested.connect(lambda pos,a=address,b=button:self.show_menu(a,b,pos))
            pinned=self.board.is_pinned(address)
            pin=IntentToolButton("",lambda checked=False,a=address:self.toggle_pin(a))
            pin.setObjectName("shortcutPin_"+address.route_id)
            pin.setIcon(self.pin_icons[pinned])
            pin.setMinimumHeight(40)
            present_toggle(pin,pinned,text+": "+self.shell.ui("alpha.shortcuts.unpin" if pinned else "alpha.shortcuts.pin"))
            cell=QWidget()
            pair=QHBoxLayout(cell)
            pair.setContentsMargins(0,0,0,0)
            pair.setSpacing(2)
            pair.addWidget(button,1)
            pair.addWidget(pin)
            self.grid.addWidget(cell,index//COLUMNS,index%COLUMNS)
            self.buttons[address]=button
            self.pins[address]=pin
        self.empty.setVisible(not items)
        self.empty.setText(self.shell.ui("alpha.shortcut.empty"))
        current=self.shell.current_address()
        self.add_current.setText(self.shell.ui("alpha.shortcut.add_current"))
        self.add_current.setAccessibleName(self.add_current.text())
        self.add_current.setEnabled(not self.board.contains(current))
        self.pin_current.setText(self.shell.ui("alpha.shortcuts.pin_current"))
        self.pin_current.setAccessibleName(self.pin_current.text())
        self.pin_current.setEnabled(not self.board.is_pinned(current))
        self.status.setText(self.shell.ui("alpha.shortcuts."+(self.board.problem or "hint")))

    def activate(self,address):
        result=self.shell.open_address(address.format())
        if result.supported:
            self.close()
        return result

    def add_current_page(self):
        self.board.add(self.shell.current_address())
        self.render()

    def toggle_pin(self,address):
        (self.board.unpin if self.board.is_pinned(address) else self.board.pin)(address)
        self.render()

    def remove(self,address):
        self.board.remove(address)
        self.render()

    def show_menu(self,address,button,pos):
        menu=QMenu(self)
        action=menu.addAction(self.shell.ui("alpha.shortcuts.unpin" if self.board.is_pinned(address) else "alpha.shortcuts.pin"))
        action.triggered.connect(lambda checked=False:self.toggle_pin(address))
        action=menu.addAction(self.shell.ui("alpha.shortcut.remove"))
        action.triggered.connect(lambda checked=False:self.remove(address))
        menu.exec(button.mapToGlobal(pos))
