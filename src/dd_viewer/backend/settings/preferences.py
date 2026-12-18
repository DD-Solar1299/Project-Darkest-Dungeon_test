"""I11 volatile preference collections; no filesystem/SQLite operations."""
from dd_viewer.shared.models.preferences import FavoriteSnapshot,SettingsSnapshot
from dd_viewer.shared.models.build_library import BuildLibrary


class SessionPreferencesStorage:
    def __init__(self,defaults:SettingsSnapshot):
        self.defaults=defaults
        self._favorites=FavoriteSnapshot()
        self._settings=defaults
        self._history=()
        self._build_library=BuildLibrary()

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

    def build_library(self):
        return self._build_library

    def replace_build_library(self,expected,updated):
        if self._build_library!=expected:raise ValueError("stale build library")
        self._build_library=updated
