"""Help (help.guide, help.version): bundled text, a click-only update check and links for reports.

The only network request here is the update check, sent when the user presses the button. It carries no
user data. Everything else opens the browser or a folder.
"""
from importlib.resources import files
import json
import re

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QHBoxLayout, QTextBrowser, QVBoxLayout, QWidget

from dd_viewer.frontend.components.primitives import ActionButton
from dd_viewer.frontend.components.primitives import label as plain_label

REPOSITORY = "DD-Solar1299/Project-Darkest-Dungeon_test"  # change here when releases move
LATEST_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
DOWNLOAD_URL = f"https://github.com/{REPOSITORY}/releases"
REPORT_URL = f"https://github.com/{REPOSITORY}/issues/new?template=bug_report.yml"
TEXTS = {"help.guide": "guide", "help.version": "changes"}
BUTTONS = ("check", "open_downloads", "report", "open_logs")
TIMEOUT_MS = 15_000


def version_key(text):
    """'v1.2.3' → (1, 2, 3); None when it is not a plain version number."""
    match = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?", text or "")
    return tuple(int(part or 0) for part in match.groups()) if match else None


def judge(status, body, current):
    """(message key, new version or None) for the answer of the latest-release request."""
    if status == 404:
        return "none", None
    try:
        tag = json.loads(body)["tag_name"] if status == 200 else None
        latest, mine = version_key(tag), version_key(current)
    except (ValueError, KeyError, TypeError):
        return "failed", None
    if latest is None or mine is None:
        return "failed", None
    return ("newer", tag.removeprefix("v")) if latest > mine else ("latest", None)


def help_text(route, language):
    name = f"{TEXTS[route]}.{'ko' if language.startswith('ko') else 'en'}.md"
    return files("dd_viewer.modules").joinpath("help_text", name).read_text(encoding="utf-8")


class HelpPanel(QWidget):
    def __init__(self, shell, bridge):
        super().__init__()
        self.setObjectName("helpPanel")
        self.shell, self.route = shell, None
        self.reply = self.message = None
        self.network = QNetworkAccessManager(self)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.tools = QWidget()
        tools = QVBoxLayout(self.tools)
        tools.setContentsMargins(0, 0, 0, 0)
        self.current = plain_label()
        tools.addWidget(self.current)
        row = QHBoxLayout()
        self.buttons = {}
        for name in BUTTONS:
            button = self.buttons[name] = ActionButton()
            button.setObjectName(f"help_{name}")
            button.clicked.connect(getattr(self, name))
            row.addWidget(button)
        row.addStretch(1)
        tools.addLayout(row)
        self.status = plain_label()
        self.privacy = plain_label()
        tools.addWidget(self.status)
        tools.addWidget(self.privacy)
        root.addWidget(self.tools)
        self.text = QTextBrowser()
        self.text.setObjectName("helpText")
        self.text.setOpenLinks(False)
        self.text.setMinimumHeight(520)
        root.addWidget(self.text, 1)
        self.translate()

    def say(self, key, **values):
        text = self.shell.ui("alpha.help." + key)
        return text.format(**values) if values else text

    def translate(self):
        self.current.setText(self.say("current", version=self.shell.version))
        self.privacy.setText(self.say("privacy"))
        for name, button in self.buttons.items():
            button.setText(self.say(name))
            button.setAccessibleName(self.say(name))
        self.show_message()
        if self.route:
            self.text.setMarkdown(help_text(self.route, self.shell.language))

    def show_route(self, route):
        self.setVisible(route in TEXTS)
        if route not in TEXTS:
            return
        self.tools.setVisible(route == "help.version")
        if route != self.route:
            self.route = route
            self.text.setMarkdown(help_text(route, self.shell.language))

    def show_message(self, *message):
        if message:
            self.message = message
        key, values = self.message or (None, {})
        self.status.setText(self.say(key, **values) if key else "")
        self.status.setVisible(bool(key))

    def check(self):
        if self.reply is not None:
            return
        request = QNetworkRequest(QUrl(LATEST_URL))
        request.setRawHeader(b"User-Agent", b"DD-Viewer")
        request.setRawHeader(b"Accept", b"application/vnd.github+json")
        request.setTransferTimeout(TIMEOUT_MS)
        self.buttons["check"].setEnabled(False)
        self.show_message("checking", {})
        self.reply = self.network.get(request)
        self.reply.finished.connect(self.checked)

    def checked(self):
        reply, self.reply = self.reply, None
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        key, version = judge(status, bytes(reply.readAll()), self.shell.version)
        if status is None or reply.error() == QNetworkReply.NetworkError.OperationCanceledError:
            key, version = "failed", None
        reply.deleteLater()
        self.buttons["check"].setEnabled(True)
        self.show_message(key, {"version": version} if version else {})

    def open_downloads(self):
        self.open_target(QUrl(DOWNLOAD_URL))

    def report(self):
        self.open_target(QUrl(REPORT_URL))

    def open_logs(self):
        root = self.shell.app_data_root
        folder = root / "logs" if root is not None else None
        if folder is None or not folder.is_dir():
            self.show_message("no_logs", {})
            return
        self.open_target(QUrl.fromLocalFile(str(folder)))

    def open_target(self, url):
        if not QDesktopServices.openUrl(url):
            self.show_message("open_failed", {"target": url.toDisplayString()})
