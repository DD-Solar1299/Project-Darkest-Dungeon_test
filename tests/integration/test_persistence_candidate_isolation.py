"""Five-head isolated verification only; no production paths or grants."""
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
