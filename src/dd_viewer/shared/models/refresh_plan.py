"""Read-only refresh planning snapshot. No job dispatch or permission grant."""
from dataclasses import dataclass
from enum import Enum
from uuid import UUID
from dd_viewer.shared.models.identity import require_revision, require_uuid


class RefreshNeed(str, Enum):
    READY = "READY"
    NEEDS_REFRESH = "NEEDS_REFRESH"
    BUSY = "BUSY"
    CONFLICT = "CONFLICT"
    RETIRED = "RETIRED"


@dataclass(frozen=True, slots=True)
class RefreshPlanItem:
    source_id: UUID
    source_revision: int
    need: RefreshNeed
    next_generation: int | None = None

    def __post_init__(self):
        require_uuid(self.source_id,"source_id")
        require_revision(self.source_revision,"source_revision")
        if not isinstance(self.need,RefreshNeed):
            raise TypeError("typed refresh need required")
        if self.need is RefreshNeed.NEEDS_REFRESH:
            require_revision(self.next_generation,"next_generation")
        elif self.next_generation is not None:
            raise ValueError("generation only for refresh candidate")


@dataclass(frozen=True, slots=True)
class RefreshPlan:
    index_instance_id: UUID
    index_revision: int
    items: tuple[RefreshPlanItem,...]

    def __post_init__(self):
        require_uuid(self.index_instance_id,"index_instance_id")
        require_revision(self.index_revision,"index_revision")
        items = tuple(self.items)
        if any(not isinstance(i,RefreshPlanItem) for i in items) or len({i.source_id for i in items}) != len(items):
            raise ValueError("unique typed refresh items required")
        object.__setattr__(self,"items",items)
