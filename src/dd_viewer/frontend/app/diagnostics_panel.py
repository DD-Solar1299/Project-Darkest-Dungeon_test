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
    "alpha.source.refresh_partial":("갱신 게시 — 일부 파일은 일부만 읽음","Refresh published — some files read only in part"),
    "source.file_partial":("이 파일은 일부만 읽음","This file was read only in part"),
    "source.file_blocked":("이 파일 때문에 갱신이 게시되지 않음","This file kept the refresh from publishing"),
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
            return self.shell.ui("state.taskstate."+key[5:].lower())
        return self.shell.ui(key)

    def op(self,value):
        return self.shell.ui({"LIST":"label.list","PREVIEW":"action.preview","REGISTER":"label.register","REFRESH":"label.refresh","REMOVE":"action.remove_registration","SEARCH":"common.search","VIEW_LIST":"label.data_list","DETAIL":"label.record_detail","LOC_FILES":"alpha.diagnostics.localization_files","LOC_DIAGNOSE":"alpha.diagnostics.localization_diagnosis","WORKSPACE":"label.workspace_task"}.get(value.value,value.value)) if value is not None else "—"

    def translate(self):
        for i,key in enumerate(("tab.information","status.unresolved","tab.logs","tab.tasks")):
            self.tabs.setTabText(i,self.shell.ui(key))
        self.filter.setPlaceholderText(self.shell.ui("hint.filter_safe_diagnostics"))
        self.filter.setAccessibleName(self.shell.ui("hint.diagnostic_filter"))
        self.level.setAccessibleName(self.shell.ui("hint.log_level"))
        self.items.setAccessibleName(self.shell.ui("hint.diagnostic_items"))
        self.level.setItemText(0,self.shell.ui("label.all_levels"))
        for i in range(1,self.level.count()):
            self.level.setItemText(i,self.shell.ui("severity."+str(self.level.itemData(i)).lower()))
        for w,key in ((self.copy,"action.copy"),(self.delete,"action.delete_selected"),
            (self.clear,"action.clear_logs"),(self.recheck,"action.recheck_source"),(self.cancel,"action.cancel_task")):
            w.setText(self.shell.ui(key));w.setAccessibleName(self.shell.ui(key))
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
        self.info.setText(self.shell.ui("status.dd_viewer_value_game_version_unknown_diagnostics_are_session_memory_on").format(shell_version=self.shell.version))
        if not known:
            self.info.setText(self.info.text()+"\n"+self.shell.ui("label.diagnostic_recording_incomplete"))
        if snapshot is not None and tab!=0:
            rows=(tuple(i for i in snapshot.issues if i.resolved_at is None),snapshot.logs,snapshot.tasks)[tab-1]
            needle=self.filter.text().strip().casefold()
            for obj in rows:
                if tab==1:
                    label=f"{obj.code.value} | {self.message(obj.message_key)} | {self.shell.ui('alpha.diagnostics.occurrences').format(count=obj.occurrences)} | {str(obj.source_id)[:8] if obj.source_id else '—'}"
                elif tab==2:
                    if self.level.currentData()!="ALL" and obj.severity.value!=self.level.currentData():
                        continue
                    label=f"{obj.timestamp} | {obj.severity.value} | {self.op(obj.operation)} | {self.message(obj.message_key)}"
                else:
                    label=f"{self.op(obj.operation)} | {self.shell.ui('state.taskstate.'+obj.task.state.value.lower())} | {str(obj.task.operation_id)[:8]}"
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
            self.detail.setText(self.detail.text()+"\n"+self.shell.ui("label.older_logs_removed_by_memory_limit"))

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
            self.detail.setText(self.shell.ui("label.no_displayed_items"))
        elif tab==1:
            self.detail.setText(self.shell.ui("label.value_value_value_value_value_sourceid_value_operationid_value").format(code_value=obj.code.value,category_value=obj.category.value,value_1=self.message(obj.message_key),obj_first_at=obj.first_at,obj_last_at=obj.last_at,value_2=obj.source_id or "—",value_3=obj.last_operation_id or "—"))
        elif tab==2:
            self.detail.setText(self.shell.ui("label.value_value_value_value_value_sourceid_value_operationid_value.b34f5833").format(obj_timestamp=obj.timestamp,severity_value=obj.severity.value,code_value=obj.code.value if obj.code else "—",category_value=obj.category.value if obj.category else "—",value_1=self.message(obj.message_key),value_2=obj.source_id or "—",value_3=obj.operation_id or "—"))
        else:
            self.detail.setText(self.shell.ui("status.value_value_operationid_value_generation_value_sourceid_value_value").format(value_1=self.op(obj.operation),localized_label=self.shell.ui('state.taskstate.'+obj.task.state.value.lower()),task_operation_id=obj.task.operation_id,task_generation=obj.task.generation,value_2=obj.source_id or "—",obj_updated_at=obj.updated_at))

    def source_row(self,issue):
        panel=self.shell.read_panel
        if panel is None or issue.operation is not ReadOperation.REFRESH or issue.source_id is None:
            return None
        return next((r for r in panel.rows if r.ref.source_id==issue.source_id and
            r.ref.source_revision==issue.source_revision),None)

    def confirm(self,message):
        return confirm_dialog(self,self.shell.ui("common.confirm"),message)

    def copy_selected(self):
        if self.selected() is not None:
            QApplication.clipboard().setText(self.detail.text())

    def delete_selected(self):
        obj=self.selected()
        if self.tabs.currentIndex()==2 and obj is not None and self.confirm(self.shell.ui("label.delete_selected_log_only")):
            self.bridge.diagnostics.delete_logs((obj.log_id,),confirmed=True)
            self.render()

    def clear_logs(self):
        if self.confirm(self.shell.ui("error.clear_logs_only_unresolved_issues_remain")):
            self.bridge.diagnostics.delete_logs(None,confirmed=True)
            self.render()

    def recheck_source(self):
        obj=self.selected()
        row=self.source_row(obj) if self.tabs.currentIndex()==1 and obj is not None else None
        if row is not None and self.bridge.accepting and self.confirm(self.shell.ui("label.revalidate_the_currently_registered_source")):
            self.shell.read_panel.submit_refresh(row.ref)

    def cancel_selected(self):
        obj=self.selected()
        if self.tabs.currentIndex()==3 and obj is not None:
            self.bridge.cancel(obj.task.operation_id)
