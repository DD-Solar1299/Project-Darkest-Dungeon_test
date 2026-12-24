import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from dd_viewer.bootstrap import create_preferences
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.shared.models.preferences import UI_LANGUAGE_OPTIONS

def test_alpha_qt_all_language_switches():
    app=QApplication.instance() or QApplication([])
    nav=RouteRegistry(enabled_routes=("settings","favorites","hero.list"))
    fav,settings=create_preferences(nav,ui_language="koreana")
    window=AppShell(nav,"test",favorites=fav,settings_service=settings)
    try:
        window.show()
        assert window.lang.count()==14
        assert window.preference_panel.controls["ui_language"].count()==14
        for value,_ in UI_LANGUAGE_OPTIONS:
            window.lang.setCurrentIndex(window.lang.findData(value))
            app.processEvents()
            assert window.language==value
            assert window.version_label.text()==ui_text(value,"alpha.topbar.stage")
            assert window.version=="test"
            assert window.applied_settings.game_language=="koreana"
            assert window.preference_panel.controls["ui_language"].currentData()==value
            pref=window.preference_panel
            assert pref.sections.itemText(0)=="CFG-01 "+ui_text(value,"alpha.ui.general")
            assert pref.sections.itemText(1)=="CFG-02 "+ui_text(value,"alpha.ui.paths")
            assert pref.field_labels["game_language"].text()==ui_text(value,"alpha.ui.game_query_language")
            assert pref.controls["theme"].itemText(0)==ui_text(value,"label.dark")
            assert pref.controls["search_mode"].itemText(1)==ui_text(value,"label.enter_only")
            assert pref.reset_button.text()==ui_text(value,"label.reset_section")
            assert pref.pending.text()==ui_text(value,"label.paths_use_separate_confirmation_below_settings_reset_never_removes_ori")
            assert window.page_title.text()==ui_text(value,"menu.home")
            for group in window.groups:
                assert group.button.accessibleName()==ui_text(value,"menu."+group.group.group_id)
                for route,button in group.items:
                    assert button.text()==ui_text(value,"menu."+route.route_id)
            menu=window.build_group_menu(window.groups[2].group)
            assert menu.actions()[0].text()==ui_text(value,"menu.hero.list")
            menu.deleteLater()
        window.open_route("settings")
        control=window.preference_panel.controls["ui_language"]
        control.setCurrentIndex(control.findData("ja"))
        assert window.preference_panel.apply_draft()
        assert window.lang.currentData()=="ja"
        assert window.applied_settings.game_language=="koreana"
    finally:
        window.close()


