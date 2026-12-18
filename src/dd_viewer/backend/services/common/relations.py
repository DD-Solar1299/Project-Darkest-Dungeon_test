"""A08 uses I05 and D02. Reverse view uses the same resolved edges."""
from dd_viewer.backend.relations.policy import evaluate
from dd_viewer.shared.contracts.query import Resolution, ResolutionKind,Page,PageRequest,PageCursor
from dd_viewer.shared.models.related import RelationStatus,RelationDirection,RelatedItem
from dd_viewer.shared.models.identity import RecordRef,RevisionContext,Fingerprint
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.errors import ErrorInfo,ErrorCode,ErrorCategory,Severity
from uuid import uuid4
import hashlib
import json


class RelationService:
    def __init__(self, index):
        self._index = index
        self._instance=uuid4()

    def outgoing(self, origin):
        snapshot = self._index.get(origin)
        if snapshot is None:
            return ()
        revision = self._index.revision
        edges = []
        for claim in self._index.claims(snapshot.ref):
            if snapshot.metadata["stale"]:
                resolution = Resolution(ResolutionKind.UNKNOWN)
            else:
                resolution = self._index.resolve(claim.target_type, claim.target_data_id, snapshot.ref.source_id)
                if claim.target_type == "upgrade_requirement":
                    # Code alone is not a tree-qualified relationship, even for one candidate.
                    resolution = Resolution(ResolutionKind.AMBIGUOUS if len(resolution.candidates) > 1 else ResolutionKind.UNKNOWN, resolution.candidates)
            edges.append(evaluate(snapshot.ref, claim, resolution, revision))
        return tuple(edges)

    def incoming(self, target):
        snapshot = self._index.get(target)
        if snapshot is None or snapshot.metadata["stale"]:
            return ()
        return tuple(edge for ref in self._index.claim_origins(snapshot.ref)
            for edge in self.outgoing(ref) if edge.target_ref == snapshot.ref)


    def upgrade_candidates(self, equipment, selected_tree):
        """Explicit tree candidate lookup. Never publish it as a resolved edge."""
        return self._index.upgrade_requirement_candidates(equipment, selected_tree)


    def get_relations(self,ref,*,allowed_sources,direction=RelationDirection.BOTH,
                      target_type=None,page_request=None,expected_index_revision=None):
        """Page the existing exact direct edges; no transitive/cross-source inference.
        Candidate/unknown incoming claims are not asserted as reverse edges.
        """
        revision=self._index.revision
        context=RevisionContext(index_revision=revision)
        def error(code,key):
            return Result(ResultStatus.ERROR,errors=(ErrorInfo(code,ErrorCategory.RELATION,Severity.ERROR,key),),revision=context)
        if not isinstance(ref,RecordRef) or ref.record_revision is None or not isinstance(direction,RelationDirection):
            return error(ErrorCode.INVALID_INPUT,"viewer.exact_ref_required")
        if ref.source_id not in allowed_sources:
            return error(ErrorCode.ACCESS_DENIED,"viewer.scope_denied")
        if expected_index_revision is not None and expected_index_revision!=revision:
            return error(ErrorCode.STALE_REVISION,"viewer.index_stale")
        state,snapshot=self._index.exact_record_state(ref)
        if state!="EXACT":
            return error(ErrorCode.STALE_REVISION if state=="STALE_REVISION" else
                ErrorCode.NOT_FOUND if state=="MISSING" else ErrorCode.INVALID_INPUT if state=="MISMATCH" else ErrorCode.IO_ERROR,
                "viewer.record_"+state.lower())
        request=page_request or PageRequest(100)
        if not isinstance(request,PageRequest) or request.limit>500 or (target_type is not None and
            (not isinstance(target_type,str) or not target_type.strip())):
            return error(ErrorCode.INVALID_INPUT,"viewer.relation_query")
        stale=snapshot.metadata["stale"]
        fingerprint=Fingerprint(hashlib.sha256(json.dumps([str(self._instance),str(ref.record_id),ref.record_revision,
            str(ref.source_id),sorted(str(s) for s in allowed_sources),direction.value,target_type,request.limit,stale],
            separators=(",",":")).encode()).hexdigest())
        cursor=request.cursor
        offset=0
        if cursor is not None:
            if not cursor.matches(revision,fingerprint) or not cursor.token.isascii() or not cursor.token.isdecimal() or len(cursor.token)>12:
                return error(ErrorCode.STALE_REVISION,"viewer.relation_cursor_stale")
            offset=int(cursor.token)
        rows=[]
        incoming_unknown=False
        if direction in (RelationDirection.BOTH,RelationDirection.OUTGOING):
            rows.extend(RelatedItem(RelationDirection.OUTGOING,e) for e in self.outgoing(ref))
        if direction in (RelationDirection.BOTH,RelationDirection.INCOMING):
            # Only resolved reverse edges are returned. Candidate reverse references
            # make coverage partial, rather than claiming a confirmed empty set.
            if not stale:
                for origin in self._index.claim_origins(ref):
                    if target_type is not None and origin.entity_type!=target_type:
                        continue
                    for edge in self.outgoing(origin):
                        if edge.target_type!=ref.entity_type or edge.target_data_id!=ref.data_id:
                            continue
                        if edge.target_ref==ref:
                            rows.append(RelatedItem(RelationDirection.INCOMING,edge))
                        elif edge.resolution is not RelationStatus.RESOLVED:
                            incoming_unknown=True
        if target_type is not None:
            rows=[i for i in rows if (i.edge.target_type if i.direction is RelationDirection.OUTGOING else i.edge.from_ref.entity_type)==target_type]
        rows.sort(key=lambda i:(i.direction.value,str(i.edge.from_ref.record_id),i.edge.target_type,i.edge.target_data_id,i.edge.evidence.span))
        if cursor is not None and (offset<1 or offset>=len(rows)):
            return error(ErrorCode.STALE_REVISION,"viewer.relation_cursor_stale")
        # Unknown/missing/ambiguous are not resolved targets; stale incoming coverage is unknown.
        # A blank explicit declaration is preserved in I04 raw fields, but is not
        # a valid target ID. Do not report a confirmed empty/complete outgoing page.
        declaration_field=None
        declaration_type=None
        if ref.entity_type in ("combat_skill","combat_move_skill","riposte_skill"):
            declaration_field,declaration_type="effect","effect"
        elif ref.entity_type=="effect":
            declaration_field,declaration_type="buff_ids","buff"
        invalid_declaration=(declaration_field is not None
            and direction in (RelationDirection.BOTH,RelationDirection.OUTGOING)
            and target_type in (None,declaration_type)
            and any(not values or any(not v.strip() for v in values)
                for name,values in snapshot.parsed_data.get("fields",()) if name==declaration_field))
        incomplete=stale or incoming_unknown or invalid_declaration or any(i.edge.resolution is not RelationStatus.RESOLVED for i in rows)
        items=tuple(rows[offset:offset+request.limit])
        next_cursor=PageCursor(str(offset+request.limit),revision,fingerprint) if offset+request.limit<len(rows) else None
        page=Page(items,revision,None if incomplete else len(rows),next_cursor)
        if incomplete:
            warning=ErrorInfo(ErrorCode.STALE_REVISION if stale else ErrorCode.NOT_FOUND,ErrorCategory.RELATION,Severity.WARNING,"viewer.relations_incomplete",record_ref=ref)
            return Result(ResultStatus.PARTIAL,page,warnings=(warning,),revision=context,verification=Verification.UNVERIFIED)
        return Result(ResultStatus.OK,page,revision=context,verification=Verification.UNVERIFIED)
