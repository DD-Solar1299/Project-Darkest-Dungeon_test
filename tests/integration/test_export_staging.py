"""Actual private temporary selected-file staging; not a native mod export."""
from dataclasses import replace
from uuid import uuid4

import pytest

from dd_viewer.bootstrap import create_frozen_validator
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.workspace.transaction import MemoryTransactionStore
from dd_viewer.backend.workspace.draft import new_draft
from dd_viewer.backend.services.common.validation import RULESET_VERSION
from dd_viewer.backend.services.common.export import IsolatedExportReviewService
from dd_viewer.backend.services.common.export_staging import IsolatedExportStaging
from dd_viewer.backend.services.common.export_reservation import ExportReservationBusy
from dd_viewer.backend.validation.policy import evaluate
from dd_viewer.shared.contracts.context import RequestContext, ApprovalRef
from dd_viewer.shared.errors import Severity
from dd_viewer.shared.models.workspace import WorkspaceFile
from dd_viewer.shared.models.validation import RuleSpec, RuleObservation, RuleVerification, BlockingPolicy
from dd_viewer.shared.models.export import ExportReviewRequest
from dd_viewer.shared.models.export_replacement import review_replacement


@pytest.fixture
def scenario():
    store = MemoryTransactionStore()
    index = IndexStore()
    f = WorkspaceFile(uuid4(), "heroes/alpha/body.png", b"fixture bytes")
    private = WorkspaceFile(uuid4(), "internal-plan.json", b"{}")
    draft = new_draft(uuid4(), (f, private))
    def synthetic(snapshot, ctx):
        spec = RuleSpec("synthetic.safe", "1", "snapshot", ctx.scope, True, BlockingPolicy.SAVE_BLOCK)
        obs = RuleObservation(spec, RuleVerification.PASS, Severity.INFO, (snapshot.fingerprint,))
        return evaluate(ctx, (spec,), (obs,), catalog_complete=True)
    try:
        saved = store.commit(draft, RequestContext("test", "workspace.commit", str(draft.workspace_id),
                        uuid4(), uuid4()), index_revision=index.revision, ruleset_version=RULESET_VERSION,
                        authorize=lambda _: True, confirm=lambda *_: True, validate=synthetic,
                        observe_context=lambda: (index.revision, RULESET_VERSION), refresh=lambda _: True)
        pointer = saved.committed
        ctx = RequestContext("test", "export.preview", str(pointer.ref.workspace_id), uuid4(), uuid4())
        create = replace(ctx, capability="export.create", operation_id=uuid4())
        authorize = lambda c: c in (ctx, create)
        with IsolatedExportStaging(store=store, authorize=authorize,
                observe_context=lambda: (index.revision, RULESET_VERSION)) as staging:
            req = ExportReviewRequest(pointer.ref, pointer.manifest_fingerprint, index.revision,
                                      (f.file_id,), staging.destination)
            service = IsolatedExportReviewService(store=store, validator=create_frozen_validator(store,index),
                         ruleset_version=RULESET_VERSION, authorize=authorize)
            review = service.preview(req, ctx)
            proposal = review_replacement(review, staging.prior_observation(), create)
            approval = ApprovalRef("synthetic-not-a-token", "export.create", create.operation_id,
                      pointer.ref.workspace_id, pointer.ref.revision, proposal.fingerprint,
                      create, staging.destination.fingerprint, "OBSERVED_ABSENT_TARGET")
            yield staging, proposal, approval, store, pointer, f
    finally:
        index.close()


def test_stage_exact_selected_bytes_without_export_or_internal_files(scenario):
    staging, proposal, approval, store, pointer, f = scenario
    result = staging.stage_fixture(proposal, approval=approval, confirm=lambda *_: True)
    folder = staging._root / result.observation.location.folder
    assert (folder / f.path).read_bytes() == f.content
    assert not (folder / "internal-plan.json").exists()
    assert staging.verify_stage(result.observation).matches
    assert not proposal.export_review.validation.export_allowed
    assert not result.export_allowed and not result.review.publish_allowed
    assert result.output_status == "NOT_RUN"
    assert not (staging._root / staging.destination.folder).exists()
    assert store.current(pointer.ref.workspace_id) == pointer
    with pytest.raises(ExportReservationBusy):
        staging.stage_fixture(proposal, approval=approval, confirm=lambda *_: True)


