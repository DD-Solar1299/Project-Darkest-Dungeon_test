"""The main page (SCN-HOME-001~005, PLAN-05-05): sections in the order the person chose.

Sections: camp picture, mod counts, adding mods, shortcuts, the eight purpose doors (A-H) and links/add-ons.
Every button opens an internal address through AppShell.open_address, the same entry point as shortcuts and
API/MCP callers. Unbuilt destinations stay visible but disabled with their reason. Order and visibility are
presentation preferences saved through UiLayoutService and changed in Settings > main page.
"""
from dataclasses import replace
from PySide6.QtCore import QPoint,QRect,QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QSizePolicy
from dd_viewer.frontend.components.icons import set_icon,tint
from dd_viewer.frontend.components.primitives import IntentToolButton,bind_label,titled_card,label as plain_label
from dd_viewer.frontend.app.extension_panel import ExtensionHomeSection
from dd_viewer.frontend.app.home_drop import HomeDrop
from dd_viewer.frontend.app.home_sections import AddSection,ShortcutSection,StatusSection,TileGrid,muted
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.home_purpose import PURPOSES,PURPOSE_KEYS,QUICK_ROUTE,purpose

P="alpha.homepage."


class HomePurposePanel(QWidget):
    def __init__(self,shell,layout_service,picture):
        super().__init__()
        self.shell,self.layout_service=shell,layout_service
        self.setObjectName("homePurposePanel")
        self.root=QVBoxLayout(self)
        self.root.setContentsMargins(0,0,0,0)
        self.root.setSpacing(10)
        self.drop=HomeDrop(shell)
        self.arrange_button=IntentToolButton("",self.open_settings)
        self.arrange_button.setObjectName("homeArrange")
        set_icon(self.arrange_button,"options",size=18,only=False)
        self.problem=plain_label()
        self.problem.hide()
        self.empty=plain_label()
        self.status=StatusSection(shell,self.read_rest)
        self.adding=AddSection(shell,self.drop)
        self.shortcuts=ShortcutSection(shell)
        self.doors=TileGrid(tile=230,most=4,spacing=12)
        self.extensions=ExtensionHomeSection(shell)
        self.sections={"picture":picture,"status":self.status,"add":self.adding,"shortcuts":self.shortcuts,
            "doors":self.doors,"links":self.extensions}
        self.heads={key:self._head() for key in self.sections if key!="picture"}
        for widget in (self.problem,self.drop.note,self.empty):
            self.root.addWidget(widget)
        self.cards={}
        self.target_buttons={}
        self._placed=None        # the shell renders the page once it is complete

    @staticmethod
    def _head():
        """Heading row above a section; the arrange button moves into the first one on the page."""
        head=QWidget()
        row=QHBoxLayout(head)
        row.setContentsMargins(0,8,0,0)
        head.title=plain_label(wrap=False)
        head.title.setObjectName("homePurposeHeading")
        row.addWidget(head.title)
        row.addStretch(1)
        return head

    # -- layout state -------------------------------------------------
    def current_layout(self):
        """The user's own arrangement; until there is one, the arrangement of the look add-on in use."""
        layout,look=self.layout_service.get().data,getattr(self.shell,"look",None)
        if look is None or layout.home_order!=PURPOSE_KEYS or layout.home_hidden:
            return layout
        order=(*look.home_order,*(k for k in PURPOSE_KEYS if k not in look.home_order))
        return replace(layout,home_order=order,home_hidden=look.home_hidden)

    def visible_keys(self):
        layout=self.current_layout()
        return tuple(k for k in layout.home_order if k not in layout.home_hidden)

    def _save(self,**changes):
        if "home_order" in changes or "home_hidden" in changes:
            layout=self.current_layout()        # what is on screen, also when it comes from a look
            changes={"home_order":layout.home_order,"home_hidden":layout.home_hidden,**changes}
        result=self.layout_service.update(**changes)
        if result.status is not ResultStatus.OK:
            self.problem.setText(self.shell.ui("alpha.home.not_saved"))
        self.problem.setVisible(result.status is not ResultStatus.OK)
        self.render()
        return result

    def arrange_sections(self,order,hidden):
        """Order and visibility of the page's sections."""
        return self._save(home_sections=tuple(order),home_sections_hidden=frozenset(hidden))

    def arrange_doors(self,order,hidden):
        return self._save(home_order=tuple(order),home_hidden=frozenset(hidden))

    def set_hidden(self,key,hidden):
        hidden_keys=set(self.current_layout().home_hidden)
        (hidden_keys.add if hidden else hidden_keys.discard)(key)
        return self._save(home_hidden=frozenset(hidden_keys))

    def move(self,key,step):
        order=list(self.current_layout().home_order)
        index=order.index(key)
        target=index+step
        if not 0<=target<len(order):
            return None
        order[index],order[target]=order[target],order[index]
        return self._save(home_order=tuple(order))

    def reset(self):
        return self._save(home_order=tuple(p.key for p in PURPOSES),home_hidden=frozenset())

    # -- presentation -------------------------------------------------
    def target_state(self,address):
        """(enabled, label, reason) for one destination, decided by NavigationService only."""
        if address.route_id==QUICK_ROUTE:
            return True,self.shell.ui("alpha.quick.title"),""
        service=self.shell.state.service
        route=service.route(address.route_id)
        if route is None:
            return False,address.route_id,self.shell.ui("label.unknown_menu")
        group=service.route(route.group_id) if route.group_id else None
        text=self.shell.route_label(route)
        if group is not None:
            text=self.shell.route_label(group)+" > "+text
        if service.resolve_menu(address.route_id).supported:
            return True,text,""
        return False,text,self.shell.reason(route.support)

    def open_target(self,address):
        return self.shell.open_address(address.format())

    def visible_sections(self):
        layout=self.current_layout()
        return tuple(k for k in layout.home_sections if k not in layout.home_sections_hidden)

    def window_area(self):
        """The visible page area in window coordinates, for the drop message."""
        view=self.shell.main_scroll.viewport()
        return QRect(view.mapTo(self.shell,QPoint(0,0)),view.size())

    def open_settings(self):
        panel=self.shell.preference_panel
        if panel is not None and self.shell.open_route("settings").supported:
            panel.sections.setCurrentIndex(panel.sections.findData("CFG-08"))

    # -- registered mods ------------------------------------------------
    def load_sources(self):
        """Ask once for the registered mods, so the counts are there without opening another screen."""
        panel,bridge=self.shell.read_panel,self.shell.bridge
        if panel is None or panel.rows_observed or self.shell.state.active_route!="home":
            return
        if not bridge.accepting:
            QTimer.singleShot(300,self.load_sources)
            return
        panel.submit(ReadCommand(ReadOperation.LIST))

    def read_rest(self):
        self.drop.read(self.status.mods.waiting())

    def refresh_counts(self):
        if self.shell.state.active_route=="home":
            self.status.render()

    def sources_changed(self):
        """The registered mods or their reading state changed (called by the shared reading panel)."""
        self.status.mods.render()

    # -- page -----------------------------------------------------------
    def _place(self,order):
        """Put the sections in order once per change; widgets are moved, never rebuilt."""
        if order==self._placed:
            return
        notes=(self.drop.note,self.problem,self.empty)      # near the top, under the picture
        for widget in notes:
            self.root.removeWidget(widget)
        for key in order:
            for widget in (self.heads.get(key),self.sections[key]):
                if widget is not None:
                    self.root.removeWidget(widget)
                    self.root.addWidget(widget)
        for widget in notes:
            self.root.insertWidget(1 if order[0]=="picture" else 0,widget)
        self._placed=order

    def render(self,*_):
        home=self.shell.state.active_route=="home"
        layout=self.current_layout()
        if not home:
            return
        ui=self.shell.ui
        self._place(layout.home_sections)
        shown=set(self.visible_sections())
        for key,render in (("status",self.status.render),("add",self.adding.render),("shortcuts",self.shortcuts.render),
                ("doors",self.render_doors),("links",self.extensions.render)):
            if key in shown:
                render()
        if self.extensions.isHidden():      # nothing registered or switched on
            shown.discard("links")
        for key,widget in self.sections.items():
            widget.setVisible(key in shown)
            head=self.heads.get(key)
            if head is not None:
                head.title.setText(ui(P+"section."+key))
                head.setVisible(key in shown)
        first=next((self.heads[k] for k in layout.home_sections if k in shown and k in self.heads),None)
        bind_label(self.arrange_button,ui(P+"arrange"))
        tint(self.arrange_button,self.shell.colors)
        if first is not None:
            first.layout().addWidget(self.arrange_button)
        else:
            self.root.addWidget(self.arrange_button)
        self.arrange_button.setVisible(self.shell.settings_service is not None)     # a moved widget starts hidden
        self.empty.setText(ui(P+"all_hidden"))
        self.empty.setVisible(not shown)

    def render_doors(self):
        ui=self.shell.ui
        self.cards,self.target_buttons={},{}
        for key in self.visible_keys():
            card,box=titled_card(plain_label(ui("alpha.home.purpose."+key+".title")))
            card.setObjectName("homePurpose_"+key)
            card.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
            box.setContentsMargins(12,10,12,10)
            box.setSpacing(2)
            box.addWidget(muted(ui("alpha.home.purpose."+key+".desc")))
            box.addSpacing(4)
            buttons=[]
            for address in purpose(key).targets:
                enabled,text,reason=self.target_state(address)
                button=IntentToolButton(text.split(" > ")[-1],lambda checked=False,a=address:self.open_target(a))
                button.setObjectName("homeRowButton")
                button.setEnabled(enabled)
                button.setAccessibleName(text)
                button.setToolTip(text if enabled else text+" — "+reason)
                button.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
                set_icon(button,"forward",size=14,only=False)
                tint(button,self.shell.colors)
                box.addWidget(button)
                buttons.append((address,button))
            box.addStretch(1)
            self.target_buttons[key]=tuple(buttons)
            self.cards[key]=card
        self.doors.set_tiles(self.cards.values())
