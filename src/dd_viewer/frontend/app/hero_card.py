"""P02 card and exact read-only inspector. No domain route or game calculation."""
from dataclasses import dataclass
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QWidget,QLabel,
    QPushButton,QCheckBox,QScrollArea,QStackedWidget,QStyle,QPlainTextEdit)
from dd_viewer.frontend.app.hero_image_preview import standing_label,header_label
from dd_viewer.frontend.app.viewer_preview import ViewerPreview
from dd_viewer.frontend.app.hero_copy import HeroCopyPanel
from dd_viewer.frontend.components.window_frame import dress
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.identity import RecordRef

BASE_STATS=("Max HP","DMG","Protection","DODGE","SPD","ACC","CRIT","Virtue Chance")
RESISTANCES=("Stun","Debuff","Move","Blight","Disease","Bleed","Deathblow","Trap")
DESTINATIONS=(("hero.viewer","영웅 뷰어","Hero Viewer"),("hero.build","영웅 구성","Hero Build"),
              ("hero.codex","영웅 도감","Hero Codex"),("hero.skin","영웅 스킨","Hero Skins"),
              ("hero.settings","영웅 설정","Hero Settings"))

@dataclass(frozen=True,slots=True)
class HeroListReturnContext:
    text: str
    source: object
    sort: str
    mode: str
    reference: str|None
    language: str
    preference_revision: int
    index_revision: int|None
    page_cursor: object
    selected: RecordRef|None
    vertical: int
    horizontal: int

def stat_display(item,label,unknown):
    # The normalized rows contain source-bound raw observations only.
    # SPD/ACC are not known effective totals; expose contributors in tooltip.
    keys={"SPD":("SPD weapon","SPD armour"),"ACC":("ACC weapon modifier",)}.get(label,(label,))
    rows=[row for row in item.stat_fields if row[0] in keys]
    evidence="\n".join(f"{row[1]}: {' / '.join(row[2]) or '—'} [{row[3]}; {row[4]}]" for row in rows)
    if item.candidate.stale or label in ("SPD","ACC","Virtue Chance") or len(rows)!=1 or rows[0][-1]!="RAW_OBSERVED":
        return unknown,evidence or "UNKNOWN"
    row=rows[0]
    return "–".join(row[2]),evidence

def plain(text):
    label=QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label

