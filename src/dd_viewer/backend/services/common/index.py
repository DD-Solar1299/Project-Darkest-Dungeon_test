"""A04 coordinates approved adapters via explicit injection.
No direct source discovery, no implicit refresh or write/export.
"""
from dd_viewer.backend.normalization.normalize import normalize
from dd_viewer.backend.index.store import SUPPORTED, PARSABLE, StaleCursor
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.models.identity import RevisionContext
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.errors import ErrorInfo, ErrorCode, ErrorCategory, Severity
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
        try:
            report = self._scanner.scan(scope, expected_revision=expected_revision, generation=generation,
                previous=self._store.list_inventory(scope.ref.source_id),
                mode=ScanMode.VERIFY, cancelled=cancelled)
            if report.status is not ScanStatus.SUCCEEDED or cancelled():
                return report, False
            normalized, parsed_files = {}, {}
            for entry in report.entries:
                if cancelled():
                    return report, False
                if entry.kind in PARSABLE:
                    parsed = self._parser.parse(scope, entry)
                    parsed_files[entry.ref.path] = parsed
                    if entry.kind in SUPPORTED:
                        normalized[entry.ref.path] = normalize(parsed)
            published = self._store.publish(scope, report, normalized, parsed_by_path=parsed_files, cancelled=cancelled)
            return report, published
        finally:
            self._store.abort(scope, generation)

    def query(self, query):
        """Internal A04 query. Trusted capability adapter is a separate implementation gate."""
        revision = RevisionContext(index_revision=self._store.revision)
        try:
            page, complete = self._store.page(query)
        except StaleCursor:
            error = ErrorInfo(ErrorCode.STALE_REVISION, ErrorCategory.IDENTITY, Severity.ERROR, "index.cursor_stale")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        except (ValueError, TypeError):
            error = ErrorInfo(ErrorCode.INVALID_INPUT, ErrorCategory.IDENTITY, Severity.ERROR, "index.query_unsupported")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        if not complete:
            warning = ErrorInfo(ErrorCode.STALE_REVISION, ErrorCategory.IDENTITY, Severity.WARNING, "index.coverage_unknown")
            return Result(ResultStatus.PARTIAL, page, warnings=(warning,), verification=Verification.UNVERIFIED, revision=revision)
        return Result(ResultStatus.OK, page, verification=Verification.UNVERIFIED, revision=revision)


    def file_snapshot(self, ref):
        snapshot = self._store.file_snapshot(ref)
        revision = RevisionContext(index_revision=self._store.revision)
        if snapshot is None:
            error = ErrorInfo(ErrorCode.NOT_FOUND, ErrorCategory.IDENTITY, Severity.ERROR, "index.file_not_found")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        if snapshot.stale:
            warning = ErrorInfo(ErrorCode.STALE_REVISION, ErrorCategory.IDENTITY, Severity.WARNING, "index.file_stale")
            return Result(ResultStatus.PARTIAL, snapshot, warnings=(warning,), verification=Verification.UNVERIFIED, revision=revision)
        return Result(ResultStatus.OK, snapshot, verification=Verification.UNVERIFIED, revision=revision)