@pytest.mark.parametrize("mode", ["wrong_approval", "denied", "stale"])
def test_stage_rejects_invalid_context_before_writing(scenario, mode):
    staging, proposal, approval, *_ = scenario
    confirm = lambda *_: True
    if mode == "wrong_approval":
        approval = replace(approval, expected_revision=999)
    elif mode == "denied":
        confirm = lambda *_: False
    else:
        staging._observe_context = lambda: (999, RULESET_VERSION)
    with pytest.raises((ValueError, PermissionError)):
        staging.stage_fixture(proposal, approval=approval, confirm=confirm)
    assert list(staging._root.iterdir()) == []


@pytest.mark.parametrize("mode", ["disk_failure", "tampered", "unexpected"])
def test_stage_fault_preserves_evidence_no_publish_or_replay(scenario, mode):
    staging, proposal, approval, store, pointer, f = scenario
    def fault(point):
        if point != "stage:before_verify":
            return
        stage = next(staging._root.glob("stage-*"))
        if mode == "disk_failure":
            raise OSError("injected failure")
        if mode == "tampered":
            (stage / f.path).write_bytes(b"changed")
        else:
            (stage / "extra.txt").write_bytes(b"extra")
    with pytest.raises((OSError, ValueError)):
        staging.stage_fixture(proposal, approval=approval, confirm=lambda *_: True, checkpoint=fault)
    assert len(list(staging._root.glob("stage-*"))) == 1
    assert not (staging._root / staging.destination.folder).exists()
    assert store.current(pointer.ref.workspace_id) == pointer
    with pytest.raises(ExportReservationBusy):
        staging.stage_fixture(proposal, approval=approval, confirm=lambda *_: True)


def test_stage_later_inventory_mismatch_detected(scenario):
    staging, proposal, approval, *_ = scenario
    result = staging.stage_fixture(proposal, approval=approval, confirm=lambda *_: True)
    stage = staging._root / result.observation.location.folder
    (stage / result.observation.files[0].path).write_bytes(b"changed")
    assert not staging.verify_stage(result.observation).matches

def _package_preview(scenario):
    from dd_viewer.backend.services.common.export_package import FIXTURE_PROFILE
    staging, proposal, approval, *_ = scenario
    stage = staging.stage_fixture(proposal, approval=approval, confirm=lambda *_: True)
    candidate = staging.preview_package_fixture(stage.observation,
                    required_paths=(stage.observation.files[0].path,),
                    project_xml=b"<project><Title>Fixture</Title></project>",
                    profile=FIXTURE_PROFILE)
    return staging, stage, candidate


def test_package_manifest_and_metadata_are_separate_from_output(scenario):
    import json
    staging, stage, candidate = _package_preview(scenario)
    assert candidate == staging.preview_package_fixture(stage.observation,
        required_paths=candidate.required_paths, project_xml=candidate.metadata[0][1],
        profile=candidate.profile)
    with pytest.raises(PermissionError):
        staging.materialize_package_fixture(candidate, confirm=lambda *_: False)
    result = staging.materialize_package_fixture(candidate, confirm=lambda *_: True)
    root = staging._root / result.location.folder
    manifest = staging._root / f"manifest-{result.package_id}.json"
    assert manifest.read_bytes() == candidate.manifest
    parsed = json.loads(candidate.manifest)
    assert parsed["payload"][0][0] == stage.observation.files[0].path
    assert parsed["output_status"] == "NOT_RUN"
    for name, raw in candidate.metadata:
        assert (root / name).read_bytes() == raw
    assert (root / "modfiles.txt").read_bytes() == b"heroes/alpha/body.png\t13\n"
    assert not (root / "manifest.json").exists()
    assert not (staging._root / staging.destination.folder).exists()
    assert staging.verify_package_fixture(result).matches
    assert not result.export_allowed and result.game_recognition == "NOT_RUN"
    with pytest.raises(ValueError, match="already recorded"):
        staging.materialize_package_fixture(candidate, confirm=lambda *_: True)


@pytest.mark.parametrize("mode", ["missing", "invalid_xml", "malformed_xml", "dtd", "profile"])
def test_package_rejects_unverified_inputs(scenario, mode):
    from dd_viewer.backend.services.common.export_package import FIXTURE_PROFILE
    staging, stage, candidate = _package_preview(scenario)
    paths, xml, profile = candidate.required_paths, candidate.metadata[0][1], FIXTURE_PROFILE
    if mode == "missing":
        paths = ("missing.txt",)
    elif mode == "invalid_xml":
        xml = b"<not_project/>"
    elif mode == "malformed_xml":
        xml = b"<project>"
    elif mode == "dtd":
        xml = b"<!DOCTYPE project [<!ENTITY x 'a'>]><project>&x;</project>"
    else:
        profile = "native-assumed"
    with pytest.raises(ValueError):
        staging.preview_package_fixture(stage.observation, required_paths=paths,
                                        project_xml=xml, profile=profile)
    assert not tuple(staging._root.glob("package-*"))


