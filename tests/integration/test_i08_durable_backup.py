"""Independent disk backup and nonmutating restore preview fixtures."""
import sys
from dataclasses import replace
from uuid import uuid4
import pytest

from dd_viewer.backend.workspace.durable_coordination import NativeFixtureCoordinator
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.transaction import CurrentPointer, JournalEntry, JournalState as S, CommitPlan
from dd_viewer.shared.models.workspace import WorkspaceFile, WorkspaceRef, WorkspaceSnapshot, WorkspaceDraft, files_fingerprint

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="native Windows coordination")


def prepared(previous=None, content=b"one"):
    uid = previous.ref.workspace_id if previous else uuid4()
    rev = previous.ref.revision + 1 if previous else 0
    tx = uuid4()
    snap = WorkspaceSnapshot(WorkspaceRef(uid, rev), rev - 1 if rev else None,
                             tx, (WorkspaceFile(uuid4(), "fixture.bin", content),))
    pointer = CurrentPointer(snap.ref, tx, snap.fingerprint)
    plan = CommitPlan(uuid4(), tx, uid, previous, rev, Fingerprint("a" * 64),
                      pointer, 1, "synthetic")
    return JournalEntry(plan, S.PREPARED, uuid4()), snap


def draft(snap):
    return WorkspaceDraft(snap.ref.workspace_id, snap.ref, files_fingerprint(snap.files),
                          1, snap.files)


def test_physical_backup_reopen_restore_and_manual_protection():
    with NativeFixtureCoordinator() as coord:
        j, s = prepared()
        first = coord.publish_fixture(j, s)
        with pytest.raises(PermissionError):
            coord.create_backup_fixture(s.ref, confirm=lambda *_: False)
        assert coord.create_backup_fixture(s.ref, confirm=lambda *_: True) == s.ref
        assert coord.protect_backup_fixture(s.ref, confirm=lambda *_: True) == s.ref
        before = coord._vault.path.read_bytes()
        new, n = prepared(first.committed, b"two")
        coord.publish_fixture(new, n)
        pointer = coord._disk._path("current").read_bytes()
        with NativeFixtureCoordinator._attach_fixture(coord._fixture_locator()) as reopened:
            assert reopened.list_backups_fixture()[0][2] is True
            restored = reopened.preview_restore_fixture(draft(n), backup_ref=s.ref)
            assert restored.result.files == s.files
            assert restored.result.base_ref == n.ref and restored.result.dirty
            assert restored.expected_current == n.ref
            assert reopened.checkpoint_retention()["protected_revisions"] == (0, 1)
        assert coord._vault.path.read_bytes() == before
        assert coord._disk._path("current").read_bytes() == pointer


def test_dirty_draft_requires_exact_recovery_copy_and_reopens():
    with NativeFixtureCoordinator() as coord:
        j, s = prepared()
        first = coord.publish_fixture(j, s)
        coord.create_backup_fixture(s.ref, confirm=lambda *_: True)
        new, n = prepared(first.committed, b"two")
        coord.publish_fixture(new, n)
        clean = draft(n)
        dirty = replace(clean, files=(WorkspaceFile(uuid4(), "fixture.bin", b"unsaved"),))
        with pytest.raises(ValueError, match="protect current"):
            coord.preview_restore_fixture(dirty, backup_ref=s.ref)
        record = coord.capture_recovery_fixture(dirty, confirm=lambda *_: True)
        with NativeFixtureCoordinator._attach_fixture(coord._fixture_locator()) as reopened:
            assert reopened.capture_recovery_fixture(dirty, confirm=lambda *_: True) == record
            assert reopened.preview_restore_fixture(dirty, backup_ref=s.ref).result.files == s.files
            assert reopened.preview_restore_fixture(clean, recovery_id=record.recovery_id).result.files == dirty.files
        assert coord._disk._observed_current()[0].ref == n.ref


@pytest.mark.parametrize("variant", ["missing", "corrupt"])
def test_vault_failure_does_not_reinitialize(variant):
    with NativeFixtureCoordinator() as coord:
        j, s = prepared()
        first = coord.publish_fixture(j, s)
        coord.create_backup_fixture(s.ref, confirm=lambda *_: True)
        if variant == "missing":
            coord._vault.path.unlink()
        else:
            coord._vault.path.write_bytes(b"corrupt")
        new, n = prepared(first.committed)
        with pytest.raises((ValueError, OSError)):
            coord.publish_fixture(new, n)
        assert not coord._disk._path("journal", new.plan.transaction_id).exists()


