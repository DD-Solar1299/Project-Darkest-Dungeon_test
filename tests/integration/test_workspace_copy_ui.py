"""Registered fixture -> verified inventory -> exact copy stage -> UI; no original writes."""
from time import monotonic,sleep
from dd_viewer.bootstrap import create_read_session,READ_ROUTES
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.workspace_copy import CopyIntent,CopyOperation as Op
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

def command(op,**kwargs):
    return ReadCommand(R.WORKSPACE,workspace=CopyIntent(op,**kwargs))

def register(session,root):
    def run(c):
        return session.execute(c,lambda:False)
    preview=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD))
    ref=run(ReadCommand(R.REGISTER,token=preview.data.token,confirmed=True)).data.refresh_ref
    result=run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True))
    assert result.status is ResultStatus.OK
    return ref

def fixture(root):
    root.mkdir()
    (root/"heroes").mkdir()
    (root/"a.json").write_bytes(b'{"name":"original"}')
    (root/"b.json").write_bytes(b'{"name":"second"}')
    return root

def test_copy_project_list_and_conflict(tmp_path):
    root=fixture(tmp_path/"mod")
    session=create_read_session()
    try:
        register(session,root)
        def run(op,**kw):
            return session.execute(command(op,**kw),lambda:False)
        v=run(Op.LIST).data
        a=next(s for s in v.sources if s.path=="a.json")
        assert not v.registered and not v.drafts
        p=run(Op.PREVIEW,selections=(a.selection_id,)).data
        assert p.results[0].status=="READY" and not p.drafts
        v=run(Op.APPLY,plan_id=p.plan_id,confirmed=True).data
        assert v.outcome=="STAGED" and len(v.drafts)==1 and not v.registered
        d=v.drafts[0]
        assert d.files[0].source.source_id==a.source.source_id and d.files[0].fingerprint==a.fingerprint
        assert (root/"a.json").read_bytes()==b'{"name":"original"}'
        b=next(s for s in v.sources if s.path=="b.json")
        p=run(Op.PREVIEW,selections=(a.selection_id,b.selection_id),target_id=d.workspace_id,target_generation=d.generation).data
        assert [x.status for x in p.results]==["CONFLICT","READY"]
        v=run(Op.APPLY,plan_id=p.plan_id,confirmed=True).data
        assert v.outcome=="PARTIAL" and len(v.drafts[0].files)==2 and not v.registered
        assert run(Op.APPLY,plan_id=p.plan_id,confirmed=True).status is ResultStatus.ERROR
        assert run(Op.IMPORT_STATUS).data.outcome=="IMPORT_BLOCKED"
    finally:
        session.close()

def test_changed_source_bytes_not_staged(tmp_path):
    root=fixture(tmp_path/"mod")
    session=create_read_session()
    try:
        register(session,root)
        def run(op,**kw):
            return session.execute(command(op,**kw),lambda:False)
        v=run(Op.LIST).data
        a=next(s for s in v.sources if s.path=="a.json")
        p=run(Op.PREVIEW,selections=(a.selection_id,)).data
        (root/"a.json").write_bytes(b'{"name":"changed"}')
        v=run(Op.APPLY,plan_id=p.plan_id,confirmed=True).data
        assert v.outcome=="NO_COPY" and v.results[0].status=="ERROR" and not v.drafts
    finally:
        session.close()

def test_stale_index_and_cancel(tmp_path):
    root=fixture(tmp_path/"mod")
    session=create_read_session()
    try:
        ref=register(session,root)
        def run(op,**kw):
            return session.execute(command(op,**kw),lambda:False)
        v=run(Op.LIST).data
        p=run(Op.PREVIEW,selections=(v.sources[0].selection_id,)).data
        assert run(Op.CANCEL,plan_id=p.plan_id).data.outcome=="CANCELLED"
        p=run(Op.PREVIEW,selections=(v.sources[0].selection_id,)).data
        session.execute(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True),lambda:False)
        assert run(Op.APPLY,plan_id=p.plan_id,confirmed=True).status is ResultStatus.ERROR
        assert not run(Op.LIST).data.drafts
    finally:
        session.close()

