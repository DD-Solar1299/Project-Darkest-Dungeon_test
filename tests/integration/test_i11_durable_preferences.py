"""I11 private app-only fixture, existing service and codec integration."""
from dataclasses import replace
from uuid import uuid4
import json
import pytest

from dd_viewer.backend.settings.durable_preferences import IsolatedPreferencesStorage
from dd_viewer.backend.settings.preferences_codec import encode_preferences, decode_preferences
from dd_viewer.backend.services.common.settings import SettingsService
from dd_viewer.backend.services.common.favorites import FavoriteService
from dd_viewer.shared.models.preferences import SettingsSnapshot, SettingsPatch, FavoriteTarget, FavoriteKind, Pin
from dd_viewer.shared.models.identity import RecordRef, SourceType
from dd_viewer.shared.models.build_library import BuildDraft, UserHeroMetadata
from dd_viewer.shared.models.hero_build import BuildSelection, StatOverride
from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationDraft, RegisteredRelationKind, RegisteredRelation, RegisteredRelationLibrary


def hero(name="one"):
    return RecordRef("hero_class", uuid4(), name, SourceType.LOCAL_MOD, uuid4(), record_revision=2)


def test_existing_service_roundtrip_keeps_independent_collections_and_language():
    with IsolatedPreferencesStorage(SettingsSnapshot(game_language="koreana")) as store:
        service = SettingsService(store)
        favorites = FavoriteService(store, menu_routes=("home",))
        ref = hero()
        target = FavoriteTarget(FavoriteKind.RECORD, record_ref=ref)
        assert service.apply(SettingsPatch(0, (("theme", "light"),))).data.revision == 1
        assert favorites.add(target, expected_revision=0).data.revision == 1
        assert favorites.set_pin(Pin("hero.list", ref), True, expected_revision=1).data.revision == 2
        assert service.remember_search("session only").data == ("session only",)
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as reopened:
            assert reopened.settings().theme == "light"
            assert reopened.settings().game_language == "koreana"
            assert reopened.settings().ui_language == "english"
            assert reopened.favorites().entries[0].target == target
            assert reopened.favorites().pins == (Pin("hero.list", ref),)
            assert reopened.history() == ()
            assert reopened.build_library().revision == 0
            assert (reopened._root / "settings-backup-0.json").exists()


def test_build_metadata_unresolved_refs_and_registered_relations_roundtrip():
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        service = SettingsService(store)
        ref = hero()
        selection = BuildSelection(3, direct_mode=True, overrides=(StatOverride("Max HP", ("22",)),))
        draft = BuildDraft("Fixture build", ref, selection, 4)
        assert service.save_build(draft, expected_revision=0, confirmed=True).data.revision == 1
        metadata = UserHeroMetadata(ref, primary=("딜러",), tags=("fixture",))
        assert service.save_hero_metadata(metadata, expected_revision=1, confirmed=True).data.revision == 2
        relation = RegisteredRelation(uuid4(), 0, RegisteredRelationDraft(ref, hero("two"),
                      RegisteredRelationKind.USER, "Fixture", "Description", "User evidence"))
        prior = store.registered_relations()
        store.replace_registered_relations(prior, RegisteredRelationLibrary(1, (relation,)))
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as reopened:
            saved = reopened.build_library()
            assert saved == store.build_library() and saved.records[0].draft == draft
            assert saved.records[0].draft.dependency_status == "RECHECK_REQUIRED"
            assert not saved.records[0].execution_allowed
            assert saved.metadata == (metadata,)
            assert reopened.registered_relations().records[0].authority == "USER_REGISTERED_UNVERIFIED"


def test_stale_cas_cannot_overwrite_newer_collection():
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        prior = store.settings()
        updated = replace(prior, revision=1, theme="light")
        store.replace_settings(prior, updated)
        with pytest.raises(ValueError, match="stale"):
            store.replace_settings(prior, replace(prior, revision=1, theme="system"))
        assert store.settings() == updated
        assert store.favorites().revision == 0


