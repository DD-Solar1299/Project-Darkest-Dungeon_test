"""T03-10 composed UI workflow, synthetic sources and Qt offscreen only."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import hashlib
import time
from threading import Event
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication,QMessageBox
from dd_viewer.frontend.components.theme import DARK,LIGHT
from PySide6.QtTest import QTest
from dd_viewer.bootstrap import create_read_session,create_preferences,create_diagnostics,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.frontend.app import preferences_panel
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.preferences import FavoriteKind,SettingsPatch
from dd_viewer.frontend.components.state import DataState


def wait_for(predicate,timeout=8):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        QApplication.processEvents()
        if predicate():
            return
        QTest.qWait(10)
        time.sleep(.001)  # QTest waits alone can starve Python worker threads on Windows.
    assert predicate(),"Qt result timeout"


def make_window(factory=create_read_session):
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"favorites"))
    favorites,settings=create_preferences(nav,ui_language="koreana")
    settings.apply(SettingsPatch(0,(("search_mode","enter"),)))
    diag=create_diagnostics()
    bridge=TaskBridge(factory,diagnostics=diag)
    return bridge,AppShell(nav,"test",bridge,favorites=favorites,settings_service=settings),diag


def fixture(root,with_buff=False):
    (root/"effects").mkdir(parents=True)
    effect=root/"effects/a.effects.darkest"
    effect.write_bytes(b'effect: .name hit .buff_ids sharp' if with_buff else b'effect: .name hit .buff_ids missing')
    if with_buff:
        (root/"shared/buffs").mkdir(parents=True)
        (root/"shared/buffs/a.buffs.json").write_bytes(b'{"buffs":[{"id":"sharp","amount":0}]}')
    return effect


def register(window,root,kind):
    panel=window.read_panel
    assert window.open_route("settings").supported
    window.preference_panel.sections.setCurrentIndex(window.preference_panel.sections.findData("CFG-02"))
    panel.kind.setCurrentIndex(panel.kind.findData(kind.value))
    panel.path.setText(str(root))
    panel.preview.click()
    wait_for(lambda:panel.candidate is not None and not window.bridge.busy)
    panel.confirm=lambda _:True
    panel.register.click()
    wait_for(lambda:not window.bridge.busy and any(r.path==str(root) and r.scan_state=="READY" for r in panel.rows))
    return next(r.ref for r in panel.rows if r.path==str(root))


def search(window,text):
    panel=window.read_panel
    panel.field.setCurrentIndex(panel.field.findData("data_id"))
    panel.match.setCurrentIndex(panel.match.findData("exact"))
    window.search.setText(text)
    panel.enter_search()
    wait_for(lambda:panel.current_page is not None and not window.bridge.busy)


def finish(window,bridge):
    bridge.cancel()
    wait_for(lambda:not bridge.busy)
    window.preference_panel.discard_draft()
    window.close()
    assert bridge.shutdown()
    QApplication.processEvents()


def test_composed_source_search_favorite_back_recovery_and_read_only(tmp_path):
    app=QApplication.instance() or QApplication([])
    a,b=tmp_path/"a",tmp_path/"b"
    pa,pb=fixture(a,True),fixture(b)
    raw=pa.read_bytes()
    originals={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in tmp_path.rglob("*") if p.is_file()}
    bridge,window,diag=make_window()
    panel=window.read_panel
    preview=panel.viewer_preview
    try:
        window.show()
        app.processEvents()
        assert not panel.rows_observed and "미조회" in window.summary.text()
        first=register(window,a,SourceType.USER_CUSTOM)
        second=register(window,b,SourceType.LOCAL_MOD)
        window.open_route("home")
        assert window.ui("label.session_sources_value_verified_refresh_ready_value_selected_value").format(panel_rows_count=2,ready=2,selected=2) in window.summary.text()
        search(window,"hit")
        assert panel.current_page.total==2
        assert {h.record_ref.source_id for h in panel.hit_items}=={first.source_id,second.source_id}
        selected=next(i for i,h in enumerate(panel.hit_items) if h.record_ref.source_id==first.source_id)
        panel.results.setCurrentRow(selected)
        target=panel.record_target()
        panel.open_record.click()
        wait_for(lambda:preview.result is not None and not bridge.busy)
        assert preview.result.data.record.ref==target.record_ref
        assert preview.heading.presentation.permission.value=="READ ONLY"
        assert all(field.isReadOnly() for field in preview.texts)
        preview.relation_list.setCurrentRow(0)
        assert preview.selected_relation().other_ref.data_id=="sharp"
        preview.related_button.click()
        wait_for(lambda:preview.result is not None and preview.result.data.record.ref.data_id=="sharp" and not bridge.busy)
        preview.back.click()
        wait_for(lambda:preview.result is not None and preview.result.data.record.ref==target.record_ref and not bridge.busy)
        panel.record_favorite.click()
        assert len(window.favorites.list(FavoriteKind.RECORD).data)==1
        window.open_route("favorites")
        assert window.search.text()=="" and not preview.isVisible()
        window.go_back()
        wait_for(lambda:panel.current_page is not None and not bridge.busy)
        assert window.state.active_route=="home" and window.search.text()=="hit"
        assert panel.record_target()==target
        # A file read only in part is reported as an issue; the source stays readable.
        window.open_route("settings")
        pa.write_bytes(b"bad header")
        panel.submit_refresh(first)
        wait_for(lambda:not bridge.busy and diag.snapshot().data.issue_count==1)
        assert next(r for r in panel.rows if r.ref.source_id==first.source_id).scan_state=="READY"
        window.open_diagnostics(2)
        dp=window.diagnostic_panel
        dp.confirm=lambda _:True
        dp.clear_logs()
        assert diag.snapshot().data.issue_count==1 and not diag.snapshot().data.logs
        dp.tabs.setCurrentIndex(1)
        pa.write_bytes(raw)
        dp.recheck.click()
        wait_for(lambda:not bridge.busy and diag.snapshot().data.issue_count==0)
        window.go_back()
        wait_for(lambda:panel.current_page is not None and not bridge.busy)
        assert panel.record_target()==target and panel.current_page.total==2
        # Registry removal must neither delete files nor replace a favorite with the other source.
        window.open_route("settings")
        window.preference_panel.sections.setCurrentIndex(window.preference_panel.sections.findData("CFG-02"))
        row=next(i for i in range(panel.source_list.count()) if panel.source_list.item(i).data(Qt.ItemDataRole.UserRole).ref.source_id==first.source_id)
        panel.source_list.setCurrentRow(row)
        panel.remove.click()
        wait_for(lambda:not bridge.busy and len(panel.rows)==1)
        window.go_back()
        wait_for(lambda:panel.current_page is not None and not bridge.busy)
        assert panel.current_page.total==1 and panel.record_target() is None
        assert window.ui("label.previous_exact_reference_not_found_on_first_page") in panel.search_status.text()
        assert window.favorites.list(FavoriteKind.RECORD).data[0].target==target
        window.open_route("favorites")
        prefs=window.preference_panel
        prefs.tabs.setCurrentIndex(2)
        prefs.favorite_list.setCurrentRow(0)
        prefs.open_button.click()
        wait_for(lambda:not bridge.busy)
        assert preview.result is None and preview.heading.presentation.data is DataState.UNAVAILABLE
        assert originals=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in originals}
    finally:
        finish(window,bridge)
    # Session only: new composition has no persisted sources/preferences.
    bridge2,window2,_=make_window()
    try:
        window2.show()
        window2.read_panel.submit(ReadCommand(ReadOperation.LIST))
        wait_for(lambda:not bridge2.busy and window2.read_panel.rows_observed)
        assert window2.read_panel.rows==() and window2.ui("label.session_sources_value_verified_refresh_ready_value_selected_value").format(panel_rows_count=0,ready=0,selected=0) in window2.summary.text()
        assert not window2.favorites.snapshot().data.entries
    finally:
        finish(window2,bridge2)


def test_composed_dirty_settings_resize_and_deferred_route(monkeypatch):
    app=QApplication.instance() or QApplication([])
    bridge,window,_=make_window()
    try:
        window.show()
        app.processEvents()
        assert len(window.groups)==9 and sum(len(g.items) for g in window.groups)==51
        window.groups[0].button.click()
        window.groups[2].button.click()
        assert window.state.pinned=={"data","hero"}
        for width,height in ((1920,1080),(1280,800),(800,600),(1280,800)):
            window.resize(width,height)
            app.processEvents()
            assert window.sidebar.width()==(56 if width<1000 else 240)
            assert window.state.pinned=={"data","hero"}
        assert not window.open_route("monster.viewer").supported
        assert window.state.active_route=="home"
        window.open_route("settings")
        prefs=window.preference_panel
        theme=prefs.controls["theme"]
        theme.setCurrentIndex(theme.findData("light"))
        assert prefs.patch().changes and window.applied_settings.theme=="dark"
        monkeypatch.setattr(preferences_panel,"question",lambda *a,**k:QMessageBox.StandardButton.Cancel)
        assert not window.open_route("home").supported and window.state.active_route=="settings"
        assert not window.close() and window.isVisible() and bridge.accepting
        monkeypatch.setattr(preferences_panel,"question",lambda *a,**k:QMessageBox.StandardButton.No)
        assert window.open_route("home").supported and window.applied_settings.theme=="dark"
        assert DARK["bg_app"] in window.styleSheet()
    finally:
        finish(window,bridge)


def test_minimize_and_busy_close_keep_worker_then_safe_finish():
    app=QApplication.instance() or QApplication([])
    entered=Event()
    release=Event()
    class DelayedSession:
        def __init__(self):
            self.inner=create_read_session()
        def execute(self,command,cancelled):
            entered.set()
            if not release.wait(5):
                raise RuntimeError("test timeout")
            return self.inner.execute(command,cancelled)
        def close(self):
            self.inner.close()
    bridge,window,diag=make_window(DelayedSession)
    panel=window.read_panel
    try:
        window.show()
        panel.submit(ReadCommand(ReadOperation.LIST))
        wait_for(entered.is_set)
        assert bridge.busy
        window.showMinimized()
        app.processEvents()
        assert bridge.busy
        assert not window.close()
        release.set()
        wait_for(lambda:not bridge.busy and panel.rows_observed)
        window.showNormal()
        app.processEvents()
        assert diag.snapshot().data.tasks[0].task.state.value=="SUCCEEDED"
    finally:
        release.set()
        finish(window,bridge)


def test_loc_diagnostic_ui_language_retains_exact_result(tmp_path):
    from dd_viewer.shared.models.preferences import UI_LANGUAGE_OPTIONS
    app=QApplication.instance() or QApplication([])
    root=tmp_path/"mod"
    fixture(root)
    loc=root/"localization"
    loc.mkdir()
    path=loc/"test.string_table.xml"
    original=b'<root><language id="english"><entry id="present">A</entry><entry id="missing">B</entry></language><language id="koreana"><entry id="present">C</entry></language></root>'
    path.write_bytes(original)
    bridge,window,_=make_window()
    panel=window.read_panel
    try:
        window.show()
        register(window,root,SourceType.LOCAL_MOD)
        window.open_route("data")
        assert panel.loc_load.isEnabled()
        panel.loc_load.click()
        wait_for(lambda:panel.loc_list is not None and not bridge.busy)
        panel.loc_files.setCurrentIndex(0)
        panel.loc_source.setText("english")
        panel.loc_target.setText("koreana")
        assert panel.loc_run.isEnabled()
        panel.loc_run.click()
        wait_for(lambda:panel.loc_report is not None and not bridge.busy)
        data=panel.loc_report
        files=panel.loc_list
        choice=panel.loc_files.currentData()
        epoch=panel.loc_epoch
        assert data.missing_occurrences==1 and data.extra_occurrences==0
        for lang,_ in UI_LANGUAGE_OPTIONS:
            window.lang.setCurrentIndex(window.lang.findData(lang))
            app.processEvents()
            assert panel.loc_list is files and panel.loc_report is data
            assert panel.loc_files.currentData()==choice and panel.loc_epoch==epoch
            assert window.ui("alpha.loc.not_approval") in panel.loc_result.toPlainText()
            assert window.ui("alpha.loc.counts").format(missing=1,extra=0,issues=data.issue_count) in panel.loc_result.toPlainText()
            assert data.file_ref.fingerprint.digest in panel.loc_result.toPlainText()
            assert window.ui("alpha.loc.file_count").format(count=len(files.items)) in panel.loc_summary.text()
            assert window.applied_settings.game_language=="koreana"
            assert not bridge.busy
        panel.loc_target.setText("french")
        assert panel.loc_report is None and not panel.loc_result.toPlainText()
        assert path.read_bytes()==original
    finally:
        finish(window,bridge)