def test_snapshot_lock_anchor_replacement_denied():
    with NativeFixtureCoordinator() as coord:
        j, s = prepared()
        coord.publish_fixture(j, s)
        from pathlib import Path
        slot = Path(coord._root.path) / coord._slot_name(0)
        slot.rename(slot.with_suffix(".old"))
        slot.write_bytes(b"\x00")
        from dd_viewer.backend.workspace.windows_path_guard import PathSafetyError
        with pytest.raises(PathSafetyError, match="path_observation_changed"):
            with coord.reader(s.ref.workspace_id):
                pytest.fail("replaced lease anchor accepted")

def test_restore_apply_rechecks_preview_and_commits_only_as_new_revision():
    with NativeFixtureCoordinator() as coord:
        j, old = prepared()
        first = coord.publish_fixture(j, old)
        coord.create_backup_fixture(old.ref, confirm=lambda *_: True)
        j2, current = prepared(first.committed, b"current")
        second = coord.publish_fixture(j2, current)
        clean = draft(current)
        preview = coord.preview_restore_fixture(clean, backup_ref=old.ref)
        pointer = coord._disk._path("current").read_bytes()
        with pytest.raises(PermissionError):
            coord.apply_restore_fixture(clean, preview, backup_ref=old.ref, confirm=lambda _: False)
        with pytest.raises(ValueError, match="preview changed"):
            coord.apply_restore_fixture(replace(clean, generation=2), preview,
                                        backup_ref=old.ref, confirm=lambda _: True)
        result = coord.apply_restore_fixture(clean, preview, backup_ref=old.ref, confirm=lambda _: True)
        assert result == preview.result and result.dirty
        assert coord._disk._path("current").read_bytes() == pointer
        # Separate synthetic commit, not a hidden effect of restore application.
        j3, candidate = prepared(second.committed)
        candidate = replace(candidate, files=result.files)
        proposed = CurrentPointer(candidate.ref, candidate.transaction_id, candidate.fingerprint)
        j3 = replace(j3, plan=replace(j3.plan, proposed=proposed,
                     generation=result.generation, draft_fingerprint=result.fingerprint))
        saved = coord.publish_fixture(j3, candidate)
        assert saved.committed.ref.revision == 2
        with coord.reader(old.ref.workspace_id) as lease:
            assert coord.read(lease).files == old.files
        with coord.reader(old.ref.workspace_id, ref=current.ref) as lease:
            assert coord.read(lease) == current

def test_configured_automatic_backup_materializes_prior_revision_and_reopens():
    from dd_viewer.shared.models.recovery import BackupPolicy
    policy = BackupPolicy(True, 5)
    with NativeFixtureCoordinator() as coord:
        coord.checkpoint_retention(policy)
        j, s = prepared()
        first = coord.publish_with_backup_fixture(j, s, expected_policy=policy,
                                                  confirm=lambda *_: True)
        assert first.receipt.saved and first.backup_state == "NO_TARGETS"
        new, n = prepared(first.receipt.committed, b"two")
        with NativeFixtureCoordinator._attach_fixture(coord._fixture_locator()) as reopened:
            result = reopened.publish_with_backup_fixture(new, n, expected_policy=policy,
                                                          confirm=lambda *_: True)
            assert result.receipt.saved and result.backup_state == "COMPLETE"
            assert result.selected_revisions == (0,) and result.copied_revisions == (0,)
            assert reopened.preview_restore_fixture(draft(n), backup_ref=s.ref).result.files == s.files
            raw = reopened._vault.path.read_bytes()
            replay = reopened.retry_automatic_backup_fixture(result.receipt, expected_policy=policy,
                                                             confirm=lambda *_: True)
            assert replay.backup_state == "COMPLETE" and replay.copied_revisions == ()
            assert reopened._vault.path.read_bytes() == raw


