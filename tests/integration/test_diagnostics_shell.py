"""Offscreen diagnostic/worker integration, synthetic paths only."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import time
from threading import Event
from dataclasses import replace
from uuid import uuid4
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from dd_viewer.bootstrap import create_read_session,create_preferences,create_diagnostics,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.task import TaskState,TaskEvent
from dd_viewer.shared.contracts.result import Result,ResultStatus


def wait_for(predicate):
    deadline=time.monotonic()+8
    while time.monotonic()<deadline:
        QApplication.processEvents()
        if predicate():
            return
        time.sleep(0.01)  # QTest.qWait holds the GIL and starves the worker thread
    assert predicate(),"Qt result timeout"


def test_exact_cancel_and_malformed_result_does_not_complete():
    app=QApplication.instance() or QApplication([])
    entered=Event()
    class Session:
        def execute(self,command,cancelled):
            entered.set()
            while not cancelled():
                time.sleep(.005)
            return Result(ResultStatus.OK)
        def close(self):
            pass
    diag=create_diagnostics()
    bridge=TaskBridge(Session,diagnostics=diag)
    results=[]
    bridge.completed.connect(lambda event,result:results.append(result))
    try:
        task=bridge.submit(ReadCommand(ReadOperation.REFRESH,source_id=uuid4(),source_revision=3,confirmed=True))
        wait_for(entered.is_set)
        assert task.revision_context.source_revision==3
        assert not bridge.cancel(uuid4())
        false=TaskEvent(replace(task,state=TaskState.SUCCEEDED),3,"task.succeeded",result_ref=task.operation_id)
        bridge._receive(false,Result(ResultStatus.OK,operation_id=uuid4()))
        assert bridge.busy and not results
        assert bridge.cancel(task.operation_id)
        assert bridge.active.state is TaskState.CANCEL_REQUESTED
        wait_for(lambda:not bridge.busy)
        assert len(results)==1 and results[0].status is ResultStatus.OK
        assert diag.snapshot().data.tasks[0].task.state is TaskState.SUCCEEDED
        bridge._receive(false,results[0])
        assert len(results)==1
    finally:
        bridge.cancel()
        wait_for(lambda:not bridge.busy)
        assert bridge.shutdown()


def test_diagnostic_failure_does_not_block_task():
    app=QApplication.instance() or QApplication([])
    class Broken:
        def record_task(self,*args):
            raise OSError("private path")
    bridge=TaskBridge(create_read_session,diagnostics=Broken())
    results=[]
    bridge.completed.connect(lambda event,result:results.append(result))
    try:
        bridge.submit(ReadCommand(ReadOperation.LIST))
        wait_for(lambda:not bridge.busy)
        assert not bridge.diagnostics_available
        assert results[0].status is ResultStatus.OK
    finally:
        assert bridge.shutdown()


def test_shell_error_count_clear_logs_and_verified_recheck(tmp_path):
    app=QApplication.instance() or QApplication([])
    navigation=RouteRegistry(enabled_routes=(*READ_ROUTES,"favorites"))
    favorites,settings=create_preferences(navigation,ui_language="koreana")
    diag=create_diagnostics()
    bridge=TaskBridge(create_read_session,diagnostics=diag)
    window=AppShell(navigation,"test",bridge,favorites=favorites,settings_service=settings)
    panel=window.read_panel
    root=tmp_path/"source"
    (root/"effects").mkdir(parents=True)
    path=root/"effects/a.effects.darkest"
    raw=b'effect: .name "alpha"'
    path.write_bytes(raw)
    try:
        window.show()
        window.open_route("settings")
        panel.path.setText(str(root))
        panel.kind.setCurrentIndex(3)
        panel.preview.click()
        wait_for(lambda:panel.candidate is not None and not bridge.busy)
        panel.confirm=lambda message:True
        panel.register.click()
        wait_for(lambda:panel.rows and panel.rows[0].scan_state=="READY" and not bridge.busy)
        ref=panel.rows[0].ref
        path.write_bytes(b"invalid header")
        panel.submit_refresh(ref)
        wait_for(lambda:not bridge.busy and diag.snapshot().data.issue_count==1)
        assert window.issues_label.text().endswith("1")
        window.issues_label.click()
        dp=window.diagnostic_panel
        assert dp.isVisible() and dp.tabs.currentIndex()==1 and dp.items.count()==1
        dp.tabs.setCurrentIndex(2)
        dp.confirm=lambda message:True
        dp.clear_logs()
        assert diag.snapshot().data.logs==() and diag.snapshot().data.issue_count==1
        assert window.issues_label.text().endswith("1")
        dp.tabs.setCurrentIndex(1)
        path.write_bytes(raw)
        dp.recheck.click()
        wait_for(lambda:not bridge.busy and diag.snapshot().data.issue_count==0)
        assert window.issues_label.text().endswith("0") and dp.items.count()==0
        window.version_label.click()
        assert dp.tabs.currentIndex()==0
        window.task_button.click()
        assert dp.tabs.currentIndex()==3 and dp.items.count()>0
        assert path.read_bytes()==raw
    finally:
        bridge.cancel()
        wait_for(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()
