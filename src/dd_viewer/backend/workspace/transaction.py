"""I08 isolated, volatile transaction simulation; no filesystem operations.

Single in-process writer per workspace, immutable reader leases. No OS lock,
flush, durable journal, serialization, path safety, or production effect grant.
Trusted callbacks model A13 coordination and A14/A04 results only. No UI/MCP
or bootstrap wiring. Never instantiate as a production storage adapter.
"""
from dataclasses import replace
from dd_viewer.backend.workspace.recovery import RecoveryMixin
from dd_viewer.shared.models.recovery import BackupPolicy
from threading import RLock,get_ident
from uuid import uuid4
from dd_viewer.shared.models.identity import require_uuid,require_revision,require_text
from dd_viewer.shared.models.workspace import WorkspaceDraft,WorkspaceSnapshot,WorkspaceRef,files_fingerprint
from dd_viewer.shared.models.transaction import (JournalState,CurrentPointer,CommitPlan,JournalEntry,
    CommitReceipt,RegistryEntry,ReaderLease)
from dd_viewer.shared.models.validation import ValidationContext,ValidationScope,ValidationReport
from dd_viewer.shared.contracts.context import RequestContext

MAX_OPERATIONS=4096
MAX_READERS=1024


class BusyError(RuntimeError):
    pass


class RecoveryRequired(RuntimeError):
    pass


