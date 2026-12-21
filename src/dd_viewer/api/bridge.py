"""Run API commands on the app's single read worker without disturbing UI panels."""
from __future__ import annotations

from collections.abc import Callable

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
