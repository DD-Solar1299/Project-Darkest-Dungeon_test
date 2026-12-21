"""DIR-02 (+) shortcut window: buttons that open internal addresses.

The board is UI-only session state (no persistence yet). Each button carries one Address;
pressing it calls AppShell.open_address, the same entry point external callers will use.
Only routes the NavigationService reports as supported are shown as buttons.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QGridLayout,QHBoxLayout,QWidget,QMenu,QSizePolicy
from dd_viewer.frontend.components.primitives import ActionButton,IntentToolButton,TextField,label as plain_label
from dd_viewer.shared.models.address import Address

DEFAULT_SHORTCUTS=("home","resume","hero.list","hero.viewer","hero.build","hero.codex","hero.skin","hero.settings",
    "data.workspace","favorites","settings")
MAX_SHORTCUTS=48
COLUMNS=3


class ShortcutBoard:
    """Ordered, de-duplicated addresses. Session only."""

    def __init__(self,routes=DEFAULT_SHORTCUTS):
        self._items=[]
        for route_id in routes:
            self.add(Address(route_id))

    @property
    def items(self):
        return tuple(self._items)

    def contains(self,address):
        return address in self._items

    def add(self,address):
        if not isinstance(address,Address):
            raise TypeError("address required")
        if address in self._items or len(self._items)>=MAX_SHORTCUTS:
            return False
        self._items.append(address)
        return True

    def remove(self,address):
        if address not in self._items:
            return False
        self._items.remove(address)
        return True


class ShortcutDialog(QDialog):
    def __init__(self,shell,board):
        super().__init__(shell)
        self.shell,self.board=shell,board
        self.setObjectName("shortcutDialog")
        self.setModal(False)
        self.setMinimumWidth(480)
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
        row.addStretch(1)
        layout.addLayout(row)
        self.buttons={}
        self.render()

    def label_for(self,address):
        service=self.shell.state.service
        route=service.route(address.route_id)
        if route is None:
            return address.route_id
        group=service.route(route.group_id) if route.group_id else None
        text=route.label(self.shell.language)
        return group.label(self.shell.language)+" > "+text if group else text

    def visible_items(self):
        needle=self.filter.text().strip().casefold()
        service=self.shell.state.service
        return tuple(a for a in self.board.items if service.resolve_menu(a.route_id).supported
            and (not needle or needle in self.label_for(a).casefold()))

    def render(self,*_):
        self.setWindowTitle(self.shell.ui("alpha.shortcut.title"))
        self.filter.setPlaceholderText(self.shell.ui("alpha.shortcut.search"))
        self.filter.setAccessibleName(self.shell.ui("alpha.shortcut.search"))
        while self.grid.count():
            item=self.grid.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self.buttons={}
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
            self.grid.addWidget(button,index//COLUMNS,index%COLUMNS)
            self.buttons[address]=button
        self.empty.setVisible(not items)
        self.empty.setText(self.shell.ui("alpha.shortcut.empty"))
        current=self.shell.current_address()
        self.add_current.setText(self.shell.ui("alpha.shortcut.add_current"))
        self.add_current.setAccessibleName(self.add_current.text())
        self.add_current.setEnabled(not self.board.contains(current))

    def activate(self,address):
        result=self.shell.open_address(address.format())
        if result.supported:
            self.close()
        return result

    def add_current_page(self):
        if self.board.add(self.shell.current_address()):
            self.render()

    def remove(self,address):
        if self.board.remove(address):
            self.render()

    def show_menu(self,address,button,pos):
        menu=QMenu(self)
        action=menu.addAction(self.shell.ui("alpha.shortcut.remove"))
        action.triggered.connect(lambda checked=False:self.remove(address))
        menu.exec(button.mapToGlobal(pos))
