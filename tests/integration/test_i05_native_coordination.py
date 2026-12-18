"""Windows private I05 coordination and process-exit evidence; no game I/O."""
from dataclasses import replace
import multiprocessing as mp
import os
from pathlib import Path
import sys
from uuid import uuid4

import pytest

from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint
from dd_viewer.backend.index.protected_storage import StorageConflict, StorageUncertain
from dd_viewer.backend.index.native_coordination import NativeIndexCoordinator
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.workspace.windows_path_guard import PathSafetyError
from dd_viewer.shared.models.identity import SourceRef, SourceType, SourceStatus
from dd_viewer.shared.models.registration import RegistrationSnapshot
from dd_viewer.shared.models.source_scope import SourceScope

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows native fixture")


def _source(root):
    root.mkdir()
    (root / "a.effects.darkest").write_bytes(b"effect: .name hit")
    st=root.stat()
    return SourceScope(SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),0,SourceStatus.CANDIDATE),
                       root,root_identity=(st.st_dev,st.st_ino))


def _refresh(store,scope,generation):
    assert IndexService(ScannerService(),ParserService(),store).refresh(
        scope,expected_revision=scope.ref.source_revision,generation=generation)[1]


def _authority(store):
    raw,fp=encode_checkpoint(store.identity_checkpoint())
    return dict(authority_checkpoint=raw,authority_fingerprint=fp)


def _publish(disk,store,reg,expected=None,**kwargs):
    return disk.publish(store,reg,expected_current=expected,
        observe_registration=kwargs.pop("observe_registration",lambda:reg),
        retain_candidate=kwargs.pop("retain_candidate",lambda _:True),**kwargs)


def test_native_shared_receipt_and_source_overlap(tmp_path):
    scope=_source(tmp_path/"source")
    reg=RegistrationSnapshot(1,(scope,))
    store=IndexStore()
    try:
        _refresh(store,scope,0)
        with NativeIndexCoordinator() as disk:
            first=_publish(disk,store,reg)
            with NativeIndexCoordinator._attach_fixture(disk._fixture_locator()) as other:
                with disk._native(exclusive=False):
                    assert other.inspect(first)==first
                    with pytest.raises(PathSafetyError,match="coordination_busy"):
                        _publish(other,store,reg,first)
                with disk._native(exclusive=True):
                    with pytest.raises(PathSafetyError,match="coordination_busy"):
                        other.inspect(first)
                restored,plan=other.recover(first,reg,observe_registration=lambda:reg,**_authority(store))
                try:
                    assert plan.index_revision==restored.revision
                finally:
                    restored.close()
            with pytest.raises(StorageConflict,match="overlaps"):
                bad=RegistrationSnapshot(2,(replace(scope,root=Path(disk._data.path),
                                               root_identity=None),))
                _publish(disk,store,bad,first)
            assert disk.inspect(first)==first
            assert (scope.root/"a.effects.darkest").read_bytes()==b"effect: .name hit"
    finally:
        store.close()


def test_native_full_registration_and_effect_boundary(tmp_path):
    scope=_source(tmp_path/"source")
    reg=RegistrationSnapshot(1,(scope,))
    store=IndexStore()
    try:
        _refresh(store,scope,0)
        with NativeIndexCoordinator() as disk:
            first=_publish(disk,store,reg)
            _refresh(store,scope,1)
            changed=replace(reg,scopes=(replace(scope,ref=replace(scope.ref,status=SourceStatus.VALID)),))
            with pytest.raises(StorageConflict,match="stamp"):
                _publish(disk,store,changed,first)
            with pytest.raises(StorageConflict,match="stamp"):
                disk.recover(first,changed,observe_registration=lambda:changed,**_authority(store))
            live=[reg]
            retained=[]
            def retain(receipt):
                retained.append(receipt)
                live[0]=changed
                return True
            with pytest.raises(StorageConflict,match="observation changed"):
                _publish(disk,store,reg,first,observe_registration=lambda:live[0],retain_candidate=retain)
            assert disk.inspect(first)==first
            assert len(retained)==1
            assert disk.inspect_interrupted_fixture(first,retained[0])==retained[0]
            with pytest.raises(StorageConflict,match="not retained"):
                _publish(disk,store,reg,first,retain_candidate=lambda _:False)
            assert disk.inspect(first)==first
            assert disk.inspect(_publish(disk,store,reg,first)).index_revision==store.revision
    finally:
        store.close()