@pytest.mark.parametrize("mode", ["stage_changed", "candidate_changed", "extra_file", "manifest_changed"])
def test_package_detects_changed_evidence_and_never_publishes(scenario, mode):
    staging, stage, candidate = _package_preview(scenario)
    if mode == "stage_changed":
        (staging._root / stage.observation.location.folder / stage.observation.files[0].path).write_bytes(b"tampered")
    elif mode == "candidate_changed":
        candidate = replace(candidate, manifest=b"tampered")
    def fault(point):
        if mode == "extra_file" and point == "package:before_verify":
            (next(staging._root.glob("package-*")) / "extra.txt").write_bytes(b"extra")
        if mode == "manifest_changed" and point == "package:after_manifest":
            next(staging._root.glob("manifest-*.json")).write_bytes(b"changed")
    with pytest.raises(ValueError):
        staging.materialize_package_fixture(candidate, confirm=lambda *_: True, checkpoint=fault)
    assert not (staging._root / staging.destination.folder).exists()

def test_package_later_manifest_or_metadata_tamper_detected(scenario):
    staging, stage, candidate = _package_preview(scenario)
    result = staging.materialize_package_fixture(candidate, confirm=lambda *_: True)
    path = staging._root / result.location.folder / "modfiles.txt"
    original = path.read_bytes()
    path.write_bytes(b"changed")
    assert not staging.verify_package_fixture(result).matches
    path.write_bytes(original)
    manifest = staging._root / f"manifest-{result.package_id}.json"
    manifest.write_bytes(b"changed")
    with pytest.raises(ValueError):
        staging.verify_package_fixture(result)

def _publication_proposal(staging, stage_proposal):
    context = replace(stage_proposal.context, operation_id=uuid4())
    prior = staging.prior_observation()
    proposal = review_replacement(stage_proposal.export_review, prior, context)
    original_authorize = staging._authorize
    staging._authorize = lambda c: c == context or original_authorize(c)
    # The same trusted callback is used by the existing reservation owner.
    staging._reservations._authorize = staging._authorize
    ref = proposal.export_review.request.committed_ref
    approval = ApprovalRef("synthetic-not-a-token", context.capability, context.operation_id,
        prior.output_id if prior.state == "OBSERVED_MANAGED" else ref.workspace_id,
        ref.revision, proposal.fingerprint, context, prior.destination.fingerprint,
        "EXACT_PRIOR_OUTPUT" if prior.state == "OBSERVED_MANAGED" else "OBSERVED_ABSENT_TARGET")
    return proposal, approval


def _first_publication(scenario):
    staging, _, candidate = _package_preview(scenario)
    result = staging.materialize_package_fixture(candidate, confirm=lambda *_: True)
    proposal, approval = _publication_proposal(staging, candidate.proposal)
    receipt = staging.publish_package_fixture(result, proposal, approval=approval,
                                               confirm=lambda *_: True)
    return staging, receipt, result


def _replacement(scenario):
    from dd_viewer.backend.services.common.export_package import FIXTURE_PROFILE
    staging, first, _ = _first_publication(scenario)
    _, original, _, _, _, _ = scenario
    context = replace(original.context, capability="export.replace", operation_id=uuid4())
    prior = staging.prior_observation()
    proposal = review_replacement(original.export_review, prior, context)
    original_authorize = staging._authorize
    staging._authorize = lambda c: c == context or original_authorize(c)
    staging._reservations._authorize = staging._authorize
    ref = original.export_review.request.committed_ref
    approval = ApprovalRef("synthetic-not-a-token", "export.replace", context.operation_id,
                 prior.output_id, ref.revision, proposal.fingerprint, context,
                 prior.destination.fingerprint, "EXACT_PRIOR_OUTPUT")
    stage = staging.stage_fixture(proposal, approval=approval, confirm=lambda *_: True)
    assert not stage.review.publish_allowed
    candidate = staging.preview_package_fixture(stage.observation,
        required_paths=(stage.observation.files[0].path,),
        project_xml=b"<project><Title>Replacement</Title></project>", profile=FIXTURE_PROFILE)
    result = staging.materialize_package_fixture(candidate, confirm=lambda *_: True)
    publication, approved = _publication_proposal(staging, proposal)
    return staging, first, result, publication, approved