def test_alpha_specialist_delta_controls_and_stable_choices_all_languages():
    from dd_viewer.bootstrap import create_read_session,create_diagnostics,READ_ROUTES
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    app=QApplication.instance() or QApplication([])
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"favorites","hero.list","hero.viewer","hero.build","hero.codex","hero.skin","hero.settings"))
    fav,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        skin=window.hero_skin_panel
        read=window.read_panel
        build=window.hero_build_panel
        codex=window.hero_codex_panel
        assert skin is not None and build is not None and codex is not None
        skin.direction.setCurrentIndex(skin.direction.findData(True))
        selected=skin.direction.currentData()
        for value,_ in UI_LANGUAGE_OPTIONS:
            window.lang.setCurrentIndex(window.lang.findData(value))
            app.processEvents()
            assert window.language==value
            assert window.version_label.text()==ui_text(value,"alpha.topbar.stage")
            assert window.version=="test"
            for widget,key in ((skin.heading,"alpha.skin.inventory_notice"),(skin.select,"alpha.skin.select_and_scan"),
                               (skin.scan,"alpha.skin.reload_candidates"),(skin.merge,"alpha.skin.merge_gated"),
                               (skin.preview_load,"alpha.skin.inspect_assets"),(skin.reset_filters,"alpha.skin.reset_filters"),
                               (skin.select_visible,"alpha.skin.select_results"),(skin.deselect_visible,"alpha.skin.deselect_results"),
                               (skin.clear_selection,"alpha.skin.clear_selection"),(read.loc_load,"alpha.loc.diagnostics_files"),
                               (read.loc_run,"alpha.loc.read_only_check")):
                assert widget.text()==ui_text(value,key)
            assert skin.candidate_search.placeholderText()==ui_text(value,"alpha.skin.search_ids")
            assert read.loc_source.placeholderText()==ui_text(value,"alpha.loc.source_language_id")
            assert read.loc_target.placeholderText()==ui_text(value,"alpha.loc.target_language_id")
            assert read.loc_files.accessibleName()==ui_text(value,"alpha.loc.file")
            assert read.loc_result.accessibleName()==ui_text(value,"alpha.loc.diagnostic_result")
            assert skin.direction.currentData()==selected
            assert skin.direction.currentText()==ui_text(value,"alpha.skin.descending")
            assert skin.preview_tabs.tabText(0)==ui_text(value,"alpha.skin.tab_details")
            assert skin.preview_tabs.tabText(8)==ui_text(value,"alpha.skin.tab_pack_preparation")
            assert skin.filter_source.itemText(0)==ui_text(value,"alpha.skin.all_scanned_sources")
            assert build.mode.itemText(build.mode.findData("BASE"))==ui_text(value,"field.base")
            assert build.mode.itemText(build.mode.findData("SAVE"))==ui_text(value,"field.save_blocked_a06")
            assert not build.mode.isTabEnabled(build.mode.findData("SAVE"))
            assert build.mod_search.placeholderText()==ui_text(value,"hint.data_id_search_all_registered_source_types")
            assert codex.tabs.tabText(0)==ui_text(value,"tab.hero_background")
            assert not skin.merge.isEnabled()
            assert not skin.build_pack.isEnabled()
            assert skin.build_pack.text()==ui_text(value,"alpha.skin.build_pack_gated")
            assert skin.force_ack.text()==ui_text(value,"alpha.skin.slot_only_ack")
            assert skin.counts.text()==ui_text(value,"alpha.skin.selection_counts").format(total=0,results=0,selected=0,visible=0)
            assert window.applied_settings.game_language=="koreana"
    finally:
        window.close()
        assert bridge.shutdown()


def test_alpha_dynamic_context_and_child_widgets_all_languages():
    from uuid import uuid4
    from dd_viewer.bootstrap import create_read_session,create_diagnostics,READ_ROUTES
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    from dd_viewer.shared.contracts.read_session import CandidateView
    from dd_viewer.shared.models.identity import SourceType,SourceStatus
    app=QApplication.instance() or QApplication([])
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"favorites","hero.list","hero.viewer","hero.build","hero.codex","hero.skin","hero.settings"))
    fav,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        window.resize(1440,900)
        window.show()
        skin=window.hero_skin_panel
        build=window.hero_build_panel
        read=window.read_panel
        comic=window.hero_comic_settings_panel
        assert window.open_route("hero.skin").supported
        skin.direction.setCurrentIndex(skin.direction.findData(True))
        candidate=CandidateView(uuid4(),SourceType.BASE_GAME,"fixture",SourceStatus.CANDIDATE,
            ("structure:heroes,effects,shared","binary_candidate:_windows/Darkest.exe","Title missing or ambiguous","project.xml"))
        read.candidate=candidate
        read.render_candidate()
        skin.set_message(skin.status,"alpha.skin.hero_candidates",count=7)
        build.message=("label.modifier_page_value_value",{"mod_page_items_count":4,"mod_page_total":12})
        build.update_buttons()  # Render the fixture before the first (possibly unchanged) language selection.
        comic.set_status("action.index_revision_changed_reload_exact_hero")
        for value,_ in UI_LANGUAGE_OPTIONS:
            window.lang.setCurrentIndex(window.lang.findData(value))
            app.processEvents()
            assert window.applied_settings.game_language=="koreana"
            assert skin.direction.currentData() is True
            assert skin.status.text()==ui_text(value,"alpha.skin.hero_candidates").format(count=7)
            assert ui_text(value,"label.modifier_page_value_value").format(mod_page_items_count=4,mod_page_total=12) in build.note.text()
            assert comic.status.text()==ui_text(value,"action.index_revision_changed_reload_exact_hero")
            assert read.candidate is candidate
            assert ui_text(value,"alpha.source.candidate") in read.preview_note.text()
            assert ui_text(value,"alpha.source.structure").format(value="heroes,effects,shared") in read.preview_note.text()
            assert "_windows/Darkest.exe" in read.preview_note.text() and "project.xml" in read.preview_note.text()
            assert skin.palette.table.horizontalHeaderItem(5).text()==ui_text(value,"alpha.palette.protection")
            assert skin.palette.assign.text()==ui_text(value,"alpha.palette.assign")
            assert skin.fx.runtime.text()==ui_text(value,"alpha.fx.runtime_gated")
            assert not skin.palette.assign.isEnabled() and not skin.fx.runtime.isEnabled() and not skin.merge.isEnabled()
            assert build.library.save_meta.text()==ui_text(value,"action.save_user_roles_tags_session")
            assert comic.relation_editor.save.text()==ui_text(value,"action.save_relation")
            assert window.hero_codex_panel.special_panel.inspect.text()==ui_text(value,"action.inspect_exact_related_record")
            # Real Qt paint via the offscreen platform; does not prove a native
            # Windows monitor, font fallback, wrapping or user visual acceptance.
            assert skin.isVisible()
            image=window.grab()
            assert not image.isNull() and image.width()>0 and image.height()>0
    finally:
        window.close()
        assert bridge.shutdown()


