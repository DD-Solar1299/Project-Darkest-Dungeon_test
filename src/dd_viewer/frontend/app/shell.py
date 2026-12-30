"""P01 AppShell functional first slice, using shared navigation contract only."""
from PySide6.QtCore import QPointF,QRect,Qt,QTimer
from PySide6.QtGui import QColor,QFontMetrics,QIcon,QPainter,QPen,QShortcut,QKeySequence
from PySide6.QtWidgets import (QMenu,QMainWindow,QWidget,QHBoxLayout,QVBoxLayout,QLabel,QToolButton,
    QLineEdit,QComboBox,QScrollArea,QFrame,QSizePolicy)
from dd_viewer.frontend.components.primitives import IntentToolButton,SelectField,ScrollContainer,SummaryCard,label as plain_label,CommittedSearchInput,leave_layout
from dd_viewer.frontend.components.state import count_text
from dd_viewer.frontend.ui_language import from_text,ui_text,ALIASES
from dd_viewer.frontend.components.qt_words import use_qt_words
from dd_viewer.shared.models.messages import spoken
from dd_viewer.shared.models.preferences import UI_LANGUAGE_OPTIONS
from dd_viewer.frontend.app.navigation_state import NavigationState
from dd_viewer.shared.models.navigation import RouteSupport,RouteResolution
from dd_viewer.frontend.app.read_panel import ReadPanel
from dd_viewer.frontend.app.workspace_page import WorkspacePage
from dd_viewer.frontend.components.theme import look_problem,palette,set_look,stylesheet,tokens
from dd_viewer.frontend.components.icons import icon,set_icon,tint
from dd_viewer.frontend.components.camp_banner import CampBanner
from dd_viewer.frontend.app.preferences_panel import PreferencesPanel
from dd_viewer.frontend.app.extension_panel import extension_service
from dd_viewer.frontend.app.words_panel import load_user_words
from dd_viewer.frontend.app.diagnostics_panel import DiagnosticsPanel,STATE_LABELS
from dd_viewer.shared.models.preferences import FavoriteKind,FavoriteTarget,SettingsPatch
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.contracts.read_session import ReadOperation
from dd_viewer.shared.contracts.task import TaskState
from dd_viewer.shared.models.catalog import CATEGORY_BY_ENTITY,record_address
from dd_viewer.shared.models.address import Address,AddressError,parse_address
from dd_viewer.frontend.app.shortcut_panel import ShortcutBoard,ShortcutDialog
from dd_viewer.frontend.app.pinned_bar import PinnedBar
from dd_viewer.frontend.app.top_search import OptionsPopup,SearchDropdown
from dd_viewer.frontend.app.home_purpose_panel import HomePurposePanel
from dd_viewer.frontend.app.quick_lookup import QuickLookupWindow
from dd_viewer.shared.models.home_purpose import QUICK_ROUTE


ACTIVITY={ReadOperation.SEARCH:"search",ReadOperation.WORKSPACE:"workspace",**dict.fromkeys(
    (ReadOperation.PREVIEW,ReadOperation.REGISTER,ReadOperation.REFRESH,ReadOperation.REMOVE,ReadOperation.USE_GAME,ReadOperation.RELOCATE,ReadOperation.DEFAULTS,ReadOperation.MOD_FOLDER,ReadOperation.ADD_MODS),"source")}


class NoticeLabel(QLabel):
    """Takes space only while there is something to say."""
    def __init__(self):
        super().__init__()
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(True)
        self.setObjectName("notice")
        self.hide()

    def setText(self,text):
        super().setText(text)
        self.setVisible(bool(text))

    def clear(self):
        self.setText("")


class GroupButton(QToolButton):
    """Menu group: icon and name on the left, open/closed arrow on the right."""
    arrow=None

    def paintEvent(self,event):
        super().paintEvent(event)
        if self.arrow is not None:
            painter=QPainter(self)
            self.arrow.paint(painter,QRect(self.width()-26,(self.height()-14)//2,14,14))
            painter.end()


class RouteTree(QWidget):
    """Pages of one menu group, joined by tree lines; the open page has a filled node."""
    X=20

    def __init__(self,shell):
        super().__init__()
        self.shell=shell
        self.nodes=[]

    def paintEvent(self,event):
        nodes=[b for b in self.nodes if not b.isHidden()]
        if not nodes:
            return
        colors=self.shell.colors
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(colors["border_default"]),1))
        middle=[b.geometry().center().y() for b in nodes]
        painter.drawLine(self.X,0,self.X,middle[-1])
        for button,y in zip(nodes,middle):
            painter.setPen(QPen(QColor(colors["border_default"]),1))
            painter.drawLine(self.X,y,self.X+12,y)
            active=button.property("activeRoute")
            painter.setPen(QPen(QColor(colors["accent" if active else "scroll_handle"]),1.4))
            painter.setBrush(QColor(colors["accent" if active else "surface_sidebar"]))
            painter.drawEllipse(QPointF(self.X+15,y),3.5,3.5)
        painter.end()


GROUP_NAME_ROOM=152     # width between the icon and the arrow of an open menu group
LOCATION_ROOM=52     # icon and padding beside the words of the location button