def test_backup_failure_keeps_saved_receipt_and_exact_retry_does_not_republish():
    from dd_viewer.shared.models.recovery import BackupPolicy
    policy = BackupPolicy(True, 5)
    with NativeFixtureCoordinator() as coord:
        coord.checkpoint_retention(policy)
        j, s = prepared()
        first = coord.publish_fixture(j, s)
        new, n = prepared(first.committed, b"two")
        def fail(point):
            assert point == "backup:before_materialize"
            raise OSError("injected backup failure")
        result = coord.publish_with_backup_fixture(new, n, expected_policy=policy,
                  confirm=lambda *_: True, backup_checkpoint=fail)
        assert result.receipt.saved and result.backup_state == "FAILED"
        assert result.error_code == "BACKUP_REVIEW_REQUIRED"
        assert coord.list_backups_fixture() == ()
        assert coord.retained_receipt_fixture(new.plan.transaction_id) == result.receipt
        pointer = coord._disk._path("current").read_bytes()
        journal = coord._disk._path("journal", new.plan.transaction_id).read_bytes()
        with pytest.raises(ValueError, match="exact current"):
            coord.retry_automatic_backup_fixture(first, expected_policy=policy, confirm=lambda *_: True)
        with pytest.raises(PermissionError):
            coord.retry_automatic_backup_fixture(result.receipt, expected_policy=policy, confirm=lambda *_: False)
        done = coord.retry_automatic_backup_fixture(result.receipt, expected_policy=policy,
                                                     confirm=lambda *_: True)
        assert done.copied_revisions == (0,) and done.receipt == result.receipt
        assert coord._disk._path("current").read_bytes() == pointer
        assert coord._disk._path("journal", new.plan.transaction_id).read_bytes() == journal


def test_disabled_policy_and_changed_policy_do_not_copy_or_authorize():
    from dd_viewer.shared.models.recovery import BackupPolicy
    disabled = BackupPolicy(False, 10)
    with NativeFixtureCoordinator() as coord:
        j, s = prepared()
        first = coord.publish_with_backup_fixture(j, s, expected_policy=disabled, confirm=lambda *_: True)
        assert first.receipt.saved and first.backup_state == "DISABLED"
        new, n = prepared(first.receipt.committed)
        with pytest.raises(ValueError, match="configured backup policy"):
            coord.publish_with_backup_fixture(new, n, expected_policy=BackupPolicy(True, 10),
                                               confirm=lambda *_: True)
        with pytest.raises(PermissionError):
            coord.publish_with_backup_fixture(new, n, expected_policy=disabled, confirm=lambda *_: False)
        assert not coord._disk._path("journal", new.plan.transaction_id).exists()
        second = coord.publish_with_backup_fixture(new, n, expected_policy=disabled, confirm=lambda *_: True)
        assert second.backup_state == "DISABLED" and coord.list_backups_fixture() == ()


def test_unprotect_removes_only_manual_flag_and_retains_recovery_and_bytes():
    with NativeFixtureCoordinator() as coord:
        j, s = prepared()
        first = coord.publish_fixture(j, s)
        coord.create_backup_fixture(s.ref, confirm=lambda *_: True)
        coord.protect_backup_fixture(s.ref, confirm=lambda *_: True)
        dirty = replace(draft(s), files=(WorkspaceFile(uuid4(), "fixture.bin", b"dirty"),))
        recovery = coord.capture_recovery_fixture(dirty, confirm=lambda *_: True)
        new, n = prepared(first.committed)
        coord.publish_fixture(new, n)
        with pytest.raises(PermissionError):
            coord.unprotect_backup_fixture(s.ref, confirm=lambda *_: False)
        assert coord.unprotect_backup_fixture(s.ref, confirm=lambda *_: True) == s.ref
        assert coord.list_backups_fixture() == (
            ("backup", str(j.plan.transaction_id), False),
            ("recovery", str(recovery.recovery_id), True))
        assert coord.preview_restore_fixture(draft(n), backup_ref=s.ref).result.files == s.files
        assert coord.preview_restore_fixture(draft(n), recovery_id=recovery.recovery_id).stale_base
        assert 0 in coord.checkpoint_retention()["protected_revisions"]


@pytest.mark.parametrize("kind,point",[
    ("backup","empty"),("backup","partial"),("backup","staged"),
    ("retention","empty"),("retention","partial"),("retention","staged")])
