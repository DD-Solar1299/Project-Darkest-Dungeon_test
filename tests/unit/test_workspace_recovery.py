"""Volatile recovery behavior; no OS storage, process restart or physical GC."""
from dataclasses import replace
from datetime import datetime,timezone
from uuid import uuid4
import pytest
from dd_viewer.shared.models.recovery import AutosavePolicy,BackupPolicy,AutosaveStatus
from dd_viewer.shared.models.transaction import JournalState
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.backend.workspace.transaction import MemoryTransactionStore,BusyError,RecoveryRequired,rebase_after_commit
from dd_viewer.shared.contracts.context import RequestContext
from test_workspace_transaction import draft,commit,initial,change,context

STAMP=datetime(2026,12,6,tzinfo=timezone.utc)

def tick(store,d,now,policy=AutosavePolicy(),**kw):
    opts=dict(now=now,created_at=STAMP,authorize=lambda _:True)
    opts.update(kw)
    return store.autosave_tick(d,policy,**opts)

def capture(store,d,at=0):
    assert tick(store,d,at).status is AutosaveStatus.NOT_DUE
    out=tick(store,d,at+300)
    assert out.status is AutosaveStatus.CAPTURED
    return out.recovery

@pytest.mark.parametrize("minutes",[1,3,5,10,15])
def test_autosave_interval_and_no_registry_effect(minutes):
    store=MemoryTransactionStore()
    d=draft()
    policy=AutosavePolicy(minutes)
    assert tick(store,d,0,policy).status is AutosaveStatus.NOT_DUE
    assert tick(store,d,minutes*60-1,policy).status is AutosaveStatus.NOT_DUE
    row=tick(store,d,minutes*60,policy)
    assert row.status is AutosaveStatus.CAPTURED
    assert row.recovery.draft==d and row.recovery.compute()==row.recovery.fingerprint
    assert store.current(d.workspace_id) is None and store.registry()==() and d.dirty
    assert tick(store,d,minutes*120,policy).status is AutosaveStatus.UNCHANGED
    assert tick(store,d,minutes*120+1,AutosavePolicy(None)).status is AutosaveStatus.OFF
    assert store.recovery_drafts(d.workspace_id)==(row.recovery,)

def test_autosave_failure_coalesce_and_retry_preserve_valid():
    store=MemoryTransactionStore()
    d=draft()
    first=capture(store,d)
    newer=change(d,b"new")
    def fail(_):
        assert tick(store,newer,600).status is AutosaveStatus.BUSY
        raise OSError("synthetic failure")
    assert tick(store,newer,600,checkpoint=fail).status is AutosaveStatus.FAILED
    assert store.recovery_drafts(d.workspace_id)==(first,)
    assert tick(store,newer,899).status is AutosaveStatus.NOT_DUE
    second=tick(store,newer,900).recovery
    assert second.draft==newer
    assert tick(store,d,1200).status is AutosaveStatus.UNCHANGED
    assert store.recovery_drafts(d.workspace_id)==(first,second)

def test_explicit_commit_cleans_only_exact_frozen_and_retains_newer():
    store=MemoryTransactionStore()
    d=draft()
    first=capture(store,d)
    later=change(d,b"later")
    second=tick(store,later,600).recovery
    r=commit(store,d)
    assert r.saved and store.recovery_drafts(d.workspace_id)==(second,)
    clean=rebase_after_commit(d,d,r)
    assert tick(store,clean,900).status is AutosaveStatus.CLEAN
    assert tick(store,later,1000).status is AutosaveStatus.STALE
    preview=store.preview_restore(clean,recovery_id=second.recovery_id)
    assert preview.stale_base and preview.result.files==later.files and preview.result.dirty
    assert store.current(d.workspace_id)==r.committed
    assert store.recovery_drafts(d.workspace_id)==(second,)