class HeroCardDialog(QDialog):
    def __init__(self,panel,item,context):
        super().__init__(panel)
        self.panel=panel
        self.shell=panel.shell
        self.bridge=panel.bridge
        self.item=item
        self.context=context
        self.initial_result=None
        self.expected=None
        self.invalid=False
        self.setWindowTitle(self.shell.ui("label.hero_card"))
        size=self.shell.size()
        self.resize(min(1100,max(640,int(size.width()*.85))),min(900,max(480,int(size.height()*.85))))
        root=QVBoxLayout(self)
        dress(self)
        self.stack=QStackedWidget()
        root.addWidget(self.stack)
        self.card_page=QWidget()
        self.stack.addWidget(self.card_page)
        layout=QVBoxLayout(self.card_page)
        self.status=plain(self.shell.ui("status.read_only_raw_observations"))
        self.status.setObjectName("hero_card_status")
        layout.addWidget(self.status)
        toggles=QHBoxLayout()
        self.name_toggle=QCheckBox(self.shell.ui("label.name_highlight"))
        self.background_toggle=QCheckBox(self.shell.ui("label.background"))
        self.image_toggle=QCheckBox(self.shell.ui("label.image"))
        self.path_toggle=QCheckBox(self.shell.ui("label.path"))
        for key,button in (("name",self.name_toggle),("background",self.background_toggle),
                           ("image",self.image_toggle),("path",self.path_toggle)):
            button.setObjectName("hero_toggle_"+key)
            toggles.addWidget(button)
            button.setChecked(True)
        layout.addLayout(toggles)
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        body=QWidget()
        content=QVBoxLayout(body)
        scroll.setWidget(body)
        layout.addWidget(scroll,1)
        self.name=plain(item.display_name or item.candidate.candidate_name)
        self.name.setObjectName("hero_card_name")
        self.name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content.addWidget(self.name)
        assets=item.images
        row=QHBoxLayout()
        self.image=standing_label(assets.standing if assets else None,self.shell.ui("label.placeholder_rendering_blocked"))
        self.background=header_label(assets.guild_header if assets else None,self.shell.ui("label.default_background"))
        self.image.setObjectName("hero_card_image")
        self.background.setObjectName("hero_card_background")
        row.addWidget(self.image)
        row.addWidget(self.background,1)
        content.addLayout(row)
        c=item.candidate
        self.path=plain(c.info_ref.path+"\n"+str(c.info_ref.source_id)+"\nSHA-256: "+c.info_ref.fingerprint.digest)
        self.path.setObjectName("hero_card_path")
        content.addWidget(self.path)
        ui=self.shell.ui
        identity=[c.info_ref.source.value,item.identity_status,ui("field.source_revision_value").format(c_source_revision=c.source_revision),
                  ui("field.index_revision_value.4392014a").format(context_index_revision=context.index_revision),ui("label.localization_value").format(item_localization_status=item.localization_status)]
        if item.record_ref is not None:
            identity.extend((f"DataID: {item.record_ref.data_id}",ui("label.recordid_value").format(record_ref_record_id=item.record_ref.record_id),
                ui("field.record_revision_value").format(record_ref_record_revision=item.record_ref.record_revision),ui("label.id_index_value").format(item_id_index=item.id_index)))
        if item.localized is not None:
            identity.append(ui("label.language_value_fallback_value").format(localized_language=item.localized.language,localized_fallback_step=item.localized.fallback_step))
        content.addWidget(plain(" | ".join(identity)))
        if assets is not None:
            content.addWidget(plain(ui("label.standing_value_value_guild_value_roster_value_metadata_dropdown_only").format(standing_status=assets.standing.status,assets_render_status=assets.render_status,guild_header_status=assets.guild_header.status,assets_roster_count=len(assets.roster))))
        content.addWidget(plain(self.shell.ui("label.base_stats_8_rank_zero_raw_equipment_fields")))
        self.stats={}
        self.resistances={}
        for labels,table,kind in ((BASE_STATS,self.stats,"stat"),(RESISTANCES,self.resistances,"resistance")):
            if kind=="resistance":
                content.addWidget(plain(self.shell.ui("label.resistances_8_4_2")))
            grid=QGridLayout()
            for i,label in enumerate(labels):
                cell=QWidget()
                cell.setObjectName(f"hero_{kind}_{i}")
                column=QVBoxLayout(cell)
                column.setContentsMargins(4,4,4,4)
                heading=QHBoxLayout()
                if kind=="resistance":
                    icon=QLabel()
                    icon.setPixmap(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogInfoView).pixmap(16,16))
                    icon.setToolTip(self.shell.ui("hint.unverified_game_icon_placeholder"))
                    heading.addWidget(icon)
                stat_keys={"Max HP":"stat.max_hp","DMG":"stat.damage","Protection":"stat.protection","DODGE":"stat.dodge","SPD":"stat.speed","ACC":"stat.accuracy","CRIT":"stat.critical","Virtue Chance":"stat.virtue_chance"}
                heading.addWidget(plain(ui(stat_keys[label] if kind=="stat" else "resistance."+label.lower())),1)
                column.addLayout(heading)
                value,reason=stat_display(item,label,self.shell.ui("common.unknown"))
                value_widget=plain(value)
                value_widget.setObjectName(f"hero_{kind}_value_{i}")
                value_widget.setToolTip(reason)
                column.addWidget(value_widget)
                table[label]=value_widget
                grid.addWidget(cell,i//4,i%4)
            content.addLayout(grid)
        content.addWidget(plain(self.shell.ui("label.effective_spd_acc_and_virtue_chance_unverified_resistance_icons_are_pl")))
        content.addStretch()
        nav=QGridLayout()
        self.destinations={}
        for i,(key,ko,en) in enumerate(DESTINATIONS):
            button=QPushButton(self.shell.ui("menu."+key))
            button.setObjectName(key)
            resolution=self.shell.state.service.resolve_record(item.record_ref,key) if item.record_ref else None
            # This slice implements no domain destination. Do not activate a
            # menu-only resolution or reinterpret common inspection as a domain route.
            reason=resolution.reason if resolution is not None and not resolution.supported else "record_destination_unavailable"
            button.setEnabled(False)
            button.setToolTip(self.shell.ui("hint.static_read_only_viewer") if resolution is not None and resolution.supported else self.shell.ui("hint.unavailable")+reason)
            nav.addWidget(button,0,i)
            self.destinations[key]=button
            if key=='hero.viewer':
                button.clicked.connect(self.open_hero_viewer)
            elif key=='hero.build':
                button.clicked.connect(self.open_hero_build)
            elif key=='hero.codex':
                button.clicked.connect(self.open_hero_codex)
            elif key=='hero.skin':
                button.clicked.connect(self.open_hero_skin)
        layout.addLayout(nav)
        layout.addWidget(plain(ui("alpha.ui.hero_card_scope")))
        actions=QHBoxLayout()
        self.pin=QPushButton(self.shell.ui("action.unpin") if item.pinned else self.shell.ui("action.pin"))
        self.favorite=QPushButton("★" if self.shell.is_favorite(panel.target(item)) else "☆")
        self.inspect=QPushButton(self.shell.ui("label.common_detail"))
        self.inspect.setObjectName("hero_common_detail")
        self.copy=QPushButton(self.shell.ui("action.workspace_copy"))
        self.copy.setObjectName("hero_copy_open")
        self.close_card=QPushButton(self.shell.ui("action.return_to_list"))
        for button in (self.pin,self.favorite,self.inspect,self.copy,self.close_card):
            actions.addWidget(button)
        layout.addLayout(actions)
        self.inspector=ViewerPreview(self)
        self.stack.addWidget(self.inspector)
        self.copy_panel=HeroCopyPanel(self)
        self.stack.addWidget(self.copy_panel)
        self.inspector.clear()
        self.stack.setCurrentWidget(self.card_page)
        self.name_toggle.toggled.connect(self.name_changed)
        self.background_toggle.toggled.connect(self.background.setVisible)
        self.image_toggle.toggled.connect(self.image.setVisible)
        self.path_toggle.toggled.connect(self.path.setVisible)
        self.name_changed(True)
        self.pin.clicked.connect(lambda:self.change_preference(panel.toggle_pin))
        self.favorite.clicked.connect(lambda:self.change_preference(panel.toggle_record_favorite))
        self.inspect.clicked.connect(self.open_inspector)
        self.copy.clicked.connect(self.open_copy)
        self.close_card.clicked.connect(self.reject)
        self.bridge.event.connect(self.update_actions)
        self.update_actions()

    def t(self,ko,en): return self.panel.t(ko,en)

    def name_changed(self,enabled):
        font=self.name.font()
        font.setBold(enabled)
        font.setPointSize(16 if enabled else 11)
        self.name.setFont(font)
        if enabled:
            self.background_toggle.setChecked(True)
            self.background.show()
        # Uncheck removes emphasis only; independently chosen background stays.

    def start(self):
        if self.item.record_ref is not None:
            self.request_detail(self.item.record_ref,self.context.index_revision,initial=True)
        else:
            self.status.setText(self.shell.ui("status.unbound_class_candidate_exact_record_unavailable"))

    def update_actions(self,*_):
        ready=self.initial_result is not None and not self.invalid and self.bridge.accepting
        self.inspect.setEnabled(ready)
        resolution=self.shell.state.service.resolve_record(self.item.record_ref,'hero.viewer') if self.item.record_ref else None
        self.destinations['hero.viewer'].setEnabled(bool(ready and resolution and resolution.supported and self.shell.hero_viewer_panel is not None))
        build=self.shell.state.service.resolve_record(self.item.record_ref,'hero.build') if self.item.record_ref else None
        self.destinations['hero.build'].setEnabled(bool(ready and build and build.supported and self.shell.hero_build_panel is not None))
        codex=self.shell.state.service.resolve_record(self.item.record_ref,'hero.codex') if self.item.record_ref else None
        self.destinations['hero.codex'].setEnabled(bool(ready and codex and codex.supported and self.shell.hero_codex_panel is not None))
        skin=self.shell.state.service.resolve_record(self.item.record_ref,'hero.skin') if self.item.record_ref else None
        self.destinations['hero.skin'].setEnabled(bool(ready and skin and skin.supported and self.shell.hero_skin_panel is not None))
        self.copy.setEnabled(ready and self.shell.workspace_page is not None)
        self.pin.setEnabled(ready and self.shell.favorites is not None)
        self.favorite.setEnabled(ready and self.shell.favorites is not None)
        self.inspector.update_buttons()
        if self.stack.currentWidget() is self.copy_panel:
            self.copy_panel.render()
        if self.invalid:
            self.inspector.related_button.setEnabled(False)
            self.inspector.back.setEnabled(False)

    def invalidate_snapshot(self,reason):
        self.invalid=True
        self.initial_result=None
        self.status.setText(self.shell.ui("status.historical_card_refresh_required")+reason)
        if self.stack.currentWidget() is self.inspector:
            self.inspector.fail(reason)
        self.update_actions()

    def request_detail(self,ref,index_revision=None,*,initial=False):
        if self.invalid or index_revision!=self.context.index_revision or not isinstance(ref,RecordRef) or ref.record_revision is None:
            return False
        if initial and ref!=self.item.record_ref:
            return False
        self.expected=(ref,index_revision,initial)
        if not self.panel.submit_card_detail(self,ref,index_revision):
            self.expected=None
            if initial:
                self.invalidate_snapshot("viewer.request_rejected")
            return False
        if initial:
            self.status.setText(self.shell.ui("status.checking_exact_recordref"))
        else:
            self.inspector.loading(ref)
        self.update_actions()
        return True

    def completed_detail(self,result):
        expected,self.expected=self.expected,None
        if expected is None or self.invalid:
            return
        ref,revision,initial=expected
        valid=(result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and isinstance(result.data,ViewerDetail)
               and result.data.record.ref==ref and result.revision is not None
               and result.revision.index_revision==revision and not result.data.record.metadata["stale"])
        if not valid:
            reason=result.errors[0].message_key if result.errors else "viewer.cancelled_or_stale"
            self.invalidate_snapshot(reason)
            self.panel.mark_card_stale(reason)
            return
        if initial:
            self.initial_result=result
            self.status.setText(self.shell.ui("status.read_only_exact_record_checked_partial_verification"))
        else:
            self.inspector.present(result)
        self.update_actions()

    def open_hero_viewer(self):
        if not self.destinations["hero.viewer"].isEnabled() or self.copy_panel.blocks_close():
            return
        ref=self.item.record_ref
        rev=self.context.index_revision
        self.accept()
        self.shell.open_hero_record(ref,rev)

    def open_hero_build(self):
        if not self.destinations["hero.build"].isEnabled() or self.copy_panel.blocks_close():return
        ref=self.item.record_ref
        rev=self.context.index_revision
        self.accept()
        self.shell.open_hero_build(ref,rev)

    def open_hero_codex(self):
        if not self.destinations["hero.codex"].isEnabled() or self.copy_panel.blocks_close():return
        ref=self.item.record_ref
        rev=self.context.index_revision
        self.accept()
        self.shell.open_hero_codex(ref,rev)

    def open_hero_skin(self):
        if not self.destinations["hero.skin"].isEnabled() or self.copy_panel.blocks_close():return
        ref=self.item.record_ref
        rev=self.context.index_revision
        self.accept()
        self.shell.open_hero_skin(ref,rev,tuple(v for v in (self.item.display_name,*self.item.search_names,*self.item.registered_names) if isinstance(v,str) and v))

    def open_copy(self):
        if self.copy.isEnabled():
            self.stack.setCurrentWidget(self.copy_panel)
            self.copy_panel.render()
            if self.copy_panel.view is None:
                self.copy_panel.load()

    def open_inspector(self):
        if not self.inspect.isEnabled() or self.initial_result is None:
            return
        self.inspector.clear()
        self.stack.setCurrentWidget(self.inspector)
        self.inspector.present(self.initial_result)

    def invalidate_detail(self):
        # Inspector is a local subview; returning does not push a menu route.
        if self.expected is not None:
            self.cancel_task()
            return
        self.inspector.clear()
        self.stack.setCurrentWidget(self.card_page)
        self.update_actions()

    def cancel_task(self):
        self.panel.cancel_card_detail(self)

    def change_preference(self,action):
        if self.invalid or self.initial_result is None or not self.bridge.accepting:
            return
        self.accept()
        action(self.item)

    def done(self,result):
        if self.copy_panel.blocks_close():
            return
        self.cancel_task()
        super().done(result)
