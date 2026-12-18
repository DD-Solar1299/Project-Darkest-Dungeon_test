"""Live project list and registered-copy intent UI; no direct storage access."""
from PySide6.QtCore import Qt,Signal
from dataclasses import replace
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QListWidget,QListWidgetItem,QAbstractItemView,QComboBox,QPlainTextEdit)
from dd_viewer.frontend.components.dialogs import confirm
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.workspace_copy import CopyIntent,CopyOperation as Op,CopyProjectsView
from dd_viewer.shared.contracts.result import ResultStatus

class WorkspaceCopyPanel(QWidget):
    projects_changed=Signal(object,bool)
    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.view=None
        self.task_id=None
        self.active=False
        self.stale=True
        self.possibly_dirty=False
        layout=QVBoxLayout(self)
        self.heading=QLabel()
        self.heading.setWordWrap(True)
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.heading)
        self.projects=QComboBox()
        layout.addWidget(self.projects)
        self.sources=QListWidget()
        self.sources.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        layout.addWidget(self.sources)
        row=QHBoxLayout()
        self.buttons={}
        for op in Op:
            button=QPushButton()
            button.setObjectName("workspace_copy_"+op.value.lower())
            button.clicked.connect(lambda checked=False,o=op:self.request(o))
            self.buttons[op]=button
            row.addWidget(button)
        layout.addLayout(row)
        self.details=QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details)
        self.sources.itemSelectionChanged.connect(self.update_buttons)
        bridge.event.connect(self.update_buttons)
        bridge.completed.connect(self.completed)
        self.translate()

    def t(self,ko,en):
        return self.shell.tr_pair(ko,en)

    def translate(self):
        labels={Op.LIST:("목록 갱신","Refresh lists"),Op.PREVIEW:("Copy 미리보기","Preview copy"),
            Op.APPLY:("승인 및 초안 복사","Approve and stage"),Op.CANCEL:("취소","Cancel"),
            Op.IMPORT_STATUS:("Import 상태","Import status")}
        for op,b in self.buttons.items():
            b.setText(self.t(*labels[op]))
        self.projects.setAccessibleName(self.t("대상 Workspace 초안","Target Workspace draft"))
        self.sources.setAccessibleName(self.t("등록 출처의 인덱스 텍스트 파일","Indexed text files from registered sources"))
        self.render()

    def show_route(self,active):
        self.active=active
        self.update_buttons()

    def render(self):
        v=self.view
        msg=self.t("프로젝트 / Copy · Import — 등록 프로젝트와 미저장 초안을 분리",
                   "Projects / Copy · Import — registered projects separate from unsaved drafts")
        if self.stale:
            msg+="\n"+self.t("목록 갱신 필요","Refresh required")
        if v is not None:
            msg+=f"\nRegistered: {len(v.registered)} | Drafts: {len(v.drafts)} | Index: {v.index_revision}"
            if v.truncated:
                msg+=" | "+self.t("일부 목록(250개 한도)","Partial list (250 limit)")
        self.heading.setText(msg)
        target=self.projects.currentData()
        selected={item.data(Qt.ItemDataRole.UserRole) for item in self.sources.selectedItems()}
        self.projects.blockSignals(True)
        self.sources.blockSignals(True)
        self.projects.clear()
        self.projects.addItem(self.t("새 미등록 초안","New unregistered draft"),None)
        self.sources.clear()
        lines=[self.t("외부 Import: A01 미검증 — 신규 보관/RO 등록 차단",
                      "External import: A01 unverified — archive creation / RO registration blocked")]
        if v is not None:
            for d in v.drafts:
                self.projects.addItem(f"{d.workspace_id} | Draft {d.generation} | DIRTY | {len(d.files)} files",(d.workspace_id,d.generation))
                if d.editing_opened:
                    lines.append(f"{d.workspace_id} | editor opened — cancel edit preview before append")
                lines.append(f"UNREGISTERED DRAFT {d.workspace_id} / generation {d.generation}")
                lines.extend(f"  {f.path} ← "+(f"{f.source.source_type.value}/{f.source.source_id}/{f.source_path}" if f.source else "Internal configuration")+f" [{f.fingerprint.digest}]" for f in d.files)
            for ref in v.registered:
                lines.append(f"REGISTERED {ref.workspace_id} / revision {ref.revision}")
            for source in v.sources:
                item=QListWidgetItem(f"{source.source.source_type.value} | {source.source.source_id} | {source.path} | {source.size} bytes")
                item.setData(Qt.ItemDataRole.UserRole,source.selection_id)
                self.sources.addItem(item)
                item.setSelected(source.selection_id in selected)
            lines.append(v.outcome)
            lines.extend(f"{r.status} | {r.source_id} | {r.path} | {r.reason}" for r in v.results)
        idx=self.projects.findData(target)
        self.projects.setCurrentIndex(max(0,idx))
        self.projects.blockSignals(False)
        self.sources.blockSignals(False)
        self.details.setPlainText("\n".join(lines))
        self.update_buttons()

    def update_buttons(self,*_):
        ready=self.active and self.task_id is None and self.bridge.accepting
        fresh=ready and not self.stale and self.view is not None
        pending=self.view.plan_id if self.view else None
        count=len(self.sources.selectedItems())
        self.buttons[Op.LIST].setEnabled(ready)
        self.buttons[Op.IMPORT_STATUS].setEnabled(ready and pending is None)
        self.buttons[Op.PREVIEW].setEnabled(fresh and pending is None and 0<count<=16)
        self.buttons[Op.APPLY].setEnabled(fresh and pending is not None and any(r.status=="READY" for r in self.view.results))
        self.buttons[Op.CANCEL].setEnabled(fresh and pending is not None)
        self.projects.setEnabled(fresh and pending is None)
        self.sources.setEnabled(fresh and pending is None)

    def request(self,op):
        self.update_buttons()
        if not self.buttons[op].isEnabled():
            return
        kwargs={}
        if op is Op.PREVIEW:
            kwargs["selections"]=tuple(i.data(Qt.ItemDataRole.UserRole) for i in self.sources.selectedItems())
            target=self.projects.currentData()
            if target is not None:
                kwargs["target_id"],kwargs["target_generation"]=target
        if op in (Op.APPLY,Op.CANCEL):
            kwargs["plan_id"]=self.view.plan_id
        if op is Op.APPLY:
            before=self.view
            message=self.t("선택한 파일을 미등록 메모리 초안에만 복사할까? 충돌은 건너뛴다.\n",
                           "Copy selected files into an unregistered memory draft only? Conflicts are skipped.\n")
            message+="\n".join(f"{r.status} | {r.path}" for r in before.results)
            if not confirm(self,self.t("Copy 승인","Approve copy"),message):
                return
            if not self.bridge.accepting or self.stale or self.view!=before:
                return
            kwargs["confirmed"]=True
        try:
            task=self.bridge.submit(ReadCommand(ReadOperation.WORKSPACE,workspace=CopyIntent(op,**kwargs)))
            self.task_id=task.operation_id
            if op is Op.APPLY:
                self.possibly_dirty=True
        except (ValueError,TypeError):
            self.stale=True
            self.render()
        self.update_buttons()

    def adopt_hero_copy(self,result):
        # Card and Workspace share the same worker. Never reset dirty state
        # from an uncertain failed apply; refresh generic inventory explicitly.
        if result.status is ResultStatus.OK and isinstance(result.data,CopyProjectsView):
            self.view=replace(result.data,sources=(),plan_id=None)
            self.possibly_dirty=any(d.dirty for d in self.view.drafts)
            self.projects_changed.emit(self.view,False)
        self.stale=True
        self.render()

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.view is not None:
                self.stale=True
            self.render()
            return
        self.task_id=None
        if result.status is ResultStatus.OK and isinstance(result.data,CopyProjectsView):
            self.view=result.data
            self.stale=False
            self.possibly_dirty=any(d.dirty for d in self.view.drafts)
            self.projects_changed.emit(self.view,self.view.outcome in ('STAGED','PARTIAL'))
        else:
            self.stale=True
        self.render()
