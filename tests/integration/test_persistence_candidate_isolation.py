"""Six-head preliminary isolated verification only; no production paths or grants."""
from dataclasses import replace
import sys
from uuid import uuid4

import pytest

from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.index.protected_storage import IsolatedIndexStorage, StorageConflict
from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint
from dd_viewer.backend.runtime.diagnostic_coordination import NativeDiagnosticCoordinator
from dd_viewer.backend.settings.preferences_coordination import NativePreferencesCoordinator
from dd_viewer.backend.workspace.durable_coordination import NativeFixtureCoordinator
from dd_viewer.backend.services.common.export_coordination import NativeExportCoordinator
from dd_viewer.shared.models.preferences import SettingsSnapshot
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.contracts.result import ResultStatus
from test_export_staging import scenario
from test_i08_durable_coordination import prepared

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows native fixtures")


def test_five_candidates_independent_while_workspace_gate_held(scenario):
    staging, proposal, approval, memory, pointer, f = scenario
    index = IndexStore()
    try:
        with IsolatedIndexStorage() as disk, NativeFixtureCoordinator() as workspace, \
                NativeExportCoordinator(staging) as export, \
                NativePreferencesCoordinator(SettingsSnapshot()) as prefs, \
                NativeDiagnosticCoordinator() as diagnostics:
            reg = prefs.registration_repository_fixture().snapshot()
            receipt = disk.publish(index, reg, expected_current=None)
            entry, snap = prepared()
            workspace.publish_fixture(entry, snap)
            with workspace._native(exclusive=True):
                assert disk.inspect(receipt) == receipt
                prior = prefs.settings()
                prefs.replace_fixture("settings", prior, replace(prior, revision=1, theme="light"))
                assert diagnostics.lifecycle_failure().status is ResultStatus.OK
                stage = export.stage_fixture(proposal, approval=approval, confirm=lambda *_: True)
                assert export.verify_stage(stage.observation).matches
                assert stage.output_status == "NOT_RUN" and not stage.export_allowed
            with workspace.reader(snap.ref.workspace_id) as lease:
                assert workspace.read(lease) == snap
            assert prefs.settings().revision == 1
            assert diagnostics.snapshot().data.issue_count == 1
            assert memory.current(pointer.ref.workspace_id) == pointer
            assert not (staging._root / staging.destination.folder).exists()
    finally:
        index.close()


def test_registration_snapshot_handoff_never_activates_or_silently_retires():
    index = IndexStore()
    try:
        with NativePreferencesCoordinator(SettingsSnapshot()) as prefs, IsolatedIndexStorage() as disk:
            repo = prefs.registration_repository_fixture()
            root_id = uuid4()
            scope = SourceScope(SourceRef(uuid4(), SourceType.LOCAL_MOD, root_id, 0,
                                          SourceStatus.CANDIDATE),
                                prefs._store._root / "fixture-sources" / str(root_id))
            repo.replace((), (scope,))
            saved = repo.snapshot()
            receipt = disk.publish(index, saved, expected_current=None)
            assert receipt.registration_revision == saved.revision
            repo.replace((scope,), ())
            retired = repo.snapshot()
            assert retired.retired_source_ids == (scope.ref.source_id,)
            with pytest.raises(StorageConflict, match="retirement reconciliation"):
                disk.publish(index, retired, expected_current=receipt)
            raw, fp = encode_checkpoint(index.identity_checkpoint())
            detached, plan = disk.recover(receipt, retired,
                                          authority_checkpoint=raw, authority_fingerprint=fp)
            try:
                assert scope.ref.source_id in detached.identity_checkpoint().retired_source_ids
                assert scope.ref.source_id not in index.identity_checkpoint().retired_source_ids
                assert disk.inspect(receipt) == receipt
                assert repo.snapshot() == retired
                assert not scope.root.exists()
            finally:
                detached.close()
    finally:
        index.close()


def test_document_rendering_has_no_workspace_or_export_publication_authority(scenario):
    from dd_viewer.backend.services.common.document_dataset import FieldSpec, ValueForm, project_selected
    from dd_viewer.backend.services.common.document_display import DisplayField, DisplayPlan, SourceTitle
    from dd_viewer.backend.services.common.document_txt import render_display_txt, display_lines
    from dd_viewer.backend.services.common.document_pptx import display_slides
    from dd_viewer.backend.services.common.document_xlsx import display_tables
    from dd_viewer.backend.services.common.document_docx import display_layout
    from dd_viewer.shared.contracts.result import RecordSnapshot, Result
    from dd_viewer.shared.models.identity import RecordRef, RevisionContext
    from dd_viewer.shared.models.snapshot import Verification

    staging, proposal, approval, memory, pointer, _ = scenario
    ref = RecordRef("curio", uuid4(), "PRIVATE_ID", SourceType.STEAM_MOD, uuid4(), record_revision=2)
    raw = {"name":"synthetic curio", "chance":0, "private":"NOT_SELECTED"}
    specs = (FieldSpec("name",ValueForm.RAW,("name",)),
             FieldSpec("chance",ValueForm.RAW,("chance",),"%"),
             FieldSpec("private",ValueForm.RAW,("private",)))
    data = project_selected(scope="single",ordered_refs=(ref,),
        results=(Result(ResultStatus.OK,RecordSnapshot(ref,raw_data=raw),
                 revision=RevisionContext(1,7,2),verification=Verification.UNVERIFIED),),
        index_revision=7,language="koreana",field_catalog=specs,selected_keys=("name","chance"))
    plan = DisplayPlan(data,(DisplayField(specs[0],"Name","General"),
                DisplayField(specs[1],"Chance","General")),"name",
                (SourceTitle(ref.source_id,ref.source,1,"Synthetic Mod"),))
    with NativeFixtureCoordinator() as workspace, NativeExportCoordinator(staging) as export:
        entry,snap=prepared()
        saved=workspace.publish_fixture(entry,snap)
        before=tuple((p.name,p.read_bytes()) for p in workspace._disk._inventory())
        with workspace._native(exclusive=True), export._native(exclusive=True):
            output=render_display_txt(plan)
            assert output.content.decode("utf-8").splitlines()==list(display_lines(plan))
            assert output.record_count==1
            for rendered in (output.content.decode("utf-8"),str(display_slides(plan)),
                             str(display_tables(plan)),str(display_layout(plan))):
                assert "Synthetic Mod" in rendered
                assert "NOT_SELECTED" not in rendered and "PRIVATE_ID" not in rendered
            assert tuple((p.name,p.read_bytes()) for p in workspace._disk._inventory())==before
            assert not (staging._root / staging.destination.folder).exists()
            assert memory.current(pointer.ref.workspace_id)==pointer
        assert workspace.retained_receipt_fixture(entry.plan.transaction_id)==saved
        stage=export.stage_fixture(proposal,approval=approval,confirm=lambda *_:True)
        assert export.verify_stage(stage.observation).matches
        assert stage.output_status=="NOT_RUN" and not stage.export_allowed