def test_explicit_recovery_delete_and_dirty_restore_protection():
    store=MemoryTransactionStore()
    d,r,clean=initial(store)
    changed=change(clean,b"two")
    rr=commit(store,changed)
    current=rebase_after_commit(changed,changed,rr)
    dirty=change(current,b"unsaved")
    with pytest.raises(ValueError):
        store.preview_restore(dirty,backup_ref=r.committed.ref)
    saved=capture(store,dirty)
    candidate=store.preview_restore(dirty,backup_ref=r.committed.ref)
    assert candidate.result.files==d.files and candidate.result.generation==dirty.generation+1
    assert candidate.result.base_ref==rr.committed.ref and candidate.result.dirty
    assert store.current(d.workspace_id)==rr.committed
    assert not store.delete_recovery(d.workspace_id,saved.recovery_id,expected_fingerprint=Fingerprint("a"*64),confirm=lambda _:True)
    assert not store.delete_recovery(d.workspace_id,saved.recovery_id,expected_fingerprint=saved.fingerprint,confirm=lambda _:False)
    assert store.delete_recovery(d.workspace_id,saved.recovery_id,expected_fingerprint=saved.fingerprint,confirm=lambda _:True)
    assert store.recovery_drafts(d.workspace_id)==()

def test_backup_retention_protects_readers_manual_and_recovery_references():
    store=MemoryTransactionStore()
    d,r,clean=initial(store)
    lease=store.acquire_reader(d.workspace_id)
    c=clean
    for i in range(1,3):
        edited=change(c,str(i).encode())
        rr=commit(store,edited,backup_policy=BackupPolicy(True,5))
        c=rebase_after_commit(edited,edited,rr)
        if i==1:
            manual=c.base_ref
            assert store.pin_backup(manual,confirm=lambda _:True)
    protected_draft=change(c,b"protected recovery")
    recovery=capture(store,protected_draft)
    for i in range(3,10):
        edited=change(c,str(i).encode())
        rr=commit(store,edited,backup_policy=BackupPolicy(True,5))
        c=rebase_after_commit(edited,edited,rr)
    refs={ref.revision for ref in store.backup_refs(d.workspace_id)}
    assert refs=={0,1,2,4,5,6,7,8}
    store.release_reader(lease)
    assert store.delete_recovery(d.workspace_id,recovery.recovery_id,expected_fingerprint=recovery.fingerprint,confirm=lambda _:True)
    edited=change(c,b"next")
    rr=commit(store,edited,backup_policy=BackupPolicy(True,5))
    assert {ref.revision for ref in store.backup_refs(d.workspace_id)}=={1,5,6,7,8,9}
    old=store.acquire_reader(d.workspace_id,ref=r.committed.ref)
    assert store.read(old).files==d.files
    store.release_reader(old)
    c=rebase_after_commit(edited,edited,rr)
    before=store.backup_refs(d.workspace_id)
    assert commit(store,change(c,b"off"),backup_policy=BackupPolicy(False,5)).saved
    assert store.backup_refs(d.workspace_id)==before

def test_backup_failed_commit_preserves_prior_references():
    store=MemoryTransactionStore()
    d,r,clean=initial(store)
    edited=change(clean,b"two")
    def fail(state,plan):
        if state is JournalState.PREPARED:
            raise OSError("fail")
    result=commit(store,edited,checkpoint=fail)
    assert result.state is JournalState.ABORTED
    assert store.backup_refs(d.workspace_id)==(r.committed.ref,)
    assert store.current(d.workspace_id)==r.committed