def test_alpha_shared_mechanic_report_all_languages():
    from types import SimpleNamespace as N
    from dd_viewer.frontend.app.hero_mechanic_text import mechanic_lines
    from dd_viewer.frontend.ui_language import LANGUAGE_IDS

    field=N(name="amount",values=(N(raw="12.50"),),line=42)
    record=N(data_id="mode_fixture",record_id="record-mode-1")
    report=N(discovery_status="PARTIAL",selected_mode=record,actual_state_status="UNKNOWN",
        state_application_status="BLOCKED",resource_stage_status="UNKNOWN",
        evidence=(N(kind="MODE",status="OBSERVED",file_ref=N(path="heroes/test.info.darkest"),
            node=N(line=41,fields=(field,)),ref=record),),
        mode_options=(N(ref=record,authored_raid_default=False),),
        skill_conditions=(N(skill_id="skill_fixture",level=2,status="OBSERVED",
            file_ref=N(path="heroes/test.info.darkest"),line=42,ref=record,fields=(field,)),))
    for language in LANGUAGE_IDS:
        ui=lambda key:ui_text(language,key)
        lines=mechanic_lines(report,ui)
        assert lines[0]==ui("label.discovery_value").format(report_discovery_status="PARTIAL")
        assert lines[1]==ui("label.virtual_mode_value").format(selected_mode_data_id="mode_fixture")
        assert lines[3]==ui("label.application_value").format(report_state_application_status="BLOCKED")
        assert lines[5]==ui("label.no_verified_game_transitions_final_stat_calculation_or_combat_availabi")
        assert "heroes/test.info.darkest:41" in lines[6] and "record-mode-1" in lines[6]
        assert lines[7]==ui("label.value_value_line_value").format(field_name="amount",value_1="12.50",field_line=42)
        assert "skill_fixture" in lines[9] and "heroes/test.info.darkest:42" in lines[9]
        assert lines[10]==lines[7]
    assert mechanic_lines(None)==["ANALYSIS_UNAVAILABLE"]


