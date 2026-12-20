"""Actual Windows owner-scoped coordination; synthetic application data only."""
from dataclasses import replace
import multiprocessing as mp
import os
from pathlib import Path
import sys
from threading import Event, Thread

import pytest

from dd_viewer.backend.settings.preferences_coordination import NativePreferencesCoordinator
from dd_viewer.backend.workspace.windows_path_guard import PathSafetyError
from dd_viewer.shared.models.preferences import SettingsSnapshot

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows native coordination")


def _writer(locator, ready, release, crash):
    with NativePreferencesCoordinator._attach_fixture(locator) as coord:
        prior = coord.settings()
        def checkpoint(point):
            if point == "preferences:after_backup":
                ready.set()
                if not release.wait(30):
                    raise RuntimeError("writer timeout")
                if crash:
                    os._exit(79)
        coord.replace_fixture("settings", prior, replace(prior, revision=1, theme="light"),
                              checkpoint=checkpoint)


def _recover(locator, ready, release, crash):
    with NativePreferencesCoordinator._attach_fixture(locator) as coord:
        def checkpoint(point):
            if point == "recovery:after_intent":
                ready.set()
                if not release.wait(30):
                    raise RuntimeError("recovery timeout")
                if crash:
                    os._exit(81)
        assert coord.reconcile_fixture("settings", confirm=lambda _: True,
                                      checkpoint=checkpoint).state == "ABORTED"


def _reader(locator, ready, release):
    with NativePreferencesCoordinator._attach_fixture(locator) as coord:
        with coord._native("settings", exclusive=False):
            ready.set()
            if not release.wait(30):
                raise RuntimeError("reader timeout")


def _finish(proc, release, expected):
    release.set()
    proc.join(40)
    try:
        assert not proc.is_alive()
        assert proc.exitcode == expected
    finally:
        if proc.is_alive():
            proc.kill()
            proc.join(5)
        proc.close()


@pytest.mark.parametrize("crash", [False, True])
def test_same_owner_writer_blocks_read_write_recovery_but_other_owner_progresses(crash):
    with NativePreferencesCoordinator(SettingsSnapshot()) as coord:
        prior = coord.settings()
        ctx = mp.get_context("spawn")
        ready, release = ctx.Event(), ctx.Event()
        proc = ctx.Process(target=_writer, args=(coord._fixture_locator(), ready, release, crash))
        proc.start()
        try:
            assert ready.wait(30)
            for call in (coord.settings, lambda: coord.inspect_recovery_fixture("settings"),
                         lambda: coord.replace_settings(prior, replace(prior, revision=1, theme="system")),
                         lambda: coord.reconcile_fixture("settings", confirm=lambda _: True)):
                with pytest.raises(PathSafetyError, match="coordination_busy"):
                    call()
            fav = coord.favorites()
            coord.replace_favorites(fav, replace(fav, revision=1))
            assert coord.favorites().revision == 1
            assert coord.build_library().revision == 0
        finally:
            _finish(proc, release, 79 if crash else 0)
        if crash:
            assert coord.inspect_recovery_fixture("settings")[0] == "ABORT_OLD_INTACT"
            assert coord.reconcile_fixture("settings", confirm=lambda _: True).state == "ABORTED"
            assert coord.settings() == prior
        else:
            assert coord.settings().revision == 1
            with pytest.raises(ValueError, match="stale"):
                coord.replace_settings(prior, replace(prior, revision=1, theme="system"))
        assert coord.favorites().revision == 1


@pytest.mark.parametrize("crash", [False, True])
def test_recovery_excludes_second_recovery_and_releases_on_exit(crash):
    with NativePreferencesCoordinator(SettingsSnapshot()) as coord:
        prior = coord.settings()
        def interrupt(point):
            if point == "preferences:after_backup":
                raise OSError("interrupted")
        with pytest.raises(OSError):
            coord.replace_fixture("settings", prior, replace(prior, revision=1, theme="light"),
                                  checkpoint=interrupt)
        ctx = mp.get_context("spawn")
        ready, release = ctx.Event(), ctx.Event()
        proc = ctx.Process(target=_recover, args=(coord._fixture_locator(), ready, release, crash))
        proc.start()
        try:
            assert ready.wait(30)
            with pytest.raises(PathSafetyError, match="coordination_busy"):
                coord.reconcile_fixture("settings", confirm=lambda _: True)
            with pytest.raises(PathSafetyError, match="coordination_busy"):
                coord.retained_receipts_fixture("settings")
            assert coord.favorites().revision == 0
        finally:
            _finish(proc, release, 81 if crash else 0)
        if crash:
            assert coord.reconcile_fixture("settings", confirm=lambda _: True).state == "ABORTED"
        assert coord.settings() == prior
        assert len(coord.retained_receipts_fixture("settings")) == 1