def test_reconcile_uncertain_requires_exact_evidence_and_is_idempotent():
    store=MemoryTransactionStore()
    d=draft()
    row=capture(store,d)
    ctx=context(d)
    def fail(state,plan):
        if state=="POINTER_SWITCHED":
            raise OSError("lost response")
    r=commit(store,d,ctx,checkpoint=fail)
    assert r.state is JournalState.RECOVERY_REQUIRED
    uid=d.workspace_id
    tx=r.plan.transaction_id
    with pytest.raises(ValueError):
        store.reconcile(uid,tx,observe=lambda _:None,confirm=lambda _:True)
    with pytest.raises(ValueError):
        store.reconcile(uid,tx,observe=lambda j:j.plan.proposed,confirm=lambda _:False)
    assert store.registry()==() and store.recovery_drafts(uid)==(row,)
    with pytest.raises(RecoveryRequired):
        store.current(uid)
    result=store.reconcile(uid,tx,observe=lambda j:j.plan.proposed,confirm=lambda _:True)
    assert result.saved and result.state is JournalState.INDEX_PENDING
    assert store.current(uid)==r.plan.proposed and store.recovery_required()==()
    assert store.recovery_drafts(uid)==() and len(store.registry())==1
    assert commit(store,d,ctx)==result
    assert store.reconcile(uid,tx,observe=lambda _:None,confirm=lambda _:False)==result

def test_reconcile_changed_observation_stays_blocked():
    store=MemoryTransactionStore()
    d=draft()
    def fail(state,plan):
        if state=="POINTER_SWITCHED":
            raise OSError("lost response")
    r=commit(store,d,checkpoint=fail)
    observed=iter((r.plan.proposed,None))
    with pytest.raises(ValueError):
        store.reconcile(d.workspace_id,r.plan.transaction_id,observe=lambda _:next(observed),confirm=lambda _:True)
    assert store.recovery_required()==(d.workspace_id,)

def retry_context(d):
    return RequestContext("synthetic-local","workspace.index_retry",str(d.workspace_id),uuid4(),uuid4())

def test_index_retry_replay_and_success_no_save_reexecution():
    store=MemoryTransactionStore()
    d=draft()
    ctx=context(d)
    r=commit(store,d,ctx,refresh=lambda _:False)
    p=r.committed
    calls=[]
    def fail(pointer):
        calls.append(pointer)
        raise OSError("index failure")
    c=retry_context(d)
    retry=store.retry_index(p,c,authorize=lambda _:True,refresh=fail)
    assert retry.saved and retry.state is JournalState.INDEX_PENDING
    assert store.retry_index(p,c,authorize=lambda _:True,refresh=fail)==retry and calls==[p]
    c2=retry_context(d)
    def ready(pointer):
        calls.append(pointer)
        with pytest.raises(BusyError):
            commit(store,d)
        return True
    done=store.retry_index(p,c2,authorize=lambda _:True,refresh=ready)
    assert done.state is JournalState.COMPLETED and store.current(d.workspace_id)==p
    assert store.retry_index(p,c2,authorize=lambda _:True,refresh=ready)==done
    assert calls==[p,p] and commit(store,d,ctx)==done
    with pytest.raises(ValueError):
        store.retry_index(p,retry_context(d),authorize=lambda _:True,refresh=ready)
    assert len(store.registry())==1

def test_index_retry_old_pointer_and_wrong_authority_rejected():
    store=MemoryTransactionStore()
    d=draft()
    r=commit(store,d,refresh=lambda _:False)
    current=rebase_after_commit(d,d,r)
    p=commit(store,change(current,b"two"),refresh=lambda _:False).committed
    with pytest.raises(ValueError):
        store.retry_index(r.committed,retry_context(d),authorize=lambda _:True,refresh=lambda _:True)
    with pytest.raises(PermissionError):
        store.retry_index(p,retry_context(d),authorize=lambda _:False,refresh=lambda _:True)
    assert store.current(d.workspace_id)==p

def test_policy_values_and_clock():
    assert AutosavePolicy().minutes==5 and BackupPolicy().count==10
    with pytest.raises(ValueError):
        AutosavePolicy(2)
    with pytest.raises(ValueError):
        BackupPolicy(True,3)
    store=MemoryTransactionStore()
    d=draft()
    tick(store,d,10)
    with pytest.raises(ValueError):
        tick(store,d,9)