def test_alpha_saved_build_report_relabels_without_rechecking_or_losing_evidence():
    from types import SimpleNamespace as N
    from dd_viewer.bootstrap import create_read_session,create_diagnostics,READ_ROUTES
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    app=QApplication.instance() or QApplication([])
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"favorites","hero.list","hero.viewer","hero.build","hero.codex","hero.skin","hero.settings"))
    fav,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        library=window.hero_build_panel.library
        ref=N(entity_type="hero",data_id="hero_fixture",source_id="source-1",record_id="record-1",record_revision=3)
        issue=N(ref=ref,reason="EXACT_REF_MISSING")
        selection=N(generation=7,resolve_level=2,direct_mode=False)
        record=N(build_id="build-fixture",revision=4,storage_status="SESSION_ONLY",
            draft=N(dependency_status="UNRESOLVED",selection=selection,observed_index_revision=5,
                references=(ref,),issues=(issue,)))
        check=N(index_revision=6,issues=(issue,))
        library.library=N(records=(record,))
        library.records.blockSignals(True)
        library.records.addItem("fixture",record.build_id)
        library.records.setCurrentIndex(library.records.findData(record.build_id))
        library.records.blockSignals(False)
        library.check_target=record
        library.checked=check
        for value,_ in UI_LANGUAGE_OPTIONS:
            window.lang.setCurrentIndex(window.lang.findData(value))
            app.processEvents()
            # Initial selection can already match the requested language.
            library.translate()
            report=library.details.toPlainText()
            assert ui_text(value,"field.build_value_revision_value_input_generation_value").format(record_build_id="build-fixture",record_revision=4,selection_generation=7).strip() in report
            assert ui_text(value,"label.unresolved_all_saved_refs_retained") in report
            assert "hero_fixture" in report and "record-1" in report and "EXACT_REF_MISSING" in report
            assert library.checked is check and library.check_target is record
            assert library.records.currentData()==record.build_id
            assert window.applied_settings.game_language=="koreana"
    finally:
        window.close()
        assert bridge.shutdown()


def test_alpha_declaration_report_all_languages():
    from types import SimpleNamespace as N
    from dd_viewer.frontend.app.viewer_preview import declaration_text
    from dd_viewer.frontend.ui_language import LANGUAGE_IDS
    ref=N(entity_type="effect",data_id="effect_fixture",source=N(value="base_game"),
        source_id="source-1",record_id="record-1",record_revision=3)
    evidence=N(file_ref=N(path="effects/test.effects.darkest"),span="42",fingerprint=N(digest="abc123"))
    record=N(ref=ref,coverage="PARTIAL",evidence=(evidence,),value_form="RAW_OBSERVED",
        fields=(N(name="amount",status="OBSERVED",values=("12.50",)),))
    edge=N(target_data_id="buff_fixture",resolution=N(value="RESOLVED"),evidence=evidence)
    relation=N(edge=edge,other_ref=ref)
    detail=N(description=N(record=record,buff_coverage="PARTIAL",buffs=(N(relation=relation,declaration=None),)))
    for language in LANGUAGE_IDS:
        ui=lambda key:ui_text(language,key)
        text=declaration_text(detail,ui)
        assert text.startswith(ui("alpha.declaration.observed_only")+"\n"+ui("alpha.declaration.unverified"))
        assert ui("alpha.declaration.target_unavailable") in text
        assert ui("alpha.declaration.json_spelling") in text
        assert all(raw in text for raw in ("effect_fixture","record-1","effects/test.effects.darkest","abc123","12.50","RAW_OBSERVED","buff_fixture","RESOLVED"))
    assert declaration_text(N(description=None))==""


def test_alpha_state_label_retranslation_preserves_observed_state():
    from dd_viewer.frontend.components.state import ViewStateLabel,Presentation,DataState,PermissionDisplay
    from dd_viewer.shared.contracts.result import ResultStatus
    from dd_viewer.frontend.ui_language import LANGUAGE_IDS
    app=QApplication.instance() or QApplication([])
    current=["en"]
    ui=lambda key:ui_text(current[0],key)
    label=ViewStateLabel(ui=ui)
    state=Presentation(DataState.PARTIAL,permission=PermissionDisplay.READ_ONLY,result_status=ResultStatus.PARTIAL,index_revision=7)
    label.present(state,lambda ko,en:en,detail="exact_record_id")
    for language in LANGUAGE_IDS:
        current[0]=language
        label.translate_current()
        assert label.presentation is state
        assert ui("display.state.partial") in label.text()
        assert ui("label.permission")+": READ ONLY" in label.text()
        assert ui("field.index_revision_value").format(presentation_index_revision=7) in label.text()
        assert "exact_record_id" in label.text()
    label.close()


