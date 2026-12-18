"""I12/A19 pure safe task and issue projections."""
from dataclasses import replace
from uuid import uuid4
from dd_viewer.backend.services.common.diagnostics import DiagnosticService
from dd_viewer.backend.runtime.diagnostic_storage import SessionDiagnosticStorage
from dd_viewer.shared.contracts.task import TaskRef,TaskState,TaskEvent,accept_transition
from dd_viewer.shared.contracts.read_session import ReadOperation,SourceRow,SourceUpdate
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,RevisionContext
from dd_viewer.shared.errors import ErrorCode,ErrorCategory,Severity,ErrorInfo


def task(service,sid,rev,result,*,op=ReadOperation.REFRESH,generation=0):
    ref=TaskRef(uuid4(),TaskState.QUEUED,generation,RevisionContext(source_revision=rev))
    assert service.record_task(TaskEvent(ref,0,"task.queued"),op,sid).status is ResultStatus.OK
    assert service.record_task(TaskEvent(replace(ref,state=TaskState.RUNNING),1,"task.running"),op,sid).status is ResultStatus.OK
    terminal={ResultStatus.OK:TaskState.SUCCEEDED,ResultStatus.PARTIAL:TaskState.PARTIAL,
        ResultStatus.ERROR:TaskState.FAILED,ResultStatus.CANCELLED:TaskState.CANCELLED}[result.status]
    event=TaskEvent(replace(ref,state=terminal),3,"task.end",result_ref=ref.operation_id)
    result=replace(result,operation_id=ref.operation_id)
    assert service.record_task(event,op,sid,result).status is ResultStatus.OK
    return event,result


def warning(key="source.refresh_not_published"):
    return Result(ResultStatus.PARTIAL,warnings=(ErrorInfo(ErrorCode.IO_ERROR,ErrorCategory.SOURCE,Severity.WARNING,key),))


def success(sid,rev):
    ref=SourceRef(sid,SourceType.USER_CUSTOM,uuid4(),rev,SourceStatus.CANDIDATE)
    return Result(ResultStatus.OK,SourceUpdate((SourceRow(ref,"private path",SourceStatus.CANDIDATE,"READY",1),),
        message_key="source.refresh_committed"))


def test_issue_dedup_delete_logs_independent_and_exact_resolution():
    service=DiagnosticService(SessionDiagnosticStorage())
    sid,other=uuid4(),uuid4()
    task(service,sid,0,warning())
    task(service,sid,0,warning(),generation=1)
    task(service,other,0,warning())
    snapshot=service.snapshot().data
    assert snapshot.issue_count==2
    issue=service.list_errors(sid).data[0]
    assert issue.occurrences==2 and issue.first_at<=issue.last_at
    assert service.delete_logs(None,confirmed=False).status is ResultStatus.ERROR
    assert service.delete_logs(None,confirmed=True).data.logs==()
    assert service.snapshot().data.issue_count==2
    task(service,sid,1,success(sid,1))
    assert service.snapshot().data.issue_count==2
    task(service,sid,0,Result(ResultStatus.OK))
    assert service.snapshot().data.issue_count==2
    task(service,sid,0,success(sid,0))
    assert service.snapshot().data.issue_count==1 and not service.list_errors(sid).data
    assert service.list_errors(other).data
    assert any(i.issue_id==issue.issue_id and i.resolved_at for i in service.snapshot().data.issues)


def test_redaction_unknown_targets_and_log_limits():
    service=DiagnosticService(SessionDiagnosticStorage(),log_limit=3,task_limit=2)
    error=ErrorInfo(ErrorCode.IO_ERROR,ErrorCategory.IO,Severity.ERROR,"C:/private/token",
        safe_context={"secret":"unnecessary raw text"})
    for _ in range(3):
        task(service,None,None,Result(ResultStatus.ERROR,errors=(error,)),op=ReadOperation.PREVIEW)
    data=service.snapshot().data
    assert data.issue_count==3 and len(data.logs)==3 and len(data.tasks)==2 and data.log_truncated
    assert "C:/private" not in repr(data) and "unnecessary" not in repr(data)
    assert all(i.message_key=="diagnostics.redacted" for i in data.issues)
    issue_count=data.issue_count
    service.delete_logs((data.logs[0].log_id,),confirmed=True)
    assert len(service.snapshot().data.logs)==2 and service.snapshot().data.issue_count==issue_count


def test_transition_result_binding_and_coverage_not_error():
    service=DiagnosticService(SessionDiagnosticStorage())
    sid=uuid4()
    event,result=task(service,sid,0,warning("search.coverage_unknown"),op=ReadOperation.SEARCH)
    assert service.snapshot().data.issue_count==0
    assert service.record_task(event,ReadOperation.SEARCH,sid,result).status is ResultStatus.ERROR
    assert not accept_transition(TaskState.SUCCEEDED,TaskState.RUNNING)
    assert accept_transition(TaskState.CANCEL_REQUESTED,TaskState.SUCCEEDED)
    ref=TaskRef(uuid4(),TaskState.QUEUED,0,RevisionContext())
    service.record_task(TaskEvent(ref,0,"task.queued"),ReadOperation.SEARCH,None)
    final=TaskEvent(replace(ref,state=TaskState.SUCCEEDED),3,"task.done",result_ref=ref.operation_id)
    assert service.record_task(final,ReadOperation.SEARCH,None,Result(ResultStatus.OK,operation_id=uuid4())).status is ResultStatus.ERROR
    assert service.record_task(final,ReadOperation.SEARCH,None,Result(ResultStatus.OK,operation_id=ref.operation_id)).status is ResultStatus.OK


def test_overflow_never_claims_known_zero():
    service=DiagnosticService(SessionDiagnosticStorage(),issue_limit=1)
    task(service,uuid4(),0,warning())
    task(service,uuid4(),0,warning())
    assert service.snapshot().data.issue_count is None
    service.delete_logs(None,confirmed=True)
    assert service.snapshot().data.issue_count is None
