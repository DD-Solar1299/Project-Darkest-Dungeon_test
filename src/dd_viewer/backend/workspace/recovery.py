"""Volatile I08 recovery helpers mixed into the synthetic transaction store.
All state lives in memory. Trusted callbacks stand in for verified observation,
authorization and confirmation. No timer, OS lock, durable restart or GC.
"""
from dataclasses import replace
from math import isfinite
from uuid import uuid4
from threading import get_ident
from datetime import datetime
from dd_viewer.shared.models.workspace import WorkspaceDraft,WorkspaceRef,files_fingerprint,_digest
from dd_viewer.shared.models.identity import require_uuid
from dd_viewer.shared.models.recovery import (AutosavePolicy,BackupPolicy,AutosaveStatus,AutosaveResult,RecoveryDraft,RestorePreview)
from dd_viewer.shared.models.transaction import JournalState,CommitReceipt,CurrentPointer
from dd_viewer.shared.contracts.context import RequestContext

MAX_RECOVERY_DRAFTS=32

class RecoveryMixin:
    def _init_recovery(self):
        self._recovery_drafts={}
        self._autosave_due={}
        self._backup_refs={}
        self._manual_backup_refs=set()
        self._retry_operations={}

    def recovery_drafts(self,uid):
        with self._lock:
            return tuple(self._recovery_drafts.get(uid,{}).values())

    def _valid_base(self,draft):
        old=self.current(draft.workspace_id)
        return draft.base_ref==(old.ref if old else None) and (
            old is None or draft.base_fingerprint==files_fingerprint(self._verified(old).files))

    def autosave_tick(self,draft,policy,*,now,created_at,authorize,checkpoint=lambda _:None):
        """Called by a trusted scheduler; first observation arms interval.
        No timer is started here. Failed attempt preserves all valid drafts.
        """
        if not isinstance(draft,WorkspaceDraft) or not isinstance(policy,AutosavePolicy):
            raise TypeError("typed draft/policy required")
        if type(now) not in (int,float) or not isfinite(now) or now<0:
            raise ValueError("monotonic clock required")
        if not isinstance(created_at,datetime) or created_at.utcoffset() is None:
            raise ValueError("aware timestamp required")
        uid=draft.workspace_id
        with self._lock:
            self._available(uid)
            if policy.minutes is None or not draft.dirty:
                self._autosave_due.pop(uid,None)
                return AutosaveResult(AutosaveStatus.OFF if policy.minutes is None else AutosaveStatus.CLEAN)
            if uid in self._writers:
                return AutosaveResult(AutosaveStatus.BUSY)
            if not self._valid_base(draft):
                return AutosaveResult(AutosaveStatus.STALE)
            prior=self._autosave_due.get(uid)
            if prior is None or prior[0]!=policy.minutes:
                self._autosave_due[uid]=(policy.minutes,now)
                return AutosaveResult(AutosaveStatus.NOT_DUE)
            if now<prior[1]:
                raise ValueError("clock moved backwards")
            if now-prior[1]<policy.minutes*60:
                return AutosaveResult(AutosaveStatus.NOT_DUE)
            self._autosave_due[uid]=(policy.minutes,now)
            rows=self._recovery_drafts.get(uid,{})
            for row in rows.values():
                if row.draft.fingerprint==draft.fingerprint:
                    return AutosaveResult(AutosaveStatus.UNCHANGED,row)
                if row.draft.base_ref==draft.base_ref and row.draft.generation>=draft.generation:
                    return AutosaveResult(AutosaveStatus.STALE)
            if len(rows)>=MAX_RECOVERY_DRAFTS:
                return AutosaveResult(AutosaveStatus.FAILED)
            self._writers[uid]=(get_ident(),uuid4())
        try:
            if authorize(draft) is not True:
                return AutosaveResult(AutosaveStatus.FAILED)
            rid=uuid4()
            row=RecoveryDraft(rid,draft,created_at,_digest([str(rid),draft.fingerprint.digest,created_at.isoformat()]))
            checkpoint(row)
            if authorize(draft) is not True:
                return AutosaveResult(AutosaveStatus.FAILED)
            with self._lock:
                if not self._valid_base(draft):
                    return AutosaveResult(AutosaveStatus.STALE)
                self._recovery_drafts.setdefault(uid,{})[rid]=row
            return AutosaveResult(AutosaveStatus.CAPTURED,row)
        except Exception:
            return AutosaveResult(AutosaveStatus.FAILED)
        finally:
            with self._lock:
                self._writers.pop(uid,None)

    def _cleanup_frozen(self,draft):
        self._cleanup_digest(draft.workspace_id,draft.fingerprint)

    def _cleanup_digest(self,uid,fingerprint):
        # Only exact frozen digest proves coverage here. Older unrelated
        # generations are kept until trusted lineage or explicit deletion.
        rows=self._recovery_drafts.get(uid,{})
        for rid,row in tuple(rows.items()):
            if row.draft.fingerprint==fingerprint:
                del rows[rid]

    def delete_recovery(self,uid,recovery_id,*,expected_fingerprint,confirm):
        """Synthetic explicit deletion of one volatile recovery descriptor."""
        require_uuid(uid,"workspace_id")
        require_uuid(recovery_id,"recovery_id")
        with self._lock:
            self._available(uid)
            if uid in self._writers:
                return False
            row=self._recovery_drafts.get(uid,{}).get(recovery_id)
            if row is None or row.fingerprint!=expected_fingerprint or row.compute()!=row.fingerprint:
                return False
            self._writers[uid]=(get_ident(),uuid4())
        try:
            if confirm(row) is not True:
                return False
            with self._lock:
                if self._recovery_drafts[uid].get(recovery_id)!=row:
                    return False
                del self._recovery_drafts[uid][recovery_id]
                return True
        finally:
            with self._lock:
                self._writers.pop(uid,None)

    def backup_refs(self,uid):
        with self._lock:
            refs=self._backup_refs.get(uid,set())|{r for r in self._manual_backup_refs if r.workspace_id==uid}
            return tuple(sorted(refs,key=lambda r:r.revision,reverse=True))

    def pin_backup(self,ref,*,confirm):
        if not isinstance(ref,WorkspaceRef):
            raise TypeError("exact committed ref required")
        lease=self.acquire_reader(ref.workspace_id,ref=ref)
        try:
            if confirm(lease.pointer) is not True:
                return False
            with self._lock:
                self._manual_backup_refs.add(ref)
            return True
        finally:
            self.release_reader(lease)

    def _retain_backups(self,uid,policy):
        if not policy.enabled:
            return
        refs=self._backup_refs.get(uid,set())
        protected={l.pointer.ref for l in self._readers.values() if l.pointer.ref.workspace_id==uid}
        protected|={r.draft.base_ref for r in self._recovery_drafts.get(uid,{}).values() if r.draft.base_ref is not None}
        protected|=self._manual_backup_refs
        current=self._pointers.get(uid)
        if current:
            protected.add(current.ref)
        for j in self._journal.values():
            if j.plan.workspace_id==uid and j.state in (JournalState.PREPARING,JournalState.PREPARED,JournalState.PROMOTED,JournalState.RECOVERY_REQUIRED,JournalState.INDEX_PENDING):
                protected.add(j.plan.proposed.ref)
                if j.plan.previous:
                    protected.add(j.plan.previous.ref)
        keep=set(sorted(refs-protected,key=lambda r:r.revision,reverse=True)[:policy.count])
        refs.intersection_update(keep|protected)
        # No snapshot bytes are deleted, even if a backup reference is retired.

    def preview_restore(self,current,*,backup_ref=None,recovery_id=None):
        """Pure candidate; never changes pointer or caller's current draft.
        Stale base is reported, never auto-applied. Current dirty content
        must already have an exact recovery copy before preview is offered.
        """
        if not isinstance(current,WorkspaceDraft) or (backup_ref is None)==(recovery_id is None):
            raise ValueError("one exact restore target required")
        uid=current.workspace_id
        with self._lock:
            self._available(uid)
            if uid in self._writers or not self._valid_base(current) or current.base_ref is None:
                raise ValueError("current committed base required")
            rows=self._recovery_drafts.get(uid,{})
            if current.dirty and not any(r.draft.fingerprint==current.fingerprint for r in rows.values()):
                raise ValueError("protect current dirty draft first")
            if backup_ref is not None:
                if backup_ref not in self.backup_refs(uid):
                    raise ValueError("unknown backup reference")
                lease=self.acquire_reader(uid,ref=backup_ref)
                try:
                    snap=self.read(lease)
                    files=snap.files
                    digest=snap.fingerprint
                finally:
                    self.release_reader(lease)
                stale=False
            else:
                row=rows.get(recovery_id)
                if row is None or row.compute()!=row.fingerprint:
                    raise ValueError("unknown or invalid recovery draft")
                files=row.draft.files
                digest=row.fingerprint
                stale=row.draft.base_ref!=current.base_ref
            candidate=replace(current,generation=current.generation+1,files=files)
            return RestorePreview(uid,current.base_ref,current.fingerprint,digest,candidate,stale)

    def reconcile(self,uid,transaction_id,*,observe,confirm):
        """Resolve only exact uncertain in-memory pointer + manifest + journal.
        Trusted observation must independently attest the exact pointer.
        Never choose an older revision or change a pointer by guessing.
        """
        require_uuid(uid,"workspace_id")
        require_uuid(transaction_id,"transaction_id")
        with self._lock:
            if uid in self._writers:
                from dd_viewer.backend.workspace.transaction import BusyError
                raise BusyError("workspace writer active")
            j=self._journal.get(transaction_id)
            if j is None or j.plan.workspace_id!=uid:
                raise ValueError("unknown transaction")
            if j.state in (JournalState.INDEX_PENDING,JournalState.COMPLETED) and self._pointers.get(uid)==j.plan.proposed and uid not in self._recovery:
                self._verified(j.plan.proposed)
                return CommitReceipt(j.plan,j.state,j.plan.proposed,j.reason)
            if uid not in self._recovery or j.state is not JournalState.RECOVERY_REQUIRED or j.validation_report_id is None:
                raise ValueError("not an eligible uncertain transaction")
            p=j.plan.proposed
            if self._pointers.get(uid)!=p:
                raise ValueError("pointer mismatch; manual recovery required")
            self._verified(p)
            self._writers[uid]=(get_ident(),uuid4())
        try:
            if observe(j)!=p or confirm(j) is not True or observe(j)!=p:
                raise ValueError("independent observation or confirmation unavailable")
            with self._lock:
                if self._journal.get(transaction_id)!=j or self._pointers.get(uid)!=p:
                    raise ValueError("journal or pointer changed")
                self._verified(p)
                self._change(j.plan,JournalState.INDEX_PENDING,reason="reconciled_index_pending")
                receipt=CommitReceipt(j.plan,JournalState.INDEX_PENDING,p,"reconciled_index_pending")
                self._update_receipt(receipt)
                self._cleanup_digest(uid,j.plan.draft_fingerprint)
                self._recovery.remove(uid)
                return receipt
        finally:
            with self._lock:
                self._writers.pop(uid,None)

    def _update_receipt(self,receipt):
        operation=receipt.plan.operation_id
        old=self._operations.get(operation)
        if old is not None:
            self._operations[operation]=(old[0],receipt)

    def retry_index(self,pointer,context,*,authorize,refresh):
        """Retry current exact committed revision only, never re-run save.
        Each retry operation is single-use, failure permits fresh operation.
        """
        if not isinstance(pointer,CurrentPointer) or not isinstance(context,RequestContext):
            raise TypeError("typed pointer and context required")
        uid=pointer.ref.workspace_id
        if context.scope!=str(uid) or context.capability!="workspace.index_retry" or context.session_id is None or authorize(context) is not True:
            raise PermissionError("exact retry authority required")
        with self._lock:
            self._available(uid)
            if self.current(uid)!=pointer:
                raise ValueError("stale retry pointer")
            if uid in self._writers:
                from dd_viewer.backend.workspace.transaction import BusyError
                raise BusyError("workspace writer active")
            prior=self._retry_operations.get(context.operation_id)
            if prior is not None:
                if prior[0]!=(pointer,context):
                    raise ValueError("retry operation payload conflict")
                if prior[1] is None:
                    from dd_viewer.backend.workspace.transaction import BusyError
                    raise BusyError("retry in progress")
                return prior[1]
            if context.operation_id in self._operations or len(self._retry_operations)>=4096:
                raise ValueError("retry operation collision or limit")
            j=self._journal[pointer.transaction_id]
            if j.state is not JournalState.INDEX_PENDING:
                raise ValueError("index not pending")
            self._writers[uid]=(get_ident(),context.operation_id)
            self._retry_operations[context.operation_id]=((pointer,context),None)
        try:
            try:
                ready=authorize(context) is True and refresh(pointer) is True
            except Exception:
                ready=False
            with self._lock:
                if self.current(uid)!=pointer:
                    raise ValueError("pointer changed")
                state=JournalState.COMPLETED if ready else JournalState.INDEX_PENDING
                reason=None if ready else "index_refresh_pending"
                self._change(j.plan,state,reason=reason)
                receipt=CommitReceipt(j.plan,state,pointer,reason)
                self._update_receipt(receipt)
                self._retry_operations[context.operation_id]=((pointer,context),receipt)
                return receipt
        finally:
            with self._lock:
                if self._retry_operations[context.operation_id][1] is None:
                    self._retry_operations.pop(context.operation_id,None)
                self._writers.pop(uid,None)