def test_alpha_retained_specialist_detail_renderers():
    from types import SimpleNamespace as N
    from dd_viewer.bootstrap import create_read_session,create_diagnostics,READ_ROUTES
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    from dd_viewer.frontend.app.viewer_preview import declaration_preview_text
    from PySide6.QtWidgets import QDialog,QPlainTextEdit
    app=QApplication.instance() or QApplication([])
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"favorites","hero.list","hero.viewer","hero.build","hero.codex","hero.skin","hero.settings"))
    fav,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        build=window.hero_build_panel
        viewer=window.hero_viewer_panel
        codex=window.hero_codex_panel
        ref=N(entity_type="effect",data_id="effect_fixture",source=N(value="local_mod"),source_id="source-1",record_id="record-1",record_revision=2)
        raw=N(file_ref=N(path="effects/test.effects.darkest"),text='effect: .name "effect_fixture" .chance 100%',byte_count=45,parse_status="OK",truncated=False)
        record=N(ref=ref,coverage="PARTIAL",evidence=(),value_form="RAW_OBSERVED",fields=(N(name="chance",status="OBSERVED",values=("100%",)),))
        detail=N(record=record,description=N(record=record,buff_coverage="NOT_DECLARED",buffs=()),raw_files=(raw,))
        viewer.file_preview_data=raw
        dialog=QDialog(viewer)
        dialog.detail_text=QPlainTextEdit(dialog)
        viewer.effect_dialog=dialog
        viewer.effect_detail_data=detail
        codex.set_detail_message(codex.related_detail,"label.loading_exact_record")
        codex.set_detail_message(codex.registered_detail,"status.exact_destination_unavailable")
        node=N(name="effect",line=3,fields=(N(name="chance",line=3,values=(N(raw="100%"),)),))
        for lang,_ in UI_LANGUAGE_OPTIONS:
            window.lang.setCurrentIndex(window.lang.findData(lang))
            app.processEvents()
            # Direct presentation fixture: not an accepted game/engine projection.
            build.render_exact_detail("modifier_detail",detail)
            viewer.render_file_preview()
            viewer.render_effect_dialog()
            expected=declaration_preview_text(detail,window.ui)
            assert build.mod_detail.toPlainText()==expected and dialog.detail_text.toPlainText()==expected
            assert raw.text in expected and "RAW_OBSERVED" in expected
            assert window.ui("alpha.declaration.original_preview") in expected
            assert viewer.file_preview_data is raw and viewer.effect_detail_data is detail
            assert raw.text in viewer.file_preview.toPlainText()
            assert dialog.windowTitle()==window.ui("alpha.viewer.effect_buff_read_only")
            assert codex.related_detail.toPlainText()==window.ui("label.loading_exact_record")
            assert codex.registered_detail.toPlainText()==window.ui("status.exact_destination_unavailable")
            assert window.ui("label.value_value_line_value.e92e209d").format(f_name="chance",value_1="100%",f_line=3) in viewer.fields(node,window.ui)
            assert window.applied_settings.game_language=="koreana"
        viewer.file_changed()
        assert viewer.file_preview_data is None and not viewer.file_preview.toPlainText()
        viewer.clear_effect_dialog(dialog)
        dialog.close()
        codex.close_related()
        codex.close_registered()
        assert not codex.detail_messages
    finally:
        window.close()
        assert bridge.shutdown()


