"""Pure P02 candidate-list projection and session-only selection intent.

Selection never grants compatibility, file access, staging or export. The caller
must invalidate this model on hero/index/source change; no durable plan storage.
"""
from dataclasses import dataclass
from dd_viewer.shared.models.hero_skins import SkinCandidate,SkinScanResult

SORT_KEYS=("name","hero","source","slot","compatibility")
CLASSIFICATIONS=("SAFE","SAFE_CUSTOM_FX","WARNING","CUSTOM_SPINE","UNKNOWN")
ISSUES=("NORMAL","WARNING","ERROR","UNKNOWN")

def folder_name(candidate):
    return candidate.relative_folder.rsplit("/",1)[-1]

def issue_status(candidate,source):
    # Inventory warning, not a claim of runtime incompatibility.
    if not source.complete or candidate.portrait_status=="NOT_OBSERVED_IN_INVENTORY":
        return "WARNING"
    return "UNKNOWN"

@dataclass(frozen=True,slots=True)
class SkinListFilter:
    text: str=""
    sort: str="name"
    descending: bool=False
    source_type: str=""
    source_id: str=""
    compatibility: str=""
    selection: str=""
    issue: str=""
    def __post_init__(self):
        if self.sort not in SORT_KEYS or self.compatibility not in ("",*CLASSIFICATIONS) or self.selection not in ("","selected","unselected") or self.issue not in ("",*ISSUES):
            raise ValueError("invalid skin list filter")

class SkinListSelection:
    def __init__(self):
        self.context=None
        self._selected={}
        self.report=None
        self._known={}
        self._sources={}
    @property
    def selected_ids(self):return frozenset(self._selected)
    @property
    def selected_candidates(self):return tuple(self._selected.values())
    def clear(self):
        self.context=None
        self._selected.clear()
        self.suspend()
    def suspend(self):
        self.report=None
        self._known={}
        self._sources={}
    def accept(self,report):
        if not isinstance(report,SkinScanResult):raise TypeError("skin scan result required")
        context=(report.hero_ref,report.index_revision)
        dropped=0
        if self.context!=context:
            dropped=len(self._selected)
            self.clear()
        self.context=context
        known={c.candidate_id:c for c in report.candidates}
        sources={row.source.source_id:row for row in report.sources}
        if len(known)!=len(report.candidates) or len(sources)!=len(report.sources):
            raise ValueError("ambiguous candidate identity")
        # A scoped reload must not discard selection in unrelated sources.
        # Never auto-rebind changed or missing candidates by path or slot.
        for cid,old in tuple(self._selected.items()):
            if old.source.source_id in sources and known.get(cid)!=old:
                del self._selected[cid]
                dropped+=1
        self.report=report
        self._known=known
        self._sources=sources
        return dropped
    def set_selected(self,ids,checked):
        if self.report is None or type(checked) is not bool:raise ValueError("current inventory required")
        ids=tuple(ids)
        if any(cid not in self._known for cid in ids):raise ValueError("unknown current candidate")
        for cid in ids:
            if checked:self._selected[cid]=self._known[cid]
            else:self._selected.pop(cid,None)
    def clear_selected(self):
        if self.report is None:raise ValueError("current inventory required")
        self._selected.clear()
    def visible(self,filters,hero_names=()):
        if self.report is None:return ()
        q=filters.text.strip().casefold()
        selected=self._selected
        def include(c):
            source=self._sources[c.source.source_id]
            if filters.source_type and c.source.source_type.value!=filters.source_type:return False
            if filters.source_id and str(c.source.source_id)!=filters.source_id:return False
            if filters.compatibility and c.classification!=filters.compatibility:return False
            if filters.issue and issue_status(c,source)!=filters.issue:return False
            if filters.selection=="selected" and c.candidate_id not in selected:return False
            if filters.selection=="unselected" and c.candidate_id in selected:return False
            # Actual localized hero names are supplied by current exact picker/card.
            # Source mod_id is a registered ID, not an invented title.
            values=(c.target_hero.data_id,*hero_names,folder_name(c),c.relative_folder,str(c.candidate_id),
                c.source.source_type.value,c.source.mod_id or "",str(c.source.source_id),c.original_slot)
            return not q or any(q in value.casefold() for value in values if isinstance(value,str))
        def key(c):
            return {"name":folder_name(c),"hero":c.target_hero.data_id,"source":c.source.source_type.value+"|"+(c.source.mod_id or "")+"|"+str(c.source.source_id),
                "slot":c.original_slot,"compatibility":c.classification}[filters.sort].casefold()
        # Stable ID tie breaker, independent of discovery order.
        rows=sorted((c for c in self._known.values() if include(c)),key=lambda c:str(c.candidate_id))
        return tuple(sorted(rows,key=key,reverse=filters.descending))
