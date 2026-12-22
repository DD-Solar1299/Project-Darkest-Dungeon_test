"""Data Files > Export Mod: saved Workspace copy -> checked output under <app data>/exports only."""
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
    assert manifest["files"][0]["changed"] and manifest["loc2_built"] and not manifest["loc2_skipped"]
    from dd_viewer.backend.localization.loc2 import key_hash, read_loc2
    built = made / "localization" / "t_koreana.loc2"
    assert out.export.files == ("localization/t.string_table.xml", "localization/t_english.loc2", "localization/t_koreana.loc2")
    assert read_loc2(built.read_bytes())[key_hash("hello")][0].raw == "안녕 %s".encode()
    assert {r["path"]: r.get("built_from") for r in manifest["files"]}["localization/t_koreana.loc2"] == "localization/t.string_table.xml"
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


def test_table_that_cannot_be_compiled_is_exported_as_xml_and_reported(tmp_path):
    from dd_viewer.backend.discovery.scanner import classify
    from dd_viewer.backend.parser.formats import parse_bytes
    from dd_viewer.backend.workspace.serializer import LexicalSerializer
    from dd_viewer.backend.settings.workspace_export import export_project
    from dd_viewer.backend.settings.workspace_save_storage import SavedProject, now
    from dd_viewer.shared.models.workspace import WorkspaceFile
    inspect = LexicalSerializer(classify=classify, parse=parse_bytes).inspect
    table = lambda rows: f'<root><language id="koreana">{rows}</language></root>'.encode()
    files = tuple(WorkspaceFile(uuid4(), "localization/" + name, table(rows)) for name, rows in (
        ("empty.string_table.xml", ""),
        ("a-b.string_table.xml", '<entry id="x">1</entry>'),
        ("a_b.string_table.xml", '<entry id="x">2</entry>')))
    out = export_project(tmp_path, SavedProject(uuid4(), 1, now(), files), inspect=inspect)
    assert out.loc2_skipped == (("localization/empty.string_table.xml", "NO_ENTRIES"),
                                ("localization/a_b.string_table.xml", "LOC2_NAME_CONFLICT"))
    assert out.files == (*(f.path for f in files), "localization/a_b_koreana.loc2")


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
    shell = AppShell(RouteRegistry(enabled_routes=READ_ROUTES), "test", bridge)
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
        shell.open_route("data.export")
        drain()
        assert not panel.isHidden() and panel.saved.currentData() is not None
        assert not panel.open_button.isEnabled()
        panel.export_button.click()
        drain()
        assert panel.view.outcome == "EXPORTED"
        assert panel.open_button.isEnabled()
        panel.open_button.click()
        assert [ep.Path(x) for x in opened] == [ep.Path(panel.folder)] and ep.Path(panel.folder).parent == appdata / "exports"
        game = tmp_path / "DarkestDungeon"
        (game / "_windows").mkdir(parents=True)
        (game / "_windows" / "darkest.exe").write_bytes(b"")
        monkeypatch.setattr(ep.QFileDialog, "getExistingDirectory", lambda *a: str(game))
        panel.pick_button.click()
        assert str(game) in panel.destination_label.text() and panel.default_button.isEnabled()
        panel.export_button.click()
        drain()
        assert panel.status.text() == shell.ui("alpha.export.folder_refused")
        assert [p.name for p in game.iterdir()] == ["_windows"]
        picked = tmp_path / "picked"
        picked.mkdir()
        monkeypatch.setattr(ep.QFileDialog, "getExistingDirectory", lambda *a: str(picked))
        panel.pick_button.click()
        panel.export_button.click()
        drain()
        assert panel.view.outcome == "EXPORTED" and ep.Path(panel.folder).parent == picked
        panel.default_button.click()
        assert panel.destination is None
        shell.open_route("home")
        assert panel.isHidden()
    finally:
        drain()
        shell.close()
        assert bridge.shutdown()


