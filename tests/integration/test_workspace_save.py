"""Workspace copy save/reopen in the app data folder (requirement 1 Workspace save).

Temp folders only. The source mod folder must be byte-identical afterwards and the only
written files are under <app data>/workspaces.
"""
import json
from threading import Timer
from uuid import uuid4
import pytest
from dd_viewer.backend.settings import workspace_save_storage as storage
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation as R
from dd_viewer.shared.contracts.workspace_copy import CopyIntent, CopyOperation as C
from dd_viewer.shared.contracts.workspace_project import ProjectIntent, ProjectOperation as P
from dd_viewer.shared.contracts.workspace_store import StoreIntent, StoreOperation as S
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType


def snapshot(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def open_session(root, app):
    session = create_read_session(app_root=app)
    run = lambda cmd: session.execute(cmd, lambda: False)
    preview = run(ReadCommand(R.PREVIEW, path=str(root), source_type=SourceType.LOCAL_MOD))
    ref = run(ReadCommand(R.REGISTER, token=preview.data.token, confirmed=True)).data.refresh_ref
    assert run(ReadCommand(R.REFRESH, source_id=ref.source_id, source_revision=ref.source_revision, confirmed=True)).status is ResultStatus.OK
    return session, run


def test_save_close_reopen_and_keep_editing(tmp_path):
    root, app = tmp_path / "mod", tmp_path / "app"
    (root / "heroes").mkdir(parents=True)
    (root / "a.json").write_bytes(b'{"name":"original"}')
    before = snapshot(root)
    session, run = open_session(root, app)
    copy = lambda op, **kw: run(ReadCommand(R.WORKSPACE, workspace=CopyIntent(op, **kw)))
    store = lambda op, **kw: run(ReadCommand(R.WORKSPACE, workspace=StoreIntent(op, **kw)))
    try:
        listing = copy(C.LIST).data
        plan = copy(C.PREVIEW, selections=(listing.sources[0].selection_id,)).data
        t = copy(C.APPLY, plan_id=plan.plan_id, confirmed=True).data.targets[0]
        edit = lambda op, g, **kw: run(ReadCommand(R.WORKSPACE, workspace=ProjectIntent(op, t.workspace_id, g, t.file_id, **kw)))
        v = edit(P.OPEN, t.generation).data
        token = next(x for x in v.tokens if x.raw == '"original"')
        p = edit(P.PREVIEW, t.generation, token=token, fingerprint=v.fingerprint, replacement='"saved"').data
        a = edit(P.APPLY, t.generation, preview_id=p.state.preview.preview_id, confirmed=True).data
        assert store(S.SAVE, workspace_id=t.workspace_id, generation=t.generation, confirmed=True).status is ResultStatus.ERROR  # stale
        saved = store(S.SAVE, workspace_id=t.workspace_id, generation=a.state.generation, confirmed=True).data
        assert saved.outcome == "SAVED" and saved.saves_persistent and saved.saved[0].opened
        assert saved.saved[0].paths == ("a.json",) and saved.saved[0].generation == a.state.generation
        assert store(S.RESTORE, workspace_id=t.workspace_id).status is ResultStatus.ERROR   # already open
    finally:
        session.close()
    files = [p.relative_to(app).as_posix() for p in app.rglob("*") if p.is_file()]
    assert files == [f"workspaces/{t.workspace_id}.json"]
    assert snapshot(root) == before

    session, run = open_session(root, app)       # "restart": new session, same app data
    store = lambda op, **kw: run(ReadCommand(R.WORKSPACE, workspace=StoreIntent(op, **kw)))
    try:
        listed = store(S.LIST).data
        assert [r.workspace_id for r in listed.saved] == [t.workspace_id] and not listed.saved[0].opened
        restored = store(S.RESTORE, workspace_id=t.workspace_id).data
        assert restored.outcome == "RESTORED" and restored.targets[0].supported
        r = restored.targets[0]
        edit = lambda op, g, **kw: run(ReadCommand(R.WORKSPACE, workspace=ProjectIntent(op, r.workspace_id, g, r.file_id, **kw)))
        v = edit(P.OPEN, r.generation).data
        assert any(x.raw == '"saved"' for x in v.tokens)
        drafts = run(ReadCommand(R.WORKSPACE, workspace=CopyIntent(C.LIST))).data.drafts
        assert [d.workspace_id for d in drafts] == [t.workspace_id]
        assert store(S.DELETE, workspace_id=t.workspace_id, confirmed=True).data.saved == ()
    finally:
        session.close()
    assert not any(p.is_file() for p in app.rglob("*")) and snapshot(root) == before


def test_tampered_save_is_skipped_not_loaded(tmp_path):
    from uuid import uuid4
    from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage, SavedProject, now
    from dd_viewer.shared.models.workspace import WorkspaceFile
    storage = FileWorkspaceSaveStorage(tmp_path)
    ws = uuid4()
    storage.save(SavedProject(ws, 3, now(), (WorkspaceFile(uuid4(), "a.json", b"{}"),)))
    assert [p.generation for p in storage.list()] == [3]
    path = tmp_path / "workspaces" / f"{ws}.json"
    data = json.loads(path.read_bytes())
    data["generation"] = 4
    path.write_text(json.dumps(data))
    assert storage.list() == () and storage.load_errors == 1
    with pytest.raises(ValueError):
        storage.get(ws)


def test_save_waits_for_a_reader_of_the_old_file(tmp_path, monkeypatch):
    """Windows refuses to replace a file that is being read, for example by a list of the saves."""
    saves, copy_id = storage.FileWorkspaceSaveStorage(tmp_path), uuid4()
    save = lambda generation: saves.save(storage.SavedProject(copy_id, generation, storage.now(), ()))
    save(0)
    reader = open(saves._path(copy_id), "rb")
    timer = Timer(.2, reader.close)
    timer.start()
    save(1)
    timer.join()
    assert saves.get(copy_id).generation == 1

    def refuse(*_):
        raise PermissionError("in use")
    monkeypatch.setattr(storage.os, "replace", refuse)
    monkeypatch.setattr(storage, "REPLACE_WAIT", 0)
    with pytest.raises(PermissionError):
        save(2)
    assert saves.get(copy_id).generation == 1 and [p.name for p in saves.folder.iterdir()] == [f"{copy_id}.json"]


def test_store_intent_requires_explicit_approval():
    from uuid import uuid4
    with pytest.raises(ValueError):
        StoreIntent(S.SAVE, workspace_id=uuid4(), generation=0)
    with pytest.raises(ValueError):
        StoreIntent(S.DELETE, workspace_id=uuid4())
    with pytest.raises(ValueError):
        StoreIntent(S.RESTORE, workspace_id=uuid4(), confirmed=True)
    StoreIntent(S.LIST)


def test_workspace_page_save_button(tmp_path, monkeypatch):
    """The Workspace page saves the selected copy through the same worker (app data only)."""
    from time import monotonic, sleep
    from PySide6.QtWidgets import QApplication
    from dd_viewer.bootstrap import READ_ROUTES
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    import dd_viewer.frontend.app.workspace_copy_panel as cp
    root, appdata = tmp_path / "mod", tmp_path / "app"
    (root / "heroes").mkdir(parents=True)
    (root / "a.json").write_bytes(b'{"name":"original"}')
    app = QApplication.instance() or QApplication([])

    def factory():
        session, _ = open_session(root, appdata)
        return session
    bridge = TaskBridge(factory)
    shell = AppShell(RouteRegistry(enabled_routes=READ_ROUTES), "test", bridge)
    panel = shell.workspace_page.copy_panel
    project = shell.workspace_page.project_panel

    def drain():
        deadline = monotonic() + 10
        while monotonic() < deadline:
            app.processEvents()
            if not bridge.busy and panel.task_id is None and project.task_id is None and project._auto is None:
                break
            sleep(.005)
        app.processEvents()
    import dd_viewer.frontend.app.workspace_page as wp
    monkeypatch.setattr(cp, "confirm", lambda *_: True)
    monkeypatch.setattr(wp, "confirm", lambda *_: True)
    try:
        shell.show()
        shell.open_route("data.workspace")
        panel.buttons[C.LIST].click()
        drain()
        assert not panel.save_button.isEnabled() and not panel.restore_button.isEnabled()
        panel.sources.item(0).setSelected(True)
        panel.buttons[C.PREVIEW].click()
        drain()
        panel.buttons[C.APPLY].click()
        drain()
        # The editor opened the copy (new generation): refresh the list, then save the current state.
        panel.buttons[C.LIST].click()
        drain()
        panel.projects.setCurrentIndex(1)
        assert panel.save_button.isEnabled()
        panel.save_button.click()
        drain()
        assert panel.view.outcome == "SAVED" and panel.view.saves_persistent
        assert [r.paths for r in panel.view.saved] == [("a.json",)] and panel.view.saved[0].opened
        assert panel.saved.currentData() is None          # an open copy is not offered for reopening
        assert len(list((appdata / "workspaces").glob("*.json"))) == 1
    finally:
        drain()
        shell.close()
        assert bridge.shutdown()


@pytest.mark.parametrize("busy", [PermissionError, FileNotFoundError])
def test_list_and_get_wait_for_a_save_in_progress(tmp_path, monkeypatch, busy):
    """While Windows swaps in the new file, reading it is refused for a moment. The copy must not vanish from the list."""
    saves, copy_id = storage.FileWorkspaceSaveStorage(tmp_path), uuid4()
    saves.save(storage.SavedProject(copy_id, 0, storage.now(), ()))
    monkeypatch.setattr(storage, "REPLACE_WAIT", 0)
    real, left = storage.Path.read_bytes, []

    def read(path):
        if left:
            left.pop()
            raise busy("in use")
        return real(path)
    monkeypatch.setattr(storage.Path, "read_bytes", read)
    left[:] = range(3)
    assert [p.workspace_id for p in saves.list()] == [copy_id] and saves.load_errors == 0
    left[:] = range(3)
    assert saves.get(copy_id).workspace_id == copy_id
    left[:] = range(1000)                                       # never free: reported as before, not hung
    assert saves.list() == () and saves.load_errors == 1
