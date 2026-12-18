"""HS20-12: isolated in-process reservation of logical review locations.

Not I09 physical locking, durable replay, approval or execution authority.
All cooperating review workers must share this instance; no runtime wiring.
"""
from dataclasses import dataclass
from threading import RLock
from uuid import UUID, uuid4
from dd_viewer.shared.contracts.context import RequestContext
from dd_viewer.shared.models.export import ExportDestinationCandidate
from dd_viewer.shared.models.identity import Fingerprint


@dataclass(frozen=True, slots=True)
class ReviewReservation:
    reservation_id: UUID
    context: RequestContext
    review_fingerprint: Fingerprint
    locations: tuple[ExportDestinationCandidate, ...]

    @property
    def export_allowed(self):
        return False


class ExportReservationBusy(RuntimeError):
    pass


class IsolatedExportReservations:
    # Bound history; fail closed rather than evict operation IDs and allow replay.
    MAX_OPERATIONS = 4096

    def __init__(self, *, authorize):
        self._authorize = authorize
        self._lock = RLock()
        self._active = {}
        self._seen = set()
        self._locations = set()

    @staticmethod
    def _key(location):
        # Deliberately ignore revision and casing for a logical destination lock.
        return (location.root_ref, location.folder.casefold())

    def reserve(self, context, review_fingerprint, locations):
        if (not isinstance(context, RequestContext) or context.capability not in
                ("export.preview","export.replace","export.create","export.restore")
                or self._authorize(context) is not True):
            raise PermissionError("trusted review context required")
        if not isinstance(review_fingerprint,Fingerprint):
            raise TypeError("exact review fingerprint required")
        if (type(locations) is not tuple or not locations
                or any(not isinstance(p,ExportDestinationCandidate) for p in locations)):
            raise TypeError("explicit immutable logical locations required")
        keys = {self._key(p) for p in locations}
        if len(keys) != len(locations):
            raise ValueError("duplicate logical reservation location")
        with self._lock:
            if context.operation_id in self._seen:
                raise ExportReservationBusy("operation replay blocked")
            if len(self._seen) >= self.MAX_OPERATIONS:
                raise ExportReservationBusy("review history capacity reached")
            if keys & self._locations:
                raise ExportReservationBusy("logical destination already reserved")
            lease = ReviewReservation(uuid4(), context, review_fingerprint, locations)
            self._seen.add(context.operation_id)
            self._active[lease.reservation_id] = lease
            self._locations.update(keys)
            return lease

    def release(self, lease):
        with self._lock:
            if not isinstance(lease,ReviewReservation) or self._active.get(lease.reservation_id) is not lease:
                raise PermissionError("unknown review reservation")
            del self._active[lease.reservation_id]
            self._locations.difference_update(self._key(p) for p in lease.locations)
