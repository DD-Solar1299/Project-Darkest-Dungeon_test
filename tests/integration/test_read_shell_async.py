"""Offscreen Qt signal/worker integration, not native Windows IME/DPI acceptance."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import time
from threading import get_ident,Event

from PySide6.QtCore import Qt
from PySide6.QtGui import QInputMethodEvent
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest

from dd_viewer.bootstrap import create_read_session,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SourceUpdate
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.contracts.task import TaskState


def wait_for(predicate,timeout=8):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        QApplication.processEvents()
        if predicate():
            return
        QTest.qWait(10)
        time.sleep(.001)  # Yield the Python GIL to the actual read worker on Windows.
    assert predicate(),"timed out waiting for Qt result"


def test_worker_ownership_cancel_and_actual_terminal():
    app=QApplication.instance() or QApplication([])
    owner=get_ident()
    calls=[]
    entered=Event()
    class Session:
        def __init__(self):
            calls.append(("create",get_ident()))
        def execute(self,command,cancelled):
            calls.append(("execute",get_ident()))
            entered.set()
            while not cancelled():
                time.sleep(0.005)
            # Model cancellation arriving after a successful commit.
            return Result(ResultStatus.OK,SourceUpdate((),message_key="already_committed"))
        def close(self):
            calls.append(("close",get_ident()))
    bridge=TaskBridge(Session)
    events=[];results=[]
    bridge.event.connect(lambda event:events.append((event.task.state,get_ident())))
    bridge.completed.connect(lambda event,result:results.append(result))
    from uuid import uuid4
    try:
        bridge.submit(ReadCommand(ReadOperation.REFRESH,source_id=uuid4(),source_revision=0,confirmed=True))
        wait_for(entered.is_set)
        assert not bridge.shutdown()
        assert bridge.cancel()
        wait_for(lambda:bool(results))
        assert results[0].status is ResultStatus.OK
        assert TaskState.CANCEL_REQUESTED in [s for s,_ in events]
        assert events[-1][0] is TaskState.SUCCEEDED
        assert all(t==owner for _,t in events)
    finally:
        bridge.cancel()
        wait_for(lambda:not bridge.busy)
        assert bridge.shutdown()
    assert [name for name,_ in calls]==["create","execute","close"]
    assert len({thread for _,thread in calls})==1 and calls[0][1]!=owner


def test_shell_source_registration_search_and_stale_query(tmp_path):
    app=QApplication.instance() or QApplication([])
    root=tmp_path/"source"
    (root/"effects").mkdir(parents=True)
    (root/"effects/a.effects.darkest").write_bytes('effect: .name "alpha" .buff_ids "sharp"\neffect: .name "한글"'.encode())
    bridge=TaskBridge(create_read_session)
    window=AppShell(RouteRegistry(enabled_routes=READ_ROUTES),"test",bridge)
    panel=window.read_panel
    try:
        window.show()
        app.processEvents()
        assert window.search.isEnabled()
        assert window.open_route("settings").supported
        panel.path.setText(str(root))
        panel.kind.setCurrentIndex(3)
        panel.preview.click()
        wait_for(lambda:panel.candidate is not None and not bridge.busy)
        panel.confirm=lambda message:True
        panel.register.click()
        wait_for(lambda:bool(panel.rows) and panel.rows[0].scan_state=="READY" and not bridge.busy)
        assert window.open_route("data.custom").supported
        assert panel.source_list.count()==1
        assert panel.registration.isVisible()  # FA-08: registration is available at the source page.
        assert window.open_route("data.base").supported
        assert panel.source_list.count()==0
        window.go_back()
        assert window.state.active_route=="data.custom"
        window.search.setText("alpha")
        panel.enter_search()
        wait_for(lambda:panel.current_page is not None and not bridge.busy)
        assert panel.current_page.total==1 and panel.hit_items[0].record_ref.data_id=="alpha"
        window.search.setText("alpha")
        panel.run_search()
        window.search.setText("한")
        panel.enter_search()
        wait_for(lambda:panel.current_page is not None and not bridge.busy and panel.hit_items and panel.hit_items[0].record_ref.data_id=="한글")
        panel.selected_types=()
        panel.search_changed()
        panel.enter_search()
        wait_for(lambda:panel.current_page is not None and not bridge.busy)
        assert panel.current_page.total==0 and not panel.hit_items
        window.search.clear()
        assert not panel.search_box.isVisible()
        window.open_route("settings")
        assert panel.source_list.count()==1
        panel.remove.click()
        wait_for(lambda:not panel.rows and not bridge.busy)
        assert (root/"effects/a.effects.darkest").is_file()
    finally:
        bridge.cancel()
        wait_for(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()
        app.processEvents()


def test_ime_preedit_does_not_submit_until_commit():
    app=QApplication.instance() or QApplication([])
    bridge=TaskBridge(create_read_session)
    window=AppShell(RouteRegistry(enabled_routes=READ_ROUTES),"test",bridge)
    panel=window.read_panel
    submitted=[]
    bridge.event.connect(lambda event:submitted.append(event.task.state) if event.task.state is TaskState.QUEUED else None)
    try:
        window.show()
        window.search.setFocus()
        app.sendEvent(window.search,QInputMethodEvent("ㅎ",[]))
        QTest.qWait(350)
        assert window.search.composing and not submitted
        commit=QInputMethodEvent()
        commit.setCommitString("한")
        app.sendEvent(window.search,commit)
        wait_for(lambda:panel.current_page is not None and not bridge.busy)
        assert window.search.text()=="한" and len(submitted)==1
    finally:
        bridge.cancel()
        wait_for(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()
        app.processEvents()


def test_localization_diagnostic_ui_read_only_and_invalidation(tmp_path):
    app=QApplication.instance() or QApplication([])
    root=tmp_path/"source"
    (root/"effects").mkdir(parents=True)
    (root/"effects/a.effects.darkest").write_bytes(b'effect: .name alpha')
    (root/"localization").mkdir()
    xml=root/"localization/a.string_table.xml"
    raw=b'<root><language id="english"><entry id="k">%s</entry></language><language id="koreana"><entry id="k">%d</entry></language></root>'
    xml.write_bytes(raw)
    bridge=TaskBridge(create_read_session)
    window=AppShell(RouteRegistry(enabled_routes=READ_ROUTES),"test",bridge)
    panel=window.read_panel
    try:
        window.show()
        window.open_route("settings")
        panel.path.setText(str(root))
        panel.kind.setCurrentIndex(3)
        panel.preview.click()
        wait_for(lambda:panel.candidate is not None and not bridge.busy)
        panel.confirm=lambda _:True
        panel.register.click()
        wait_for(lambda:panel.rows and panel.rows[0].scan_state=="READY" and not bridge.busy)
        window.open_route("data.custom")
        assert panel.loc_box.isVisible() and panel.loc_load.isEnabled()
        panel.loc_load.click()
        wait_for(lambda:panel.loc_list is not None and not bridge.busy)
        assert panel.loc_files.count()==1
        assert "english, koreana" in panel.loc_result.toPlainText()
        assert not panel.loc_run.isEnabled()
        panel.loc_source.setText("english")
        panel.loc_target.setText("english")
        assert not panel.loc_run.isEnabled()
        panel.loc_target.setText("koreana")
        assert panel.loc_run.isEnabled()
        panel.loc_run.click()
        wait_for(lambda:"PROTECTED_SIGNATURE_MISMATCH" in panel.loc_result.toPlainText() and not bridge.busy)
        assert "ISSUES_OBSERVED" in panel.loc_result.toPlainText()
        assert xml.read_bytes()==raw
        panel.loc_target.setText("english")
        assert "PROTECTED_SIGNATURE_MISMATCH" not in panel.loc_result.toPlainText()
        panel.selected_types=()
        panel.search_changed()
        assert not panel.loc_load.isEnabled() and panel.loc_list is None
        panel.selected_types=tuple(x.ref.source_type for x in panel.rows)
        panel.search_changed()
        panel.loc_load.click()
        wait_for(lambda:panel.loc_list is not None and not bridge.busy)
        window.open_route("home")
        assert panel.loc_list is None and not panel.loc_box.isVisible()
    finally:
        bridge.cancel()
        wait_for(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()
