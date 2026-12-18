"""A13 synthetic edit session: trusted local adapter callbacks only.

Not exposed by bootstrap, UI, MCP or any physical writer. Callbacks are injected
by a trusted composition boundary, not by a DTO or remote request. Single owner
thread; callbacks cannot reenter an effect. In-memory grants expire on close.
"""
from dataclasses import dataclass
from threading import get_ident
from time import monotonic
from secrets import token_urlsafe
from uuid import uuid4
from math import isfinite
from dd_viewer.shared.models.identity import Fingerprint,require_uuid,require_revision
from dd_viewer.shared.models.workspace import WorkspaceDraft,_digest
from dd_viewer.shared.models.changes import ChangeSet,ChangeSummary,DraftChangePreview,ChangeOperation
from dd_viewer.shared.contracts.context import RequestContext,ApprovalRef
from dd_viewer.backend.workspace.changes import project_changes,project_entries,history_cost

MAX_GROUPS=100
MAX_HISTORY_BYTES=32*1024*1024
# Candidate session/approval limits; no durable token protocol.
MAX_OPERATIONS=4096
APPROVAL_TTL=120.0
PURPOSE="workspace.draft.apply"


@dataclass(frozen=True,slots=True)
class _Pending:
    preview: DraftChangePreview
    changes: ChangeSet
    result: WorkspaceDraft
    context: RequestContext
    expires: float
    cost: int