@pytest.mark.parametrize("point", ["preferences:after_stage", "preferences:after_backup", "preferences:after_replace"])
def test_interrupted_write_blocks_only_affected_collection(point):
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        prior = store.settings()
        updated = replace(prior, revision=1, theme="light")
        def fail(label):
            if label == point:
                raise OSError("injected")
        with pytest.raises(OSError):
            store.replace_fixture("settings", prior, updated, checkpoint=fail)
        raw = (store._root / "settings.json").read_bytes()
        assert decode_preferences("settings", raw) == (updated if point.endswith("replace") else prior)
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as reopened:
            with pytest.raises(ValueError, match="recovery required"):
                reopened.settings()
            assert reopened.favorites().revision == 0


@pytest.mark.parametrize("mode", ["missing", "corrupt", "backup_missing"])
def test_unreadable_is_not_default_or_empty(mode):
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        prior = store.settings()
        store.replace_settings(prior, replace(prior, revision=1, theme="light"))
        path = store._root / ("settings-backup-0.json" if mode == "backup_missing" else "settings.json")
        if mode == "corrupt":
            path.write_bytes(b"invalid")
        else:
            path.unlink()
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as reopened:
            with pytest.raises((ValueError, OSError)):
                reopened.settings()
            assert reopened.favorites().revision == 0


def test_codec_rejects_wrong_owner_schema_and_authority():
    raw = encode_preferences("settings", SettingsSnapshot())
    with pytest.raises(ValueError):
        decode_preferences("favorites", raw)
    value = json.loads(raw)
    value[0][0] = 2
    with pytest.raises(ValueError):
        decode_preferences("settings", json.dumps(value).encode())
    with pytest.raises(ValueError):
        decode_preferences("settings", raw + b" ")

def _crash_preferences(pipe, point):
    import os
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        pipe.send(store._fixture_locator())
        pipe.close()
        prior = store.settings()
        def crash(label):
            if label == point:
                os._exit(79)
        store.replace_fixture("settings", prior, replace(prior, revision=1, theme="light"),
                              checkpoint=crash)
        os._exit(80)


@pytest.mark.parametrize("point", ["preferences:after_stage", "preferences:after_backup",
                                   "preferences:before_replace", "preferences:after_replace"])
def test_actual_process_restart_and_exact_recovery(point):
    import multiprocessing as mp
    import shutil
    ctx = mp.get_context("spawn")
    parent, child = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_crash_preferences, args=(child, point))
    locator = None
    proc.start()
    child.close()
    try:
        assert parent.poll(30)
        locator = parent.recv()
        proc.join(30)
        assert proc.exitcode == 79
        committed = point.endswith("after_replace")
        with IsolatedPreferencesStorage._attach_fixture(locator) as reopened:
            obs = reopened.inspect_recovery_fixture("settings")
            assert obs[0] == ("CONFIRM_NEW" if committed else "ABORT_OLD_INTACT")
            with pytest.raises(PermissionError):
                reopened.reconcile_fixture("settings", confirm=lambda _: False)
            receipt = reopened.reconcile_fixture("settings", confirm=lambda _: True)
            assert receipt.state == ("COMMITTED" if committed else "ABORTED")
            assert reopened.settings().revision == int(committed)
            assert reopened.favorites().revision == 0
        with IsolatedPreferencesStorage._attach_fixture(locator) as again:
            assert again.retained_receipts_fixture("settings") == (receipt,)
            prior = again.settings()
            again.replace_settings(prior, replace(prior, revision=prior.revision+1, theme="system"))
            assert again.settings().revision == int(committed)+1
    finally:
        parent.close()
        if proc.is_alive():
            proc.kill()
            proc.join(5)
        proc.close()
        if locator is not None:
            shutil.rmtree(locator[0])


@pytest.mark.parametrize("point", ["recovery:after_intent", "recovery:after_retain"])
def test_interrupted_abort_can_resume(point):
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        prior = store.settings()
        def fail(label):
            if label == "preferences:after_backup":
                raise OSError("interrupted save")
        with pytest.raises(OSError):
            store.replace_fixture("settings", prior, replace(prior, revision=1, theme="light"), checkpoint=fail)
        def interrupt(label):
            if label == point:
                raise OSError("interrupted recovery")
        with pytest.raises(OSError):
            store.reconcile_fixture("settings", confirm=lambda _: True, checkpoint=interrupt)
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as again:
            assert again.reconcile_fixture("settings", confirm=lambda _: True).state == "ABORTED"
            assert again.settings() == prior
            assert len(tuple(again._root.glob("settings-aborted-*.json"))) == 2


