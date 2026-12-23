"""SCN-HOME purpose doors on Home (CR-UX-SCN-001 SCN-HOME-001~005).

Eight scenario doors (A-H). Every button opens an internal address through
AppShell.open_address, the same entry point as shortcuts and future API/MCP callers.
Unbuilt destinations stay visible but disabled with their reason. Door order and
visibility are presentation preferences saved through UiLayoutService.
"""
from dataclasses import replace
from PySide6.QtWidgets import QWidget,QGridLayout,QVBoxLayout,QHBoxLayout,QSizePolicy
from dd_viewer.frontend.components.primitives import ActionButton,IntentToolButton,ChoiceField,titled_card,label as plain_label
from dd_viewer.frontend.app.extension_panel import ExtensionHomeSection
from dd_viewer.shared.models.home_purpose import PURPOSES,PURPOSE_KEYS,QUICK_ROUTE,purpose
from dd_viewer.shared.contracts.result import ResultStatus

COLUMNS=2


class HomePurposePanel(QWidget):
    def __init__(self,shell,layout_service):
        super().__init__()
        self.shell,self.layout_service=shell,layout_service
        self.setObjectName("homePurposePanel")
        self.editing=False
        root=QVBoxLayout(self)
        root.setContentsMargins(0,8,0,0)
        head=QHBoxLayout()
        self.heading=plain_label()
        self.heading.setObjectName("homePurposeHeading")
        head.addWidget(self.heading,1)
        self.edit_button=ActionButton()
        self.edit_button.setObjectName("homePurposeEdit")
        self.edit_button.clicked.connect(self.toggle_edit)
        head.addWidget(self.edit_button)
        root.addLayout(head)
        self.status=plain_label()
        self.status.hide()
        root.addWidget(self.status)
        self.grid_host=QWidget()
        self.grid=QGridLayout(self.grid_host)
        self.grid.setContentsMargins(0,0,0,0)
        self.grid.setSpacing(14)
        for column in range(COLUMNS):
            self.grid.setColumnStretch(column,1)
        root.addWidget(self.grid_host)
        self.extensions=ExtensionHomeSection(shell)
        root.addWidget(self.extensions)
        self.cards={}
        self.target_buttons={}
        self.visibility={}
        self.move_buttons={}
        self.render()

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
        return tuple(k for k in layout.home_order if self.editing or k not in layout.home_hidden)

    def _save(self,**changes):
        layout=self.current_layout()        # what is on screen, also when it comes from a look
        changes={"home_order":layout.home_order,"home_hidden":layout.home_hidden,**changes}
        result=self.layout_service.update(**changes)
        if result.status is not ResultStatus.OK:
            self.status.setText(self.shell.ui("alpha.home.not_saved"))
            self.status.show()
        else:
            self.status.hide()
        self.render()
        return result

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

    def toggle_edit(self):
        self.editing=not self.editing
        self.render()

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

    def render(self,*_):
        ui=self.shell.ui
        self.heading.setText(ui("alpha.home.purpose_heading"))
        if self.shell.state.active_route=="home":
            self.extensions.render()
        self.edit_button.setText(ui("alpha.home.edit_done") if self.editing else ui("alpha.home.edit"))
        self.edit_button.setAccessibleName(self.edit_button.text())
        while self.grid.count():
            item=self.grid.takeAt(0)
            if item.widget() is not None:
                item.widget().hide()
                item.widget().deleteLater()
        self.cards,self.target_buttons,self.visibility,self.move_buttons={},{},{},{}
        layout=self.current_layout()
        keys=self.visible_keys()
        for index,key in enumerate(keys):
            entry=purpose(key)
            title=plain_label(ui("alpha.home.purpose."+key+".title"))
            card,box=titled_card(title)
            card.setObjectName("homePurpose_"+key)
            card.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
            description=plain_label(ui("alpha.home.purpose."+key+".desc"))
            description.setProperty("tone","muted")
            box.addWidget(description)
            box.addStretch(1)
            row=QGridLayout()
            row.setContentsMargins(0,6,0,0)
            row.setSpacing(8)
            row.setColumnStretch(0,1);row.setColumnStretch(1,1)
            buttons=[]
            for address in entry.targets:
                enabled,text,reason=self.target_state(address)
                button=IntentToolButton(text,lambda checked=False,a=address:self.open_target(a))
                button.setObjectName("homeTarget_"+key+"_"+address.route_id)
                button.setEnabled(enabled and not self.editing)
                button.setToolTip(text if enabled else text+" — "+reason)
                button.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
                button.setMinimumWidth(80)
                row.addWidget(button,len(buttons)//2,len(buttons)%2)
                buttons.append((address,button))
            box.addLayout(row)
            self.target_buttons[key]=tuple(buttons)
            if self.editing:
                tools=QHBoxLayout()
                shown=ChoiceField(ui("alpha.home.show"))
                shown.setChecked(key not in layout.home_hidden)
                shown.toggled.connect(lambda checked,k=key:self.set_hidden(k,not checked))
                tools.addWidget(shown)
                tools.addStretch(1)
                up=IntentToolButton("↑",lambda checked=False,k=key:self.move(k,-1))
                down=IntentToolButton("↓",lambda checked=False,k=key:self.move(k,1))
                up.setAccessibleName(ui("alpha.home.move_up"));up.setToolTip(ui("alpha.home.move_up"))
                down.setAccessibleName(ui("alpha.home.move_down"));down.setToolTip(ui("alpha.home.move_down"))
                up.setEnabled(index>0);down.setEnabled(index<len(keys)-1)
                tools.addWidget(up);tools.addWidget(down)
                box.addLayout(tools)
                self.visibility[key]=shown
                self.move_buttons[key]=(up,down)
            self.grid.addWidget(card,index//COLUMNS,index%COLUMNS)
            self.cards[key]=card
        if self.editing:
            reset=ActionButton(ui("alpha.home.reset"))
            reset.setObjectName("homePurposeReset")
            reset.clicked.connect(self.reset)
            self.grid.addWidget(reset,(len(keys)+COLUMNS-1)//COLUMNS,0)
        if not keys:
            empty=plain_label(ui("alpha.home.all_hidden"))
            self.grid.addWidget(empty,0,0)
