"""Exact atomic synthetic change projection and reversible draft history."""
from dataclasses import replace
from uuid import uuid4
from hashlib import sha256
import pytest
from dd_viewer.shared.models.identity import Fingerprint,SourceRef,SourceType,SourceStatus
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.workspace import WorkspaceFile,WorkspaceOrigin,WorkspaceSnapshot,WorkspaceRef
from dd_viewer.shared.models.changes import ChangeEntry,ChangeOperation,ChangeSet
from dd_viewer.shared.contracts.context import RequestContext
from dd_viewer.backend.workspace.draft import new_draft,open_snapshot,copy_origin
from dd_viewer.backend.workspace.changes import span_change,project_changes,history_cost
from dd_viewer.backend.workspace.edit_session import DraftEditSession,MAX_GROUPS,MAX_HISTORY_BYTES

DIGEST=Fingerprint("a"*64)


def group(draft,*entries):
    return ChangeSet(uuid4(),draft.workspace_id,draft.base_ref,draft.generation,draft.fingerprint,entries)


def fixture(content=b"start"):
    source=SourceRef(uuid4(),SourceType.BASE_GAME,uuid4(),1,SourceStatus.VALID)
    ref=FileRef("heroes/a/a.info.darkest",source=source.source_type,exists=True,
        source_id=source.source_id,fingerprint=Fingerprint(sha256(content).hexdigest()))
    file=copy_origin(WorkspaceOrigin(source,ref),content,destination=ref.path)
    snapshot=WorkspaceSnapshot(WorkspaceRef(uuid4(),0),None,uuid4(),(file,))
    return snapshot,open_snapshot(snapshot)


def context(session_id,draft):
    return RequestContext("local-test","workspace.apply",str(draft.workspace_id),uuid4(),session_id)


def session(draft,**overrides):
    sid=uuid4()
    options=dict(session_id=sid,authorize=lambda c:c.caller=="local-test",confirm=lambda *_:True,
        observe_dependencies=lambda _:DIGEST)
    options.update(overrides)
    return sid,DraftEditSession(draft,**options)


def apply(sid,editor,*entries):
    ctx=context(sid,editor.draft)
    preview=editor.preview(group(editor.draft,*entries),ctx)
    grant=editor.approve(preview,ctx)
    return editor.apply(grant,ctx)


def test_raw_span_and_ordered_group_preserve_unknown_bytes_and_origin():
    original,draft=fixture(b"prefix\x00 old suffix\xff")
    file=draft.files[0]
    first=span_change(file,8,11,b"new longer")
    second=span_change(first.after,8,18,b"X")
    changes=group(draft,first,second)
    result=project_changes(draft,changes)
    assert result.files[0].content==b"prefix\x00 X suffix\xff"
    assert result.generation==1 and result.dirty and result.files[0].origin==file.origin
    assert original.files[0]==file and draft.files[0]==file
    assert first.expected_fingerprint==file.fingerprint
    with pytest.raises(ValueError):
        ChangeEntry(ChangeOperation.MODIFY,file,replace(file,content=b"wrong"),(8,11))
    with pytest.raises(ValueError):
        ChangeEntry(ChangeOperation.REPLACE,file,replace(file,origin=None))
    with pytest.raises(ValueError):
        project_changes(result,changes)


def test_atomic_group_failure_no_identity_reuse_or_copy_acquisition():
    _,draft=fixture()
    file=draft.files[0]
    replacement=replace(file,content=b"changed")
    valid=ChangeEntry(ChangeOperation.REPLACE,file,replacement)
    wrong=ChangeEntry(ChangeOperation.REMOVE,file,None)
    with pytest.raises(ValueError):
        project_changes(draft,group(draft,valid,wrong))
    assert draft.files==(file,)
    collision=WorkspaceFile(uuid4(),file.path.upper(),b"collision")
    with pytest.raises(ValueError):
        project_changes(draft,group(draft,valid,ChangeEntry(ChangeOperation.ADD,None,collision)))
    with pytest.raises(ValueError):
        ChangeEntry(ChangeOperation.ADD,None,file)
    reused=WorkspaceFile(file.file_id,"new",b"new")
    with pytest.raises(ValueError):
        project_changes(draft,group(draft,wrong,ChangeEntry(ChangeOperation.ADD,None,reused)))


