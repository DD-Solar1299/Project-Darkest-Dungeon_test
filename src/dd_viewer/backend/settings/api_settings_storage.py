"""Local API switch (SDD-API-001). App data only; off unless the user turns it on.

``enabled`` opens the per-user local API server at the next start; ``extended``
also allows tier-2 methods (open screens, read committed file previews,
localization diagnostics). An unreadable file means both off.
"""
from dataclasses import dataclass

from dd_viewer.backend.settings.ui_layout_storage import _check_root, read_json, write_json_atomic

FILE_NAME = "api_settings.json"


@dataclass(frozen=True, slots=True)
class ApiSettings:
    enabled: bool = False
    extended: bool = False

    def __post_init__(self):
        if type(self.enabled) is not bool or type(self.extended) is not bool:
            raise TypeError("API switches must be booleans")

    @property
    def tiers(self) -> frozenset[int]:
        return frozenset({1, 2}) if self.extended else frozenset({1})


class SessionApiSettingsStorage:
    persistent = False

    def __init__(self, initial=None):
        self._value = initial if isinstance(initial, ApiSettings) else ApiSettings()

    def load(self) -> ApiSettings:
        return self._value

    def save(self, value: ApiSettings) -> None:
        if not isinstance(value, ApiSettings):
            raise TypeError("ApiSettings required")
        self._value = value


class FileApiSettingsStorage(SessionApiSettingsStorage):
    persistent = True

    def __init__(self, root):
        self.root = _check_root(root)
        self.path = self.root / FILE_NAME
        self.load_failed = False
        super().__init__(self._read())

    def _read(self) -> ApiSettings:
        try:
            data = read_json(self.path)
            if data is None:
                return ApiSettings()
            return ApiSettings(enabled=data["enabled"], extended=data["extended"])
        except (OSError, ValueError, TypeError, KeyError):
            self.load_failed = True
            return ApiSettings()

    def save(self, value: ApiSettings) -> None:
        if not isinstance(value, ApiSettings):
            raise TypeError("ApiSettings required")
        write_json_atomic(self.root, self.path, {"enabled": value.enabled, "extended": value.extended})
        self._value = value