class GroupWidget(QFrame):
    def __init__(self,shell,group):
        super().__init__()
        self.shell,self.group=shell,group
        self.setObjectName("menuGroup")
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,4,0,5)
        layout.setSpacing(2)
        self.button=GroupButton()
        self.button.setObjectName("group_"+group.group_id)
        self.button.setProperty("navLevel","group")
        set_icon(self.button,group.icon_key,only=False)
        self.button.setFixedHeight(40)
        self.button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.button.clicked.connect(lambda: shell.group_clicked(group))
        layout.addWidget(self.button)
        self.sub=RouteTree(shell)
        children=QVBoxLayout(self.sub)
        children.setContentsMargins(42,2,0,4)
        children.setSpacing(2)
        self.items=[]
        for route in group.routes:
            button=QToolButton()
            button.setObjectName("route_"+route.route_id)
            button.setProperty("navLevel","route")
            button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
            button.setFixedHeight(29)
            set_icon(button,"blank",size=1,only=False)
            button.clicked.connect(lambda checked=False,r=route: shell.open_route(r.route_id))
            children.addWidget(button)
            self.items.append((route,button))
            self.sub.nodes.append(button)
        layout.addWidget(self.sub)

    def enterEvent(self,event):
        super().enterEvent(event)

    def leaveEvent(self,event):
        super().leaveEvent(event)

    def update_view(self):
        state=self.shell.state
        name=self.shell.route_label(self.group)
        opened=state.expanded(self.group.group_id)
        self.button.setText("" if state.collapsed else name.replace("&","&&"))
        colors=self.shell.colors
        self.button.arrow=(icon("chevron_up" if opened else "chevron_down",colors["brand_text"])
            if self.group.routes and not state.collapsed else None)
        # Collapsed menus hide their pages, so the group itself shows where the user is.
        inside=state.active_route==self.group.group_id or any(r.route_id==state.active_route for r in self.group.routes)
        set_icon(self.button,self.group.icon_key,tone="on_brand" if inside else "brand_text",size=26,
            only=state.collapsed,disc="brand" if inside else "brand_soft")
        self.button.setProperty("insideGroup",inside)
        font=self.button.font()
        font.setPixelSize(14)
        font.setWeight(font.Weight.DemiBold)
        self.button.setProperty("longName",QFontMetrics(font).horizontalAdvance(name)>GROUP_NAME_ROOM)
        self.button.setProperty("activeRoute",state.active_route==self.group.group_id or (inside and state.collapsed))
        self.button.style().unpolish(self.button)
        self.button.style().polish(self.button)
        tint(self.button,colors)
        self.button.setAccessibleName(name)
        self.button.setToolTip(name)
        self.sub.setVisible(bool(self.group.routes) and state.expanded(self.group.group_id))
        for route,button in self.items:
            label=self.shell.route_label(route)
            button.setText(label.replace("&","&&"))     # a single & marks a shortcut letter
            button.setAccessibleName(label)
            # Deferred routes remain visible but cannot open V2 screens.
            button.setEnabled(route.support is RouteSupport.READY)
            button.setProperty('activeRoute',state.active_route==route.route_id)
            button.style().unpolish(button)
            button.style().polish(button)
            button.setToolTip(label if route.support is RouteSupport.READY else self.shell.reason(route.support))
        self.sub.update()


