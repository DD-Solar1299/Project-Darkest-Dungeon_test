"""Help: bundled texts, version comparison, and no network or browser use before a click."""
import json

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication

from dd_viewer.frontend.app import help_panel
from dd_viewer.frontend.app.help_panel import HelpPanel, help_text, judge, version_key
from dd_viewer.modules import strings


class Shell:
    version, language, app_data_root = "1.2.0", "koreana", None

    def ui(self, key):
        return strings("ko" if self.language == "koreana" else "en")[key]


class Reply(QObject):
    finished = Signal()

    def __init__(self, status, body):
        super().__init__()
        self.status, self.body = status, body

    def attribute(self, _):
        return self.status

    def readAll(self):
        return self.body

    def error(self):
        return None


@pytest.fixture
def panel(monkeypatch):
    QApplication.instance() or QApplication([])
    opened = []
    monkeypatch.setattr(help_panel.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()) or True)
    made = HelpPanel(Shell(), None)
    made.opened, made.asked = opened, []
    yield made
    made.close()


def answer(panel, monkeypatch, status, body=b""):
    reply = Reply(status, body)
    monkeypatch.setattr(panel, "network", type("Net", (), {"get": lambda _, request: panel.asked.append(request) or reply})())
    panel.buttons["check"].click()
    assert not panel.buttons["check"].isEnabled()
    reply.finished.emit()
    assert panel.buttons["check"].isEnabled()
    return panel.status.text()


def test_versions():
    assert version_key("v1.10.0") > version_key("1.9.3") and version_key("1.2") == (1, 2, 0)
    assert version_key("nightly") is None and version_key(None) is None


@pytest.mark.parametrize("status,body,expected", [
    (404, b"", ("none", None)), (500, b"", ("failed", None)), (None, b"", ("failed", None)),
    (200, b"not json", ("failed", None)), (200, b"[]", ("failed", None)),
    (200, json.dumps({"tag_name": "v1.2.0"}).encode(), ("latest", None)),
    (200, json.dumps({"tag_name": "v1.10.0"}).encode(), ("newer", "1.10.0"))])
def test_judge(status, body, expected):
    assert judge(status, body, "1.2.0") == expected


def test_update_check_reports_what_github_said(panel, monkeypatch):
    assert "1.3.0" in answer(panel, monkeypatch, 200, json.dumps({"tag_name": "v1.3.0"}).encode())
    assert answer(panel, monkeypatch, 404) == strings("ko")["alpha.help.none"]
    assert answer(panel, monkeypatch, None) == strings("ko")["alpha.help.failed"]
    assert [r.url().toString() for r in panel.asked] == [help_panel.LATEST_URL] * 3 and not panel.opened


def test_links_open_only_on_click(panel):
    panel.show_route("help.version")
    assert not panel.opened
    panel.buttons["open_downloads"].click()
    panel.buttons["report"].click()
    assert panel.opened == [help_panel.DOWNLOAD_URL, help_panel.REPORT_URL]
    panel.buttons["open_logs"].click()
    assert panel.status.text() == strings("ko")["alpha.help.no_logs"]


def test_texts_follow_route_and_language(panel):
    panel.show_route("help.guide")
    assert not panel.isHidden() and panel.tools.isHidden() and "사용 설명서" in panel.text.toPlainText()
    panel.shell.language = "german"
    panel.translate()
    assert "DD Viewer guide" in panel.text.toPlainText()
    panel.show_route("home")
    assert panel.isHidden()
    for route in help_panel.TEXTS:
        for language in ("ko", "en"):
            assert help_text(route, language).startswith("# ")
