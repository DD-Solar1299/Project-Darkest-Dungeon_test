"""Native I09 integration tests; never writes game/mod paths."""
import multiprocessing as mp
import os
from pathlib import Path
import shutil
import sys

import pytest

from dd_viewer.backend.services.common.export_coordination import NativeExportCoordinator
from dd_viewer.backend.workspace.windows_path_guard import PathSafetyError
from test_export_staging import scenario, _replacement, _package_preview, _publication_proposal

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows native coordination")


def _writer(pipe, ready, release, crash):
    generator = scenario.__wrapped__()
    try:
        staging, _, result, proposal, approval = _replacement(next(generator))
        with NativeExportCoordinator(staging) as coord:
            pipe.send(coord._fixture_locator())
            pipe.close()
            def checkpoint(point):
                if point == "publication:after_old_move":
                    ready.set()
                    if not release.wait(30):
                        raise RuntimeError("writer timeout")
                    if crash:
                        os._exit(79)
            coord.publish_package_fixture(result, proposal, approval=approval,
                                          confirm=lambda *_: True, checkpoint=checkpoint)
            # Keep the private fixture for the supervising parent.
            os._exit(0)
    finally:
        generator.close()


def _recovery_worker(locator, ready, release, crash):
    with NativeExportCoordinator._attach_fixture(locator) as coord:
        def checkpoint(point):
            if point == "recovery:after_intent":
                ready.set()
                if not release.wait(30):
                    raise RuntimeError("recovery timeout")
                if crash:
                    os._exit(81)
        assert coord.reconcile_publication_fixture(confirm=lambda _: True,
                                                  checkpoint=checkpoint) == "ABORTED"


def _reader(locator, ready, release):
    with NativeExportCoordinator._attach_fixture(locator) as coord:
        with coord._native(exclusive=False):
            ready.set()
            if not release.wait(30):
                raise RuntimeError("reader timeout")


def _finish(process, release, expected):
    release.set()
    process.join(40)
    try:
        assert not process.is_alive()
        assert process.exitcode == expected
    finally:
        if process.is_alive():
            process.kill()
            process.join(5)
        process.close()


def _cleanup(locator):
    if locator is not None:
        raw, lock, sentinel, _, _ = locator
        for path in (raw[0], Path(lock.path), Path(sentinel[0].path)):
            if path.exists():
                shutil.rmtree(path)


@pytest.mark.parametrize("crash", [False, True])
def test_writer_excludes_recovery_and_inspection_then_exit_releases_lock(crash):
    ctx = mp.get_context("spawn")
    parent, child = ctx.Pipe(duplex=False)
    ready, release = ctx.Event(), ctx.Event()
    process = ctx.Process(target=_writer, args=(child, ready, release, crash))
    locator = None
    process.start()
    child.close()
    try:
        assert parent.poll(30)
        locator = parent.recv()
        assert ready.wait(30)
        with NativeExportCoordinator._attach_fixture(locator) as contender:
            for method in (contender.inspect_recovery_fixture,
                           contender.retained_publication_receipts,
                           lambda: contender.reconcile_publication_fixture(confirm=lambda _: True)):
                with pytest.raises(PathSafetyError, match="coordination_busy"):
                    method()
            # Same native gate used by a competing publication owner.
            with pytest.raises(PathSafetyError, match="coordination_busy"):
                with contender._native(exclusive=True):
                    pytest.fail("second writer entered")
            with pytest.raises(PermissionError):
                contender.publish_package_fixture(None, None, approval=None, confirm=lambda *_: True)
    finally:
        parent.close()
        try:
            _finish(process, release, 79 if crash else 0)
        except BaseException:
            _cleanup(locator)
            raise
    try:
        with NativeExportCoordinator._attach_fixture(locator) as reopened:
            assert reopened.inspect_recovery_fixture()[0] == ("RESTORE_OLD" if crash else "CONFIRMED")
            if crash:
                assert reopened.reconcile_publication_fixture(confirm=lambda _: True) == "ABORTED"
            assert len(reopened.retained_publication_receipts()) == (1 if crash else 2)
    finally:
        _cleanup(locator)


