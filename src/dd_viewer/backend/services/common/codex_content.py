"""A06 consumes A08 direct incoming references and A04 exact records."""
from dd_viewer.shared.models.hero_codex import CodexContent
from dd_viewer.shared.models.related import RelationDirection
from dd_viewer.shared.contracts.query import PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.backend.services.common.build_upgrade import pairs

def read_content(index,relations,localization,hero,kind,allowed,revision,language,reference,cancelled):
    incoming=relations.get_relations(hero,allowed_sources=allowed,direction=RelationDirection.INCOMING,
        target_type=kind,page_request=PageRequest(100),expected_index_revision=revision.index_revision)
    if incoming.revision!=revision:raise ValueError("content revision changed")
    if incoming.status not in (ResultStatus.OK,ResultStatus.PARTIAL):return (),"ANALYSIS_UNAVAILABLE"
    complete=incoming.data.total is not None and incoming.data.next_cursor is None
    rows=[]
    # Budget projected raw data as well as edge count. Do not return a
    # misleading empty complete result if large authored definitions are skipped.
    budget=262144
    for ref in dict.fromkeys(item.other_ref for item in incoming.data.items if item.other_ref is not None):
        if cancelled():raise InterruptedError()
        result=index.get_record(ref,allowed_sources=allowed,expected_index_revision=revision.index_revision)
        if result.revision!=revision:raise ValueError("content revision changed")
        if result.status is not ResultStatus.OK:
            complete=False
            continue
        record=result.data
        related=relations.get_relations(ref,allowed_sources=allowed,direction=RelationDirection.OUTGOING,
            page_request=PageRequest(100),expected_index_revision=revision.index_revision)
        if related.revision!=revision:raise ValueError("content relation revision changed")
        if related.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
            complete=False
            continue
        coverage="DIRECT_CLAIMS_ONLY" if related.data.total is not None and related.data.next_cursor is None else "PARTIAL_OR_UNKNOWN"
        # No native localization key grammar assumed here. Keep the actual ID,
        # and let the generic exact inspector expose any supported localization.
        raw=record.parsed_data
        size=len(repr(raw["definition"]).encode("utf-8"))
        if size>budget:
            complete=False
            break
        budget-=size
        rows.append(CodexContent(ref,record.related_files[0],raw["span"],pairs(raw["definition"]),
            tuple(raw["members"]),tuple(raw["recruit_claims"]),related.data.items,coverage))
    return tuple(rows),("DIRECT_DECLARATIONS_OBSERVED" if complete and rows else
        "NOT_OBSERVED_IN_SUPPORTED_FIELDS" if complete else "ANALYSIS_PARTIAL")
