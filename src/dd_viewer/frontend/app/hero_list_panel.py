"""P02 read-only hero file candidate screen. No parser, filesystem or database."""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QScrollArea,QLabel,
    QPushButton,QComboBox,QLineEdit,QDialog,QPlainTextEdit)
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.languages import GAME_LANGUAGES
from dd_viewer.shared.models.preferences import Pin,FavoriteTarget,FavoriteKind
from dd_viewer.frontend.app.hero_image_preview import standing_label
from dd_viewer.frontend.app.source_text import source_text
from dd_viewer.frontend.components.primitives import present_toggle
from dd_viewer.frontend.components.state import DataState,present_status_badge,TaskProgress
from dd_viewer.frontend.app.hero_card import HeroCardDialog,HeroListReturnContext
from dd_viewer.shared.contracts.workspace_copy import CopyIntent,CopyOperation,CopyProjectsView

TILE_WIDTH,TILE_HEIGHT=164,230

class HeroListPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.active=False
        self.task_id=None
        self.page=None
        self._page_status=None
        self.stale=True
        self._columns=0
        self._items=()
        self.error_key=None
        self._requested_language=None
        self._shown_language=None
        self._requested_pref_revision=0
        self._shown_pref_revision=None
        self._card_dialog=None
        self._detail_task_id=None
        self._detail_owner=None
        self._copy_task_id=None
        self._copy_operation=None
        self._requested_cursor=None
        self._shown_cursor=None
        self._requested_conditions=None
        self._shown_conditions=None
        self._selected=None
        self._cursor_history=[]
        self._requested_previous=False
        layout=QVBoxLayout(self)
        row=QHBoxLayout()
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.source=QComboBox()
        self.order=QComboBox()
        self.mode=QComboBox()
        self.reference=QComboBox()
        self.refresh=QPushButton()
        self.next=QPushButton()
        self.previous=QPushButton()
        self.page_size=QComboBox()
        for count in (12,24,48,96):self.page_size.addItem(str(count),count)
        self.page_size.setCurrentIndex(1)
        self.filter_button=QPushButton()
        self.filter_button.clicked.connect(lambda:self.filter_box.setVisible(not self.filter_box.isVisible()))
        for w in (self.search,self.refresh,self.filter_button):row.addWidget(w)
        layout.addLayout(row)
        self.filter_box=QWidget()
        filters=QGridLayout(self.filter_box)
        self._filter_controls=(self.source,self.order,self.mode,self.reference,self.page_size)
        for i,w in enumerate(self._filter_controls):
            w.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            w.setMinimumContentsLength(8)
            w.currentTextChanged.connect(w.setToolTip)
            filters.addWidget(w,i//3,i%3)
        layout.addWidget(self.filter_box)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.task_progress=TaskProgress()
        layout.addWidget(self.task_progress)
        self.scroll=QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setMinimumHeight(420)  # at least two rows of cards
        self.body=QWidget()
        self.grid=QGridLayout(self.body)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop|Qt.AlignmentFlag.AlignLeft)
        self.scroll.setWidget(self.body)
        layout.addWidget(self.scroll)
        pagination=QHBoxLayout()
        pagination.addStretch();pagination.addWidget(self.previous);pagination.addWidget(self.next)
        layout.addLayout(pagination)
        self.refresh.clicked.connect(lambda:self.request(None))
        self.next.clicked.connect(lambda:self.request(self.page.next_cursor if self.page else None))
        self.previous.clicked.connect(lambda:self.request(self._cursor_history[-1],previous=True) if self._cursor_history else None)
        self.page_size.currentIndexChanged.connect(self.invalidate)
        self.search.returnPressed.connect(lambda:self.request(None))
        self.search.textChanged.connect(self.invalidate)
        self.source.currentIndexChanged.connect(self.invalidate)
        self.order.currentIndexChanged.connect(self.invalidate)
        self.reference.currentIndexChanged.connect(self.invalidate)
        self.mode.currentIndexChanged.connect(self.render_items)
        bridge.event.connect(self.update_buttons)
        bridge.completed.connect(self.completed)
        self.translate()
        self.hide()

    def t(self,ko,en): return self.shell.tr_pair(ko,en)

    def game_language(self):
        return self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language

    def translate(self):
        if self._shown_language is not None and self._shown_language!=self.game_language():
            self.stale=True
        order_keys={"name":"label.name","data_id":"common.data_id","hp":"label.raw_hp","dmg":"label.raw_mean_dmg","protection":"label.raw_prot","dodge":"label.raw_dodge","crit":"label.raw_crit","spd":"label.spd_unknown","acc":"label.acc_unknown","virtue":"label.virtue_unknown","trinkets":"label.trinkets_unknown","buffs":"label.buffs_unknown","debuffs":"label.debuffs_unknown","dialogues":"label.dialogues_unknown","skins":"label.skins_unknown"}
        order_keys['source']='hint.select_sources'
        for combo,options in ((self.source,[(self.shell.ui("field.all"),None),*((self.shell.ui({"base_game":"label.base_game","local_mod":"label.local_mods","steam_mod":"label.steam_workshop_mods","user_custom":"label.user_custom_mods"}[s.value]),s) for s in SOURCE_TYPES)]),
                              (self.order,[(self.shell.ui(order_keys[key])+arrow,prefix+key) for key,ko,en in (
                                  ("name","이름","Name"),("data_id","Data ID","Data ID"),("source","출처","Source"),("hp","원문 HP","Raw HP"),
                                  ("dmg","원문 DMG 평균","Raw DMG mean"),("protection","원문 PROT","Raw PROT"),
                                  ("dodge","원문 DODGE","Raw DODGE"),("crit","원문 CRIT","Raw CRIT"),
                                  ("spd","SPD (미확인)","SPD (unknown)"),("acc","ACC (미확인)","ACC (unknown)"),
                                  ("virtue","기상 확률 (미확인)","Virtue (unknown)"),("trinkets","장신구 (미확인)","Trinkets (unknown)"),
                                  ("buffs","버프 (미확인)","Buffs (unknown)"),("debuffs","디버프 (미확인)","Debuffs (unknown)"),
                                  ("dialogues","대사 (미확인)","Dialogues (unknown)"),("skins","스킨 (미확인)","Skins (unknown)"))
                                  for arrow,prefix in ((" ↑",""),(" ↓","-"))]),
                              (self.mode,[(self.shell.ui("label.grid"),"grid"),(self.shell.ui("label.horizontal"),"horizontal")]),
                              (self.reference,[(self.shell.ui("label.no_reference_language"),None),*((name,value) for value,name in GAME_LANGUAGES)])):
            old=combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            for text,value in options: combo.addItem(text,value)
            combo.setCurrentIndex(max(0,combo.findData(old)))
            combo.blockSignals(False)
        self.search.setPlaceholderText(self.shell.ui("hint.search_hero_name_or_id"))
        self.page_size.setAccessibleName(self.shell.ui("alpha.words.cards_per_page"))
        self.refresh.setText(self.shell.ui("action.load_list"))
        self.next.setText(self.shell.ui("action.next_page"))
        self.previous.setText(self.shell.ui("alpha.fa08.hero_list_panel.1"))
        self.filter_button.setText(self.shell.ui("alpha.fa08.hero_list_panel.2"))
        self.render()

    def show_route(self,route):
        self.active=route=="hero.list"
        if not self.active and self._card_dialog is not None:
            self._card_dialog.reject()
        self.setVisible(self.active)
        self.update_buttons()

    def open_params(self,route,params):
        """Address entry dd1://hero.list?q=<text>: fill the search box and search (read only)."""
        text=dict(params).get("q") or ""
        self.search.setText(text[:256])
        self.request(None)

    def invalidate(self,*_):
        self.stale=True
        self.error_key=None
        self.render()

    def update_buttons(self,*_):
        self.task_progress.present_owned(self.bridge.active,self.task_id)
        ready=self.active and self.task_id is None and self.bridge.accepting
        self.refresh.setEnabled(ready)
        self.next.setEnabled(ready and not self.stale and self.page is not None and self.page.next_cursor is not None)
        self.previous.setEnabled(ready and not self.stale and bool(self._cursor_history))
        self.page_size.setEnabled(ready)
        self.search.setEnabled(ready)
        self.source.setEnabled(ready)
        self.order.setEnabled(ready)
        self.reference.setEnabled(ready)
        for i in range(self.grid.count()):
            w=self.grid.itemAt(i).widget()
            if w is not None: w.setEnabled(ready and not self.stale)

    def conditions(self):
        scope=self.shell.read_panel.selected_types if self.shell.read_panel is not None else SOURCE_TYPES
        return (self.search.text(),self.source.currentData(),self.order.currentData(),self.reference.currentData(),self.page_size.currentData(),scope)

    def request(self,cursor,*,previous=False):
        if not self.active or self.task_id is not None or not self.bridge.accepting:
            return
        source=self.source.currentData()
        types=SOURCE_TYPES if source is None else (SourceType(source),)
        if self.shell.read_panel is not None:
            types=tuple(kind for kind in types if kind in self.shell.read_panel.selected_types)
        lang=self.game_language()
        self._requested_language=lang
        self._requested_cursor=cursor
        self._requested_previous=previous
        self._requested_conditions=self.conditions()
        filters={"reference_language":self.reference.currentData()} if self.reference.currentData() else {}
        snapshot=self.preference_snapshot()
        self._requested_pref_revision=snapshot.revision if snapshot else 0
        if snapshot is not None:
            filters.update(pins=tuple(p for p in snapshot.pins if p.view=="hero.list" and p.record_ref.entity_type=="hero_class"),
                preference_revision=snapshot.revision)
        cmd=ReadCommand(ReadOperation.VIEW_LIST,query=Query("hero_list",lang,text=self.search.text(),filters=filters,
            sort=(self.order.currentData(),),page_request=PageRequest(self.page_size.currentData(),cursor)),source_types=types,standing_preview=True)
        try:
            self.task_id=self.bridge.submit(cmd).operation_id
        except (ValueError,TypeError):
            self.error_key='hero.request_rejected'
        else:
            self.error_key=None
        self.stale=True
        self.render()

    def completed(self,event,result):
        if event.task.operation_id==self._copy_task_id:
            op=self._copy_operation
            self._copy_task_id=None
            self._copy_operation=None
            if self._card_dialog is not None:
                self._card_dialog.copy_panel.completed(result)
            if op in (CopyOperation.APPLY,CopyOperation.CANCEL) and self.shell.workspace_page is not None:
                self.shell.workspace_page.copy_panel.adopt_hero_copy(result)
            self.update_buttons()
            return
        if event.task.operation_id==self._detail_task_id:
            owner=self._detail_owner
            self._detail_task_id=None
            self._detail_owner=None
            if owner is not None and owner is self._card_dialog and self.active:
                owner.completed_detail(result)
            elif result.status is ResultStatus.ERROR:
                self.mark_card_stale(result.errors[0].message_key)
            self.update_buttons()
            return
        if event.task.operation_id!=self.task_id:
            panels=(self.shell.hero_viewer_panel,self.shell.hero_build_panel,self.shell.hero_codex_panel,getattr(self.shell,'hero_comic_settings_panel',None),getattr(self.shell,'hero_skin_panel',None))
            if (any(panel is not None and event.task.operation_id==panel.task_id for panel in panels) and self.page is not None
                and result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and result.revision is not None
                and result.revision.index_revision==self.page.index_revision):
                return
            if self.page is not None:
                self.stale=True
            if self._card_dialog is not None:
                self._card_dialog.invalidate_snapshot('hero.list_snapshot_changed')
            self.render()
            return
        self.task_id=None
        if result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and isinstance(result.data,Page) and all(isinstance(x,HeroCandidateItem) for x in result.data.items):
            if self._requested_previous:
                self._cursor_history.pop()
            elif self._requested_cursor is not None:
                self._cursor_history.append(self._shown_cursor)
            else:
                self._cursor_history.clear()
            self.page=result.data
            self._page_status=result.status
            self._items=self.page.items
            self._shown_language=self._requested_language
            self._shown_cursor=self._requested_cursor
            self._shown_conditions=self._requested_conditions
            if self._selected is not None and not any(row.record_ref==self._selected for row in self._items):
                self._selected=None
            self._shown_pref_revision=self._requested_pref_revision
            current=self.preference_snapshot()
            self.stale=(self._shown_language!=self.game_language() or self._shown_pref_revision!=(current.revision if current else 0)
                or self._shown_conditions!=self.conditions())
            self.error_key=None
        else:
            self.stale=True
            self.error_key=result.errors[0].message_key if result.errors else result.status.value
        if self._card_dialog is not None:
            self._refresh_card()
        self.render()

    def _refresh_card(self):
        """Pin and favorite keep the card open while the list behind it is read again."""
        dialog=self._card_dialog
        if self.stale or self.page.index_revision!=dialog.context.index_revision:
            dialog.invalidate_snapshot('hero.list_snapshot_changed')
            return
        item=next((row for row in self._items if row.record_ref==dialog.item.record_ref),None)
        self._selected=item.record_ref if item is not None else None
        dialog.list_reloaded(item,self.capture_return_context())

    def preference_snapshot(self):
        return self.shell.favorites.snapshot().data if self.shell.favorites is not None else None

    def target(self,item):
        return FavoriteTarget(FavoriteKind.RECORD,record_ref=item.record_ref) if item.record_ref is not None else None

    def preference_changed(self):
        snapshot=self.preference_snapshot()
        revision=snapshot.revision if snapshot else 0
        if self.page is not None and self._shown_pref_revision!=revision:
            self.stale=True
            self.render()
            if self.active and self.bridge.accepting and self.task_id is None:
                self.request(None)

    def is_pinned(self,item):
        snapshot=self.preference_snapshot()
        return (snapshot is not None and item.record_ref is not None
            and any(p.key==Pin("hero.list",item.record_ref).key for p in snapshot.pins))

    def can_mark(self,item):
        """Pin and favorite: a hero in the list, or the open card's hero after a pin moved it to another page."""
        return (self.active and not self.stale and self.task_id is None and self.bridge.accepting and item.record_ref is not None
            and (item in self._items or (self._card_dialog is not None and self._card_dialog.item is item)))

    def toggle_pin(self,item):
        if not self.can_mark(item):
            return
        snapshot=self.preference_snapshot()
        if snapshot is None:
            return
        pin=Pin("hero.list",item.record_ref)
        enabled=not any(p.key==pin.key for p in snapshot.pins)
        result=self.shell.favorites.set_pin(pin,enabled,expected_revision=snapshot.revision)
        if result.status is not ResultStatus.OK:
            self.error_key=result.errors[0].message_key
            self.render()
            return
        self.shell.update_favorites()

    def toggle_record_favorite(self,item):
        if self.can_mark(item):
            self.shell.toggle_favorite(self.target(item))

    def render(self):
        msg=self.shell.ui("status.read_only_class_definitions_unbound_candidates_raw_stats_game_calculat")
        if self.task_id is not None: msg+=" | "+self.shell.ui("status.loading")
        elif self.stale: msg+=" | "+self.shell.ui("label.refresh_required_historical_results")
        elif self.page is not None:
            msg+=f" | {len(self.page.items)} / "+(str(self.page.total) if self.page.total is not None else "?")
            msg+=self.shell.ui("label.rev_value").format(page_index_revision=self.page.index_revision)
        if self.error_key:
            msg+=' | '+self.shell.ui(self.error_key)
        if self.page is not None and not self.stale and self.task_id is None and not self.error_key:
            if self._page_status is ResultStatus.PARTIAL:
                msg+=' | '+self.shell.ui("display.state.partial")
            elif self._page_status is ResultStatus.OK and self.page.total==0:
                msg+=' | '+self.shell.ui("label.no_matching_file_candidates")
        state=(DataState.LOADING if self.task_id is not None else DataState.STALE if self.stale and self.page is not None else
            DataState.PARTIAL if not self.error_key and self._page_status is ResultStatus.PARTIAL else
            DataState.EMPTY if not self.error_key and self._page_status is ResultStatus.OK and self.page is not None and self.page.total==0 else None)
        present_status_badge(self.note,msg,state=state)
        self.render_items()

    def render_items(self,*_):
        while self.grid.count():
            item=self.grid.takeAt(0)
            if item.widget() is not None: item.widget().deleteLater()
        horizontal=self.mode.currentData()=="horizontal"
        columns=max(1,len(self._items)) if horizontal else max(1,min(12,self.scroll.viewport().width()//(TILE_WIDTH+8)))
        self._columns=columns
        self.body.setMinimumWidth(columns*(TILE_WIDTH+8) if horizontal else 0)
        for i,item in enumerate(self._items):
            c=item.candidate
            button=self.hero_tile(item)
            button.clicked.connect(lambda checked=False,row=item:self.open_card(row))
            card=QWidget()
            layout=QVBoxLayout(card)
            layout.setContentsMargins(0,0,0,0)
            layout.addWidget(button)
            actions=QHBoxLayout()
            pin=QPushButton(self.shell.ui("action.unpin") if item.pinned else self.shell.ui("action.pin"))
            favored=self.shell.is_favorite(self.target(item))
            favorite=QPushButton("★" if favored else "☆")
            present_toggle(pin,item.pinned,self.shell.ui("action.unpin" if item.pinned else "action.pin"))
            present_toggle(favorite,favored,self.shell.ui("label.remove_record_favorite" if favored else "label.add_record_favorite"))
            pin.setObjectName("hero_pin")
            favorite.setObjectName("hero_favorite")
            enabled=item.record_ref is not None and self.shell.favorites is not None
            pin.setEnabled(enabled)
            favorite.setEnabled(enabled)
            pin.clicked.connect(lambda checked=False,row=item:self.toggle_pin(row))
            favorite.clicked.connect(lambda checked=False,row=item:self.toggle_record_favorite(row))
            actions.addWidget(pin)
            actions.addWidget(favorite)
            layout.addLayout(actions)
            self.grid.addWidget(card,i//columns,i%columns)
        self.update_buttons()

    def hero_tile(self,item):
        """Card button: standing picture, name, where the hero comes from."""
        c=item.candidate
        name=item.display_name or c.candidate_name
        source=source_text(self.shell,c.info_ref.source.value,c.info_ref.source_id)
        button=QPushButton()
        button.setObjectName('hero_card_open')
        button.setProperty('selected_record',item.record_ref is not None and item.record_ref==self._selected)
        button.setFixedSize(TILE_WIDTH,TILE_HEIGHT)
        button.setAccessibleName(f"{name} · {source}")
        button.setToolTip(f"{name}\n{source}\n{c.info_ref.path}")
        inside=QVBoxLayout(button)
        inside.setContentsMargins(8,8,8,8)
        inside.setSpacing(2)
        picture=standing_label(item.images.standing if item.images else None,self.shell.ui("alpha.hero_card.no_picture"),
            width=TILE_WIDTH-20,height=TILE_HEIGHT-66,stale=self.stale and self.task_id is None and self.error_key is not None)
        picture.setObjectName("hero_tile_picture")
        inside.addWidget(picture,1)
        for text,tone in ((name,None),(source,"muted")):
            line=QLabel()
            line.setTextFormat(Qt.TextFormat.PlainText)
            line.setAlignment(Qt.AlignmentFlag.AlignCenter)
            line.setText(line.fontMetrics().elidedText(text,Qt.TextElideMode.ElideRight,TILE_WIDTH-24))
            if tone:line.setProperty("tone",tone)
            else:line.setObjectName("hero_tile_name")
            inside.addWidget(line)
        for part in button.findChildren(QLabel):
            part.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        return button

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.mode.currentData()=="grid" and max(1,min(12,self.scroll.viewport().width()//(TILE_WIDTH+8)))!=self._columns:
            self.render_items()

    def capture_return_context(self):
        snapshot=self.preference_snapshot()
        return HeroListReturnContext(self.search.text(),self.source.currentData(),self.order.currentData(),
            self.mode.currentData(),self.reference.currentData(),self.game_language(),
            snapshot.revision if snapshot else 0,self.page.index_revision if self.page else None,
            self._shown_cursor,self._selected,self.scroll.verticalScrollBar().value(),
            self.scroll.horizontalScrollBar().value())

    def restore_return_context(self,context):
        if not isinstance(context,HeroListReturnContext) or not self.active:
            return
        for combo,value in ((self.source,context.source),(self.order,context.sort),(self.mode,context.mode),
                            (self.reference,context.reference)):
            combo.blockSignals(True)
            combo.setCurrentIndex(max(0,combo.findData(value)))
            combo.blockSignals(False)
        self.search.blockSignals(True)
        self.search.setText(context.text)
        self.search.blockSignals(False)
        snapshot=self.preference_snapshot()
        current_revision=snapshot.revision if snapshot else 0
        # A historical page may be displayed disabled; never rebind a different
        # class or silently claim a page restored after an index/condition change.
        same=(self.page is not None and self.page.index_revision==context.index_revision
              and self._shown_cursor==context.page_cursor and self._shown_language==context.language==self.game_language()
              and self._shown_pref_revision==context.preference_revision==current_revision
              and self._shown_conditions==self.conditions())
        self.stale=self.stale or not same
        self._selected=context.selected if same and any(row.record_ref==context.selected for row in self._items) else None
        if context.selected is not None and self._selected is None:
            self.error_key='hero.return_record_unavailable'
        self.render()
        if same and not self.stale:
            QTimer.singleShot(0,lambda:self._restore_scroll(context))

    def _restore_scroll(self,context):
        if (not self.active or self.stale or self.page is None or self.page.index_revision!=context.index_revision
                or self._shown_cursor!=context.page_cursor or self._shown_conditions!=self.conditions()):
            return
        if self._selected is not None:
            for i,item in enumerate(self._items):
                if item.record_ref==self._selected and i<self.grid.count():
                    card=self.grid.itemAt(i).widget()
                    button=card.findChild(QPushButton,'hero_card_open') if card is not None else None
                    if button is not None and button.isEnabled():
                        button.setFocus(Qt.FocusReason.OtherFocusReason)
                    break
        self.scroll.verticalScrollBar().setValue(context.vertical)
        self.scroll.horizontalScrollBar().setValue(context.horizontal)

    def mark_card_stale(self,reason):
        self.stale=True
        self.error_key=reason
        self.render()

    def submit_hero_copy(self,dialog,intent):
        if (self._card_dialog is not dialog or self._copy_task_id is not None or not self.bridge.accepting
            or not isinstance(intent,CopyIntent)
            or (intent.operation is not CopyOperation.CANCEL and (not self.active or self.stale or dialog.invalid))):
            return False
        try:
            task=self.bridge.submit(ReadCommand(ReadOperation.WORKSPACE,workspace=intent))
        except (ValueError,TypeError):
            return False
        self._copy_task_id=task.operation_id
        self._copy_operation=intent.operation
        if intent.operation is CopyOperation.APPLY and self.shell.workspace_page is not None:
            self.shell.workspace_page.copy_panel.possibly_dirty=True
        return True

    def submit_card_detail(self,dialog,ref,index_revision):
        if self._card_dialog is not dialog or self._detail_task_id is not None or not self.active or self.stale or not self.bridge.accepting:
            return False
        source=self.source.currentData()
        types=SOURCE_TYPES if source is None else (SourceType(source),)
        if ref.source not in types:
            return False
        try:
            self._detail_task_id=self.bridge.submit(ReadCommand(ReadOperation.DETAIL,record_ref=ref,
                expected_index_revision=index_revision,source_types=types)).operation_id
        except (ValueError,TypeError):
            return False
        self._detail_owner=dialog
        return True

    def cancel_card_detail(self,dialog):
        if self._detail_owner is dialog and self._detail_task_id is not None:
            self.bridge.cancel(self._detail_task_id)

    def _finish_card(self,dialog):
        if self._card_dialog is not dialog:
            return
        self._card_dialog=None
        if self._detail_owner is dialog:
            self._detail_owner=None
        self.restore_return_context(dialog.context)
        dialog.deleteLater()

    def open_card(self,item):
        if self.stale or not self.active or not self.bridge.accepting or item not in self._items or self._card_dialog is not None:
            return
        self._selected=item.record_ref
        dialog=HeroCardDialog(self,item,self.capture_return_context())
        self._card_dialog=dialog
        dialog.finished.connect(lambda *_:self._finish_card(dialog))
        dialog.open()
        dialog.start()