def test_alpha_direct_stat_inline_validation_uses_existing_contract():
    from dd_viewer.bootstrap import create_read_session, create_diagnostics, READ_ROUTES
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    app=QApplication.instance() or QApplication([])
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.build"))
    fav,settings=create_preferences(nav,ui_language="koreana")
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        panel=window.hero_build_panel
        fields=panel.override_inputs
        fields["Protection"].setText("-2.50")
        fields["Max HP"].setText("1.0")
        fields["DMG"].setText("2 5")
        assert panel.validate_direct_inputs(True)==()
        fields["Protection"].setText("NaN")
        fields["Max HP"].setText("1.5")
        fields["DMG"].setText("5 2")
        for language,_ in UI_LANGUAGE_OPTIONS:
            window.lang.setCurrentIndex(window.lang.findData(language))
            app.processEvents()
            assert set(panel.validate_direct_inputs(True))=={"Protection","Max HP","DMG"}
            assert ui_text(language,"error.code.invalid_input") in fields["Protection"].accessibleDescription()
            assert fields["Protection"].text()=="NaN"
        assert panel.validate_direct_inputs(False)==()
        assert fields["Protection"].accessibleDescription()==fields["Protection"].placeholderText()
        fields["Protection"].clear()
        fields["Max HP"].clear()
        fields["DMG"].clear()
        assert panel.validate_direct_inputs(True)==()
    finally:
        window.close()
        assert bridge.shutdown()


def test_alpha_action_roles_confirmed_toggle_and_partial_empty_state():
    from dd_viewer.shared.contracts.query import Page
    from PySide6.QtWidgets import QPushButton
    from dd_viewer.bootstrap import create_read_session, create_diagnostics, READ_ROUTES
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    from dd_viewer.frontend.components.primitives import present_toggle
    from dd_viewer.frontend.components.theme import stylesheet
    from dd_viewer.shared.contracts.result import ResultStatus
    app=QApplication.instance() or QApplication([])
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.list"))
    fav,settings=create_preferences(nav,ui_language="english")
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        prefs=window.preference_panel
        assert prefs.apply_button.property("actionRole")=="primary"
        assert prefs.cancel_button.property("actionRole")=="secondary"
        assert window.read_panel.register.property("actionRole")=="primary"
        assert window.read_panel.preview.property("actionRole")=="secondary"
        assert not prefs.apply_button.isEnabled()
        for theme in ("dark","light","system"):
            css=stylesheet(theme)
            assert 'QPushButton[actionRole="primary"]:enabled' in css
            assert 'QPushButton[intentSelected="true"]:enabled' in css
        toggle=QPushButton("☆")
        present_toggle(toggle,False,"Add record favorite")
        toggle.click()
        assert not toggle.property("intentSelected")
        present_toggle(toggle,True,"Remove record favorite")
        toggle.click()
        assert toggle.property("intentSelected")
        assert toggle.accessibleName()=="Remove record favorite"
        panel=window.hero_list_panel
        panel.page=Page(items=(),total=0,index_revision=1,next_cursor=None)
        panel.stale=False
        for language,_ in UI_LANGUAGE_OPTIONS:
            window.lang.setCurrentIndex(window.lang.findData(language))
            app.processEvents()
            panel.stale=False  # isolated presentation; locale changes may invalidate a real page
            panel._page_status=ResultStatus.PARTIAL
            panel.render()
            empty=ui_text(language,"label.no_matching_file_candidates")
            assert ui_text(language,"display.state.partial") in panel.note.text()
            assert empty not in panel.note.text()
            panel._page_status=ResultStatus.OK
            panel.render()
            assert empty in panel.note.text()
        panel.stale=True
        panel.render()
        assert empty not in panel.note.text()
        panel.page=None
    finally:
        window.close()
        assert bridge.shutdown()


