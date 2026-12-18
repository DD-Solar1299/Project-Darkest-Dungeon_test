"""Synthetic trusted composition, no production privilege or physical effects."""
from dataclasses import replace
from uuid import uuid4
from threading import Thread
import pytest
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.workspace import WorkspaceFile
from dd_viewer.shared.models.changes import ChangeEntry,ChangeOperation,ChangeSet
from dd_viewer.shared.contracts.context import RequestContext
from dd_viewer.backend.workspace.draft import new_draft
from dd_viewer.backend.workspace.edit_session import DraftEditSession,APPROVAL_TTL


def setup(**overrides):
    sid=uuid4()
    draft=new_draft(uuid4(),(WorkspaceFile(uuid4(),"file",b"old"),))
    observed=[Fingerprint("a"*64)]
    time=[10.]
    allowed=[True]
    confirmed=[True]
    options=dict(session_id=sid,authorize=lambda c:allowed[0] and c.caller=="local",
        confirm=lambda *_:confirmed[0],observe_dependencies=lambda _:observed[0],clock=lambda:time[0])
    options.update(overrides)
    editor=DraftEditSession(draft,**options)
    ctx=RequestContext("local","workspace.apply",str(draft.workspace_id),uuid4(),sid)
    file=draft.files[0]
    changes=ChangeSet(uuid4(),draft.workspace_id,None,0,draft.fingerprint,
        (ChangeEntry(ChangeOperation.REPLACE,file,replace(file,content=b"new")),))
    return editor,ctx,changes,observed,time,allowed,confirmed


def test_preview_nonmutating_approval_exact_and_consumed_once():
    e,c,g,*_=setup()
    p=e.preview(g,c)
    assert e.draft.generation==0 and e.draft.files[0].content==b"old" and e.history_groups==0
    assert p.generation==0 and p.base_ref is None and p.changes[0].before_size==3
    assert p.changes[0].after_size==3 and p.input_fingerprint!=p.result_fingerprint
    a=e.approve(p,c)
    assert a.plan_fingerprint==p.plan_fingerprint and a.token not in repr(a)
    for bad in (replace(a,token="forged"),replace(a,plan_fingerprint=Fingerprint("b"*64)),replace(a,purpose="export")):
        with pytest.raises(PermissionError):
            e.apply(bad,c)
    with pytest.raises(PermissionError):
        e.apply(a,replace(c,operation_id=uuid4()))
    result=e.apply(a,c)
    assert result.generation==1 and result.files[0].content==b"new"
    with pytest.raises(PermissionError):
        e.apply(a,c)
    assert e.history_groups==1


@pytest.mark.parametrize("field,value",[("caller","remote"),("capability","export"),("scope","other"),("session_id",None)])
def test_caller_cannot_self_authorize(field,value):
    e,c,g,*_=setup()
    with pytest.raises(PermissionError):
        e.preview(g,replace(c,**{field:value}))
    assert e.draft.generation==0


@pytest.mark.parametrize("invalidator",["expiry","dependency","revoked","unknown_dependency","close"])
def test_approval_rechecks_current_context_and_dependency(invalidator):
    e,c,g,observed,time,allowed,_=setup()
    p=e.preview(g,c)
    a=e.approve(p,c)
    if invalidator=="expiry":
        time[0]+=APPROVAL_TTL
    elif invalidator=="dependency":
        observed[0]=Fingerprint("b"*64)
    elif invalidator=="revoked":
        allowed[0]=False
    elif invalidator=="unknown_dependency":
        observed[0]=None
    else:
        e.close()
    with pytest.raises(PermissionError):
        e.apply(a,c)
    assert e.draft.generation==0 and e.history_groups==0


def test_rejected_confirmation_cannot_retry_and_preview_replacement_invalidates():
    e,c,g,_,_,_,confirmed=setup()
    p=e.preview(g,c)
    confirmed[0]=False
    with pytest.raises(PermissionError):
        e.approve(p,c)
    confirmed[0]=True
    with pytest.raises(PermissionError):
        e.approve(p,c)
    with pytest.raises(PermissionError):
        e.preview(g,c)
    next_ctx=replace(c,operation_id=uuid4())
    p2=e.preview(g,next_ctx)
    a=e.approve(p2,next_ctx)
    p3=e.preview(g,replace(c,operation_id=uuid4()))
    assert p3.preview_id!=p2.preview_id
    with pytest.raises(PermissionError):
        e.apply(a,next_ctx)


def test_confirmation_reentry_and_cross_thread_guard():
    observed=[]
    def confirm(p,c):
        try:
            e.preview(g,replace(c,operation_id=uuid4()))
        except PermissionError:
            observed.append("reentry blocked")
        return True
    e,c,g,*_=setup(confirm=confirm)
    def other_thread():
        try:
            e.preview(g,c)
        except PermissionError:
            observed.append("thread blocked")
    t=Thread(target=other_thread)
    t.start();t.join()
    p=e.preview(g,c)
    a=e.approve(p,c)
    assert observed==["thread blocked","reentry blocked"]
    assert e.apply(a,c).generation==1


def test_undo_invalidates_pending_preview_and_uses_fresh_operation():
    e,c,g,*_=setup()
    p=e.preview(g,c)
    e.apply(e.approve(p,c),c)
    f=e.draft.files[0]
    g2=ChangeSet(uuid4(),e.draft.workspace_id,None,1,e.draft.fingerprint,
        (ChangeEntry(ChangeOperation.REPLACE,f,replace(f,content=b"later")),))
    c2=replace(c,operation_id=uuid4())
    p2=e.preview(g2,c2)
    a2=e.approve(p2,c2)
    with pytest.raises(PermissionError):
        e.undo(c,expected_generation=1)
    c3=replace(c,operation_id=uuid4())
    assert e.undo(c3,expected_generation=1).generation==2
    with pytest.raises(PermissionError):
        e.apply(a2,c2)
    with pytest.raises(PermissionError):
        e.redo(c3,expected_generation=2)
    assert e.redo(replace(c,operation_id=uuid4()),expected_generation=2).generation==3
