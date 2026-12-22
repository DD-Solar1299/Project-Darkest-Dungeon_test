"""A19 -> I12 only; ingest trusted task facts, not raw user or exception text."""
from dataclasses import replace
from datetime import datetime,timezone
from uuid import uuid4,UUID
from dd_viewer.shared.models.diagnostics import DiagnosticLog,DiagnosticIssue,DiagnosticSnapshot,TaskSummary
from dd_viewer.shared.contracts.task import TaskEvent,TaskState,is_current,accept_transition
from dd_viewer.shared.contracts.read_session import ReadOperation,SourceUpdate
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.models.identity import require_uuid
from dd_viewer.shared.errors import Severity,ErrorCode,ErrorCategory,ErrorInfo

# Known service keys only. An arbitrary string could be a path, token or raw data.
SAFE_KEYS=frozenset(("worker.failed","worker.start_failed","worker.close_failed","session.invalid_command",
    "session.invalid_or_stale","session.access_denied","session.io_error","session.unsupported",
    "source.protected_or_invalid_path","source.preview_stale","source.removed_index_pending",
    "source.revalidate_failed","source.refresh_conflict","source.refresh_not_published","source.refresh_outcome_unknown",
    "source.file_partial","source.file_blocked",
    "search.source_unavailable","search.cursor_stale","search.query_unsupported","search.coverage_unknown",
    "viewer.exact_ref_required","viewer.scope_denied","viewer.index_stale","viewer.snapshot_stale","viewer.record_mismatch",
    "viewer.record_stale_revision","viewer.record_missing","viewer.record_unknown","viewer.relation_query","viewer.relation_cursor_stale",
    "viewer.relations_incomplete","viewer.raw_unavailable","viewer.raw_encoding","viewer.raw_preview_limited","viewer.relation_preview_limited",
    "localization.diagnostic_review","viewer.localization_binding_unknown","viewer.list_query","viewer.not_configured"))
RECOVERABLE_REFRESH=frozenset(("source.revalidate_failed","source.refresh_not_published","source.refresh_conflict","source.refresh_outcome_unknown",
    "source.file_partial","source.file_blocked"))
TERMINAL={ResultStatus.OK:TaskState.SUCCEEDED,ResultStatus.PARTIAL:TaskState.PARTIAL,
    ResultStatus.ERROR:TaskState.FAILED,ResultStatus.CANCELLED:TaskState.CANCELLED}


def now():
    return datetime.now(timezone.utc).isoformat()


def rejected():
    return Result(ResultStatus.ERROR,errors=(ErrorInfo(ErrorCode.INVALID_INPUT,ErrorCategory.TASK,Severity.ERROR,"diagnostics.invalid"),))


