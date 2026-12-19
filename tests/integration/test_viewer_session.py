"""Fixed read-session adapter and common Qt inspector; no domain Viewer activation."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import time
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from dd_viewer.bootstrap import create_read_session,create_preferences,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.preferences import FavoriteKind,FavoriteTarget
from dd_viewer.shared.errors import ErrorCode


def fixture(root):
    (root/"effects").mkdir(parents=True)
    (root/"shared/buffs").mkdir(parents=True)
    a=root/"effects/a.effects.darkest"
    a.write_bytes(b'effect: .name hit .buff_ids sharp .buff_ids missing')
    (root/"shared/buffs/a.buffs.json").write_bytes(b'{"buffs":[{"id":"sharp","amount":0}]}')
    return a


def execute(session,op,**kwargs):
    return session.execute(ReadCommand(op,**kwargs),lambda:False)


def test_local_detail_registration_and_scope(tmp_path):
    root=tmp_path/"a"
    path=fixture(root)
    raw=path.read_bytes()
    session=create_read_session()
    try:
        candidate=execute(session,ReadOperation.PREVIEW,path=str(root),source_type=SourceType.USER_CUSTOM).data
        source=execute(session,ReadOperation.REGISTER,token=candidate.token,confirmed=True).data.refresh_ref
        assert execute(session,ReadOperation.REFRESH,source_id=source.source_id,source_revision=0,confirmed=True).status is ResultStatus.OK
        page=execute(session,ReadOperation.VIEW_LIST,query=Query("effect","english"),source_types=SOURCE_TYPES).data
        ref=page.items[0].ref
        detail=execute(session,ReadOperation.DETAIL,record_ref=ref,source_types=SOURCE_TYPES,expected_index_revision=page.index_revision)
        assert detail.data.record.ref==ref and detail.status is ResultStatus.PARTIAL
        assert execute(session,ReadOperation.DETAIL,record_ref=ref,source_types=()).errors[0].code is ErrorCode.ACCESS_DENIED
        assert execute(session,ReadOperation.REMOVE,source_id=source.source_id,source_revision=0,confirmed=True).status is ResultStatus.OK
        assert execute(session,ReadOperation.DETAIL,record_ref=ref,source_types=SOURCE_TYPES).errors[0].code is ErrorCode.ACCESS_DENIED
        assert path.read_bytes()==raw
    finally:
        session.close()


def wait_for(predicate):
    deadline=time.monotonic()+8
    while time.monotonic()<deadline:
        QApplication.processEvents()
        if predicate():
            return
        QTest.qWait(10)
    assert predicate(),"Qt result timeout"


def test_search_and_favorite_inspector_related_back_and_scope(tmp_path):
    app=QApplication.instance() or QApplication([])
    root=tmp_path/"a"
    path=fixture(root)
    raw=path.read_bytes()
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"favorites"))
    favorites,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(create_read_session)
    window=AppShell(nav,"test",bridge,favorites=favorites,settings_service=settings)
    panel=window.read_panel
    preview=panel.viewer_preview
    try:
        window.show()
        window.open_route("settings")
        panel.kind.setCurrentIndex(3)
        panel.path.setText(str(root))
        panel.preview.click()
        wait_for(lambda:panel.candidate is not None and not bridge.busy)
        panel.confirm=lambda _:True
        panel.register.click()
        try:
            wait_for(lambda:panel.rows and panel.rows[0].scan_state=="READY" and not bridge.busy)
        except AssertionError:
            import sys,faulthandler
            faulthandler.dump_traceback(file=sys.stderr,all_threads=True)
            print("DEBUG-WIN status=",panel.task_status.text(),"busy=",bridge.busy,"cmd=",panel.command,"rows=",[(r.scan_state,r.observation,r.path,r.committed_files) for r in panel.rows],"preview=",panel.preview_note.text(),file=sys.stderr)
            raise
        window.open_route("home")
        window.search.setText("hit")
        panel.enter_search()
        wait_for(lambda:panel.current_page is not None and not bridge.busy)
        panel.results.setCurrentRow(0)
        target=panel.record_target()
        assert target.record_ref.data_id=="hit"
        panel.open_record.click()
        wait_for(lambda:preview.result is not None and not bridge.busy)
        assert preview.tabs.count()==6 and preview.result.data.record.ref==target.record_ref
        assert preview.relation_list.count()==2
        assert "observed declarations, not applied effects" in preview.texts[0].toPlainText()
        assert "amount: DECLARED | 0" in preview.texts[0].toPlainText()
        assert "Buff reference: missing | MISSING" in preview.texts[0].toPlainText()
        for row in range(preview.relation_list.count()):
            preview.relation_list.setCurrentRow(row)
            if preview.selected_relation().other_ref is not None:
                assert preview.related_button.isEnabled()
                preview.related_button.click()
                break
        wait_for(lambda:preview.result is not None and preview.result.data.record.ref.data_id=="sharp" and not bridge.busy)
        assert preview.back.isEnabled()
        assert "JSON_PARSED_VALUES" in preview.texts[0].toPlainText()
        assert "amount: DECLARED | 0" in preview.texts[0].toPlainText()
        preview.back.click()
        wait_for(lambda:preview.result is not None and preview.result.data.record.ref==target.record_ref and not bridge.busy)
        assert window.search.text()=="hit" and window.state.active_route=="home"
        window.toggle_favorite(target)
        window.open_route("favorites")
        assert not preview.isVisible()
        prefs=window.preference_panel
        prefs.tabs.setCurrentIndex(2)
        prefs.favorite_list.setCurrentRow(0)
        prefs.open_button.click()
        wait_for(lambda:preview.result is not None and not bridge.busy)
        assert preview.result.data.record.ref==target.record_ref
        panel.selected_types=()
        panel.search_changed()
        assert not preview.isVisible()
        prefs.open_button.click()
        wait_for(lambda:not bridge.busy)
        assert preview.result is None and "viewer.scope_denied" in preview.heading.text()
        assert path.read_bytes()==raw
    finally:
        bridge.cancel()
        wait_for(lambda:not bridge.busy)
        window.close()
        assert bridge.shutdown()