def test_initial_fixture_publication_exact_receipt_and_no_product_export(scenario):
    staging, receipt, result = _first_publication(scenario)
    target = staging._root / staging.destination.folder
    assert receipt.fixture_status == "PUBLISHED_FIXTURE"
    assert not receipt.export_allowed and receipt.output_status == "NOT_RUN"
    assert staging.prior_observation().output_id == receipt.output_id
    assert staging.prior_observation().files == result.candidate.expected
    assert (target / "project.xml").read_bytes() == result.candidate.metadata[0][1]
    assert staging.verify_package_fixture(result).matches
    assert staging.publication_status_fixture() == ("PUBLISHED_FIXTURE", "CONFIRMED")
    assert len(tuple(staging._root.glob("publication-*-CONFIRMED.json"))) == 1


def test_replacement_keeps_independent_backup_and_displaced_original(scenario):
    staging, first, result, proposal, approval = _replacement(scenario)
    target = staging._root / staging.destination.folder
    old = (target / "project.xml").read_bytes()
    receipt = staging.publish_package_fixture(result, proposal, approval=approval, confirm=lambda *_: True)
    assert receipt.output_id == first.output_id
    assert receipt.backup.files == first.files
    backup = staging._root / receipt.backup.location.folder
    displaced = staging._root / receipt.displaced_folder
    assert (backup / "project.xml").read_bytes() == (displaced / "project.xml").read_bytes() == old
    assert (target / "project.xml").read_bytes() != old
    assert staging.prior_observation().files == result.candidate.expected


@pytest.mark.parametrize("point", ["publication:after_stage", "publication:after_backup",
                                  "publication:before_switch", "publication:after_old_move",
                                  "publication:after_publish"])
def test_replacement_interruption_preserves_evidence_and_blocks_replay(scenario, point):
    staging, first, result, proposal, approval = _replacement(scenario)
    target = staging._root / staging.destination.folder
    old = (target / "project.xml").read_bytes()
    def fault(label):
        if label == point:
            raise OSError("injected publication interruption")
    with pytest.raises(OSError):
        staging.publish_package_fixture(result, proposal, approval=approval, confirm=lambda *_: True,
                                        checkpoint=fault)
    assert staging.publication_status_fixture()[0] == "RECOVERY_REQUIRED"
    if point in ("publication:after_stage", "publication:after_backup", "publication:before_switch"):
        assert (target / "project.xml").read_bytes() == old
    else:
        displaced = next(staging._root.glob("displaced-*"))
        assert (displaced / "project.xml").read_bytes() == old
        assert target.exists() == (point == "publication:after_publish")
    if point != "publication:after_stage":
        backup = next(staging._root.glob("backup-*"))
        assert (backup / "project.xml").read_bytes() == old
    assert staging.verify_package_fixture(result).matches
    with pytest.raises(ValueError, match="recovery required"):
        staging.publish_package_fixture(result, proposal, approval=approval, confirm=lambda *_: True)


@pytest.mark.parametrize("mode", ["approval", "denied", "backup_tamper"])
def test_replacement_rechecks_approval_and_verified_backup(scenario, mode):
    staging, first, result, proposal, approval = _replacement(scenario)
    target = staging._root / staging.destination.folder
    old = (target / "project.xml").read_bytes()
    if mode == "approval":
        approval = replace(approval, target_id=uuid4())
    def fault(point):
        if mode == "backup_tamper" and point == "publication:after_backup":
            (next(staging._root.glob("backup-*")) / "project.xml").write_bytes(b"changed")
    with pytest.raises((PermissionError, ValueError)):
        staging.publish_package_fixture(result, proposal, approval=approval,
            confirm=lambda *_: mode != "denied", checkpoint=fault)
    assert (target / "project.xml").read_bytes() == old
    assert not tuple(staging._root.glob("displaced-*"))

