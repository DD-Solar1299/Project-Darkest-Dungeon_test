"""A06 special-event projection from reviewed, normalized schema contracts.

Native schemas are not established by available game files. The default registry
is deliberately empty. Tests exercise a hypothetical normalized schema, never a
claim that the game implements that grammar. No new A08 edges are constructed.
"""
from dataclasses import dataclass
from dd_viewer.shared.models.hero_special_events import (
    SpecialEventCategory as C,SpecialEventCoverage as S,SpecialEventObservation,
    SpecialEventSection,SpecialEventReport)
from dd_viewer.shared.models.evidence import EvidenceType
from dd_viewer.shared.models.related import RelationDirection,RelationStatus
from dd_viewer.shared.contracts.query import PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.backend.services.common.build_upgrade import pairs,unique

MAX_RECORDS=100
MAX_RAW_BYTES=262144
# A reviewed adapter may be added only after the native file structure, explicit
# hero restriction and coverage have been verified. Never infer from file names.
VERIFIED_MAPPINGS=()
FIELD_ROLES=("name","description","trigger","progress","result","reward")
LINK_TYPES=frozenset(("monster","boss","encounter","journal","quest","buff","effect","item"))

@dataclass(frozen=True,slots=True)
class SpecialEventMapping:
    category: C
    entity_type: str
    exclusive_hero_field: str
    field_keys: tuple[tuple[str,str],...]
    # Documentation of a reviewed mapping; not an automatic proof.
    schema_evidence: str
    complete_scope: bool=False
    def __post_init__(self):
        if not isinstance(self.category,C) or not isinstance(self.entity_type,str) or not self.entity_type or self.entity_type in ("hero_class","town_event","party_definition","combat_skill","camping_skill","effect","buff","mechanic_mode"):
            raise ValueError("dedicated event record type required")
        if not isinstance(self.exclusive_hero_field,str) or not self.exclusive_hero_field or not isinstance(self.schema_evidence,str) or not self.schema_evidence.strip():
            raise ValueError("reviewed schema contract required")
        if type(self.field_keys) is not tuple or len(self.field_keys)>len(FIELD_ROLES) or any(type(p) is not tuple or len(p)!=2 or p[0] not in FIELD_ROLES or not isinstance(p[1],str) or not p[1] for p in self.field_keys):
            raise ValueError("explicit field mappings required")
        if len({p[0] for p in self.field_keys})!=len(self.field_keys) or len({p[1] for p in self.field_keys})!=len(self.field_keys) or self.exclusive_hero_field in {p[1] for p in self.field_keys}:
            raise ValueError("duplicate mapping")

