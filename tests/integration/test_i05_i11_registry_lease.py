"""Cross-owner I05/I11 private fixture verification, never product authority.

Acquire I11 registration shared gate before I05 storage gate. No owner code
changes. The observation callback reads actual audited I11 registration bytes
while the same registration anchor is held, not a frozen lambda substitute.
"""
from contextlib import contextmanager
from dataclasses import replace
import multiprocessing as mp
import os
from pathlib import Path
import sys
from tempfile import gettempdir, TemporaryDirectory
from uuid import uuid4

import pytest

from dd_viewer.backend.index.native_coordination import NativeIndexCoordinator
from dd_viewer.backend.index.protected_storage import StorageConflict
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.settings import durable_preferences
from dd_viewer.backend.settings.durable_preferences import IsolatedPreferencesStorage
from dd_viewer.backend.settings.preferences_coordination import NativePreferencesCoordinator
from dd_viewer.backend.settings.registration_fixture import fixture_registration_repository
from dd_viewer.backend.workspace.windows_path_guard import PathSafetyError, observe_root
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.preferences import SettingsSnapshot
from dd_viewer.shared.models.source_scope import SourceScope
from test_i05_native_coordination import _refresh, _authority

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows native fixture")


@pytest.fixture(autouse=True)
def _canonical_preference_fixture_root(monkeypatch):
    # Windows runners may expose TEMP via an 8.3 ancestor (RUNNER~1).
    # Create only our trusted synthetic preference root under the canonical
    # temp parent from the outset: I11 persists this exact root spelling.
    # Never normalize an existing registered scope to bypass I05's guard.
    parent = Path(gettempdir()).resolve(strict=True)
    monkeypatch.setattr(
        durable_preferences, "TemporaryDirectory",
        lambda **kwargs: TemporaryDirectory(dir=parent, **kwargs),
    )


@contextmanager
def _registration_lease(prefs):
    # Test-only orchestration of existing native gate and raw audited reads.
    # Do not expose a mutable repository or a product capability.
    gate=prefs._gates["registration"]
    if not gate.acquire(blocking=False):
        raise RuntimeError("registration owner busy")
    try:
        with prefs._native("registration",exclusive=False):
            with IsolatedPreferencesStorage._attach_fixture(prefs._raw) as raw:
                observe=fixture_registration_repository(raw).snapshot
                yield observe
                assert observe_root(str(prefs._raw[0].resolve(strict=True)))==prefs._data
    finally:
        gate.release()


def _registered_source(prefs):
    root_id=uuid4()
    assert prefs._raw[0] == Path(prefs._data.path)
    root=prefs._raw[0]/"fixture-sources"/str(root_id)
    root.mkdir(parents=True)
    (root/"a.effects.darkest").write_bytes(b"effect: .name hit")
    scope=SourceScope(SourceRef(uuid4(),SourceType.LOCAL_MOD,root_id,0,SourceStatus.CANDIDATE),root)
    prefs.registration_repository_fixture().replace((),(scope,))
    return scope


def _publish(disk,store,observe,expected=None,retain=lambda _:True,fault=lambda _:None):
    return disk.publish(store,observe(),expected_current=expected,
                        observe_registration=observe,retain_candidate=retain,fault=fault)


def _writer_attempt(locator,scope,send):
    with NativePreferencesCoordinator._attach_fixture(locator) as prefs:
        repo=prefs.registration_repository_fixture()
        try:
            repo.replace((scope,),())
        except PathSafetyError as exc:
            if "coordination_busy" not in str(exc):
                raise
        else:
            raise AssertionError("registration write bypassed shared lease")
        prior=prefs.settings()
        prefs.replace_fixture("settings",prior,replace(prior,revision=prior.revision+1,theme="light"))
        send.send("registration blocked; settings independent")
    send.close()


