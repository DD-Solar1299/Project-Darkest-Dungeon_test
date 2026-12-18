"""Read-only immutable snapshot protocol; no production effect API yet."""
from typing import Protocol
from dd_viewer.shared.models.workspace import WorkspaceRef,WorkspaceSnapshot
from dd_viewer.shared.models.validation import ValidationContext,ValidationReport
from dd_viewer.shared.contracts.result import Result

class WorkspaceSnapshotReader(Protocol):
    def get_snapshot(self,ref:WorkspaceRef) -> Result[WorkspaceSnapshot]: ...

class ValidationReader(Protocol):
    def validate(self,context:ValidationContext) -> Result[ValidationReport]: ...
