"""Session diagnostic UI. Only sanitized A19 projections, no raw payload or files."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QTabBar,QListWidget,QListWidgetItem,
    QComboBox,QLineEdit,QPushButton,QMessageBox,QProgressBar,QApplication)
from dd_viewer.frontend.components.primitives import ActionButton,TextField,SelectField,SegmentBar,label as plain_label
from dd_viewer.frontend.components.collection import ProjectionList
from dd_viewer.frontend.components.dialogs import confirm as confirm_dialog
from dd_viewer.frontend.components.state import TaskProgress
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.contracts.read_session import ReadOperation
from dd_viewer.shared.errors import Severity

STATE_LABELS={"QUEUED":("대기","Queued"),"RUNNING":("진행 중","Running"),
    "CANCEL_REQUESTED":("취소 요청","Cancel requested"),"SUCCEEDED":("성공","Succeeded"),
    "PARTIAL":("부분 완료","Partial"),"FAILED":("실패","Failed"),"CANCELLED":("취소됨","Cancelled")}
KEY_LABELS={"source.revalidate_failed":("출처 재검증 실패","Source revalidation failed"),
    "source.refresh_not_published":("갱신 미게시 — 이전 결과 유지","Refresh not published — last good retained"),
    "source.refresh_conflict":("갱신 충돌","Refresh conflict"),
    "source.refresh_outcome_unknown":("갱신 결과 미확인 — 재검증 필요","Refresh outcome unknown — revalidation required"),
    "source.removed_index_pending":("등록 해제 후 인덱스 정리 대기","Index retirement pending"),
    "search.coverage_unknown":("검색 범위 미확인","Search coverage unknown"),
    "search.source_unavailable":("조회 불가 출처 존재","Source unavailable"),
    "search.cursor_stale":("검색 결과가 오래됨","Search cursor stale"),
    "worker.failed":("작업 처리 실패","Worker failed"),
    "worker.start_failed":("Worker 시작 실패","Worker startup failed"),
    "worker.close_failed":("Worker 정리 실패","Worker cleanup failed"),
    "diagnostics.redacted":("민감 정보 제거","Details redacted"),
    "diagnostics.resolved":("재검증으로 해결 확인","Resolved by revalidation")}
OP_LABELS={"LIST":("목록","List"),"PREVIEW":("경로 검사","Preview"),"REGISTER":("등록","Register"),
    "REFRESH":("검증 갱신","Refresh"),"REMOVE":("등록 해제","Remove"),"SEARCH":("검색","Search"),"VIEW_LIST":("데이터 목록","Data list"),"DETAIL":("데이터 상세","Record detail"),"LOC_FILES":("번역 파일 목록","Localization files"),"LOC_DIAGNOSE":("번역 진단","Localization diagnosis"),"WORKSPACE":("Workspace 작업","Workspace task")}


class DiagnosticsPanel(QWidget):
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        self.tabs=SegmentBar()
        for name in ("Information","Errors","Logs","Tasks"):
            self.tabs.addTab(name)
        self.tabs.currentChanged.connect(self.render)
        self.info=plain_label()
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.TextFormat.PlainText)
        self.filter=TextField()
        self.filter.textChanged.connect(self.render)
        self.level=SelectField()
        self.level.addItem("All","ALL")
        for severity in Severity:
            self.level.addItem(severity.value,severity.value)
        self.level.currentIndexChanged.connect(self.render)
        self.items=ProjectionList()
        self.items.setMinimumHeight(140)
        self.items.currentItemChanged.connect(self.select)
        self.detail=plain_label()
        self.detail.setWordWrap(True)
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        self.progress=TaskProgress()
        self.progress.setTextVisible(False)
        self.progress.setRange(0,1)
        self.progress.setValue(0)
        self.copy=ActionButton()
        self.copy.clicked.connect(self.copy_selected)
        self.delete=ActionButton()
        self.delete.clicked.connect(self.delete_selected)
        self.clear=ActionButton()
        self.clear.clicked.connect(self.clear_logs)
        self.recheck=ActionButton()
        self.recheck.clicked.connect(self.recheck_source)
        self.cancel=ActionButton()
        self.cancel.clicked.connect(self.cancel_selected)
        for w in (self.tabs,self.info,self.filter,self.level,self.items,self.detail,self.progress):
            layout.addWidget(w)
        row=QHBoxLayout()
        for w in (self.copy,self.delete,self.clear,self.recheck,self.cancel):
            row.addWidget(w)
        layout.addLayout(row)
        bridge.diagnostics_changed.connect(self.render)
        bridge.event.connect(self.render)
        self.translate()

    def t(self,ko,en):
        return self.shell.tr_pair(ko,en)

    def message(self,key):
        if key.startswith("task.") and key[5:].upper() in STATE_LABELS:
            return self.t(*STATE_LABELS[key[5:].upper()])
        return self.t(*KEY_LABELS[key]) if key in KEY_LABELS else key

    def op(self,value):
        return self.t(*OP_LABELS[value.value]) if value is not None else "—"

    def translate(self):
        for i,pair in enumerate((("프로그램 정보","Information"),("미해결 오류","Unresolved"),("로그","Logs"),("작업","Tasks"))):
            self.tabs.setTabText(i,self.t(*pair))
        self.filter.setPlaceholderText(self.t("표시된 안전 진단 필터","Filter safe diagnostics"))
        self.filter.setAccessibleName(self.t("진단 필터","Diagnostic filter"))
        self.level.setAccessibleName(self.t("로그 수준","Log level"))
        self.items.setAccessibleName(self.t("진단 항목","Diagnostic items"))
        self.level.setItemText(0,self.t("모든 수준","All levels"))
        for w,ko,en in ((self.copy,"복사","Copy"),(self.delete,"선택 로그 삭제","Delete selected"),
            (self.clear,"전체 로그 삭제","Clear logs"),(self.recheck,"출처 재검증","Recheck source"),(self.cancel,"작업 취소","Cancel task")):
            w.setText(self.t(ko,en));w.setAccessibleName(self.t(ko,en))
        self.render()

    def selected(self):
        item=self.items.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def render(self,*_):
        if not hasattr(self,"cancel"):
            return
        tab=self.tabs.currentIndex()
        self.info.setVisible(tab==0)
        self.filter.setVisible(tab!=0)
        self.level.setVisible(tab==2)
        self.items.setVisible(tab!=0)
        self.detail.setVisible(tab!=0)
        self.progress.present(self.bridge.active if tab==3 else None)
        projected=[]
        try:
            snapshot=self.bridge.diagnostics.snapshot().data if self.bridge.diagnostics is not None else None
        except Exception:
            snapshot=None
            self.bridge.diagnostics_available=False
        known=self.bridge.diagnostics_available and snapshot is not None
        self.info.setText(self.t(f"DD Viewer {self.shell.version}\n게임 버전: 미확인\n진단은 세션 메모리에만 보관. 파일 내보내기 및 영속 로그 미지원.",
            f"DD Viewer {self.shell.version}\nGame version: unknown\nDiagnostics are session-memory only. Persistent logs and file export unavailable."))
        if not known:
            self.info.setText(self.info.text()+"\n"+self.t("진단 기록 불완전","Diagnostic recording incomplete"))
        if snapshot is not None and tab!=0:
            rows=(tuple(i for i in snapshot.issues if i.resolved_at is None),snapshot.logs,snapshot.tasks)[tab-1]
            needle=self.filter.text().strip().casefold()
            for obj in rows:
                if tab==1:
                    label=f"{obj.code.value} | {self.message(obj.message_key)} | {self.t('반복','Count')} {obj.occurrences} | {str(obj.source_id)[:8] if obj.source_id else '—'}"
                elif tab==2:
                    if self.level.currentData()!="ALL" and obj.severity.value!=self.level.currentData():
                        continue
                    label=f"{obj.timestamp} | {obj.severity.value} | {self.op(obj.operation)} | {self.message(obj.message_key)}"
                else:
                    label=f"{self.op(obj.operation)} | {self.t(*STATE_LABELS[obj.task.state.value])} | {str(obj.task.operation_id)[:8]}"
                if needle and needle not in label.casefold():
                    continue
                projected.append((label,obj))
        def identity(obj):
            if hasattr(obj,"task"):
                return ("task",obj.task.operation_id)
            if hasattr(obj,"log_id"):
                return ("log",obj.log_id)
            return ("issue",obj.issue_id)
        self.items.replace_rows(projected,identity=identity,select_first=True)
        self.select()
        if snapshot is not None and tab==2 and snapshot.log_truncated:
            self.detail.setText(self.detail.text()+"\n"+self.t("오래된 로그 일부는 메모리 한도에 따라 제거됨","Older logs removed by memory limit"))

    def select(self,*_):
        obj=self.selected()
        tab=self.tabs.currentIndex()
        self.copy.setVisible(tab!=0)
        self.delete.setVisible(tab==2)
        self.clear.setVisible(tab==2)
        self.recheck.setVisible(tab==1)
        self.cancel.setVisible(tab==3)
        self.copy.setEnabled(obj is not None)
        self.delete.setEnabled(tab==2 and obj is not None)
        self.clear.setEnabled(tab==2 and self.bridge.diagnostics is not None)
        row=self.source_row(obj) if tab==1 and obj else None
        self.recheck.setEnabled(row is not None and self.bridge.accepting)
        self.cancel.setEnabled(tab==3 and obj is not None and self.bridge.cancellable
            and self.bridge.active.operation_id==obj.task.operation_id)
        if obj is None:
            self.detail.setText(self.t("표시할 항목 없음","No displayed items"))
        elif tab==1:
            self.detail.setText(f"{obj.code.value} / {obj.category.value}\n{self.message(obj.message_key)}\n{obj.first_at} → {obj.last_at}\nSourceID: {obj.source_id or '—'}\nOperationID: {obj.last_operation_id or '—'}")
        elif tab==2:
            self.detail.setText(f"{obj.timestamp} / {obj.severity.value}\n{obj.code.value if obj.code else '—'} / {obj.category.value if obj.category else '—'}\n{self.message(obj.message_key)}\nSourceID: {obj.source_id or '—'}\nOperationID: {obj.operation_id or '—'}")
        else:
            self.detail.setText(f"{self.op(obj.operation)} / {self.t(*STATE_LABELS[obj.task.state.value])}\nOperationID: {obj.task.operation_id}\nGeneration: {obj.task.generation}\nSourceID: {obj.source_id or '—'}\n{obj.updated_at}")

    def source_row(self,issue):
        panel=self.shell.read_panel
        if panel is None or issue.operation is not ReadOperation.REFRESH or issue.source_id is None:
            return None
        return next((r for r in panel.rows if r.ref.source_id==issue.source_id and
            r.ref.source_revision==issue.source_revision),None)

    def confirm(self,message):
        return confirm_dialog(self,self.t("확인","Confirm"),message)

    def copy_selected(self):
        if self.selected() is not None:
            QApplication.clipboard().setText(self.detail.text())

    def delete_selected(self):
        obj=self.selected()
        if self.tabs.currentIndex()==2 and obj is not None and self.confirm(self.t("선택 로그만 삭제할까?","Delete selected log only?")):
            self.bridge.diagnostics.delete_logs((obj.log_id,),confirmed=True)
            self.render()

    def clear_logs(self):
        if self.confirm(self.t("전체 로그만 삭제할까? 미해결 오류는 유지돼.","Clear logs only? Unresolved issues remain.")):
            self.bridge.diagnostics.delete_logs(None,confirmed=True)
            self.render()

    def recheck_source(self):
        obj=self.selected()
        row=self.source_row(obj) if self.tabs.currentIndex()==1 and obj is not None else None
        if row is not None and self.bridge.accepting and self.confirm(self.t("현재 등록 출처를 다시 검증할까?","Revalidate the currently registered source?")):
            self.shell.read_panel.submit_refresh(row.ref)

    def cancel_selected(self):
        obj=self.selected()
        if self.tabs.currentIndex()==3 and obj is not None:
            self.bridge.cancel(obj.task.operation_id)
