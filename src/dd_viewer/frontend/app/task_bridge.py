"""Qt queued bridge. Fixed single-flight read operations; SQLite created in worker."""
from queue import Queue
from threading import Event
from dataclasses import replace
from uuid import uuid4
from PySide6.QtCore import QObject,QThread,Signal,Slot,Qt
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.task import TaskRef,TaskEvent,TaskState,is_current
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.models.identity import RevisionContext
from dd_viewer.shared.errors import ErrorInfo,ErrorCategory,ErrorCode,Severity


def failed():
    return Result(ResultStatus.ERROR,errors=(ErrorInfo(ErrorCode.INTERNAL_ERROR,ErrorCategory.TASK,Severity.ERROR,"worker.failed"),))


class _Thread(QThread):
    delivered=Signal(object,object)

    def __init__(self,factory,parent):
        super().__init__(parent)
        self.factory=factory
        self.queue=Queue(maxsize=1)

    def run(self):
        session=None
        try:
            try:
                session=self.factory()
            except Exception:
                session=None
            while True:
                job=self.queue.get()
                if job is None:
                    break
                task,command,cancel=job
                self.delivered.emit(TaskEvent(replace(task,state=TaskState.RUNNING),1,"task.running"),None)
                try:
                    result=session.execute(command,cancel.is_set) if session else failed()
                    if not isinstance(result,Result):
                        result=failed()
                except Exception:
                    result=failed()
                terminal={ResultStatus.OK:TaskState.SUCCEEDED,ResultStatus.PARTIAL:TaskState.PARTIAL,
                    ResultStatus.ERROR:TaskState.FAILED,ResultStatus.CANCELLED:TaskState.CANCELLED}[result.status]
                result=replace(result,operation_id=task.operation_id)
                self.delivered.emit(TaskEvent(replace(task,state=terminal),3,"task."+terminal.value.lower()),result)
        finally:
            if session is not None:
                session.close()


class TaskBridge(QObject):
    event=Signal(object)
    completed=Signal(object,object)

    def __init__(self,factory,parent=None):
        super().__init__(parent)
        self._thread=_Thread(factory,self)
        self._thread.delivered.connect(self._receive,Qt.ConnectionType.QueuedConnection)
        self._active=None
        self._operation=None
        self._cancel=None
        self._sequence=-1
        self._generation=0
        self._closing=False
        self._thread.start()

    @property
    def busy(self):
        return self._active is not None

    def submit(self,command):
        if not isinstance(command,ReadCommand) or self.busy or self._closing:
            raise ValueError("worker unavailable or busy")
        task=TaskRef(uuid4(),TaskState.QUEUED,self._generation,RevisionContext())
        self._generation+=1
        self._active=task
        self._operation=command.operation
        self._cancel=Event()
        self._sequence=0
        self.event.emit(TaskEvent(task,0,"task.queued"))
        self._thread.queue.put_nowait((task,command,self._cancel))
        return task

    def cancel(self):
        if not self.busy or self._operation not in (ReadOperation.REFRESH,ReadOperation.SEARCH):
            return False
        if not self._cancel.is_set():
            self._cancel.set()
            self._sequence=2
            self.event.emit(TaskEvent(replace(self._active,state=TaskState.CANCEL_REQUESTED),2,"task.cancel_requested"))
        return True

    @Slot(object,object)
    def _receive(self,event,result):
        if self._active is None or not is_current(event.task,self._active) or event.sequence<=self._sequence:
            return
        self._sequence=event.sequence
        if not event.task.state.terminal:
            self.event.emit(event)
            return
        self._active=None
        self._operation=None
        self._cancel=None
        self.event.emit(event)
        self.completed.emit(event,result)

    def shutdown(self):
        # Never destroy a live worker on close. Caller keeps window alive if false.
        if self.busy:
            return False
        if not self._closing:
            self._closing=True
            self._thread.queue.put_nowait(None)
        return self._thread.wait(1000)
