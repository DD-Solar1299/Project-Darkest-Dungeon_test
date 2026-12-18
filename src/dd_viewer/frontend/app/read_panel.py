"""P01 source/settings and search presentation. No direct filesystem or DB access."""
from dataclasses import dataclass
from PySide6.QtCore import Qt,QTimer,Signal
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,QPushButton,
    QListWidget,QListWidgetItem,QMessageBox,QDialog,QDialogButtonBox,QCheckBox,QFileDialog,QPlainTextEdit)
from dd_viewer.frontend.components.primitives import ActionButton,TextField,SelectField,label as plain_label,CommittedSearchInput
from dd_viewer.frontend.components.collection import ProjectionList
from dd_viewer.frontend.components.dialogs import confirm as confirm_dialog,MultiSelectDialog
from dd_viewer.frontend.components.state import ViewStateLabel,Presentation,DataState,PermissionDisplay,from_result,count_text
from dd_viewer.shared.contracts.read_session import (ReadCommand,ReadOperation,SOURCE_TYPES,SourceUpdate,CandidateView)
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType,SourceStatus,RecordRef
from dd_viewer.shared.models.navigation import RouteSupport
from dd_viewer.shared.models.preferences import FavoriteTarget,FavoriteKind
from dd_viewer.frontend.app.viewer_preview import ViewerPreview
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.localization import LocalizationFileList,LocalizationIntegrity,LocalizationStatus

TYPES={
    SourceType.BASE_GAME:("기본 게임","Base Game"),
    SourceType.LOCAL_MOD:("로컬 모드","Local Mods"),
    SourceType.STEAM_MOD:("Steam Workshop Mods","Steam Workshop Mods"),
    SourceType.USER_CUSTOM:("사용자 커스텀 모드","User Custom Mods"),
}
ROUTES=dict(zip(("data.base","data.local","data.steam","data.custom"),SOURCE_TYPES))


@dataclass(frozen=True,slots=True)
class SearchReturnContext:
    text: str
    field: str
    match: str
    source_types: tuple[SourceType,...]
    language: str
    selected: RecordRef | None
    scroll: int


class ReadPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.rows=()
        self.rows_observed=False
        self._restore=None
        self.selected_types=SOURCE_TYPES
        self.candidate=None
        self.command=None
        self.query_epoch=0
        self.submitted_epoch=-1
        self.pending_search=False
        self.cursor=None
        self.current_page=None
        self.hit_items=[]
        self.last_state=""
        self.route="home"
        self.detail_epoch=0
        self.detail_request_epoch=-1
        self.layout_root=QVBoxLayout(self)
        self.layout_root.setContentsMargins(0,0,0,0)
        self.source_box=QWidget()
        source_layout=QVBoxLayout(self.source_box)
        source_layout.setContentsMargins(0,0,0,0)
        self.session_note=plain_label()
        self.session_note.setWordWrap(True)
        source_layout.addWidget(self.session_note)
        self.registration=QWidget()
        reg=QVBoxLayout(self.registration)
        reg.setContentsMargins(0,0,0,0)
        self.kind=SelectField()
        for kind in SOURCE_TYPES:
            self.kind.addItem(kind.value,kind.value)
        self.path=TextField()
        self.path.setMaxLength(32768)
        self.browse=ActionButton()
        self.browse.clicked.connect(self.browse_folder)
        path_row=QHBoxLayout()
        path_row.addWidget(self.path,1)
        path_row.addWidget(self.browse)
        self.preview=ActionButton()
        self.preview.clicked.connect(self.preview_source)
        self.register=ActionButton()
        self.register.clicked.connect(self.register_source)
        self.preview_note=plain_label()
        self.preview_note.setWordWrap(True)
        self.preview_note.setTextFormat(Qt.TextFormat.PlainText)
        for w in (self.kind,):
            reg.addWidget(w)
        reg.addLayout(path_row)
        for w in (self.preview,self.preview_note,self.register):
            reg.addWidget(w)
        self.path.textChanged.connect(self.invalidate_candidate)
        self.kind.currentIndexChanged.connect(self.invalidate_candidate)
        source_layout.addWidget(self.registration)
        self.source_list=ProjectionList()
        self.source_list.setMinimumHeight(120)
        self.source_list.currentItemChanged.connect(lambda *_:self.update_buttons())
        source_layout.addWidget(self.source_list)
        controls=QHBoxLayout()
        self.refresh=ActionButton()
        self.refresh.clicked.connect(self.refresh_source)
        self.remove=ActionButton()
        self.remove.clicked.connect(self.remove_source)
        self.settings_link=ActionButton()
        self.settings_link.clicked.connect(lambda:self.shell.open_route("settings"))
        self.cancel=ActionButton()
        self.cancel.clicked.connect(self.cancel_task)
        for w in (self.refresh,self.remove,self.settings_link,self.cancel):
            controls.addWidget(w)
        source_layout.addLayout(controls)
        self.loc_box=QWidget()
        loc_layout=QVBoxLayout(self.loc_box)
        self.loc_list=None
        self.loc_epoch=0
        self.loc_request_epoch=-1
        self.loc_load=ActionButton()
        self.loc_files=SelectField()
        self.loc_source=TextField()
        self.loc_target=TextField()
        self.loc_source.setMaxLength(64)
        self.loc_target.setMaxLength(64)
        self.loc_run=ActionButton()
        self.loc_summary=plain_label()
        self.loc_summary.setWordWrap(True)
        self.loc_summary.setTextFormat(Qt.TextFormat.PlainText)
        self.loc_result=QPlainTextEdit()
        self.loc_result.setReadOnly(True)
        self.loc_result.setMaximumHeight(180)
        loc_layout.addWidget(self.loc_load)
        loc_layout.addWidget(self.loc_files)
        languages=QHBoxLayout()
        languages.addWidget(self.loc_source)
        languages.addWidget(self.loc_target)
        languages.addWidget(self.loc_run)
        loc_layout.addLayout(languages)
        loc_layout.addWidget(self.loc_summary)
        loc_layout.addWidget(self.loc_result)
        source_layout.addWidget(self.loc_box)
        self.loc_load.clicked.connect(self.load_loc_files)
        self.loc_run.clicked.connect(self.run_loc_diagnosis)
        self.source_list.currentItemChanged.connect(self.invalidate_loc)
        self.loc_files.currentIndexChanged.connect(self.loc_choice_changed)
        self.loc_source.textChanged.connect(self.invalidate_loc_result)
        self.loc_target.textChanged.connect(self.invalidate_loc_result)
        self.layout_root.addWidget(self.source_box)

        self.search_box=QWidget()
        search_layout=QVBoxLayout(self.search_box)
        search_layout.setContentsMargins(0,0,0,0)
        options=QHBoxLayout()
        self.field=SelectField()
        for value in ("all","data_id","raw"):
            self.field.addItem(value,value)
        self.match=SelectField()
        for value in ("contains","prefix","exact"):
            self.match.addItem(value,value)
        self.field.currentIndexChanged.connect(self.search_changed)
        self.match.currentIndexChanged.connect(self.search_changed)
        self.search_cancel=ActionButton()
        self.search_cancel.clicked.connect(self.cancel_task)
        for w in (self.field,self.match,self.search_cancel):
            options.addWidget(w)
        search_layout.addLayout(options)
        self.search_status=ViewStateLabel()
        self.search_status.setWordWrap(True)
        self.search_status.setTextFormat(Qt.TextFormat.PlainText)
        self.menu_results=ProjectionList()
        self.menu_results.setMaximumHeight(100)
        self.menu_results.itemActivated.connect(lambda item:self.shell.open_route(item.data(Qt.ItemDataRole.UserRole)))
        self.results=ProjectionList()
        self.results.setMinimumHeight(150)
        self.results.currentRowChanged.connect(self.show_hit)
        self.results.itemActivated.connect(self.activate_hit)
        self.detail=plain_label()
        self.detail.setWordWrap(True)
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        self.record_favorite=ActionButton()
        self.record_favorite.clicked.connect(self.toggle_record_favorite)
        self.record_favorite.setVisible(shell.favorites is not None)
        self.open_record=ActionButton()
        self.open_record.clicked.connect(self.open_selected_record)
        self.next=ActionButton()
        self.next.clicked.connect(self.next_page)
        for w in (self.search_status,self.menu_results,self.results,self.detail,self.record_favorite,self.open_record,self.next):
            search_layout.addWidget(w)
        self.layout_root.addWidget(self.search_box)
        self.search_box.hide()
        self.viewer_preview=ViewerPreview(self)
        self.layout_root.addWidget(self.viewer_preview)
        self.viewer_preview.hide()
        self.task_status=plain_label()
        self.task_status.setWordWrap(True)
        self.task_status.setTextFormat(Qt.TextFormat.PlainText)
        self.layout_root.addWidget(self.task_status)
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(300)
        self.timer.timeout.connect(self.run_search)
        shell.search.textChanged.connect(self.search_changed)
        shell.search.compositionChanged.connect(self.composition_changed)
        shell.search.returnPressed.connect(self.enter_search)
        bridge.completed.connect(self.completed)
        bridge.event.connect(self.task_event)
        self.translate()
        self.show_route("home")

    def t(self,ko,en):
        return self.shell.tr_pair(ko,en)

    def label_type(self,kind):
        return self.t(*TYPES[kind])

    def translate(self):
        t=self.t
        self.session_note.setText(t("세션 전용 등록 · 종료 시 소실 · 원본 읽기 전용","Session-only registration · cleared on exit · read-only originals"))
        self.path.setPlaceholderText(t("선택한 출처의 절대 폴더 경로","Absolute path of selected source folder"))
        self.path.setAccessibleName(t("출처 경로","Source path"))
        self.kind.setAccessibleName(t("출처 유형","Source type"))
        self.field.setAccessibleName(t("검색 필드","Search field"))
        self.match.setAccessibleName(t("일치 방식","Match mode"))
        self.results.setAccessibleName(t("검색 결과","Search results"))
        self.source_list.setAccessibleName(t("등록 출처","Registered sources"))
        for i,kind in enumerate(SOURCE_TYPES):
            self.kind.setItemText(i,self.label_type(kind))
        for i,pair in enumerate((("ID + 원문 토큰","ID + raw tokens"),("ID","ID"),("원문 토큰","Raw tokens"))):
            self.field.setItemText(i,t(*pair))
        for i,pair in enumerate((("부분 일치","Contains"),("시작 일치","Prefix"),("정확 일치","Exact"))):
            self.match.setItemText(i,t(*pair))
        for widget,ko,en in ((self.browse,"폴더 선택","Browse"),(self.preview,"경로 검사","Preview"),
            (self.register,"세션 등록 및 갱신","Register and refresh"),(self.refresh,"검증 갱신","Verify refresh"),
            (self.remove,"등록 해제","Remove registration"),(self.settings_link,"경로 설정","Path settings"),
            (self.cancel,"취소 요청","Request cancel"),(self.search_cancel,"검색 취소","Cancel search"),(self.next,"다음 페이지","Next page"),(self.open_record,"공통 상세 조회","Inspect record")):
            widget.setText(t(ko,en))
            widget.setAccessibleName(t(ko,en))
        self.loc_load.setText(t("번역 진단 · 파일 목록","Translation diagnostics · files"))
        self.loc_run.setText(t("읽기 전용 검사","Read-only check"))
        self.loc_files.setAccessibleName(t("번역 파일","Localization file"))
        self.loc_source.setPlaceholderText(t("원문 언어 ID (english)","Source language ID (english)"))
        self.loc_target.setPlaceholderText(t("대상 언어 ID (koreana)","Target language ID (koreana)"))
        self.loc_result.setAccessibleName(t("번역 진단 결과","Localization diagnostic result"))
        self.render_sources()
        self.update_buttons()
        self.update_record_favorite()
        self.viewer_preview.translate()

    def show_route(self,route):
        self.route=route
        section=self.shell.preference_panel.section_id if self.shell.preference_panel is not None else "CFG-02"
        source_page=(route=="settings" and section=="CFG-02") or route=="data" or route in ROUTES
        self.source_box.setVisible(source_page)
        self.loc_box.setVisible(route=="data" or route in ROUTES)
        self.registration.setVisible(route=="settings")
        self.remove.setVisible(route=="settings")
        self.refresh.setVisible(route!="settings")
        self.settings_link.setVisible(route!="settings")
        self.render_sources()
        self.update_buttons()

    def capture_return_context(self):
        target=self.record_target()
        language=self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language
        return SearchReturnContext(self.shell.search.text(),self.field.currentData(),self.match.currentData(),
            self.selected_types,language,target.record_ref if target is not None else None,self.results.verticalScrollBar().value())

    def restore_return_context(self,context):
        if not isinstance(context,SearchReturnContext) or not context.text.strip():
            return
        # Local search inputs may return; global preferences are not reverted.
        language=self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language
        self.field.setCurrentIndex(self.field.findData(context.field))
        self.match.setCurrentIndex(self.match.findData(context.match))
        self.shell.search.setText(context.text)
        if context.source_types==self.selected_types and context.language==language:
            self._restore=(self.query_epoch,context)
        self.enter_search()

    def route_changed(self):
        self.invalidate_loc()
        self.invalidate_detail()
        self._restore=None
        self.shell.search.clear()
        self.invalidate_candidate()

    def invalidate_candidate(self,*_):
        self.candidate=None
        self.preview_note.clear()
        self.update_buttons()

    def browse_folder(self):
        path=QFileDialog.getExistingDirectory(self,self.t("출처 폴더 선택","Select source folder"))
        if path:
            self.path.setText(path)

    def preview_source(self):
        if self.bridge.busy or not self.path.text().strip():
            return
        self.invalidate_candidate()
        self.submit(ReadCommand(ReadOperation.PREVIEW,path=self.path.text(),source_type=SourceType(self.kind.currentData())))

    def register_source(self):
        candidate=self.candidate
        if candidate is None or self.bridge.busy:
            return
        if not self.confirm(self.t("현재 세션에만 등록하고 읽기 전용 검증 갱신을 실행할까?","Register for this session and run a read-only verification refresh?")):
            return
        self.candidate=None
        self.submit(ReadCommand(ReadOperation.REGISTER,token=candidate.token,confirmed=True))

    def confirm(self,message):
        return confirm_dialog(self,self.t("확인","Confirm"),message)

    def selected_row(self):
        item=self.source_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def refresh_source(self):
        row=self.selected_row()
        if row is not None and not self.bridge.busy and self.confirm(self.t("선택한 등록 출처를 전체 지문 검증할까?","Verify the selected registered source using full fingerprints?")):
            self.submit_refresh(row.ref)

    def submit_refresh(self,ref):
        self.submit(ReadCommand(ReadOperation.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True))

    def remove_source(self):
        row=self.selected_row()
        if row is not None and not self.bridge.busy and self.confirm(self.t("등록 정보만 제거할까? 원본 파일은 삭제하지 않아.","Remove registration only? Original files are not deleted.")):
            self.submit(ReadCommand(ReadOperation.REMOVE,source_id=row.ref.source_id,source_revision=row.ref.source_revision,confirmed=True))

    def choose_scope(self):
        dialog=MultiSelectDialog(self,title=self.t("조회 출처 선택","Select search sources"),
            options=tuple((kind,self.label_type(kind)) for kind in SOURCE_TYPES),selected=self.selected_types,
            labels={"all":self.t("전체 선택","Select all"),"clear":self.t("전체 해제","Clear all"),
                "apply":self.t("적용","Apply"),"cancel":self.t("취소","Cancel")})
        selected=dialog.choose()
        if selected is not None and selected!=self.selected_types:
            self.selected_types=selected
            self.invalidate_loc()
            self.render_sources()
            self.search_changed()

    def render_sources(self):
        rows=[]
        for row in self.rows:
            if self.route in ROUTES and row.ref.source_type!=ROUTES[self.route]:
                continue
            count=count_text(row.committed_files)
            included="" if row.ref.source_type in self.selected_types else " | "+self.t("공통 조회 제외","Excluded from common scope")
            rows.append((f"{self.label_type(row.ref.source_type)} | {row.observation.value} | {row.scan_state} | {count}{included}\n{row.path}",row))
        self.source_list.replace_rows(rows,identity=lambda row:row.ref.source_id,select_first=True)
        if hasattr(self.shell,"labels"):
            selected=sum(row.ref.source_type in self.selected_types for row in self.rows)
            registered=count_text(len(self.rows) if self.rows_observed else None)
            selected_text=count_text(selected if self.rows_observed else None)
            self.shell.labels[1].setText(self.t(f"출처: {selected_text}/{registered}",f"Sources: {selected_text}/{registered}"))
            self.shell.update_home_sources()

    def update_buttons(self):
        busy=self.bridge.busy
        available=self.bridge.accepting
        self.preview.setEnabled(available and bool(self.path.text().strip()))
        self.path.setEnabled(not busy)
        self.kind.setEnabled(not busy)
        self.browse.setEnabled(not busy)
        self.register.setEnabled(available and self.candidate is not None and self.candidate.status in (SourceStatus.CANDIDATE,SourceStatus.EMPTY))
        self.refresh.setEnabled(available and self.selected_row() is not None)
        self.remove.setEnabled(available and self.selected_row() is not None)
        cancellable=self.bridge.cancellable and self.command is not None
        self.cancel.setEnabled(cancellable)
        self.search_cancel.setEnabled(cancellable and self.command.operation is ReadOperation.SEARCH)
        self.next.setEnabled(available and self.cursor is not None)
        self.open_record.setEnabled(available and self.record_target() is not None)
        self.viewer_preview.update_buttons()
        row=self.selected_row()
        eligible=(row is not None and row.scan_state=="READY" and row.ref.source_type in self.selected_types
            and (self.route=="data" or self.route in ROUTES))
        self.loc_load.setEnabled(available and eligible)
        choice=self.loc_files.currentData()
        self.loc_run.setEnabled(bool(available and eligible and self.loc_list is not None and choice is not None
            and self.loc_list.source_id==row.ref.source_id and choice.status is LocalizationStatus.OK
            and self.loc_source.text().strip() and self.loc_target.text().strip()
            and self.loc_source.text().strip().casefold()!=self.loc_target.text().strip().casefold()))
        for w in (self.loc_files,self.loc_source,self.loc_target):w.setEnabled(not busy)
        self.update_record_favorite()

    def invalidate_loc(self,*_):
        self.loc_epoch+=1
        self.loc_list=None
        self.loc_files.blockSignals(True)
        self.loc_files.clear()
        self.loc_files.blockSignals(False)
        self.loc_summary.clear()
        self.loc_result.clear()
        if hasattr(self,"viewer_preview"):self.update_buttons()

    def invalidate_loc_result(self,*_):
        self.loc_epoch+=1
        self.loc_result.clear()
        self.update_buttons()

    def loc_choice_changed(self,*_):
        self.invalidate_loc_result()
        choice=self.loc_files.currentData()
        if choice is not None:
            self.loc_result.setPlainText(choice.file_ref.path+" | "+choice.status.value
                +"\n"+self.t("관측된 언어 (최대 128개): ","Observed languages (up to 128): ")
                +", ".join(choice.observed_languages))

    def load_loc_files(self):
        row=self.selected_row()
        if not self.loc_load.isEnabled() or row is None:return
        self.invalidate_loc()
        self.timer.stop()
        self.pending_search=False
        self.loc_request_epoch=self.loc_epoch
        self.submit(ReadCommand(ReadOperation.LOC_FILES,source_id=row.ref.source_id,source_types=(row.ref.source_type,)))

    def run_loc_diagnosis(self):
        row=self.selected_row()
        choice=self.loc_files.currentData()
        if not self.loc_run.isEnabled() or row is None or choice is None:return
        self.invalidate_loc_result()
        self.timer.stop()
        self.pending_search=False
        self.loc_request_epoch=self.loc_epoch
        self.submit(ReadCommand(ReadOperation.LOC_DIAGNOSE,source_id=row.ref.source_id,source_types=(row.ref.source_type,),
            loc_file=choice.file_ref,expected_index_revision=self.loc_list.index_revision,
            loc_source_language=self.loc_source.text().strip(),loc_target_language=self.loc_target.text().strip()))

    def complete_loc(self,command,result):
        row=self.selected_row()
        if (self.loc_request_epoch!=self.loc_epoch or row is None or row.ref.source_id!=command.source_id
            or row.ref.source_type not in self.selected_types or not (self.route=="data" or self.route in ROUTES)):
            return
        data=result.data
        if isinstance(data,LocalizationFileList) and command.operation is ReadOperation.LOC_FILES and data.source_id==command.source_id:
            self.loc_list=data
            self.loc_files.blockSignals(True)
            self.loc_files.clear()
            for choice in data.items:self.loc_files.addItem(choice.file_ref.path+" | "+choice.status.value,choice)
            self.loc_files.blockSignals(False)
            self.loc_summary.setText(self.t("파일 목록 · 읽기 전용","File list · READ ONLY")+f" | revision {data.index_revision} | {len(data.items)}"
                +(" | STALE" if data.stale else "")+(" | TRUNCATED" if data.truncated else "")
                +(" | SOURCE COVERAGE INCOMPLETE" if not data.coverage_complete else ""))
            self.loc_choice_changed()
        elif (isinstance(data,LocalizationIntegrity) and command.operation is ReadOperation.LOC_DIAGNOSE
            and data.file_ref==command.loc_file and self.loc_list is not None
            and data.source_language==command.loc_source_language.casefold() and data.target_language==command.loc_target_language.casefold()):
            if data.status=="STALE" or data.index_revision!=self.loc_list.index_revision:
                self.invalidate_loc()
                self.loc_summary.setText("STALE — "+self.t("파일 목록 다시 조회","Reload file list"))
                return
            def value(n):return "—" if n is None else str(n)
            lines=[self.t("읽기 전용 · 번역 승인 아님","READ ONLY · not translation approval"),data.file_ref.path,
                f"SourceID: {data.file_ref.source_id} | SHA256: {data.file_ref.fingerprint.digest} | revision {data.index_revision}",
                f"{data.source_language} → {data.target_language} | {data.status}",
                f"Entries: {value(data.source_entries)} / {value(data.target_entries)} | Compared: {data.compared_unique_keys}",
                f"Missing: {value(data.missing_occurrences)} | Extra: {value(data.extra_occurrences)} | Issues: {data.issue_count}",
                f"Source coverage complete: {data.source_coverage_complete} | Truncated: {data.truncated}"]
            for issue in data.issues:
                lines.append(f"{issue.severity} | {issue.code} | {issue.key or '—'} | {value(issue.source_count)}/{value(issue.target_count)}"
                    +f" | {', '.join(issue.source_spans)} → {', '.join(issue.target_spans)}")
            self.loc_result.setPlainText("\n".join(lines))
        else:
            self.loc_result.setPlainText(result.errors[0].message_key if result.errors else result.status.value)

    def submit(self,command):
        if not self.bridge.accepting:
            self.task_status.setText(self.t('작업 처리기 사용 불가 또는 진행 중','Worker unavailable or busy'))
            return False
        self.command=command
        try:
            self.bridge.submit(command)
        except ValueError:
            self.command=None
            self.task_status.setText(self.t('작업 요청 거부','Task request rejected'))
            self.update_buttons()
            return False
        if command.operation in (ReadOperation.REGISTER,ReadOperation.REFRESH,ReadOperation.REMOVE):
            self.invalidate_loc()
            self.search_changed()
        self.update_buttons()
        return True

    def cancel_task(self):
        if self.bridge.active is not None and self.bridge.cancel(self.bridge.active.operation_id):
            self.pending_search=False
            self.timer.stop()
            self.task_status.setText(self.t("취소 요청 — 안전한 경계까지 처리 중","Cancel requested — waiting for safe boundary"))

    def task_event(self,event):
        self.last_state=event.task.state.value
        from dd_viewer.frontend.app.diagnostics_panel import STATE_LABELS
        self.task_status.setText(self.t(*STATE_LABELS[self.last_state]))

    def composition_changed(self,active):
        self.search_changed()

    def search_changed(self,*_):
        row=self.selected_row()
        if row is None or row.ref.source_type not in self.selected_types:self.invalidate_loc()
        self.invalidate_detail()
        self.query_epoch+=1
        self._restore=None
        self.timer.stop()
        self.pending_search=False
        self.cursor=None
        self.current_page=None
        self.results.clear()
        self.menu_results.clear()
        self.hit_items=[]
        self.detail.clear()
        if hasattr(self.shell,"labels"):
            self.shell.labels[2].setText(self.t("레코드: —","Records: —"))
            self.shell.labels[2].setToolTip(self.t("조회 범위 미확인","Query scope unknown"))
        text=self.shell.search.text().strip()
        self.search_box.setVisible(bool(text))
        if self.bridge.busy and self.command and self.command.operation in (ReadOperation.SEARCH,ReadOperation.DETAIL):
            self.bridge.cancel()
        if text and not self.shell.search.composing:
            auto=self.shell.applied_settings is None or self.shell.applied_settings.search_mode=="auto"
            self.search_status.present(Presentation(DataState.INITIAL,permission=PermissionDisplay.READ_ONLY),self.t,
                detail=self.t("검색 대기","Search pending") if auto else self.t("Enter로 검색","Press Enter to search"))
            if auto:
                self.timer.start()
        self.update_buttons()

    def enter_search(self):
        if not self.shell.search.composing:
            self.timer.stop()
            self.run_search()

    def run_search(self,cursor=None):
        text=self.shell.search.text().strip()
        if not text or self.shell.search.composing:
            return
        if self.bridge.busy:
            if self.command is None or self.command.operation is not ReadOperation.SEARCH or self.submitted_epoch!=self.query_epoch:
                self.pending_search=True
            return
        self.invalidate_detail()
        self.pending_search=False
        self.submitted_epoch=self.query_epoch
        self.cursor=None
        self.search_status.present(Presentation(DataState.LOADING,permission=PermissionDisplay.READ_ONLY),self.t)
        language=self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language
        self.submit(ReadCommand(ReadOperation.SEARCH,query=Query("GLOBAL",language,text=text,
            filters={"field":self.field.currentData(),"match_mode":self.match.currentData()},
            page_request=PageRequest(50,cursor)),source_types=self.selected_types))

    def next_page(self):
        if self.cursor is not None and not self.bridge.busy:
            self.run_search(self.cursor)

    def menu_matches(self):
        self.menu_results.clear()
        needle=self.shell.search.text().strip().casefold()
        if not needle:
            return
        # Separate route metadata matches; not a second record search engine.
        keys=["home","settings"]
        for group in self.shell.state.service.groups():
            keys.append(group.group_id)
            keys.extend(r.route_id for r in group.routes)
        for key in keys:
            route=self.shell.state.service.route(key)
            if route and needle in route.label(self.shell.language).casefold():
                label=route.label(self.shell.language)
                if route.support is not RouteSupport.READY:
                    label+=" — "+self.shell.reason(route.support)
                item=QListWidgetItem(self.t("메뉴: ","Menu: ")+label)
                item.setData(Qt.ItemDataRole.UserRole,key)
                self.menu_results.addItem(item)

    def completed(self,event,result):
        command=self.command
        self.command=None
        if command is None:
            self.update_buttons()
            if self.pending_search:
                self.pending_search=False
                QTimer.singleShot(0,self.run_search)
            return
        data=result.data
        if isinstance(data,SourceUpdate):
            self.rows=data.rows
            self.rows_observed=True
            self.render_sources()
            self.task_status.setText(data.message_key+" · "+event.task.state.value)
            if data.refresh_ref is not None and command.operation is ReadOperation.REGISTER:
                self.submit_refresh(data.refresh_ref)
                return
        elif command.operation in (ReadOperation.LOC_FILES,ReadOperation.LOC_DIAGNOSE):
            self.complete_loc(command,result)
        elif command.operation is ReadOperation.DETAIL:
            if self.detail_request_epoch==self.detail_epoch:
                if isinstance(data,ViewerDetail) and data.record.ref==command.record_ref and result.status in (ResultStatus.OK,ResultStatus.PARTIAL):
                    self.viewer_preview.present(result)
                elif result.status is ResultStatus.ERROR:
                    self.viewer_preview.fail(result.errors[0].message_key,result=result)
                elif result.status is ResultStatus.CANCELLED:
                    self.viewer_preview.fail('viewer.cancelled',result=result)
        elif isinstance(data,CandidateView):
            if self.route=="settings" and self.path.text()==command.path and SourceType(self.kind.currentData())==data.source_type:
                self.candidate=data
                self.preview_note.setText(data.status.value+" · "+", ".join(data.reasons))
            else:
                self.invalidate_candidate()
        if command.operation is ReadOperation.SEARCH and self.submitted_epoch==self.query_epoch:
            if result.status in (ResultStatus.OK,ResultStatus.PARTIAL):
                self.current_page=data
                self.cursor=data.next_cursor
                self.hit_items=list(data.items)
                rows=[]
                for hit in self.hit_items:
                    ref=hit.record_ref
                    rows.append((f"{hit.display_name} | {ref.entity_type} | {ref.source.value} | {str(ref.source_id)[:8]}"
                        +(" | STALE" if hit.stale else ""),hit))
                self.results.replace_rows(rows,identity=lambda hit:hit.record_ref)
                restore=self._restore
                self._restore=None
                restore_missing=False
                if restore is not None and restore[0]==self.query_epoch:
                    context=restore[1]
                    if context.selected is not None:
                        row=next((i for i,hit in enumerate(self.hit_items) if hit.record_ref==context.selected and not hit.stale),None)
                        if row is None:
                            self.results.setCurrentRow(-1)
                            restore_missing=True
                        else:
                            self.results.setCurrentRow(row)
                            self.results.verticalScrollBar().setValue(context.scroll)
                self.show_hit(self.results.currentRow())
                total="—" if data.total is None else str(data.total)
                self.search_status.present(from_result(result,known_total=data.total,stale=any(hit.stale for hit in data.items)),self.t,
                    detail=f"{self.t('현재 페이지','Page')}: {len(data.items)} · {self.t('전체 일치','Total')}: {total}"
                    + (" · "+self.t("조회 가능한 출처 없음 또는 일치 결과 없음","No selected available sources or no matches") if not data.items and result.status is ResultStatus.OK else "")
                    + (" · "+self.t("이전 정확 참조를 첫 페이지에서 확인하지 못함","Previous exact reference not found on first page") if restore_missing else ""))
                self.shell.labels[2].setText(self.t(f"레코드: {total}/—",f"Records: {total}/—"))
                self.shell.labels[2].setToolTip(self.t(f"일치: {total} · 전체 범위: 미확인 · 페이지: {len(data.items)}",f"Matched: {total} · Scope total: unknown · Page: {len(data.items)}"))
                self.menu_matches()
                if self.shell.settings_service is not None and command.query.page_request.cursor is None:
                    history_result=self.shell.settings_service.remember_search(command.query.text)
                    if history_result.status is not ResultStatus.OK:
                        self.task_status.setText(history_result.errors[0].message_key)
            elif result.status is ResultStatus.ERROR:
                self._restore=None
                self.cursor=None
                self.current_page=None
                self.results.clear()
                self.hit_items=[]
                self.detail.clear()
                self.search_status.present(from_result(result),self.t,detail=result.errors[0].message_key)
            else:
                self._restore=None
                self.search_status.present(from_result(result),self.t,
                    detail=self.t("이전 페이지가 표시될 수 있음","Previous page may remain visible") if self.current_page is not None else "")
        elif result.status is ResultStatus.ERROR and result.errors:
            self.task_status.setText(result.errors[0].message_key)
        if command.operation in (ReadOperation.REGISTER,ReadOperation.REFRESH,ReadOperation.REMOVE):
            # A committed or failed refresh changes the coverage; discard old cursors/results.
            self.search_changed()
        self.update_buttons()
        if self.shell.preference_panel is not None:
            self.shell.preference_panel.render_favorites()
            self.shell.preference_panel.render_history()
        if self.shell.diagnostic_panel is not None:
            self.shell.diagnostic_panel.render()
            self.shell.update_diagnostics()
        if self.pending_search:
            self.pending_search=False
            self.run_search()

    def show_hit(self,row):
        if 0<=row<len(self.hit_items):
            hit=self.hit_items[row]
            ref=hit.record_ref
            matches="\n".join(f"{m.field}: {m.text} [{m.span}]" for m in hit.matches)
            self.detail.setText(f"{ref.data_id}\n{ref.record_id}\n{ref.source_id}\n{hit.file_ref.path}\n{matches}")
        else:
            self.detail.clear()
        self.update_record_favorite()
        if hasattr(self,'open_record'):
            self.open_record.setEnabled(self.bridge.accepting and self.record_target() is not None)

    def record_target(self):
        row=self.results.currentRow()
        if 0<=row<len(self.hit_items) and self.hit_items[row].record_ref is not None:
            return FavoriteTarget(FavoriteKind.RECORD,record_ref=self.hit_items[row].record_ref)
        return None

    def update_record_favorite(self):
        if not hasattr(self,"record_favorite"):
            return
        target=self.record_target()
        self.record_favorite.setEnabled(self.shell.favorites is not None and target is not None and not self.bridge.busy)
        self.record_favorite.setText(self.t("★ 데이터 즐겨찾기 해제","★ Remove record favorite") if self.shell.is_favorite(target) else self.t("☆ 데이터 즐겨찾기 등록","☆ Add record favorite"))

    def toggle_record_favorite(self):
        if not self.bridge.busy:
            self.shell.toggle_favorite(self.record_target())

    def invalidate_detail(self):
        self.detail_epoch+=1
        if hasattr(self,"viewer_preview"):
            self.viewer_preview.clear()

    def request_detail(self,ref,index_revision=None):
        if not self.bridge.accepting:
            self.task_status.setText(self.t("작업 진행 중","Task busy"))
            return False
        self.timer.stop()
        self.pending_search=False
        self.detail_epoch+=1
        self.detail_request_epoch=self.detail_epoch
        self.viewer_preview.loading(ref)
        accepted=self.submit(ReadCommand(ReadOperation.DETAIL,record_ref=ref,
            expected_index_revision=index_revision,source_types=self.selected_types))
        if not accepted:
            self.viewer_preview.fail("viewer.not_configured")
        return accepted

    def open_selected_record(self):
        target=self.record_target()
        if target is not None and self.current_page is not None:
            self.viewer_preview.clear()
            self.request_detail(target.record_ref,self.current_page.index_revision)

    def activate_hit(self,item):
        self.results.setCurrentItem(item)
        self.open_selected_record()