def test_undo_redo_group_generation_dirty_and_branch_discard():
    snapshot,draft=fixture()
    sid,editor=session(draft)
    file=draft.files[0]
    add=WorkspaceFile(uuid4(),"new",b"new")
    changed=replace(file,content=b"changed")
    result=apply(sid,editor,ChangeEntry(ChangeOperation.REPLACE,file,changed),ChangeEntry(ChangeOperation.ADD,None,add))
    assert result.generation==1 and result.dirty and editor.history_groups==1
    undone=editor.undo(context(sid,result),expected_generation=1)
    assert undone.generation==2 and not undone.dirty and undone.files==snapshot.files
    redone=editor.redo(context(sid,undone),expected_generation=2)
    assert redone.generation==3 and redone.files==result.files
    editor.undo(context(sid,redone),expected_generation=3)
    apply(sid,editor,ChangeEntry(ChangeOperation.REPLACE,file,replace(file,content=b"branch")))
    assert not editor.can_redo and editor.history_groups==1
    assert snapshot.files[0].content==b"start"
    with pytest.raises(ValueError):
        editor.undo(context(sid,editor.draft),expected_generation=0)
    with pytest.raises(ValueError):
        apply(sid,editor,ChangeEntry(ChangeOperation.ADD,None,add))
    editor.close()
    assert not editor.can_undo and not editor.can_redo and editor.history_bytes==0
    _,reopened=session(editor.draft)
    assert not reopened.can_undo and reopened.draft.dirty


def test_remove_and_undo_restore_original_copy_not_source():
    snapshot,draft=fixture()
    sid,editor=session(draft)
    file=draft.files[0]
    removed=apply(sid,editor,ChangeEntry(ChangeOperation.REMOVE,file,None))
    assert removed.files==() and removed.dirty
    restored=editor.undo(context(sid,removed),expected_generation=removed.generation)
    assert restored.files==snapshot.files and not restored.dirty
    assert editor.redo(context(sid,restored),expected_generation=restored.generation).files==()


def test_group_count_limit_and_undo_redo_share_budget():
    _,draft=fixture()
    sid,editor=session(draft)
    for i in range(MAX_GROUPS+2):
        file=editor.draft.files[0]
        apply(sid,editor,ChangeEntry(ChangeOperation.REPLACE,file,replace(file,content=str(i).encode())))
    assert editor.history_groups==MAX_GROUPS
    for _ in range(MAX_GROUPS):
        editor.undo(context(sid,editor.draft),expected_generation=editor.draft.generation)
    assert editor.draft.files[0].content==b"1" and not editor.can_undo
    assert editor.can_redo and editor.history_groups==MAX_GROUPS
    for _ in range(MAX_GROUPS):
        editor.redo(context(sid,editor.draft),expected_generation=editor.draft.generation)
    assert editor.draft.files[0].content==b"101" and not editor.can_redo


def test_history_byte_limit_and_oversized_group_rejection():
    _,draft=fixture(b"a"*(5*1024*1024))
    sid,editor=session(draft)
    for byte in (b"b",b"c",b"d",b"e"):
        file=editor.draft.files[0]
        change=ChangeEntry(ChangeOperation.REPLACE,file,replace(file,content=byte*len(file.content)))
        apply(sid,editor,change)
    assert editor.history_groups==3 and editor.history_bytes<=MAX_HISTORY_BYTES
    prior=editor.draft
    huge=ChangeEntry(ChangeOperation.REPLACE,prior.files[0],replace(prior.files[0],content=b"z"*MAX_HISTORY_BYTES))
    changes=group(prior,huge)
    assert history_cost(changes)>MAX_HISTORY_BYTES
    with pytest.raises(ValueError):
        editor.preview(changes,context(sid,prior))
    assert editor.draft==prior and editor.history_groups==3