def test_registration_writer_blocked_during_index_publication():
    store=IndexStore()
    try:
        with NativePreferencesCoordinator(SettingsSnapshot()) as prefs, NativeIndexCoordinator() as disk:
            scope=_registered_source(prefs)
            repo=prefs.registration_repository_fixture()
            old_reg=repo.snapshot()
            _refresh(store,scope,0)
            retained=[]
            def retain(receipt):
                retained.append(receipt)
                ctx=mp.get_context("spawn")
                recv,send=ctx.Pipe(duplex=False)
                child=ctx.Process(target=_writer_attempt,args=(prefs._fixture_locator(),scope,send))
                child.start()
                send.close()
                try:
                    assert recv.poll(45)
                    assert recv.recv()=="registration blocked; settings independent"
                    child.join(45)
                    assert child.exitcode==0
                finally:
                    if child.is_alive():
                        child.kill()
                    child.join(45)
                    recv.close()
                    child.close()
                return True
            with _registration_lease(prefs) as observe:
                first=_publish(disk,store,observe,retain=retain)
                assert first==retained[0]
                assert first.registration_revision==old_reg.revision
                assert observe()==old_reg
            assert prefs.settings().revision==1
            assert disk.inspect(first)==first
            repo.replace((scope,),())
            new_reg=repo.snapshot()
            assert new_reg.revision==old_reg.revision+1
            assert new_reg.retired_source_ids==(scope.ref.source_id,)
            with _registration_lease(prefs) as observe:
                with pytest.raises(StorageConflict,match="observation changed"):
                    disk.publish(store,old_reg,expected_current=first,
                                 observe_registration=observe,retain_candidate=lambda _:True)
                with pytest.raises(StorageConflict,match="retirement reconciliation"):
                    _publish(disk,store,observe,first)
                recovered,plan=disk.recover(first,observe(),observe_registration=observe,**_authority(store))
                try:
                    assert scope.ref.source_id in recovered.identity_checkpoint().retired_source_ids
                    assert scope.ref.source_id not in store.identity_checkpoint().retired_source_ids
                    assert plan.index_revision==recovered.revision
                    second=_publish(disk,recovered,observe,first)
                    assert second.registration_revision==new_reg.revision
                finally:
                    recovered.close()
            assert disk.inspect(second)==second
            assert repo.snapshot()==new_reg
            assert (scope.root/"a.effects.darkest").read_bytes()==b"effect: .name hit"
    finally:
        store.close()


def _crash_both(prefs_locator,index_locator,first,scope,authority,phase,send,release):
    with NativePreferencesCoordinator._attach_fixture(prefs_locator) as prefs, \
            NativeIndexCoordinator._attach_fixture(index_locator) as disk:
        with _registration_lease(prefs) as observe:
            store,_=disk.recover(first,observe(),observe_registration=observe,**authority)
            try:
                _refresh(store,scope,1)
                def retain(receipt):
                    send.send(receipt)
                    return True
                def fault(point):
                    if point==phase:
                        send.send("held")
                        if not release.wait(45):
                            os._exit(81)
                        os._exit(79)
                _publish(disk,store,observe,first,retain=retain,fault=fault)
            finally:
                store.close()


@pytest.mark.parametrize("phase",["pointer_staged","after_pointer"])
def test_actual_exit_releases_both_owner_gates(phase):
    store=IndexStore()
    try:
        with NativePreferencesCoordinator(SettingsSnapshot()) as prefs, NativeIndexCoordinator() as disk:
            scope=_registered_source(prefs)
            repo=prefs.registration_repository_fixture()
            original=repo.snapshot()
            _refresh(store,scope,0)
            with _registration_lease(prefs) as observe:
                first=_publish(disk,store,observe)
            old=(Path(disk._data.path)/(str(first.generation)+".sqlite")).read_bytes()
            ctx=mp.get_context("spawn")
            recv,send=ctx.Pipe(duplex=False)
            release=ctx.Event()
            child=ctx.Process(target=_crash_both,args=(prefs._fixture_locator(),disk._fixture_locator(),
                first,scope,_authority(store),phase,send,release))
            child.start()
            send.close()
            try:
                assert recv.poll(45)
                candidate=recv.recv()
                assert recv.poll(45) and recv.recv()=="held"
                assert repo.snapshot()==original
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    repo.replace((scope,),())
                with pytest.raises(PathSafetyError,match="coordination_busy"):
                    disk.inspect(first)
                release.set()
                child.join(45)
                assert child.exitcode==79
                if phase=="pointer_staged":
                    assert disk.inspect(first)==first
                    assert disk.inspect_interrupted_fixture(first,candidate)==candidate
                    with pytest.raises(StorageConflict,match="current receipt"):
                        disk.inspect(candidate)
                else:
                    assert disk.inspect(candidate)==candidate
                    with pytest.raises(StorageConflict,match="current receipt"):
                        disk.inspect(first)
                assert (Path(disk._data.path)/(str(first.generation)+".sqlite")).read_bytes()==old
                assert repo.snapshot()==original
                repo.replace((scope,),())
                assert repo.snapshot().retired_source_ids==(scope.ref.source_id,)
                assert (scope.root/"a.effects.darkest").read_bytes()==b"effect: .name hit"
            finally:
                release.set()
                if child.is_alive():
                    child.kill()
                child.join(45)
                recv.close()
                child.close()
    finally:
        store.close()