def test_unmanaged_destination_not_adopted_or_overwritten(scenario):
    staging, _, candidate = _package_preview(scenario)
    result = staging.materialize_package_fixture(candidate, confirm=lambda *_: True)
    proposal, approval = _publication_proposal(staging, candidate.proposal)
    target = staging._root / staging.destination.folder
    target.mkdir()
    marker = target / "external.txt"
    marker.write_bytes(b"unmanaged")
    with pytest.raises(ValueError):
        staging.publish_package_fixture(result, proposal, approval=approval,
                                        confirm=lambda *_: True)
    assert marker.read_bytes() == b"unmanaged"
    assert staging.publication_status_fixture()[0] == "IDLE"


def test_publication_rechecks_new_candidate_after_confirmation(scenario):
    staging, _, candidate = _package_preview(scenario)
    result = staging.materialize_package_fixture(candidate, confirm=lambda *_: True)
    proposal, approval = _publication_proposal(staging, candidate.proposal)
    def confirm(*_):
        (staging._root / result.location.folder / "project.xml").write_bytes(b"changed")
        return True
    with pytest.raises(ValueError):
        staging.publish_package_fixture(result, proposal, approval=approval, confirm=confirm)
    assert not (staging._root / staging.destination.folder).exists()
    assert staging.publication_status_fixture()[0] == "IDLE"

def _crash_writer(connection, point):
    import os
    generator = scenario.__wrapped__()
    value = next(generator)
    staging, _, result, proposal, approval = _replacement(value)
    connection.send(staging._fixture_locator())
    connection.close()
    def crash(label):
        if label == point:
            os._exit(79)
    staging.publish_package_fixture(result, proposal, approval=approval,
                                    confirm=lambda *_: True, checkpoint=crash)
    os._exit(80)


@pytest.mark.parametrize("point,action,terminal", [
    ("publication:after_stage", "ABORT_OLD_INTACT", "ABORTED"),
    ("publication:after_backup", "ABORT_OLD_INTACT", "ABORTED"),
    ("publication:before_switch", "ABORT_OLD_INTACT", "ABORTED"),
    ("publication:after_old_move", "RESTORE_OLD", "ABORTED"),
    ("publication:after_publish", "CONFIRM_NEW", "CONFIRMED"),
])
def test_actual_process_exit_and_fixture_recovery(point, action, terminal):
    import multiprocessing as mp
    import shutil
    ctx = mp.get_context("spawn")
    parent, child = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_crash_writer, args=(child, point))
    locator = None
    proc.start()
    child.close()
    try:
        assert parent.poll(30), "writer did not provide fixture locator"
        locator = parent.recv()
        proc.join(30)
        assert proc.exitcode == 79
        with IsolatedExportStaging._attach_recovery_fixture(locator) as reopened:
            assert reopened.inspect_recovery_fixture()[0] == action
            with pytest.raises(PermissionError):
                reopened.reconcile_publication_fixture(confirm=lambda _: False)
            assert reopened.reconcile_publication_fixture(confirm=lambda _: True) == terminal
            receipts = reopened.retained_publication_receipts()
            assert len(receipts) == (2 if terminal == "CONFIRMED" else 1)
            prior = reopened.prior_observation()
            assert prior.files == receipts[-1].files
        with IsolatedExportStaging._attach_recovery_fixture(locator) as again:
            assert again.inspect_recovery_fixture()[0] == "CONFIRMED"
            assert again.retained_publication_receipts() == receipts
    finally:
        parent.close()
        if proc.is_alive():
            proc.kill()
            proc.join(5)
        proc.close()
        if locator is not None:
            shutil.rmtree(locator[0])


def test_confirmed_receipt_and_registry_reconstructed(scenario):
    staging, receipt, _ = _first_publication(scenario)
    prior = staging.prior_observation()
    with IsolatedExportStaging._attach_recovery_fixture(staging._fixture_locator()) as reopened:
        assert reopened.prior_observation() == prior
        assert reopened.retained_publication_receipts() == (receipt,)


@pytest.mark.parametrize("mode", ["missing", "corrupt"])
def test_restart_rejects_missing_or_corrupt_journal(scenario, mode):
    staging, _, _ = _first_publication(scenario)
    record = next(staging._root.glob("publication-*-PREPARING.json"))
    if mode == "missing":
        record.unlink()
    else:
        record.write_bytes(b"corrupt")
    with pytest.raises(ValueError):
        IsolatedExportStaging._attach_recovery_fixture(staging._fixture_locator())