@pytest.mark.parametrize("mode", ["journal", "backup", "current"])
def test_validly_encoded_but_wrong_evidence_is_not_recovered(mode):
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        prior = store.settings()
        store.replace_settings(prior, replace(prior, revision=1, theme="light"))
        if mode == "journal":
            next(store._root.glob("settings-journal-*-PREPARING.json")).unlink()
        elif mode == "backup":
            (store._root / "settings-backup-0.json").write_bytes(
                encode_preferences("settings", replace(prior, theme="system")))
        else:
            (store._root / "settings.json").write_bytes(
                encode_preferences("settings", replace(prior, revision=1, theme="system")))
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as again:
            with pytest.raises(ValueError):
                again.inspect_recovery_fixture("settings")
            assert again.favorites().revision == 0


def test_recovery_confirmation_cannot_ignore_changed_stage():
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        prior = store.settings()
        def fail(label):
            if label == "preferences:after_stage":
                raise OSError("interrupted save")
        with pytest.raises(OSError):
            store.replace_fixture("settings", prior, replace(prior, revision=1, theme="light"), checkpoint=fail)
        def mutate(_):
            next(store._root.glob("settings-*.tmp")).write_bytes(
                encode_preferences("settings", replace(prior, revision=1, theme="system")))
            return True
        with pytest.raises(ValueError):
            store.reconcile_fixture("settings", confirm=mutate)
        assert decode_preferences("settings", (store._root / "settings.json").read_bytes()) == prior

def _comic(ref, *, mod=False):
    from dd_viewer.shared.models.comic_library import ComicDraft, ComicOrigin, ComicPage
    from dd_viewer.shared.models.file_ref import FileRef
    from dd_viewer.shared.models.identity import Fingerprint
    from hashlib import sha256
    if not mod:
        return ComicDraft(ref, ComicOrigin.PUBLISHER_OFFICIAL,
            (ComicPage(b"synthetic-a"), ComicPage(b"synthetic-b")),
            publisher_url="https://example.invalid/publisher-provenance")
    def source(path, raw):
        return FileRef(path, source=ref.source, source_id=ref.source_id, exists=True,
                       fingerprint=Fingerprint(sha256(raw).hexdigest()))
    folder = f"heroes/{ref.data_id}"
    raw = b"synthetic-mod-page"
    return ComicDraft(ref, ComicOrigin.HERO_MOD_INCLUDED,
        (ComicPage(raw, source(folder+"/page", raw)),),
        hero_info=source(folder+"/"+ref.data_id+".info.darkest", b"synthetic-info"))


def test_comic_staged_bytes_and_provenance_survive_reopen_without_display():
    from dd_viewer.shared.contracts.result import ResultStatus
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        service = SettingsService(store)
        ref = hero()
        one, two = _comic(ref), _comic(ref, mod=True)
        first = service.stage_comic(one, expected_revision=0, confirmed=True)
        assert first.status is ResultStatus.PARTIAL and not first.data.display_allowed
        comic_id = first.data.candidates[0].comic_id
        assert service.stage_comic(two, expected_revision=1, confirmed=True).data.library_revision == 2
        assert service.reorder_comic(ref, comic_id, (1,0), expected_revision=2,
                    expected_comic_revision=0, confirmed=True).data.library_revision == 3
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as reopened:
            saved = reopened.comic_library()
            assert saved.records[0].draft.pages == tuple(reversed(one.pages))
            assert saved.records[1].draft == two
            lookup = SettingsService(reopened).comic_lookup(ref)
            assert lookup.data.status == "STAGED_UNVERIFIED" and not lookup.data.display_allowed
            assert not hasattr(lookup.data.candidates[0], "payload")
            assert SettingsService(reopened).comic_lookup(replace(ref, record_revision=3)).data.status == "HERO_REVISION_MISMATCH"
            removed = SettingsService(reopened).delete_comic(ref, comic_id, expected_revision=3,
                         expected_comic_revision=1, confirmed=True)
            assert removed.data.library_revision == 4
            assert len(reopened.comic_library().records) == 1
            # Logical deletion only: prior revision is explicitly retained.
            old = decode_preferences("comic_library", (reopened._root / "comic_library-backup-3.json").read_bytes())
            assert old == saved


