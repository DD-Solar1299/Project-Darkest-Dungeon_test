"""A06 read-only contract. Source scope derived by trusted adapter."""
from typing import Protocol,Callable
from uuid import UUID
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.related import RelationDirection
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.contracts.query import Query,Page,PageRequest
from dd_viewer.shared.contracts.result import Result,RecordSnapshot
from dd_viewer.shared.models.hero_list import HeroCandidateItem


class ViewerReadService(Protocol):
    def get_data_list(self,query:Query,*,allowed_sources:tuple[UUID,...],cancelled:Callable[[],bool]=lambda:False) -> Result[Page[RecordSnapshot|HeroCandidateItem]]: ...
    def get_data(self,ref:RecordRef,*,allowed_sources:tuple[UUID,...],expected_index_revision:int|None=None) -> Result[ViewerDetail]: ...


class RelationReadService(Protocol):
    def get_relations(self,ref:RecordRef,*,allowed_sources:tuple[UUID,...],direction:RelationDirection=RelationDirection.BOTH,
        target_type:str|None=None,page_request:PageRequest|None=None,expected_index_revision:int|None=None) -> Result: ...