@pytest.mark.parametrize("point", ["recovery:after_intent", "recovery:after_restore"])
def test_interrupted_restore_intent_reopens_without_republishing(scenario, point):
    staging, first, result, proposal, approval = _replacement(scenario)
    def fail(label):
        if label == "publication:after_old_move":
            raise OSError("interrupted replacement")
    with pytest.raises(OSError):
        staging.publish_package_fixture(result, proposal, approval=approval,
                                        confirm=lambda *_: True, checkpoint=fail)
    locator = staging._fixture_locator()
    with IsolatedExportStaging._attach_recovery_fixture(locator) as reopened:
        assert reopened.inspect_recovery_fixture()[0] == "RESTORE_OLD"
        def interrupt(label):
            if label == point:
                raise OSError("interrupted recovery")
        with pytest.raises(OSError):
            reopened.reconcile_publication_fixture(confirm=lambda _: True, checkpoint=interrupt)
    with IsolatedExportStaging._attach_recovery_fixture(locator) as reopened:
        expected = "RESTORE_OLD" if point == "recovery:after_intent" else "ABORT_OLD_INTACT"
        assert reopened.inspect_recovery_fixture()[0] == expected
        assert reopened.reconcile_publication_fixture(confirm=lambda _: True) == "ABORTED"
        assert reopened.retained_publication_receipts() == (first,)
        assert reopened.prior_observation().files == first.files


def test_recovery_confirmation_cannot_ignore_changed_backup(scenario):
    staging, _, result, proposal, approval = _replacement(scenario)
    def fail(label):
        if label == "publication:after_old_move":
            raise OSError("interrupted replacement")
    with pytest.raises(OSError):
        staging.publish_package_fixture(result, proposal, approval=approval,
                                        confirm=lambda *_: True, checkpoint=fail)
    with IsolatedExportStaging._attach_recovery_fixture(staging._fixture_locator()) as reopened:
        def change(_):
            (next(staging._root.glob("backup-*")) / "project.xml").write_bytes(b"changed")
            return True
        with pytest.raises(ValueError):
            reopened.reconcile_publication_fixture(confirm=change)
        assert not (staging._root / staging.destination.folder).exists()
        assert tuple(staging._root.glob("displaced-*"))


@pytest.mark.parametrize("phase,action",[
    ("PREPARING","CONFIRMED"), ("PREPARED","ABORT_OLD_INTACT"),
    ("OLD_RETAINED","RESTORE_OLD"), ("CONFIRMED","CONFIRM_NEW")])
def test_unpublished_export_journal_explicit_recovery(scenario,phase,action):
    staging, first, result, proposal, approval = _replacement(scenario)
    locator = staging._fixture_locator()
    def interrupt(point):
        if point == "journal:partial:"+phase:
            raise OSError("torn export journal")
    staging._journal_checkpoint = interrupt
    with pytest.raises(OSError,match="torn export journal"):
        staging.publish_package_fixture(result,proposal,approval=approval,confirm=lambda *_:True)
    stage = next(staging._root.glob("publication-*.json.pending"))
    assert not stage.with_name(stage.name[:-8]).exists()
    with pytest.raises(ValueError,match="unpublished"):
        staging.retained_publication_receipts()
    with IsolatedExportStaging._attach_recovery_fixture(locator,allow_pending_journal=True) as reopened:
        evidence = reopened.inspect_journal_recovery_fixture()
        with pytest.raises(PermissionError):
            reopened.reconcile_journal_fixture(evidence,confirm=lambda _:False)
        def mutate(_):
            stage.write_bytes(b"changed")
            return True
        with pytest.raises(ValueError,match="changed"):
            reopened.reconcile_journal_fixture(evidence,confirm=mutate)
        evidence = reopened.inspect_journal_recovery_fixture()
        reopened.reconcile_journal_fixture(evidence,confirm=lambda _:True)
        assert reopened.inspect_recovery_fixture()[0] == action
        if action != "CONFIRMED":
            assert reopened.reconcile_publication_fixture(confirm=lambda _:True) == (
                "CONFIRMED" if action=="CONFIRM_NEW" else "ABORTED")
        receipts = reopened.retained_publication_receipts()
        assert receipts[0] == first
        assert len(receipts) == (2 if action=="CONFIRM_NEW" else 1)
    with IsolatedExportStaging._attach_recovery_fixture(locator) as again:
        assert again.prior_observation().files == (result.candidate.expected if action=="CONFIRM_NEW" else first.files)
        abandoned = next(again._root.glob("publication-*.abandoned-*"))
        abandoned.write_bytes(b"corrupt")
        with pytest.raises(ValueError,match="abandoned"):
            again.retained_publication_receipts()
