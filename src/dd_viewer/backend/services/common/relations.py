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
