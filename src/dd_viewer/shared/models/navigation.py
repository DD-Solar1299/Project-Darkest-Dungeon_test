"""Pure A09 route metadata and explicit availability; not a data/permission lookup."""
from dataclasses import dataclass
from enum import Enum
from dd_viewer.shared.models.identity import RecordRef


class RouteSupport(str, Enum):
    READY = "READY"
    PENDING = "PENDING"
    DEFERRED = "DEFERRED"


@dataclass(frozen=True, slots=True)
class Route:
    route_id: str
    group_id: str | None
    ko: str
    en: str
    support: RouteSupport
    capability: str = "read"

    def label(self, language):
        return self.ko if language == "koreana" else self.en


@dataclass(frozen=True, slots=True)
class RouteGroup:
    group_id: str
    ko: str
    en: str
    icon_key: str
    routes: tuple[Route, ...]

    def label(self,language):
        return self.ko if language == "koreana" else self.en


@dataclass(frozen=True, slots=True)
class RouteResolution:
    route_id: str | None
    supported: bool
    reason: str | None = None
    target_ref: RecordRef | None = None
