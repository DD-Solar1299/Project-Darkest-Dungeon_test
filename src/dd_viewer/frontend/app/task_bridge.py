"""Qt queued single-flight bridge; exact task lifecycle and diagnostic isolation."""
from collections import deque
from queue import Queue
from threading import Event,get_ident
from dataclasses import replace
from uuid import uuid4
import logging
from PySide6.QtCore import QObject,QThread,Signal,Slot,Qt
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation
from dd_viewer.shared.contracts.task import TaskRef,TaskEvent,TaskState,is_current,accept_transition
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.models.identity import RevisionContext
from dd_viewer.shared.errors import ErrorInfo,ErrorCategory,ErrorCode,Severity

TERMINAL={ResultStatus.OK:TaskState.SUCCEEDED,ResultStatus.PARTIAL:TaskState.PARTIAL,
    ResultStatus.ERROR:TaskState.FAILED,ResultStatus.CANCELLED:TaskState.CANCELLED}
# Short work on the registrations only. It never touches the index, so it may run at a safe point of a long
# REFRESH: folders can be picked and registered while another one is being read.
ASIDE=(ReadOperation.PREVIEW,ReadOperation.REGISTER)
WAKE=object()


def failed(key="worker.failed"):
    return Result(ResultStatus.ERROR,errors=(ErrorInfo(ErrorCode.INTERNAL_ERROR,ErrorCategory.TASK,Severity.ERROR,key),))


class _Thread(QThread):
    delivered=Signal(object,object)
    aside_delivered=Signal(object,object)
    quiet_delivered=Signal(object,object)
    close_failed=Signal()

    def __init__(self,factory,parent):
        super().__init__(parent)
        self.factory=factory
        self.queue=Queue()
        self.aside=deque()
        self.quiet=deque()

    def _run_quiet(self,session):
        """Pictures and the like: given up as soon as anything else waits for this thread."""
        while self.quiet:
            command=self.quiet.popleft()
            try:
                result=session.execute(command,lambda:not self.queue.empty()) if session is not None else failed("worker.start_failed")
            except Exception:
                logging.getLogger('dd_viewer').exception('Quiet read failed')
                result=failed()
            self.quiet_delivered.emit(command,result)

    def _run_aside(self,session):
        while self.aside:
            command=self.aside.popleft()
            try:
                result=session.execute(command,lambda:False) if session is not None else failed("worker.start_failed")
            except Exception:
                logging.getLogger('dd_viewer').exception('Read service task failed')
                result=failed()
            logging.getLogger('dd_viewer').info('Aside %s finished %s',command.operation.value,result.status.value)
            self.aside_delivered.emit(command,result)

    def _checkpoint(self,session,cancel):
        """``cancelled`` of a REFRESH. The scanner also asks from its reader threads; those must not run commands."""
        owner=get_ident()
        def asked():
            if self.aside and get_ident()==owner:
                self._run_aside(session)
            return cancel.is_set()
        return asked

    def run(self):
        session=None
        try:
            try:
                session=self.factory()
            except Exception:
                logging.getLogger('dd_viewer').exception('Read service initialization failed')
                session=None
            while True:
                job=self.queue.get()
                if job is None:
                    break
                if job is WAKE:
                    self._run_aside(session)
                    self._run_quiet(session)
                    continue
                task,command,cancel=job
                logging.getLogger('dd_viewer').info('Task %s %s started',task.operation_id,command.operation.value)
                self.delivered.emit(TaskEvent(replace(task,state=TaskState.RUNNING),1,"task.running"),None)
                try:
                    result=session.execute(command,self._checkpoint(session,cancel) if command.operation is ReadOperation.REFRESH else cancel.is_set) if session is not None else failed("worker.start_failed")
                    if not isinstance(result,Result):
                        result=failed()
                except Exception:
                    logging.getLogger('dd_viewer').exception('Read service task failed')
                    result=failed()
                logging.getLogger('dd_viewer').info('Task %s finished %s',task.operation_id,result.status.value)
                result=replace(result,operation_id=task.operation_id)
                self.delivered.emit(TaskEvent(replace(task,state=TERMINAL[result.status]),3,
                    "task."+TERMINAL[result.status].value.lower(),result_ref=task.operation_id),result)
        finally:
            if session is not None:
                try:
                    session.close()
                except Exception:
                    self.close_failed.emit()


