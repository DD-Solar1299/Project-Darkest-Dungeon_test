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
    from PySide6.QtWidgets import QApplication,QPushButton
    from dd_viewer.bootstrap import READ_ROUTES,create_preferences
    from dd_viewer.shared.models.preferences import FavoriteKind
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    root=tmp_path/"mod"
    folder=root/"heroes"/"alpha"
    folder.mkdir(parents=True)
    (folder/"alpha.info.darkest").write_text('id_index: .index 0\nresistances: .stun 0% .poison 60%\narmour: .name "alpha_armour_0" .hp 33 .prot 0 .def 5% .spd 0\nweapon: .name "alpha_weapon_0" .dmg 6 12 .crit 3% .atk 0% .spd 1\ncombat_skill: .id "hit" .level 0 .launch 21 .target ~12 .valid_modes human\ncombat_skill: .id "hit" .level 1 .launch 43 .target @4321 .valid_modes human\ncombat_skill: .id "heal" .level 0 .launch 34 .target @1234 .valid_modes beast\nmode: .id human .is_raid_default true\nmode: .id beast .stress_damage_per_turn 6',encoding="utf-8")
    from struct import pack
    import zlib
    def chunk(k,d):return pack(">I",len(d))+k+d+pack(">I",zlib.crc32(k+d)&0xffffffff)
    for letter in ("A","B"):
        skin=folder/("alpha_"+letter)
        skin.mkdir()
        (skin/"alpha_portrait_roster.png").write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\x00\x01\x02\x03"))+chunk(b"IEND",b""))
    (root/"upgrades"/"heroes").mkdir(parents=True)
    (root/"upgrades"/"heroes"/"alpha.upgrades.json").write_text('{"trees":[{"id":"alpha.hit","requirements":[{"code":"0","gold":1000,"prerequisite_resolve_level":0},{"code":"1","gold":250,"prerequisite_resolve_level":1}]}]}',encoding="utf-8")
    (root/"localization").mkdir()
    (root/"localization"/"alpha.string_table.xml").write_text('<root><language id="english"><entry id="alpha+str_combat_knockback">Combat candidate</entry><entry id="alpha+str_bark_encourage">Camp candidate</entry></language></root>',encoding="utf-8")
    (root/"shared"/"party_name").mkdir(parents=True)
    (root/"shared"/"party_name"/"party_name_library.json").write_text('{"party_names":[{"id":"sample_party","required_hero_class":["alpha","alpha","beta","gamma"]}]}',encoding="utf-8")
    (root/"campaign"/"town_events").mkdir(parents=True)
    (root/"campaign"/"town_events"/"alpha.town_events.events.json").write_text('{"events":[{"id":"recruit_alpha","requirements":{"minimum_week":3},"data":[{"type":"bonus_recruit","string_data":"alpha","number_data":2.0}]}]}',encoding="utf-8")
    (root/"trinkets").mkdir()
    (root/"trinkets"/"alpha.entries.trinkets.json").write_text('{"entries":[{"id":"token","hero_class_requirements":["alpha"],"buffs":[]}]}',encoding="utf-8")
    def factory():
        s=create_read_session()
        def run(c): return s.execute(c,lambda:False)
        p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
        ref=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
        assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
        return s
    app=QApplication.instance() or QApplication([])
    bridge=TaskBridge(factory)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.list","hero.viewer","hero.build","hero.codex","hero.skin","hero.settings","favorites"))
    favorites,settings=create_preferences(nav)
    shell=AppShell(nav,"test",bridge,favorites=favorites,settings_service=settings)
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
        def action(name):
            return panel.grid.itemAt(0).widget().findChild(QPushButton,name)
        assert action("hero_pin").isEnabled()
        action("hero_pin").click()
        drain()
        assert panel.page.items[0].pinned and len(favorites.snapshot().data.pins)==1
        action("hero_favorite").click()
        drain()
        assert action("hero_favorite").text()=="★" and panel.page.items[0].pinned
        assert len(favorites.list(FavoriteKind.RECORD).data)==1
        action("hero_pin").click()
        drain()
        assert not panel.page.items[0].pinned and action("hero_favorite").text()=="★"
        panel.mode.setCurrentIndex(panel.mode.findData("horizontal"))
        assert panel.grid.count()==1
        # Open exact card through real P02/worker; keep list page and controls.
        page=panel.page
        ref=page.items[0].record_ref
        action("hero_card_open").click()
        drain()
        card=panel._card_dialog
        assert card is not None and card.initial_result.data.record.ref==ref
        assert len(card.stats)==len(card.resistances)==8
        assert card.stats["Max HP"].text()=="33" and card.stats["DMG"].text()=="6–12"
        assert card.resistances["Stun"].text()=="0%" and card.resistances["Blight"].text()=="60%"
        assert card.stats["SPD"].text()==card.stats["ACC"].text()==card.stats["Virtue Chance"].text()
        assert card.destinations["hero.viewer"].isEnabled()
        for key,button in card.destinations.items():
            resolution=nav.resolve_record(ref,key)
            assert resolution.supported==(key in ("hero.viewer","hero.build","hero.codex","hero.skin")) and resolution.target_ref==ref and resolution.route_id==key
            assert button.isEnabled()==(key in ("hero.viewer","hero.build","hero.codex","hero.skin"))
        # A click on the name turns on both the larger name and the guild background.
        assert not card.name.isChecked() and not card.stage.background_shown
        width=card.name.sizeHint().width()
        card.name.click()
        assert card.stage.background_shown and card.name.sizeHint().width()>width
        card.name.click()
        assert not card.stage.background_shown and card.name.sizeHint().width()==width
        # Pin and favorite keep the card open and usable; the list behind it is read again.
        for button in (card.pin,card.favorite):
            for _ in range(2):
                before=button.text()
                button.click()
                drain()
                assert panel._card_dialog is card and card.isVisible() and not card.invalid
                assert button.isEnabled() and button.text()!=before
        assert not panel.page.items[0].pinned and card.favorite.text()=="★" and card.item in panel.page.items
        page=panel.page
        layout=card.path.parentWidget().layout()
        assert layout.indexOf(card.path)>layout.indexOf(card.path_toggle)>layout.indexOf(card.resistances["Trap"].parentWidget())
        card.path_toggle.setChecked(False)
        assert card.path.isHidden()
        card.inspect.click()
        assert card.stack.currentWidget() is card.inspector and card.inspector.result.data.record.ref==ref
        card.inspector.close_button.click()
        assert card.stack.currentWidget() is card.card_page and card.path.isHidden()
        card.destinations["hero.viewer"].click()
        drain()
        viewer=shell.hero_viewer_panel
        assert shell.state.active_route=="hero.viewer" and viewer.snapshot.detail.record.ref==ref
        assert not viewer.stale and "Max HP: 33" in viewer.panes["Basic"].toPlainText()
        assert not viewer.extended.isEnabled()
        assert viewer.skin.currentData()=="alpha_A" and not viewer.roster.pixmap().isNull()
        viewer.skill.setCurrentIndex(1)
        assert viewer.level.currentData().level==0 and viewer.level.currentData().launch.ranks==(1,2)
        viewer.level.setCurrentIndex(2)
        assert viewer.level.currentData().level==1 and viewer.level.currentData().target.faction=="ALLY"
        viewer.hover.setChecked(False)
        assert viewer.skill.toolTip()==""
        viewer.description.click()
        assert not viewer.skill_text.isHidden() and "@4321" in viewer.skill_text.toPlainText()
        viewer.pin_description.setChecked(True)
        viewer.skin.setCurrentIndex(viewer.skin.findData("alpha_B"))
        assert viewer.level.currentData().level==1 and viewer.skin.currentData()=="alpha_B"
        viewer.close_description()
        assert viewer.skill_text.isHidden() and not viewer.pin_description.isChecked()
        assert viewer.level.currentData().record_ref is not None
        viewer.tabs.setCurrentIndex(viewer.tabs.count()-1)
        file=next(f for f in viewer.snapshot.context_files if f.path.endswith(".info.darkest"))
        viewer.files.setCurrentIndex(viewer.files.findData(file))
        viewer.open_file.click()
        drain()
        assert "id_index" in viewer.file_preview.toPlainText()
        viewer.import_file.click()
        drain()
        dialog=viewer.copy_dialog
        cp=dialog.copy_panel
        assert cp.view.hero_scope=="SELECTED_FILE" and len(cp.view.sources)==1
        cp.buttons["preview"].click()
        drain()
        assert cp.pending()
        assert not shell.open_route("home").supported
        cp.buttons["cancel"].click()
        drain()
        assert not cp.pending()
        cp.buttons["back"].click()
        drain()
        assert viewer.copy_dialog is None
        # Read-only viewer navigation remains source/index-bound. Copy session
        # commands have no read revision, so an old list may be marked stale.
        shell.go_back()
        drain()
        assert shell.state.active_route=="hero.list"
        assert panel._card_dialog is None and panel.page is page and panel._selected==ref
        if panel.stale:
            panel.refresh.click()
            drain()
            page=panel.page
        action("hero_card_open").click()
        drain()
        fresh=panel._card_dialog
        assert fresh is not None and not fresh.name.isChecked() and fresh.path_toggle.isChecked()
        fresh.destinations["hero.build"].click()
        drain()
        build=shell.hero_build_panel
        assert shell.state.active_route=="hero.build" and build.snapshot.hero_ref==ref
        assert build.snapshot.mode=="BASE" and build.snapshot.selection.weapon.data_id=="alpha_weapon_0"
        assert "Max HP: 33" in build.panes["Base stats"].toPlainText()
        assert not build.preview.isEnabled() and build.share_save.isEnabled()
        assert build.tabs.isTabVisible(build.tabs.indexOf(build.mechanic_page))
        assert not build.mechanic_mode.isEnabled() and build.mechanic_mode.count()==3
        assert "Actual state: UNKNOWN_NOT_SIMULATED" in build.mechanic_text.toPlainText()
        build.mode.setCurrentIndex(build.mode.findData("USER_PREVIEW"))
        assert build.mechanic_mode.isEnabled()
        beast=next(i for i in range(build.mechanic_mode.count()) if build.mechanic_mode.itemData(i) is not None and build.mechanic_mode.itemData(i).data_id=="beast")
        build.mechanic_mode.setCurrentIndex(beast)
        assert not build.send_viewer.isEnabled()
        hit=next(i for i in range(build.skill.count()) if build.skill.itemData(i) is not None and build.skill.itemData(i).data_id=='hit')
        build.skill.setCurrentIndex(hit)
        assert build.preview.isEnabled()
        previous=build.snapshot
        build.preview.click()
        drain()
        assert build.snapshot.mode=="USER_PREVIEW" and build.snapshot.selection.skill is not None
        assert build.snapshot.selection.mechanic_mode.data_id=="beast"
        assert "DECLARED_MODE_MISMATCH" in build.mechanic_text.toPlainText()
        assert "DECLARED_MODE_MATCH" in build.mechanic_text.toPlainText()
        assert build.mechanic_mode.currentData()==build.snapshot.selection.mechanic_mode
        assert build.stat_table.rowCount()==16
        assert build.resolve_level.value()==-1
        assert "SKILL_TREE_OPTIONS_CODE_UNBOUND" in build.upgrade_info.toPlainText()
        assert "authored gold 1000" in build.upgrade_info.toPlainText()
        build.resolve_level.setValue(3)
        build.preview.click()
        drain()
        assert build.snapshot.selection.resolve_level==3 and build.snapshot.selection.skill is not None
        assert build.resolve_level.value()==3
        build.description_hover.setChecked(False)
        assert build.upgrade_links.toolTip()==""
        build.description_click.click()
        assert not build.upgrade_detail.isHidden()
        build.description_pin.setChecked(True)
        build.upgrade_links.setCurrentIndex(1)
        assert not build.upgrade_detail.isHidden()
        build.close_description()
        assert build.upgrade_detail.isHidden() and not build.description_pin.isChecked()
        build.upgrade_open.click()
        drain()
        assert "alpha.upgrades.json" in build.upgrade_detail.toPlainText()
        assert build.skill.currentData()==build.snapshot.selection.skill and build.add_skill.isEnabled()
        build.add_skill.click()
        assert build.extra_skills.count()==1 and build.skill.currentData() is None
        heal=next(i for i in range(build.skill.count()) if build.skill.itemData(i) is not None and build.skill.itemData(i).data_id=="heal")
        build.skill.setCurrentIndex(heal)
        build.direct.setChecked(True)
        build.override_inputs["DMG"].setText("20 10")
        old=build.snapshot
        build.preview.click()
        assert build.snapshot is old and not bridge.busy
        build.override_inputs["DMG"].setText("10 20")
        build.override_inputs["Stun"].setText("0")
        build.preview.click()
        drain()
        assert len(build.snapshot.selection.skill_refs)==2 and build.snapshot.selection.direct_mode
        assert next(x for x in build.snapshot.stats if x.name=="DMG").direct_values==("10","20")
        assert "normal UNKNOWN | direct 10 / 20" in build.panes["Final / validation"].toPlainText()
        build.clear_direct.click()
        drain()
        assert not build.snapshot.selection.direct_mode and len(build.snapshot.selection.skill_refs)==2
        assert build.snapshot.selection.resolve_level==3
        assert all(x.direct_values is None for x in build.snapshot.stats)
        build.mod_load.click()
        drain()
        assert build.mod_page is not None and len(build.mod_page.items)==1
        build.mod_choices.setCurrentIndex(1)
        assert build.mod_add.isEnabled()
        build.mod_add.click()
        build.preview.click()
        drain()
        obs=build.snapshot.modifier_observations[0]
        assert obs.ref.data_id=="token" and "CLASS_ID_MATCH" in obs.conditions
        assert obs.status=="SELECTED_NOT_APPLIED" and not build.snapshot.execution_allowed
        assert build.mod_selected.count()==1
        build.mod_links.setCurrentIndex(1)
        build.mod_open.click()
        drain()
        assert "alpha.entries.trinkets.json" in build.mod_detail.toPlainText()
        build.mod_selected.setCurrentRow(0)
        build.mod_remove.click()
        build.preview.click()
        drain()
        assert not build.snapshot.selection.modifiers and not build.snapshot.modifier_observations
        assert previous.mode=="BASE" and previous.selection.skill is None
        assert not build.snapshot.execution_allowed and "UNKNOWN" in build.panes["Final / validation"].toPlainText()
        library=build.library
        library.roles["딜러"].setCurrentIndex(1)
        library.roles["힐러"].setCurrentIndex(2)
        library.ranks[0].setChecked(True)
        library.tags.setPlainText("test-tag\nsecond")
        assert library.save_meta.isEnabled()
        library.save_meta.click()
        stored=library.library.metadata[0]
        assert stored.primary==("딜러",) and stored.secondary==("힐러",)
        assert stored.recommended_ranks==(1,) and stored.tags==("test-tag","second")
        assert "#test-tag" in library.hashtags.text()
        library.name.setText("First build")
        assert library.save_new.isEnabled()
        original=build.snapshot.selection
        library.save_new.click()
        assert len(library.library.records)==1
        library.records.setCurrentIndex(1)
        library.name.setText("Independent copy")
        library.copy_saved.click()
        assert len(library.library.records)==2
        assert library.library.records[0].build_id!=library.library.records[1].build_id
        assert library.library.records[0].draft.selection==library.library.records[1].draft.selection==original
        build.reset.click()
        drain()
        assert build.snapshot.selection.skill is None
        library.records.setCurrentIndex(2)
        library.load_saved.click()
        drain()
        assert build.snapshot.selection==original and library.checked.snapshot is not None
        assert not library.checked.issues and not build.snapshot.execution_allowed
        assert library.roles["딜러"].currentData()=="PRIMARY"
        assert library.tags.toPlainText()=="test-tag\nsecond"
        # Base vs current, and independent saved user vs saved user.
        build.compare_left.setCurrentIndex(0)
        build.compare_right.setCurrentIndex(1)
        assert build.compare.isEnabled()
        build.compare.click()
        drain()
        assert build.comparison.left.mode=="BASE" and build.comparison.right.selection==original
        assert build.compare_table.rowCount()>64
        assert any(row.status=="CHANGED" and row.category=="Skills" for row in build.comparison.rows)
        assert all(row.status=="UNKNOWN" for row in build.comparison.rows if row.category=="Normal calculated")
        build.compare_left.setCurrentIndex(2)
        build.compare_right.setCurrentIndex(3)
        build.compare.click()
        drain()
        assert build.comparison.left.selection==build.comparison.right.selection==original
        assert not any(row.status=="CHANGED" for row in build.comparison.rows)
        # Use the current immutable Build, not the comparison or stored record.
        before=build.snapshot
        saved=library.library
        assert build.send_viewer.isEnabled()
        build.send_viewer.click()
        drain()
        assert shell.state.active_route=="hero.viewer"
        viewer=shell.hero_viewer_panel
        assert viewer.snapshot.build_snapshot==before
        assert viewer.tabs.isTabVisible(viewer.tabs.indexOf(viewer.mechanic_pane))
        assert "Virtual mode: beast" in viewer.mechanic_pane.toPlainText()
        assert viewer.level.currentData().record_ref in original.skill_refs
        assert all(viewer.skill.itemData(i) is None or any(l.record_ref in original.skill_refs for l in viewer.skill.itemData(i).levels) for i in range(viewer.skill.count()))
        assert "Final calculation UNKNOWN" in viewer.build_pane.toPlainText()
        assert "Target:" in viewer.build_pane.toPlainText()
        assert not viewer.extended.isEnabled()
        shell.go_back()
        drain()
        assert shell.state.active_route=="hero.build" and build.snapshot==before and not build.stale
        assert library.library==saved
        build.reset.click()
        drain()
        assert build.snapshot.mode=="BASE" and build.snapshot.selection.skill is None
        assert build.snapshot.selection.resolve_level is None and build.resolve_level.value()==-1
        assert build.snapshot.selection.mechanic_mode is None and build.mechanic_mode.currentData() is None
        shell.go_back()
        drain()
        assert shell.state.active_route=="hero.list" and panel.page is page and not panel.stale
        action("hero_card_open").click()
        drain()
        fresh=panel._card_dialog
        fresh.destinations["hero.codex"].click()
        drain()
        codex=shell.hero_codex_panel
        assert shell.state.active_route=="hero.codex" and codex.snapshot.hero_ref==ref
        assert codex.snapshot.index_revision==page.index_revision
        assert codex.snapshot.mechanics.discovery_status=="OBSERVED"
        assert codex.overview.isReadOnly() and codex.text_detail.isReadOnly()
        assert "UNVERIFIED_MAPPING" in codex.coverage.toPlainText()
        assert codex.snapshot.registered_names==()
        special=codex.special_panel
        report=codex.snapshot.special_events
        assert report is not None and (report.hero_ref,report.index_revision)==(ref,page.index_revision)
        assert report.coverage=="UNSUPPORTED_SCHEMA" and special.report==report
        assert codex.tabs.isTabVisible(codex.tabs.indexOf(special))
        assert special.categories.count()==3 and special.details.isReadOnly()
        for i in range(3):
            special.categories.setCurrentIndex(i)
            assert special.events.count()==0 and not special.inspect.isEnabled()
            assert "UNSUPPORTED_SCHEMA" in special.details.toPlainText()
        codex.tabs.setCurrentWidget(special)
        codex.inspect_special_event(ref)
        assert codex.task_id is None and special.exact_detail.isHidden()
        # Existing app session store, not a trusted/native comic import.
        from dd_viewer.shared.models.comic_library import ComicDraft,ComicOrigin,ComicPage
        from dd_viewer.frontend.app import hero_comic_settings_panel as comic_ui
        assert "NOT_REGISTERED" in codex.comic_note.text()
        draft=ComicDraft(ref,ComicOrigin.PUBLISHER_OFFICIAL,(ComicPage(b"synthetic-1"),ComicPage(b"synthetic-2")),
            publisher_url="https://example.invalid/publisher")
        staged=settings.stage_comic(draft,expected_revision=0,confirmed=True).data
        codex.refresh_comic()
        assert "STAGED_UNVERIFIED" in codex.comic_note.text()
        assert "images unavailable" in codex.comic_note.text()
        assert codex.comic_manage.isEnabled()
        codex.comic_manage.click()
        drain()
        comics=shell.hero_comic_settings_panel
        assert shell.state.active_route=="hero.settings" and comics.hero_ref==ref
        assert not comics.add.isEnabled() and not comics.replace.isEnabled()
        comics.records.setCurrentIndex(1)
        assert comics.pages.count()==2 and comics.details.isReadOnly()
        assert "unverified" in comics.details.toPlainText()
        comics.pages.setCurrentRow(0)
        assert comics.down.isEnabled()
        monkeypatch.setattr(comic_ui,"confirm",lambda *args:True)
        comics.down.click()
        assert comics.pages.item(0).text().endswith(staged.candidates[0].page_digests[1])
        assert comics.delete.isEnabled()
        comics.delete.click()
        assert comics.lookup.status=="NOT_REGISTERED"
        shell.go_back()
        drain()
        assert shell.state.active_route=="hero.codex" and codex.snapshot.hero_ref==ref
        assert "NOT_REGISTERED" in codex.comic_note.text()
        assert codex.snapshot.parties[0].members==("alpha","alpha","beta","gamma")
        assert codex.snapshot.town_events[0].ref.data_id=="recruit_alpha"
        assert special.report==codex.snapshot.special_events and special.categories.count()==3
        assert "Authored member order" in codex.content_pane.toPlainText()
        assert "minimum_week" in codex.content_pane.toPlainText()
        choice=next(i for i in range(codex.content_choices.count()) if codex.content_choices.itemData(i) is not None and codex.content_choices.itemData(i).entity_type=="town_event")
        codex.content_choices.setCurrentIndex(choice)
        assert codex.content_open.isEnabled()
        codex.content_open.click()
        drain()
        assert "alpha.town_events.events.json" in codex.content_detail.toPlainText()
        assert "recruit_alpha" in codex.content_detail.toPlainText()
        assert codex.content_detail.isReadOnly()
        codex.tabs.setCurrentWidget(codex.related_page)
        assert codex.snapshot.related_content is not None
        assert codex.related_evidence.isReadOnly() and codex.related_detail.isReadOnly()
        codex.related_category.setCurrentIndex(codex.related_category.findData("trinket"))
        codex.related_class.setCurrentIndex(codex.related_class.findData("EXCLUSIVE_DECLARATION"))
        assert codex.related_list.count()==1
        codex.related_list.setCurrentRow(0)
        selected=codex.related_list.currentItem()
        snapshot=codex.snapshot
        assert "token" in codex.related_evidence.toPlainText() and codex.related_open.isEnabled()
        codex.related_open.click()
        drain()
        assert "alpha.entries.trinkets.json" in codex.related_detail.toPlainText()
        assert codex.snapshot is snapshot and codex.related_list.currentItem() is selected
        codex.related_close.click()
        assert codex.related_detail.isHidden() and codex.related_list.currentItem() is selected
        codex.related_class.setCurrentIndex(codex.related_class.findData("UNRESOLVED_REFERENCE"))
        assert codex.related_list.count()==0 and not codex.related_open.isEnabled()
        codex.category.setCurrentIndex(codex.category.findData("COMBAT_KEY_CANDIDATE"))
        assert codex.text_list.count()==1
        codex.text_list.setCurrentRow(0)
        assert "alpha+str_combat_knockback" in codex.text_detail.toPlainText()
        assert "Combat candidate" in codex.text_detail.toPlainText()
        assert "UNVERIFIED_RUNTIME" in codex.text_detail.toPlainText()
        codex.text_search.setText("Camp candidate")
        assert codex.text_list.count()==0
        codex.category.setCurrentIndex(codex.category.findData("CAMPING_KEY_CANDIDATE"))
        assert codex.text_list.count()==1
        codex.text_search.clear()
        codex.category.setCurrentIndex(0)
        shell.go_back()
        drain()
        assert shell.state.active_route=="hero.list" and panel.page is page and not panel.stale
        action("hero_card_open").click()
        drain()
        fresh=panel._card_dialog
        assert fresh.destinations["hero.skin"].isEnabled()
        fresh.destinations["hero.skin"].click()
        drain()
        skin=shell.hero_skin_panel
        assert shell.state.active_route=="hero.skin" and skin.report.hero_ref==ref
        assert skin.candidates.count()==2 and skin.details.isReadOnly()
        assert skin.report.default_skin_id=="alpha_A"
        skin.candidates.setCurrentRow(0)
        assert "SHA-256" in skin.details.toPlainText()
        assert not skin.merge.isEnabled()
        shell.go_back()
        drain()
        assert shell.state.active_route=="hero.list" and panel.page is page and not panel.stale
        action("hero_card_open").click()
        drain()
        fresh=panel._card_dialog
        fresh.copy.click()
        drain()
        cp=fresh.copy_panel
        assert cp.view.hero_ref==ref and cp.view.hero_scope=="RELATED" and not cp.view.scope_blocked
        assert len(cp.view.sources)==1 and any("UNKNOWN dependency closure" in note for note in cp.view.scope_notes)
        cp.buttons["preview"].click()
        drain()
        assert cp.pending() and cp.view.preview_target_id is not None and not cp.buttons["back"].isEnabled()
        cp.buttons["cancel"].click()
        drain()
        assert not cp.pending() and cp.view.outcome=="CANCELLED"
        cp.buttons["preview"].click()
        drain()
        assert cp.buttons["apply"].isEnabled()
        cp.buttons["apply"].click()
        drain()
        assert cp.view.outcome=="STAGED" and len(cp.view.drafts)==1 and not cp.view.registered
        assert shell.workspace_page.copy_panel.possibly_dirty
        assert shell.workspace_page.copy_panel.view.drafts==cp.view.drafts
        cp.buttons["back"].click()
        fresh.close_card.click()
        drain()
        shell.open_route("home")
        assert panel.isHidden()
        shell.go_back()
        assert not panel.isHidden() and panel.page is page and panel._selected==ref
        assert panel.mode.currentData()=="horizontal" and not panel.stale
        panel.search.setText("absent")
        assert panel.stale
        panel.refresh.click()
        drain()
        assert panel.page.total==0 and not panel.stale
    finally:
        drain()
        monkeypatch.setattr("dd_viewer.frontend.app.workspace_page.confirm",lambda *args:True)
        shell.close()
        assert bridge.shutdown()
