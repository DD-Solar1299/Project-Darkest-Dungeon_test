"""Real parser + A13/A14 + I08, synthetic memory and Qt display only."""
from datetime import datetime, timezone
from uuid import uuid4
import pytest
from dd_viewer.bootstrap import create_isolated_workspace_service
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.workspace.transaction import MemoryTransactionStore
from dd_viewer.backend.workspace.draft import new_draft
from dd_viewer.shared.models.workspace import WorkspaceFile
from dd_viewer.shared.models.serialization import TokenEdit
from dd_viewer.shared.models.transaction import JournalState
from dd_viewer.shared.models.recovery import AutosaveStatus
from dd_viewer.shared.contracts.context import RequestContext

@pytest.fixture
def workspace():
    index = IndexStore()
    store = MemoryTransactionStore()
    f = WorkspaceFile(uuid4(), "a.json", b'{"name":"old"}')
    d = new_draft(uuid4(), (f,))
    sid = uuid4()
    def req(cap="workspace.apply"):
        return RequestContext("isolated-test", cap, str(d.workspace_id), uuid4(), sid)
    service = create_isolated_workspace_service(d, workspace_store=store, index_store=index,
        session_id=sid, authorize=lambda c: c.caller=="isolated-test",
        confirm_edit=lambda *_:True, confirm_commit=lambda *_:True,
        authorize_autosave=lambda _:True)
    edit = TokenEdit(f.file_id, f.fingerprint, 8, 13, b'"new"')
    try:
        yield service, store, d, req, edit
    finally:
        service.close()
        index.close()

def test_approval_lineage_and_blocked_commit(workspace):
    s, store, d, req, edit = workspace
    c = req()
    p = s.preview_token(edit,c)
    assert s.status().approval == "PENDING"
    with pytest.raises(PermissionError):
        s.apply(p.preview_id,c)
    s.approve(p.preview_id,c)
    assert s.status().approval == "ISSUED_RECHECK_REQUIRED"
    s.apply(p.preview_id,c)
    assert s.status().generation == 1 and s.status().dirty
    with pytest.raises(PermissionError):
        s.apply(p.preview_id,c)
    report = s.validate()
    assert not report.save_allowed and not report.export_allowed
    assert "candidate.physical.safety:UNKNOWN" in report.save_blockers
    receipt = s.attempt_commit(req("workspace.commit"))
    assert receipt.state is JournalState.ABORTED and not receipt.saved
    assert store.registry() == () and s.status().dirty
    assert s.status().transaction is JournalState.ABORTED

def test_undo_redo_and_stale_report(workspace):
    s, store, d, req, edit = workspace
    c = req()
    p = s.preview_token(edit,c)
    s.approve(p.preview_id,c)
    s.apply(p.preview_id,c)
    s.validate()
    s.undo(req(), expected_generation=1)
    assert s.status().validation_stale and s.status().can_redo
    assert s.status().generation == 2
    s.redo(req(), expected_generation=2)
    assert s.status().generation == 3 and s.status().can_undo
    assert s.status().validation_stale

def test_recovery_tick_and_no_registry(workspace):
    s, store, d, req, edit = workspace
    now = datetime.now(timezone.utc)
    assert s.autosave_tick(now=0,created_at=now) is AutosaveStatus.NOT_DUE
    assert s.autosave_tick(now=300,created_at=now) is AutosaveStatus.CAPTURED
    assert s.status().recovery_count == 1 and s.status().dirty
    assert store.registry() == ()

def test_qt_display_isolated(workspace, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from dd_viewer.frontend.app.workspace_panel import WorkspaceStatusPanel
    app = QApplication.instance() or QApplication([])
    s, store, d, req, edit = workspace
    panel = WorkspaceStatusPanel()
    try:
        assert "NOT_RUN" in panel.summary.text()
        s.validate()
        panel.render(s.status())
        assert "DIRTY" in panel.summary.text()
        assert "SAVE_BLOCK" in panel.details.toPlainText()
        assert "EXPORT_BLOCK" in panel.details.toPlainText()
        assert "candidate.physical.safety" in panel.details.toPlainText()
        from dd_viewer.frontend.ui_language import LANGUAGE_IDS,ui_text
        snapshot=s.status()
        for language in LANGUAGE_IDS:
            panel.ui=lambda key:ui_text(language,key)
            panel.render(snapshot)
            assert panel.save_button.text()==ui_text(language,"common.save")
            assert ui_text(language,"label.validation_candidate_report") in panel.details.toPlainText()
            assert "candidate.physical.safety" in panel.details.toPlainText()
            assert str(snapshot.workspace_id) in panel.summary.text()
            assert not panel.save_button.isEnabled() and not panel.export_button.isEnabled() and not panel.restore_button.isEnabled()

        assert not panel.save_button.isEnabled() and not panel.export_button.isEnabled()
        assert not panel.restore_button.isEnabled()
    finally:
        panel.close()