def _scope(store, *, source=None, status=None, external=False):
    from dd_viewer.shared.models.identity import SourceRef, SourceStatus
    from dd_viewer.shared.models.source_scope import SourceScope
    root_id = uuid4()
    ref = SourceRef(uuid4(), source or SourceType.LOCAL_MOD, root_id, 0, status or SourceStatus.CANDIDATE)
    path = store._root / "fixture-sources" / str(root_id) if not external else store._root.parent / "outside-fixture"
    return SourceScope(ref, path, ("skip",), ("synthetic",))


def test_registration_repository_persists_identity_tombstone_and_cas():
    from dd_viewer.backend.settings.registration_fixture import FixtureRegistrationStorage
    from dd_viewer.backend.settings.registration import encode_registration
    from dd_viewer.shared.models.registration import RegistrationSnapshot
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        reg = store.registration_repository_fixture()
        one, two = _scope(store), _scope(store, source=SourceType.STEAM_MOD)
        reg.replace((), (one, two))
        saved = reg.snapshot()
        assert saved.revision == 1 and saved.scopes == (one, two)
        reg.replace((one, two), (two,))
        assert not one.root.exists() and not two.root.exists()
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as reopened:
            repo = reopened.registration_repository_fixture()
            prior = repo.snapshot()
            assert prior.revision == 2 and prior.scopes == (two,)
            assert prior.retired_source_ids == (one.ref.source_id,)
            with pytest.raises(ValueError):
                repo.replace((two,), (one, two))
            adapter = FixtureRegistrationStorage(reopened)
            with pytest.raises(ValueError, match="stale"):
                adapter.compare_and_swap(encode_registration(saved).fingerprint, encode_registration(prior))
            assert repo.snapshot() == prior
            assert reopened.favorites().revision == 0


@pytest.mark.parametrize("mode", ["outside", "status", "identity", "rewrite", "retired"])
def test_registration_rejects_authority_or_invalid_identity_transition(mode):
    from dd_viewer.shared.models.identity import SourceStatus
    from dd_viewer.shared.models.registration import RegistrationSnapshot
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        reg = store.registration_repository_fixture()
        scope = _scope(store)
        if mode == "outside":
            candidate = _scope(store, external=True)
        elif mode == "status":
            candidate = _scope(store, status=SourceStatus.VALID)
        elif mode == "identity":
            candidate = replace(scope, root_identity=(1,2))
        else:
            reg.replace((), (scope,))
            if mode == "retired":
                reg.replace((scope,), ())
                prior = reg.snapshot()
                with pytest.raises(ValueError):
                    store.replace_fixture("registration", prior, RegistrationSnapshot(prior.revision+1, (scope,)))
                assert reg.snapshot() == prior
                return
            candidate = replace(scope, exclusions=("changed",))
        prior = reg.snapshot()
        with pytest.raises(ValueError):
            reg.replace(prior.scopes, (candidate,))
        assert reg.snapshot() == prior


@pytest.mark.parametrize("kind", ["comic_library", "registration"])
def test_extended_collection_exact_recovery_and_other_owner_independence(kind):
    from dd_viewer.shared.models.comic_library import ComicLibrary, ComicRecord
    from dd_viewer.shared.models.registration import RegistrationSnapshot
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        prior = store._load(kind)
        updated = ComicLibrary(1, (ComicRecord(uuid4(),0,_comic(hero())),)) if kind == "comic_library" else RegistrationSnapshot(1, (_scope(store),))
        def interrupt(point):
            if point == "preferences:after_replace":
                raise OSError("interrupted")
        with pytest.raises(OSError):
            store.replace_fixture(kind, prior, updated, checkpoint=interrupt)
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as reopened:
            assert reopened.settings().revision == 0
            assert reopened.inspect_recovery_fixture(kind)[0] == "CONFIRM_NEW"
            assert reopened.reconcile_fixture(kind, confirm=lambda _:True).state == "COMMITTED"
            assert reopened._load(kind) == updated