class AppShell(QMainWindow):
    def __init__(self,navigation,version,bridge=None,*,favorites=None,settings_service=None,app_data_root=None,ui_layout=None,resume=None,api_settings=None,hero_template=None,shortcut_storage=None):
        super().__init__()
        # Local API switch (read at next start); None hides the settings controls.
        self.api_settings=api_settings
        self.api_running=False
        self.state=NavigationState(navigation)
        self.favorites=favorites
        self.settings_service=settings_service
        self.app_data_root=app_data_root
        if ui_layout is None:
            # Composition root normally injects this; session-only fallback for direct construction.
            from dd_viewer.backend.services.common.ui_layout import UiLayoutService
            ui_layout=UiLayoutService()
        self.ui_layout=ui_layout
        if resume is None:
            from dd_viewer.backend.services.common.resume import ResumeService
            resume=ResumeService()
        self.resume_service=resume
        self.resume_panel=None
        self.hero_template_service=hero_template
        self.hero_template_panel=None
        self.catalog_panel=None
        self.translation_panel=None
        self.br_compat=None     # "should also work in Black Reliquary" on the screens that make mods
        self.module_panels={}   # module_id -> panel (dd_viewer.modules)
        self.export_panel=None
        self.quick_window=None
        self.preference_panel=None
        self.diagnostic_panel=None
        self.applied_settings=settings_service.get().data if settings_service is not None else None
        self.language=self.applied_settings.ui_language if self.applied_settings else "koreana"
        self.look=None               # AddonLook in use (Settings > links and add-ons)
        self._theme="dark"
        load_user_words(self)
        self.version=version
        self.bridge=bridge
        self.setWindowTitle("DD Viewer")
        self.setMinimumSize(800,600)
        central=QWidget()
        root=QVBoxLayout(central)
        root.setContentsMargins(0,0,0,0)
        root.setSpacing(0)
        self.setCentralWidget(central)
        self.toolbar=QFrame()
        self.toolbar.setObjectName("toolbar")
        self.toolbar.setFixedHeight(56)
        top=QHBoxLayout(self.toolbar)
        top.setContentsMargins(0,0,10,0)
        top.setSpacing(6)
        self.logo=self._button("DD Viewer",lambda:self.open_route("home"))
        self.logo.setObjectName("brandButton")
        self.logo.setFixedHeight(56)
        set_icon(self.logo,"flame",tone="flame",size=24,only=False)
        self.hamburger=self._button("☰",self.toggle_sidebar)
        self.shortcut_board=ShortcutBoard(storage=shortcut_storage)
        self.shortcut_dialog=None
        self.shortcut_button=self._button("+",self.show_shortcuts)
        self.shortcut_button.setObjectName("shortcutButton")
        self.quick_shortcut=QShortcut(QKeySequence("Ctrl+Shift+F"),self)
        self.quick_shortcut.activated.connect(self.show_quick_lookup)
        self.current=self._button('',self.show_location_menu)
        self.current.setObjectName("locationButton")
        set_icon(self.current,"chevron_down",tone="on_brand",size=14,only=False)
        self.current.setFixedWidth(190)
        self.search=CommittedSearchInput()
        self.search.setEnabled(bridge is not None)
        self.search.setMaxLength(256)
        self.search.setClearButtonEnabled(True)
        self.search_icon=self.search.addAction(QIcon(),QLineEdit.ActionPosition.LeadingPosition)
        self.search_icon.triggered.connect(lambda:self.read_panel.enter_search() if self.read_panel else None)
        self.search_options_button=self._button('⌨',self.show_search_options)
        self.lang=SelectField()
        for value,name in UI_LANGUAGE_OPTIONS:
            self.lang.addItem(name,value)
        self.lang.setCurrentIndex(self.lang.findData(self.language))
        self.lang.currentIndexChanged.connect(self.change_language)
        self.favorite=self._button("☆",self.toggle_page_favorite)
        self.favorite.setEnabled(favorites is not None)
        self.settings=self._button("⚙",lambda:self.open_route("settings"))
        self.exit=self._button("×",self.close)
        def separator():
            line=QFrame()
            line.setProperty("component","separator")
            line.setFixedSize(1,22)
            return line
        for widget in (self.logo,self.hamburger,self.current,separator()):
            top.addWidget(widget)
        top.addWidget(self.search,1)
        top.addWidget(self.search_options_button)
        top.addWidget(separator())
        for widget in (self.lang,self.favorite,self.shortcut_button,self.settings,self.exit):
            top.addWidget(widget)
        for button,key in ((self.hamburger,"menu"),(self.shortcut_button,"plus"),
                (self.search_options_button,"options"),
                (self.favorite,"star"),(self.settings,"settings"),(self.exit,"close")):
            set_icon(button,key,tone="on_brand")
            button.setFixedSize(38,36)
        root.addWidget(self.toolbar)
        self.pinned_bar=PinnedBar(self,self.shortcut_board)
        self.shortcut_board.on_change=self.shortcuts_changed
        root.addWidget(self.pinned_bar)
        body=QHBoxLayout()
        body.setSpacing(0)
        self.sidebar=QFrame()
        self.sidebar.setObjectName("sidebar")
        side=QVBoxLayout(self.sidebar)
        side.setContentsMargins(8,8,7,8)
        self.scroll=ScrollContainer(vertical_only=True)
        # Wheel, touchpad and keyboard still scroll the menu; only the bar is hidden.
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content=QWidget()
        rows=QVBoxLayout(content)
        rows.setContentsMargins(0,0,0,0)
        rows.setSpacing(0)
        self.groups=[]
        for group in navigation.groups():
            widget=GroupWidget(self,group)
            rows.addWidget(widget)
            self.groups.append(widget)
        rows.addStretch(1)
        self.scroll.setWidget(content)
        side.addWidget(self.scroll,1)
        body.addWidget(self.sidebar)
        main_scroll=self.main_scroll=ScrollContainer()
        page=QWidget()
        self.page_layout=QVBoxLayout(page)
        self.page_layout.setContentsMargins(24,18,24,24)
        self.page_layout.setSpacing(12)
        self.page_title=plain_label()
        self.page_title.setObjectName("pageTitle")
        self.page_title.setWordWrap(True)
        banner_title=plain_label("DD Viewer")
        banner_title.setObjectName("bannerTitle")
        self.summary=plain_label()
        self.summary.setWordWrap(True)
        self.summary.setObjectName("bannerText")
        self.camp=CampBanner(banner_title,self.summary)
        self.notice=NoticeLabel()
        self.home_card=SummaryCard(self.camp)
        self.home_card.layout().setContentsMargins(0,0,0,0)
        self.main_scroll=main_scroll
        self.home_purpose=HomePurposePanel(self,self.ui_layout,self.home_card)
        for w in (self.page_title,self.home_purpose,self.notice):
            self.page_layout.addWidget(w)
        self.read_panel=None
        self.workspace_page=None
        self.hero_list_panel=None
        self.hero_viewer_panel=None
        self.hero_build_panel=None
        self.hero_codex_panel=None
        self.hero_comic_settings_panel=None
        self.hero_skin_panel=None
        if self.favorites is not None and self.settings_service is not None:
            self.preference_panel=PreferencesPanel(self,self.favorites,self.settings_service)
            self.page_layout.addWidget(self.preference_panel)
        self.read_panel=ReadPanel(self,bridge) if bridge is not None else None
        if self.read_panel is not None:
            self.page_layout.addWidget(self.read_panel)
            # Search results and an inspected record come first on every screen, not below its content.
            for index,widget in enumerate((self.read_panel.search_box,self.read_panel.viewer_preview)):
                leave_layout(widget)
                self.page_layout.insertWidget(index,widget)
            self.search_options_popup=OptionsPopup(self,self.read_panel.search_options)
        if bridge is not None and navigation.resolve_menu('data.workspace').supported:
            self.workspace_page=WorkspacePage(self,bridge)
            self.page_layout.addWidget(self.workspace_page)
        if bridge is not None and navigation.resolve_menu('hero.list').supported:
            from dd_viewer.frontend.app.hero_list_panel import HeroListPanel
            self.hero_list_panel=HeroListPanel(self,bridge)
            self.page_layout.addWidget(self.hero_list_panel)
        if bridge is not None and navigation.resolve_menu('hero.viewer').supported:
            from dd_viewer.frontend.app.hero_viewer_panel import HeroViewerPanel
            self.hero_viewer_panel=HeroViewerPanel(self,bridge)
            self.page_layout.addWidget(self.hero_viewer_panel)
        if bridge is not None and navigation.resolve_menu('hero.build').supported:
            from dd_viewer.frontend.app.hero_build_panel import HeroBuildPanel
            self.hero_build_panel=HeroBuildPanel(self,bridge)
            self.page_layout.addWidget(self.hero_build_panel)
        if bridge is not None and navigation.resolve_menu('hero.codex').supported:
            from dd_viewer.frontend.app.hero_codex_panel import HeroCodexPanel
            self.hero_codex_panel=HeroCodexPanel(self,bridge)
            self.page_layout.addWidget(self.hero_codex_panel)
        if bridge is not None and navigation.resolve_menu('hero.skin').supported:
            from dd_viewer.frontend.app.hero_skin_panel import HeroSkinPanel
            self.hero_skin_panel=HeroSkinPanel(self,bridge)
            self.page_layout.addWidget(self.hero_skin_panel)
        if bridge is not None and settings_service is not None and navigation.resolve_menu('hero.settings').supported:
            from dd_viewer.frontend.app.hero_comic_settings_panel import HeroComicSettingsPanel
            self.hero_comic_settings_panel=HeroComicSettingsPanel(self,bridge,settings_service)
            self.page_layout.addWidget(self.hero_comic_settings_panel)
        if self.bridge is not None and self.bridge.diagnostics is not None and self.preference_panel is not None:
            self.diagnostic_panel=DiagnosticsPanel(self,self.bridge)
            self.page_layout.addWidget(self.diagnostic_panel)
            self.diagnostic_panel.hide()
        if bridge is not None:
            from dd_viewer.shared.models.catalog import CATEGORY_BY_ROUTE
            if any(navigation.resolve_menu(r).supported for r in CATEGORY_BY_ROUTE):
                from dd_viewer.frontend.app.catalog_panel import CatalogPanel
                self.catalog_panel=CatalogPanel(self,bridge)
                self.page_layout.addWidget(self.catalog_panel)
            if navigation.resolve_menu('tools.translation').supported and navigation.moved('tools.translation') is None:
                from dd_viewer.frontend.app.translation_panel import TranslationPanel
                self.translation_panel=TranslationPanel(self,bridge)
                self.page_layout.addWidget(self.translation_panel)
            if navigation.resolve_menu('data.export').supported:
                from dd_viewer.frontend.app.export_panel import ExportPanel
                self.export_panel=ExportPanel(self,bridge)
                self.page_layout.addWidget(self.export_panel)
            self._build_module_panels(bridge,navigation)
            if "brconvert" in self.module_panels:
                # One notice for every screen that makes a mod, above its content.
                from dd_viewer.frontend.app.br_compat_bar import BrCompatBar
                self.br_compat=BrCompatBar(self,self.module_panels["brconvert"])
                self.page_layout.insertWidget(self.page_layout.indexOf(self.notice)+1,self.br_compat)
        if navigation.resolve_menu('resume').supported:
            from dd_viewer.frontend.app.resume_panel import ResumePanel
            self.resume_panel=ResumePanel(self,self.resume_service)
            self.page_layout.addWidget(self.resume_panel)
        if navigation.resolve_menu('hero.settings').supported:
            # REQ-HERO-SETTING-001 SET-01/02: new hero creation belongs to Hero Settings.
            if self.hero_template_service is None:
                # Composition root normally injects this (with the app's protected folders).
                from dd_viewer.backend.services.modding.hero_template_io import HeroTemplateService
                self.hero_template_service=HeroTemplateService()
            from dd_viewer.frontend.app.hero_template_panel import HeroTemplatePanel
            self.hero_template_panel=HeroTemplatePanel(self,self.hero_template_service)
            if self.hero_comic_settings_panel is not None:
                self.hero_template_panel.embed_in(self.hero_comic_settings_panel.sections)
            else:
                self.page_layout.addWidget(self.hero_template_panel)
        # Every screen sits on one work panel; screens keep their own layouts.
        panels=[self.page_layout.itemAt(index).widget() for index in range(self.page_layout.count())]
        if self.read_panel is not None:  # on most screens only its status line is visible
            panels[panels.index(self.read_panel)]=self.read_panel.source_box
        plain=(None,self.page_title,self.home_purpose,self.notice)
        for panel in panels:
            if panel not in plain and panel.layout() is not None:
                panel.setProperty("component","pagePanel")
                panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True)
                panel.layout().setContentsMargins(18,16,18,18)
        self.page_layout.addStretch()
        main_scroll.setWidget(page)
        body.addWidget(main_scroll,1)
        root.addLayout(body,1)
        self.bottom=QFrame()
        self.bottom.setObjectName("statusbar")
        self.bottom.setFixedHeight(36)
        status=QHBoxLayout(self.bottom)
        status.setContentsMargins(12,2,12,2)
        self.version_label=plain_label(wrap=False)
        self.issues_label=plain_label(wrap=False)
        if self.diagnostic_panel is not None:
            self.version_label=self._button('',lambda:self.open_diagnostics(0))
            self.issues_label=self._button('',lambda:self.open_diagnostics(1))
        status.addWidget(self.version_label)
        if self.read_panel is not None:
            self.scope_button=self._button('',self.read_panel.choose_scope)
            status.addWidget(self.scope_button)
        status.addWidget(self.issues_label)
        if self.diagnostic_panel is not None:
            self.task_button=self._button('',lambda:self.open_diagnostics(3))
            status.addWidget(self.task_button)
            self.bridge.diagnostics_changed.connect(self.update_diagnostics)
            self.bridge.event.connect(self.update_diagnostics)
            # External calls are over in a blink; keep the note long enough to be read.
            self.external_note=QTimer(self)
            self.external_note.setSingleShot(True)
            self.external_note.setInterval(3000)
            self.external_note.timeout.connect(self.update_diagnostics)
        status.addStretch()
        self.back_button=self._button("←",self.go_back)
        status.addWidget(self.back_button)
        self.forward_button=self._button("→",self.go_forward)
        status.addWidget(self.forward_button)
        for button,key in ((self.back_button,"back"),(self.forward_button,"forward")):
            set_icon(button,key,size=18)
            button.setFixedSize(38,28)
        root.addWidget(self.bottom)
        self._system_dark=self.palette().window().color().lightness()<128
        self._theme=self.applied_settings.theme if self.applied_settings else "dark"
        self.refresh_look()
        self.resize(1280,800)
        self.search_dropdown=SearchDropdown(self)
        # Start with no control highlighted; the first Tab goes to the toolbar.
        central.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        central.setFocus()
        self.retranslate()

    def _button(self,text,slot):
        return IntentToolButton(text,slot)

    def show_location_menu(self):
        route=self.state.service.route(self.state.active_route)
        group=next((g for g in self.state.service.groups() if route and g.group_id==route.group_id),None)
        if group is not None:
            menu=self.build_group_menu(group)
            menu.exec(self.current.mapToGlobal(self.current.rect().bottomLeft()))
            menu.deleteLater()

    def show_search_options(self):
        if self.read_panel is not None:
            self.search_options_popup.open_under(self.search_options_button)

    def _build_module_panels(self,bridge,navigation):
        """Screen modules (dd_viewer.modules): one panel per module that has an enabled route."""
        from dd_viewer.modules import modules,load
        for m in modules():
            # A panel whose menus all moved is built by the screen it moved into.
            if not m.panel or not any(navigation.resolve_menu(r).supported and navigation.moved(r) is None for r in m.route_ids):
                continue
            panel=load(m.panel)(self,bridge)
            self.module_panels[m.module_id]=panel
            self.page_layout.addWidget(panel)

    def module_for_route(self,route_id):
        from dd_viewer.modules import modules
        return next((m for m in modules() if m.module_id in self.module_panels and route_id in m.route_ids),None)

    def route_label(self,route):
        key='menu.'+(getattr(route,'route_id',None) or route.group_id)
        text=ui_text(self.language,key)
        if text!=key:
            return text
        # Routes added after the standard catalog (e.g. resume) keep their label in the Alpha delta.
        text=ui_text(self.language,'alpha.'+key)
        if text!='alpha.'+key:
            return text
        # Screen-module routes and groups carry their own Korean/English names.
        ko,en=getattr(route,'ko',None),getattr(route,'en',None)
        return self.tr_pair(ko,en) if ko and en else text

    def ui(self,key):
        return ui_text(self.language,key)

    def said(self,message):
        """A message of a service in the program language."""
        return spoken(message,self.ui)

    def tr_pair(self,ko,en):
        return ko if self.language in ("ko","koreana","ko-x-project") else from_text(self.language,en)

    def reason(self,support):
        return self.ui("label.v2_unsupported_in_v1") if support is RouteSupport.DEFERRED else self.ui("label.implementation_pending")

    def change_language(self,*_):
        language=self.lang.currentData()
        if self.settings_service is not None:
            if self.preference_panel is not None and not self.preference_panel.can_leave():
                self._sync_language()
                return
            result=self.settings_service.apply(SettingsPatch(self.applied_settings.revision,(("ui_language",language),)))
            if result.status is not ResultStatus.OK:
                self._sync_language()
                self.notice.setText(result.errors[0].message_key)
                return
            self.install_settings(result.data)
        else:
            self.language=language
            self.retranslate()
            if self.read_panel is not None:
                self.read_panel.search_changed()

    def _sync_language(self):
        self.lang.blockSignals(True)
        self.lang.setCurrentIndex(self.lang.findData(self.language))
        self.lang.blockSignals(False)

    def preview_look(self,look):
        """Paint the whole program with this look; None is the program's own."""
        home=self.home_purpose.current_layout()
        self.look=look
        set_look(look)
        self.preview_theme(self._theme)
        if self.home_purpose.current_layout()!=home:
            self.home_purpose.render()

    def refresh_look(self):
        """Use the first look add-on that is on, shown and readable."""
        looks=extension_service(self).looks()
        self.preview_look(next((look for _,look in looks if look_problem(look) is None),None))

    def preview_theme(self,theme):
        self._theme=theme
        if hasattr(self,"_system_dark"):
            self.colors=tokens(theme,system_dark=self._system_dark)
            self.setPalette(palette(theme,system_dark=self._system_dark))
            self._painted_language=ALIASES.get(self.language,self.language)
            self.setStyleSheet(stylesheet(theme,system_dark=self._system_dark,language=self._painted_language))
            for button in self.findChildren(QToolButton):
                tint(button,self.colors)
            if hasattr(self,"search_dropdown"):
                self.search_dropdown.paint_icon()
            if getattr(self,"quick_window",None) is not None:
                # The quick window is a separate top-level window (stays visible while the main
                # window is minimized), so it does not inherit the stylesheet by parenting.
                self.quick_window.setPalette(self.palette())
                self.quick_window.setStyleSheet(self.styleSheet())

    def install_settings(self,snapshot):
        previous=self.applied_settings
        self.applied_settings=snapshot
        self.language=snapshot.ui_language
        self._sync_language()
        self.preview_theme(snapshot.theme)
        if self.preference_panel is not None:
            self.preference_panel.load_settings(snapshot)
        self.retranslate()
        if self.read_panel is not None and (previous is None or
            (previous.ui_language,previous.game_language,previous.search_mode)!=(snapshot.ui_language,snapshot.game_language,snapshot.search_mode)):
            self.read_panel.search_changed()

    def page_route(self):
        """Id of the page on screen; a screen made of several pages names the one it shows."""
        owner=self.module_for_route(self.state.active_route)
        part=getattr(self.module_panels[owner.module_id],"page_route",None) if owner is not None else None
        return (part() if part is not None else None) or self.state.active_route

    def page_changed(self):
        """A screen switched its own page: the star and the pinned shortcuts follow."""
        self.update_favorites()
        self.pinned_bar.render()
        if self.br_compat is not None:
            self.br_compat.show_page()

    def page_target(self):
        key=self.page_route()
        if self.favorites is None or key=="favorites":
            return None
        return FavoriteTarget(FavoriteKind.MENU_ROUTE,route_id=key)

    def is_favorite(self,target):
        return target is not None and self.favorites is not None and any(e.target.key==target.key for e in self.favorites.snapshot().data.entries)

    def toggle_favorite(self,target):
        if target is None or self.favorites is None:
            return
        snapshot=self.favorites.snapshot().data
        method=self.favorites.remove if any(e.target.key==target.key for e in snapshot.entries) else self.favorites.add
        result=method(target,expected_revision=snapshot.revision)
        self.update_favorites()
        if result.status is not ResultStatus.OK:
            self.notice.setText(result.errors[0].message_key)

    def toggle_page_favorite(self):
        self.toggle_favorite(self.page_target())

    def update_favorites(self):
        target=self.page_target()
        self.favorite.setEnabled(target is not None)
        favored=self.is_favorite(target)
        self.favorite.setText("★" if favored else "☆")
        set_icon(self.favorite,"star_filled" if favored else "star",tone="flame" if favored else "on_brand")
        tint(self.favorite,self.colors)
        if self.preference_panel is not None:
            self.preference_panel.render_favorites()
        if self.read_panel is not None:
            self.read_panel.update_record_favorite()
        if self.hero_list_panel is not None:
            self.hero_list_panel.preference_changed()

    def use_history(self,text):
        self.search.setText(text)
        if self.read_panel is not None:
            self.read_panel.enter_search()

    def follow_language(self):
        """Fonts and Qt's own words (Yes, No, Cancel, the color dialog) for the program language."""
        language=ALIASES.get(self.language,self.language)
        use_qt_words(language)
        if getattr(self,"_painted_language",language)!=language:
            self.preview_theme(self._theme)

    def retranslate(self):
        self.follow_language()
        t=self.tr_pair
        route=self.state.service.route(self.state.active_route)
        group=self.state.service.route(route.group_id) if route and route.group_id else None
        label=self.route_label(route) if route else self.ui("menu.home")
        self._location=(self.route_label(group)+" : "+label if group else label,label)
        self.current.setToolTip(self._location[0])
        self.fit_location()
        self.search.setPlaceholderText(self.ui("hint.global_search") if self.bridge is not None else self.ui("hint.global_search_pending"))
        self.search.setAccessibleName(self.ui("hint.global_search"))
        self.search_icon.setToolTip(self.ui("alpha.fa08.shell.9"))
        self.search_options_button.setToolTip(self.ui("alpha.fa08.shell.10"))
        self.search_options_button.setAccessibleName(self.search_options_button.toolTip())
        for b,key in ((self.logo,"label.home"),(self.favorite,"label.page_favorite"),(self.settings,"menu.settings"),(self.exit,"label.exit"),(self.hamburger,"label.toggle_sidebar"),(self.back_button,"label.back")):
            b.setToolTip(self.ui(key));b.setAccessibleName(self.ui(key))
        self.lang.setAccessibleName(self.ui("language.program_language"))
        for b,key in ((self.forward_button,"alpha.shell.forward"),(self.shortcut_button,"alpha.shortcut.title")):
            b.setToolTip(self.ui(key));b.setAccessibleName(self.ui(key))
        self.page_title.setText(label)
        self.page_title.setVisible(self.state.active_route!="home")
        self.home_card.setVisible(self.state.active_route=="home")
        self.home_purpose.setVisible(self.state.active_route=="home")
        self.home_purpose.render()
        if self.quick_window is not None:
            self.quick_window.translate()
        self.update_home_sources()
        self.notice.clear()
        self.version_label.setText(self.ui("alpha.topbar.stage"))   # the number: tooltip and program information
        self.issues_label.setText(self.ui("label.diagnostics"))
        self.update_history_buttons()
        self.pinned_bar.render()
        if self.shortcut_dialog is not None:
            self.shortcut_dialog.render()
        if self.preference_panel is not None:
            self.preference_panel.translate()
            self.preference_panel.show_route(self.state.active_route)
        if self.read_panel is not None:
            self.read_panel.translate()
            self.read_panel.show_route(self.state.active_route)
        if self.workspace_page is not None:
            self.workspace_page.translate()
            self.workspace_page.show_route(self.state.active_route)
        if self.hero_list_panel is not None:
            self.hero_list_panel.translate()
            self.hero_list_panel.show_route(self.state.active_route)
        if self.hero_viewer_panel is not None:
            self.hero_viewer_panel.translate()
            self.hero_viewer_panel.show_route(self.state.active_route)
        if self.hero_build_panel is not None:
            self.hero_build_panel.translate()
            self.hero_build_panel.show_route(self.state.active_route)
        if self.hero_codex_panel is not None:
            self.hero_codex_panel.translate()
            self.hero_codex_panel.show_route(self.state.active_route)
        if self.hero_skin_panel is not None:
            self.hero_skin_panel.translate()
            self.hero_skin_panel.show_route(self.state.active_route)
        if self.hero_comic_settings_panel is not None:
            self.hero_comic_settings_panel.translate()
            self.hero_comic_settings_panel.show_route(self.state.active_route)
        if self.catalog_panel is not None:
            self.catalog_panel.translate()
            self.catalog_panel.show_route(self.state.active_route)
        if self.translation_panel is not None:
            self.translation_panel.translate()
            self.translation_panel.show_route(self.state.active_route)
        for panel in self.module_panels.values():
            panel.translate()
            panel.show_route(self.state.active_route)
        if self.export_panel is not None:
            self.export_panel.translate()
            self.export_panel.show_route(self.state.active_route)
        if self.br_compat is not None:
            self.br_compat.translate()
            self.br_compat.show_page()
        if self.resume_panel is not None:
            self.resume_panel.translate()
            self.resume_panel.show_route(self.state.active_route)
        if self.hero_template_panel is not None:
            self.hero_template_panel.translate()
            self.hero_template_panel.show_route(self.state.active_route)
        self.update_favorites()
        if self.diagnostic_panel is not None:
            self.diagnostic_panel.translate()
            self.show_diagnostics_section()
            self.update_diagnostics()
        self.update_sidebar()

    def update_home_sources(self):
        """Registered mods changed: the counts on the main page follow."""
        self.summary.setText(self.ui("alpha.homepage.banner").format(version=self.version))
        if getattr(self,"home_purpose",None) is not None:
            self.home_purpose.sources_changed()

    def shortcuts_changed(self):
        self.pinned_bar.render()
        if getattr(self,"home_purpose",None) is not None and self.state.active_route=="home":
            self.home_purpose.shortcuts.render()

    def show_diagnostics_section(self):
        if self.diagnostic_panel is not None:
            self.diagnostic_panel.setVisible(self.state.active_route=="settings" and self.preference_panel.section_id=="CFG-07")
            self.diagnostic_panel.render()

    def open_diagnostics(self,tab):
        if self.diagnostic_panel is None:
            return
        if self.open_route("settings").supported:
            index=self.preference_panel.sections.findData("CFG-07")
            self.preference_panel.sections.setCurrentIndex(index)
            self.diagnostic_panel.tabs.setCurrentIndex(tab)
            self.show_diagnostics_section()

    def update_diagnostics(self,*_):
        if self.diagnostic_panel is None or not hasattr(self,"task_button"):
            return
        try:
            snapshot=self.bridge.diagnostics.snapshot().data if self.bridge.diagnostics_available else None
        except Exception:
            snapshot=None
        count=count_text(None if snapshot is None else snapshot.issue_count)
        label=self.ui("label.unresolved")+count
        self.issues_label.setText(label)
        self.issues_label.setAccessibleName(label)
        self.issues_label.setToolTip(self.ui("hint.unresolved_issues"))
        self.version_label.setToolTip(self.ui("hint.program_information")+f" · {self.version}")
        self.version_label.setAccessibleName(self.ui("hint.program_information"))
        self.task_button.setText(self.ui("label.task")+self.ui("alpha.topbar."+self.activity()))
        self.task_button.setAccessibleName(self.task_button.text())
        self.task_button.setToolTip(self.ui("hint.task_history_and_cancel"))

    def activity(self):
        """What the program is doing right now, as the end of an alpha.topbar.* key."""
        activity=self.bridge.activity
        if activity is not None and activity[1]:
            self.external_note.start()
        if self.external_note.isActive():
            return "external"
        if activity is None:
            return "idle"
        if self.bridge.active.state is TaskState.CANCEL_REQUESTED:
            return "cancelling"
        return "op."+ACTIVITY.get(activity[0],"read")

    def fit_location(self):
        """Show "group : page" when it fits in the top bar, only the page name when it does not.

        A page name that is still too long ends with an ellipsis; the tooltip has it all."""
        full,label=getattr(self,"_location",("",""))
        room=max(190,min(340,190+(self.width()-800)//3))     # 190 in the narrowest window
        need=lambda text:self.current.fontMetrics().horizontalAdvance(text)+LOCATION_ROOM
        text=full if need(full)<=room else label
        if need(text)>room:
            text=self.current.fontMetrics().elidedText(label,Qt.TextElideMode.ElideRight,room-LOCATION_ROOM)
        self.current.setText(text)
        self.current.setAccessibleName(full)
        self.current.setFixedWidth(min(room,max(190,need(text))))

    def update_sidebar(self):
        width=56 if self.state.collapsed else 240
        self.sidebar.setFixedWidth(width)
        self.logo.setFixedWidth(width)
        self.logo.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly if self.state.collapsed else Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        for group in self.groups:
            group.update_view()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,"sidebar"):
            self.state.set_width(event.size().width())
            self.fit_location()
            self.update_sidebar()

    def toggle_sidebar(self):
        self.state.toggle_manual()
        self.update_sidebar()

    def group_clicked(self,group):
        if not group.routes:
            self.open_route(group.group_id)
        elif self.state.collapsed:
            route=next((r for r in group.routes if r.support is RouteSupport.READY),None)
            if route is not None:self.open_route(route.route_id)
            else:self.notice.setText(self.reason(self.state.service.route(group.group_id).support))
        else:
            self.state.toggle_group(group.group_id)
            self.update_sidebar()

    def build_group_menu(self,group):
        """Expose existing V1 routes in collapsed mode without bypassing resolution."""
        menu=QMenu(self)
        menu.setToolTipsVisible(True)
        menu.setTitle(self.route_label(group))
        for route in group.routes:
            action=menu.addAction(self.route_label(route).replace("&","&&"))
            action.setData(route.route_id)
            action.setEnabled(route.support is RouteSupport.READY)
            if route.support is not RouteSupport.READY:action.setToolTip(self.reason(route.support))
            action.triggered.connect(lambda checked=False,key=route.route_id:self.open_route(key))
        return menu

    def hover_enter(self,key):
        pass  # FA-08: navigation expands on explicit clicks only.

    def hover_leave(self,key):
        pass

    def open_hero_record(self,ref,index_revision):
        resolution=self.state.service.resolve_record(ref,"hero.viewer")
        if not resolution.supported or self.hero_viewer_panel is None or not self.bridge.accepting:
            return resolution
        result=self.open_route("hero.viewer")
        if result.supported:
            self.hero_viewer_panel.open_exact(ref,index_revision)
        return result

    def open_search_hit(self,hit,index_revision):
        """Open one search result in the screen made for it; None when there is no such screen."""
        ref=hit.record_ref
        if ref.entity_type=="hero_class" and ref.record_revision is not None and self.hero_viewer_panel is not None:
            return self.open_hero_record(ref,index_revision)
        if ref.entity_type=="combat_skill" and "codex" in self.module_panels:
            folders=hit.file_ref.path.split("/")
            if "heroes" in folders[:-2]:
                hero=folders[folders.index("heroes")+1]
                return self.open_address(record_address("skill",f"hero:{hero}:{ref.data_id}",ref.source_id))
        if ref.entity_type in CATEGORY_BY_ENTITY and self.catalog_panel is not None:
            return self.open_address(record_address(CATEGORY_BY_ENTITY[ref.entity_type].category_id,ref.data_id,ref.source_id))
        return None

    def open_build_viewer(self,snapshot):
        from dd_viewer.shared.models.hero_build import BuildSnapshot
        if (not isinstance(snapshot,BuildSnapshot) or self.hero_build_panel is None or
            self.hero_build_panel.snapshot!=snapshot or self.hero_build_panel.stale or
            not self.hero_build_panel.send_viewer.isEnabled() or self.hero_viewer_panel is None or
            not self.bridge.accepting or self.hero_viewer_panel.task_id is not None):
            return RouteResolution("hero.viewer",False,"build_handoff_unavailable")
        resolution=self.state.service.resolve_record(snapshot.hero_ref,"hero.viewer")
        if not resolution.supported:return resolution
        result=self.open_route("hero.viewer")
        if result.supported:self.hero_viewer_panel.open_exact(snapshot.hero_ref,snapshot.index_revision,build=snapshot)
        return result

    def open_hero_skin(self,ref,index_revision,names=()):
        resolution=self.state.service.resolve_record(ref,"hero.skin")
        if not resolution.supported:return resolution
        if self.hero_skin_panel is None or not self.bridge.accepting or self.hero_skin_panel.task_id is not None:
            return RouteResolution("hero.skin",False,"skin_unavailable")
        result=self.open_route("hero.skin")
        if result.supported:self.hero_skin_panel.open_exact(ref,index_revision,names)
        return result

    def open_hero_codex(self,ref,index_revision):
        resolution=self.state.service.resolve_record(ref,"hero.codex")
        if not resolution.supported:return resolution
        if self.hero_codex_panel is None or not self.bridge.accepting or self.hero_codex_panel.task_id is not None:
            return RouteResolution("hero.codex",False,"codex_unavailable")
        result=self.open_route("hero.codex")
        if result.supported:self.hero_codex_panel.open_exact(ref,index_revision)
        return result

    def open_comic_settings(self,relations=False):
        codex=self.hero_codex_panel
        if (self.state.active_route!="hero.codex" or codex is None or codex.snapshot is None or codex.stale
            or not (codex.registered_manage if relations else codex.comic_manage).isEnabled() or self.hero_comic_settings_panel is None or not self.bridge.accepting):
            return RouteResolution("hero.settings",False,"comic_context_unavailable")
        ref,revision=codex.snapshot.hero_ref,codex.snapshot.index_revision
        result=self.open_route("hero.settings")
        if result.supported:
            self.hero_comic_settings_panel.accept_context(ref,revision)
            self.hero_comic_settings_panel.sections.setCurrentIndex(1 if relations else 0)
        return result

    def open_hero_build(self,ref,index_revision):
        resolution=self.state.service.resolve_record(ref,"hero.build")
        if not resolution.supported or self.hero_build_panel is None or not self.bridge.accepting:return resolution
        result=self.open_route("hero.build")
        if result.supported:self.hero_build_panel.open_exact(ref,index_revision)
        return result

    def open_route(self,key):
        moved=self.state.service.moved(key)
        if moved is not None:
            return self.open_address(moved)
        if self.hero_viewer_panel is not None and self.hero_viewer_panel.copy_dialog is not None:
            return RouteResolution(key,False,'hero_copy_dialog_open')
        if self.state.active_route=='settings' and key!='settings' and self.preference_panel is not None and self.state.service.resolve_menu(key).supported:
            if not self.preference_panel.can_leave():
                return RouteResolution(key,False,'settings_dirty')
        previous=self.state.active_route
        context=self.hero_list_panel.capture_return_context() if previous=='hero.list' and self.hero_list_panel is not None else (self.read_panel.capture_return_context() if self.read_panel is not None else None)
        result=self.state.navigate(key,context)
        if result.supported:
            if self.read_panel is not None and previous!=self.state.active_route:
                self.read_panel.route_changed()
            owner=self.module_for_route(key)
            if owner is not None and hasattr(self.module_panels[owner.module_id],"route_opened"):
                self.module_panels[owner.module_id].route_opened()
            self.retranslate()
            self.notice.clear()
        else:
            route=self.state.service.route(key)
            self.notice.setText((self.route_label(route)+": "+self.reason(route.support)) if route else
                self.ui("label.unknown_menu"))
        self.update_history_buttons()
        return result

    def sources_changed(self):
        """Sources were added, read, moved or removed: lists already shown are asked for again when they are opened."""
        if self.hero_list_panel is not None:
            self.hero_list_panel.invalidate()
        for panel in (self.catalog_panel,*self.module_panels.values()):
            forget=getattr(panel,"sources_changed",None)
            if forget is not None:
                forget()

    def current_address(self):
        return Address(self.page_route())

    def open_address(self,text):
        """Single entry point for shortcuts and, later, API/MCP callers. Menu routes only for now."""
        try:
            address=parse_address(text)
        except AddressError as error:
            self.notice.setText(self.ui("alpha.address.invalid"))
            return RouteResolution(None,False,"invalid_address:"+error.reason)
        moved=self.state.service.moved(address.route_id)
        if moved is not None:
            place=parse_address(moved)
            address=Address(place.route_id,tuple({**dict(address.params),**dict(place.params)}.items()))
        if address.route_id==QUICK_ROUTE:
            if set(k for k,_ in address.params)-{"query"}:
                self.notice.setText(self.ui("alpha.address.unsupported"))
                return RouteResolution(QUICK_ROUTE,False,"address_params_not_supported")
            self.show_quick_lookup(address.param("query"))
            return RouteResolution(QUICK_ROUTE,True)
        if address.route_id=='hero.settings' and address.params and self.hero_template_panel is not None:
            # dd1://hero.settings?new=hero[&id=..&base=..] opens "new hero" and only fills the form.
            names={k for k,_ in address.params}
            if dict(address.params).get("new")!="hero" or not names<={"new","id","base"}:
                return RouteResolution(address.route_id,False,"address_params_not_supported")
            result=self.open_route(address.route_id)
            if result.supported:
                self.hero_template_panel.open_params(address.params)
            return result
        if address.route_id=='hero.list' and address.params and self.hero_list_panel is not None:
            # dd1://hero.list?q=<text> opens the hero list filtered by name or ID.
            if {k for k,_ in address.params}!={"q"}:
                self.notice.setText(self.ui("alpha.address.unsupported"))
                return RouteResolution(address.route_id,False,"address_params_not_supported")
            result=self.open_route(address.route_id)
            if result.supported:
                self.hero_list_panel.open_params(address.route_id,address.params)
            return result
        owner=self.module_for_route(address.route_id)
        if owner is not None:
            # Screen-module route: the module declares which address parameters it accepts.
            if address.params:
                if not set(k for k,_ in address.params)<=set(owner.address_params) or not hasattr(self.module_panels[owner.module_id],"open_params"):
                    self.notice.setText(self.ui("alpha.address.unsupported"))
                    return RouteResolution(address.route_id,False,"address_params_not_supported")
            result=self.open_route(address.route_id)
            if result.supported and address.params:
                self.module_panels[owner.module_id].open_params(address.route_id,address.params)
            return result
        if address.params and self.catalog_panel is not None:
            from dd_viewer.shared.models.catalog import CATEGORY_BY_ROUTE
            if address.route_id in CATEGORY_BY_ROUTE and set(k for k,_ in address.params)<={"id","q","source"}:
                # Catalog record/search address: the catalog resolves ?id= to exact records itself.
                result=self.open_route(address.route_id)
                if result.supported:
                    self.catalog_panel.open_params(address.route_id,address.params)
                return result
        if address.params:
            # Record parameters need exact RecordRef resolution; never guessed from text.
            self.notice.setText(self.ui("alpha.address.unsupported"))
            return RouteResolution(address.route_id,False,"address_params_not_supported")
        return self.open_route(address.route_id)

    def show_quick_lookup(self,query=None):
        """SCN-QUICK: open the read-only quick lookup window (optionally with a query)."""
        if self.quick_window is None:
            self.quick_window=QuickLookupWindow(self,self.bridge,self.ui_layout)
            self.quick_window.setPalette(self.palette())
            self.quick_window.setStyleSheet(self.styleSheet())
        self.quick_window.present()
        if isinstance(query,str) and query.strip():
            self.quick_window.search_for(query.strip())
        return self.quick_window

    def show_shortcuts(self):
        if self.shortcut_dialog is None:
            self.shortcut_dialog=ShortcutDialog(self,self.shortcut_board)
        self.shortcut_dialog.render()
        self.shortcut_dialog.show()
        self.shortcut_dialog.raise_()
        self.shortcut_dialog.filter.setFocus()

    def update_history_buttons(self):
        self.back_button.setEnabled(bool(self.state.history))
        self.forward_button.setEnabled(bool(self.state.forward_history))

    def go_back(self):
        if self.hero_viewer_panel is not None and self.hero_viewer_panel.copy_dialog is not None:
            return
        if self.state.active_route=='settings' and self.state.history and self.preference_panel is not None and not self.preference_panel.can_leave():
            return
        if self.state.back():
            if self.read_panel is not None:
                self.read_panel.route_changed()
            self.retranslate()
            self.notice.clear()
            if self.read_panel is not None:
                self.read_panel.restore_return_context(self.state.restored_context)
            if self.hero_list_panel is not None and self.state.active_route=='hero.list':
                self.hero_list_panel.restore_return_context(self.state.restored_context)
        self.update_history_buttons()

    def go_forward(self):
        if self.hero_viewer_panel is not None and self.hero_viewer_panel.copy_dialog is not None:
            return
        if self.state.active_route=='settings' and self.state.forward_history and self.preference_panel is not None and not self.preference_panel.can_leave():
            return
        if self.state.forward():
            if self.read_panel is not None:
                self.read_panel.route_changed()
            self.retranslate()
            self.notice.clear()
        self.update_history_buttons()


    def closeEvent(self,event):
        if self.hero_viewer_panel is not None and self.hero_viewer_panel.copy_dialog is not None:
            event.ignore()
            return
        if self.preference_panel is not None and not self.preference_panel.can_leave():
            event.ignore()
            return
        if self.workspace_page is not None and not self.bridge.busy and not self.workspace_page.can_close():
            event.ignore()
            return
        if self.bridge is not None and not self.bridge.busy and self.read_panel is not None:
            self.read_panel.timer.stop()
            self.read_panel.pending_search=False
        if self.read_panel is not None and self.read_panel.stop_starting(self.close):
            self.notice.setText(self.ui("status.cancel_requested_waiting_for_safe_boundary"))
            event.ignore()               # closes by itself as soon as the reading has stopped
            return
        if self.bridge is not None and not self.bridge.shutdown():
            self.notice.setText(self.ui("label.task_running_finish_or_cancel_before_closing"))
            event.ignore()
            return
        if self.quick_window is not None:
            self.quick_window.close()
        super().closeEvent(event)
