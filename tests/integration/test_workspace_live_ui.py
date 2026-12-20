"""Live worker + AppShell route, explicit sample only; no game or disk."""
from time import monotonic, sleep
import pytest
from dd_viewer.bootstrap import create_read_session, READ_ROUTES
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation
from dd_viewer.shared.contracts.workspace_session import WorkspaceIntent, WorkspaceOperation as Op
from dd_viewer.shared.contracts.result import ResultStatus

def command(op, **kwargs):
    return ReadCommand(ReadOperation.WORKSPACE,workspace=WorkspaceIntent(op,**kwargs))

def test_live_session_exact_approval_and_no_real_save():
    session = create_read_session()
    try:
        def run(op,**kwargs):
            return session.execute(command(op,**kwargs),lambda:False)
        assert run(Op.STATUS).data.state is None
        s = run(Op.START).data
        assert s.state.base_ref is None and s.value=="original"
        p = run(Op.PREVIEW,generation=0,value="changed").data
        assert p.value=="original" and p.proposed=="changed"
        with pytest.raises(ValueError):
            command(Op.APPLY,generation=0,preview_id=p.state.preview.preview_id)
        assert run(Op.APPLY,generation=1,preview_id=p.state.preview.preview_id,confirmed=True).status is ResultStatus.ERROR
        a = run(Op.APPLY,generation=0,preview_id=p.state.preview.preview_id,confirmed=True).data
        assert a.value=="changed" and a.state.generation==1 and a.state.dirty
        assert run(Op.APPLY,generation=1,preview_id=p.state.preview.preview_id,confirmed=True).status is ResultStatus.ERROR
        v = run(Op.VALIDATE,generation=1).data
        assert not v.state.validation.save_allowed and not v.state.validation.export_allowed
        u = run(Op.UNDO,generation=1).data
        assert u.value=="original" and u.state.validation_stale
        assert run(Op.REDO,generation=2).data.value=="changed"
    finally:
        session.close()

def test_cancelled_preview_and_start_not_replaced():
    session = create_read_session()
    try:
        def run(op,**kwargs):
            return session.execute(command(op,**kwargs),lambda:False)
        s = run(Op.START).data
        assert run(Op.START).status is ResultStatus.ERROR
        p = run(Op.PREVIEW,generation=0,value="never applied").data
        v = run(Op.CANCEL,generation=0,preview_id=p.state.preview.preview_id).data
        assert v.value=="original" and v.state.preview is None
        assert run(Op.STATUS).data.state.workspace_id==s.state.workspace_id
    finally:
        session.close()

def test_appshell_live_workspace_navigation_and_dirty_close(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtWidgets import QApplication
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    import dd_viewer.frontend.app.workspace_page as module
    app = QApplication.instance() or QApplication([])
    bridge = TaskBridge(create_read_session)
    shell = AppShell(RouteRegistry(enabled_routes=READ_ROUTES),"test",bridge)
    page = shell.workspace_page
    shell.show()
    def drain():
        deadline = monotonic()+5
        while (bridge.busy or page.task_id is not None) and monotonic()<deadline:
            app.processEvents()
            sleep(.005)
        app.processEvents()
        assert not bridge.busy and page.task_id is None
    try:
        assert shell.open_route("data.workspace").supported and not page.isHidden()
        page.buttons[Op.START].click()
        drain()
        assert page.view.value=="original"
        page.input.setText("changed")
        page.buttons[Op.PREVIEW].click()
        drain()
        assert page.view.proposed=="changed"
        monkeypatch.setattr(module,"confirm",lambda *_:False)
        page.buttons[Op.APPLY].click()
        assert page.view.value=="original" and page.task_id is None
        monkeypatch.setattr(module,"confirm",lambda *_:True)
        page.buttons[Op.APPLY].click()
        drain()
        assert page.view.value=="changed"
        shell.open_route("home")
        assert page.isHidden()
        shell.go_back()
        assert page.view.state.dirty and page.view.value=="changed"
        page.buttons[Op.VALIDATE].click()
        drain()
        assert shell.ui("label.save_block") in page.panel.details.toPlainText()
        assert not page.panel.save_button.isEnabled() and not page.panel.export_button.isEnabled()
        assert not page.panel.restore_button.isEnabled()
        monkeypatch.setattr(module,"confirm",lambda *_:False)
        assert not shell.close()
        assert shell.isVisible()
    finally:
        monkeypatch.setattr(module,"confirm",lambda *_:True)
        drain()
        shell.close()
        assert bridge.shutdown()
