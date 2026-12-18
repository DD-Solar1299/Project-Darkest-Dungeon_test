"""T04 synthetic transaction protocol, not OS durability or product acceptance."""
from dataclasses import replace
from uuid import uuid4
from threading import Thread,Event
import pytest
from dd_viewer.shared.models.workspace import WorkspaceFile,WorkspaceRef
from dd_viewer.shared.models.transaction import JournalState
from dd_viewer.shared.contracts.context import RequestContext
from dd_viewer.shared.models.validation import (RuleSpec,RuleObservation,RuleVerification,BlockingPolicy)
from dd_viewer.shared.errors import Severity
from dd_viewer.backend.validation.policy import evaluate
from dd_viewer.backend.workspace.draft import new_draft,open_snapshot,replace_bytes
from dd_viewer.backend.workspace.transaction import (MemoryTransactionStore,BusyError,RecoveryRequired,
    rebase_after_commit)


def draft():
    return new_draft(uuid4(),(WorkspaceFile(uuid4(),"file",b"one"),))


def context(d):
    return RequestContext("synthetic-local","workspace.commit",str(d.workspace_id),uuid4(),uuid4())


def report(snapshot,ctx,*,safe=True,game=True):
    specs=(RuleSpec("synthetic.safe","1","snapshot",ctx.scope,True,BlockingPolicy.SAVE_BLOCK),
        RuleSpec("synthetic.game","1","snapshot",ctx.scope,True,BlockingPolicy.EXPORT_BLOCK))
    obs=tuple(RuleObservation(s,RuleVerification.PASS if ok else RuleVerification.FAIL,Severity.INFO,(snapshot.fingerprint,))
        for s,ok in zip(specs,(safe,game)))
    return evaluate(ctx,specs,obs,catalog_complete=True)


def commit(store,d,ctx=None,**kw):
    opts=dict(index_revision=1,ruleset_version="synthetic-1",authorize=lambda _:True,confirm=lambda *_:True,
        validate=report,observe_context=lambda:(1,"synthetic-1"),refresh=lambda _:True)
    opts.update(kw)
    return store.commit(d,ctx or context(d),**opts)


def change(d,content):
    f=d.files[0]
    return replace_bytes(d,file_id=f.file_id,expected_generation=d.generation,expected_fingerprint=f.fingerprint,content=content)


def initial(store):
    d=draft()
    r=commit(store,d)
    assert r.saved and r.state is JournalState.COMPLETED
    return d,r,rebase_after_commit(d,d,r)


def test_first_commit_registry_revision_and_reader_lease():
    store=MemoryTransactionStore()
    d=draft()
    assert store.registry()==() and store.current(d.workspace_id) is None
    r=commit(store,d)
    assert r.saved and r.committed.ref==WorkspaceRef(d.workspace_id,0)
    assert store.registry()[0].pointer==r.committed
    lease=store.acquire_reader(d.workspace_id)
    old=store.read(lease)
    assert old.files==d.files and old.fingerprint==r.committed.manifest_fingerprint
    assert store.maintenance_blocked(d.workspace_id)
    updated=change(rebase_after_commit(d,d,r),b"two")
    r2=commit(store,updated)
    assert r2.saved and r2.committed.ref.revision==1 and len(store.registry())==1
    assert store.read(lease)==old and store.read(lease).files[0].content==b"one"
    new=store.acquire_reader(d.workspace_id)
    assert store.read(new).files[0].content==b"two"
    history=store.acquire_reader(d.workspace_id,ref=old.ref)
    assert store.read(history)==old
    for l in (lease,new,history):
        store.release_reader(l)
    assert not store.maintenance_blocked(d.workspace_id)
    with pytest.raises(PermissionError):
        store.read(lease)


@pytest.mark.parametrize("at",[JournalState.PREPARING,JournalState.PREPARED,JournalState.PROMOTED])
def test_precommit_failure_preserves_current_and_orphan(at):
    store=MemoryTransactionStore()
    d,r,clean=initial(store)
    changed=change(clean,b"two")
    def fail(state,plan):
        if state==at:
            raise OSError("synthetic failure")
    receipt=commit(store,changed,checkpoint=fail)
    assert not receipt.saved and receipt.state is JournalState.ABORTED
    assert store.current(d.workspace_id)==r.committed and store.registry()[0].pointer==r.committed
    assert store.journal(receipt.plan.transaction_id).state is JournalState.ABORTED
    assert (receipt.plan.transaction_id in store.orphan_transactions())==(at is JournalState.PROMOTED)
    assert commit(store,changed).saved
    assert d.files[0].content==b"one"


@pytest.mark.parametrize("case",["stale_base","base_digest","clean","scope","denied","no_confirmation","save_block","stale_report","index_changed"])
def test_stale_and_untrusted_inputs_cannot_publish(case):
    store=MemoryTransactionStore()
    d,r,clean=initial(store)
    edited=change(clean,b"two")
    ctx=context(edited)
    opts={}
    if case=="stale_base":
        edited=d
    elif case=="base_digest":
        from dd_viewer.shared.models.identity import Fingerprint
        edited=replace(edited,base_fingerprint=Fingerprint("a"*64))
    elif case=="clean":
        edited=clean
    elif case=="scope":
        ctx=replace(ctx,scope="other")
    elif case=="denied":
        opts["authorize"]=lambda _:False
    elif case=="no_confirmation":
        opts["confirm"]=lambda *_:False
    elif case=="save_block":
        opts["validate"]=lambda snap,vc:report(snap,vc,safe=False)
    elif case=="stale_report":
        opts["validate"]=lambda snap,vc:report(snap,replace(vc,index_revision=2))
    else:
        opts["observe_context"]=lambda:(2,"synthetic-1")
    if case in ("stale_base","base_digest","clean","scope","denied"):
        with pytest.raises((ValueError,PermissionError)):
            commit(store,edited,ctx,**opts)
    else:
        result=commit(store,edited,ctx,**opts)
        assert result.state is JournalState.ABORTED and not result.saved
    assert store.current(d.workspace_id)==r.committed
    assert not store.maintenance_blocked(d.workspace_id)


