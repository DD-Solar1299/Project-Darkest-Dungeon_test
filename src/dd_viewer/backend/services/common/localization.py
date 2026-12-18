"""A07 read adapter only; translation editing and compiler are not enabled."""
from dd_viewer.backend.localization.xml_entries import read_entry, resolve_localization


class LocalizationService:
    def read(self, scope, entry):
        return read_entry(scope, entry)

    def resolve(self, reports, **scope):
        return resolve_localization(reports, **scope)