def inspect_special_events(index,relations,hero,allowed,revision,cancelled=lambda:False,*,mappings=VERIFIED_MAPPINGS):
    if hero.entity_type!="hero_class" or hero.record_revision is None or hero.source_id not in allowed:
        raise ValueError("exact scoped hero required")
    if any(not isinstance(m,SpecialEventMapping) for m in mappings) or len({m.category for m in mappings})!=len(mappings):
        raise ValueError("one reviewed mapping per category required")
    scope=(hero.source_id,)
    def check():
        if cancelled():raise InterruptedError()
    def current(result):
        # A failure without a revision is diagnostic, not proof of absence.
        if result.revision is not None and result.revision!=revision:raise ValueError("event revision changed")
        return result.revision==revision and result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and result.data is not None
    sections=[]
    for category in C:
        check()
        mapping=next((m for m in mappings if m.category is category),None)
        if mapping is None:
            sections.append(SpecialEventSection(category,S.UNSUPPORTED_SCHEMA,diagnostics=("NATIVE_EVENT_GRAMMAR_UNVERIFIED",)))
            continue
        incoming=relations.get_relations(hero,allowed_sources=scope,direction=RelationDirection.INCOMING,
            target_type=mapping.entity_type,page_request=PageRequest(MAX_RECORDS),expected_index_revision=revision.index_revision)
        if not current(incoming):
            sections.append(SpecialEventSection(category,S.ANALYSIS_UNAVAILABLE,diagnostics=("RELATION_LOOKUP_FAILED",)))
            continue
        diagnostics=[]
        def mark(reason):
            if reason not in diagnostics:diagnostics.append(reason)
        if not mapping.complete_scope:mark("SCHEMA_COVERAGE_NOT_ESTABLISHED")
        if incoming.status is ResultStatus.PARTIAL or incoming.data.total is None or incoming.data.next_cursor is not None:mark("INCOMING_COVERAGE_PARTIAL")
        rows=[]
        seen=set()
        budget=MAX_RAW_BYTES
        for item in incoming.data.items[:MAX_RECORDS]:
            check()
            edge=item.edge
            if edge.index_revision!=revision.index_revision:raise ValueError("event edge revision changed")
            ref=item.other_ref
            proof=edge.evidence
            if (item.direction is not RelationDirection.INCOMING or edge.target_ref!=hero or edge.target_type!="hero_class"
                or edge.target_data_id!=hero.data_id or edge.resolution is not RelationStatus.RESOLVED or ref is None
                or ref!=edge.from_ref or ref.entity_type!=mapping.entity_type or ref.source_id!=hero.source_id
                or ref.source!=hero.source or ref.record_revision is None or proof.evidence_type is not EvidenceType.DIRECT_ID
                or proof.source_id!=hero.source_id or proof.raw_value!=hero.data_id):
                mark("UNVERIFIED_ASSOCIATION")
                continue
            if ref in seen:continue
            found=index.get_record(ref,allowed_sources=scope,expected_index_revision=revision.index_revision)
            if not current(found) or found.status is not ResultStatus.OK or found.data.ref!=ref or found.data.metadata.get("stale",True):
                mark("EVENT_RECORD_UNAVAILABLE")
                continue
            record=found.data
            raw=record.parsed_data
            fields=pairs(raw.get("definition"))
            span=raw.get("span")
            if (not isinstance(span,str) or not span or proof.span!=f"{span}.{mapping.exclusive_hero_field}"
                or proof.file_ref not in record.related_files or proof.file_ref.fingerprint is None
                or unique(fields,mapping.exclusive_hero_field)!=hero.data_id):
                mark("EXCLUSIVE_DECLARATION_UNPROVEN")
                continue
            projected=[]
            limits=[]
            for role,key in mapping.field_keys:
                values=tuple(v for k,v in fields if k==key)
                if len(values)==1:projected.append((role,key,values[0]))
                elif len(values)>1:limits.append("AMBIGUOUS_"+role.upper())
            size=len(repr(projected).encode("utf-8"))
            if size>budget:
                mark("RAW_BUDGET")
                break
            budget-=size
            outgoing=relations.get_relations(ref,allowed_sources=scope,direction=RelationDirection.OUTGOING,
                page_request=PageRequest(MAX_RECORDS),expected_index_revision=revision.index_revision)
            links=[]
            if not current(outgoing):
                limits.append("RELATED_LOOKUP_FAILED")
                mark("RELATED_LOOKUP_FAILED")
            else:
                if outgoing.status is ResultStatus.PARTIAL or outgoing.data.total is None or outgoing.data.next_cursor is not None:
                    limits.append("RELATED_COVERAGE_PARTIAL")
                    mark("RELATED_COVERAGE_PARTIAL")
                for link in outgoing.data.items[:MAX_RECORDS]:
                    check()
                    rel=link.edge
                    if rel.index_revision!=revision.index_revision:raise ValueError("event link revision changed")
                    if rel.target_type not in LINK_TYPES:continue
                    if (link.direction is not RelationDirection.OUTGOING or rel.from_ref!=ref or rel.evidence.source_id!=hero.source_id
                        or rel.evidence.evidence_type is not EvidenceType.DIRECT_ID or rel.evidence.file_ref not in record.related_files
                        or (link.other_ref is not None and (link.other_ref.source_id!=hero.source_id or link.other_ref.source!=hero.source))):
                        mark("UNVERIFIED_RELATED_LINK")
                        continue
                    links.append(link)
            seen.add(ref)
            rows.append(SpecialEventObservation(ref,proof,tuple(projected),tuple(links),
                tuple(limits)+("RUNTIME_UNVERIFIED","LOCALIZATION_MAPPING_UNVERIFIED")))
        if len(incoming.data.items)>MAX_RECORDS:mark("ENTRY_LIMIT")
        coverage=S.ANALYSIS_PARTIAL if diagnostics else S.OBSERVED if rows else S.NOT_OBSERVED
        sections.append(SpecialEventSection(category,coverage,tuple(rows),tuple(diagnostics),
            hide_when_empty=coverage is S.NOT_OBSERVED))
    check()
    return SpecialEventReport(hero,revision.index_revision,tuple(sections))