@pytest.mark.parametrize("crash", [False, True])
def test_two_recovery_processes_cannot_restore_same_destination(scenario, crash):
    staging, first, result, proposal, approval = _replacement(scenario)
    with NativeExportCoordinator(staging) as coord:
        def interrupt(point):
            if point == "publication:after_old_move":
                raise OSError("interrupted")
        with pytest.raises(OSError):
            coord.publish_package_fixture(result, proposal, approval=approval,
                                          confirm=lambda *_: True, checkpoint=interrupt)
        locator = coord._fixture_locator()
        ctx = mp.get_context("spawn")
        ready, release = ctx.Event(), ctx.Event()
        proc = ctx.Process(target=_recovery_worker, args=(locator, ready, release, crash))
        proc.start()
        try:
            assert ready.wait(30)
            with NativeExportCoordinator._attach_fixture(locator) as contender:
                with pytest.raises(PathSafetyError, match="coordination_busy"):
                    contender.reconcile_publication_fixture(confirm=lambda _: True)
                with pytest.raises(PathSafetyError, match="coordination_busy"):
                    contender.prior_observation()
        finally:
            _finish(proc, release, 81 if crash else 0)
        with NativeExportCoordinator._attach_fixture(locator) as reopened:
            if crash:
                assert reopened.inspect_recovery_fixture()[0] == "RESTORE_OLD"
                assert reopened.reconcile_publication_fixture(confirm=lambda _: True) == "ABORTED"
            assert reopened.retained_publication_receipts() == (first,)
            assert reopened.prior_observation().files == first.files
        assert coord.prior_observation().files == first.files
        assert coord.retained_publication_receipts() == (first,)


def test_shared_reader_allows_lookup_but_blocks_publication(scenario):
    staging, _, candidate = _package_preview(scenario)
    with NativeExportCoordinator(staging) as coord:
        result = coord.materialize_package_fixture(candidate, confirm=lambda *_: True)
        proposal, approval = _publication_proposal(staging, candidate.proposal)
        ctx = mp.get_context("spawn")
        ready, release = ctx.Event(), ctx.Event()
        proc = ctx.Process(target=_reader, args=(coord._fixture_locator(), ready, release))
        proc.start()
        try:
            assert ready.wait(30)
            assert coord.inspect_recovery_fixture()[0] == "IDLE"
            with pytest.raises(PathSafetyError, match="coordination_busy"):
                coord.publish_package_fixture(result, proposal, approval=approval, confirm=lambda *_: True)
            assert not (staging._root / staging.destination.folder).exists()
        finally:
            _finish(proc, release, 0)
        assert coord.publish_package_fixture(result, proposal, approval=approval,
                                             confirm=lambda *_: True).fixture_status == "PUBLISHED_FIXTURE"


def test_replaced_anchor_rejected_before_recovery(scenario):
    staging, _, _ = _package_preview(scenario)
    # Owner cleanup cannot use a replaced anchor; restore exact original first.
    with NativeExportCoordinator(staging) as coord:
        anchor = Path(coord._root.path) / "destination.bin"
        old = anchor.with_suffix(".old")
        anchor.rename(old)
        anchor.write_bytes(b"\x00")
        try:
            with NativeExportCoordinator._attach_fixture(coord._fixture_locator()) as contender:
                with pytest.raises(PathSafetyError, match="path_observation_changed"):
                    contender.inspect_recovery_fixture()
        finally:
            anchor.unlink()
            old.rename(anchor)

def test_second_owner_cannot_provision_independent_lock(scenario):
    staging, _, _ = _package_preview(scenario)
    with NativeExportCoordinator(staging) as coord:
        with pytest.raises(ValueError, match="already owned"):
            NativeExportCoordinator(staging)
        assert coord.inspect_recovery_fixture()[0] == "IDLE"

@pytest.mark.parametrize("count", [5, 10, 20])
def test_retention_policy_preserves_manual_pins_beyond_count(count):
    from uuid import uuid4
    from dd_viewer.backend.services.common.export_retention import select_backups
    from dd_viewer.shared.models.recovery import BackupPolicy
    ordered = tuple(uuid4() for _ in range(30))
    manual = ordered[:2]
    assert select_backups(ordered, manual, BackupPolicy(True, count)) == manual + ordered[-count:]
    assert select_backups(ordered, manual, BackupPolicy(False, count)) == manual


def test_retention_checkpoint_reopens_and_policy_never_deletes(scenario):
    from dd_viewer.shared.models.recovery import BackupPolicy
    staging, first, result, proposal, approval = _replacement(scenario)
    with NativeExportCoordinator(staging) as coord:
        assert coord.retention_status_fixture()["state"] == "CURRENT"
        receipt = coord.publish_package_fixture(result, proposal, approval=approval, confirm=lambda *_: True)
        assert coord.retention_status_fixture()["state"] == "APPENDED"
        with pytest.raises(PermissionError):
            coord.checkpoint_retention_fixture(BackupPolicy(True, 5), confirm=lambda _: False)
        saved = coord.checkpoint_retention_fixture(BackupPolicy(True, 5), confirm=lambda _: True)
        assert saved["state"] == "CURRENT" and saved["selected_backups"] == (receipt.backup.backup_id,)
        assert not saved["deletion_allowed"]
        with NativeExportCoordinator._attach_fixture(coord._fixture_locator()) as reopened:
            assert reopened.retention_status_fixture() == saved
            pin = reopened.checkpoint_retention_fixture(BackupPolicy(False, 5),
                             manual=(receipt.backup.backup_id,), confirm=lambda _: True)
            assert pin["selected_backups"] == (receipt.backup.backup_id,)
            disabled = reopened.checkpoint_retention_fixture(BackupPolicy(False, 5), confirm=lambda _: True)
            assert disabled["selected_backups"] == ()
            assert disabled["review_only_excess"] == (receipt.backup.backup_id,)
            assert disabled["protected_artifacts"] == saved["protected_artifacts"]
            assert reopened.retained_publication_receipts() == (first, receipt)