class MemoryTransactionStore(RecoveryMixin):
    def __init__(self):
        self._lock=RLock()
        self._writers={}
        self._readers={}
        self._pointers={}
        self._snapshots={}
        self._promoted={}
        self._journal={}
        self._operations={}
        self._recovery=set()
        self._init_recovery()

    def _verified(self,pointer):
        snapshot=self._snapshots.get(pointer.ref)
        if snapshot is None or snapshot.transaction_id!=pointer.transaction_id or snapshot.fingerprint!=pointer.manifest_fingerprint:
            self._recovery.add(pointer.ref.workspace_id)
            raise RecoveryRequired("pointer/manifest mismatch")
        return snapshot

    def _available(self,uid):
        if uid in self._recovery:
            raise RecoveryRequired("workspace recovery required")

    def current(self,uid):
        require_uuid(uid,"workspace_id")
        with self._lock:
            self._available(uid)
            p=self._pointers.get(uid)
            if p is not None:
                self._verified(p)
                j=self._journal.get(p.transaction_id)
                if j is None or j.plan.proposed!=p or j.state not in (JournalState.COMMITTED,JournalState.INDEX_PENDING,JournalState.COMPLETED):
                    if uid in self._writers:
                        raise BusyError("unconfirmed current pointer")
                    self._recovery.add(uid)
                    raise RecoveryRequired("unconfirmed current pointer")
            return p

    def registry(self):
        """Only verified current pointers with confirmed commit journal state.
        Ambiguous projects are reported separately, never silently registered.
        """
        with self._lock:
            rows=[]
            for uid,p in self._pointers.items():
                if uid in self._recovery:
                    continue
                try:
                    self._verified(p)
                except RecoveryRequired:
                    continue
                j=self._journal.get(p.transaction_id)
                if j is None or j.plan.proposed!=p or j.state not in (
                    JournalState.COMMITTED,JournalState.INDEX_PENDING,JournalState.COMPLETED):
                    # A live writer may have switched pointer but not marked
                    # COMMITTED yet; do not expose that unconfirmed revision.
                    if uid not in self._writers:
                        self._recovery.add(uid)
                    continue
                rows.append(RegistryEntry(p,j.state))
            return tuple(sorted(rows,key=lambda r:str(r.pointer.ref.workspace_id)))

    def recovery_required(self):
        with self._lock:
            return tuple(sorted(self._recovery,key=str))

    def journal(self,transaction_id):
        with self._lock:
            return self._journal.get(transaction_id)

    def orphan_transactions(self):
        with self._lock:
            return tuple(sorted(self._promoted,key=str))

    def acquire_reader(self,uid,*,ref=None):
        require_uuid(uid,"workspace_id")
        with self._lock:
            self._available(uid)
            p=self._pointers.get(uid)
            if p is None:
                raise LookupError("no committed revision")
            self._verified(p)
            if ref is not None and (not isinstance(ref,WorkspaceRef) or ref.workspace_id!=uid):
                raise ValueError("exact workspace revision required")
            if ref is not None and ref!=p.ref:
                snap=self._snapshots.get(ref)
                if snap is None:
                    raise LookupError("unknown committed revision")
                j=self._journal.get(snap.transaction_id)
                if j is None or j.plan.proposed.ref!=ref:
                    self._recovery.add(uid)
                    raise RecoveryRequired("historical journal mismatch")
                p=j.plan.proposed
            j=self._journal.get(p.transaction_id)
            if j is None or j.plan.proposed!=p or j.state not in (
                JournalState.COMMITTED,JournalState.INDEX_PENDING,JournalState.COMPLETED):
                raise BusyError("unconfirmed revision")
            self._verified(p)
            if len(self._readers)>=MAX_READERS:
                raise BusyError("reader limit")
            lease=ReaderLease(uuid4(),p)
            self._readers[lease.lease_id]=lease
            return lease

    def read(self,lease):
        with self._lock:
            if not isinstance(lease,ReaderLease) or self._readers.get(lease.lease_id)!=lease:
                raise PermissionError("unknown reader lease")
            return self._verified(lease.pointer)

    def release_reader(self,lease):
        with self._lock:
            if not isinstance(lease,ReaderLease) or self._readers.get(lease.lease_id)!=lease:
                raise PermissionError("unknown reader lease")
            del self._readers[lease.lease_id]

    def maintenance_blocked(self,uid):
        """Future delete/move/GC gate only; no destructive method is provided."""
        with self._lock:
            return uid in self._writers or uid in self._recovery or any(
                l.pointer.ref.workspace_id==uid for l in self._readers.values())

    def _change(self,plan,state,*,report_id=None,reason=None):
        prior=self._journal[plan.transaction_id]
        self._journal[plan.transaction_id]=replace(prior,state=state,
            validation_report_id=report_id if report_id is not None else prior.validation_report_id,reason=reason)

    def commit(self,draft,context,*,index_revision,ruleset_version,authorize,confirm,validate,observe_context,
               refresh,cancelled=lambda:False,checkpoint=lambda *_:None,backup_policy=BackupPolicy()):
        """Execute one synthetic transaction. Callbacks trusted, not DTO flags.
        authorize(context), confirm(plan,context) -> True; validate(snapshot,ctx)
        -> trusted ValidationReport. observe_context() -> (index_revision,ruleset_version).
        checkpoint(state,plan) models injected failures/cancellation, outside lock.
        refresh(pointer) is a synthetic caller result, not a direct A04 call.
        Same operation and exact request returns recorded outcome, no repeat effect.
        """
        if not isinstance(draft,WorkspaceDraft) or not isinstance(context,RequestContext):
            raise TypeError("typed draft and request required")
        uid=draft.workspace_id
        if context.scope!=str(uid) or context.capability!="workspace.commit" or context.session_id is None:
            raise PermissionError("exact commit scope required")
        require_revision(index_revision,"index revision")
        require_text(ruleset_version,"ruleset version")
        if not all(callable(f) for f in (authorize,confirm,validate,observe_context,refresh,cancelled,checkpoint)):
            raise TypeError("trusted composition required")
        if not isinstance(backup_policy,BackupPolicy):
            raise TypeError("typed backup policy required")
        signature=(context,draft.fingerprint,index_revision,ruleset_version,backup_policy)
        with self._lock:
            if context.operation_id in self._retry_operations:
                raise ValueError("operation already used for index retry")
            prior=self._operations.get(context.operation_id)
            if prior is not None:
                if prior[0]!=signature:
                    raise ValueError("operation payload conflict")
                if prior[1] is None:
                    raise BusyError("operation in progress")
                # Recheck current authority outside the lock below.
                existing=prior[1]
            else:
                existing=None
                self._available(uid)
                if uid in self._writers:
                    raise BusyError("workspace writer active")
                if len(self._operations)>=MAX_OPERATIONS:
                    raise BusyError("operation limit")
                self._writers[uid]=(get_ident(),context.operation_id)
                self._operations[context.operation_id]=(signature,None)
        if existing is not None:
            if authorize(context) is not True:
                raise PermissionError("commit scope denied")
            return existing
        plan=None
        switched=False
        confirmed_commit=False
        receipt=None
        try:
            if authorize(context) is not True:
                raise PermissionError("commit scope denied")
            with self._lock:
                old=self.current(uid)
                if draft.base_ref!=(old.ref if old else None):
                    raise ValueError("stale base revision")
                if old is not None and draft.base_fingerprint!=files_fingerprint(self._verified(old).files):
                    raise ValueError("stale base fingerprint")
                if not draft.dirty:
                    raise ValueError("clean draft")
                tx=uuid4()
                rev=0 if old is None else old.ref.revision+1
                snapshot=WorkspaceSnapshot(WorkspaceRef(uid,rev),old.ref.revision if old else None,tx,draft.files)
                pointer=CurrentPointer(snapshot.ref,tx,snapshot.fingerprint)
                plan=CommitPlan(context.operation_id,tx,uid,old,draft.generation,draft.fingerprint,pointer,index_revision,ruleset_version)
                self._journal[tx]=JournalEntry(plan,JournalState.PREPARING)
            checkpoint(JournalState.PREPARING,plan)
            if cancelled():
                raise InterruptedError("cancelled")
            if confirm(plan,context) is not True:
                raise PermissionError("confirmation denied")
            vc=ValidationContext(uid,draft.base_ref,draft.generation,snapshot.fingerprint,
                index_revision,ruleset_version,ValidationScope.INTEGRATION)
            report=validate(snapshot,vc)
            if not isinstance(report,ValidationReport) or report.context!=vc or not report.save_allowed:
                raise ValueError("save validation blocked or stale")
            require_uuid(report.report_id,"validation report")
            def recheck():
                if cancelled():
                    raise InterruptedError("cancelled")
                if authorize(context) is not True or observe_context()!=(index_revision,ruleset_version):
                    raise PermissionError("authority or validation context changed")
                if snapshot.fingerprint!=pointer.manifest_fingerprint:
                    raise ValueError("staged manifest changed")
                with self._lock:
                    if self.current(uid)!=old:
                        raise ValueError("current pointer changed")
            recheck()
            with self._lock:
                self._change(plan,JournalState.PREPARED,report_id=report.report_id)
                if old is not None and backup_policy.enabled:
                    self._backup_refs.setdefault(uid,set()).add(old.ref)
            checkpoint(JournalState.PREPARED,plan)
            recheck()
            with self._lock:
                self._promoted[tx]=snapshot
                self._change(plan,JournalState.PROMOTED)
            checkpoint(JournalState.PROMOTED,plan)
            recheck()
            with self._lock:
                # Logical commit point in memory ONLY. No claim of durable atomic replace.
                if snapshot.ref in self._snapshots:
                    raise ValueError("revision identity already exists")
                self._snapshots[snapshot.ref]=snapshot
                self._pointers[uid]=pointer
                self._promoted.pop(tx)
                switched=True
            # Simulate a failure after pointer switch but before journal confirmation.
            checkpoint("POINTER_SWITCHED",plan)
            with self._lock:
                self._verified(pointer)
                self._change(plan,JournalState.COMMITTED)
                confirmed_commit=True
                self._retain_backups(uid,backup_policy)
                self._cleanup_frozen(draft)
            try:
                checkpoint(JournalState.COMMITTED,plan)
                ready=refresh(pointer) is True
            except Exception:
                ready=False
            with self._lock:
                state=JournalState.COMPLETED if ready else JournalState.INDEX_PENDING
                self._change(plan,state,reason=None if ready else "index_refresh_pending")
            receipt=CommitReceipt(plan,state,pointer,None if ready else "index_refresh_pending")
        except BaseException as exc:
            with self._lock:
                if plan is not None:
                    if confirmed_commit:
                        state=JournalState.INDEX_PENDING
                        self._change(plan,state,reason="post_commit_interrupted")
                        receipt=CommitReceipt(plan,state,plan.proposed,"post_commit_interrupted")
                    elif switched:
                        self._recovery.add(uid)
                        self._change(plan,JournalState.RECOVERY_REQUIRED,reason="pointer_confirmation_unknown")
                        receipt=CommitReceipt(plan,JournalState.RECOVERY_REQUIRED,None,"pointer_confirmation_unknown")
                    else:
                        # Promoted orphan remains isolated by transaction identity.
                        self._change(plan,JournalState.ABORTED,reason="cancelled" if isinstance(exc,InterruptedError) else "precommit_failed")
                        receipt=CommitReceipt(plan,JournalState.ABORTED,None,self._journal[plan.transaction_id].reason)
            if plan is None or not isinstance(exc,Exception):
                raise
        finally:
            with self._lock:
                if receipt is None:
                    self._operations.pop(context.operation_id,None)
                else:
                    self._operations[context.operation_id]=(signature,receipt)
                self._writers.pop(uid,None)
        return receipt


