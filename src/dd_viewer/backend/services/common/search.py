"""A05 facade depends on A04 only. History and preferences remain A11."""
from typing import Protocol
from dd_viewer.shared.contracts.query import Query, PageRequest


class SearchIndex(Protocol):
    def search(self, query: Query, *, allowed_sources): ...


class SearchService:
    def __init__(self,index: SearchIndex):
        self._index=index

    def search(self,query,*,allowed_sources):
        return self._index.search(query,allowed_sources=allowed_sources)

    def suggest(self,prefix,*,allowed_sources,source_filter=None,language="english",limit=10):
        if type(limit) is not int or not 1<=limit<=10 or not isinstance(prefix,str) or not prefix.strip():
            raise ValueError("nonempty prefix and bounded suggestion limit required")
        return self.search(Query("GLOBAL",language,source_filter=source_filter,text=prefix,
            filters={"field":"data_id","match_mode":"prefix"},page_request=PageRequest(limit)),allowed_sources=allowed_sources)
