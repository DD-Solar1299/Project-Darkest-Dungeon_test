"""P01 AppShell functional first slice, using shared navigation contract only."""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QColor,QIcon,QPainter,QPen,QPixmap,QPolygonF
from PySide6.QtCore import QPointF,QRectF
from PySide6.QtWidgets import (QMenu,QMainWindow,QWidget,QHBoxLayout,QVBoxLayout,QLabel,QToolButton,
    QLineEdit,QComboBox,QScrollArea,QFrame,QSizePolicy,QStyle)
from dd_viewer.frontend.components.primitives import IntentToolButton,SelectField,ScrollContainer,SummaryCard,label as plain_label,CommittedSearchInput
from dd_viewer.frontend.components.state import count_text
from dd_viewer.frontend.app.navigation_state import NavigationState
from dd_viewer.shared.models.navigation import RouteSupport,RouteResolution
from dd_viewer.frontend.app.read_panel import ReadPanel
from dd_viewer.frontend.app.workspace_page import WorkspacePage
from dd_viewer.frontend.components.theme import stylesheet
from dd_viewer.frontend.app.preferences_panel import PreferencesPanel
from dd_viewer.frontend.app.diagnostics_panel import DiagnosticsPanel,STATE_LABELS
from dd_viewer.shared.models.preferences import FavoriteKind,FavoriteTarget,SettingsPatch
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.address import Address,AddressError,parse_address
from dd_viewer.frontend.app.shortcut_panel import ShortcutBoard,ShortcutDialog


def _icon(key):
    # Original simple vector symbols, not extracted Figma/game assets.
    pix=QPixmap(24,24)
    pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor("#b0b7c5"),1.8,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
    def line(x,y,a,b): p.drawLine(QPointF(x,y),QPointF(a,b))
    def poly(points): p.drawPolyline(QPolygonF([QPointF(x,y) for x,y in points]))
    if key=="folder":
        poly([(3,19),(3,5),(10,5),(12,8),(21,8),(21,19),(3,19)])
    elif key=="star":
        poly([(12,3),(15,9),(21,10),(17,15),(18,21),(12,18),(6,21),(7,15),(3,10),(9,9),(12,3)])
    elif key=="shield":
        poly([(4,5),(12,2),(20,5),(20,13),(16,19),(12,22),(8,19),(4,13),(4,5)])
    elif key=="skull":
        p.drawEllipse(QRectF(4,3,16,15));p.drawEllipse(QRectF(7,8,3,3));p.drawEllipse(QRectF(14,8,3,3))
        poly([(8,16),(8,21),(16,21),(16,16)]);line(12,17,12,21)
    elif key=="box":
        poly([(3,7),(12,3),(21,7),(21,17),(12,21),(3,17),(3,7),(12,11),(21,7)]);line(12,11,12,21)
    elif key=="map":
        poly([(3,5),(9,3),(15,6),(21,4),(21,19),(15,21),(9,18),(3,20),(3,5)]);line(9,3,9,18);line(15,6,15,21)
    elif key=="home":
        poly([(2,11),(12,3),(22,11),(19,11),(19,21),(5,21),(5,11),(2,11)]);poly([(10,21),(10,15),(14,15),(14,21)])
    elif key=="book":
        poly([(3,4),(9,4),(12,7),(15,4),(21,4),(21,19),(15,19),(12,22),(9,19),(3,19),(3,4)]);line(12,7,12,22)
    else:
        poly([(4,21),(2,19),(12,9),(12,5),(17,2),(16,7),(21,6),(18,11),(14,12),(4,21)])
    p.end()
    return QIcon(pix)


