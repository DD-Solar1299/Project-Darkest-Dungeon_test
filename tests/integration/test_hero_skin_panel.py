"""Actual Qt worker skin menu, source scopes, exact candidate details, revision invalidation."""
from time import monotonic,sleep
from struct import pack
import zlib
from dd_viewer.bootstrap import create_read_session,create_preferences,READ_ROUTES
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

def test_skin_menu_actual_qt_worker(tmp_path,monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtWidgets import QApplication
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    def chunk(k,d):return pack(">I",len(d))+k+d+pack(">I",zlib.crc32(k+d)&0xffffffff)
    image=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\x00\x01\x02\x03"))+chunk(b"IEND",b"")
    for name in ("hero","skin","pending"):
        folder=tmp_path/name/"heroes"/"alpha"
        skin=folder/"alpha_A"
        skin.mkdir(parents=True)
        if name!="skin":(folder/"alpha.info.darkest").write_text("id_index: .index 0",encoding="utf-8")
        (skin/"alpha_portrait_roster.png").write_bytes(image)
        (skin/"raw.png").write_bytes(image)
        (skin/"raw.atlas").write_text("raw.png\nsize: 1,1\nformat: RGBA8888\n",encoding="utf-8")
        (skin/"raw.skel").write_bytes(b"\x00\x072.1.27")
        (folder/"anim").mkdir()
        (folder/"anim"/"body.skel").write_bytes(b"\x00\x072.1.27"+name.encode())
        (folder/"fx").mkdir()
        (folder/"fx"/"hit.png").write_bytes(image+name.encode())
        (skin/"fx").mkdir()
        (skin/"fx"/"hit.png").write_bytes(image)
    beta=tmp_path/"hero"/"heroes"/"beta"
    (beta/"beta_A").mkdir(parents=True)
    (beta/"beta.info.darkest").write_text("id_index: .index 1",encoding="utf-8")
    (beta/"beta_A"/"beta_portrait_roster.png").write_bytes(image)
    def factory():
        session=create_read_session()
        def run(c):return session.execute(c,lambda:False)
        for name in ("hero","skin","pending"):
            p=run(ReadCommand(R.PREVIEW,path=str(tmp_path/name),source_type=SourceType.LOCAL_MOD)).data
            ref=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
            if name!="pending":assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
        return session
    app=QApplication.instance() or QApplication([])
    bridge=TaskBridge(factory)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.skin","favorites"))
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
        assert shell.open_route("hero.skin").supported
        panel=shell.hero_skin_panel
        panel.search.setText("alpha")
        panel.load.click()
        drain()
        assert panel.heroes.count()==2
        panel.heroes.setCurrentIndex(1)
        panel.select.click()
        drain()
        report=panel.report
        assert report is not None and panel.candidates.count()==2
        from PySide6.QtCore import Qt
        fx=panel.fx
        assert fx.providers.count()==2 and fx.details.isReadOnly()
        assert not fx.runtime.isEnabled() and not fx.selection.export_allowed
        assert len(fx.selection.catalog.providers)==2 and not fx.selection.enabled_ids
        assert all(len(p.files)==2 for p in fx.selection.catalog.providers)
        fx.providers.item(0).setCheckState(Qt.CheckState.Checked)
        assert len(fx.selection.enabled)==1 and not panel.selection.selected_ids
        assert panel.merge_plan is not None and panel.plan_info.isReadOnly()
        assert panel.pack_preparation is not None and panel.pack_info.isReadOnly() and not panel.build_pack.isEnabled()
        assert panel.pack_preparation.name.status=='INVALID'
        panel.pack_name.setText('Example pack')
        assert panel.pack_preparation.name.status=='LOCAL_NAME_CHECK_ONLY'
        assert 'WORKSPACE_CONFIGURATION_UNBOUND' in panel.pack_info.toPlainText()
        assert not panel.pack_preparation.staging_allowed
        assert panel.file_plan_review is not None and all(r.decision=="UNDECIDED" for r in panel.file_plan_review.rows)
        assert panel.metadata_review is not None and not panel.metadata_review.generation_allowed
        assert shell.ui("alpha.pack.session_requests").format(count=0) in panel.pack_info.toPlainText()
        assert panel.pack_claims.count()==len(panel.pack_preparation.claims)>0
        assert not panel.pack_copy.isEnabled() and not panel.pack_omit.isEnabled()
        panel.pack_reason.setText("Synthetic omission request")
        assert panel.pack_omit.isEnabled() and not panel.pack_copy.isEnabled()
        panel.pack_omit.click()
        assert len(panel.file_plan_review.decisions)==1
        assert panel.file_plan_review.decisions[0].mode=="OMIT"
        assert "Synthetic omission request" in panel.pack_info.toPlainText()
        assert not panel.artifact_preview.materialized and not panel.build_pack.isEnabled()
        assert panel.pack_reset.isEnabled()
        panel.pack_reset.click()
        assert panel.file_plan_review.decisions==()
        panel.pack_omit.click()
        assert len(panel.file_plan_review.decisions)==1
        panel.pack_name.setText("Renamed example pack")
        assert panel.file_plan_review.decisions==() and not panel.pack_reason.text()
        assert not panel.pack_reset.isEnabled()
        panel.pack_name.setText("Example pack")
        assert shell.ui("alpha.pack.required_coverage") in panel.pack_info.toPlainText()
        assert shell.ui("alpha.pack.validation_detail")+" |" in panel.pack_info.toPlainText()
        assert "A14 NOT_RUN" in panel.pack_info.toPlainText()
        assert shell.ui("alpha.pack.validation_finding")+" | UNKNOWN | LIVE_FILE_PROBE_NOT_RUN" in panel.pack_info.toPlainText()
        assert "project.xml | "+shell.ui("alpha.pack.purpose_project")+" | FORMAT_RULES_UNAVAILABLE" in panel.pack_info.toPlainText()
        assert panel.artifact_preview is not None and panel.artifact_preview.manifest_preview is None
        assert panel.artifact_preview.log_preview is not None and not panel.artifact_preview.materialized
        assert shell.ui("alpha.pack.manifest_preview")+" | UNAVAILABLE" in panel.pack_info.toPlainText()
        assert shell.ui("alpha.pack.prior_comparison") in panel.pack_info.toPlainText()
        assert shell.ui("alpha.pack.actual_operations") in panel.pack_info.toPlainText()
        assert panel.config_info.isReadOnly() and shell.ui("alpha.report.config_initial") in panel.config_info.toPlainText()
        assert not panel.build_pack.isEnabled()
        assert panel.merge_plan.review.selected==() and len(panel.merge_plan.fx.priority_result.selection.enabled)==1
        assert not panel.merge_plan.staging_allowed
        assert panel.destination_inspection is not None and not panel.destination_inspection.export_allowed
        assert all(r.path is None for r in panel.destination_inspection.rows)
        assert 'DESTINATION_RULE_UNAVAILABLE' in panel.plan_info.toPlainText()
        assert panel.integrity_inspection is not None and not panel.integrity_inspection.export_allowed
        assert all(r.digest=='UNKNOWN' for r in panel.integrity_inspection.rows)
        assert 'PRE_OUTPUT_RECHECK_REQUIRED' in panel.plan_info.toPlainText()
        assert panel.reference_inspection is not None and not panel.reference_inspection.export_allowed
        assert not panel.reference_inspection.impacts and panel.reference_inspection.unexamined_files
        assert "REFERENCE_EVIDENCE_PROVIDER_UNAVAILABLE" in panel.plan_info.toPlainText()
        assert panel.integrity_inspection.recheck_required and not panel.integrity_inspection.baseline_invalidated
        assert shell.ui("alpha.report.integrity")+": "+shell.ui("alpha.pack.validation_finding")+" | UNKNOWN | LIVE_FILE_PROBE_NOT_RUN" in panel.plan_info.toPlainText()
        assert shell.ui("alpha.fx.binding")+": UNVERIFIED" in fx.details.toPlainText()
        fx.providers.item(1).setCheckState(Qt.CheckState.Checked)
        assert any(r.status=="TIED_DIFFERENT_CONTENT" for r in fx.priority_result.paths)
        assert fx.set_inspection.status=="CONFLICT" and not fx.set_inspection.export_allowed
        assert panel.merge_plan.fx.status=="CONFLICT"
        assert not fx.priority_result.export_allowed and fx.priority_info.isReadOnly()
        fx.providers.setCurrentRow(0)
        fx.priority_input.setValue(1)
        hit=next(r for r in fx.priority_result.paths if r.path=="heroes/alpha/fx/hit.png")
        assert hit.status=="PRIORITY_RESOLVED" and hit.winners[0].provider==fx.providers.item(1).data(256)
        assert fx.set_inspection.status=="UNVERIFIED" and fx.set_inspection.inspected_sets==0
        assert panel.merge_plan.fx.status=="UNVERIFIED"
        assert fx.set_inspection.unchecked_paths and shell.ui("alpha.fx.set_inspection")+": UNVERIFIED" in fx.priority_info.toPlainText()
        from dd_viewer.shared.models.preferences import UI_LANGUAGE_OPTIONS
        language=shell.language
        fx_state=(fx.selection,fx.priority,fx.priority_result,fx.set_inspection)
        pack_state=(panel.pack_preparation,panel.file_plan_review,panel.metadata_review,panel.artifact_preview)
        merge_state=(panel.merge_plan,panel.destination_inspection,panel.integrity_inspection,panel.reference_inspection,panel.merge_review,panel.resource_inspection)
        palette_state=(panel.palette.draft,panel.palette.allocation,panel.palette.manual,panel.palette.inspection)
        for lang,_ in UI_LANGUAGE_OPTIONS:
            index=shell.lang.findData(lang)
            assert index>=0
            shell.lang.setCurrentIndex(index)
            app.processEvents()
            assert shell.language==lang
            assert shell.ui("alpha.fx.original_paths_only") in fx.priority_info.toPlainText()
            assert shell.ui("alpha.fx.binding")+": UNVERIFIED" in fx.details.toPlainText()
            assert shell.ui("alpha.palette.not_engine_default") in panel.palette.status.text()
            assert all(a is b for a,b in zip(fx_state,(fx.selection,fx.priority,fx.priority_result,fx.set_inspection)))
            assert all(a is b for a,b in zip(palette_state,(panel.palette.draft,panel.palette.allocation,panel.palette.manual,panel.palette.inspection)))
            assert fx.priority_input.value()==1 and fx.providers.currentRow()==0
            assert all(a is b for a,b in zip(pack_state,(panel.pack_preparation,panel.file_plan_review,panel.metadata_review,panel.artifact_preview)))
            assert shell.ui("alpha.pack.actual_operations") in panel.pack_info.toPlainText()
            assert all(a is b for a,b in zip(merge_state,(panel.merge_plan,panel.destination_inspection,panel.integrity_inspection,panel.reference_inspection,panel.merge_review,panel.resource_inspection)))
            assert shell.ui("alpha.report.no_live_probe") in panel.plan_info.toPlainText()
            assert shell.ui("alpha.report.potential_only") in panel.resource_info.toPlainText()
            assert shell.ui("alpha.report.config_initial") in panel.config_info.toPlainText()
            assert "project.xml | "+shell.ui("alpha.pack.purpose_project")+" | FORMAT_RULES_UNAVAILABLE" in panel.pack_info.toPlainText()
            assert "WORKSPACE_CONFIGURATION_UNBOUND" in panel.pack_info.toPlainText()
            assert not fx.runtime.isEnabled() and not panel.palette.assign.isEnabled() and not panel.merge.isEnabled()
        shell.lang.setCurrentIndex(shell.lang.findData(language))
        app.processEvents()
        assert not panel.selection.selected_ids
        fx.providers.item(1).setCheckState(Qt.CheckState.Unchecked)
        assert len(fx.selection.enabled_ids)==1
        assert "SOURCE_NOT_CURRENT" in panel.source_status.toPlainText()
        assert "PARTIAL_INVENTORY" in panel.status.text()
        panel.candidates.setCurrentRow(1)
        assert "SHA-256" in panel.details.toPlainText() and panel.details.isReadOnly()
        assert shell.ui("alpha.skin.merge_gated")+" | BLOCKED" in panel.details.toPlainText() and not panel.merge.isEnabled()
        other_row=next(i for i in range(panel.candidates.count()) if panel.candidates.item(i).data(256).source.source_id!=report.hero_ref.source_id)
        panel.candidates.setCurrentRow(other_row)
        assert panel.comparison.baseline_source.source_id==report.hero_ref.source_id
        assert panel.comparison.observed_pattern=="OBSERVED_SHARED_SKELETON_DIFFERENCE"
        assert "CHANGED_SHA256" in panel.details.toPlainText() and panel.comparison.classification=="UNKNOWN"
        assert not panel.comparison.merge_allowed and not panel.selection.selected_ids
        assert panel.resource_inspection.selected==() and not panel.resource_inspection.export_allowed
        assert panel.resource_info.isReadOnly()
        assert panel.merge_review_info.isReadOnly() and panel.merge_review.selected==()
        assert not panel.force_candidate.isEnabled()
        assessment=panel.compatibility_assessment
        assert assessment.scope_status=="UNKNOWN" and assessment.classification=="UNKNOWN"
        assert not assessment.differences and not assessment.export_allowed
        assert "EFFECTIVE_SCOPE_PROVIDER_UNAVAILABLE" in panel.details.toPlainText()
        assert panel.scan_scope.count()==8
        palette=panel.palette
        assert palette.table.rowCount()==2 and palette.draft.capacity is None
        assert palette.draft.selected_count==0 and not palette.draft.export_allowed
        assert all(palette.table.item(i,0).text()=="A" and palette.table.item(i,1).text()=="—" for i in range(2))
        assert not palette.assign.isEnabled() and not palette.swap.isEnabled()
        assert palette.allocation.status=="POLICY_UNKNOWN" and palette.allocation.free_slots is None
        assert palette.allocation.shortage_count is None and not palette.auto.isEnabled()
        assert palette.manual.gate=="POLICY_UNKNOWN" and not palette.manual.export_allowed
        assert palette.inspection.status=="VALIDATION_REQUIRED" and palette.inspection.usage.usable is None
        assert palette.inspection.usage.selected==0 and palette.inspection.usage.used is None
        assert not palette.inspection.export_allowed
        assert not any(w.isEnabled() for w in (palette.lock,palette.unlock,palette.reset_one,palette.reset_all))
        panel.preview_tabs.setCurrentWidget(palette)
        palette.table.selectRow(1)
        assert palette.portrait.isEnabled()
        palette.portrait.click()
        drain()
        assert panel.preview_result.status=="PNG_READY" and panel.preview_result.candidate_id==palette.draft.rows[1].candidate.candidate_id
        assert not panel.selection.selected_ids
        panel.candidates.setCurrentRow(1)
        from PySide6.QtCore import Qt
        ids={c.candidate_id for c in report.candidates}
        assert not panel.selection.selected_ids
        panel.preview_tabs.setCurrentIndex(1)
        assert panel.preview_load.isEnabled()
        panel.preview_load.click()
        drain()
        assert panel.preview_result.status=="PNG_READY"
        assert not panel.preview_label.pixmap().isNull() and panel.preview_info.isReadOnly()
        assert not panel.selection.selected_ids
        atlas=next(i for i in range(panel.preview_files.count()) if panel.preview_files.itemText(i).endswith(".atlas"))
        panel.preview_files.setCurrentIndex(atlas)
        assert panel.preview_result is None and panel.preview_label.pixmap().isNull()
        panel.preview_load.click()
        drain()
        assert panel.preview_result.status=="ATLAS_METADATA_READY"
        assert "EXACT_SIBLING_PATH_OBSERVED" in panel.preview_info.toPlainText()
        skel=next(i for i in range(panel.preview_files.count()) if panel.preview_files.itemText(i).endswith(".skel"))
        panel.preview_files.setCurrentIndex(skel)
        panel.preview_load.click()
        drain()
        assert panel.preview_result.spine.version=="2.1.27"
        assert panel.preview_result.spine.status=="METADATA_READY"
        assert "BLOCKED_A03" in panel.preview_info.toPlainText()
        assert not panel.preview_result.spine.playback_verified and not panel.merge.isEnabled()
        assert panel.resource_inspection.preview_candidate_id==panel.preview_result.candidate_id
        assert any(d.kind=="PAGE_TEXTURE" and d.status=="SIZE_MATCH" for d in panel.resource_inspection.dependencies)
        assert "ATTACHMENT_REGION" in panel.resource_info.toPlainText()
        panel.candidates.setCurrentRow(0)
        assert panel.preview_result is None and panel.preview_label.pixmap().isNull()
        assert not panel.resource_inspection.dependencies
        assert not panel.selection.selected_ids
        first_item=panel.candidates.item(0)
        first_id=first_item.data(256).candidate_id
        first_item.setCheckState(Qt.CheckState.Checked)
        assert panel.selection.selected_ids=={first_id}
        assert len(fx.selection.enabled_ids)==1
        fx.providers.item(0).setCheckState(Qt.CheckState.Unchecked)
        assert not fx.selection.enabled_ids and panel.selection.selected_ids=={first_id}
        fx.providers.item(0).setCheckState(Qt.CheckState.Checked)
        assert len(fx.selection.enabled_ids)==1
        assert panel.merge_review.rows[0].review_status=="AUTO_EXCLUDED_UNKNOWN"
        assert panel.merge_plan.candidates[0].checked_slot is None and panel.merge_plan.candidates[0].destination_folder is None
        assert panel.merge_plan.observations and shell.ui("alpha.report.destination_unknown") in panel.plan_info.toPlainText()
        panel.candidates.setCurrentRow(0)
        panel.exclude_candidate.click()
        assert panel.merge_review.rows[0].review_status=="MANUAL_EXCLUDED"
        assert panel.merge_review.considered==() and panel.selection.selected_ids=={first_id}
        assert panel.merge_plan.review.considered==() and not panel.merge_plan.observations
        assert len(panel.merge_plan.fx.priority_result.selection.enabled)==1
        panel.restore_candidate.click()
        assert panel.merge_review.rows[0].review_status=="AUTO_EXCLUDED_UNKNOWN"
        assert not panel.force_candidate.isEnabled()
        panel.force_ack.setChecked(True)
        assert panel.force_candidate.isEnabled()
        panel.force_candidate.click()
        assert panel.merge_review.rows[0].review_status=="FORCE_REQUEST_PENDING_VALIDATION"
        assert panel.merge_review.rows[0].requested_files and not panel.merge_review.export_allowed
        assert not panel.force_ack.isChecked() and not panel.merge.isEnabled()
        assert panel.selection.selected_ids=={first_id}
        assert palette.draft.selected_count==1 and palette.draft.unassigned_count==1
        assert palette.inspection.usage.unassigned_selected==1 and palette.inspection.usage.unresolved_selected==1
        assert any(palette.table.item(i,8).text()=="UNASSIGNED" for i in range(palette.table.rowCount()))
        assert palette.allocation.status=="POLICY_UNKNOWN" and all(r.assigned_slot is None for r in palette.allocation.rows)
        panel.candidate_search.setText("absent")
        assert panel.candidates.count()==0 and panel.selection.selected_ids=={first_id}
        assert palette.table.rowCount()==2 and palette.draft.selected_count==1 and not palette.portrait.isEnabled()
        panel.candidate_search.setText("ALPHA")
        assert panel.candidates.count()==2
        panel.sort.setCurrentIndex(panel.sort.findData("slot"))
        panel.direction.setCurrentIndex(1)
        assert panel.selection.selected_ids=={first_id}
        panel.filter_selected.setCurrentIndex(panel.filter_selected.findData("selected"))
        assert panel.candidates.count()==1 and panel.candidates.item(0).checkState()==Qt.CheckState.Checked
        panel.filter_selected.setCurrentIndex(panel.filter_selected.findData("unselected"))
        assert panel.candidates.count()==1
        panel.select_visible.click()
        assert panel.selection.selected_ids==ids and panel.candidates.count()==0
        assert not panel.merge_intents and all(r.intent=="AUTO" for r in panel.merge_review.rows)
        assert len(panel.resource_inspection.selected)==2
        assert any(r.path.endswith("/anim/body.skel") and r.status=="DIFFERENT_CONTENT_OBSERVED" for r in panel.resource_inspection.collisions)
        assert "POTENTIAL_PATH_CONFLICT" in panel.resource_info.toPlainText()
        panel.reset_filters.click()
        assert panel.candidates.count()==2 and panel.selection.selected_ids==ids
        panel.filter_compatibility.setCurrentIndex(panel.filter_compatibility.findData("SAFE"))
        assert panel.candidates.count()==0 and panel.selection.selected_ids==ids
        panel.reset_filters.click()
        panel.filter_issue.setCurrentIndex(panel.filter_issue.findData("UNKNOWN"))
        assert panel.candidates.count()==2
        panel.reset_filters.click()
        panel.filter_source.setCurrentIndex(panel.filter_source.findData("source:"+str(report.candidates[0].source.source_id)))
        assert panel.candidates.count()==1
        panel.deselect_visible.click()
        assert panel.selection.selected_ids==ids-{report.candidates[0].candidate_id}
        panel.reset_filters.click()
        panel.select_visible.click()
        assert panel.selection.selected_ids==ids
        panel.candidates.setCurrentRow(0)
        assert panel.selection.selected_ids==ids and not panel.merge.isEnabled()
        other=next(c for c in report.candidates if c.association=="HERO_ID_PATH_CANDIDATE")
        idx=next(i for i in range(panel.scan_scope.count()) if str(other.source.source_id) in panel.scan_scope.itemText(i))
        panel.scan_scope.setCurrentIndex(idx)
        assert panel.report is None and panel.candidates.count()==0 and not panel.details.toPlainText()
        assert fx.selection is None and fx.providers.count()==0 and not fx.providers.isEnabled()
        assert fx.priority is None and fx.priority_result is None and fx.set_inspection is None and not fx.priority_info.toPlainText()
        assert panel.file_plan_review is None and panel.metadata_review is None and panel.artifact_preview is None
        assert panel.pack_preparation is None and not panel.pack_info.toPlainText() and not panel.build_pack.isEnabled()
        assert panel.pack_claims.count()==0 and not panel.pack_copy.isEnabled() and not panel.pack_omit.isEnabled() and not panel.pack_reset.isEnabled()
        assert panel.merge_plan is None and panel.destination_inspection is None and panel.integrity_inspection is None and panel.reference_inspection is None and not panel.plan_info.toPlainText()
        panel.scan.click()
        drain()
        assert panel.report.candidates==(other,)
        assert fx.providers.count()==1 and not fx.selection.enabled_ids
        panel.candidates.setCurrentRow(0)
        assert panel.comparison.baseline_status=="BASELINE_NOT_IN_SCOPE" and not panel.comparison.rows
        assert panel.selection.selected_ids==ids
        assert palette.draft.selected_count==2 and palette.draft.unassigned_count==2
        assert sum(not row.current_scope for row in palette.draft.rows)==1
        assert len(panel.resource_inspection.out_of_scope)==1
        assert "SELECTED_SOURCE_OUTSIDE_SCAN" in panel.resource_inspection.blockers
        panel.scan_scope.setCurrentIndex(0)
        panel.scan.click()
        drain()
        assert panel.report==report and panel.candidates.count()==2
        assert panel.selection.selected_ids==ids
        panel.clear_selection.click()
        assert not panel.selection.selected_ids
        panel.candidates.setCurrentRow(0)
        chosen=panel.candidates.currentItem().data(256).candidate_id
        panel.scan.click()
        drain()
        assert panel.candidates.currentItem().data(256).candidate_id==chosen
        panel.select_visible.click()
        assert panel.selection.selected_ids==ids
        # Capture alpha, navigate to an independent beta scan, then explicitly add beta.
        panel.pack_add_hero.click()
        assert len(panel.pack_session.inputs)==1 and panel.pack_heroes.count()==1
        alpha=panel.pack_session.inputs[0]
        assert {c.candidate_id for c in alpha.selected}==ids
        panel.search.setText("beta")
        panel.load.click()
        drain()
        assert panel.heroes.count()==2 and panel.pack_preparation is None
        assert panel.pack_session.inputs==(alpha,)
        panel.heroes.setCurrentIndex(1)
        panel.select.click()
        drain()
        assert panel.report.hero_ref.data_id=="beta"
        assert panel.pack_preparation.draft.heroes[0].hero_ref==alpha.report.hero_ref
        panel.select_visible.click()
        panel.pack_add_hero.click()
        assert len(panel.pack_session.inputs)==2 and panel.pack_heroes.count()==2
        assert {h.draft.hero_ref.data_id for h in panel.pack_preparation.heroes}=={"alpha","beta"}
        assert panel.pack_session.inputs[0]==alpha
        assert shell.ui("alpha.skin.included_heroes")+" | 2" in panel.pack_info.toPlainText()
        assert not panel.build_pack.isEnabled() and not panel.artifact_preview.materialized
        panel.config_list.click()
        drain()
        assert panel.config_targets.count()==1
        panel.config_save.click()
        drain()
        assert panel.config_view.status=="SAVE_PREVIEW_ONLY" and panel.config_preview is not None
        assert not panel.config_apply.isEnabled()
        panel.config_confirm.setChecked(True)
        panel.config_apply.click()
        drain()
        assert panel.config_view.status=="VOLATILE_DRAFT_UPDATED"
        assert panel.config_targets.count()==2 and panel.config_targets.currentData()==panel.config_view.selected
        assert panel.config_targets.currentData().hero_count==2
        assert not panel.config_view.durable_saved and not panel.build_pack.isEnabled()
        assert "NO (volatile only)" in panel.config_dirty_label.text()
        assert panel.pack_session.inputs[0]==alpha
        # Exact target remains selected after listing; changed name invalidates a preview.
        saved_row=panel.config_targets.currentData()
        panel.config_list.click()
        drain()
        assert panel.config_targets.currentData()==saved_row
        panel.config_save.click()
        drain()
        panel.config_confirm.setChecked(True)
        assert panel.config_apply.isEnabled()
        panel.pack_name.setText("Changed since preview")
        assert not panel.config_apply.isEnabled() and not panel.config_confirm.isChecked()
        assert "YES" in panel.config_dirty_label.text()
        # A pending source in this synthetic inventory means a full restore
        # must stay historical; no current pack replacement.
        before_load=panel.pack_session.inputs
        panel.config_confirm.setChecked(True)
        panel.config_load.click()
        drain()
        assert panel.config_view.restored is not None
        assert panel.config_view.restored.status=="HISTORICAL_ONLY"
        assert panel.pack_session.inputs==before_load
        assert panel.pack_name.text()=="Changed since preview"
        assert panel.config_targets.currentData()==saved_row
        panel.pack_heroes.setCurrentIndex(1)
        panel.pack_remove_hero.click()
        assert panel.pack_session.inputs==(alpha,)
        panel.pack_add_hero.click()
        assert len(panel.pack_session.inputs)==2
        panel.clear_selection.click()
        assert len(panel.pack_session.inputs)==2 # captured input unchanged
        assert not panel.pack_add_hero.isEnabled()
        # Other work invalidates current context, no stale candidate details remain.
        bridge.submit(ReadCommand(R.LIST))
        drain()
        assert panel.report is None and panel.hero_ref is None and not panel.scan.isEnabled()
        assert not panel.pack_session.inputs and panel.pack_heroes.count()==0
        assert not panel.pack_add_hero.isEnabled() and not panel.pack_remove_hero.isEnabled()
        assert (beta/"beta_A"/"beta_portrait_roster.png").read_bytes()==image
        assert not panel.details.toPlainText() and not panel.selection.selected_ids and panel.preview_result is None and panel.comparison is None and panel.compatibility_assessment is None
        assert panel.resource_inspection is None and not panel.resource_info.toPlainText()
        assert panel.merge_review is None and not panel.merge_intents and not panel.merge_review_info.toPlainText()
        assert fx.selection is None and fx.providers.count()==0 and not fx.details.toPlainText()
        assert palette.draft is None and palette.table.rowCount()==0 and palette.allocation is None and palette.manual is None and palette.inspection is None
        assert all((tmp_path/name/"heroes"/"alpha"/"alpha_A"/"alpha_portrait_roster.png").read_bytes()==image for name in ("hero","skin","pending"))
    finally:
        drain()
        shell.close()
        assert bridge.shutdown()


def test_skin_configuration_restore_without_current_hero_editor(tmp_path,monkeypatch):
    """Real Qt/worker round trip in a complete single synthetic inventory."""
    monkeypatch.setenv("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtWidgets import QApplication
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    from dd_viewer.frontend.app.task_bridge import TaskBridge
    def chunk(k,d):return pack(">I",len(d))+k+d+pack(">I",zlib.crc32(k+d)&0xffffffff)
    image=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\x00\x01\x02\x03"))+chunk(b"IEND",b"")
    source=tmp_path/"hero"
    folder=source/"heroes"/"alpha"
    skin=folder/"alpha_A"
    skin.mkdir(parents=True)
    (folder/"alpha.info.darkest").write_text("id_index: .index 0",encoding="utf-8")
    original=skin/"alpha_portrait_roster.png"
    original.write_bytes(image)
    def factory():
        session=create_read_session()
        def run(c):return session.execute(c,lambda:False)
        p=run(ReadCommand(R.PREVIEW,path=str(source),source_type=SourceType.LOCAL_MOD)).data
        ref=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
        assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
        from dd_viewer.shared.contracts.workspace_copy import CopyIntent,CopyOperation
        def copy(intent):return run(ReadCommand(R.WORKSPACE,workspace=intent))
        listed=copy(CopyIntent(CopyOperation.LIST)).data
        item=next(s for s in listed.sources if s.path=="heroes/alpha/alpha.info.darkest")
        proposed=copy(CopyIntent(CopyOperation.PREVIEW,selections=(item.selection_id,))).data
        applied=copy(CopyIntent(CopyOperation.APPLY,plan_id=proposed.plan_id,confirmed=True)).data
        assert applied.outcome=="STAGED" and len(applied.drafts)==1
        return session
    app=QApplication.instance() or QApplication([])
    bridge=TaskBridge(factory)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.skin","favorites"))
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
        assert shell.open_route("hero.skin").supported
        panel=shell.hero_skin_panel
        panel.search.setText("alpha")
        panel.load.click()
        drain()
        # The picker includes a non-record placeholder. Select the exact
        # synthetic record, rather than treating every UI row as a hero.
        matches=[i for i in range(panel.heroes.count()) if panel.heroes.itemData(i) is not None
            and panel.heroes.itemData(i).data_id=="alpha"]
        assert panel.heroes.itemData(0) is None and len(matches)==1
        panel.heroes.setCurrentIndex(matches[0])
        assert panel.select.isEnabled()
        panel.select.click()
        drain()
        assert panel.report is not None and panel.report.hero_ref.data_id=="alpha"
        panel.select_visible.click()
        panel.pack_name.setText("Saved plan")
        panel.pack_add_hero.click()
        assert len(panel.pack_session.inputs)==1
        selected_ids={c.candidate_id for c in panel.pack_session.inputs[0].selected}
        assert selected_ids
        panel.config_list.click()
        drain()
        assert len(panel.config_view.workspace_targets)==1 and panel.config_targets.count()==2
        target=panel.config_view.workspace_targets[0]
        panel.config_targets.setCurrentIndex(1)
        assert panel.config_targets.currentData()==target
        panel.config_save.click()
        drain()
        assert panel.config_view.status=="SAVE_PREVIEW_ONLY"
        panel.config_confirm.setChecked(True)
        panel.config_apply.click()
        drain()
        assert panel.config_view.status=="VOLATILE_DRAFT_UPDATED"
        saved=panel.config_view.selected
        assert saved.workspace_id==target.workspace_id and saved.generation==target.generation+1
        assert not panel.config_view.workspace_targets
        # Invalidate the current UI with independent worker work; the
        # Workspace owner still holds the explicitly applied volatile draft.
        bridge.submit(ReadCommand(R.LIST))
        drain()
        assert panel.hero_ref is None and panel.merge_plan is None and not panel.pack_session.inputs
        panel.config_list.click()
        drain()
        assert panel.config_targets.currentData()==saved
        responses=[]
        bridge.completed.connect(lambda event,result:responses.append(result))
        panel.config_confirm.setChecked(True)
        assert panel.config_load.isEnabled()
        panel.config_load.click()
        drain()
        assert len(responses)==1, "restore task did not complete"
        assert responses[0].status is ResultStatus.OK, tuple(e.message_key for e in responses[0].errors)
        assert panel.config_view is not None and panel.config_view.restored is not None, panel.config_info.toPlainText()
        assert panel.config_view.restored.status=="SESSION_DRAFT_RECHECK_REQUIRED", panel.config_view.restored.blockers
        assert panel.hero_ref is None and panel.merge_plan is None
        assert len(panel.pack_session.inputs)==1
        assert {c.candidate_id for c in panel.pack_session.inputs[0].selected}==selected_ids
        assert panel.pack_name.text()=="Saved plan"
        assert panel.pack_preparation is not None and panel.file_plan_review is not None
        assert shell.ui("alpha.skin.included_heroes")+" | 1" in panel.pack_info.toPlainText()
        assert not panel.build_pack.isEnabled() and not panel.artifact_preview.materialized
        assert not panel.config_view.durable_saved and original.read_bytes()==image
        assert (folder/"alpha.info.darkest").read_text(encoding="utf-8")=="id_index: .index 0"
        # Missing selection never becomes a new-draft selection by relisting.
        panel.config_targets.setCurrentIndex(-1)
        panel.config_list.click()
        drain()
        assert panel.config_targets.currentIndex()==-1 and not panel.config_save.isEnabled()
        # Route departure cannot resurrect a stale editor.
        panel.show_route("home")
        panel.show_route("hero.skin")
        assert panel.hero_ref is None and panel.merge_plan is None and not panel.pack_session.inputs
        assert not panel.config_save.isEnabled()
    finally:
        drain()
        shell.close()
        assert bridge.shutdown()