def test_workspace_copy_panel_with_real_worker(tmp_path,monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtWidgets import QApplication
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    import dd_viewer.frontend.app.workspace_copy_panel as cp
    import dd_viewer.frontend.app.workspace_page as wp
    root=fixture(tmp_path/"mod")
    app=QApplication.instance() or QApplication([])
    def factory():
        session=create_read_session()
        register(session,root)
        return session
    bridge=TaskBridge(factory)
    shell=AppShell(RouteRegistry(enabled_routes=READ_ROUTES),"test",bridge)
    panel=shell.workspace_page.copy_panel
    project=shell.workspace_page.project_panel
    from dd_viewer.shared.contracts.workspace_project import ProjectOperation as P
    import dd_viewer.frontend.app.workspace_project_panel as pp
    shell.show()
    def drain():
        deadline=monotonic()+10
        while monotonic()<deadline:
            app.processEvents()
            if not bridge.busy and panel.task_id is None and project.task_id is None and project._auto is None:
                app.processEvents()
                if not bridge.busy and project._auto is None:
                    break
            sleep(.005)
        assert not bridge.busy and panel.task_id is None and project.task_id is None
    try:
        shell.open_route("data.workspace")
        assert panel.buttons[Op.APPLY].property("actionRole")=="primary"
        assert panel.buttons[Op.CANCEL].property("actionRole")=="secondary"
        assert project.buttons[P.APPLY].property("actionRole")=="primary"
        assert panel.details.isReadOnly()
        panel.buttons[Op.LIST].click()
        assert not panel.task_progress.isHidden()
        assert project.task_progress.isHidden()
        assert shell.workspace_page.task_progress.isHidden()
        drain()
        assert panel.task_progress.isHidden()
        assert panel.heading.property("statusBadge") is True
        assert panel.sources.count()>=2
        panel.sources.item(0).setSelected(True)
        panel.buttons[Op.PREVIEW].click()
        drain()
        assert panel.view.plan_id is not None
        monkeypatch.setattr(cp,"confirm",lambda *_:False)
        panel.buttons[Op.APPLY].click()
        assert not panel.view.drafts
        monkeypatch.setattr(cp,"confirm",lambda *_:True)
        panel.buttons[Op.APPLY].click()
        drain()
        assert len(panel.view.drafts)==1 and not panel.view.registered
        assert project.view is not None and project.view.target.supported
        project.input.setText('"edited"')
        if project.tokens.count()>1:project.tokens.setCurrentIndex(1)
        token=project.tokens.currentData()
        snapshot=project.view
        target=project.targets.currentData()
        project.translate()
        assert project.targets.currentData()==target and project.targets.currentText()==project.target_text(target)
        assert project.tokens.currentData()==token and project.view is snapshot
        assert project.input.text()=='"edited"'
        # Restore the existing test's original edit target.
        project.tokens.setCurrentIndex(0)

        project.buttons[P.PREVIEW].click()
        assert not project.task_progress.isHidden()
        assert panel.task_progress.isHidden()
        drain()
        assert project.task_progress.isHidden()
        assert project.note.property("statusBadge") is True
        assert project.view.proposed is not None
        monkeypatch.setattr(pp,"confirm",lambda *_:False)
        project.buttons[P.APPLY].click()
        assert project.view.proposed is not None
        monkeypatch.setattr(pp,"confirm",lambda *_:True)
        project.buttons[P.APPLY].click()
        drain()
        assert any(t.raw=='"edited"' for t in project.view.tokens)
        project.buttons[P.VALIDATE].click()
        drain()
        assert not project.view.state.validation.save_allowed
        shell.open_route("home")
        shell.go_back()
        assert panel.possibly_dirty
        monkeypatch.setattr(wp,"confirm",lambda *_:False)
        assert not shell.close()
    finally:
        monkeypatch.setattr(wp,"confirm",lambda *_:True)
        drain()
        shell.close()
        assert bridge.shutdown()