@pytest.mark.parametrize("which",["anchor","root"])
def test_replaced_locator_rejected(tmp_path,which):
    scope=_source(tmp_path/"source")
    reg=RegistrationSnapshot(1,(scope,))
    store=IndexStore()
    try:
        _refresh(store,scope,0)
        with NativeIndexCoordinator() as disk:
            first=_publish(disk,store,reg)
            locator=disk._fixture_locator()
            target=Path(disk._root.path)/"index.bin" if which=="anchor" else Path(disk._data.path)
            parked=target.with_name(target.name+".parked")
            target.rename(parked)
            try:
                if which=="anchor":
                    target.write_bytes(b"\x00")
                else:
                    target.mkdir()
                with NativeIndexCoordinator._attach_fixture(locator) as other:
                    with pytest.raises((PathSafetyError,StorageConflict)):
                        other.inspect(first)
            finally:
                if which=="anchor":
                    target.unlink()
                else:
                    target.rmdir()
                parked.rename(target)
            assert disk.inspect(first)==first
    finally:
        store.close()


def _child_crash(locator,scope,reg,first,authority,phase,send,release):
    with NativeIndexCoordinator._attach_fixture(locator) as disk:
        store,_=disk.recover(first,reg,observe_registration=lambda:reg,**authority)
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
            _publish(disk,store,reg,first,retain_candidate=retain,fault=fault)
        finally:
            store.close()


@pytest.mark.parametrize("phase",["pointer_staged","after_pointer"])
def test_actual_process_exit_around_pointer(tmp_path,phase):
    scope=_source(tmp_path/"source")
    reg=RegistrationSnapshot(1,(scope,))
    store=IndexStore()
    try:
        _refresh(store,scope,0)
        with NativeIndexCoordinator() as disk:
            first=_publish(disk,store,reg)
            old=(Path(disk._data.path)/(str(first.generation)+".sqlite")).read_bytes()
            ctx=mp.get_context("spawn")
            recv,send=ctx.Pipe(duplex=False)
            release=ctx.Event()
            child=ctx.Process(target=_child_crash,args=(disk._fixture_locator(),scope,reg,
                    first,_authority(store),phase,send,release))
            child.start()
            send.close()
            try:
                assert recv.poll(45)
                candidate=recv.recv()
                assert recv.poll(45) and recv.recv()=="held"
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
                    with pytest.raises(StorageConflict,match="current receipt"):
                        disk.inspect(first)
                    assert disk.inspect(candidate)==candidate
                assert (Path(disk._data.path)/(str(first.generation)+".sqlite")).read_bytes()==old
            finally:
                release.set()
                if child.is_alive():
                    child.kill()
                child.join(45)
                recv.close()
                child.close()
    finally:
        store.close()


def test_first_unpublished_evidence_blocks_empty_restart(tmp_path):
    scope=_source(tmp_path/"source")
    reg=RegistrationSnapshot(1,(scope,))
    store=IndexStore()
    try:
        _refresh(store,scope,0)
        with NativeIndexCoordinator() as disk:
            def fail(point):
                if point=="after_image":
                    raise OSError("interrupted")
            with pytest.raises(OSError,match="interrupted"):
                _publish(disk,store,reg,fault=fail)
            evidence=tuple(Path(disk._data.path).iterdir())
            assert len(evidence)==1
            with pytest.raises(StorageConflict,match="missing pointer"):
                _publish(disk,store,reg)
            assert tuple(Path(disk._data.path).iterdir())==evidence
    finally:
        store.close()


def test_handoff_pair_damage_never_replaces_current(tmp_path):
    scope=_source(tmp_path/"source")
    reg=RegistrationSnapshot(1,(scope,))
    store=IndexStore()
    try:
        _refresh(store,scope,0)
        with NativeIndexCoordinator() as disk:
            first=_publish(disk,store,reg)
            _refresh(store,scope,1)
            def retain(receipt):
                path=Path(disk._data.path)/(str(receipt.generation)+".identity")
                path.write_bytes(b"damaged")
                return True
            with pytest.raises(ValueError):
                _publish(disk,store,reg,first,retain_candidate=retain)
            assert disk.inspect(first)==first
    finally:
        store.close()


def test_after_switch_registration_change_is_uncertain(tmp_path):
    scope=_source(tmp_path/"source")
    reg=RegistrationSnapshot(1,(scope,))
    store=IndexStore()
    try:
        _refresh(store,scope,0)
        with NativeIndexCoordinator() as disk:
            first=_publish(disk,store,reg)
            _refresh(store,scope,1)
            live=[reg]
            retained=[]
            def fault(point):
                if point=="after_pointer":
                    live[0]=replace(reg,revision=2)
            def retain(receipt):
                retained.append(receipt)
                return True
            with pytest.raises(StorageUncertain) as caught:
                _publish(disk,store,reg,first,observe_registration=lambda:live[0],
                         retain_candidate=retain,fault=fault)
            assert caught.value.previous==first and caught.value.candidate==retained[0]
            assert disk.inspect(retained[0])==retained[0]
            with pytest.raises(StorageConflict,match="current receipt"):
                disk.inspect(first)
    finally:
        store.close()
