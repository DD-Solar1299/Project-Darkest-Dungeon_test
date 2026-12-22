"""Tools > Export: saved Workspace copy -> checked output under <app data>/exports only."""
import json
from uuid import uuid4
import pytest
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation as R
from dd_viewer.shared.contracts.workspace_copy import CopyIntent, CopyOperation as C
from dd_viewer.shared.contracts.workspace_project import ProjectIntent, ProjectOperation as P
from dd_viewer.shared.contracts.workspace_store import StoreIntent, StoreOperation as S
from dd_viewer.shared.contracts.result import ResultStatus
from tests.integration.test_workspace_save import open_session, snapshot
from tests.unit.test_workspace_localization import TABLE


def test_translation_edit_save_and_export(tmp_path):
    root, app = tmp_path / "mod", tmp_path / "app"
    (root / "localization").mkdir(parents=True)
    (root / "localization" / "t.string_table.xml").write_bytes(TABLE)
    before = snapshot(root)
    session, run = open_session(root, app)
    copy = lambda op, **kw: run(ReadCommand(R.WORKSPACE, workspace=CopyIntent(op, **kw)))
    store = lambda op, **kw: run(ReadCommand(R.WORKSPACE, workspace=StoreIntent(op, **kw)))
    try:
        listing = copy(C.LIST).data
        plan = copy(C.PREVIEW, selections=(listing.sources[0].selection_id,)).data
        t = copy(C.APPLY, plan_id=plan.plan_id, confirmed=True).data.targets[0]
        assert store(S.EXPORT, workspace_id=t.workspace_id, confirmed=True).status is ResultStatus.ERROR  # not saved yet
        edit = lambda op, g, **kw: run(ReadCommand(R.WORKSPACE, workspace=ProjectIntent(op, t.workspace_id, g, t.file_id, **kw)))
        v = edit(P.OPEN, t.generation, locate=("koreana", "hello", 0)).data
        p = edit(P.PREVIEW, t.generation, token=v.tokens[0], fingerprint=v.fingerprint, replacement="안녕 %s").data
        a = edit(P.APPLY, t.generation, preview_id=p.state.preview.preview_id, confirmed=True).data
        store(S.SAVE, workspace_id=t.workspace_id, generation=a.state.generation, confirmed=True)
        out = store(S.EXPORT, workspace_id=t.workspace_id, confirmed=True).data
        assert out.outcome == "EXPORTED" and out.export.string_tables == 1 and not out.export.blocked
    finally:
        session.close()
    folder = app / "exports"
    [made] = [p for p in folder.iterdir()]
    assert str(made) == out.export.folder and not made.name.startswith(".tmp")
    xml = (made / "localization" / "t.string_table.xml").read_bytes()
    assert "안녕 %s".encode() in xml and xml != TABLE
    manifest = json.loads((made / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["files"][0]["changed"] and manifest["loc2_built"] is False
    assert (made / "README_내보내기.txt").exists()
    assert snapshot(root) == before                       # the mod folder is untouched


def test_export_blocks_broken_files_and_writes_nothing(tmp_path):
    from dd_viewer.backend.discovery.scanner import classify
    from dd_viewer.backend.parser.formats import parse_bytes
    from dd_viewer.backend.workspace.serializer import LexicalSerializer
    from dd_viewer.backend.settings.workspace_export import export_project
    from dd_viewer.backend.settings.workspace_save_storage import SavedProject, now
    from dd_viewer.shared.models.workspace import WorkspaceFile
    inspect = LexicalSerializer(classify=classify, parse=parse_bytes).inspect
    good = WorkspaceFile(uuid4(), "a.json", b'{"a":1}')
    bad = WorkspaceFile(uuid4(), "localization/x.string_table.xml", b"<root><language id='en'>")
    out = export_project(tmp_path, SavedProject(uuid4(), 1, now(), (good, bad)), inspect=inspect)
    assert out.folder is None and out.blocked == (("localization/x.string_table.xml", "ERROR"),)
    assert not (tmp_path / "exports").exists()
    reserved = WorkspaceFile(uuid4(), "manifest.json", b"{}")
    assert export_project(tmp_path, SavedProject(uuid4(), 1, now(), (reserved,)), inspect=inspect).blocked == (("manifest.json", "RESERVED_NAME"),)
    with pytest.raises(PermissionError):
        export_project(tmp_path, SavedProject(uuid4(), 1, now(), (good,)), inspect=inspect, forbidden=(tmp_path,))
    assert not (tmp_path / "exports").exists()


def test_export_screen(tmp_path, monkeypatch):
    from time import monotonic, sleep
    from PySide6.QtWidgets import QApplication
    from dd_viewer.bootstrap import READ_ROUTES
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    import dd_viewer.frontend.app.export_panel as ep
    import dd_viewer.frontend.app.workspace_page as wp
    root, appdata = tmp_path / "mod", tmp_path / "app"
    (root / "heroes").mkdir(parents=True)
    (root / "a.json").write_bytes(b'{"name":"original"}')
    app = QApplication.instance() or QApplication([])

    def factory():
        session, run = open_session(root, appdata)
        listing = run(ReadCommand(R.WORKSPACE, workspace=CopyIntent(C.LIST))).data
        plan = run(ReadCommand(R.WORKSPACE, workspace=CopyIntent(C.PREVIEW, selections=(listing.sources[0].selection_id,)))).data
        d = run(ReadCommand(R.WORKSPACE, workspace=CopyIntent(C.APPLY, plan_id=plan.plan_id, confirmed=True))).data.drafts[0]
        run(ReadCommand(R.WORKSPACE, workspace=StoreIntent(S.SAVE, workspace_id=d.workspace_id, generation=d.generation, confirmed=True)))
        return session
    bridge = TaskBridge(factory)
    shell = AppShell(RouteRegistry(enabled_routes=(*READ_ROUTES, "tools.document_export")), "test", bridge)
    panel = shell.export_panel

    def drain():
        deadline = monotonic() + 10
        while monotonic() < deadline:
            app.processEvents()
            if not bridge.busy and panel.task_id is None:
                break
            sleep(.005)
        app.processEvents()
    monkeypatch.setattr(ep, "confirm", lambda *_: True)
    monkeypatch.setattr(wp, "confirm", lambda *_: True)
    opened = []
    monkeypatch.setattr(ep.QDesktopServices, "openUrl", lambda url: opened.append(url.toLocalFile()))
    try:
        shell.show()
        shell.open_route("tools.document_export")
        drain()
        assert not panel.isHidden() and panel.saved.currentData() is not None
        assert not panel.open_button.isEnabled()
        panel.export_button.click()
        drain()
        assert panel.view.outcome == "EXPORTED"
        assert panel.open_button.isEnabled()
        panel.open_button.click()
        assert opened == [panel.folder] and (appdata / "exports") in [p.parent for p in [ep.Path(panel.folder)]]
        shell.open_route("home")
        assert panel.isHidden()
    finally:
        drain()
        shell.close()
        assert bridge.shutdown()
