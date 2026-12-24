"""P02 static hero viewer; backend projections only, no parsing or file access."""
from dd_viewer.frontend.ui_language import relabel_choice
from dd_viewer.frontend.components.wrap_row import WrapRow
from dd_viewer.frontend.components.state import DataState,present_status_badge,TaskProgress
from dd_viewer.frontend.components.primitives import add_exact_picker_rows
from dd_viewer.frontend.components.window_frame import dress
from PySide6.QtCore import Qt,QSize
from PySide6.QtGui import QIcon,QShortcut,QKeySequence
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,
    QLineEdit,QPlainTextEdit,QTabWidget,QCheckBox,QStyle,QDialog)
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.hero_viewer import StaticHeroViewer
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.models.viewer import RawPreview,ViewerDetail
from dd_viewer.shared.contracts.workspace_copy import CopyOperation
from dd_viewer.frontend.app.hero_image_preview import standing_label,preview
from dd_viewer.frontend.app.document_link import document_address
from dd_viewer.frontend.app.hero_mechanic_text import mechanic_lines
from dd_viewer.frontend.app.viewer_preview import declaration_preview_text
from dd_viewer.shared.models.related import RelationDirection


def hero_declaration_lines(detail,index_revision,ui,*,stale=False):
    """Render supplied class declarations, never infer a missing edge or game rule."""
    lines=[ui("alpha.declaration.observed_only"),ui("alpha.declaration.unverified")]
    fields=(("crit.effects","effect"),("deaths_door.buffs","buff"),
        ("deaths_door.recovery_buffs","buff"),("deaths_door.recovery_heart_attack_buffs","buff"))
    record=detail.record
    declarations=record.parsed_data.get("declared_references")
    if stale or record.metadata.get("stale") or not isinstance(declarations,tuple):
        return lines+[ui("display.state.unknown")]
    page=detail.related
    edges={}
    if page.index_revision==index_revision:
        for item in page.items:
            e=item.edge
            if (item.direction is RelationDirection.OUTGOING and e.from_ref==record.ref
                and e.index_revision==index_revision and e.evidence.file_ref in record.related_files):
                key=(e.target_type,e.target_data_id,e.evidence.span,str(e.evidence.raw_value))
                edges.setdefault(key,[]).append(e)
    remaining=100
    for name,target_type in fields:
        candidates=[d for d in declarations if isinstance(d,tuple) and len(d)==3 and d[0]==name]
        if len(candidates)!=1:
            lines.append(f"{name}: UNKNOWN")
            continue
        _,status,tokens=candidates[0]
        if status not in ("MISSING","EMPTY","DECLARED") or not isinstance(tokens,tuple) or (status=="DECLARED")!=bool(tokens):
            lines.append(f"{name}: UNKNOWN")
            continue
        lines.append(f"{name}: {status}")
        for token in tokens:
            if remaining<=0:
                lines.append("TRUNCATED")
                break
            remaining-=1
            if not isinstance(token,tuple) or len(token)!=3 or not all(isinstance(v,str) for v in token):
                lines.append("  UNKNOWN")
                continue
            raw,value,span=token
            matches=edges.get((target_type,value,span,raw),())
            resolution=matches[0].resolution.value if len(matches)==1 else "UNKNOWN"
            lines.append(f"  {target_type}: {value} | {resolution} | {span} | {raw}")
    if page.next_cursor is not None or page.index_revision!=index_revision:
        lines.append(ui("display.state.partial"))
    return lines


class HeroViewerPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.active=False
        self.task_id=None
        self.operation=None
        self.expected=None
        self.page=None
        self.snapshot=None
        self.stale=True
        self.picker_stale=True
        self.loaded_language=None
        self.requested_language=None
        self.requested_conditions=None
        self.shown_conditions=None
        self.message=""
        self.image=None
        self.skin_selection={}
        self.copy_dialog=None
        self.expected_file=None
        self.file_preview_data=None
        self.file_preview_key=None
        self.effect_dialog=None
        self.effect_detail_data=None
        self.expected_related=None
        self.expected_build=None
        layout=QVBoxLayout(self)
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.source=QComboBox()
        self.choices=QComboBox()
        self.choices.setMinimumWidth(230)
        self.choices.setIconSize(QSize(40,40))
        self.load=QPushButton()
        self.next=QPushButton()
        self.select=QPushButton()
        add_exact_picker_rows(layout,self.search,self.source,self.load,self.next,self.choices,self.select)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.task_progress=TaskProgress()
        layout.addWidget(self.task_progress)
        self.preview_row=WrapRow()
        self.static_preview_label=QLabel()
        self.preview_row.addWidget(self.static_preview_label)
        self.skin=QComboBox()
        self.skin.setIconSize(QSize(40,40))
        self.roster=QLabel()
        self.preview_row.addWidget(self.roster)
        self.preview_row.addWidget(self.skin)
        self.extended=QPushButton()
        self.extended.setEnabled(False)
        self.preview_row.addWidget(self.extended)
        self.document=QPushButton()
        self.document.setObjectName("heroDocument")
        self.document.clicked.connect(self.make_document)
        self.preview_row.addWidget(self.document)
        layout.addLayout(self.preview_row)
        self.tabs=QTabWidget()
        self.panes={}
        for key in ("Basic","Source","Raw","Localization","User Changes","Related"):
            text=QPlainTextEdit()
            text.setReadOnly(True)
            self.panes[key]=text
            self.tabs.addTab(text,key)
        related_page=QWidget()
        related_layout=QVBoxLayout(related_page)
        self.tabs.removeTab(self.tabs.indexOf(self.panes["Related"]))
        related_layout.addWidget(self.panes["Related"])
        self.files=QComboBox()
        self.open_file=QPushButton("Read committed file")
        self.import_file=QPushButton("Import selected → Workspace")
        for w in (self.files,self.open_file,self.import_file):related_layout.addWidget(w)
        self.file_preview=QPlainTextEdit()
        self.file_preview.setReadOnly(True)
        related_layout.addWidget(self.file_preview)
        self.tabs.addTab(related_page,self.shell.ui("tab.related"))
        self.build_pane=QPlainTextEdit()
        self.build_pane.setReadOnly(True)
        self.tabs.insertTab(1,self.build_pane,"Build preview")
        self.tabs.setTabEnabled(1,False)
        self.mechanic_pane=QPlainTextEdit()
        self.mechanic_pane.setReadOnly(True)
        self.tabs.insertTab(2,self.mechanic_pane,'Special mechanisms')
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic_pane),False)
        self.open_file.clicked.connect(self.read_file)
        self.import_file.clicked.connect(self.copy_file)
        self.files.currentIndexChanged.connect(self.file_changed)
        self.skill=QComboBox()
        self.level=QComboBox()
        self.action=QComboBox()
        choices=QHBoxLayout()
        for widget in (self.skill,self.level,self.action):
            choices.addWidget(widget)
        layout.addLayout(choices)
        ranks=QHBoxLayout()
        self.rank_labels={}
        for key in ("Launch","Target"):
            ranks.addWidget(QLabel(key))
            cells=[]
            for n in (1,2,3,4):
                label=QLabel(str(n))
                label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                label.setMinimumWidth(24)
                ranks.addWidget(label)
                cells.append(label)
            self.rank_labels[key]=cells
        self.range_note=QLabel()
        self.range_note.setTextFormat(Qt.TextFormat.PlainText)
        self.range_note.setWordWrap(True)
        ranks.addWidget(self.range_note,1)
        layout.addLayout(ranks)
        controls=WrapRow()
        self.hover=QCheckBox("Hover description")
        self.hover.setChecked(True)
        self.description=QPushButton("Description")
        self.pin_description=QCheckBox("Pin description")
        for widget in (self.hover,self.description,self.pin_description):controls.addWidget(widget)
        layout.addLayout(controls)
        self.effects=QComboBox()
        self.effect_detail=QPushButton('Open resolved effect / buff')
        controls.addWidget(self.effects)
        controls.addWidget(self.effect_detail)
        self.effects.currentIndexChanged.connect(self.update_buttons)
        self.effect_detail.clicked.connect(self.read_effect)
        self.skill_text=QPlainTextEdit()
        self.skill_text.setReadOnly(True)
        self.skill_text.setMaximumHeight(220)
        self.skill_text.hide()
        layout.addWidget(self.skill_text)
        layout.addWidget(self.tabs)
        self.load.clicked.connect(lambda:self.load_choices(None))
        self.next.clicked.connect(lambda:self.load_choices(self.page.next_cursor if self.page else None))
        self.search.returnPressed.connect(lambda:self.load_choices(None))
        self.search.textChanged.connect(self.invalidate_picker)
        self.source.currentIndexChanged.connect(self.source_changed)
        self.choices.currentIndexChanged.connect(self.update_buttons)
        self.select.clicked.connect(self.select_choice)
        self.skill.currentIndexChanged.connect(self.skill_changed)
        self.level.currentIndexChanged.connect(self.level_changed)
        self.skin.currentIndexChanged.connect(self.skin_changed)
        self.hover.toggled.connect(self.render_skill)
        self.description.clicked.connect(self.toggle_description)
        self.pin_description.toggled.connect(lambda checked:self.skill_text.setVisible(checked))
        self._escape=QShortcut(QKeySequence('Esc'),self)
        self._escape.activated.connect(self.close_description)
        self.action.currentIndexChanged.connect(self.render_skill)
        bridge.event.connect(self.update_buttons)
        bridge.completed.connect(self.completed)
        self.translate()
        self.hide()

    def t(self,ko,en):return self.shell.tr_pair(ko,en)
    def language(self):
        return self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language
    def translate(self):
        ui=self.shell.ui
        self.roster.setToolTip(ui("hint.roster_portrait_only"))
        for widget,key in ((self.static_preview_label,"label.static_preview_blocked_a03"),(self.hover,"label.hover_description"),(self.description,"label.description"),(self.pin_description,"label.pin_description"),(self.effect_detail,"alpha.ui.open_effect_buff")):
            widget.setText(ui(key))
        relabel_choice(self.files,None,self.shell.ui("field.select_exact_context_file"))
        relabel_choice(self.skin,None,self.shell.ui("field.skin_unknown"))
        relabel_choice(self.skill,None,self.shell.ui("field.select_skill"))
        relabel_choice(self.action,None,self.shell.ui("field.select_art_action_field"))
        relabel_choice(self.level,None,self.shell.ui("field.select_level"))
        self.tabs.setTabText(0,self.shell.ui("label.basic"))
        self.tabs.setTabText(1,self.shell.ui("tab.build_preview"))
        self.tabs.setTabText(2,self.shell.ui("tab.special_mechanisms"))
        self.tabs.setTabText(3,self.shell.ui("label.source"))
        self.tabs.setTabText(4,self.shell.ui("label.raw"))
        self.tabs.setTabText(5,self.shell.ui("label.localization"))
        self.tabs.setTabText(6,self.shell.ui("label.user_changes"))
        self.tabs.setTabText(7,self.shell.ui("tab.related"))
        if self.loaded_language is not None and self.loaded_language!=self.language():
            self.stale=True
            self.picker_stale=True
            self.clear_snapshot()
        old=self.source.currentData()
        self.source.blockSignals(True)
        self.source.clear()
        self.source.addItem(self.shell.ui("field.all_sources"),None)
        for s in SOURCE_TYPES:self.source.addItem(s.value,s.value)
        self.source.setCurrentIndex(max(0,self.source.findData(old)))
        self.source.blockSignals(False)
        self.search.setPlaceholderText(self.shell.ui("hint.hero_name_or_id"))
        self.load.setText(self.shell.ui("action.load_heroes"))
        self.next.setText(self.shell.ui("action.next"))
        self.select.setText(self.shell.ui("action.open_selected"))
        self.document.setText(self.shell.ui("alpha.document.send"))
        self.extended.setText(self.shell.ui("label.extended_mode_pending"))
        self.open_file.setText(self.shell.ui("action.read_committed_file"))
        self.import_file.setText(self.shell.ui("action.import_selected_workspace"))
        self.render_skill()
        if self.snapshot is not None:
            self.render_context_reports(self.snapshot)
            build=self.snapshot.build_snapshot
            report=build.mechanics if build is not None else self.snapshot.mechanics
            self.mechanic_pane.setPlainText("\n".join(mechanic_lines(report,self.shell.ui)))
            if build is not None:self.present_build(build,activate=False)
        self.render_file_preview()
        self.render_effect_dialog()

    def show_route(self,route):
        self.active=route=="hero.viewer"
        self.setVisible(self.active)
        if not self.active:
            self.close_description()
            if self.task_id is not None:
                self.bridge.cancel(self.task_id)
        self.update_buttons()

    def conditions(self):
        return self.search.text(),self.source.currentData(),self.language()

    def source_changed(self,*_):
        self.stale=True
        self.clear_snapshot()
        self.invalidate_picker()

    def invalidate_picker(self,*_):
        self.picker_stale=True
        self.update_buttons()

    def clear_snapshot(self):
        self.snapshot=None
        self.expected_build=None
        self.file_preview_data=None
        self.file_preview_key=None
        if self.effect_dialog is not None:self.effect_dialog.close()
        self.build_pane.clear()
        self.mechanic_pane.clear()
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic_pane),False)
        self.tabs.setTabEnabled(self.tabs.indexOf(self.build_pane),False)
        for pane in self.panes.values():pane.clear()
        for combo in (self.skill,self.level,self.action,self.skin,self.files,self.effects):
            combo.blockSignals(True)
            combo.clear()
            combo.blockSignals(False)
        self.skill_text.clear()
        self.file_preview.clear()
        self.close_description()
        self.roster.clear()
        for widget in (self.skill,self.level,self.action):widget.setToolTip('')
        self.paint_ranges(None)
        if self.image is not None:
            self.preview_row.removeWidget(self.image)
            self.image.deleteLater()
            self.image=None

    def update_buttons(self,*_):
        self.task_progress.present_owned(self.bridge.active,self.task_id)
        ready=self.active and self.task_id is None and self.bridge.accepting
        self.load.setEnabled(ready)
        self.next.setEnabled(ready and not self.picker_stale and self.page is not None and self.page.next_cursor is not None)
        self.select.setEnabled(ready and not self.picker_stale and self.choices.currentData() is not None)
        for widget in (self.search,self.source,self.choices):widget.setEnabled(ready)
        for widget in (self.skin,self.skill,self.level,self.action):widget.setEnabled(ready and self.snapshot is not None and not self.stale)
        current=ready and self.snapshot is not None and not self.stale
        self.files.setEnabled(current)
        self.open_file.setEnabled(current and self.files.currentData() is not None and self.files.currentData().fingerprint is not None)
        self.import_file.setEnabled(self.open_file.isEnabled() and self.shell.workspace_page is not None and self.copy_dialog is None)
        self.effects.setEnabled(current)
        self.effect_detail.setEnabled(current and self.effects.currentData() is not None)
        self.description.setEnabled(current)
        self.document.setVisible("document" in getattr(self.shell,"module_panels",{}))
        self.document.setEnabled(current)
        if self.copy_dialog is not None:self.copy_dialog.copy_panel.render()
        self.pin_description.setEnabled(self.description.isEnabled())
        present_status_badge(self.note,self.shell.ui("label.read_only_basic_static_viewer_spine_combat_calculation_unavailable")
            +(" | "+(self.shell.ui(self.message[0]).format(**self.message[1]) if isinstance(self.message,tuple) else self.shell.ui(self.message)) if self.message else ""),state=DataState.LOADING if self.task_id is not None else DataState.STALE if self.stale and self.snapshot is not None else None)

    def make_document(self):
        if self.snapshot is not None:
            ref=self.snapshot.detail.record.ref
            self.shell.open_address(document_address("hero",ref.data_id,ref.source_id))

    def submit(self,command,op):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        try:
            self.task_id=self.bridge.submit(command).operation_id
        except (ValueError,TypeError):
            self.message="status.request_rejected"
            self.update_buttons()
            return
        self.operation=op
        self.requested_language=self.language()
        self.update_buttons()

    def load_choices(self,cursor):
        s=self.source.currentData()
        types=SOURCE_TYPES if s is None else (next(x for x in SOURCE_TYPES if x.value==s),)
        self.picker_stale=True
        self.requested_conditions=self.conditions()
        self.submit(ReadCommand(R.VIEW_LIST,query=Query("hero_list",self.language(),text=self.search.text(),
            page_request=PageRequest(24,cursor)),source_types=types,roster_preview=True),"list")

    def select_choice(self):
        if self.select.isEnabled() and self.page is not None:
            self.open_exact(self.choices.currentData(),self.page.index_revision)

    def open_exact(self,ref,revision,build=None):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        self.clear_snapshot()
        self.stale=True
        self.expected=(ref,revision)
        self.expected_build=build
        self.submit(ReadCommand(R.HERO_DETAIL,record_ref=ref,expected_index_revision=revision,
            hero_language=self.language(),source_types=SOURCE_TYPES if build is not None else (ref.source,),build_handoff=build),"detail")

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.snapshot is not None or self.page is not None:
                self.stale=self.picker_stale=True
                self.clear_snapshot()
                self.update_buttons()
            return
        self.task_id=None
        op,self.operation=self.operation,None
        if op!='copy' and (not self.active or self.requested_language!=self.language()):
            self.update_buttons()
            return
        self.loaded_language=self.requested_language
        if op in ("file","effect","copy"):
            if op=="file" and isinstance(result.data,RawPreview) and result.data.file_ref==self.expected_file and result.revision is not None and result.revision.index_revision==self.expected[1]:
                self.file_preview_data=result.data
                self.file_preview_key=None
                self.render_file_preview()
            elif op=="effect" and isinstance(result.data,ViewerDetail) and result.data.record.ref==self.expected_related and result.revision is not None and result.revision.index_revision==self.expected[1] and not result.data.record.metadata["stale"]:
                dialog=QDialog(self)
                dialog.setWindowTitle(self.shell.ui("alpha.viewer.effect_buff_read_only"))
                layout=QVBoxLayout(dialog)
                raw=QPlainTextEdit()
                raw.setReadOnly(True)
                self.effect_dialog=dialog
                self.effect_detail_data=result.data
                dialog.detail_text=raw
                dialog.finished.connect(lambda _,d=dialog:self.clear_effect_dialog(d))
                self.render_effect_dialog()
                layout.addWidget(raw)
                dress(dialog)
                dialog.resize(700,480)
                dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose,True)
                dialog.open()
            elif op=="copy" and self.copy_dialog is not None:
                operation=self.copy_dialog.copy_panel.operation
                self.copy_dialog.copy_panel.completed(result)
                if operation in (CopyOperation.APPLY,CopyOperation.CANCEL) and self.shell.workspace_page is not None:
                    self.shell.workspace_page.copy_panel.adopt_hero_copy(result)
            else:
                self.message=result.errors[0].message_key if result.errors else "status.selection_unavailable"
                if op=="file":
                    self.file_preview_data=None
                    self.file_preview_key=self.message
                    self.render_file_preview()
                if result.status is ResultStatus.ERROR:
                    self.stale=True
                    self.picker_stale=True
            self.update_buttons()
            return
        if result.status in (ResultStatus.OK,ResultStatus.PARTIAL):
            if op=="list" and isinstance(result.data,Page) and all(isinstance(x,HeroCandidateItem) for x in result.data.items):
                self.page=result.data
                self.choices.clear()
                self.choices.addItem(self.shell.ui("action.select_hero"),None)
                for item in self.page.items:
                    if item.record_ref is not None and not item.candidate.stale:
                        ref=item.record_ref
                        default=item.images.default_skin_id if item.images else None
                        asset=next((x for x in item.images.roster if ref.data_id+"_"+x.palette==default),None) if item.images else None
                        self.choices.addItem(self.roster_icon(asset),f"{item.display_name or ref.data_id} | {ref.source.value} | {ref.source_id}",ref)
                self.shown_conditions=self.requested_conditions
                self.picker_stale=self.shown_conditions!=self.conditions()
                self.message=("label.candidates_value_value",{"page_items_count":len(self.page.items),"page_total":self.page.total if self.page.total is not None else "?"})
            elif op=="detail" and isinstance(result.data,StaticHeroViewer) and result.revision is not None and (result.data.detail.record.ref,result.revision.index_revision)==self.expected and result.data.build_snapshot==self.expected_build:
                self.snapshot=result.data
                self.stale=False
                self.message="field.partial_exact_source_snapshot"
                self.present()
            else:
                self.message="label.unexpected_response"
        else:
            self.message=result.errors[0].message_key if result.errors else result.status.value
        self.update_buttons()

    @staticmethod
    def fields(node,ui=None):
        from dd_viewer.frontend.ui_language import ui_text
        ui=ui or (lambda key:ui_text("en",key))
        return ui("label.value_line_value").format(node_name=node.name,node_line=node.line)+"\n".join(ui("label.value_value_line_value.e92e209d").format(f_name=f.name,value_1=' '.join(t.raw for t in f.values),f_line=f.line) for f in node.fields)

    def render_file_preview(self):
        raw=self.file_preview_data
        if raw is not None:
            ui=self.shell.ui
            self.file_preview.setPlainText(ui("status.value_committed_snapshot_value_bytes_value").format(file_ref_path=raw.file_ref.path,raw_byte_count=raw.byte_count,raw_parse_status=raw.parse_status)+(" | TRUNCATED" if raw.truncated else "")+"\n"+(raw.text if raw.text is not None else ui("status.text_unavailable_metadata_only")))
        elif self.file_preview_key is not None:
            self.file_preview.setPlainText(self.shell.ui(self.file_preview_key))

    def render_effect_dialog(self):
        if self.effect_dialog is not None and self.effect_detail_data is not None:
            self.effect_dialog.setWindowTitle(self.shell.ui("alpha.viewer.effect_buff_read_only"))
            self.effect_dialog.detail_text.setPlainText(declaration_preview_text(self.effect_detail_data,self.shell.ui))

    def clear_effect_dialog(self,dialog):
        if self.effect_dialog is dialog:
            self.effect_dialog=None
            self.effect_detail_data=None

    def render_context_reports(self,v):
        ui=self.shell.ui
        ref=v.detail.record.ref
        loc=v.detail.localization
        self.panes["Source"].setPlainText(ui("label.value_value_value_record_revision_value_index_revision_value").format(source_value=ref.source.value,ref_source_id=ref.source_id,ref_record_id=ref.record_id,ref_record_revision=ref.record_revision,value_1=self.expected[1]))
        raws=(*v.detail.raw_files,*((v.art_raw,) if v.art_raw else ()))
        self.panes["Raw"].setPlainText("\n\n".join(ui("status.value_value_value_bytes").format(file_ref_path=raw.file_ref.path,raw_parse_status=raw.parse_status,raw_byte_count=raw.byte_count)+(' | TRUNCATED' if raw.truncated else '')+f"\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in raws))
        self.panes["Localization"].setPlainText(ui("status.value_value_fallback_value").format(status_value=loc.status.value,loc_language=loc.language,loc_fallback_step=loc.fallback_step)+"\n"+"\n".join(e.text for e in loc.entries))
        self.panes["User Changes"].setPlainText(self.shell.ui("label.original_read_only_workspace_overlay_unavailable"))
        self.panes["Related"].setPlainText(ui("label.same_context_inventory_not_dependency_closure")+"\n"+("TRUNCATED\n" if not v.inventory_complete else "")+"\n".join(
            f"{f.file_type.value} | {f.read_status.value} | {f.path} | {f.fingerprint.digest if f.fingerprint else '?'}" for f in v.context_files)+"\n\n"+"\n".join(hero_declaration_lines(v.detail,self.expected[1],ui,stale=self.stale)))

    def present(self):
        v=self.snapshot
        record=v.detail.record
        ref=record.ref
        loc=v.detail.localization
        name=loc.entries[0].text if loc.status.value=="OK" and len(loc.entries)==1 else loc.display_id or ref.data_id
        stats=record.parsed_data.get("stat_fields",())
        self.panes["Basic"].setPlainText(name+"\n"+ref.data_id+"\n"+v.art_status+"\n"+"\n".join(
            f"{label}: {' / '.join(values) or '—'} [{field}; {unit}; {status}]" for label,field,values,unit,status in stats))
        self.render_context_reports(v)
        self.files.addItem(self.shell.ui("field.select_exact_context_file"),None)
        for file in v.context_files:self.files.addItem(file.path,file)
        self.image=standing_label(v.images.standing if v.images else None,self.shell.ui("alpha.hero_card.no_picture"))
        self.preview_row.insertWidget(0,self.image)
        self.skin.blockSignals(True)
        self.skin.addItem(self.shell.ui("field.skin_unknown"),None)
        if v.images:
            for image in v.images.roster:
                skin_id=ref.data_id+"_"+image.palette
                self.skin.addItem(self.roster_icon(image),f"{skin_id} | {image.status}",skin_id)
            preferred=self.skin_selection.get(ref,v.images.default_skin_id)
            chosen=self.skin.findData(preferred)
            self.skin.setCurrentIndex(chosen if chosen>=0 else max(0,self.skin.findData(v.images.default_skin_id)))
        self.skin.blockSignals(False)
        self.skin_changed(remember=False)
        self.skill.addItem(self.shell.ui("field.select_skill"),None)
        self.action.addItem(self.shell.ui("field.select_art_action_field"),None)
        build=v.build_snapshot
        selected=set(build.selection.skill_refs) if build is not None else None
        mechanics=build.mechanics if build is not None else v.mechanics
        self.mechanic_pane.setPlainText('\n'.join(mechanic_lines(mechanics,self.shell.ui)))
        self.tabs.setTabVisible(self.tabs.indexOf(self.mechanic_pane),mechanics is None or mechanics.discovery_status!='NOT_OBSERVED_IN_SUPPORTED_FIELDS')
        if build is not None:self.present_build(build)
        for skill in v.skills:
            if selected is not None and not any(level.record_ref in selected for level in skill.levels):continue
            loc=skill.localized_name
            label=loc.entries[0].text if loc is not None and loc.status.value=="OK" and len(loc.entries)==1 else skill.data_id
            self.skill.addItem(f"{label} | {skill.data_id} | {skill.kind} | {skill.status}",skill)
            if skill.action is not None:
                self.action.addItem(f"{skill.data_id} | {skill.action.animation}",skill.action)
        if v.projection is not None:
            # Equipment nodes are available as raw observations, not computed ranks.
            eq=[self.fields(n) for n in v.projection.info_nodes if n.name in ("weapon","armour")]
            self.panes["Basic"].appendPlainText(self.shell.ui("label.equipment_raw_fields")+"\n".join(eq))
        if build is not None and self.skill.count()>1:self.skill.setCurrentIndex(1)
        self.skill_changed()

    def present_build(self,build,activate=True):
        ui=self.shell.ui
        lines=[ui("field.virtual_build_value_index_value_input_generation_value").format(hero_ref_data_id=build.hero_ref.data_id,build_index_revision=build.index_revision,selection_generation=build.selection.generation),
            ui("label.mode_value_direct_mode_value_resolve_value").format(build_mode=build.mode,selection_direct_mode=build.selection.direct_mode,selection_resolve_level=build.selection.resolve_level),
            ui("status.final_calculation_unknown_execution_blocked_no_writeback")]
        for stat in build.stats:
            lines.append(ui("status.value_normal_unknown_direct_value").format(stat_name=stat.name,value_1=" / ".join(stat.direct_values) if stat.direct_values is not None else "NOT_ENTERED"))
        for skill in build.skills:
            for level in skill.levels:
                if level.record_ref is None or level.record_ref not in build.selection.skill_refs:continue
                lines.append(ui("field.value_level_value_value").format(skill_data_id=skill.data_id,level_level=level.level,record_ref_record_id=level.record_ref.record_id))
                for key,obs in (("label.launch",level.launch),("label.target",level.target)):
                    lines.append(f"  {ui(key)}: {obs.ranks} | {obs.faction} | {obs.selection} | {obs.status}")
        for ref in (build.selection.weapon,build.selection.armour,*build.selection.modifiers):
            if ref is not None:lines.append(f"{ref.entity_type} | {ref.data_id} | {ref.source_id} | {ref.record_id}")
        lines.append(ui("label.active_effects")+build.active_effects_status)
        if build.mechanics is not None:lines.extend(("",*mechanic_lines(build.mechanics,self.shell.ui)))
        self.build_pane.setPlainText('\n'.join(lines))
        index=self.tabs.indexOf(self.build_pane)
        self.tabs.setTabEnabled(index,True)
        if activate:self.tabs.setCurrentIndex(index)

    def file_changed(self,*_):
        self.file_preview_data=None
        self.file_preview_key=None
        self.file_preview.clear()
        self.update_buttons()

    def read_file(self):
        if self.open_file.isEnabled():
            self.expected_file=self.files.currentData()
            self.submit(ReadCommand(R.HERO_FILE,record_ref=self.expected[0],expected_index_revision=self.expected[1],
                hero_file=self.expected_file,source_types=(self.expected[0].source,)),"file")

    def read_effect(self):
        if self.effect_detail.isEnabled():
            self.expected_related=self.effects.currentData()
            self.submit(ReadCommand(R.DETAIL,record_ref=self.expected_related,expected_index_revision=self.expected[1],
                source_types=(self.expected_related.source,)),"effect")

    def copy_file(self):
        if not self.import_file.isEnabled():return
        from dd_viewer.frontend.app.hero_file_copy import HeroFileCopyDialog
        dialog=HeroFileCopyDialog(self,self.files.currentData())
        self.copy_dialog=dialog
        dialog.finished.connect(lambda *_:self.finish_copy(dialog))
        dialog.open()
        dialog.copy_panel.load()
        self.update_buttons()

    def finish_copy(self,dialog):
        if self.copy_dialog is dialog:
            self.copy_dialog=None
            self.update_buttons()
        dialog.deleteLater()

    def submit_hero_copy(self,dialog,intent):
        if self.copy_dialog is not dialog or not self.bridge.accepting or self.task_id is not None:return False
        if intent.operation is not CopyOperation.CANCEL and (self.stale or not self.active):return False
        if intent.operation is CopyOperation.APPLY and self.shell.workspace_page is not None:
            self.shell.workspace_page.copy_panel.possibly_dirty=True
        self.submit(ReadCommand(R.WORKSPACE,workspace=intent),"copy")
        return self.task_id is not None

    def roster_icon(self,asset):
        pix=preview(asset,40,40)
        return QIcon(pix) if pix is not None else self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon)

    def skin_changed(self,*_,remember=True):
        if self.snapshot is None:return
        ref=self.snapshot.detail.record.ref
        key=self.skin.currentData()
        if remember and key is None:
            self.skin_selection.pop(ref,None)
        if remember and key is not None:
            # Session-only explicit selection, bound to exact versioned class.
            if len(self.skin_selection)>=1000 and ref not in self.skin_selection:self.skin_selection.clear()
            self.skin_selection[ref]=key
        images=self.snapshot.images
        asset=next((x for x in images.roster if ref.data_id+"_"+x.palette==key),None) if images else None
        pix=preview(asset,85,85)
        self.roster.setPixmap(pix if pix is not None else self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon).pixmap(48,48))
        self.roster.setToolTip(self.shell.ui("hint.roster_only_value_value_default_value").format(value_1=key or "UNKNOWN",asset_status=asset.status if asset else "UNKNOWN",images_default_skin_id=images.default_skin_id if images else None))
        # Never change skill or action when the portrait changes.

    def toggle_description(self):
        if not self.skill_text.isHidden():
            self.close_description()
        else:
            self.skill_text.show()

    def close_description(self):
        self.pin_description.blockSignals(True)
        self.pin_description.setChecked(False)
        self.pin_description.blockSignals(False)
        self.skill_text.hide()

    def skill_changed(self,*_):
        skill=self.skill.currentData()
        if not self.pin_description.isChecked():self.skill_text.hide()
        self.level.blockSignals(True)
        self.level.clear()
        if skill is not None:
            self.level.addItem(self.shell.ui("field.select_level"),None)
            for value in skill.levels:
                if self.snapshot is not None and self.snapshot.build_snapshot is not None and value.record_ref not in self.snapshot.build_snapshot.selection.skill_refs:continue
                self.level.addItem(self.shell.ui("status.value_value_line_value").format(value_level=value.level if value.level is not None else "—",value_level_status=value.level_status,node_line=value.node.line),value)
            if self.level.count()>1:self.level.setCurrentIndex(1)
        self.level.blockSignals(False)
        self.level_changed()

    def level_changed(self,*_):
        skill=self.skill.currentData()
        self.action.blockSignals(True)
        self.action.setCurrentIndex(max(0,self.action.findData(skill.action)) if skill is not None and skill.action is not None else 0)
        self.action.blockSignals(False)
        self.render_skill()

    def paint_ranges(self,value):
        for key,obs in (("Launch",value.launch if value else None),("Target",value.target if value else None)):
            for i,label in enumerate(self.rank_labels[key],1):
                known=obs is not None and value.level_status=="RAW_OBSERVED" and obs.status=="DOCUMENTED_STATIC"
                active=known and i in obs.ranks
                label.setText(f"{i} ✓" if active else f"{i} —" if known else f"{i} ?")
                label.setStyleSheet("font-weight:bold; border:2px solid palette(highlight);" if active else "border:1px solid palette(mid);")
                detail=f"{self.shell.ui('label.launch' if key=='Launch' else 'label.target')} {label.text()} | "+(obs.status if obs else "UNKNOWN")
                label.setToolTip(detail)
                label.setAccessibleName(detail)
        self.range_note.setText(self.shell.ui("status.value_value_static_only").format(target_faction=value.target.faction,target_selection=value.target.selection) if value and value.level_status=="RAW_OBSERVED" else "UNKNOWN")

    def render_skill(self,*_):
        skill=self.skill.currentData()
        value=self.level.currentData()
        action=self.action.currentData()
        self.paint_ranges(value)
        prior=self.effects.currentData()
        self.effects.blockSignals(True)
        self.effects.clear()
        self.effects.addItem(self.shell.ui("alpha.viewer.effect_buff_references"),None)
        if value is not None:
            for related in value.effects:
                edge=related.edge
                self.effects.addItem(self.shell.ui("alpha.viewer.effect_ref").format(data_id=edge.target_data_id,resolution=edge.resolution.value),related.other_ref)
            for path in value.effect_buffs:
                for buff in path.buffs:
                    edge=buff.edge
                    self.effects.addItem(self.shell.ui("alpha.viewer.buff_ref").format(data_id=edge.target_data_id,resolution=edge.resolution.value),buff.other_ref)
        pos=self.effects.findData(prior)
        self.effects.setCurrentIndex(max(0,pos))
        self.effects.blockSignals(False)
        lines=[self.shell.ui("label.static_documented_syntax_only_no_combat_availability_or_calculated_eff")]
        if skill is not None:
            lines.append(f"{skill.kind}: {skill.data_id} | {skill.status}")
            loc=skill.localized_name
            if loc is not None:
                lines.append(self.shell.ui("label.name_xml_candidate_value_value_value_fallback_value").format(skill_localization_key=skill.localization_key,status_value=loc.status.value,loc_language=loc.language,loc_fallback_step=loc.fallback_step))
                lines.extend(e.text for e in loc.entries)
            if value is not None:
                lines.append(self.shell.ui("field.value_level_value_value.e0a8b946").format(info_ref_path=value.info_ref.path,value_level=value.level,value_level_status=value.level_status))
                lines.append(self.fields(value.node,self.shell.ui))
                lines.append(self.shell.ui("label.skill_recordref_value_value").format(record_ref_record_id=value.record_ref.record_id if value.record_ref else 'UNBOUND',value_binding_status=value.binding_status))
                lines.append(self.shell.ui("status.effects_coverage_value").format(value_1=self.shell.ui('alpha.viewer.complete_direct_claims') if value.effects_complete else 'UNKNOWN/PARTIAL'))
                for related in value.effects:
                    edge=related.edge
                    lines.append(self.shell.ui("label.effect_value_value_value_value").format(edge_target_data_id=edge.target_data_id,resolution_value=edge.resolution.value,evidence_span=edge.evidence.span,target_ref_record_id=edge.target_ref.record_id if edge.target_ref else '—'))
                for path in value.effect_buffs:
                    lines.append(self.shell.ui("alpha.viewer.effect_buff_path").format(data_id=path.effect.edge.target_data_id,coverage=path.coverage))
                    for buff in path.buffs:
                        edge=buff.edge
                        lines.append("  "+self.shell.ui("alpha.viewer.buff_ref").format(data_id=edge.target_data_id,resolution=edge.resolution.value)+f" | {edge.evidence.file_ref.path}:{edge.evidence.span} | {edge.target_ref.record_id if edge.target_ref else '—'}")
                for key,obs in (("label.launch",value.launch),("label.target",value.target)):
                    lines.append(f"{self.shell.ui(key)}: {obs.status} | {obs.ranks} | {obs.faction} | {obs.selection} | {obs.rule}")
            if skill.action is None:lines.append(self.shell.ui("status.action_fx_link_unavailable_or_ambiguous"))
        if action is not None:
            lines.append(self.shell.ui("label.selected_art_action_value_value_not_verified_playback").format(action_animation=action.animation,art_ref_path=action.art_ref.path))
            lines.append(self.fields(action.node,self.shell.ui))
        lines.append(self.shell.ui("status.skill_description_translation_engine_effect_semantics_domain_routes_un"))
        text="\n\n".join(lines)
        self.skill_text.setPlainText(text)
        # Escape markup from data before displaying Qt's potentially rich tooltip.
        import html
        tip="<pre>"+html.escape(text[:4000])+"</pre>" if self.hover.isChecked() else ""
        for widget in (self.skill,self.level,self.action):widget.setToolTip(tip)
        self.update_buttons()