def test_alpha_segment_status_and_responsive_boundaries():
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from dd_viewer.bootstrap import create_read_session, create_diagnostics, READ_ROUTES
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    from dd_viewer.frontend.components.primitives import SegmentChoice
    from dd_viewer.frontend.components.state import DataState,present_status_badge
    from dd_viewer.frontend.ui_language import relabel_choice
    from dd_viewer.shared.contracts.query import Page
    from dd_viewer.shared.contracts.result import ResultStatus
    app=QApplication.instance() or QApplication([])
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.list","hero.build","hero.viewer","hero.codex","hero.skin","hero.settings"))
    fav,settings=create_preferences(nav,ui_language="english")
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    segment=SegmentChoice()
    try:
        for title,value in (("Base","BASE"),("User","USER_PREVIEW"),("Save","SAVE")):
            segment.addItem(title,value)
        segment.setTabEnabled(2,False)
        segment.resize(400,40)
        segment.show()
        app.processEvents()
        QTest.mouseClick(segment,Qt.MouseButton.LeftButton,pos=segment.tabRect(1).center())
        assert segment.currentData()=="USER_PREVIEW"
        QTest.mouseClick(segment,Qt.MouseButton.LeftButton,pos=segment.tabRect(2).center())
        assert segment.currentData()=="USER_PREVIEW"
        relabel_choice(segment,"USER_PREVIEW","Longer translated label")
        assert segment.currentData()=="USER_PREVIEW"
        assert not segment.isTabEnabled(2)
        window.show()
        window.open_route("hero.list")
        panel=window.hero_list_panel
        for width,height in ((1920,1080),(1280,800),(1001,800),(1000,800),(999,800),(800,600)):
            window.resize(width,height)
            app.processEvents()
            assert window.sidebar.width()==(56 if width<1000 else 240)
            assert panel.search.mapTo(panel, panel.search.rect().topLeft()).y()<panel.source.mapTo(panel, panel.source.rect().topLeft()).y()
            assert panel.previous.mapTo(panel, panel.previous.rect().topLeft()).y()>panel.scroll.geometry().top()
            assert window.grab().isNull() is False
        panel.page=Page(items=(),index_revision=1,total=0)
        panel.stale=False
        panel._page_status=ResultStatus.PARTIAL
        panel.render()
        assert panel.note.property("statusBadge") is True
        assert panel.note.property("dataState")=="PARTIAL"
        panel._page_status=ResultStatus.OK
        panel.render()
        assert panel.note.property("dataState")=="EMPTY"
        panel.stale=True
        panel.render()
        assert panel.note.property("dataState")=="STALE"
        for specialist in (window.hero_build_panel,window.hero_viewer_panel,window.hero_codex_panel):
            assert specialist.note.property("statusBadge") is True
            assert specialist.note.accessibleName()==specialist.note.text()
        for specialist in (window.hero_skin_panel,window.hero_comic_settings_panel):
            assert specialist is not None
            assert specialist.status.property("statusBadge") is True
            assert specialist.status.accessibleName()==specialist.status.text()
            assert specialist.status.property("dataState")!="READY"
        assert isinstance(window.hero_build_panel.mode,SegmentChoice)
        assert not window.hero_build_panel.mode.isTabEnabled(2)
        panel.page=None
    finally:
        segment.close()
        window.close()
        assert bridge.shutdown()


