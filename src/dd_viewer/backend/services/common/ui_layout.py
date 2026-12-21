"""SCN-HOME / SCN-QUICK layout service: validated presentation preferences only."""
from dataclasses import replace
from dd_viewer.shared.models.ui_layout import UiLayout
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorInfo, ErrorCode, ErrorCategory, Severity
from dd_viewer.backend.settings.ui_layout_storage import SessionUiLayoutStorage


def _error(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.IDENTITY, Severity.ERROR, key),))


class UiLayoutService:
    def __init__(self, storage=None):
        self._storage = storage if storage is not None else SessionUiLayoutStorage()

    @property
    def persistent(self):
        return bool(getattr(self._storage, "persistent", False))

    def get(self):
        return Result(ResultStatus.OK, self._storage.load())

    def update(self, **changes):
        prior = self._storage.load()
        try:
            updated = replace(prior, **changes)
        except (ValueError, TypeError):
            return _error(ErrorCode.INVALID_INPUT, "ui_layout.invalid")
        if updated == prior:
            return Result(ResultStatus.OK, prior)
        try:
            self._storage.save(updated)
        except (ValueError, TypeError, OSError):
            return _error(ErrorCode.CONFLICT, "ui_layout.not_saved")
        return Result(ResultStatus.OK, updated)
