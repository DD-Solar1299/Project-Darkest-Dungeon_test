"""Pure service boundaries. Importing does not construct services."""
from dd_viewer.shared.contracts.query import Query, PageRequest, PageCursor, Page, Resolution, ResolutionKind
from dd_viewer.shared.contracts.result import Result, ResultStatus, RecordSnapshot
from dd_viewer.shared.contracts.task import TaskRef, TaskEvent, TaskState, is_current
from dd_viewer.shared.contracts.context import RequestContext, ChangePreview, ApprovalRef, NavigationContext
