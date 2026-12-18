"""P01 preferences UI. Pure session services, no disk access or data lookup."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QPushButton,
    QTabBar,QLineEdit,QListWidget,QListWidgetItem,QCheckBox,QMessageBox)
from dd_viewer.shared.models.preferences import FavoriteKind,SettingsPatch,SETTINGS_SECTIONS,SETTINGS_FIELDS
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.navigation import RouteSupport


class PreferencesPanel(QWidget):
    def __init__(self,shell,favorites,settings):
        super().__init__()
        self.shell,self.favorites,self.settings=shell,favorites,settings
        self.active=settings.get().data
        self.section_id="CFG-02"
        self.route="home"
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.fav_box=QWidget()
        fav=QVBoxLayout(self.fav_box)
        fav.setContentsMargins(0,0,0,0)
        self.tabs=QTabBar()
        for value in ("All","Menu","Record"):
            self.tabs.addTab(value)
        self.tabs.currentChanged.connect(self.render_favorites)
        self.filter=QLineEdit()
        self.filter.setClearButtonEnabled(True)
        self.filter.textChanged.connect(self.render_favorites)
        self.favorite_list=QListWidget()
        self.favorite_list.setMinimumHeight(150)
        self.favorite_list.itemActivated.connect(lambda *_:self.open_favorite())
        self.favorite_list.currentItemChanged.connect(lambda *_:self.update_favorite_buttons())
        self.favorite_note=QLabel()
        self.favorite_note.setWordWrap(True)
        self.favorite_note.setTextFormat(Qt.TextFormat.PlainText)
        self.open_button=QPushButton()
        self.open_button.clicked.connect(self.open_favorite)
        self.remove_button=QPushButton()
        self.remove_button.clicked.connect(self.remove_favorite)
        for w in (self.tabs,self.filter,self.favorite_list,self.favorite_note):
            fav.addWidget(w)
        buttons=QHBoxLayout()
        buttons.addWidget(self.open_button)
        buttons.addWidget(self.remove_button)
        fav.addLayout(buttons)
        root.addWidget(self.fav_box)
        self.settings_box=QWidget()
        box=QVBoxLayout(self.settings_box)
        box.setContentsMargins(0,0,0,0)
        self.volatile_note=QLabel()
        self.volatile_note.setWordWrap(True)
        self.sections=QComboBox()
        for key,ko,en in SETTINGS_SECTIONS:
            self.sections.addItem(ko,key)
        self.sections.setCurrentIndex(1)
        self.sections.currentIndexChanged.connect(self.change_section)
        self.forms={}
        self.controls={}
        self.field_labels={}
        self.field_options={}
        for section,fields in SETTINGS_FIELDS.items():
            form=QWidget()
            layout=QVBoxLayout(form)
            layout.setContentsMargins(0,0,0,0)
            self.forms[section]=form
            for field in fields:
                label=QLabel()
                self.field_labels[field]=label
                layout.addWidget(label)
                if field=="history_enabled":
                    control=QCheckBox()
                    control.toggled.connect(self.draft_changed)
                else:
                    control=QComboBox()
                    options={
                        "theme":(("dark","어두움","Dark"),("light","밝음","Light"),("system","시스템","System")),
                        "ui_language":(("koreana","한국어","Korean"),("english","English","English")),
                        "game_language":(("koreana","한국어","Korean"),("english","English","English")),
                        "search_mode":(("auto","자동 검색","Automatic"),("enter","Enter 검색","Enter only")),
                    }[field]
                    self.field_options[field]=options
                    for value,ko,en in options:
                        control.addItem(ko,value)
                    control.currentIndexChanged.connect(self.draft_changed)
                self.controls[field]=control
                layout.addWidget(control)
        self.history_list=QListWidget()
        self.history_list.setMaximumHeight(120)
        self.history_list.itemActivated.connect(lambda item:self.shell.use_history(item.text()))
        self.history_remove=QPushButton()
        self.history_remove.clicked.connect(self.remove_history)
        self.history_clear=QPushButton()
        self.history_clear.clicked.connect(self.clear_history)
        history_layout=self.forms["CFG-04"].layout()
        for w in (self.history_list,self.history_remove,self.history_clear):
            history_layout.addWidget(w)
        self.pending=QLabel()
        self.pending.setWordWrap(True)
        self.status=QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.apply_button=QPushButton()
        self.apply_button.clicked.connect(self.apply_draft)
        self.cancel_button=QPushButton()
        self.cancel_button.clicked.connect(self.discard_draft)
        self.reset_button=QPushButton()
        self.reset_button.clicked.connect(lambda:self.reset(self.section_id))
        self.reset_all_button=QPushButton()
        self.reset_all_button.clicked.connect(lambda:self.reset("ALL"))
        box.addWidget(self.volatile_note)
        box.addWidget(self.sections)
        for form in self.forms.values():
            box.addWidget(form)
        box.addWidget(self.pending)
        box.addWidget(self.status)
        bottom=QHBoxLayout()
        for w in (self.reset_button,self.reset_all_button,self.cancel_button,self.apply_button):
            bottom.addWidget(w)
        box.addLayout(bottom)
        root.addWidget(self.settings_box)
        self.load_settings(self.active)
        self.translate()
        self.show_route("home")

    def t(self,ko,en):
        return self.shell.tr_pair(ko,en)

    def translate(self):
        t=self.t
        for i,pair in enumerate((("전체","All"),("메뉴·화면","Menus"),("개별 데이터","Records"))):
            self.tabs.setTabText(i,t(*pair))
        self.filter.setPlaceholderText(t("즐겨찾기 목록 필터","Filter favorites"))
        self.volatile_note.setText(t("세션 설정 · 종료 시 소실 · 지원 항목만 적용","Session preferences · cleared on exit · supported fields only"))
        for i,(key,ko,en) in enumerate(SETTINGS_SECTIONS):
            self.sections.setItemText(i,key+" "+t(ko,en))
        labels={"theme":("테마 (즉시 미리보기)","Theme (live preview)"),
            "ui_language":("UI 언어","UI language"),"game_language":("게임 데이터 조회 언어","Game query language"),
            "search_mode":("검색 실행 방식","Search mode"),"history_enabled":("최근 검색 기록","Recent searches")}
        for field,pair in labels.items():
            self.field_labels[field].setText(t(*pair))
        self.controls["history_enabled"].setText(t("기록 사용 (최대 20개)","Enable history (max 20)"))
        for field,options in self.field_options.items():
            for i,(_,ko,en) in enumerate(options):
                self.controls[field].setItemText(i,t(ko,en))
        for w,ko,en in ((self.open_button,"열기","Open"),(self.remove_button,"등록 해제","Remove"),
            (self.apply_button,"적용","Apply"),(self.cancel_button,"취소","Cancel"),
            (self.reset_button,"현재 분류 기본값","Reset section"),(self.reset_all_button,"지원 설정 전체 기본값","Reset supported settings"),
            (self.history_remove,"선택 기록 삭제","Remove selected history"),(self.history_clear,"전체 기록 삭제","Clear history")):
            w.setText(t(ko,en));w.setAccessibleName(t(ko,en))
        self.render_favorites()
        self.render_history()
        self.show_section()

    def show_route(self,route):
        self.route=route
        self.fav_box.setVisible(route=="favorites")
        self.settings_box.setVisible(route=="settings")
        self.setVisible(route in ("favorites","settings"))
        self.show_section()

    def change_section(self,*_):
        self.section_id=self.sections.currentData()
        self.show_section()
        if self.shell.read_panel is not None:
            self.shell.read_panel.show_route(self.shell.state.active_route)
        self.shell.show_diagnostics_section()

    def show_section(self):
        for key,form in self.forms.items():
            form.setVisible(key==self.section_id)
        if self.section_id=="CFG-02":
            message=self.t("경로 등록은 아래 별도 확인 절차로 처리돼. 설정 초기화로 원본/등록 정보를 삭제하지 않아.",
                "Paths use separate confirmation below. Settings reset never removes originals or registrations.")
        elif self.section_id=="CFG-07" and self.shell.diagnostic_panel is not None:
            message=self.t("세션 진단 · 영속 로그 및 파일 내보내기 미지원","Session diagnostics · persistent logs and file export unavailable")
        elif self.section_id=="CFG-09":
            message=self.t("MCP: OFF · 연결 기능 검증 대기","MCP: OFF · connection verification pending")
        elif self.section_id in self.forms:
            message=self.t("이 분류의 나머지 설정은 구현 대기","Other fields in this section are pending")
        else:
            message=self.t("이 분류는 구현 및 기술 검증 대기","This section awaits implementation and verification")
        self.pending.setText(message)
        self.reset_button.setEnabled(self.section_id in SETTINGS_FIELDS)
        self.update_draft_buttons()

    def load_settings(self,snapshot):
        self.active=snapshot
        for key,control in self.controls.items():
            control.blockSignals(True)
            value=getattr(snapshot,key)
            if isinstance(control,QCheckBox):
                control.setChecked(value)
            else:
                control.setCurrentIndex(control.findData(value))
            control.blockSignals(False)
        self.update_draft_buttons()

    def patch(self):
        values=[]
        for key,control in self.controls.items():
            value=control.isChecked() if isinstance(control,QCheckBox) else control.currentData()
            if value!=getattr(self.active,key):
                values.append((key,value))
        return SettingsPatch(self.active.revision,tuple(values))

    def update_draft_buttons(self):
        dirty=bool(self.patch().changes)
        self.apply_button.setEnabled(dirty)
        self.cancel_button.setEnabled(dirty)

    def draft_changed(self,*_):
        self.shell.preview_theme(self.controls["theme"].currentData())
        self.update_draft_buttons()

    def apply_draft(self):
        result=self.settings.apply(self.patch())
        if result.status is not ResultStatus.OK:
            self.status.setText(result.errors[0].message_key)
            return False
        self.shell.install_settings(result.data)
        self.status.setText(self.t("세션에 적용됨","Applied for this session"))
        return True

    def discard_draft(self):
        self.load_settings(self.settings.get().data)
        self.shell.preview_theme(self.active.theme)
        self.status.setText(self.t("변경 취소","Changes discarded"))

    def can_leave(self):
        if not self.patch().changes:
            return True
        choice=QMessageBox.question(self,self.t("미적용 설정","Unapplied settings"),
            self.t("변경을 적용할까?","Apply pending changes?"),
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No|QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if choice==QMessageBox.StandardButton.Yes:
            return self.apply_draft()
        if choice==QMessageBox.StandardButton.No:
            self.discard_draft()
            return True
        return False

    def confirm(self,message):
        return QMessageBox.question(self,self.t("확인","Confirm"),message,
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes

    def reset(self,section):
        if not self.confirm(self.t("지원 설정을 기본값으로 되돌릴까? 등록과 즐겨찾기는 유지돼.","Reset supported settings? Registrations and favorites are retained.")):
            return
        if self.patch().changes and not self.can_leave():
            return
        result=self.settings.reset(section,expected_revision=self.active.revision,confirmed=True)
        if result.status is ResultStatus.OK:
            self.shell.install_settings(result.data)
            self.status.setText(self.t("기본값 적용됨","Defaults applied"))
        else:
            self.status.setText(result.errors[0].message_key)

    def render_history(self):
        self.history_list.clear()
        self.history_list.addItems(list(self.settings.history().data))

    def remove_history(self):
        item=self.history_list.currentItem()
        if item is not None:
            result=self.settings.remove_history(item.text())
            if result.status is not ResultStatus.OK:
                self.status.setText(result.errors[0].message_key)
            self.render_history()

    def clear_history(self):
        if self.confirm(self.t("최근 검색 기록만 삭제할까?","Clear recent searches only?")):
            result=self.settings.clear_history(confirmed=True)
            if result.status is not ResultStatus.OK:
                self.status.setText(result.errors[0].message_key)
            self.render_history()

    def selected_favorite(self):
        item=self.favorite_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def favorite_label(self,target):
        if target.kind is FavoriteKind.MENU_ROUTE:
            route=self.shell.state.service.route(target.route_id)
            label=route.label(self.shell.language) if route else target.route_id
            if route is None or route.support is not RouteSupport.READY:
                label+=" · "+self.t("사용 불가","Unavailable")
            return label
        ref=target.record_ref
        panel=self.shell.read_panel
        state=self.t("현재 참조 미확인","Current reference unverified")
        if panel is not None:
            row=next((r for r in panel.rows if r.ref.source_id==ref.source_id),None)
            if row is None or row.scan_state=="UNAVAILABLE":
                state=self.t("출처 사용 불가","Source unavailable")
            elif any(h.record_ref==ref and not h.stale for h in panel.hit_items):
                state=self.t("현재 검색에서 확인 · 상세 대기","Seen in current search · detail pending")
        return f"{ref.data_id} | {ref.entity_type} | {ref.source.value} | {str(ref.source_id)[:8]} · {state}"

    def render_favorites(self,*_):
        prior=self.selected_favorite()
        self.favorite_list.blockSignals(True)
        self.favorite_list.clear()
        kind=(None,FavoriteKind.MENU_ROUTE,FavoriteKind.RECORD)[self.tabs.currentIndex()]
        needle=self.filter.text().strip().casefold()
        for entry in self.favorites.list(kind).data:
            target=entry.target
            label=self.favorite_label(target)
            if needle and needle not in label.casefold():
                continue
            item=QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole,target)
            self.favorite_list.addItem(item)
            if prior and prior.key==target.key:
                self.favorite_list.setCurrentItem(item)
        if self.favorite_list.count() and self.favorite_list.currentRow()<0:
            self.favorite_list.setCurrentRow(0)
        self.favorite_list.blockSignals(False)
        self.update_favorite_buttons()

    def update_favorite_buttons(self):
        target=self.selected_favorite()
        self.open_button.setEnabled(target is not None)
        self.remove_button.setEnabled(target is not None)
        self.favorite_note.setText(self.favorite_label(target) if target else self.t("즐겨찾기 없음","No favorites"))

    def open_favorite(self):
        target=self.selected_favorite()
        if target is None:
            return
        if target.kind is FavoriteKind.MENU_ROUTE:
            self.shell.open_route(target.route_id)
            return
        panel=self.shell.read_panel
        if panel is not None:
            panel.viewer_preview.clear()
            if panel.request_detail(target.record_ref):
                self.favorite_note.setText(self.favorite_label(target)+"\n"+self.t("정확한 참조로 공통 상세 조회","Inspecting exact reference"))
        else:
            self.favorite_note.setText(self.favorite_label(target))

    def remove_favorite(self):
        target=self.selected_favorite()
        if target is not None:
            result=self.favorites.remove(target,expected_revision=self.favorites.snapshot().data.revision)
            self.shell.update_favorites()
            if result.status is not ResultStatus.OK:
                self.favorite_note.setText(result.errors[0].message_key)
