"""P02 static hero viewer; backend projections only, no parsing or file access."""
from PySide6.QtCore import Qt,QSize
from PySide6.QtGui import QIcon,QShortcut,QKeySequence
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,
    QLineEdit,QPlainTextEdit,QTabWidget,QCheckBox,QStyle)
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.hero_viewer import StaticHeroViewer
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.frontend.app.hero_image_preview import standing_label,preview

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
        layout=QVBoxLayout(self)
        row=QHBoxLayout()
        self.search=QLineEdit()
        self.search.setMaxLength(256)
        self.source=QComboBox()
        self.choices=QComboBox()
        self.choices.setMinimumWidth(230)
        self.choices.setIconSize(QSize(40,40))
        self.load=QPushButton()
        self.next=QPushButton()
        self.select=QPushButton()
        for widget in (self.search,self.source,self.load,self.next,self.choices,self.select):
            row.addWidget(widget)
        layout.addLayout(row)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.preview_row=QHBoxLayout()
        self.preview_row.addWidget(QLabel("Static preview / BLOCKED_A03"))
        self.skin=QComboBox()
        self.skin.setIconSize(QSize(40,40))
        self.roster=QLabel()
        self.roster.setToolTip('Roster portrait only')
        self.preview_row.addWidget(self.roster)
        self.preview_row.addWidget(self.skin)
        self.extended=QPushButton()
        self.extended.setEnabled(False)
        self.preview_row.addWidget(self.extended)
        layout.addLayout(self.preview_row)
        self.tabs=QTabWidget()
        self.panes={}
        for key in ("Basic","Source","Raw","Localization","User Changes","Related"):
            text=QPlainTextEdit()
            text.setReadOnly(True)
            self.panes[key]=text
            self.tabs.addTab(text,key)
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
        ranks.addWidget(self.range_note,1)
        layout.addLayout(ranks)
        controls=QHBoxLayout()
        self.hover=QCheckBox("Hover description")
        self.hover.setChecked(True)
        self.description=QPushButton("Description")
        self.pin_description=QCheckBox("Pin description")
        for widget in (self.hover,self.description,self.pin_description):controls.addWidget(widget)
        layout.addLayout(controls)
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
        if self.loaded_language is not None and self.loaded_language!=self.language():
            self.stale=True
            self.picker_stale=True
            self.clear_snapshot()
        old=self.source.currentData()
        self.source.blockSignals(True)
        self.source.clear()
        self.source.addItem(self.t("전체 출처","All sources"),None)
        for s in SOURCE_TYPES:self.source.addItem(s.value,s.value)
        self.source.setCurrentIndex(max(0,self.source.findData(old)))
        self.source.blockSignals(False)
        self.search.setPlaceholderText(self.t("영웅 이름 / ID","Hero name / ID"))
        self.load.setText(self.t("목록 조회","Load heroes"))
        self.next.setText(self.t("다음","Next"))
        self.select.setText(self.t("선택 조회","Open selected"))
        self.extended.setText(self.t("확장 모드 (미지원)","Extended mode (pending)"))
        self.update_buttons()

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
        for pane in self.panes.values():pane.clear()
        for combo in (self.skill,self.level,self.action,self.skin):
            combo.blockSignals(True)
            combo.clear()
            combo.blockSignals(False)
        self.skill_text.clear()
        self.close_description()
        self.roster.clear()
        for widget in (self.skill,self.level,self.action):widget.setToolTip('')
        self.paint_ranges(None)
        if self.image is not None:
            self.preview_row.removeWidget(self.image)
            self.image.deleteLater()
            self.image=None

    def update_buttons(self,*_):
        ready=self.active and self.task_id is None and self.bridge.accepting
        self.load.setEnabled(ready)
        self.next.setEnabled(ready and not self.picker_stale and self.page is not None and self.page.next_cursor is not None)
        self.select.setEnabled(ready and not self.picker_stale and self.choices.currentData() is not None)
        for widget in (self.search,self.source,self.choices):widget.setEnabled(ready)
        for widget in (self.skin,self.skill,self.level,self.action):widget.setEnabled(ready and self.snapshot is not None and not self.stale)
        self.description.setEnabled(ready and self.snapshot is not None and not self.stale)
        self.pin_description.setEnabled(self.description.isEnabled())
        self.note.setText(self.t("읽기 전용 · 기본 정적 뷰어 · Spine/전투 계산 미지원","READ ONLY · basic static viewer · Spine/combat calculation unavailable")
            +(" | "+self.message if self.message else ""))

    def submit(self,command,op):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        try:
            self.task_id=self.bridge.submit(command).operation_id
        except (ValueError,TypeError):
            self.message="request rejected"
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

    def open_exact(self,ref,revision):
        if not self.active or self.task_id is not None or not self.bridge.accepting:return
        self.clear_snapshot()
        self.stale=True
        self.expected=(ref,revision)
        self.submit(ReadCommand(R.HERO_DETAIL,record_ref=ref,expected_index_revision=revision,
            hero_language=self.language(),source_types=(ref.source,)),"detail")

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.snapshot is not None or self.page is not None:
                self.stale=self.picker_stale=True
                self.clear_snapshot()
                self.update_buttons()
            return
        self.task_id=None
        op,self.operation=self.operation,None
        if not self.active or self.requested_language!=self.language():
            self.update_buttons()
            return
        self.loaded_language=self.requested_language
        if result.status in (ResultStatus.OK,ResultStatus.PARTIAL):
            if op=="list" and isinstance(result.data,Page) and all(isinstance(x,HeroCandidateItem) for x in result.data.items):
                self.page=result.data
                self.choices.clear()
                self.choices.addItem(self.t("영웅 선택","Select hero"),None)
                for item in self.page.items:
                    if item.record_ref is not None and not item.candidate.stale:
                        ref=item.record_ref
                        default=item.images.default_skin_id if item.images else None
                        asset=next((x for x in item.images.roster if ref.data_id+"_"+x.palette==default),None) if item.images else None
                        self.choices.addItem(self.roster_icon(asset),f"{item.display_name or ref.data_id} | {ref.source.value} | {ref.source_id}",ref)
                self.shown_conditions=self.requested_conditions
                self.picker_stale=self.shown_conditions!=self.conditions()
                self.message=f"Candidates: {len(self.page.items)} / {self.page.total if self.page.total is not None else '?'}"
            elif op=="detail" and isinstance(result.data,StaticHeroViewer) and result.revision is not None and (result.data.detail.record.ref,result.revision.index_revision)==self.expected:
                self.snapshot=result.data
                self.stale=False
                self.message="PARTIAL / exact source snapshot"
                self.present()
            else:
                self.message="unexpected response"
        else:
            self.message=result.errors[0].message_key if result.errors else result.status.value
        self.update_buttons()

    @staticmethod
    def fields(node):
        return f"{node.name} @ line {node.line}\n"+"\n".join(f"  .{f.name} {' '.join(t.raw for t in f.values)} [line {f.line}]" for f in node.fields)

    def present(self):
        v=self.snapshot
        record=v.detail.record
        ref=record.ref
        loc=v.detail.localization
        name=loc.entries[0].text if loc.status.value=="OK" and len(loc.entries)==1 else ref.data_id
        stats=record.parsed_data.get("stat_fields",())
        self.panes["Basic"].setPlainText(name+"\n"+ref.data_id+"\n"+v.art_status+"\n"+"\n".join(
            f"{label}: {' / '.join(values) or '—'} [{field}; {unit}; {status}]" for label,field,values,unit,status in stats))
        self.panes["Source"].setPlainText(f"{ref.source.value}\n{ref.source_id}\n{ref.record_id}\nRecord revision: {ref.record_revision}\nIndex revision: {self.expected[1]}")
        raws=(*v.detail.raw_files,*((v.art_raw,) if v.art_raw else ()))
        self.panes["Raw"].setPlainText("\n\n".join(f"{raw.file_ref.path} | {raw.parse_status} | {raw.byte_count} bytes"+(' | TRUNCATED' if raw.truncated else '')+f"\n{raw.text if raw.text is not None else 'UNAVAILABLE'}" for raw in raws))
        self.panes["Localization"].setPlainText(f"{loc.status.value} | {loc.language} | fallback {loc.fallback_step}\n"+"\n".join(e.text for e in loc.entries))
        self.panes["User Changes"].setPlainText(self.t("원본 조회 전용 · Workspace 변경값 연동 미지원","Original read only · Workspace overlay unavailable"))
        self.panes["Related"].setPlainText("Same-context inventory (not dependency closure)\n"+("TRUNCATED\n" if not v.inventory_complete else "")+"\n".join(
            f"{f.file_type.value} | {f.read_status.value} | {f.path} | {f.fingerprint.digest if f.fingerprint else '?'}" for f in v.context_files))
        self.image=standing_label(v.images.standing if v.images else None,"BLOCKED_A03")
        self.preview_row.insertWidget(0,self.image)
        self.skin.blockSignals(True)
        self.skin.addItem("Skin / unknown",None)
        if v.images:
            for image in v.images.roster:
                skin_id=ref.data_id+"_"+image.palette
                self.skin.addItem(self.roster_icon(image),f"{skin_id} | {image.status}",skin_id)
            preferred=self.skin_selection.get(ref,v.images.default_skin_id)
            chosen=self.skin.findData(preferred)
            self.skin.setCurrentIndex(chosen if chosen>=0 else max(0,self.skin.findData(v.images.default_skin_id)))
        self.skin.blockSignals(False)
        self.skin_changed(remember=False)
        self.skill.addItem("Select skill",None)
        self.action.addItem("Select art action field",None)
        for skill in v.skills:
            self.skill.addItem(f"{skill.kind} | {skill.data_id} | {skill.status}",skill)
            if skill.action is not None:
                self.action.addItem(f"{skill.data_id} | {skill.action.animation}",skill.action)
        if v.projection is not None:
            # Equipment nodes are available as raw observations, not computed ranks.
            eq=[self.fields(n) for n in v.projection.info_nodes if n.name in ("weapon","armour")]
            self.panes["Basic"].appendPlainText("\n\nEquipment raw fields:\n"+"\n".join(eq))
        self.skill_changed()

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
        self.roster.setToolTip(f"Roster only | {key or 'UNKNOWN'} | {asset.status if asset else 'UNKNOWN'} | default {images.default_skin_id if images else None}")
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
            self.level.addItem("Select level",None)
            for value in skill.levels:
                self.level.addItem(f"{value.level if value.level is not None else '—'} | {value.level_status} | line {value.node.line}",value)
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
                label.setText(str(i) if known else "?")
                label.setStyleSheet("font-weight:bold; border:2px solid palette(highlight);" if active else "border:1px solid palette(mid);")
                label.setToolTip(obs.status if obs else "UNKNOWN")
        self.range_note.setText(f"{value.target.faction} / {value.target.selection} · static only" if value and value.level_status=="RAW_OBSERVED" else "UNKNOWN")

    def render_skill(self,*_):
        skill=self.skill.currentData()
        value=self.level.currentData()
        action=self.action.currentData()
        self.paint_ranges(value)
        lines=["Static documented syntax only; no combat availability or calculated effect."]
        if skill is not None:
            lines.append(f"{skill.kind}: {skill.data_id} | {skill.status}")
            if value is not None:
                lines.append(f"{value.info_ref.path} | level {value.level} | {value.level_status}")
                lines.append(self.fields(value.node))
                for key,obs in (("Launch",value.launch),("Target",value.target)):
                    lines.append(f"{key}: {obs.status} | {obs.ranks} | {obs.faction} | {obs.selection} | {obs.rule}")
            if skill.action is None:lines.append("Action/FX link unavailable or ambiguous")
        if action is not None:
            lines.append(f"Selected art action: {action.animation} | {action.art_ref.path} | not verified playback")
            lines.append(self.fields(action.node))
        lines.append("Skill localization key / effect resolution / related route not verified.")
        text="\n\n".join(lines)
        self.skill_text.setPlainText(text)
        # Escape markup from data before displaying Qt's potentially rich tooltip.
        import html
        tip="<pre>"+html.escape(text[:4000])+"</pre>" if self.hover.isChecked() else ""
        for widget in (self.skill,self.level,self.action):widget.setToolTip(tip)
