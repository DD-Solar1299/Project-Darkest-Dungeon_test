"""A06 exact selected references and conservative static condition observations."""
from collections import defaultdict,Counter
from dd_viewer.shared.models.hero_build import ModifierObservation,SetObservation
from dd_viewer.shared.models.related import RelationDirection
from dd_viewer.shared.contracts.query import PageRequest
from dd_viewer.shared.contracts.result import ResultStatus

def inspect_modifiers(index,relations,hero_ref,selection,allowed,revision,cancelled):
    records=[]
    for ref in selection.modifiers:
        if cancelled():raise InterruptedError()
        result=index.get_record(ref,allowed_sources=allowed,expected_index_revision=revision.index_revision)
        if result.status is not ResultStatus.OK or result.revision!=revision or result.data.metadata["stale"] or len(result.data.related_files)!=1:
            raise ValueError("exact selected modifier unavailable")
        records.append(result.data)

    def outgoing(ref):
        if cancelled():raise InterruptedError()
        result=relations.get_relations(ref,allowed_sources=allowed,direction=RelationDirection.OUTGOING,
            page_request=PageRequest(100),expected_index_revision=revision.index_revision)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL) or result.revision!=revision:raise ValueError("modifier relations unavailable")
        return result.data.items,"DIRECT_CLAIMS_ONLY" if result.data.total is not None and result.data.next_cursor is None else "PARTIAL_OR_UNKNOWN"

    observations=[]
    groups=defaultdict(list)
    class_counts=Counter((r.ref.entity_type,r.ref.data_id) for r in records)
    for record in records:
        ref=record.ref
        parsed=record.parsed_data
        checks=[]
        rel,coverage=outgoing(ref)
        if ref.entity_type in ("trinket","quirk","disease") and parsed.get("buff_ids") is None:coverage="PARTIAL_OR_UNKNOWN"
        if class_counts[(ref.entity_type,ref.data_id)]>1:checks.append("DUPLICATE_SELECTED_DATA_ID_UNVERIFIED")
        if ref.entity_type=="trinket":
            classes=parsed.get("class_ids")
            checks.append("CLASS_UNKNOWN" if classes is None else "CLASS_UNRESTRICTED_DECLARATION" if not classes else
                "CLASS_ID_MATCH" if hero_ref.data_id in classes else "CLASS_ID_MISMATCH")
            set_id=parsed.get("set_id")
            if set_id:
                links=[x for x in rel if x.edge.target_type=="trinket_set" and x.edge.target_data_id==set_id]
                set_ref=links[0].other_ref if len(links)==1 else None
                groups[(ref.source_id,set_id)].append((ref,set_ref,checks[0] if len(checks)==1 else "UNKNOWN"))
        elif ref.entity_type in ("quirk","disease"):
            incompatible=parsed.get("incompatible_ids")
            if incompatible is None:checks.append("INCOMPATIBILITY_UNKNOWN")
            else:
                for other in records:
                    if other.ref==ref or other.ref.entity_type not in ("quirk","disease"):continue
                    if other.ref.data_id in incompatible:
                        checks.append(("DECLARED_CONFLICT:" if ref.source_id==other.ref.source_id else "CROSS_SOURCE_CONFLICT_CANDIDATE:")+other.ref.data_id)
                if not checks:checks.append("NO_DECLARED_CONFLICT_IN_SELECTED_IDS")
        else:checks.append("APPLICATION_CONDITIONS_UNVERIFIED")
        # Full normalized raw definition, no effect execution or calculation.
        raw=record.raw_data.get("fields",())
        definition=tuple(raw.items()) if hasattr(raw,"items") else tuple(raw)
        observations.append(ModifierObservation(ref,record.related_files[0],str(parsed.get("span","raw definition")),tuple(checks),rel,coverage,definition))
    sets=[]
    for (sid,set_id),items in groups.items():
        refs=tuple(x[0] for x in items)
        targets={x[1] for x in items}
        target=next(iter(targets)) if len(targets)==1 else None
        status="UNRESOLVED_SET"
        rel=()
        if target is not None:
            result=index.get_record(target,allowed_sources=allowed,expected_index_revision=revision.index_revision)
            if result.status is not ResultStatus.OK or result.revision!=revision:raise ValueError("set stale")
            rel,_=outgoing(target)
            if len({r.data_id for r in refs})<2:status="PAIR_NOT_OBSERVED"
            elif any(c not in ("CLASS_ID_MATCH","CLASS_UNRESTRICTED_DECLARATION") for _,_,c in items):status="PAIR_CONDITION_UNVERIFIED"
            else:status="PAIR_CANDIDATE_NOT_ACTIVATED"
        sets.append(SetObservation(target,set_id,str(sid),refs,status,rel))
    return tuple(observations),tuple(sets)
