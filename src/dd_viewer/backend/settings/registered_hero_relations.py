"""I11 isolated session relation storage. No persistence or game data access."""
from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationLibrary

class SessionRegisteredRelationStorage:
    def __init__(self):
        self._relations=RegisteredRelationLibrary()
    def registered_relations(self):
        return self._relations
    def replace_registered_relations(self,expected,updated):
        if self._relations!=expected or not isinstance(updated,RegisteredRelationLibrary) or updated.revision!=expected.revision+1:
            raise ValueError("stale or invalid relation transaction")
        self._relations=updated
