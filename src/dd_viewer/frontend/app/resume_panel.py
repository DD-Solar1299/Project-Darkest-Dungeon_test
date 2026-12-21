"""SCN-RESUME "Continue Playing" page (CR-UX-SCN-001 SCN-RESUME-001~006).

Reads the chosen Save profile folder only when the user presses Read/Re-read; nothing
refreshes in the background and nothing is written to the Save. Each value shows the file it
came from and that file's time; values the Save does not provide show as unknown. User notes
and the risk threshold are stored in app data through ResumeService.
"""
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor,QFont
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,QHeaderView,
    QSpinBox,QFileDialog,QPlainTextEdit,QAbstractItemView)
from dd_viewer.frontend.components.primitives import ActionButton,IntentToolButton,TextField,label as plain_label
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.resume import MAX_NOTE,MAX_HERO_NOTE

COLUMNS=("name","class","status","hp","stress","quirks","note")
JUMPS=("dungeon.viewer","curio.list","monster.list")


class ResumePanel(QWidget):
    def __init__(self,shell,service):
        super().__init__()
        self.shell,self.service=shell,service
        self.setObjectName("resumePanel")
        self.summary=None
        self.result=None
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.read_only=plain_label()
        root.addWidget(self.read_only)
        row=QHBoxLayout()
        self.folder=plain_label(wrap=False)
        self.folder.setObjectName("resumeFolder")
        self.folder.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        row.addWidget(self.folder,1)
        self.choose=ActionButton()
        self.choose.setObjectName("resumeChoose")
        self.choose.clicked.connect(self.choose_folder)
        self.reread=ActionButton(role="primary")
        self.reread.setObjectName("resumeRead")
        self.reread.clicked.connect(self.read)
        row.addWidget(self.choose)
        row.addWidget(self.reread)
        root.addLayout(row)
        self.status=plain_label()
        self.status.setObjectName("resumeStatus")
        root.addWidget(self.status)
        self.sources=plain_label()
        self.sources.setObjectName("resumeSources")
        root.addWidget(self.sources)
        self.overview=plain_label()
        self.overview.setObjectName("resumeOverview")
        root.addWidget(self.overview)
        threshold=QHBoxLayout()
        self.threshold_label=plain_label(wrap=False)
        threshold.addWidget(self.threshold_label)
        self.threshold=QSpinBox()
        self.threshold.setObjectName("resumeThreshold")
        self.threshold.setRange(0,200)
        self.threshold.setValue(self.notes().stress_threshold)
        self.threshold.valueChanged.connect(self.set_threshold)
        threshold.addWidget(self.threshold)
        threshold.addStretch(1)
        self.jump_buttons={}
        for route in JUMPS:
            button=IntentToolButton("",lambda checked=False,r=route:self.shell.open_address("dd1://"+r))
            button.setObjectName("resumeJump_"+route)
            threshold.addWidget(button)
            self.jump_buttons[route]=button
        root.addLayout(threshold)
        self.table=QTableWidget(0,len(COLUMNS))
        self.table.setObjectName("resumeHeroes")
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self.hero_selected)
        self.table.setMinimumHeight(220)
        root.addWidget(self.table)
        hero_row=QHBoxLayout()
        self.hero_note=TextField()
        self.hero_note.setObjectName("resumeHeroNote")
        self.hero_note.setMaxLength(MAX_HERO_NOTE)
        self.hero_note.returnPressed.connect(self.save_hero_note)
        self.hero_note_save=ActionButton()
        self.hero_note_save.setObjectName("resumeHeroNoteSave")
        self.hero_note_save.clicked.connect(self.save_hero_note)
        hero_row.addWidget(self.hero_note,1)
        hero_row.addWidget(self.hero_note_save)
        root.addLayout(hero_row)
        self.note_label=plain_label()
        root.addWidget(self.note_label)
        self.note=QPlainTextEdit()
        self.note.setObjectName("resumeNote")
        self.note.setMaximumHeight(110)
        self.note.setPlainText(self.notes().note)
        root.addWidget(self.note)
        note_row=QHBoxLayout()
        self.note_save=ActionButton()
        self.note_save.setObjectName("resumeNoteSave")
        self.note_save.clicked.connect(self.save_note)
        note_row.addWidget(self.note_save)
        self.note_status=plain_label(wrap=False)
        note_row.addWidget(self.note_status,1)
        root.addLayout(note_row)
        self.hide()

    # -- state --------------------------------------------------------
    def notes(self):
        return self.service.notes().data

    def _update_notes(self,**changes):
        result=self.service.update_notes(**changes)
        self.note_status.setText(self.shell.ui("alpha.resume.saved") if result.status is ResultStatus.OK
                                 else self.shell.ui("alpha.resume.not_saved"))
        return result

    def set_folder(self,folder):
        result=self._update_notes(save_folder=folder or None)
        self.render()
        return result

    def choose_folder(self):
        start=self.notes().save_folder or ""
        folder=QFileDialog.getExistingDirectory(self,self.shell.ui("alpha.resume.choose"),start)
        if folder:
            self.set_folder(folder)
            self.read()

    def set_threshold(self,value):
        self._update_notes(stress_threshold=int(value))
        self.render_table()

    def save_note(self):
        return self._update_notes(note=self.note.toPlainText()[:MAX_NOTE])

    def selected_hero(self):
        row=self.table.currentRow()
        heroes=self.summary.heroes if self.summary is not None and self.summary.heroes else ()
        return heroes[row] if 0<=row<len(heroes) else None

    def hero_selected(self):
        hero=self.selected_hero()
        self.hero_note.setEnabled(hero is not None)
        self.hero_note_save.setEnabled(hero is not None)
        self.hero_note.setText(self.notes().hero_note(hero.roster_id) if hero is not None else "")

    def save_hero_note(self):
        hero=self.selected_hero()
        if hero is None:
            return None
        row=self.table.currentRow()
        notes=self.notes()
        result=self._update_notes(hero_notes=notes.with_hero_note(hero.roster_id,self.hero_note.text().strip()))
        self.render_table()
        self.table.selectRow(row)
        return result

    def read(self):
        """Manual read only (SCN-RESUME: no automatic refresh)."""
        folder=self.notes().save_folder
        if not folder:
            self.status.setText(self.shell.ui("alpha.resume.no_folder"))
            return None
        self.result=self.service.read(folder)
        self.summary=self.result.data if self.result.status in (ResultStatus.OK,ResultStatus.PARTIAL) else None
        self.render()
        return self.result

    # -- presentation -------------------------------------------------
    def unknown(self):
        return self.shell.ui("alpha.resume.unknown")

    def fmt(self,value):
        if value is None:
            return self.unknown()
        if isinstance(value,float):
            return f"{value:g}"
        return str(value)

    def risky(self,hero):
        threshold=self.notes().stress_threshold
        return hero.status=="dead" or (hero.stress is not None and hero.stress>=threshold)

    def render(self):
        ui=self.shell.ui
        folder=self.notes().save_folder
        self.folder.setText(folder or ui("alpha.resume.no_folder"))
        self.folder.setToolTip(folder or "")
        self.reread.setEnabled(bool(folder))
        if self.result is None:
            self.status.setText(ui("alpha.resume.press_read") if folder else ui("alpha.resume.no_folder"))
        elif self.result.status is ResultStatus.ERROR:
            self.status.setText(ui("alpha."+self.result.errors[0].message_key))
        else:
            key="alpha.resume.read_ok" if self.result.status is ResultStatus.OK else "alpha.resume.read_partial"
            self.status.setText(ui(key).format(time=datetime.now().strftime("%H:%M:%S")))
        lines=[]
        if self.summary is not None:
            for info in self.summary.files:
                state=ui("alpha.resume.file_"+info.state)
                when=info.modified.replace("T"," ")[:19]+" UTC" if info.modified else ""
                lines.append(f"{info.name}: {state} {when}".rstrip())
        self.sources.setText("\n".join(lines))
        self.sources.setVisible(bool(lines))
        self.overview.setText(self.overview_text() if self.summary is not None else "")
        self.overview.setVisible(self.summary is not None)
        self.render_table()

    def overview_text(self):
        ui,s=self.shell.ui,self.summary
        weeks=self.fmt(s.weeks)
        if s.resources is None:
            resources=self.unknown()
        else:
            resources=", ".join(f"{k} {v}" for k,v in s.resources) or "—"
        m=s.last_mission
        if m is None:
            mission=self.unknown()
        else:
            dungeon=m.dungeon or (f"#{m.dungeon_hash}" if m.dungeon_hash is not None else self.unknown())
            result=self.unknown() if m.success is None else ui("alpha.resume.success" if m.success else "alpha.resume.failure")
            party=", ".join(name+(" †" if died else "") for name,died in m.heroes) or "—"
            mission=f"{dungeon} · {result} · {party}"
        return "\n".join((ui("alpha.resume.weeks").format(value=weeks),ui("alpha.resume.resources").format(value=resources),
                          ui("alpha.resume.last_mission").format(value=mission)))

    def render_table(self):
        ui=self.shell.ui
        heroes=self.summary.heroes if self.summary is not None and self.summary.heroes is not None else ()
        self.table.setRowCount(len(heroes))
        notes=self.notes()
        for row,hero in enumerate(heroes):
            quirks=self.unknown() if hero.quirks is None else ", ".join(q.quirk_id+(" 🔒" if q.locked else "") for q in hero.quirks)
            hero_class=hero.hero_class or (f"#{hero.class_hash}" if hero.class_hash is not None else self.unknown())
            status=ui("alpha.resume.status."+hero.status) if hero.status else self.unknown()
            if hero.in_last_party:
                status+=" · "+ui("alpha.resume.last_party")
            values=(hero.name or self.unknown(),hero_class,status,self.fmt(hero.hp),self.fmt(hero.stress),quirks,
                    notes.hero_note(hero.roster_id))
            risky=self.risky(hero)
            for column,value in enumerate(values):
                item=QTableWidgetItem(("⚠ " if risky and column==0 else "")+value)
                item.setToolTip("persist.roster.json")
                if risky:
                    font=QFont(item.font());font.setBold(True);item.setFont(font)
                    item.setForeground(QColor("#e06c5a"))
                self.table.setItem(row,column,item)
        if self.summary is not None and self.summary.heroes is None:
            self.table.setRowCount(0)
        self.hero_selected()

    def translate(self):
        ui=self.shell.ui
        self.read_only.setText(ui("alpha.resume.read_only"))
        for button,key in ((self.choose,"alpha.resume.choose"),(self.reread,"alpha.resume.read"),
                           (self.hero_note_save,"alpha.resume.save_hero_note"),(self.note_save,"alpha.resume.save_note")):
            button.setText(ui(key));button.setAccessibleName(ui(key))
        self.threshold_label.setText(ui("alpha.resume.threshold"))
        self.threshold.setAccessibleName(ui("alpha.resume.threshold"))
        self.note_label.setText(ui("alpha.resume.note"))
        self.note.setAccessibleName(ui("alpha.resume.note"))
        self.hero_note.setPlaceholderText(ui("alpha.resume.hero_note"))
        self.hero_note.setAccessibleName(ui("alpha.resume.hero_note"))
        self.table.setHorizontalHeaderLabels([ui("alpha.resume.col."+c) for c in COLUMNS])
        service=self.shell.state.service
        for route,button in self.jump_buttons.items():
            target=service.route(route)
            text=self.shell.route_label(target) if target else route
            supported=service.resolve_menu(route).supported
            button.setText(text)
            button.setEnabled(supported)
            button.setToolTip(text if supported or target is None else text+" — "+self.shell.reason(target.support))
            button.setAccessibleName(text)
        self.render()

    def show_route(self,route):
        self.setVisible(route=="resume")