def test_shared_reader_permits_read_blocks_write_only_same_owner():
    with NativePreferencesCoordinator(SettingsSnapshot()) as coord:
        prior = coord.settings()
        ctx = mp.get_context("spawn")
        ready, release = ctx.Event(), ctx.Event()
        proc = ctx.Process(target=_reader, args=(coord._fixture_locator(), ready, release))
        proc.start()
        try:
            assert ready.wait(30)
            assert coord.settings() == prior
            with pytest.raises(PathSafetyError, match="coordination_busy"):
                coord.replace_settings(prior, replace(prior, revision=1, theme="light"))
            fav = coord.favorites()
            coord.replace_favorites(fav, replace(fav, revision=1))
        finally:
            _finish(proc, release, 0)
        coord.replace_settings(prior, replace(prior, revision=1, theme="light"))
        assert coord.settings().revision == coord.favorites().revision == 1


def test_local_owner_gates_are_independent():
    with NativePreferencesCoordinator(SettingsSnapshot()) as coord:
        prior = coord.settings()
        ready, release = Event(), Event()
        errors = []
        def writer():
            try:
                def checkpoint(point):
                    if point == "preferences:after_backup":
                        ready.set()
                        if not release.wait(20):
                            raise RuntimeError("local writer timeout")
                coord.replace_fixture("settings", prior, replace(prior, revision=1, theme="light"),
                                      checkpoint=checkpoint)
            except BaseException as exc:
                errors.append(exc)
        thread = Thread(target=writer)
        thread.start()
        try:
            assert ready.wait(20)
            with pytest.raises(RuntimeError, match="local preference owner busy"):
                coord.settings()
            fav = coord.favorites()
            coord.replace_favorites(fav, replace(fav, revision=1))
        finally:
            release.set()
            thread.join(25)
        assert not thread.is_alive() and not errors
        assert coord.settings().revision == coord.favorites().revision == 1


def test_replaced_anchor_does_not_redirect_lock_or_block_other_owner():
    with NativePreferencesCoordinator(SettingsSnapshot()) as coord:
        anchor = Path(coord._root.path) / "settings.bin"
        old = anchor.with_suffix(".old")
        anchor.rename(old)
        anchor.write_bytes(b"\x00")
        try:
            with pytest.raises(PathSafetyError, match="path_observation_changed"):
                coord.settings()
            assert coord.favorites().revision == 0
        finally:
            anchor.unlink()
            old.rename(anchor)


def test_attachment_service_roundtrip_and_session_history_not_restored():
    from dd_viewer.backend.services.common.settings import SettingsService
    from dd_viewer.shared.models.preferences import SettingsPatch
    with NativePreferencesCoordinator(SettingsSnapshot()) as coord:
        service = SettingsService(coord)
        assert service.apply(SettingsPatch(0, (("theme", "light"),))).data.revision == 1
        service.remember_search("session only")
        with NativePreferencesCoordinator._attach_fixture(coord._fixture_locator()) as attached:
            assert attached.settings() == coord.settings()
            assert attached.history() == ()
            assert len(attached.retained_receipts_fixture("settings")) == 1
            prior = attached.settings()
            attached.replace_settings(prior, replace(prior, revision=2, theme="system"))
        assert coord.settings().revision == 2
        assert coord.history() == ("session only",)

def test_new_owners_share_existing_native_protocol_without_cross_owner_block():
    from uuid import uuid4
    from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
    from dd_viewer.shared.models.source_scope import SourceScope
    from dd_viewer.shared.models.comic_library import ComicDraft, ComicPage, ComicOrigin
    from dd_viewer.shared.models.identity import RecordRef
    from dd_viewer.backend.services.common.settings import SettingsService
    with NativePreferencesCoordinator(SettingsSnapshot()) as coord:
        ref = RecordRef("hero_class", uuid4(), "alpha", SourceType.LOCAL_MOD, uuid4(), record_revision=1)
        draft = ComicDraft(ref, ComicOrigin.PUBLISHER_OFFICIAL, (ComicPage(b"synthetic"),),
                          publisher_url="https://example.invalid/provenance")
        root_ref = uuid4()
        scope = SourceScope(SourceRef(uuid4(), SourceType.LOCAL_MOD, root_ref, 0, SourceStatus.CANDIDATE),
                            coord._raw[0] / "fixture-sources" / str(root_ref))
        with NativePreferencesCoordinator._attach_fixture(coord._fixture_locator()) as attached:
            with coord._native("registration", exclusive=True):
                with pytest.raises(PathSafetyError, match="coordination_busy"):
                    attached.registration_repository_fixture().snapshot()
                result = SettingsService(attached).stage_comic(draft, expected_revision=0, confirmed=True)
                assert result.data.status == "STAGED_UNVERIFIED" and not result.data.display_allowed
            with coord._native("comic_library", exclusive=True):
                with pytest.raises(PathSafetyError, match="coordination_busy"):
                    attached.comic_library()
                attached.registration_repository_fixture().replace((), (scope,))
            assert coord.registration_repository_fixture().snapshot().scopes == (scope,)
            assert coord.comic_library().records[0].draft == draft
            assert coord.settings().revision == 0