class DraftEditSession:
    def __init__(self,draft,*,session_id,authorize,confirm,observe_dependencies,clock=monotonic):
        if not isinstance(draft,WorkspaceDraft) or not all(callable(f) for f in (authorize,confirm,observe_dependencies,clock)):
            raise TypeError("trusted synthetic composition required")
        require_uuid(session_id,"session_id")
        self._owner=get_ident()
        self._draft=draft
        self._session=session_id
        self._authorize=authorize
        self._confirm=confirm
        self._dependencies=observe_dependencies
        self._clock=clock
        self._pending=None
        self._grant=None
        self._operations=set()
        self._known_ids={f.file_id for f in draft.files}
        self._undo=[]
        self._redo=[]
        self._closed=False
        self._busy=False

    @property
    def draft(self):
        return self._draft

    @property
    def history_groups(self):
        return len(self._undo)+len(self._redo)

    @property
    def history_bytes(self):
        return sum(cost for _,cost in self._undo+self._redo)

    @property
    def can_undo(self):
        return bool(self._undo) and not self._closed

    @property
    def can_redo(self):
        return bool(self._redo) and not self._closed

    def _guard(self):
        if get_ident()!=self._owner or self._closed or self._busy:
            raise PermissionError("session unavailable")

    def _external(self,callback,*args):
        self._busy=True
        try:
            return callback(*args)
        finally:
            self._busy=False

    def _check_context(self,context):
        self._guard()
        if (not isinstance(context,RequestContext) or context.session_id!=self._session or
            context.scope!=str(self._draft.workspace_id) or context.capability!="workspace.apply" or
            self._external(self._authorize,context) is not True):
            raise PermissionError("trusted local scope required")

    def _reserve(self,context):
        if context.operation_id in self._operations or len(self._operations)>=MAX_OPERATIONS:
            raise PermissionError("operation replay or session limit")
        self._operations.add(context.operation_id)

    def _now(self):
        value=self._external(self._clock)
        if type(value) not in (int,float) or not isfinite(value):
            raise PermissionError("clock unavailable")
        return value

    def _observation(self):
        value=self._external(self._dependencies,self._draft)
        if not isinstance(value,Fingerprint):
            raise PermissionError("dependency observation unavailable")
        return value

    def _invalidate(self):
        self._pending=None
        self._grant=None

    def preview(self,changes,context):
        self._check_context(context)
        # A new preview replaces older pending intent only after valid projection.
        cost=history_cost(changes) if isinstance(changes,ChangeSet) else 0
        if cost>MAX_HISTORY_BYTES:
            raise ValueError("change group exceeds reversible history limit")
        result=project_changes(self._draft,changes)
        if any(e.operation is ChangeOperation.ADD and e.file_id in self._known_ids for e in changes.entries):
            raise ValueError("previous copy identity cannot be reused in this session")
        dependency=self._observation()
        now=self._now()
        self._reserve(context)
        pid=uuid4()
        plan=_digest([str(pid),str(self._session),context.caller,context.capability,context.scope,
            str(context.operation_id),PURPOSE,changes.fingerprint.digest,result.fingerprint.digest,dependency.digest])
        summaries=tuple(ChangeSummary(e.operation,e.file_id,(e.before or e.after).path,
            e.before.fingerprint if e.before else None,e.after.fingerprint if e.after else None,
            len(e.before.content) if e.before else None,len(e.after.content) if e.after else None,e.span) for e in changes.entries)
        preview=DraftChangePreview(pid,self._draft.workspace_id,self._draft.base_ref,self._draft.generation,
            self._draft.fingerprint,result.fingerprint,dependency,plan,summaries)
        self._invalidate()
        self._pending=_Pending(preview,changes,result,context,now+APPROVAL_TTL,cost)
        return preview

    def _check_pending(self,preview,context):
        self._check_context(context)
        p=self._pending
        if p is None or p.preview!=preview or p.context!=context:
            raise PermissionError("unknown preview or context")
        try:
            if (self._now()>=p.expires or p.preview.input_fingerprint!=self._draft.fingerprint or
                p.preview.dependency_fingerprint!=self._observation()):
                raise PermissionError("expired or stale preview")
        except Exception:
            self._invalidate()
            raise
        return p

    def approve(self,preview,context):
        p=self._check_pending(preview,context)
        if self._grant is not None:
            raise PermissionError("approval already issued")
        try:
            if self._external(self._confirm,p.preview,context) is not True:
                raise PermissionError("explicit local confirmation required")
            self._check_pending(preview,context)
        except Exception:
            self._invalidate()
            raise
        # Existing ApprovalRef requires int; 0 for no base is disambiguated by
        # exact plan fingerprint and server-held preview with base_ref=None.
        grant=ApprovalRef(token_urlsafe(32),PURPOSE,context.operation_id,self._draft.workspace_id,
            self._draft.base_ref.revision if self._draft.base_ref else 0,p.preview.plan_fingerprint,context)
        self._grant=grant
        return grant

    def apply(self,approval,context):
        self._check_context(context)
        if not isinstance(approval,ApprovalRef) or self._grant is None or approval!=self._grant or self._pending is None:
            raise PermissionError("unknown or consumed approval")
        p=self._check_pending(self._pending.preview,context)
        # Recompute exact projection, then consume once at the in-memory effect.
        result=project_changes(self._draft,p.changes)
        if result!=p.result:
            self._invalidate()
            raise PermissionError("preview result changed")
        self._check_pending(p.preview,context)
        self._invalidate()
        self._known_ids.update(e.file_id for e in p.changes.entries)
        self._redo.clear()
        self._undo.append((p.changes,p.cost))
        while len(self._undo)>MAX_GROUPS or self.history_bytes>MAX_HISTORY_BYTES:
            self._undo.pop(0)
        self._draft=result
        return result

    def append_acquired(self,candidate):
        """Trusted I08 stage projection only; not an ordinary ADD or physical effect.
        Existing reversible lexical groups remain applicable to disjoint files.
        """
        self._guard()
        d=self._draft
        if not isinstance(candidate,WorkspaceDraft) or (candidate.workspace_id,candidate.base_ref,candidate.base_fingerprint,candidate.generation)!=(d.workspace_id,d.base_ref,d.base_fingerprint,d.generation+1):
            raise ValueError("stale acquisition projection")
        old={f.file_id:f for f in d.files}
        new={f.file_id:f for f in candidate.files}
        if not set(old)<set(new) or any(new[k]!=f for k,f in old.items()):
            raise ValueError("acquisition must only append")
        additions=[f for k,f in new.items() if k not in old]
        if any(f.file_id in self._known_ids or f.origin is None or f.fingerprint!=f.origin.file_ref.fingerprint for f in additions):
            raise ValueError("unverified or reused acquisition identity")
        self._invalidate()
        self._known_ids.update(f.file_id for f in additions)
        self._draft=candidate

    def cancel_preview(self):
        self._guard()
        self._invalidate()

    def _reverse(self,context,expected_generation,*,redo,max_growth=None):
        self._check_context(context)
        require_revision(expected_generation,"expected generation")
        if expected_generation!=self._draft.generation:
            raise ValueError("stale history generation")
        src,dst=(self._redo,self._undo) if redo else (self._undo,self._redo)
        if not src:
            raise ValueError("history unavailable")
        changes,cost=src[-1]
        if changes.workspace_id!=self._draft.workspace_id or changes.base_ref!=self._draft.base_ref:
            raise ValueError("history base mismatch")
        self._observation()
        result=project_entries(self._draft,changes.entries,reverse=not redo)
        if max_growth is not None and sum(len(f.content) for f in result.files)-sum(len(f.content) for f in self._draft.files)>max_growth:
            raise ValueError("volatile draft budget")
        self._reserve(context)
        self._invalidate()
        src.pop()
        dst.append((changes,cost))
        self._draft=result
        return result

    def undo(self,context,*,expected_generation,max_growth=None):
        return self._reverse(context,expected_generation,redo=False,max_growth=max_growth)

    def redo(self,context,*,expected_generation,max_growth=None):
        return self._reverse(context,expected_generation,redo=True,max_growth=max_growth)

    def close(self):
        self._guard()
        self._invalidate()
        self._undo.clear()
        self._redo.clear()
        self._operations.clear()
        self._known_ids.clear()
        self._closed=True