def test_comic_fixture_aggregate_limit_and_canonical_encoding():
    from dd_viewer.shared.models.comic_library import ComicLibrary, ComicRecord, ComicPage
    from dd_viewer.backend.settings.preferences_codec import MAX_FIXTURE_COMIC_BYTES
    from dataclasses import replace
    ref = hero()
    draft = replace(_comic(ref), pages=tuple(ComicPage(bytes([i])* (3*1024*1024)) for i in (1,2,3)))
    value = ComicLibrary(1, (ComicRecord(uuid4(),0,draft),))
    assert draft.byte_count > MAX_FIXTURE_COMIC_BYTES
    with pytest.raises(ValueError, match="fixture comic aggregate"):
        encode_preferences("comic_library", value)

@pytest.mark.parametrize("kind", ["settings","favorites","build_library","registered_relations","comic_library","registration"])
def test_schema_migration_preserves_typed_values_and_old_envelope(kind):
    from dd_viewer.backend.settings.preferences_codec import preference_schema
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        prior = store._load(kind)
        if kind == "registration":
            store.registration_repository_fixture().replace((), (_scope(store),))
            prior = store._load(kind)
        elif kind == "comic_library":
            SettingsService(store).stage_comic(_comic(hero()), expected_revision=0, confirmed=True)
            prior = store._load(kind)
        preview = store.preview_migration_fixture(kind)
        assert preview.revision == prior.revision
        with pytest.raises(PermissionError):
            store.apply_migration_fixture(kind, preview, confirm=lambda _: False)
        receipt = store.apply_migration_fixture(kind, preview, confirm=lambda _: True)
        assert receipt.revision == prior.revision+1
        assert receipt.fingerprint == preview.activation_fingerprint
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as again:
            assert again._load(kind) == replace(prior, revision=prior.revision+1)
            assert preference_schema(kind, again._current(kind).read_bytes()) == 2
            old = (again._root / f"{kind}-backup-{prior.revision}.json").read_bytes()
            assert preference_schema(kind, old) == 1 and decode_preferences(kind,old) == prior
            newer = again._load(kind)
            again.replace_fixture(kind,newer,replace(newer,revision=newer.revision+1))
            assert preference_schema(kind,again._current(kind).read_bytes()) == 2


@pytest.mark.parametrize("point", ["preferences:after_stage","preferences:after_replace"])
def test_migration_failure_recovers_exact_schema(point):
    from dd_viewer.backend.settings.preferences_codec import preference_schema
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        preview = store.preview_migration_fixture("settings")
        def fail(label):
            if label == point:
                raise OSError("interrupted migration")
        with pytest.raises(OSError):
            store.apply_migration_fixture("settings",preview,confirm=lambda _:True,checkpoint=fail)
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as again:
            receipt = again.reconcile_fixture("settings",confirm=lambda _:True)
            committed = point.endswith("replace")
            assert receipt.state == ("COMMITTED" if committed else "ABORTED")
            assert preference_schema("settings",again._current("settings").read_bytes()) == (2 if committed else 1)
            assert again.favorites().revision == 0


def test_stale_or_unsupported_migration_preview_does_not_write():
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        with pytest.raises(ValueError):
            store.preview_migration_fixture("settings",target_schema=3)
        preview = store.preview_migration_fixture("settings")
        prior = store.settings()
        store.replace_settings(prior,replace(prior,revision=1,theme="light"))
        with pytest.raises(ValueError,match="stale"):
            store.apply_migration_fixture("settings",preview,confirm=lambda _:True)
        assert store.settings().theme == "light"


@pytest.mark.parametrize("count", [5,10,20])
def test_preference_backup_selection_manual_pins(count):
    from dd_viewer.backend.settings.preferences_retention import select_revisions
    from dd_viewer.shared.models.recovery import BackupPolicy
    eligible = tuple(range(30))
    assert select_revisions(eligible,(0,1),BackupPolicy(True,count)) == (0,1)+eligible[-count:]
    assert select_revisions(eligible,(0,1),BackupPolicy(False,count)) == (0,1)


