"""A04 coordinates approved adapters via explicit injection.
No direct source discovery, no implicit refresh or write/export.
"""
from dd_viewer.backend.normalization.normalize import normalize
from dd_viewer.backend.index.store import SUPPORTED
from dd_viewer.shared.models.inventory import ScanMode, ScanStatus


class IndexService:
    def __init__(self, scanner, parser, store):
        self._scanner = scanner
        self._parser = parser
        self._store = store

    def refresh(self, scope, *, expected_revision, generation, cancelled=lambda: False):
        if expected_revision != scope.ref.source_revision:
            raise ValueError("stale source revision")
        self._store.prepare(scope, generation)
        report = self._scanner.scan(scope, expected_revision=expected_revision, generation=generation,
            mode=ScanMode.VERIFY, cancelled=cancelled)
        if report.status is not ScanStatus.SUCCEEDED or cancelled():
            return report, False
        normalized = {}
        for entry in report.entries:
            if cancelled():
                return report, False
            if entry.kind in SUPPORTED:
                parsed = self._parser.parse(scope, entry)
                normalized[entry.ref.path] = normalize(parsed)
        published = self._store.publish(scope, report, normalized, cancelled=cancelled)
        return report, published
