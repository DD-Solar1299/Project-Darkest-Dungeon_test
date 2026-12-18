"""Initial read-only service protocols; no concrete adapter or UI dependency."""
from typing import Protocol
from uuid import UUID

from dd_viewer.shared.contracts.context import RequestContext, ChangePreview
from dd_viewer.shared.contracts.query import Page, Query, Resolution
from dd_viewer.shared.contracts.result import RecordSnapshot, Result
from dd_viewer.shared.models.identity import RecordRef, SourceRef, SourceType


class SourceReadService(Protocol):
    def list(self, context: RequestContext) -> Result[tuple[SourceRef, ...]]: ...
    def validate(self, source_id: UUID, context: RequestContext) -> Result[SourceRef]: ...


class IndexReadService(Protocol):
    def get(self, ref: RecordRef, context: RequestContext) -> Result[RecordSnapshot]: ...
    def resolve(self, entity_type: str, data_id: str, source_id: UUID | None, context: RequestContext) -> Result[Resolution]: ...


class SearchReadService(Protocol):
    def search(self, query: Query, context: RequestContext) -> Result[Page[RecordSnapshot]]: ...


class LocalizationReadService(Protocol):
    def resolve(self, ref: RecordRef, language: str, context: RequestContext) -> Result[str]: ...


class LocalizationEditPreviewService(Protocol):
    """Separate preview capability; actual write belongs to A13/I08 and is not enabled."""
    def preview(self, ref: RecordRef, language: str, proposed_value: str, context: RequestContext) -> Result[ChangePreview]: ...
