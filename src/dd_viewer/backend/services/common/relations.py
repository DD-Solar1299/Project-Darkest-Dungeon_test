"""A08 uses I05 and D02. Reverse view uses the same resolved edges."""
from dd_viewer.backend.relations.policy import evaluate
from dd_viewer.shared.contracts.query import Resolution, ResolutionKind


class RelationService:
    def __init__(self, index):
        self._index = index

    def outgoing(self, origin):
        snapshot = self._index.get(origin)
        if snapshot is None:
            return ()
        revision = self._index.revision
        return tuple(evaluate(snapshot.ref, claim,
            Resolution(ResolutionKind.UNKNOWN) if snapshot.metadata["stale"] else
            self._index.resolve(claim.target_type, claim.target_data_id, snapshot.ref.source_id), revision)
            for claim in self._index.claims(snapshot.ref))

    def incoming(self, target):
        snapshot = self._index.get(target)
        if snapshot is None or snapshot.metadata["stale"]:
            return ()
        return tuple(edge for ref in self._index.list_refs(source_id=target.source_id)
            for edge in self.outgoing(ref) if edge.target_ref == snapshot.ref)
