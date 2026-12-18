"""T05-01 source-file candidate list through real read session, no fabricated class IDs."""
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.contracts.result import ResultStatus

def test_hero_candidates_scope_paging_and_raw_evidence(tmp_path):
    s=create_read_session()
    try:
        def run(c): return s.execute(c,lambda:False)
        def register(name):
            root=tmp_path/name
            root.mkdir()
            heroes=root/"heroes"
            heroes.mkdir()
            for label in ("alpha","zeta"):
                folder=heroes/label
                folder.mkdir()
                (folder/(label+".info.darkest")).write_text("resistances: .stun 0% .poison 60%\nweapon: .name test_weapon_0 .dmg 1 2\n",encoding="utf-8")
            (root/'other.info.darkest').write_text('resistances: .stun 10%',encoding='utf-8')
            candidate=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
            ref=run(ReadCommand(R.REGISTER,token=candidate.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
            return ref
        first,second=register("one"),register("two")
        def page(cursor=None,text="",sort="candidate_name",types=(SourceType.LOCAL_MOD,)):
            return run(ReadCommand(R.VIEW_LIST,query=Query("hero_candidates","english",text=text,
                sort=(sort,),page_request=PageRequest(1,cursor)),source_types=types))
        result=page()
        assert result.status is ResultStatus.PARTIAL and result.data.total==4
        row=result.data.items[0]
        assert row.candidate.candidate_name=="alpha" and row.identity_status=="UNVERIFIED_CLASS_ID"
        assert next(x for x in row.resistance_fields if x.name=="stun").fields[0].values[0].raw=="0%"
        other=page(result.data.next_cursor).data.items[0]
        assert other.candidate.candidate_name=="alpha"
        assert row.candidate.info_ref.source_id!=other.candidate.info_ref.source_id
        assert page(result.data.next_cursor,sort="-candidate_name").status is ResultStatus.ERROR
        assert page(sort="-candidate_name").data.items[0].candidate.candidate_name=="zeta"
        assert page(text="ZETA").data.total==2
        assert page(types=(SourceType.BASE_GAME,)).data.total==0
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert page(result.data.next_cursor).status is ResultStatus.ERROR
    finally:
        s.close()

def test_hero_list_actual_qt_worker(tmp_path,monkeypatch):
    from time import monotonic,sleep
    monkeypatch.setenv("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtWidgets import QApplication
    from dd_viewer.bootstrap import READ_ROUTES
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    root=tmp_path/"mod"
    (root/"heroes").mkdir(parents=True)
    (root/"heroes"/"alpha.info.darkest").write_text("resistances: .stun 0%",encoding="utf-8")
    def factory():
        s=create_read_session()
        def run(c): return s.execute(c,lambda:False)
        p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
        ref=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
        assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
        return s
    app=QApplication.instance() or QApplication([])
    bridge=TaskBridge(factory)
    shell=AppShell(RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.list")),"test",bridge)
    panel=shell.hero_list_panel
    shell.show()
    def drain():
        deadline=monotonic()+10
        while monotonic()<deadline:
            app.processEvents()
            if not bridge.busy and panel.task_id is None and bridge.accepting:
                break
            sleep(.005)
        assert not bridge.busy and panel.task_id is None and bridge.accepting
    try:
        drain()
        assert shell.open_route("hero.list").supported
        panel.refresh.click()
        drain()
        assert panel.page is not None and panel.page.total==1 and not panel.stale
        assert panel.grid.count()==1
        panel.mode.setCurrentIndex(panel.mode.findData("horizontal"))
        assert panel.grid.count()==1
        shell.open_route("home")
        assert panel.isHidden()
        shell.go_back()
        assert not panel.isHidden() and panel.page.total==1
        panel.search.setText("absent")
        assert panel.stale
        panel.refresh.click()
        drain()
        assert panel.page.total==0 and not panel.stale
    finally:
        drain()
        shell.close()
        assert bridge.shutdown()
