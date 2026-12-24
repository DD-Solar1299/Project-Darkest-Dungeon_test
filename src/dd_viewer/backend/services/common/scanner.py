"""A02 synchronous scan coordination. Task scheduling is a separate I12 boundary."""
from dd_viewer.backend.discovery.scanner import scan, unchanged
from dd_viewer.shared.models.inventory import ScanMode


class ScannerService:
    def scan(self, scope, *, expected_revision, generation, previous=(), mode=ScanMode.FULL, cancelled=lambda: False,
            observe=None):
        if expected_revision != scope.ref.source_revision:
            raise ValueError("stale source revision")
        return scan(scope, generation=generation, previous=previous, mode=mode, cancelled=cancelled,
            observe=observe)

    def unchanged(self, scope, inventory, *, cancelled=lambda: False):
        return unchanged(scope, inventory, cancelled=cancelled)