def test_auxiliary_torn_stage_preserved_without_publishing(kind,point):
    from dd_viewer.shared.models.recovery import BackupPolicy
    with NativeFixtureCoordinator() as coord:
        j,s = prepared()
        receipt = coord.publish_fixture(j,s)
        prior = (coord._vault.path.read_bytes(),coord._retention.path.read_bytes())
        locator = coord._fixture_locator()
        def fail(label):
            if label==kind+":"+point:
                raise OSError("interrupted auxiliary write")
        target = coord._vault if kind=="backup" else coord._retention
        target._checkpoint = fail
        with pytest.raises(OSError,match="interrupted auxiliary"):
            if kind=="backup":
                coord.create_backup_fixture(s.ref,confirm=lambda *_:True)
            else:
                coord.checkpoint_retention(BackupPolicy(True,5))
        with NativeFixtureCoordinator._attach_fixture(locator) as again:
            with pytest.raises(ValueError,match="unresolved"):
                again.list_backups_fixture()
            evidence = again.inspect_aux_recovery_fixture()
            assert evidence[0]==kind
            stage = target.root / evidence[1][0]
            assert (evidence[1][1]==0)==(point=="empty")
            with pytest.raises(PermissionError):
                again.preserve_aux_recovery_fixture(evidence,confirm=lambda _:False)
            def mutate(_):
                stage.write_bytes(b"changed")
                return True
            with pytest.raises(ValueError,match="changed"):
                again.preserve_aux_recovery_fixture(evidence,confirm=mutate)
            evidence = again.inspect_aux_recovery_fixture()
            again.preserve_aux_recovery_fixture(evidence,confirm=lambda _:True)
            assert not stage.exists()
            assert (again._vault.path.read_bytes(),again._retention.path.read_bytes())==prior
            assert again.retained_receipt_fixture(j.plan.transaction_id)==receipt
            assert again.list_backups_fixture()==()
            with again.reader(s.ref.workspace_id) as lease:
                assert again.read(lease)==s
        with NativeFixtureCoordinator._attach_fixture(locator) as reopened:
            if kind=="backup":
                assert reopened.create_backup_fixture(s.ref,confirm=lambda *_:True)==s.ref
            else:
                assert reopened.checkpoint_retention(BackupPolicy(True,5))["protected_revisions"]==(0,)
            abandoned = next(target.root.glob("abandoned-*"))
            abandoned.write_bytes(b"corrupt")
            with pytest.raises(ValueError,match="abandoned"):
                reopened.list_backups_fixture()


@pytest.mark.parametrize("kind",["backup","retention"])
def test_auxiliary_recovery_rejects_damaged_published_prior(kind):
    with NativeFixtureCoordinator() as coord:
        j,s = prepared()
        coord.publish_fixture(j,s)
        root = coord._vault.root
        (root / f"{kind}-{uuid4()}.tmp").write_bytes(b"partial")
        (coord._vault.path if kind=="backup" else coord._retention.path).write_bytes(b"corrupt")
        with pytest.raises((OSError,ValueError)):
            coord.inspect_aux_recovery_fixture()
        assert tuple(root.glob("*.tmp"))


def _aux_crash(locator,kind,ready,release,ref):
    import os
    with NativeFixtureCoordinator._attach_fixture(locator) as coord:
        target = coord._vault if kind=="backup" else coord._retention
        def fail(label):
            if label==kind+":partial":
                ready.set()
                if not release.wait(30):
                    raise RuntimeError("auxiliary writer timeout")
                os._exit(79)
        target._checkpoint = fail
        if kind=="backup":
            coord.create_backup_fixture(ref,confirm=lambda *_:True)
        else:
            from dd_viewer.shared.models.recovery import BackupPolicy
            coord.checkpoint_retention(BackupPolicy(True,5))
    os._exit(80)


@pytest.mark.parametrize("kind",["backup","retention"])
def test_auxiliary_process_exit_releases_lock_and_preserves_old_state(kind):
    import multiprocessing as mp
    from dd_viewer.backend.workspace.windows_path_guard import PathSafetyError
    from test_i08_durable_coordination import _finish
    with NativeFixtureCoordinator() as coord:
        j,s = prepared()
        receipt = coord.publish_fixture(j,s)
        before = (coord._vault.path.read_bytes(),coord._retention.path.read_bytes())
        locator = coord._fixture_locator()
        ctx = mp.get_context("spawn")
        ready,release = ctx.Event(),ctx.Event()
        proc = ctx.Process(target=_aux_crash,args=(locator,kind,ready,release,s.ref))
        proc.start()
        try:
            assert ready.wait(30)
            with NativeFixtureCoordinator._attach_fixture(locator) as again:
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    again.inspect_aux_recovery_fixture()
        finally:
            _finish(proc,release,79)
        with NativeFixtureCoordinator._attach_fixture(locator) as again:
            with coord._native(exclusive=False,aux_recovery=True):
                evidence = again.inspect_aux_recovery_fixture()
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    again.preserve_aux_recovery_fixture(evidence,confirm=lambda _:True)
            again.preserve_aux_recovery_fixture(evidence,confirm=lambda _:True)
            assert (again._vault.path.read_bytes(),again._retention.path.read_bytes())==before
            assert again.retained_receipt_fixture(j.plan.transaction_id)==receipt
            with again.reader(s.ref.workspace_id) as lease:
                assert again.read(lease)==s