def test_game_rule_failure_does_not_block_safe_synthetic_commit():
    store=MemoryTransactionStore()
    d=draft()
    r=commit(store,d,validate=lambda snap,vc:report(snap,vc,game=False))
    assert r.saved and store.journal(r.plan.transaction_id).validation_report_id is not None


def test_pointer_switch_uncertain_blocks_normal_access_and_replay():
    store=MemoryTransactionStore()
    d,r,clean=initial(store)
    lease=store.acquire_reader(d.workspace_id)
    edited=change(clean,b"two")
    ctx=context(edited)
    def fail(state,plan):
        if state=="POINTER_SWITCHED":
            with pytest.raises(BusyError):
                store.current(d.workspace_id)
            assert store.registry()==()
            raise OSError("lost confirmation")
    receipt=commit(store,edited,ctx,checkpoint=fail)
    assert receipt.state is JournalState.RECOVERY_REQUIRED and not receipt.saved
    assert store.recovery_required()==(d.workspace_id,) and store.registry()==()
    with pytest.raises(RecoveryRequired):
        store.current(d.workspace_id)
    with pytest.raises(RecoveryRequired):
        store.acquire_reader(d.workspace_id)
    with pytest.raises(RecoveryRequired):
        commit(store,edited)
    assert commit(store,edited,ctx)==receipt
    assert store.read(lease).files[0].content==b"one"
    store.release_reader(lease)
    assert store.maintenance_blocked(d.workspace_id)


@pytest.mark.parametrize("failure",[False,True])
def test_post_commit_index_failure_is_saved_and_no_reexecution(failure):
    store=MemoryTransactionStore()
    d=draft()
    ctx=context(d)
    calls=[]
    def refresh(pointer):
        calls.append(pointer)
        if failure:
            raise OSError("index failed")
        return False
    r=commit(store,d,ctx,refresh=refresh)
    assert r.saved and r.state is JournalState.INDEX_PENDING
    assert store.current(d.workspace_id)==r.committed and store.registry()[0].state is JournalState.INDEX_PENDING
    assert commit(store,d,ctx,refresh=refresh)==r and len(calls)==1
    with pytest.raises(ValueError):
        commit(store,change(d,b"another"),ctx)
    with pytest.raises(PermissionError):
        commit(store,d,ctx,authorize=lambda _:False)


@pytest.mark.parametrize("point",[JournalState.PREPARING,JournalState.PREPARED,JournalState.PROMOTED,"POINTER_SWITCHED"])
def test_cancel_before_point_aborts_after_point_reports_saved(point):
    store=MemoryTransactionStore()
    d=draft()
    stop=[False]
    def checkpoint(state,plan):
        if state==point:
            stop[0]=True
    r=commit(store,d,cancelled=lambda:stop[0],checkpoint=checkpoint)
    assert r.saved==(point=="POINTER_SWITCHED")
    if not r.saved:
        assert r.state is JournalState.ABORTED and r.reason=="cancelled" and store.registry()==()


def test_parallel_independent_workspace_and_single_writer_reader():
    store=MemoryTransactionStore()
    d,r,clean=initial(store)
    edited=change(clean,b"two")
    other=draft()
    entered,release=Event(),Event()
    results=[]
    errors=[]
    def checkpoint(state,plan):
        if state is JournalState.PREPARED:
            entered.set()
            if not release.wait(5):
                raise RuntimeError("test timeout")
    def worker():
        try:
            results.append(commit(store,edited,checkpoint=checkpoint))
        except Exception as exc:
            errors.append(exc)
    thread=Thread(target=worker)
    thread.start()
    try:
        assert entered.wait(5)
        assert store.maintenance_blocked(d.workspace_id)
        with pytest.raises(BusyError):
            commit(store,edited)
        lease=store.acquire_reader(d.workspace_id)
        assert store.read(lease).files[0].content==b"one"
        assert commit(store,other).saved
        assert store.current(d.workspace_id)==r.committed
    finally:
        release.set()
        thread.join(5)
    assert not thread.is_alive() and not errors and results[0].saved
    assert store.read(lease).files[0].content==b"one"
    store.release_reader(lease)
    assert len(store.registry())==2


def test_frozen_generation_rebase_preserves_later_edits():
    store=MemoryTransactionStore()
    d=draft()
    later=change(d,b"later")
    r=commit(store,d)
    clean=rebase_after_commit(d,d,r)
    still_dirty=rebase_after_commit(d,later,r)
    assert not clean.dirty and still_dirty.dirty and still_dirty.generation==later.generation
    assert still_dirty.files==later.files and still_dirty.base_ref==r.committed.ref
    assert store.read(store.acquire_reader(d.workspace_id)).files==d.files
    with pytest.raises(ValueError):
        rebase_after_commit(d,replace(later,workspace_id=uuid4()),r)
    with pytest.raises(ValueError):
        rebase_after_commit(d,d,replace(r,committed=replace(r.committed,transaction_id=uuid4())))
