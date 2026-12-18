"""A07 read adapter only; translation editing and compiler are not enabled."""
from dd_viewer.backend.localization.xml_entries import read_entry, resolve_localization, resolve_entry


class LocalizationService:
    def __init__(self, index=None):
        self._index = index

    def read(self, scope, entry):
        return read_entry(scope, entry)

    def resolve(self, reports, **scope):
        return resolve_localization(reports, **scope)

    def get_entry(self, report, **selection):
        return resolve_entry(report, **selection)


    def resolve_indexed(self, source_id, *, key, selected, reference=None, data_id=None):
        if self._index is None:
            raise ValueError("index not configured")
        snapshot = self._index.localization_snapshot(source_id)
        value = resolve_localization(snapshot.reports, source_id=source_id, key=key, selected=selected,
            reference=reference, data_id=data_id, coverage_complete=snapshot.coverage_complete)
        return value, snapshot.index_revision

    def search_indexed(self, source_id, *, language, text="", limit=100):
        if self._index is None:
            raise ValueError("index not configured")
        return self._index.search_localization(source_id, language=language, text=text, limit=limit)
