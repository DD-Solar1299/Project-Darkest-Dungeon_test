"""SCN-QUICK quick lookup window (CR-UX-SCN-001 SCN-QUICK-001~006).

A small, separate, optionally always-on-top window for checking something while playing.
It reuses the single search engine through the existing read-only SEARCH command on the
TaskBridge, shows summary rows, and hands "Details" back to the main window. It never writes
to sources, never injects into the game, and keeps its own pin list (separate from
Favorites/Pin). Size, position, opacity and always-on-top are saved via UiLayoutService.
"""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QListWidget,QListWidgetItem,QSlider)
from dd_viewer.frontend.components.primitives import ActionButton,ChoiceField,TextField,label as plain_label
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.ui_layout import QuickPin,MAX_QUICK_PINS,MAX_PIN_TEXT,MIN_OPACITY
from dd_viewer.shared.models.catalog import CATEGORY_BY_ENTITY,record_address

RESULT_LIMIT=20
MAX_QUERY=128


class QuickLookupWindow(QWidget):
    def __init__(self,shell,bridge,layout_service):
        super().__init__(None,Qt.WindowType.Tool)
        self.shell,self.bridge,self.layout_service=shell,bridge,layout_service
        self.setObjectName("quickLookupWindow")
        self.setMinimumSize(320,240)
        self.task_id=None
        self.index_revision=None
        self.hits=[]
        self.pending=None
        root=QVBoxLayout(self)
        row=QHBoxLayout()
        self.query=TextField()
        self.query.setObjectName("quickQuery")
        self.query.setMaxLength(MAX_QUERY)
        self.query.returnPressed.connect(self.run_search)
        row.addWidget(self.query,1)
        self.search_button=ActionButton()
        self.search_button.setObjectName("quickSearch")
        self.search_button.clicked.connect(self.run_search)
        row.addWidget(self.search_button)
        root.addLayout(row)
        self.status=plain_label()
        self.status.setObjectName("quickStatus")
        root.addWidget(self.status)
        self.results=QListWidget()
        self.results.setObjectName("quickResults")
        self.results.currentRowChanged.connect(self.update_buttons)
        self.results.itemActivated.connect(lambda *_:self.open_details())
        root.addWidget(self.results,1)
        actions=QHBoxLayout()
        self.details=ActionButton()
        self.details.setObjectName("quickDetails")
        self.details.clicked.connect(self.open_details)
        self.pin_button=ActionButton()
        self.pin_button.setObjectName("quickPin")
        self.pin_button.clicked.connect(self.pin_selected)
        actions.addWidget(self.details)
        actions.addWidget(self.pin_button)
        actions.addStretch(1)
        root.addLayout(actions)
        self.pins_heading=plain_label()
        root.addWidget(self.pins_heading)
        self.pins=QListWidget()
        self.pins.setObjectName("quickPins")
        self.pins.setMaximumHeight(110)
        self.pins.itemActivated.connect(self.use_pin)
        self.pins.currentRowChanged.connect(self.update_buttons)
        root.addWidget(self.pins)
        pin_actions=QHBoxLayout()
        self.unpin_button=ActionButton()
        self.unpin_button.setObjectName("quickUnpin")
        self.unpin_button.clicked.connect(self.unpin_selected)
        pin_actions.addWidget(self.unpin_button)
        pin_actions.addStretch(1)
        root.addLayout(pin_actions)
        view=QHBoxLayout()
        self.on_top=ChoiceField()
        self.on_top.setObjectName("quickOnTop")
        self.on_top.toggled.connect(self.set_on_top)
        view.addWidget(self.on_top)
        self.opacity_label=plain_label(wrap=False)
        view.addWidget(self.opacity_label)
        self.opacity=QSlider(Qt.Orientation.Horizontal)
        self.opacity.setObjectName("quickOpacity")
        self.opacity.setRange(int(MIN_OPACITY*100),100)
        self.opacity.valueChanged.connect(self.set_opacity)
        view.addWidget(self.opacity,1)
        root.addLayout(view)
        self.read_only=plain_label()
        root.addWidget(self.read_only)
        self._save_timer=QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(400)
        self._save_timer.timeout.connect(self.save_geometry)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.apply_layout()
        self.translate()

    # -- layout -------------------------------------------------------
    def current_layout(self):
        return self.layout_service.get().data

    def apply_layout(self):
        layout=self.current_layout()
        self._applying=True
        try:
            if layout.quick_geometry is not None:
                x,y,w,h=layout.quick_geometry
                self.setGeometry(x,y,w,h)
            else:
                self.resize(380,460)
            self.opacity.setValue(round(layout.quick_opacity*100))
            self.setWindowOpacity(layout.quick_opacity)
            self.on_top.setChecked(layout.quick_on_top)
            self._apply_on_top(layout.quick_on_top)
        finally:
            self._applying=False
        self.render_pins()

    def _apply_on_top(self,enabled):
        visible=self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,bool(enabled))
        if visible:
            self.show()

    def set_on_top(self,enabled):
        if self._applying:
            return
        self._apply_on_top(enabled)
        self.layout_service.update(quick_on_top=bool(enabled))

    def set_opacity(self,value):
        opacity=max(MIN_OPACITY,min(1.0,value/100))
        self.setWindowOpacity(opacity)
        self.opacity_label.setText(self.shell.ui("alpha.quick.opacity").format(percent=int(value)))
        if not self._applying:
            self.layout_service.update(quick_opacity=opacity)

    def save_geometry(self):
        g=self.geometry()
        try:
            self.layout_service.update(quick_geometry=(g.x(),g.y(),max(120,g.width()),max(80,g.height())))
        except (TypeError,ValueError):
            pass

    def moveEvent(self,event):
        super().moveEvent(event)
        if not getattr(self,"_applying",True):
            self._save_timer.start()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if not getattr(self,"_applying",True):
            self._save_timer.start()

    def closeEvent(self,event):
        if self._save_timer.isActive():
            self._save_timer.stop()
            self.save_geometry()
        super().closeEvent(event)

    # -- text ---------------------------------------------------------
    def translate(self):
        ui=self.shell.ui
        self.setWindowTitle(ui("alpha.quick.title"))
        self.query.setPlaceholderText(ui("alpha.quick.placeholder"))
        self.query.setAccessibleName(ui("alpha.quick.placeholder"))
        for button,key in ((self.search_button,"alpha.quick.search"),(self.details,"alpha.quick.details"),
                           (self.pin_button,"alpha.quick.pin"),(self.unpin_button,"alpha.quick.unpin")):
            button.setText(ui(key));button.setAccessibleName(ui(key))
        self.pins_heading.setText(ui("alpha.quick.pins"))
        self.on_top.setText(ui("alpha.quick.on_top"));self.on_top.setAccessibleName(ui("alpha.quick.on_top"))
        self.opacity.setAccessibleName(ui("alpha.quick.opacity").format(percent=self.opacity.value()))
        self.opacity_label.setText(ui("alpha.quick.opacity").format(percent=self.opacity.value()))
        self.read_only.setText(ui("alpha.quick.read_only"))
        if self.bridge is None:
            self.status.setText(ui("alpha.quick.no_data"))
        elif not self.status.text():
            self.status.setText(ui("alpha.quick.hint"))
        self.render_pins()
        self.update_buttons()

    # -- search -------------------------------------------------------
    def source_types(self):
        panel=self.shell.read_panel
        return tuple(panel.selected_types) if panel is not None else tuple(SOURCE_TYPES)

    def search_for(self,text):
        self.query.setText(text[:MAX_QUERY])
        return self.run_search()

    def run_search(self):
        text=self.query.text().strip()
        ui=self.shell.ui
        if self.bridge is None:
            self.status.setText(ui("alpha.quick.no_data"))
            return False
        if not text:
            self.status.setText(ui("alpha.quick.hint"))
            return False
        if not self.bridge.accepting:
            # One worker task at a time; retry once the current task finishes.
            self.pending=text
            self.status.setText(ui("alpha.quick.waiting"))
            return False
        settings=self.shell.applied_settings
        language=settings.game_language if settings is not None else self.shell.language
        command=ReadCommand(ReadOperation.SEARCH,query=Query("GLOBAL",language,text=text,
            filters={"field":"all","match_mode":"contains"},page_request=PageRequest(RESULT_LIMIT)),
            source_types=self.source_types())
        try:
            task=self.bridge.submit(command)
        except ValueError:
            self.status.setText(ui("status.task_request_rejected"))
            return False
        self.pending=None
        self.task_id=task.operation_id
        self.status.setText(ui("alpha.quick.searching"))
        self.update_buttons()
        return True

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.pending is not None and self.task_id is None:
                text,self.pending=self.pending,None
                QTimer.singleShot(0,lambda:self.search_for(text))
            return
        self.task_id=None
        ui=self.shell.ui
        if result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and result.data is not None:
            page=result.data
            self.index_revision=getattr(page,"index_revision",None)
            self.show_hits(tuple(page.items))
            self.status.setText(ui("alpha.quick.count").format(count=len(self.hits)) if self.hits else ui("alpha.quick.empty"))
        elif result.status is ResultStatus.CANCELLED:
            self.show_hits(())
            self.status.setText(ui("state.taskstate.cancelled"))
        else:
            self.show_hits(())
            key=result.errors[0].message_key if result.errors else "alpha.quick.failed"
            self.status.setText(ui(key))
        if self.pending is not None:
            text,self.pending=self.pending,None
            QTimer.singleShot(0,lambda:self.search_for(text))

    def show_hits(self,hits):
        self.hits=[h for h in hits if h.record_ref is not None]
        self.results.clear()
        for hit in self.hits:
            ref=hit.record_ref
            text=f"{hit.display_name} · {ref.entity_type} · {ref.source.value}"+(" · STALE" if hit.stale else "")
            item=QListWidgetItem(text)
            item.setToolTip(f"{ref.data_id} | {ref.source.value} | {str(ref.source_id)[:8]}")
            self.results.addItem(item)
        if self.hits:
            self.results.setCurrentRow(0)
        self.update_buttons()

    def selected_hit(self):
        row=self.results.currentRow()
        return self.hits[row] if 0<=row<len(self.hits) else None

    def open_details(self):
        """Hand the selected summary back to the main window; never edits anything."""
        hit=self.selected_hit()
        if hit is None:
            return None
        ref=hit.record_ref
        result=None
        if ref.entity_type=="hero_class" and ref.record_revision is not None and self.shell.hero_viewer_panel is not None:
            result=self.shell.open_hero_record(ref,self.index_revision)
        elif ref.entity_type in CATEGORY_BY_ENTITY and getattr(self.shell,"catalog_panel",None) is not None:
            # Non-hero categories open the shared catalog detail through its internal address.
            category=CATEGORY_BY_ENTITY[ref.entity_type]
            result=self.shell.open_address(record_address(category.category_id,ref.data_id,ref.source_id))
        if result is None or not result.supported:
            # Fall back to the main window's search for the exact DataID.
            if self.shell.read_panel is not None and self.bridge is not None and self.bridge.accepting:
                self.shell.search.setText(ref.data_id)
                self.shell.read_panel.enter_search()
        self.shell.showNormal()
        self.shell.raise_()
        self.shell.activateWindow()
        return result

    # -- pins ---------------------------------------------------------
    def pin_selected(self):
        hit=self.selected_hit()
        if hit is None:
            return False
        ref=hit.record_ref
        pin=QuickPin(ref.entity_type,ref.data_id[:MAX_PIN_TEXT],(hit.display_name or ref.data_id)[:MAX_PIN_TEXT])
        pins=self.current_layout().quick_pins
        if any(p.key==pin.key for p in pins) or len(pins)>=MAX_QUICK_PINS:
            self.status.setText(self.shell.ui("alpha.quick.pin_full") if len(pins)>=MAX_QUICK_PINS else self.shell.ui("alpha.quick.pinned"))
            return False
        result=self.layout_service.update(quick_pins=(*pins,pin))
        self.render_pins()
        return result.status is ResultStatus.OK

    def unpin_selected(self):
        row=self.pins.currentRow()
        pins=self.current_layout().quick_pins
        if not 0<=row<len(pins):
            return False
        result=self.layout_service.update(quick_pins=pins[:row]+pins[row+1:])
        self.render_pins()
        return result.status is ResultStatus.OK

    def use_pin(self,item=None):
        row=self.pins.currentRow()
        pins=self.current_layout().quick_pins
        if not 0<=row<len(pins):
            return False
        return self.search_for(pins[row].data_id)

    def render_pins(self):
        self.pins.clear()
        for pin in self.current_layout().quick_pins:
            item=QListWidgetItem(f"{pin.label} · {pin.entity_type}")
            item.setToolTip(pin.data_id)
            self.pins.addItem(item)
        self.update_buttons()

    def update_buttons(self,*_):
        hit=self.selected_hit()
        self.details.setEnabled(hit is not None)
        self.pin_button.setEnabled(hit is not None)
        self.unpin_button.setEnabled(self.pins.currentRow()>=0)
        self.search_button.setEnabled(self.bridge is not None)

    def present(self):
        self.show()
        self.raise_()
        self.activateWindow()
        self.query.setFocus()
        self.query.selectAll()