def test_retention_checkpoint_preserves_aborted_evidence_and_never_deletes():
    from dd_viewer.shared.models.recovery import BackupPolicy
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        prior = store.settings()
        def fail(point):
            if point == "preferences:after_backup":
                raise OSError("interrupted")
        with pytest.raises(OSError):
            store.replace_fixture("settings",prior,replace(prior,revision=1,theme="light"),checkpoint=fail)
        store.reconcile_fixture("settings",confirm=lambda _:True)
        store.replace_settings(prior,replace(prior,revision=1,theme="light"))
        saved = store.checkpoint_retention_fixture("settings",BackupPolicy(False,5),manual=(0,),confirm=lambda _:True)
        assert saved["selected_revisions"] == (0,) and not saved["deletion_allowed"]
        assert any("aborted-" in name for name in saved["protected_artifacts"])
        with IsolatedPreferencesStorage._attach_fixture(store._fixture_locator()) as again:
            assert again.retention_status_fixture("settings") == saved
            disabled = again.checkpoint_retention_fixture("settings",BackupPolicy(False,5),confirm=lambda _:True)
            assert disabled["review_only_excess"] == (0,)
            assert disabled["protected_artifacts"] == saved["protected_artifacts"]
            (again._root / next(n for n in saved["protected_artifacts"] if "aborted-" in n)).unlink()
            with pytest.raises((ValueError,OSError)):
                again.settings()
            assert again.favorites().revision == 0


def test_interrupted_retention_checkpoint_blocks_only_owner():
    from dd_viewer.shared.models.recovery import BackupPolicy
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        before = (store._root / "settings.retention.json").read_bytes()
        def fail(point):
            raise OSError("interrupted retention")
        with pytest.raises(OSError):
            store.checkpoint_retention_fixture("settings",BackupPolicy(),confirm=lambda _:True,checkpoint=fail)
        assert (store._root / "settings.retention.json").read_bytes() == before
        with pytest.raises(ValueError,match="unfinished"):
            store.settings()
        assert store.favorites().revision == 0


@pytest.mark.parametrize("phase,expected",[
    ("PREPARING", "CURRENT"), ("PREPARED", "ABORT_OLD_INTACT"),
    ("COMMITTED", "CONFIRM_NEW")])
def test_unpublished_preference_journal_explicit_recovery(phase,expected):
    with IsolatedPreferencesStorage(SettingsSnapshot()) as store:
        prior = store.settings()
        locator = store._fixture_locator()
        def interrupt(label):
            if label == "journal:partial:"+phase:
                raise OSError("torn journal write")
        store._journal_checkpoint = interrupt
        with pytest.raises(OSError,match="torn journal"):
            store.replace_fixture("settings",prior,replace(prior,revision=1,theme="light"))
        stage = next(store._root.glob("settings-journal-*.json.pending"))
        assert not stage.with_name(stage.name[:-8]).exists()
        with IsolatedPreferencesStorage._attach_fixture(locator) as reopened:
            with pytest.raises(ValueError,match="unpublished"):
                reopened.settings()
            assert reopened.favorites().revision == 0
            evidence = reopened.inspect_journal_recovery_fixture("settings")
            with pytest.raises(PermissionError):
                reopened.reconcile_journal_fixture("settings",evidence,confirm=lambda _:False)
            def mutate(_):
                stage.write_bytes(b"changed")
                return True
            with pytest.raises(ValueError,match="changed"):
                reopened.reconcile_journal_fixture("settings",evidence,confirm=mutate)
            evidence = reopened.inspect_journal_recovery_fixture("settings")
            reopened.reconcile_journal_fixture("settings",evidence,confirm=lambda _:True)
            assert reopened.inspect_recovery_fixture("settings")[0] == expected
            if expected != "CURRENT":
                reopened.reconcile_fixture("settings",confirm=lambda _:True)
            assert reopened.settings().revision == int(expected=="CONFIRM_NEW")
        with IsolatedPreferencesStorage._attach_fixture(locator) as again:
            assert again.settings().revision == int(expected=="CONFIRM_NEW")
            abandoned = next(again._root.glob("settings-journal-*.abandoned-*"))
            abandoned.write_bytes(b"corrupt")
            with pytest.raises(ValueError,match="abandoned"):
                again.settings()
