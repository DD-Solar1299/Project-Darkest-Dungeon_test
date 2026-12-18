"""P02 read-only hero file candidate screen. No parser, filesystem or database."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QScrollArea,QLabel,
    QPushButton,QComboBox,QLineEdit,QDialog,QPlainTextEdit)
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.models.identity import SourceType

class HeroListPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.active=False
        self.task_id=None
        self.page=None
        self.stale=True
        self._columns=0
        self._items=()
        self.error_key=None
        self._requested_language=None
        self._shown_language=None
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
        for w in (self.search,self.source,self.order,self.mode,self.reference,self.refresh,self.next):
            row.addWidget(w)
        layout.addLayout(row)
        self.note=QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.scroll=QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.body=QWidget()
        self.grid=QGridLayout(self.body)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop|Qt.AlignmentFlag.AlignLeft)
        self.scroll.setWidget(self.body)
        layout.addWidget(self.scroll)
        self.refresh.clicked.connect(lambda:self.request(None))
        self.next.clicked.connect(lambda:self.request(self.page.next_cursor if self.page else None))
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
        for combo,options in ((self.source,[(self.t("전체","All"),None),*((s.value,s) for s in SOURCE_TYPES)]),
                              (self.order,[(self.t("후보 이름 ↑","Candidate name ↑"),"candidate_name"),(self.t("후보 이름 ↓","Candidate name ↓"),"-candidate_name")]),
                              (self.mode,[(self.t("그리드","Grid"),"grid"),(self.t("횡스크롤","Horizontal"),"horizontal")]),
                              (self.reference,[(self.t("참조 언어 없음","No reference language"),None),("English","english"),("한국어","koreana")])):
            old=combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            for text,value in options: combo.addItem(text,value)
            combo.setCurrentIndex(max(0,combo.findData(old)))
            combo.blockSignals(False)
        self.search.setPlaceholderText(self.t("파일 경로 후보 검색","Search candidate file paths"))
        self.refresh.setText(self.t("목록 조회","Load list"))
        self.next.setText(self.t("다음 페이지","Next page"))
        self.render()

    def show_route(self,route):
        self.active=route=="hero.list"
        self.setVisible(self.active)
        self.update_buttons()

    def invalidate(self,*_):
        self.stale=True
        self.error_key=None
        self.render()

    def update_buttons(self,*_):
        ready=self.active and self.task_id is None and self.bridge.accepting
        self.refresh.setEnabled(ready)
        self.next.setEnabled(ready and not self.stale and self.page is not None and self.page.next_cursor is not None)
        self.search.setEnabled(ready)
        self.source.setEnabled(ready)
        self.order.setEnabled(ready)
        self.reference.setEnabled(ready)
        for i in range(self.grid.count()):
            w=self.grid.itemAt(i).widget()
            if w is not None: w.setEnabled(ready and not self.stale)

    def request(self,cursor):
        if not self.active or self.task_id is not None or not self.bridge.accepting:
            return
        source=self.source.currentData()
        types=SOURCE_TYPES if source is None else (SourceType(source),)
        lang=self.game_language()
        self._requested_language=lang
        filters={"reference_language":self.reference.currentData()} if self.reference.currentData() else {}
        cmd=ReadCommand(ReadOperation.VIEW_LIST,query=Query("hero_candidates",lang,text=self.search.text(),filters=filters,
            sort=(self.order.currentData(),),page_request=PageRequest(24,cursor)),source_types=types)
        try:
            self.task_id=self.bridge.submit(cmd).operation_id
        except (ValueError,TypeError):
            self.error_key='hero.request_rejected'
        else:
            self.error_key=None
        self.stale=True
        self.render()

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.page is not None:
                self.stale=True
            self.render()
            return
        self.task_id=None
        if result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and isinstance(result.data,Page) and all(isinstance(x,HeroCandidateItem) for x in result.data.items):
            self.page=result.data
            self._items=self.page.items
            self._shown_language=self._requested_language
            self.stale=self._shown_language!=self.game_language()
            self.error_key=None
        else:
            self.stale=True
            self.error_key=result.errors[0].message_key if result.errors else result.status.value
        self.render()

    def render(self):
        msg=self.t("읽기 전용 · 클래스 정의/미확인 후보 · 원문 스탯 · 게임 계산/이미지 미검증",
                   "READ ONLY · class definitions/unbound candidates · raw stats · game calculations/images unverified")
        if self.task_id is not None: msg+=" | "+self.t("조회 중","Loading")
        elif self.stale: msg+=" | "+self.t("조회 필요 / 이전 결과","Refresh required / historical results")
        elif self.page is not None:
            msg+=f" | {len(self.page.items)} / "+(str(self.page.total) if self.page.total is not None else "?")
            msg+=f" | rev {self.page.index_revision}"
        if self.error_key:
            msg+=' | '+self.error_key
        if self.page is not None and not self.stale and self.page.total==0:
            msg+=' | '+self.t('해당 파일 후보 없음','No matching file candidates')
        self.note.setText(msg)
        self.render_items()

    def render_items(self,*_):
        while self.grid.count():
            item=self.grid.takeAt(0)
            if item.widget() is not None: item.widget().deleteLater()
        horizontal=self.mode.currentData()=="horizontal"
        columns=max(1,len(self._items)) if horizontal else max(1,min(6,self.scroll.viewport().width()//155))
        self._columns=columns
        self.body.setMinimumWidth(columns*150 if horizontal else 0)
        for i,item in enumerate(self._items):
            c=item.candidate
            button=QPushButton((item.display_name or c.candidate_name).replace('&','&&')+"\n"+c.info_ref.source.value+"\n"+str(c.info_ref.source_id)[:8])
            button.setMinimumSize(145,110)
            button.setToolTip(c.info_ref.path)
            button.clicked.connect(lambda checked=False,row=item:self.open_card(row))
            self.grid.addWidget(button,i//columns,i%columns)
        self.update_buttons()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.mode.currentData()=="grid" and max(1,min(6,self.scroll.viewport().width()//155))!=self._columns:
            self.render_items()

    def open_card(self,item):
        if self.stale or not self.active or not self.bridge.accepting or item not in self._items:
            return
        c=item.candidate
        dialog=QDialog(self)
        dialog.setWindowTitle(self.t("영웅 파일 후보 상세","Hero file candidate detail"))
        dialog.resize(720,470)
        layout=QVBoxLayout(dialog)
        text=QPlainTextEdit()
        text.setReadOnly(True)
        lines=[item.display_name or c.candidate_name,item.identity_status,str(c.info_ref.source_id),c.info_ref.path,
            c.info_ref.fingerprint.digest,f"source revision {c.source_revision}",item.observation_status,
            f"Localization: {item.localization_status}",
            self.t("원문 저항 필드 (정규화 전)","Raw resistance fields (not normalized)")]
        if item.record_ref is not None:
            lines.extend([f"DataID: {item.record_ref.data_id}",f"RecordID: {item.record_ref.record_id} / rev {item.record_ref.record_revision}",f"id_index: {item.id_index}"])
            if item.localized is not None:
                lines.append(f"Language: {item.localized.language} / fallback {item.localized.fallback_step}")
            lines.append(self.t("0단계 장비 원문 — 게임 계산 전","Rank-zero equipment fields — before game computation"))
            for label,field,values,unit,status in item.stat_fields:
                lines.append(f"{label}: {' / '.join(values) if values else '—'} [{field}; {unit}; {status}]")
        for field in item.resistance_fields:
            values=" | ".join(" ".join(t.raw for t in x.values) for x in field.fields)
            lines.append(f"{field.name}: {values or '—'} ({field.status})")
        lines.append(self.t("전용 Viewer/Pin/Favorite/Copy: 후속 연동","Domain Viewer/Pin/Favorite/Copy: pending integration"))
        text.setPlainText("\n".join(lines))
        layout.addWidget(text)
        close=QPushButton(self.t("닫기","Close"))
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.exec()
