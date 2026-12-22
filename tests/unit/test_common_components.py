"""T03-09 reusable presentation tests. Qt offscreen, no native acceptance."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from dataclasses import replace
from uuid import uuid4
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QApplication,QDialog,QDialogButtonBox,QMessageBox
from PySide6.QtTest import QTest
from dd_viewer.frontend.components.theme import stylesheet,tokens,DARK,LIGHT
from dd_viewer.frontend.components.primitives import ActionButton,ReadOnlyText,CommittedSearchInput,label
from dd_viewer.frontend.components.collection import ProjectionList
from dd_viewer.frontend.components.dialogs import MultiSelectDialog,question
from dd_viewer.frontend.components.state import (from_result,DataState,PermissionDisplay,ViewStateLabel,
    Presentation,TaskProgress,count_text)
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.identity import RevisionContext
from dd_viewer.shared.errors import ErrorInfo,ErrorCode,ErrorCategory,Severity
from dd_viewer.shared.contracts.task import TaskRef,TaskState


def test_theme_semantic_mapping_and_state_labels():
    assert set(DARK)==set(LIGHT)
    assert tokens("system",system_dark=True) is DARK
    assert tokens("system",system_dark=False) is LIGHT
    assert LIGHT["bg_app"] in stylesheet("light") and DARK["bg_app"] not in stylesheet("light")
    assert DARK["bg_app"] in stylesheet("dark")
    assert "QPushButton:focus" in stylesheet("dark")
    assert 'dataState="STALE"' in stylesheet("light")


def test_state_axes_known_empty_partial_stale_and_unsupported():
    ok=Result(ResultStatus.OK,verification=Verification.UNVERIFIED,revision=RevisionContext(index_revision=4))
    assert from_result(ok,known_total=0).data is DataState.EMPTY
    assert from_result(ok,known_total=None).data is DataState.READY
    assert count_text(None)=="—" and count_text(0)=="0"
    warning=ErrorInfo(ErrorCode.IO_ERROR,ErrorCategory.IO,Severity.WARNING,"test.partial")
    partial=Result(ResultStatus.PARTIAL,warnings=(warning,),verification=Verification.UNKNOWN)
    state=from_result(partial,known_total=0)
    assert state.data is DataState.PARTIAL and state.permission is PermissionDisplay.READ_ONLY
    stale=from_result(partial,stale=True)
    assert stale.data is DataState.STALE and stale.result_status is ResultStatus.PARTIAL
    error=Result(ResultStatus.ERROR,errors=(ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.TASK,Severity.ERROR,"test.unsupported"),))
    assert from_result(error).data is DataState.UNSUPPORTED
    assert from_result(Result(ResultStatus.CANCELLED)).data is DataState.CANCELLED
    app=QApplication.instance() or QApplication([])
    widget=ViewStateLabel()
    widget.present(from_result(ok,known_total=0),lambda ko,en:en,detail="<b>not markup</b>")
    assert widget.textFormat() is Qt.TextFormat.PlainText
    assert "Empty" in widget.text() and "UNVERIFIED" in widget.text() and "READ ONLY" in widget.text()
    assert widget.property("dataState")=="EMPTY" and widget.accessibleName()==widget.text()


def test_projection_identity_and_plain_text_read_only():
    app=QApplication.instance() or QApplication([])
    view=ProjectionList()
    a,b=uuid4(),uuid4()
    view.replace_rows((("same",a),("same",b)),identity=lambda v:v)
    view.setCurrentRow(1)
    view.replace_rows((("renamed",b),("same",a)),identity=lambda v:v)
    assert view.selected_payload()==b and view.currentRow()==0
    view.replace_rows((("same",a),),identity=lambda v:v)
    assert view.selected_payload() is None
    editor=ReadOnlyText()
    editor.setPlainText("<b>data</b>")
    assert editor.isReadOnly() and editor.toPlainText()=="<b>data</b>"
    assert label("<b>data</b>").textFormat() is Qt.TextFormat.PlainText


def test_multiselect_draft_apply_empty_cancel_and_select_all():
    app=QApplication.instance() or QApplication([])
    labels={"all":"All","clear":"Clear","apply":"Apply","cancel":"Cancel"}
    options=(("a","Same"),("b","Same"))
    dialog=MultiSelectDialog(None,title="Scope",options=options,selected=("b",),labels=labels)
    dialog.clear_button.click()
    assert dialog.selected()==()
    dialog.all_button.click()
    assert dialog.selected()==("a","b")
    QTimer.singleShot(0,dialog.reject)
    assert dialog.choose() is None
    empty=MultiSelectDialog(None,title="Scope",options=options,selected=("b",),labels=labels)
    empty.clear_button.click()
    QTimer.singleShot(0,empty.accept)
    assert empty.choose()==()


def test_confirmation_escape_default_and_task_progress():
    app=QApplication.instance() or QApplication([])
    observations=[]
    def escape():
        box=QApplication.activeModalWidget()
        observations.append((box.textFormat(),box.defaultButton().text(),box.escapeButton()==box.defaultButton()))
        QTest.keyClick(box,Qt.Key.Key_Escape)
    QTimer.singleShot(0,escape)
    result=question(None,"Confirm","<b>unsafe formatting</b>")
    assert result is QMessageBox.StandardButton.No
    assert observations[0][0] is Qt.TextFormat.PlainText and observations[0][2]
    bar=TaskProgress()
    task=TaskRef(uuid4(),TaskState.RUNNING,0,RevisionContext())
    bar.present(task)
    assert bar.minimum()==bar.maximum()==0
    bar.present(task,.42)
    assert bar.maximum()==100 and bar.value()==42
    bar.present(replace(task,state=TaskState.SUCCEEDED))
    assert bar.isHidden()
