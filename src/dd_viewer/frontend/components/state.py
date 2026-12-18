"""Independent data, verification and permission presentation; never grants rights."""
from dataclasses import dataclass
from enum import Enum
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel,QProgressBar
from dd_viewer.shared.contracts.result import ResultStatus,Result
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.contracts.task import TaskState

class DataState(str,Enum):
    INITIAL="INITIAL"
    LOADING="LOADING"
    READY="READY"
    EMPTY="EMPTY"
    PARTIAL="PARTIAL"
    ERROR="ERROR"
    STALE="STALE"
    UNSUPPORTED="UNSUPPORTED"
    UNAVAILABLE="UNAVAILABLE"
    CANCELLED="CANCELLED"


class PermissionDisplay(str,Enum):
    UNKNOWN="UNKNOWN"
    READ_ONLY="READ ONLY"
    EDITABLE="EDITABLE"


LABELS={
    DataState.INITIAL:("조회 전","Not queried"),DataState.LOADING:("조회 중","Loading"),
    DataState.READY:("조회 완료","Ready"),DataState.EMPTY:("빈 결과","Empty"),
    DataState.PARTIAL:("부분 결과","Partial"),DataState.ERROR:("오류","Error"),
    DataState.STALE:("오래된 결과","Stale"),DataState.UNSUPPORTED:("미지원","Unsupported"),
    DataState.UNAVAILABLE:("조회 불가","Unavailable"),DataState.CANCELLED:("취소됨","Cancelled"),
}

@dataclass(frozen=True,slots=True)
class Presentation:
    data: DataState
    verification: Verification=Verification.UNKNOWN
    permission: PermissionDisplay=PermissionDisplay.UNKNOWN
    result_status: ResultStatus|None=None
    index_revision: int|None=None

    def __post_init__(self):
        if not isinstance(self.data,DataState) or not isinstance(self.verification,Verification) or not isinstance(self.permission,PermissionDisplay):
            raise ValueError("typed presentation required")
        if self.result_status is not None and not isinstance(self.result_status,ResultStatus):
            raise ValueError("typed result status required")


def from_result(result:Result,*,known_total=None,stale=False,permission=PermissionDisplay.READ_ONLY):
    if result.status is ResultStatus.CANCELLED:
        state=DataState.CANCELLED
    elif result.status is ResultStatus.ERROR:
        codes={e.code.value for e in result.errors}
        state=DataState.UNSUPPORTED if codes=={"UNSUPPORTED"} else DataState.UNAVAILABLE if codes and codes<={"NOT_FOUND","ACCESS_DENIED","RESOURCE_MISSING"} else DataState.ERROR
    elif stale:
        state=DataState.STALE
    elif result.status is ResultStatus.PARTIAL:
        state=DataState.PARTIAL
    elif known_total==0:
        state=DataState.EMPTY
    else:
        state=DataState.READY
    return Presentation(state,result.verification,permission,result.status,result.revision.index_revision if result.revision else None)


class ViewStateLabel(QLabel):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(True)
        self.presentation=Presentation(DataState.INITIAL)

    def present(self,presentation,translate,*,detail=""):
        self.presentation=presentation
        state=translate(*LABELS[presentation.data])
        verification=translate("검증","Verification")+": "+presentation.verification.value
        permission=translate("권한","Permission")+": "+presentation.permission.value
        text=" · ".join((state,verification,permission))
        if presentation.result_status is not None:
            text+=" · Result: "+presentation.result_status.value
        if presentation.index_revision is not None:
            text+=f" · Index revision: {presentation.index_revision}"
        if detail:
            text+="\n"+detail
        self.setText(text)
        self.setAccessibleName(text)
        self.setProperty("dataState",presentation.data.value)
        self.style().unpolish(self)
        self.style().polish(self)


class TaskProgress(QProgressBar):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setTextVisible(False)
        self.setRange(0,1)
        self.setValue(0)

    def present(self,task,progress=None):
        if task is None or task.state.terminal:
            self.setRange(0,1)
            self.setValue(0)
            self.hide()
            return
        self.show()
        if progress is None:
            self.setRange(0,0)
        else:
            self.setRange(0,100)
            self.setValue(round(progress*100))
        self.setAccessibleName(task.state.value)


def count_text(value):
    """Unknown is never formatted as a known zero."""
    return "—" if value is None else str(value)