class TaskBridge(QObject):
    event=Signal(object)
    completed=Signal(object,object)
    # Local API reads finish here instead of ``completed`` so UI panels never
    # treat an external read as a foreign change to their own projection.
    external_completed=Signal(object,object)
    aside_completed=Signal(object,object)      # (command, result) of ``submit_aside``
    quiet_completed=Signal(object,object)      # (command, result) of ``submit_quiet``
    diagnostics_changed=Signal()

    def __init__(self,factory,parent=None,*,diagnostics=None):
        super().__init__(parent)
        self.diagnostics=diagnostics
        self.diagnostics_available=diagnostics is not None
        self._thread=_Thread(factory,self)
        self._thread.delivered.connect(self._receive,Qt.ConnectionType.QueuedConnection)
        self._thread.aside_delivered.connect(self._receive_aside,Qt.ConnectionType.QueuedConnection)
        self._thread.quiet_delivered.connect(self.quiet_completed,Qt.ConnectionType.QueuedConnection)
        self._thread.close_failed.connect(self._close_failed,Qt.ConnectionType.QueuedConnection)
        self._thread.finished.connect(self._finished,Qt.ConnectionType.QueuedConnection)
        self._active=None
        self._aside=None
        self._command=None
        self._external=False
        self._cancel=None
        self._sequence=-1
        self._generation=0
        self._closing=False
        self._delivering_terminal=False
        self._thread.start()

    @property
    def busy(self):
        return self._active is not None

    @property
    def active(self):
        return self._active

    @property
    def activity(self):
        """(operation, called from outside the program) of the running task, or None."""
        return (self._command.operation,self._external) if self.busy else None

    @property
    def cancellable(self):
        return (self.busy and self._command.operation in (ReadOperation.REFRESH,ReadOperation.PREVIEW,ReadOperation.REGISTER,ReadOperation.SEARCH,ReadOperation.DETAIL,ReadOperation.VIEW_LIST,ReadOperation.HERO_DETAIL,ReadOperation.HERO_FILE,ReadOperation.HERO_BUILD,ReadOperation.HERO_CODEX,ReadOperation.HERO_SKINS,ReadOperation.HERO_SKIN_IMAGE,ReadOperation.LOC_FILES,ReadOperation.LOC_DIAGNOSE,ReadOperation.MODULE_READ,ReadOperation.ADD_MODS)
            and self._active.state is not TaskState.CANCEL_REQUESTED)

    @property
    def accepting(self):
        return not self._closing and not self._delivering_terminal and self._thread.isRunning() and not self.busy

    @property
    def accepting_aside(self):
        """True while a source is being read and a folder can still be looked at or registered."""
        return (self.busy and self._command.operation is ReadOperation.REFRESH and self._aside is None
            and not self._closing and not self._delivering_terminal and self._thread.isRunning())

    def submit_aside(self,command):
        if not isinstance(command,ReadCommand) or command.operation not in ASIDE or not self.accepting_aside:
            raise ValueError("worker unavailable or busy")
        self._aside=command
        self._thread.aside.append(command)
        self._thread.queue.put_nowait(WAKE)      # in case the reading ends before it is seen

    def submit_quiet(self,command):
        """A MODULE_READ that nobody waits for. The program does not count as busy, and it ends as CANCELLED
        when another command arrives; ask again later. False when something else is running now."""
        if not isinstance(command,ReadCommand) or command.operation is not ReadOperation.MODULE_READ:
            raise ValueError("only module reads can be quiet")
        if not self.accepting:
            return False
        self._thread.quiet.append(command)
        self._thread.queue.put_nowait(WAKE)
        return True

    @Slot(object,object)
    def _receive_aside(self,command,result):
        self._aside=None
        self.aside_completed.emit(command,result)

    def _diagnostic(self,event,result=None):
        if self.diagnostics is None:
            return
        try:
            source_id=self._command.source_id if self._command.operation in (ReadOperation.REFRESH,ReadOperation.REMOVE) else None
            response=self.diagnostics.record_task(event,self._command.operation,source_id,result)
            if response.status is not ResultStatus.OK:
                self.diagnostics_available=False
        except Exception:
            self.diagnostics_available=False
        self.diagnostics_changed.emit()

    def submit(self,command,*,external=False):
        if not isinstance(command,ReadCommand) or type(external) is not bool or not self.accepting:
            raise ValueError("worker unavailable or busy")
        source_revision=command.source_revision if command.operation in (ReadOperation.REFRESH,ReadOperation.REMOVE) else None
        task=TaskRef(uuid4(),TaskState.QUEUED,self._generation,RevisionContext(source_revision=source_revision,index_revision=command.expected_index_revision if command.operation in (ReadOperation.LOC_DIAGNOSE,ReadOperation.DETAIL,ReadOperation.HERO_DETAIL,ReadOperation.HERO_FILE,ReadOperation.HERO_BUILD,ReadOperation.HERO_CODEX,ReadOperation.HERO_SKINS,ReadOperation.HERO_SKIN_IMAGE) else None,
            record_revision=command.record_ref.record_revision if command.operation in (ReadOperation.DETAIL,ReadOperation.HERO_DETAIL,ReadOperation.HERO_FILE,ReadOperation.HERO_BUILD,ReadOperation.HERO_CODEX,ReadOperation.HERO_SKINS,ReadOperation.HERO_SKIN_IMAGE) else None))
        self._generation+=1
        self._active=task
        self._command=command
        self._external=external
        self._cancel=Event()
        self._sequence=0
        event=TaskEvent(task,0,"task.queued")
        # Queue before emitting synchronous UI events, while still on the UI thread.
        self._thread.queue.put_nowait((task,command,self._cancel))
        self._diagnostic(event)
        self.event.emit(event)
        return task

    def cancel(self,operation_id=None):
        if not self.busy or (operation_id is not None and operation_id!=self._active.operation_id):
            return False
        if self._active.state is TaskState.CANCEL_REQUESTED:
            return True
        if not self.cancellable:
            return False
        self._cancel.set()
        self._sequence=2
        self._active=replace(self._active,state=TaskState.CANCEL_REQUESTED)
        event=TaskEvent(self._active,2,"task.cancel_requested")
        self._diagnostic(event)
        self.event.emit(event)
        return True

    @Slot(object,object)
    def _receive(self,event,result):
        if not isinstance(event,TaskEvent) or self._active is None or not is_current(event.task,self._active):
            return
        if event.sequence<=self._sequence or not accept_transition(self._active.state,event.task.state):
            return
        if event.task.state.terminal:
            if (not isinstance(result,Result) or result.operation_id!=event.task.operation_id
                or TERMINAL[result.status] is not event.task.state or event.result_ref!=event.task.operation_id):
                return
        elif result is not None:
            return
        self._sequence=event.sequence
        self._active=event.task
        self._diagnostic(event,result)
        if not event.task.state.terminal:
            self.event.emit(event)
            return
        self._delivering_terminal=True
        external=self._external
        self._active=None
        self._command=None
        self._external=False
        self._cancel=None
        try:
            self.event.emit(event)
        finally:
            self._delivering_terminal=False
        (self.external_completed if external else self.completed).emit(event,result)

    @Slot()
    def _close_failed(self):
        if self.diagnostics is not None:
            try:
                if self.diagnostics.lifecycle_failure().status is not ResultStatus.OK:
                    self.diagnostics_available=False
            except Exception:
                self.diagnostics_available=False
            self.diagnostics_changed.emit()

    @Slot()
    def _finished(self):
        # Unexpected thread loss must release active UI intent with actual failure.
        if self._active is not None and not self._active.state.terminal:
            task=replace(self._active,state=TaskState.FAILED)
            result=replace(failed(),operation_id=task.operation_id)
            self._receive(TaskEvent(task,self._sequence+1,"task.failed",result_ref=task.operation_id),result)

    def shutdown(self):
        # Never destroy an active worker, force-stop or claim a cancelled commit.
        if self.busy or self._delivering_terminal or self._aside is not None:
            return False
        if not self._closing:
            self._closing=True
            if self._thread.isRunning():
                self._thread.queue.put_nowait(None)
        return self._thread.wait(1000)
