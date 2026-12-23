"""Run API commands on the app's single read worker without disturbing UI panels."""
from __future__ import annotations

import queue
import threading
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, Qt, Signal

from dd_viewer.api.dispatcher import problem
from dd_viewer.shared.contracts.read_session import ReadCommand
from dd_viewer.shared.contracts.result import Result
from dd_viewer.shared.errors import ErrorCategory, ErrorCode


class BridgeExecutor:
    def __init__(self, bridge):
        self.bridge = bridge
        self.pending: dict = {}
        bridge.external_completed.connect(self._completed)

    @property
    def busy(self) -> bool:
        return bool(self.bridge.busy)

    def submit(self, command: ReadCommand, done: Callable[[Result], None]) -> None:
        if not self.bridge.accepting:
            done(problem(ErrorCode.CONFLICT, ErrorCategory.TASK, "api.app_busy", retryable=True))
            return
        task = self.bridge.submit(command, external=True)
        self.pending[task.operation_id] = done

    def _completed(self, event, result) -> None:
        done = self.pending.pop(event.task.operation_id, None)
        if done is not None:
            done(result)


class BackgroundCalls(QObject):
    """Runs slow folder reads one after another on a daemon thread, so neither the screens nor
    closing the app wait for them. Results come back on the thread that owns this object."""
    MAX_WAITING = 8
    _finished = Signal(object, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._jobs: queue.Queue = queue.Queue()
        self._waiting = 0
        self._thread: threading.Thread | None = None
        self._finished.connect(self._deliver, Qt.ConnectionType.QueuedConnection)

    def __call__(self, work: Callable[[], Any], done: Callable[[Any], None]) -> bool:
        if self._waiting >= self.MAX_WAITING:
            return False
        self._waiting += 1
        self._jobs.put((work, done))
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="dd1-api-folders", daemon=True)
            self._thread.start()
        return True

    def _run(self) -> None:
        while True:
            work, done = self._jobs.get()
            value = work()
            try:
                self._finished.emit(done, value)
            except RuntimeError:  # the app closed meanwhile
                return

    def _deliver(self, done, value) -> None:
        self._waiting -= 1
        done(value)