class DiagnosticService:
    def __init__(self,storage,*,log_limit=1000,task_limit=100,issue_limit=1000):
        if any(type(n) is not int or n<1 for n in (log_limit,task_limit,issue_limit)):
            raise ValueError("positive diagnostic limits required")
        self._s=storage
        self._log_limit,self._task_limit,self._issue_limit=log_limit,task_limit,issue_limit

    def snapshot(self):
        issues=tuple(sorted(self._s.issues.values(),key=lambda i:i.last_at,reverse=True))
        return Result(ResultStatus.OK,DiagnosticSnapshot(tuple(reversed(self._s.logs)),issues,
            tuple(reversed(tuple(self._s.tasks.values()))),None if self._s.issue_overflow else sum(i.resolved_at is None for i in issues),
            self._s.log_truncated))

    def list_errors(self,source_id=None):
        if source_id is not None:
            require_uuid(source_id,"source_id")
        return Result(ResultStatus.OK,tuple(i for i in self.snapshot().data.issues if i.resolved_at is None and
            (source_id is None or i.source_id==source_id)))

    def _append(self,stamp,severity,key,operation,operation_id,source_id,code=None,category=None,issue_id=None):
        self._s.logs.append(DiagnosticLog(uuid4(),stamp,severity,key,operation,operation_id,source_id,code,category,issue_id))
        if len(self._s.logs)>self._log_limit:
            del self._s.logs[:-self._log_limit]
            self._s.log_truncated=True

    def _report(self,error,stamp,operation,operation_id,source_id,revision):
        key=error.message_key if error.message_key in SAFE_KEYS else "diagnostics.redacted"
        # Coverage warnings aren't proof of an actual error. Only explicit failed
        # refresh/removal and ERROR diagnostics enter the unresolved collection.
        actionable=error.severity is Severity.ERROR or key in ("source.revalidate_failed","source.refresh_not_published","source.refresh_outcome_unknown","source.removed_index_pending","source.file_partial")
        issue_id=None
        if actionable:
            # Unknown targets cannot safely be equated. Do not merge all path errors.
            # File/record-specific diagnostics are not projected as source-wide equivalents.
            target=source_id if source_id is not None and key!="diagnostics.redacted" and error.file_ref is None and error.record_ref is None else operation_id
            identity=(operation,error.code,error.category,key,target,revision)
            old=self._s.issues.get(identity)
            if old is not None and old.resolved_at is not None:
                old=None
            if old is not None:
                issue=replace(old,last_at=stamp,occurrences=old.occurrences+1,last_operation_id=operation_id)
            else:
                issue=DiagnosticIssue(uuid4(),error.code,error.category,error.severity,key,operation,source_id,revision,
                    stamp,stamp,1,operation_id)
            if identity in self._s.issues or len(self._s.issues)<self._issue_limit:
                self._s.issues[identity]=issue
                issue_id=issue.issue_id
            else:
                self._s.issue_overflow=True
        self._append(stamp,error.severity,key,operation,operation_id,source_id,error.code,error.category,issue_id)

    def record_task(self,event,operation,source_id,result=None):
        if not isinstance(event,TaskEvent) or not isinstance(operation,ReadOperation):
            return rejected()
        if source_id is not None:
            require_uuid(source_id,"source_id")
        task=event.task
        prior=self._s.tasks.get(task.operation_id)
        if prior is None:
            if task.state is not TaskState.QUEUED or event.sequence!=0 or result is not None:
                return rejected()
        elif (prior.operation is not operation or prior.source_id!=source_id or not is_current(task,prior.task)
            or event.sequence<=prior.sequence or not accept_transition(prior.task.state,task.state)):
            return rejected()
        if task.state.terminal:
            if not isinstance(result,Result) or result.operation_id!=task.operation_id or TERMINAL[result.status] is not task.state:
                return rejected()
        elif result is not None:
            return rejected()
        stamp=now()
        self._s.tasks[task.operation_id]=TaskSummary(task,operation,source_id,event.sequence,event.progress,stamp)
        if len(self._s.tasks)>self._task_limit:
            for key,item in tuple(self._s.tasks.items()):
                if len(self._s.tasks)<=self._task_limit:
                    break
                if item.task.state.terminal and key!=task.operation_id:
                    del self._s.tasks[key]
        self._append(stamp,Severity.INFO,"task."+task.state.value.lower(),operation,task.operation_id,source_id)
        if result is not None:
            revision=task.revision_context.source_revision
            if (operation is ReadOperation.REFRESH and source_id is not None and result.status is ResultStatus.OK
                and isinstance(result.data,SourceUpdate) and result.data.message_key=="source.refresh_committed"
                and any(row.ref.source_id==source_id and row.ref.source_revision==revision and row.scan_state=="READY" for row in result.data.rows)):
                for key,issue in tuple(self._s.issues.items()):
                    if (issue.resolved_at is None and issue.operation is operation and issue.source_id==source_id
                        and issue.source_revision==revision and issue.message_key in RECOVERABLE_REFRESH):
                        self._s.issues[key]=replace(issue,resolved_at=stamp)
                        self._append(stamp,Severity.INFO,"diagnostics.resolved",operation,task.operation_id,source_id,issue_id=issue.issue_id)
            for error in (*result.warnings,*result.errors):
                self._report(error,stamp,operation,task.operation_id,source_id,revision)
        return Result(ResultStatus.OK,self.snapshot().data)

    def lifecycle_failure(self):
        error=ErrorInfo(ErrorCode.INTERNAL_ERROR,ErrorCategory.TASK,Severity.ERROR,"worker.close_failed")
        self._report(error,now(),None,uuid4(),None,None)
        return Result(ResultStatus.OK,self.snapshot().data)

    def delete_logs(self,ids,*,confirmed):
        if confirmed is not True or (ids is not None and (not isinstance(ids,tuple) or any(not isinstance(v,UUID) for v in ids))):
            return rejected()
        if ids is None:
            self._s.logs.clear()
        else:
            selected=set(ids)
            self._s.logs[:]=[log for log in self._s.logs if log.log_id not in selected]
        return Result(ResultStatus.OK,self.snapshot().data)
