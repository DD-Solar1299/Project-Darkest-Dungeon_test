"""Synthetic byte snapshots only; no actual filesystem effect or serializer."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RecordRef,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus
from dd_viewer.shared.models.workspace import (WorkspaceOrigin,WorkspaceFile,WorkspaceRef,WorkspaceSnapshot,
    files_fingerprint)
from dd_viewer.backend.workspace.draft import copy_origin,new_draft,open_snapshot,replace_bytes
from hashlib import sha256


def origin(content=b"original"):
    source=SourceRef(uuid4(),SourceType.USER_CUSTOM,uuid4(),0,SourceStatus.VALID)
    file=FileRef("effects/a.effects.darkest",source=source.source_type,exists=True,source_id=source.source_id,
        fingerprint=Fingerprint(sha256(content).hexdigest()))
    record=RecordRef("effect",uuid4(),"hit",source.source_type,source.source_id,record_revision=0)
    return WorkspaceOrigin(source,file,record)


def test_copy_preserves_exact_origin_and_immutable_bytes():
    ref=origin()
    f=copy_origin(ref,b"original",destination="effects/a.effects.darkest")
    assert f.origin==ref and f.file_id!=ref.record_ref.record_id and f.fingerprint==ref.file_ref.fingerprint
    with pytest.raises(ValueError):
        copy_origin(ref,b"different",destination=f.path)
    with pytest.raises(ValueError):
        WorkspaceOrigin(ref.source_ref,replace(ref.file_ref,absolute_path="private"))
    with pytest.raises(ValueError):
        WorkspaceOrigin(ref.source_ref,replace(ref.file_ref,source_id=uuid4()))
    with pytest.raises(ValueError):
        WorkspaceOrigin(replace(ref.source_ref,source_type=SourceType.SAVE),ref.file_ref)
    with pytest.raises(ValueError):
        WorkspaceOrigin(ref.source_ref,ref.file_ref,replace(ref.record_ref,record_revision=None))
    with pytest.raises(TypeError):
        WorkspaceFile(uuid4(),f.path,bytearray(b"mutable"))


@pytest.mark.parametrize("path",("../x","a/../b","C:/x","/root","a\\b","a/CON.txt","a/trailing.","a//b","a/x:stream"))
def test_reject_unsafe_lexical_path(path):
    with pytest.raises(ValueError):
        WorkspaceFile(uuid4(),path,b"x")


def test_manifest_rejects_duplicates_prefix_and_directory_case_conflicts():
    f=WorkspaceFile(uuid4(),"a/x",b"x")
    for other in (WorkspaceFile(uuid4(),"A/X",b"y"),WorkspaceFile(uuid4(),"a",b"y"),
            WorkspaceFile(uuid4(),"A/y",b"y"),replace(f,path="b")):
        with pytest.raises(ValueError):
            new_draft(uuid4(),(f,other))
    g=WorkspaceFile(uuid4(),"a/y",b"y")
    assert files_fingerprint((f,g))==files_fingerprint((g,f))


def test_revision_and_dirty_are_independent_and_exact():
    f=copy_origin(origin(),b"original",destination="a")
    uid=uuid4()
    original=new_draft(uid,(f,))
    assert original.dirty and original.base_ref is None and original.generation==0
    snapshot=WorkspaceSnapshot(WorkspaceRef(uid,0),None,uuid4(),(f,))
    draft=open_snapshot(snapshot)
    assert not draft.dirty and draft.base_ref==snapshot.ref
    changed=replace_bytes(draft,file_id=f.file_id,expected_generation=0,expected_fingerprint=f.fingerprint,content=b"changed")
    assert changed.dirty and changed.generation==1 and changed.files[0].origin==f.origin
    assert snapshot.files[0].content==draft.files[0].content==b"original"
    assert changed.fingerprint!=draft.fingerprint and changed.base_ref==snapshot.ref
    with pytest.raises(ValueError):
        replace_bytes(changed,file_id=f.file_id,expected_generation=0,expected_fingerprint=f.fingerprint,content=b"bad")
    with pytest.raises(ValueError):
        replace_bytes(changed,file_id=f.file_id,expected_generation=1,expected_fingerprint=f.fingerprint,content=b"bad")
    restored=replace_bytes(changed,file_id=f.file_id,expected_generation=1,expected_fingerprint=changed.files[0].fingerprint,content=b"original")
    assert restored.generation==2 and not restored.dirty and restored.fingerprint!=draft.fingerprint
    assert replace_bytes(restored,file_id=f.file_id,expected_generation=2,expected_fingerprint=f.fingerprint,content=f.content)==restored
    with pytest.raises(ValueError):
        WorkspaceSnapshot(WorkspaceRef(uid,2),0,uuid4(),(f,))
