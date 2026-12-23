"""P01 preferences UI. Pure session services, no disk access or data lookup."""
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QPushButton,
    QTabBar,QLineEdit,QListWidget,QListWidgetItem,QCheckBox,QMessageBox,QFileDialog)
from dd_viewer.frontend.components.primitives import ActionButton,TextField,SelectField,ChoiceField,SegmentBar,label as plain_label
from dd_viewer.frontend.components.collection import ProjectionList
from dd_viewer.frontend.components.dialogs import confirm as confirm_dialog,question
from dd_viewer.shared.models.preferences import UI_LANGUAGE_OPTIONS
from dd_viewer.shared.models.preferences import FavoriteKind,SettingsPatch,SETTINGS_SECTIONS,SETTINGS_FIELDS
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.navigation import RouteSupport
from dd_viewer.frontend.app.home_settings import HomeSettings
from dd_viewer.frontend.app.words_panel import WordsSettings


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
        self.tabs=SegmentBar()
        for value in ("All","Menu","Record"):
            self.tabs.addTab(value)
        self.tabs.currentChanged.connect(self.render_favorites)
        self.filter=TextField()
        self.filter.setClearButtonEnabled(True)
        self.filter.textChanged.connect(self.render_favorites)
        self.favorite_list=ProjectionList()
        self.favorite_list.setMinimumHeight(150)
        self.favorite_list.itemActivated.connect(lambda *_:self.open_favorite())
        self.favorite_list.currentItemChanged.connect(lambda *_:self.update_favorite_buttons())
        self.favorite_note=plain_label()
        self.favorite_note.setWordWrap(True)
        self.favorite_note.setTextFormat(Qt.TextFormat.PlainText)
        self.open_button=ActionButton()
        self.open_button.clicked.connect(self.open_favorite)
        self.remove_button=ActionButton()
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
        self.volatile_note=plain_label()
        self.volatile_note.setWordWrap(True)
        self.sections=SelectField()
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
                label=plain_label()
                self.field_labels[field]=label
                layout.addWidget(label)
                if field=="history_enabled":
                    control=ChoiceField()
                    control.toggled.connect(self.draft_changed)
                else:
                    control=SelectField()
                    options={
                        "theme":(("dark","어두움","Dark"),("light","밝음","Light"),("system","시스템","System")),
                        "ui_language":tuple((value,name,name) for value,name in UI_LANGUAGE_OPTIONS),
                        "game_language":(("koreana","한국어","Korean"),("english","English","English")),
                        "search_mode":(("auto","자동 검색","Automatic"),("enter","Enter 검색","Enter only")),
                    }[field]
                    self.field_options[field]=options
                    for value,ko,en in options:
                        control.addItem(ko,value)
                    control.currentIndexChanged.connect(self.draft_changed)
                self.controls[field]=control
                layout.addWidget(control)
        self.api_enable=self.api_extended=self.api_guide=None
        self.api_buttons=()
        if getattr(self.shell,"api_settings",None) is not None:
            # CFG-09: saved immediately to its own app-data file; applied at the next start.
            form=QWidget()
            layout=QVBoxLayout(form)
            layout.setContentsMargins(0,0,0,0)
            current=self.shell.api_settings.load()
            self.api_enable=ChoiceField()
            self.api_enable.setChecked(current.enabled)
            self.api_extended=ChoiceField()
            self.api_extended.setChecked(current.extended)
            self.api_extended.setEnabled(current.enabled)
            for control in (self.api_enable,self.api_extended):
                control.toggled.connect(self.save_api_settings)
                layout.addWidget(control)
            self.api_guide=plain_label()
            self.api_guide.setWordWrap(True)
            layout.addWidget(self.api_guide)
            self.api_buttons=((ActionButton(),"alpha.api.save_bundle",self.save_ai_bundle),
                (ActionButton(),"alpha.api.copy",lambda:self.copy_ai_settings(False)),
                (ActionButton(),"alpha.api.copy_basic",lambda:self.copy_ai_settings(True)))
            for button,_,action in self.api_buttons:
                button.clicked.connect(lambda _=False,run=action:run())
                layout.addWidget(button)
            self.forms["CFG-09"]=form
        # CFG-03: the user's own wording, saved at once.
        self.words=WordsSettings(shell)
        self.forms["CFG-03"].layout().addWidget(self.words)
        # CFG-08: the main page. Its order is saved at once; links and add-ons follow this panel's Apply/Cancel.
        self.home=HomeSettings(shell,lambda:self.update_draft_buttons())
        self.extensions=self.home.extensions
        self.forms["CFG-08"]=self.home
        self.history_list=ProjectionList()
        self.history_list.setMaximumHeight(120)
        self.history_list.itemActivated.connect(lambda item:self.shell.use_history(item.text()))
        self.history_remove=ActionButton()
        self.history_remove.clicked.connect(self.remove_history)
        self.history_clear=ActionButton()
        self.history_clear.clicked.connect(self.clear_history)
        history_layout=self.forms["CFG-04"].layout()
        for w in (self.history_list,self.history_remove,self.history_clear):
            history_layout.addWidget(w)
        self.pending=plain_label()
        self.pending.setWordWrap(True)
        self.status=plain_label()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.apply_button=ActionButton(role="primary")
        self.apply_button.clicked.connect(self.apply_draft)
        self.cancel_button=ActionButton(role="secondary")
        self.cancel_button.clicked.connect(self.discard_draft)
        self.reset_button=ActionButton()
        self.reset_button.clicked.connect(lambda:self.reset(self.section_id))
        self.reset_all_button=ActionButton()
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
        ui=self.shell.ui
        for i,key in enumerate(("common.all","label.menus","label.records")):
            self.tabs.setTabText(i,ui(key))
        self.filter.setPlaceholderText(self.shell.ui("hint.filter_favorites"))
        self.filter.setAccessibleName(self.shell.ui("hint.favorites_filter"))
        self.favorite_list.setAccessibleName(self.shell.ui("hint.favorites_list"))
        self.sections.setAccessibleName(self.shell.ui("hint.settings_section"))
        self.volatile_note.setText(self.shell.ui("alpha.fa08.preferences_panel.3")
            if self.shell.app_data_root is not None else self.shell.ui("label.session_preferences_cleared_on_exit_supported_fields_only"))
        section_keys=("alpha.ui.general","alpha.ui.paths","language.language","common.search","alpha.ui.shortcuts","common.workspace","alpha.ui.logs","alpha.homepage.set.section","alpha.ui.ai_integration")
        for i,((key,_,_),label_key) in enumerate(zip(SETTINGS_SECTIONS,section_keys)):
            self.sections.setItemText(i,key+" "+ui(label_key))
        labels={"theme":"label.theme_live_preview","ui_language":"language.program_language",
            "game_language":"alpha.ui.game_query_language","search_mode":"label.search_mode","history_enabled":"label.recent_searches"}
        for field,key in labels.items():
            self.field_labels[field].setText(ui(key))
            self.field_labels[field].setBuddy(self.controls[field])
            self.controls[field].setAccessibleName(ui(key))
        self.controls["history_enabled"].setText(self.shell.ui("label.enable_history_max_20"))
        if self.api_enable is not None:
            for control,key in ((self.api_enable,"alpha.api.enable"),(self.api_extended,"alpha.api.extended")):
                control.setText(ui(key));control.setAccessibleName(ui(key))
            self.api_guide.setText(ui("alpha.api.guide"))
            for button,key,_ in self.api_buttons:
                button.setText(ui(key));button.setAccessibleName(ui(key))
        option_keys={"theme":{"dark":"label.dark","light":"label.light","system":"label.system"},
            "game_language":{"koreana":"label.korean","english":"label.english"},
            "search_mode":{"auto":"label.automatic","enter":"label.enter_only"}}
        for field,options in self.field_options.items():
            for i,(value,name,_) in enumerate(options):
                self.controls[field].setItemText(i,name if field=="ui_language" else ui(option_keys[field][value]))
        for w,key in ((self.open_button,"common.open"),(self.remove_button,"action.remove_registration"),
            (self.apply_button,"common.apply"),(self.cancel_button,"common.cancel"),
            (self.reset_button,"label.reset_section"),(self.reset_all_button,"label.reset_supported_settings"),
            (self.history_remove,"label.remove_selected_history"),(self.history_clear,"label.clear_history")):
            w.setText(ui(key));w.setAccessibleName(ui(key))
        self.home.translate()
        self.words.translate()
        self.render_favorites()
        self.render_history()
        self.show_section()

    def show_route(self,route):
        self.route=route
        self.fav_box.setVisible(route=="favorites")
        self.settings_box.setVisible(route=="settings")
        self.setVisible(route in ("favorites","settings"))
        self.show_section()

    def save_api_settings(self,*_):
        from dd_viewer.backend.settings.api_settings_storage import ApiSettings
        enabled=self.api_enable.isChecked()
        self.api_extended.setEnabled(enabled)
        try:
            self.shell.api_settings.save(ApiSettings(enabled=enabled,extended=enabled and self.api_extended.isChecked()))
        except (OSError,ValueError,TypeError):
            self.status.setText(self.shell.ui("alpha.api.save_failed"))
        self.show_section()

    def copy_ai_settings(self,basic):
        """The MCP settings text for AI programs such as Claude Desktop or LM Studio."""
        from dd_viewer.api.connect import settings_text
        QGuiApplication.clipboard().setText(settings_text(basic))
        self.status.setText(self.shell.ui("alpha.api.copied"))

    def save_ai_bundle(self):
        from dd_viewer.api.connect import bundle
        path,_=QFileDialog.getSaveFileName(self,self.shell.ui("alpha.api.save_bundle"),"DD Viewer.mcpb","Claude Desktop (*.mcpb)")
        if not path:
            return
        try:
            Path(path).write_bytes(bundle(self.shell.version))
        except OSError:
            self.status.setText(self.shell.ui("alpha.api.bundle_failed"))
        else:
            self.status.setText(self.shell.ui("alpha.api.bundle_saved"))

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
            message=self.shell.ui("label.paths_use_separate_confirmation_below_settings_reset_never_removes_ori")
        elif self.section_id=="CFG-07" and self.shell.diagnostic_panel is not None:
            message=self.shell.ui("label.session_diagnostics_persistent_logs_and_file_export_unavailable")
        elif self.section_id=="CFG-09" and self.api_enable is not None:
            message=self.shell.ui("alpha.api.running" if self.shell.api_running else "alpha.api.stopped")
        elif self.section_id=="CFG-09":
            message=self.shell.ui("status.mcp_off_connection_verification_pending")
        elif self.section_id=="CFG-08":
            message=self.shell.ui("alpha.extensions.hint")
        elif self.section_id in self.forms:
            message=self.shell.ui("label.other_fields_in_this_section_are_pending")
        else:
            message=self.shell.ui("status.this_section_awaits_implementation_and_verification")
        self.pending.setText(message)
        if self.section_id=='CFG-07' and self.shell.app_data_root is not None:
            self.pending.setText(self.shell.ui("alpha.fa08.preferences_panel.5")+str(self.shell.app_data_root/'logs'/'dd-viewer.log'))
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

    def dirty(self):
        return bool(self.patch().changes) or self.extensions.dirty()

    def update_draft_buttons(self):
        dirty=self.dirty()
        self.apply_button.setEnabled(dirty)
        self.cancel_button.setEnabled(dirty)

    def draft_changed(self,*_):
        self.shell.preview_theme(self.controls["theme"].currentData())
        self.update_draft_buttons()

    def apply_draft(self):
        if self.extensions.dirty():
            if not self.extensions.apply():
                return False
            if not self.patch().changes:
                self.status.setText(self.shell.ui("alpha.fa08.preferences_panel.4")
                    if self.shell.app_data_root is not None else self.shell.ui("status.applied_for_this_session"))
                return True
        result=self.settings.apply(self.patch())
        if result.status is not ResultStatus.OK:
            self.status.setText(self.shell.ui("alpha.fa08.preferences_panel.6")
                if self.shell.app_data_root is not None else self.shell.ui(result.errors[0].message_key))
            return False
        self.shell.install_settings(result.data)
        self.status.setText(self.shell.ui("alpha.fa08.preferences_panel.4")
            if self.shell.app_data_root is not None else self.shell.ui("status.applied_for_this_session"))
        return True

    def discard_draft(self):
        self.extensions.discard()
        self.load_settings(self.settings.get().data)
        self.shell.preview_theme(self.active.theme)
        self.status.setText(self.shell.ui("status.changes_discarded"))

    def can_leave(self):
        if not self.dirty():
            return True
        choice=question(self,self.shell.ui("label.unapplied_settings"),
            self.shell.ui("label.apply_pending_changes"),allow_discard=True)
        if choice==QMessageBox.StandardButton.Yes:
            return self.apply_draft()
        if choice==QMessageBox.StandardButton.No:
            self.discard_draft()
            return True
        return False

    def confirm(self,message):
        return confirm_dialog(self,self.shell.ui("common.confirm"),message)

    def reset(self,section):
        if not self.confirm(self.shell.ui("label.reset_supported_settings_registrations_and_favorites_are_retained")):
            return
        if self.patch().changes and not self.can_leave():
            return
        result=self.settings.reset(section,expected_revision=self.active.revision,confirmed=True)
        if result.status is ResultStatus.OK:
            self.shell.install_settings(result.data)
            self.status.setText(self.shell.ui("status.defaults_applied"))
        else:
            self.status.setText(self.shell.ui(result.errors[0].message_key))

    def render_history(self):
        self.history_list.clear()
        self.history_list.addItems(list(self.settings.history().data))

    def remove_history(self):
        item=self.history_list.currentItem()
        if item is not None:
            result=self.settings.remove_history(item.text())
            if result.status is not ResultStatus.OK:
                self.status.setText(self.shell.ui(result.errors[0].message_key))
            self.render_history()

    def clear_history(self):
        if self.confirm(self.shell.ui("label.clear_recent_searches_only")):
            result=self.settings.clear_history(confirmed=True)
            if result.status is not ResultStatus.OK:
                self.status.setText(self.shell.ui(result.errors[0].message_key))
            self.render_history()

    def selected_favorite(self):
        item=self.favorite_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def favorite_label(self,target):
        if target.kind is FavoriteKind.MENU_ROUTE:
            route=self.shell.state.service.route(target.route_id)
            label=self.shell.route_label(route) if route else target.route_id
            if route is None or route.support is not RouteSupport.READY:
                label+=" · "+self.shell.ui("common.unavailable")
            return label
        ref=target.record_ref
        panel=self.shell.read_panel
        state=self.shell.ui("label.current_reference_unverified")
        if panel is not None:
            row=next((r for r in panel.rows if r.ref.source_id==ref.source_id),None)
            if row is None or row.scan_state=="UNAVAILABLE":
                state=self.shell.ui("label.source_unavailable")
            elif any(h.record_ref==ref and not h.stale for h in panel.hit_items):
                state=self.shell.ui("label.seen_in_current_search_detail_pending")
        return f"{ref.data_id} | {ref.entity_type} | {ref.source.value} | {str(ref.source_id)[:8]} · {state}"

    def render_favorites(self,*_):
        rows=[]
        kind=(None,FavoriteKind.MENU_ROUTE,FavoriteKind.RECORD)[self.tabs.currentIndex()]
        needle=self.filter.text().strip().casefold()
        for entry in self.favorites.list(kind).data:
            target=entry.target
            text=self.favorite_label(target)
            if not needle or needle in text.casefold():
                rows.append((text,target))
        self.favorite_list.replace_rows(rows,identity=lambda target:target.key,select_first=True)
        self.update_favorite_buttons()

    def update_favorite_buttons(self):
        target=self.selected_favorite()
        self.open_button.setEnabled(target is not None)
        self.remove_button.setEnabled(target is not None)
        self.favorite_note.setText(self.favorite_label(target) if target else self.shell.ui("label.no_favorites"))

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
                self.favorite_note.setText(self.favorite_label(target)+"\n"+self.shell.ui("label.inspecting_exact_reference"))
        else:
            self.favorite_note.setText(self.favorite_label(target))

    def remove_favorite(self):
        target=self.selected_favorite()
        if target is not None:
            result=self.favorites.remove(target,expected_revision=self.favorites.snapshot().data.revision)
            self.shell.update_favorites()
            if result.status is not ResultStatus.OK:
                self.favorite_note.setText(self.shell.ui(result.errors[0].message_key))