def test_export_to_picked_folder_and_refused_folders(tmp_path):
    from dd_viewer.backend.discovery.scanner import classify
    from dd_viewer.backend.parser.formats import parse_bytes
    from dd_viewer.backend.workspace.serializer import LexicalSerializer
    from dd_viewer.backend.settings.workspace_export import export_project, refuse_reason
    from dd_viewer.backend.settings.workspace_save_storage import SavedProject, now
    from dd_viewer.shared.models.workspace import WorkspaceFile
    inspect = LexicalSerializer(classify=classify, parse=parse_bytes).inspect
    project = SavedProject(uuid4(), 1, now(), (WorkspaceFile(uuid4(), "a.json", b'{"a":1}'),))
    picked = tmp_path / "my exports"
    picked.mkdir()
    out = export_project(None, project, inspect=inspect, destination=str(picked))
    assert ep_parent(out.folder) == picked and (picked / out.folder.split("\\")[-1].split("/")[-1] / "a.json").exists()
    game = tmp_path / "Games" / "DarkestDungeon"
    (game / "mods").mkdir(parents=True)
    (game / "_windows").mkdir()
    (game / "_windows" / "darkest.exe").write_bytes(b"")
    saves = tmp_path / "Documents" / "Darkest" / "profile_0"
    saves.mkdir(parents=True)
    (saves / "persist.game.json").write_bytes(b"")
    steam = tmp_path / "Steam" / "steamapps" / "workshop"
    steam.mkdir(parents=True)
    source = tmp_path / "some mod"
    source.mkdir()
    assert refuse_reason(game / "mods") == "game_folder"
    assert refuse_reason(game.parent) == "game_folder"          # parent holding the install
    assert refuse_reason(saves) == "save_folder" and refuse_reason(saves.parent) == "save_folder"
    assert refuse_reason(steam) == "steam_library"
    assert refuse_reason(source / "x", forbidden=(source,)) == "source_or_program_folder"
    assert refuse_reason("relative/path") == "not_absolute"
    assert refuse_reason(picked) is None
    with pytest.raises(PermissionError):
        export_project(None, project, inspect=inspect, destination=str(game / "mods"))
    assert list((game / "mods").iterdir()) == []


def ep_parent(folder):
    from pathlib import Path
    return Path(folder).parent


def test_destination_only_for_export():
    with pytest.raises(ValueError):
        StoreIntent(S.SAVE, workspace_id=uuid4(), generation=0, confirmed=True, destination="C:/x")
    StoreIntent(S.EXPORT, workspace_id=uuid4(), confirmed=True, destination="C:/x")


def test_translation_tool_hands_entry_to_workspace_editor(tmp_path, monkeypatch):
    """Translation row -> 'Fix in Workspace' -> copy preview (user approves) -> editor at that entry."""
    from time import monotonic, sleep
    from PySide6.QtWidgets import QApplication
    from dd_viewer.bootstrap import READ_ROUTES
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    import dd_viewer.frontend.app.workspace_copy_panel as cp
    import dd_viewer.frontend.app.workspace_page as wp
    from dd_viewer.shared.contracts.workspace_copy import CopyOperation
    root, appdata = tmp_path / "mod", tmp_path / "app"
    (root / "localization").mkdir(parents=True)
    (root / "heroes").mkdir()
    (root / "localization" / "t.string_table.xml").write_bytes(TABLE)
    before = snapshot(root)
    app = QApplication.instance() or QApplication([])
    bridge = TaskBridge(lambda: open_session(root, appdata)[0])
    shell = AppShell(RouteRegistry(enabled_routes=(*READ_ROUTES, "tools.translation")), "test", bridge)
    tr, copy, project = shell.translation_panel, shell.workspace_page.copy_panel, shell.workspace_page.project_panel

    def drain():
        deadline = monotonic() + 10
        while monotonic() < deadline:
            app.processEvents()
            if not bridge.busy and tr.task_id is None and copy.task_id is None and project.task_id is None and project._auto is None:
                app.processEvents()
                if not bridge.busy and copy.task_id is None and project.task_id is None:
                    break
            sleep(.005)
    monkeypatch.setattr(cp, "confirm", lambda *_: True)
    monkeypatch.setattr(wp, "confirm", lambda *_: True)
    try:
        shell.show()
        shell.open_route("tools.translation")
        drain()
        tr.target.setCurrentIndex(tr.target.findData("koreana"))
        drain()
        row = next(i for i, r in enumerate(tr.page.rows) if r.key == "hello")
        tr.table.setCurrentCell(row, 0)
        app.processEvents()
        assert not tr.edit_button.isHidden()
        tr.edit_button.click()
        drain()
        assert shell.state.active_route == "data.workspace"
        assert copy.view.plan_id is not None                   # copy previewed, waiting for approval
        copy.buttons[CopyOperation.APPLY].click()
        drain()
        assert project.view is not None and project.view.tokens[0].raw == "안녕 %"
        # Second time: the open copy is reused, no new copy.
        shell.open_route("tools.translation")
        drain()
        row = next(i for i, r in enumerate(tr.page.rows) if r.key == "bark" and r.occurrence == 1)
        tr.table.setCurrentCell(row, 0)
        app.processEvents()
        tr.edit_button.click()
        drain()
        assert len(copy.view.drafts) == 1 and project.view.tokens[0].raw == "둘"
        assert snapshot(root) == before
    finally:
        drain()
        shell.close()
        assert bridge.shutdown()
