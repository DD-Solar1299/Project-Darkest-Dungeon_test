from PySide6.QtWidgets import QLabel
from dd_viewer.shared.contracts.result import Result, ResultStatus

OPENED = []


class SamplePanel(QLabel):
    def __init__(self, shell, bridge):
        super().__init__()
        self.shell = shell

    def translate(self):
        self.setText(self.shell.ui("alpha.sample.title"))

    def show_route(self, route):
        self.setVisible(route in ("analysis.relations", "analysis.systems", "codex.narration", "curio.list"))

    def open_params(self, route, params):
        OPENED.append((route, tuple(params)))


class SampleService:
    def __init__(self, store):
        self.store = store

    def read(self, query, *, allowed_sources, scopes, cancelled):
        return Result(ResultStatus.OK, (query.scope, len(allowed_sources), len(scopes)))