class GroupWidget(QFrame):
    def __init__(self,shell,group):
        super().__init__()
        self.shell,self.group=shell,group
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        self.button=QToolButton()
        self.button.setObjectName("group_"+group.group_id)
        self.button.setIcon(_icon(group.icon_key))
        self.button.setFixedHeight(36)
        self.button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.button.clicked.connect(lambda: shell.group_clicked(group))
        layout.addWidget(self.button)
        self.sub=QWidget()
        children=QVBoxLayout(self.sub)
        children.setContentsMargins(18,0,0,0)
        children.setSpacing(0)
        self.items=[]
        for route in group.routes:
            button=QToolButton()
            button.setObjectName("route_"+route.route_id)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            button.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
            button.setFixedHeight(32)
            button.clicked.connect(lambda checked=False,r=route: shell.open_route(r.route_id))
            children.addWidget(button)
            self.items.append((route,button))
        layout.addWidget(self.sub)
        self.enter_timer=QTimer(self)
        self.enter_timer.setSingleShot(True)
        self.enter_timer.timeout.connect(lambda: shell.hover_enter(group.group_id))
        self.leave_timer=QTimer(self)
        self.leave_timer.setSingleShot(True)
        self.leave_timer.timeout.connect(lambda: shell.hover_leave(group.group_id))

    def enterEvent(self,event):
        self.leave_timer.stop()
        if self.group.routes and not self.shell.state.collapsed:
            self.enter_timer.start(200)
        super().enterEvent(event)

    def leaveEvent(self,event):
        self.enter_timer.stop()
        self.leave_timer.start(150)
        super().leaveEvent(event)

    def update_view(self):
        state=self.shell.state
        name=self.group.label(self.shell.language)
        self.button.setText("" if state.collapsed else name)
        self.button.setAccessibleName(name)
        self.button.setToolTip(name)
        self.button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly if state.collapsed else Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.sub.setVisible(bool(self.group.routes) and state.expanded(self.group.group_id))
        for route,button in self.items:
            label=route.label(self.shell.language)
            button.setText(label)
            button.setAccessibleName(label)
            # Deferred routes remain visible but cannot open V2 screens.
            button.setEnabled(route.support is not RouteSupport.DEFERRED)
            button.setToolTip(label if route.support is RouteSupport.READY else self.shell.reason(route.support))