def test_migration_and_retention_use_same_owner_native_gate():
    from dd_viewer.shared.models.recovery import BackupPolicy
    from dd_viewer.backend.settings.preferences_codec import preference_schema
    with NativePreferencesCoordinator(SettingsSnapshot()) as coord:
        prior = coord.settings()
        coord.replace_settings(prior, replace(prior,revision=1,theme="light"))
        preview = coord.preview_migration_fixture("settings")
        with NativePreferencesCoordinator._attach_fixture(coord._fixture_locator()) as attached:
            with coord._native("settings",exclusive=False):
                assert attached.preview_migration_fixture("settings") == preview
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    attached.apply_migration_fixture("settings",preview,confirm=lambda _:True)
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    attached.checkpoint_retention_fixture("settings",BackupPolicy(),confirm=lambda _:True)
                fav = attached.favorites()
                attached.replace_favorites(fav,replace(fav,revision=1))
            assert attached.apply_migration_fixture("settings",preview,confirm=lambda _:True).revision == 2
            status = attached.checkpoint_retention_fixture("settings",BackupPolicy(True,5),confirm=lambda _:True)
            assert status["selected_revisions"] == (0,1) and not status["deletion_allowed"]
        assert coord.settings().theme == "light"
        assert coord.settings().revision == 2 and coord.favorites().revision == 1
        assert coord.retention_status_fixture("settings") == status
        assert preference_schema("settings",(coord._raw[0]/"settings.json").read_bytes()) == 2


def _journal_crash(locator,ready,release,phase):
    from dd_viewer.backend.settings.durable_preferences import IsolatedPreferencesStorage
    def interrupt(self, point):
        if point == "journal:partial:"+phase:
            ready.set()
            if not release.wait(30):
                raise RuntimeError("journal writer timeout")
            os._exit(79)
    IsolatedPreferencesStorage._journal_checkpoint = interrupt
    with NativePreferencesCoordinator._attach_fixture(locator) as coord:
        prior = coord.settings()
        coord.replace_fixture("settings",prior,replace(prior,revision=1,theme="light"))
    os._exit(80)


@pytest.mark.parametrize("phase,expected",[("PREPARING","CURRENT"),("COMMITTED","CONFIRM_NEW")])
def test_process_exit_during_preference_journal_stage(phase,expected):
    with NativePreferencesCoordinator(SettingsSnapshot()) as coord:
        locator = coord._fixture_locator()
        ctx = mp.get_context("spawn")
        ready,release = ctx.Event(),ctx.Event()
        proc = ctx.Process(target=_journal_crash,args=(locator,ready,release,phase))
        proc.start()
        try:
            assert ready.wait(30)
            with NativePreferencesCoordinator._attach_fixture(locator) as again:
                assert again.favorites().revision == 0
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    again.inspect_journal_recovery_fixture("settings")
        finally:
            _finish(proc,release,79)
        with NativePreferencesCoordinator._attach_fixture(locator) as again:
            evidence = again.inspect_journal_recovery_fixture("settings")
            with coord._native("settings",exclusive=False):
                assert again.inspect_journal_recovery_fixture("settings") == evidence
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    again.reconcile_journal_fixture("settings",evidence,confirm=lambda _:True)
            again.reconcile_journal_fixture("settings",evidence,confirm=lambda _:True)
            assert again.inspect_recovery_fixture("settings")[0] == expected
            if expected != "CURRENT":
                again.reconcile_fixture("settings",confirm=lambda _:True)
            assert again.settings().revision == int(expected=="CONFIRM_NEW")
        assert coord.settings().revision == int(expected=="CONFIRM_NEW")
