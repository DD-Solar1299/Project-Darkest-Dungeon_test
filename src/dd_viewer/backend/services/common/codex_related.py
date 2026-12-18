"""A06 read-only HD-007/HD-U03 projection using existing A04/A08 contracts.

Authored declarations are not runtime eligibility, active effects or inferred lore.
No new relation edges, cross-source fallback, or app relationship writes.
"""
from dataclasses import replace
from dd_viewer.shared.models.hero_codex_related import CodexRelatedEntry,CodexRelatedReport
from dd_viewer.shared.models.related import RelationDirection,RelationStatus
from dd_viewer.shared.models.evidence import EvidenceType
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus

CATEGORIES=frozenset(("monster","boss","encounter","journal","quest","buff","effect","item","trinket","trinket_set","quirk","disease"))
# Current native association mappings are not established for these categories.
UNVERIFIED=("monster","boss","encounter","journal","quest","item","quirk","disease")
MAX_ENTRIES=256
MAX_TRINKETS=500
MAX_ANCHORS=64

def inspect_related_content(index,relations,view,allowed,revision,language,cancelled=lambda:False):
    hero=view.detail.record.ref
    if hero.entity_type!="hero_class" or hero.source_id not in allowed or view.detail.record.metadata["stale"]:
        raise ValueError("exact current hero required")
    scope=(hero.source_id,)
    entries=[]
    seen=set()
    partial=False
    limits=[]
    def check():
        if cancelled():raise InterruptedError()
    def mark(reason):
        nonlocal partial
        partial=True
        if reason not in limits:limits.append(reason)
    def current(result):
        if result.revision!=revision:raise ValueError("related content revision changed")
        return result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and result.data is not None
    def add(kind,data_id,ref,classification,summary,path,evidence,resolution):
        check()
        if kind not in CATEGORIES:return False
        if ref is not None:
            if ref.source_id!=hero.source_id or ref.source_id not in allowed:
                mark("SOURCE_MISMATCH")
                return False
            snapshot=index.get_record(ref,allowed_sources=scope,expected_index_revision=revision.index_revision)
            if not current(snapshot) or snapshot.status is not ResultStatus.OK or snapshot.data.ref!=ref or snapshot.data.metadata["stale"]:
                mark("TARGET_UNAVAILABLE")
                return False
        key=(kind,data_id,ref,classification,path,tuple((e.file_ref.path,e.span) for e in evidence),resolution)
        if key in seen:return True
        if len(entries)>=MAX_ENTRIES:
            mark("ENTRY_LIMIT")
            return False
        seen.add(key)
        entries.append(CodexRelatedEntry(kind,data_id,ref,classification,summary,path,evidence,resolution))
        return True
    def edges(anchor,path,prior=(),kinds=CATEGORIES,direction=RelationDirection.OUTGOING):
        check()
        result=relations.get_relations(anchor,allowed_sources=scope,direction=direction,page_request=PageRequest(100),
            expected_index_revision=revision.index_revision)
        if not current(result):
            mark("RELATIONS_UNAVAILABLE")
            return
        if result.status is ResultStatus.PARTIAL or result.data.total is None or result.data.next_cursor is not None:
            mark("RELATION_COVERAGE_PARTIAL")
        for item in result.data.items:
            check()
            edge=item.edge
            if edge.index_revision!=revision.index_revision:raise ValueError("related edge revision changed")
            incoming=item.direction is RelationDirection.INCOMING
            if (incoming and edge.target_ref!=anchor) or (not incoming and edge.from_ref!=anchor):
                mark("EDGE_ORIGIN_MISMATCH")
                continue
            kind=edge.from_ref.entity_type if incoming else edge.target_type
            data_id=edge.from_ref.data_id if incoming else edge.target_data_id
            if kind not in kinds:continue
            evidence=prior+(edge.evidence,)
            target=item.other_ref
            if edge.evidence.evidence_type is not EvidenceType.DIRECT_ID or edge.evidence.source_id!=hero.source_id:
                mark("UNSUPPORTED_EVIDENCE")
                continue
            if target is None or edge.resolution is not RelationStatus.RESOLVED:
                mark("UNRESOLVED_REFERENCE")
                add(kind,data_id,None,"UNRESOLVED_REFERENCE","Declared ID; no exact destination",path,evidence,edge.resolution.value)
            else:
                add(kind,data_id,target,"RELATED_DECLARATION","Direct authored reference; runtime unverified",
                    path+(target,),evidence,edge.resolution.value)

    # Direct hero edges, then explicitly bound skill component edges. The latter
    # retain the intermediate component; do not claim a direct hero->effect edge.
    edges(hero,(hero,),direction=RelationDirection.BOTH)
    if any(level.record_ref is None for skill in view.skills for level in skill.levels):mark("SKILL_BINDING_UNAVAILABLE")
    anchors=tuple(dict.fromkeys(level.record_ref for skill in view.skills for level in skill.levels
        if level.record_ref is not None))
    if len(anchors)>MAX_ANCHORS:mark("SKILL_ANCHOR_LIMIT")
    for anchor in anchors[:MAX_ANCHORS]:
        if anchor.source_id!=hero.source_id:
            mark("SOURCE_MISMATCH")
            continue
        edges(anchor,(hero,anchor),kinds=frozenset(("effect","buff")))

    # The existing trinket normalizer exposes class_ids without publishing an
    # A08 hero-class edge. Require a unique same-source class before matching.
    check()
    identity=index.query(Query("hero_class",language,source_filter=scope,filters={"data_id":hero.data_id},page_request=PageRequest(2)))
    if not current(identity) or identity.status is not ResultStatus.OK or identity.data.total!=1 or len(identity.data.items)!=1 or identity.data.items[0].ref!=hero:
        mark("CLASS_IDENTITY_UNCONFIRMED")
    else:
        check()
        records=index.query(Query("trinket",language,source_filter=scope,page_request=PageRequest(MAX_TRINKETS)))
        if not current(records):
            mark("TRINKET_SCAN_UNAVAILABLE")
        else:
            if records.status is ResultStatus.PARTIAL or records.data.total is None or records.data.next_cursor is not None:
                mark("TRINKET_SCAN_PARTIAL")
            for record in records.data.items:
                check()
                classes=record.parsed_data.get("class_ids")
                if classes is None:
                    mark("CLASS_DECLARATION_UNKNOWN")
                    continue
                if hero.data_id not in classes:continue
                if record.metadata["stale"] or record.ref.source_id!=hero.source_id or len(record.related_files)!=1 or not record.evidence:
                    mark("TRINKET_EVIDENCE_UNAVAILABLE")
                    continue
                base=record.evidence[0]
                if base.evidence_type is not EvidenceType.DIRECT_ID or base.file_ref!=record.related_files[0] or base.source_id!=hero.source_id:
                    mark("TRINKET_EVIDENCE_UNAVAILABLE")
                    continue
                span=record.parsed_data.get("span")
                if not isinstance(span,str) or not span:
                    mark("TRINKET_EVIDENCE_UNAVAILABLE")
                    continue
                proof=tuple(replace(base,span=f"{span}.hero_class_requirements[{i}]",raw_value=value)
                    for i,value in enumerate(classes) if value==hero.data_id)
                exclusive=classes==(hero.data_id,)
                classification="EXCLUSIVE_DECLARATION" if exclusive else "RELATED_DECLARATION"
                summary="Sole declared class restriction; runtime unverified" if exclusive else "One of multiple declared class restrictions; runtime unverified"
                if add("trinket",record.ref.data_id,record.ref,classification,summary,(hero,record.ref),proof,"EXACT_DECLARATION"):
                    edges(record.ref,(hero,record.ref),prior=proof,kinds=frozenset(("trinket_set","buff")))
    check()
    entries.sort(key=lambda item:(item.category,item.data_id,item.classification,str(item.ref.record_id) if item.ref else "",item.summary))
    return CodexRelatedReport(hero,revision.index_revision,tuple(entries),
        "ANALYSIS_PARTIAL" if partial else "DIRECT_SUPPORTED_FIELDS_ONLY",UNVERIFIED,
        tuple(limits)+("NATIVE_NAME_DESCRIPTION_MAPPING_UNVERIFIED","RUNTIME_EXCLUSIVITY_UNVERIFIED","NO_TRANSITIVE_OR_CROSS_SOURCE_INFERENCE"))