@pytest.mark.parametrize("mode", ["missing", "corrupt", "artifact"])
def test_retention_floor_blocks_missing_or_changed_evidence(scenario, mode):
    from dd_viewer.shared.models.recovery import BackupPolicy
    staging, _, result, proposal, approval = _replacement(scenario)
    with NativeExportCoordinator(staging) as coord:
        receipt = coord.publish_package_fixture(result, proposal, approval=approval, confirm=lambda *_: True)
        coord.checkpoint_retention_fixture(BackupPolicy(), confirm=lambda _: True)
        manifest = staging._root / "export-retention.json"
        if mode == "missing":
            manifest.unlink()
        elif mode == "corrupt":
            manifest.write_bytes(b"corrupt")
        else:
            (staging._root / receipt.backup.location.folder / "project.xml").write_bytes(b"changed")
        with pytest.raises((OSError, ValueError)):
            coord.retention_status_fixture()
        with pytest.raises((OSError, ValueError)):
            coord.reconcile_publication_fixture(confirm=lambda _: True)


def test_interrupted_retention_write_retains_old_manifest_and_blocks(scenario):
    from dd_viewer.shared.models.recovery import BackupPolicy
    staging, _, result, proposal, approval = _replacement(scenario)
    with NativeExportCoordinator(staging) as coord:
        coord.publish_package_fixture(result, proposal, approval=approval, confirm=lambda *_: True)
        path = staging._root / "export-retention.json"
        before = path.read_bytes()
        def fail(point):
            assert point == "retention:before_replace"
            raise OSError("interrupted")
        with pytest.raises(OSError):
            coord.checkpoint_retention_fixture(BackupPolicy(), confirm=lambda _: True, checkpoint=fail)
        assert path.read_bytes() == before
        assert tuple(staging._root.glob("export-retention-*.tmp"))
        with pytest.raises(ValueError, match="unfinished retention"):
            coord.retained_publication_receipts()


def _journal_writer(pipe,ready,release,phase):
    generator = scenario.__wrapped__()
    try:
        staging, _, result, proposal, approval = _replacement(next(generator))
        with NativeExportCoordinator(staging) as coord:
            pipe.send(coord._fixture_locator())
            pipe.close()
            def interrupt(point):
                if point == "journal:partial:"+phase:
                    ready.set()
                    if not release.wait(30):
                        raise RuntimeError("journal writer timeout")
                    os._exit(79)
            staging._journal_checkpoint = interrupt
            coord.publish_package_fixture(result,proposal,approval=approval,confirm=lambda *_:True)
            os._exit(80)
    finally:
        generator.close()


@pytest.mark.parametrize("phase,action",[("OLD_RETAINED","RESTORE_OLD"),("CONFIRMED","CONFIRM_NEW")])
def test_process_exit_during_export_journal_stage(phase,action):
    ctx = mp.get_context("spawn")
    parent,child = ctx.Pipe(duplex=False)
    ready,release = ctx.Event(),ctx.Event()
    process = ctx.Process(target=_journal_writer,args=(child,ready,release,phase))
    locator = None
    process.start()
    child.close()
    try:
        assert parent.poll(30)
        locator = parent.recv()
        assert ready.wait(30)
        with NativeExportCoordinator._attach_fixture(locator) as contender:
            with pytest.raises(PathSafetyError,match="coordination_busy"):
                contender.inspect_journal_recovery_fixture()
    finally:
        parent.close()
        try:
            _finish(process,release,79)
        except BaseException:
            _cleanup(locator)
            raise
    try:
        with NativeExportCoordinator._attach_fixture(locator) as reopened:
            with NativeExportCoordinator._attach_fixture(locator) as reader:
                with reader._native(exclusive=False):
                    evidence = reopened.inspect_journal_recovery_fixture()
                    with pytest.raises(PathSafetyError,match="coordination_busy"):
                        reopened.reconcile_journal_fixture(evidence,confirm=lambda _:True)
            reopened.reconcile_journal_fixture(evidence,confirm=lambda _:True)
            assert reopened.inspect_recovery_fixture()[0] == action
            assert reopened.reconcile_publication_fixture(confirm=lambda _:True) == (
                "CONFIRMED" if action=="CONFIRM_NEW" else "ABORTED")
            assert len(reopened.retained_publication_receipts()) == (2 if action=="CONFIRM_NEW" else 1)
    finally:
        _cleanup(locator)