def test_alpha_exact_progress_and_specialist_picker_rows():
    from uuid import uuid4
    from types import SimpleNamespace
    from dd_viewer.bootstrap import create_read_session, create_diagnostics, READ_ROUTES
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    from dd_viewer.frontend.components.state import TaskProgress
    from dd_viewer.shared.contracts.task import TaskState
    from PySide6.QtWidgets import QHeaderView
    app=QApplication.instance() or QApplication([])
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.list","hero.viewer","hero.build","hero.codex","hero.skin","hero.settings"))
    fav,settings=create_preferences(nav,ui_language="english")
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        progress=TaskProgress()
        operation=uuid4()
        task=SimpleNamespace(operation_id=operation,state=TaskState.RUNNING)
        progress.present_owned(task,operation)
        assert (progress.minimum(),progress.maximum())==(0,0)
        assert not progress.isHidden()
        progress.present_owned(task,uuid4())
        assert progress.isHidden()
        progress.present_owned(None,operation)
        assert progress.isHidden()
        window.show()
        for route,panel,choices in (("hero.viewer",window.hero_viewer_panel,window.hero_viewer_panel.choices),("hero.build",window.hero_build_panel,window.hero_build_panel.heroes),("hero.codex",window.hero_codex_panel,window.hero_codex_panel.choices),("hero.skin",window.hero_skin_panel,window.hero_skin_panel.heroes),("hero.settings",window.hero_comic_settings_panel,window.hero_comic_settings_panel.heroes)):
            assert window.open_route(route).supported
            choices.addItem("Exact identity "+("long name "*40),"synthetic-choice")
            choices.setCurrentIndex(choices.count()-1)
            for width,height in ((1280,800),(800,600)):
                window.resize(width,height)
                app.processEvents()
                assert panel.search.geometry().top()<choices.geometry().top()
                assert choices.currentData()=="synthetic-choice"
                assert panel.task_progress.isHidden()
                assert not window.grab().isNull()
        assert window.hero_build_panel.compare_table.horizontalHeader().sectionResizeMode(0)==QHeaderView.ResizeMode.Interactive
    finally:
        window.close()
        assert bridge.shutdown()


def _wait(app,done,timeout=8):
    import time
    end=time.monotonic()+timeout
    while not done() and time.monotonic()<end:
        app.processEvents();time.sleep(.005)
    assert done()


def test_alpha_source_picker_exact_path_and_noncolor_static_range(monkeypatch):
    from types import SimpleNamespace
    from PySide6.QtWidgets import QFileDialog
    from dd_viewer.bootstrap import create_read_session, create_diagnostics, READ_ROUTES
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    app=QApplication.instance() or QApplication([])
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.viewer"))
    fav,settings=create_preferences(nav,ui_language="english")
    bridge=TaskBridge(create_read_session,diagnostics=create_diagnostics())
    window=AppShell(nav,"test",bridge,favorites=fav,settings_service=settings)
    try:
        panel=window.read_panel
        panel.path.setText("previous-path")
        monkeypatch.setattr(QFileDialog,"getExistingDirectory",lambda *a:"")
        panel.browse_folder()
        assert panel.path.text()=="previous-path"
        monkeypatch.setattr(QFileDialog,"getExistingDirectory",lambda *a:"x"*(panel.path.maxLength()+1))
        panel.browse_folder()
        assert panel.path.text()=="previous-path" and panel.candidate is None
        assert panel.preview_note.text()==window.ui("error.code.invalid_input")
        monkeypatch.setattr(QFileDialog,"getExistingDirectory",lambda *a:"selected-path")
        panel.browse_folder()
        assert panel.path.text()=="selected-path" and panel.candidate is None
        # The picked folder is previewed at once (read only); a path that is not absolute is refused beside the button.
        _wait(app,lambda:not bridge.busy)
        assert panel.preview_note.text()==window.ui("source.protected_or_invalid_path") and not panel.register.isEnabled()
        viewer=window.hero_viewer_panel
        viewer.paint_ranges(None)
        assert [cell.text() for cell in viewer.rank_labels["Launch"]]==["1 ?","2 ?","3 ?","4 ?"]
        launch=SimpleNamespace(status="DOCUMENTED_STATIC",ranks=(1,3))
        target=SimpleNamespace(status="DOCUMENTED_STATIC",ranks=(2,),faction="enemy",selection="single")
        viewer.paint_ranges(SimpleNamespace(level_status="RAW_OBSERVED",launch=launch,target=target))
        assert [cell.text() for cell in viewer.rank_labels["Launch"]]==["1 ✓","2 —","3 ✓","4 —"]
        assert viewer.rank_labels["Target"][1].accessibleName().endswith("2 ✓ | DOCUMENTED_STATIC")
        assert viewer.rank_labels["Target"][0].accessibleName().endswith("1 — | DOCUMENTED_STATIC")
    finally:
        window.close()
        assert bridge.shutdown()
