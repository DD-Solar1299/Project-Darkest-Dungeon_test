"""DIR-02 pinned shortcuts: a bar under the toolbar, visible on every screen.

Pins are chosen in the (+) window. A button opens its address through AppShell.open_address.
Pins that do not fit the window width move into the "⋯" menu; the bar hides when empty.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame,QHBoxLayout,QLayout,QMenu,QSizePolicy
from dd_viewer.frontend.app.shortcut_panel import shortcut_label
from dd_viewer.frontend.components.primitives import IntentToolButton

SPACING=4
MARGIN=8


class PinnedBar(QFrame):
    def __init__(self,shell,board):
        super().__init__()
        self.shell,self.board=shell,board
        self.setObjectName("pinnedBar")
        self.setFixedHeight(38)
        # Never force the window wider: overflow goes to the menu instead.
        self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        self.row=QHBoxLayout(self)
        self.row.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self.row.setContentsMargins(MARGIN,3,MARGIN,3)
        self.row.setSpacing(SPACING)
        self.more=IntentToolButton("⋯",self.show_more)
        self.more.setObjectName("pinnedMore")
        self.row.addWidget(self.more)
        self.row.addStretch(1)
        self.buttons={}
        self.overflow=()
        self._shown=None
        self.render()

    def visible_pins(self):
        service=self.shell.state.service
        return tuple(a for a in self.board.pinned if service.resolve_menu(a.route_id).supported)

    def render(self):
        self.setAccessibleName(self.shell.ui("alpha.shortcuts.bar"))
        self.more.setToolTip(self.shell.ui("alpha.shortcuts.more"))
        self.more.setAccessibleName(self.more.toolTip())
        shown=tuple((a,shortcut_label(self.shell,a)) for a in self.visible_pins())
        if shown!=self._shown:
            self._shown=shown
            for button in self.buttons.values():
                self.row.removeWidget(button)
                button.hide()
                button.deleteLater()
            self.buttons={}
            for index,(address,text) in enumerate(shown):
                button=IntentToolButton(text,lambda checked=False,a=address:self.shell.open_address(a.format()))
                button.setObjectName("pinned_"+address.route_id)
                button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                button.customContextMenuRequested.connect(lambda pos,a=address,b=button:self.show_menu(a,b,pos))
                self.row.insertWidget(index,button)
                self.buttons[address]=button
        current=self.shell.current_address()
        for address,button in self.buttons.items():
            button.setProperty("activeRoute",address==current)
            button.style().unpolish(button)
            button.style().polish(button)
        self.setVisible(bool(self.buttons))
        self.fit()

    def fit(self):
        """Show as many pins as the width allows, keeping room for the overflow button."""
        widths=[b.sizeHint().width()+SPACING for b in self.buttons.values()]
        room=self.width()-2*MARGIN+SPACING
        count=len(widths)
        if sum(widths)>room:
            room-=self.more.sizeHint().width()+SPACING
            while count and sum(widths[:count])>room:
                count-=1
        for index,button in enumerate(self.buttons.values()):
            button.setVisible(index<count)
        self.overflow=tuple(self.buttons)[count:]
        self.more.setVisible(bool(self.overflow))

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.fit()

    def show_more(self):
        menu=QMenu(self)
        for address in self.overflow:
            action=menu.addAction(shortcut_label(self.shell,address))
            action.triggered.connect(lambda checked=False,a=address:self.shell.open_address(a.format()))
        menu.exec(self.more.mapToGlobal(self.more.rect().bottomLeft()))
        menu.deleteLater()

    def build_menu(self,address):
        menu=QMenu(self)
        pins=self.visible_pins()
        index=pins.index(address)
        for key,step,enabled in (("alpha.shortcuts.move_left",-1,index>0),("alpha.shortcuts.move_right",1,index<len(pins)-1)):
            action=menu.addAction(self.shell.ui(key))
            action.setEnabled(enabled)
            if enabled:
                action.triggered.connect(lambda checked=False,other=pins[index+step]:self.apply(self.board.swap_pins(address,other)))
        action=menu.addAction(self.shell.ui("alpha.shortcuts.unpin"))
        action.triggered.connect(lambda checked=False:self.apply(self.board.unpin(address)))
        return menu

    def show_menu(self,address,button,pos):
        menu=self.build_menu(address)
        menu.exec(button.mapToGlobal(pos))
        menu.deleteLater()

    def apply(self,changed):
        if not changed and self.board.problem:
            self.shell.notice.setText(self.shell.ui("alpha.shortcuts."+self.board.problem))