def rebase_after_commit(frozen,current,receipt):
    """Pure draft reconciliation, never clears edits made after freeze.
    Trusted caller must establish current as descendant of frozen in its session.
    No session wiring, undo history migration, or recovery authority.
    """
    if not isinstance(frozen,WorkspaceDraft) or not isinstance(current,WorkspaceDraft) or not isinstance(receipt,CommitReceipt):
        raise TypeError("typed inputs required")
    if (not receipt.saved or receipt.plan.draft_fingerprint!=frozen.fingerprint or
        receipt.plan.workspace_id!=frozen.workspace_id or receipt.plan.generation!=frozen.generation or
        current.workspace_id!=frozen.workspace_id or current.base_ref!=frozen.base_ref or
        current.base_fingerprint!=frozen.base_fingerprint or current.generation<frozen.generation or
        (current.generation==frozen.generation and current!=frozen)):
        raise ValueError("unrelated draft or unconfirmed commit")
    p=receipt.committed
    if p!=receipt.plan.proposed or receipt.plan.previous is not None and receipt.plan.previous.ref!=frozen.base_ref:
        raise ValueError("receipt pointer mismatch")
    if (receipt.plan.previous is None)!=(frozen.base_ref is None):
        raise ValueError("receipt base mismatch")
    snap=WorkspaceSnapshot(p.ref,frozen.base_ref.revision if frozen.base_ref else None,p.transaction_id,frozen.files)
    if p.ref.workspace_id!=frozen.workspace_id or p.transaction_id!=receipt.plan.transaction_id or snap.fingerprint!=p.manifest_fingerprint:
        raise ValueError("receipt manifest mismatch")
    return replace(current,base_ref=p.ref,base_fingerprint=files_fingerprint(frozen.files))