class AppShell(QMainWindow):
    def __init__(self,navigation,version,bridge=None,*,favorites=None,settings_service=None):
        super().__init__()
        self.state=NavigationState(navigation)
        self.favorites=favorites
        self.settings_service=settings_service
        self.preference_panel=None
        self.diagnostic_panel=None
        self.applied_settings=settings_service.get().data if settings_service is not None else None
        self.language=self.applied_settings.ui_language if self.applied_settings else "koreana"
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
        top.setContentsMargins(8,4,8,4)
        self.logo=self._button("DD Viewer",lambda:self.open_route("home"))
        self.shortcut_board=ShortcutBoard()
        self.shortcut_dialog=None
        self.shortcut_button=self._button("+",self.show_shortcuts)
        self.shortcut_button.setObjectName("shortcutButton")
        self.current=plain_label(wrap=False)
        self.current.setMaximumWidth(135)
        self.search=CommittedSearchInput()
        self.search.setEnabled(bridge is not None)
        self.search.setMaxLength(256)
        self.lang=SelectField()
        self.lang.addItem("한국어","koreana")
        self.lang.addItem("English","english")
        self.lang.setCurrentIndex(self.lang.findData(self.language))
        self.lang.currentIndexChanged.connect(self.change_language)
        self.favorite=self._button("☆",self.toggle_page_favorite)
        self.favorite.setEnabled(favorites is not None)
        self.settings=self._button("⚙",lambda:self.open_route("settings"))
        self.exit=self._button("×",self.close)
        for widget in (self.logo,self.shortcut_button,self.current):
            top.addWidget(widget)
        top.addWidget(self.search,1)
        if self.settings_service is not None:
            self.history_button=self._button('▾',self.show_history)
            top.addWidget(self.history_button)
        for widget in (self.lang,self.favorite,self.settings,self.exit):
            top.addWidget(widget)
        root.addWidget(self.toolbar)
        body=QHBoxLayout()
        body.setSpacing(0)
        self.sidebar=QFrame()
        self.sidebar.setObjectName("sidebar")
        side=QVBoxLayout(self.sidebar)
        side.setContentsMargins(4,4,4,4)
        self.hamburger=self._button("☰",self.toggle_sidebar)
        side.addWidget(self.hamburger)
        self.scroll=ScrollContainer(vertical_only=True)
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
        main_scroll=ScrollContainer()
        page=QWidget()
        self.page_layout=QVBoxLayout(page)
        self.page_layout.setContentsMargins(24,24,24,24)
        self.page_title=plain_label()
        self.page_title.setObjectName("pageTitle")
        self.page_title.setWordWrap(True)
        self.camp=plain_label()
        self.camp.setObjectName("camp")
        self.camp.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camp.setWordWrap(True)
        self.camp.setMinimumHeight(160)
        self.summary=plain_label()
        self.summary.setWordWrap(True)
        self.notice=plain_label()
        self.notice.setWordWrap(True)
        self.notice.setObjectName("notice")
        self.home_card=SummaryCard(self.camp,self.summary)
        for w in (self.page_title,self.home_card,self.notice):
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
        self.page_layout.addStretch()
        main_scroll.setWidget(page)
        body.addWidget(main_scroll,1)
        root.addLayout(body,1)
        self.bottom=QFrame()
        self.bottom.setObjectName("statusbar")
        self.bottom.setFixedHeight(36)
        status=QHBoxLayout(self.bottom)
        status.setContentsMargins(8,0,8,0)
        self.labels=[plain_label(wrap=False) for _ in range(5)]
        if self.diagnostic_panel is not None:
            self.labels[0]=self._button(self.version,lambda:self.open_diagnostics(0))
            self.labels[4]=self._button('',lambda:self.open_diagnostics(1))
        for i,label in enumerate(self.labels):
            status.addWidget(label)
            if i==1 and self.read_panel is not None:
                self.scope_button=self._button('▾',self.read_panel.choose_scope)
                status.addWidget(self.scope_button)
        if self.diagnostic_panel is not None:
            self.task_button=self._button('',lambda:self.open_diagnostics(3))
            status.addWidget(self.task_button)
            self.bridge.diagnostics_changed.connect(self.update_diagnostics)
            self.bridge.event.connect(self.update_diagnostics)
        status.addStretch()
        self.back_button=self._button("←",self.go_back)
        status.addWidget(self.back_button)
        self.forward_button=self._button("→",self.go_forward)
        status.addWidget(self.forward_button)
        root.addWidget(self.bottom)
        self._system_dark=self.palette().window().color().lightness()<128
        self.preview_theme(self.applied_settings.theme if self.applied_settings else "dark")
        self.resize(1280,800)
        self.retranslate()
        self.update_sidebar()

    def _button(self,text,slot):
        return IntentToolButton(text,slot)

    def tr_pair(self,ko,en):
        return ko if self.language=="koreana" else en

    def reason(self,support):
        return self.tr_pair("V2 예정 — 현재 미지원","V2 — unsupported in V1") if support is RouteSupport.DEFERRED else self.tr_pair("기능 구현 대기","Implementation pending")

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
            self.update_sidebar()
            if self.read_panel is not None:
                self.read_panel.search_changed()

    def _sync_language(self):
        self.lang.blockSignals(True)
        self.lang.setCurrentIndex(self.lang.findData(self.language))
        self.lang.blockSignals(False)

    def preview_theme(self,theme):
        if hasattr(self,"_system_dark"):
            self.setStyleSheet(stylesheet(theme,system_dark=self._system_dark))

    def install_settings(self,snapshot):
        previous=self.applied_settings
        self.applied_settings=snapshot
        self.language=snapshot.ui_language
        self._sync_language()
        self.preview_theme(snapshot.theme)
        if self.preference_panel is not None:
            self.preference_panel.load_settings(snapshot)
        self.retranslate()
        self.update_sidebar()
        if self.read_panel is not None and (previous is None or
            (previous.ui_language,previous.game_language,previous.search_mode)!=(snapshot.ui_language,snapshot.game_language,snapshot.search_mode)):
            self.read_panel.search_changed()

    def page_target(self):
        key=self.state.active_route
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
        self.favorite.setText("★" if self.is_favorite(target) else "☆")
        if self.preference_panel is not None:
            self.preference_panel.render_favorites()
        if self.read_panel is not None:
            self.read_panel.update_record_favorite()
        if self.hero_list_panel is not None:
            self.hero_list_panel.preference_changed()

    def show_history(self):
        if self.settings_service is None or self.read_panel is None:
            return
        menu=QMenu(self)
        for text in self.settings_service.history().data:
            action=menu.addAction(text)
            action.triggered.connect(lambda checked=False,value=text:self.use_history(value))
        if not menu.actions():
            menu.addAction(self.tr_pair("최근 검색 없음","No recent searches")).setEnabled(False)
        menu.exec(self.history_button.mapToGlobal(self.history_button.rect().bottomLeft()))

    def use_history(self,text):
        self.search.setText(text)
        if self.read_panel is not None:
            self.read_panel.enter_search()

    def retranslate(self):
        t=self.tr_pair
        route=self.state.service.route(self.state.active_route)
        group=self.state.service.route(route.group_id) if route and route.group_id else None
        label=route.label(self.language) if route else t("홈","Home")
        self.current.setText(group.label(self.language)+" : "+label if group else label)
        self.current.setToolTip(self.current.text())
        self.search.setPlaceholderText(t("통합검색","Global search") if self.bridge is not None else t("통합검색 — 연결 대기","Global search — pending"))
        self.search.setAccessibleName(t("통합검색","Global search"))
        for b,ko,en in ((self.logo,"홈","Home"),(self.favorite,"페이지 즐겨찾기","Page favorite"),
                       (self.settings,"설정","Settings"),(self.exit,"종료","Exit"),(self.hamburger,"사이드바 접기/펼치기","Toggle sidebar"),
                       (self.back_button,"뒤로","Back"),(self.forward_button,"앞으로","Forward"),
                       (self.shortcut_button,"바로가기","Shortcuts")):
            b.setToolTip(t(ko,en));b.setAccessibleName(t(ko,en))
        self.lang.setAccessibleName(t("UI 언어","UI language"))
        self.page_title.setText(label)
        self.home_card.setVisible(self.state.active_route=="home")
        self.camp.setVisible(self.state.active_route=="home")
        self.summary.setVisible(self.state.active_route=="home")
        self.camp.setText(t("야영지 이미지 미제공","Camp image not supplied"))
        self.update_home_sources()
        self.notice.clear()
        values=(self.version,t("출처: 미조회","Sources: unknown"),t("레코드: —","Records: —"),
                t("읽기 전용","READ ONLY"),t("진단: —","Diagnostics: —"))
        for label,value in zip(self.labels,values):
            label.setText(value)
        self.update_history_buttons()
        if self.shortcut_dialog is not None:
            self.shortcut_dialog.render()
        if self.preference_panel is not None:
            self.preference_panel.translate()
            self.preference_panel.show_route(self.state.active_route)
            self.history_button.setToolTip(t("최근 검색 (세션)","Recent searches (session)"))
            self.history_button.setAccessibleName(t("최근 검색","Recent searches"))
        if self.read_panel is not None:
            self.scope_button.setToolTip(t("출처 선택","Select sources"))
            self.scope_button.setAccessibleName(t("출처 선택","Select sources"))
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
        self.update_favorites()
        if self.diagnostic_panel is not None:
            self.diagnostic_panel.translate()
            self.show_diagnostics_section()
            self.update_diagnostics()

    def update_home_sources(self):
        t=self.tr_pair
        panel=self.read_panel
        if panel is None or not panel.rows_observed:
            source=t("출처 미조회","Sources not queried")
        else:
            ready=sum(row.scan_state=="READY" for row in panel.rows)
            selected=sum(row.ref.source_type in panel.selected_types for row in panel.rows)
            source=t(f"세션 등록 출처 {len(panel.rows)} · 검증 갱신 완료 {ready} · 선택 범위 {selected}",
                f"Session sources {len(panel.rows)} · verified refresh ready {ready} · selected {selected}")
        self.summary.setText(t(f"프로그램 {self.version} · 게임 버전 미확인\n{source}\n모드/Workspace 완료 집계 미확인",
            f"Application {self.version} · Game version unknown\n{source}\nMod/Workspace completion counts unknown"))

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
        label=self.tr_pair("미해결 오류: "+count,"Unresolved: "+count)
        self.labels[4].setText(label)
        self.labels[4].setAccessibleName(label)
        self.labels[4].setToolTip(self.tr_pair("미해결 오류 목록","Unresolved issues"))
        self.labels[0].setToolTip(self.tr_pair("프로그램 정보","Program information"))
        self.labels[0].setAccessibleName(self.tr_pair("프로그램 정보","Program information"))
        task=self.bridge.active
        state=self.tr_pair(*STATE_LABELS[task.state.value]) if task is not None else self.tr_pair("대기","Idle")
        self.task_button.setText(self.tr_pair("작업: ","Task: ")+state)
        self.task_button.setAccessibleName(self.task_button.text())
        self.task_button.setToolTip(self.tr_pair("작업 이력 및 취소","Task history and cancel"))

    def update_sidebar(self):
        self.sidebar.setFixedWidth(56 if self.state.collapsed else 240)
        for group in self.groups:
            group.update_view()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,"sidebar"):
            self.state.set_width(event.size().width())
            self.update_sidebar()

    def toggle_sidebar(self):
        self.state.toggle_manual()
        self.update_sidebar()

    def group_clicked(self,group):
        if self.state.collapsed or not group.routes:
            self.open_route(group.group_id)
        else:
            self.state.toggle_group(group.group_id)
            self.update_sidebar()

    def hover_enter(self,key):
        self.state.enter(key)
        self.update_sidebar()

    def hover_leave(self,key):
        self.state.leave(key)
        self.update_sidebar()

    def open_hero_record(self,ref,index_revision):
        resolution=self.state.service.resolve_record(ref,"hero.viewer")
        if not resolution.supported or self.hero_viewer_panel is None or not self.bridge.accepting:
            return resolution
        result=self.open_route("hero.viewer")
        if result.supported:
            self.hero_viewer_panel.open_exact(ref,index_revision)
        return result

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
            self.retranslate()
            self.notice.clear()
        else:
            route=self.state.service.route(key)
            self.notice.setText((route.label(self.language)+": "+self.reason(route.support)) if route else
                self.tr_pair("알 수 없는 메뉴","Unknown menu"))
        self.update_history_buttons()
        return result

    def current_address(self):
        return Address(self.state.active_route)

    def open_address(self,text):
        """Single entry point for shortcuts and, later, API/MCP callers. Menu routes only for now."""
        try:
            address=parse_address(text)
        except AddressError as error:
            self.notice.setText(self.tr_pair("잘못된 주소","Invalid address"))
            return RouteResolution(None,False,"invalid_address:"+error.reason)
        if address.params:
            # Record parameters need exact RecordRef resolution; never guessed from text.
            self.notice.setText(self.tr_pair("이 주소 형식은 아직 지원하지 않습니다","This address form is not supported yet"))
            return RouteResolution(address.route_id,False,"address_params_not_supported")
        return self.open_route(address.route_id)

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
        if self.bridge is not None and not self.bridge.shutdown():
            self.notice.setText(self.tr_pair("작업 진행 중 — 완료 또는 취소 후 종료","Task running — finish or cancel before closing"))
            event.ignore()
            return
        super().closeEvent(event)
