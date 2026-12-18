"""Real Qt worker relation registration, exact read-only destination and return."""
from time import monotonic,sleep
from dd_viewer.bootstrap import create_read_session,create_preferences,READ_ROUTES
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationKind
from dd_viewer.shared.contracts.result import ResultStatus

def test_registered_relation_qt_worker(tmp_path,monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtWidgets import QApplication
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    from dd_viewer.frontend.app import registered_relation_editor as editor
    root=tmp_path/"mod"
    for i,hero in enumerate(("alpha","beta")):
        folder=root/"heroes"/hero
        folder.mkdir(parents=True)
        (folder/(hero+".info.darkest")).write_text(f"id_index: .index {i}\nresistances: .stun 0% .poison 60%\nweapon: .name {hero}_weapon_0 .dmg 1 2\n",encoding="utf-8")
    def factory():
        session=create_read_session()
        def run(c):return session.execute(c,lambda:False)
        p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
        ref=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
        assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
        return session
    app=QApplication.instance() or QApplication([])
    bridge=TaskBridge(factory)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.list","hero.viewer","hero.build","hero.codex","hero.settings","favorites"))
    favorites,settings=create_preferences(nav)
    shell=AppShell(nav,"test",bridge,favorites=favorites,settings_service=settings)
    shell.show()
    def drain():
        until=monotonic()+10
        while monotonic()<until:
            app.processEvents()
            if bridge.accepting and not bridge.busy:break
            sleep(.005)
        assert bridge.accepting and not bridge.busy
    try:
        drain()
        assert shell.open_route("hero.codex").supported
        codex=shell.hero_codex_panel
        codex.search.setText("alpha")
        codex.load.click()
        drain()
        assert codex.choices.count()==2
        codex.choices.setCurrentIndex(1)
        codex.select.click()
        drain()
        assert codex.snapshot is not None
        alpha=codex.snapshot.hero_ref
        tab=codex.tabs.indexOf(codex.registered_page)
        assert not codex.tabs.isTabVisible(tab)
        codex.registered_manage.click()
        drain()
        panel=shell.hero_comic_settings_panel
        rel=panel.relation_editor
        assert shell.state.active_route=="hero.settings" and panel.hero_ref==alpha
        assert panel.sections.currentWidget() is rel
        rel.target_source.setCurrentIndex(rel.target_source.findData(SourceType.LOCAL_MOD.value))
        rel.target_search.setText("beta")
        rel.target_load.click()
        drain()
        assert rel.targets.count()==2
        rel.targets.setCurrentIndex(1)
        rel.target_check.click()
        drain()
        beta=rel.target_ref
        assert beta is not None and beta.data_id=="beta" and not rel.save.isEnabled()
        rel.kind.setCurrentIndex(rel.kind.findData(RegisteredRelationKind.USER.value))
        rel.name.setText("Test relation")
        rel.description.setPlainText("User description")
        rel.evidence.setPlainText("Synthetic evidence")
        assert rel.save.isEnabled()
        rel.description.setPlainText("x"*2049)
        assert not rel.save.isEnabled() and rel.input_note.text()
        assert len(rel.description.toPlainText())==2049
        rel.description.setPlainText("User description")
        assert rel.save.isEnabled() and not rel.input_note.text()
        monkeypatch.setattr(editor,"confirm",lambda *args:True)
        rel.save.click()
        assert len(rel.lookup.items)==1, rel.status.text()
        rid=rel.lookup.items[0].record.relation_id
        assert settings.relation_lookup(beta).data.items[0].record.relation_id==rid
        # Edit requires rechecking exact endpoint.
        assert not rel.save.isEnabled()
        rel.target_load.click()
        drain()
        rel.targets.setCurrentIndex(1)
        rel.target_check.click()
        drain()
        rel.description.setPlainText("Updated description")
        rel.save.click()
        assert rel.lookup.items[0].record.revision==1
        shell.go_back()
        drain()
        assert shell.state.active_route=="hero.codex" and codex.snapshot.hero_ref==alpha
        assert codex.tabs.isTabVisible(tab) and codex.registered_list.count()==1
        assert codex.registered_mode.currentData()=="list"
        assert codex.registered_graph.relation_ids==(rid,)
        assert codex.registered_graph.target_refs==(beta,)
        codex.registered_mode.setCurrentIndex(codex.registered_mode.findData("graph"))
        assert codex.registered_views.currentWidget() is codex.registered_graph
        # Select a real graphics item, not a synthesized relation.
        edge=codex.registered_graph._labels[rid]
        edge.setSelected(True)
        assert codex.registered_list.currentRow()==0
        codex.registered_mode.setCurrentIndex(codex.registered_mode.findData("list"))
        assert codex.registered_list.currentRow()==0
        codex.tabs.setCurrentIndex(tab)
        codex.registered_list.setCurrentRow(0)
        assert "USER_REGISTERED_UNVERIFIED" in codex.registered_evidence.toPlainText()
        assert "Updated description" in codex.registered_evidence.toPlainText()
        from dd_viewer.shared.models.preferences import UI_LANGUAGE_OPTIONS
        from dd_viewer.frontend.app.registered_relation_editor import relation_text
        from PySide6.QtCore import Qt
        language=shell.language
        lookup=codex.registered_lookup
        entry=codex.registered_list.currentItem().data(Qt.ItemDataRole.UserRole)
        for lang,_ in UI_LANGUAGE_OPTIONS:
            index=shell.lang.findData(lang)
            assert index>=0
            shell.lang.setCurrentIndex(index)
            app.processEvents()
            assert shell.language==lang and codex.registered_lookup is lookup
            assert codex.registered_list.currentRow()==0
            assert codex.registered_graph.relation_ids==(rid,) and codex.registered_graph.target_refs==(beta,)
            expected=relation_text(entry,shell.ui)
            assert expected==codex.registered_evidence.toPlainText()
            assert expected==codex.registered_graph._labels[rid].toolTip()
            assert "Updated description" in expected and "USER_REGISTERED_UNVERIFIED" in expected
        shell.lang.setCurrentIndex(shell.lang.findData(language))
        app.processEvents()
        codex.registered_open.click()
        drain()
        assert "beta.info.darkest" in codex.registered_detail.toPlainText()
        detail=codex.registered_detail.toPlainText()
        snapshot=codex.snapshot
        for lang,_ in UI_LANGUAGE_OPTIONS:
            shell.lang.setCurrentIndex(shell.lang.findData(lang))
            app.processEvents()
            assert codex.registered_detail.toPlainText()==detail and not codex.registered_detail.isHidden()
            assert codex.snapshot is snapshot and codex.registered_ref==beta
            assert not bridge.busy
        assert codex.snapshot.hero_ref==alpha
        codex.registered_close.click()
        assert codex.registered_detail.isHidden() and codex.registered_list.currentRow()==0
        codex.registered_manage.click()
        drain()
        rel.records.setCurrentIndex(1)
        rel.delete.click()
        assert rel.lookup.status=="NOT_REGISTERED"
        shell.go_back()
        drain()
        assert codex.snapshot.hero_ref==alpha and not codex.tabs.isTabVisible(tab)
        assert settings.relation_lookup(beta).data.status=="NOT_REGISTERED"
        assert not codex.registered_graph.relation_ids
    finally:
        drain()
        shell.close()
        assert bridge.shutdown()

def test_registered_graph_parallel_and_exact_targets(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtWidgets import QApplication
    from uuid import uuid4
    from dataclasses import replace
    from dd_viewer.shared.models.identity import RecordRef
    from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationDraft
    from dd_viewer.frontend.app.registered_relation_graph import RegisteredRelationGraph
    from dd_viewer.backend.services.common.registered_hero_relations import RegisteredHeroRelationService
    from dd_viewer.backend.settings.registered_hero_relations import SessionRegisteredRelationStorage
    app=QApplication.instance() or QApplication([])
    a=RecordRef("hero_class",uuid4(),"alpha",SourceType.BASE_GAME,uuid4(),record_revision=0)
    b=RecordRef("hero_class",uuid4(),"beta",SourceType.LOCAL_MOD,uuid4(),record_revision=0)
    other=RecordRef("hero_class",uuid4(),"beta",SourceType.LOCAL_MOD,uuid4(),record_revision=0)
    service=RegisteredHeroRelationService(SessionRegisteredRelationStorage())
    for rev,(target,name) in enumerate(((b,"First"),(b,"Second"),(other,"Third"))):
        draft=RegisteredRelationDraft(a,target,RegisteredRelationKind.USER,name,"Description","Evidence")
        assert service.save_relation(a,draft,expected_revision=rev,confirmed=True).status is ResultStatus.PARTIAL
    lookup=service.relation_lookup(a).data
    graph=RegisteredRelationGraph()
    graph.present(lookup)
    assert set(graph.relation_ids)=={item.record.relation_id for item in lookup.items}
    assert len(graph.relation_ids)==3 and graph.target_refs==(b,other)
    seen=[]
    graph.relation_selected.connect(seen.append)
    last=lookup.items[-1].record.relation_id
    graph._labels[last].setSelected(True)
    assert seen==[last]
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    QTest.keyClick(graph,Qt.Key.Key_Home)
    assert seen[-1]==graph.relation_ids[0]
    QTest.keyClick(graph,Qt.Key.Key_End)
    assert seen[-1]==graph.relation_ids[-1]
    stale=service.relation_lookup(replace(a,record_revision=1)).data
    graph.present(stale)
    assert len(graph.relation_ids)==3
    assert "HERO_REVISION_MISMATCH" in graph._labels[last].toolTip()
    graph.present(None)
    assert graph.relation_ids==() and graph.target_refs==()
    graph.close()
