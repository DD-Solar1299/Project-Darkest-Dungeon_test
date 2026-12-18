"""I11 volatile preference collections; no filesystem/SQLite operations."""
from dd_viewer.shared.models.preferences import FavoriteSnapshot,SettingsSnapshot


class SessionPreferencesStorage:
    def __init__(self,defaults:SettingsSnapshot):
        self.defaults=defaults
        self._favorites=FavoriteSnapshot()
        self._settings=defaults
        self._history=()

    def favorites(self):
        return self._favorites

    def replace_favorites(self,expected,updated):
        if self._favorites!=expected:
            raise ValueError("stale favorites")
        self._favorites=updated

    def settings(self):
        return self._settings

    def replace_settings(self,expected,updated):
        if self._settings!=expected:
            raise ValueError("stale settings")
        self._settings=updated

    def history(self):
        return self._history

    def replace_history(self,expected,updated):
        if self._history!=expected:
            raise ValueError("stale history")
        self._history=updated
