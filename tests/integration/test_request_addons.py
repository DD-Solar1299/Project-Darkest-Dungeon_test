"""AI request add-ons and the outside-program example (synthetic files only)."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import json
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

import pytest
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication

import dd_viewer.frontend.app.extension_panel as ep
from dd_viewer.api.methods import METHODS
from dd_viewer.backend.services.common.extensions import ExtensionService
from dd_viewer.frontend.app.request_addon import TOPICS, RequestDialog, RequestMaker
from dd_viewer.shared.models.extensions import AddonError, AddonRequest, parse_addon

from test_home_extensions import form, make_window

app = QApplication.instance() or QApplication([])
ASK = {"format": "dd1-addon", "format_version": 1, "id": "asks", "name": "Asks", "version": "1.0", "permissions": ["ask"],
       "requests": [{"label": "Check", "text": "Check {mod}.\nThen {what} of {mod}.", "commands": ["mods.check", "ui.open"]}]}


def test_request_file_is_checked():
    request = parse_addon(ASK).requests[0]
    assert request.inputs == ("mod", "what") and request.commands == ("mods.check", "ui.open")
    assert request.filled({"mod": "{what}", "what": "list files"}) == "Check {what}.\nThen list files of {what}."
    row = ASK["requests"][0]
    for bad in ({**ASK, "permissions": []}, {**ASK, "requests": "x"}, *({**ASK, "requests": [r]} for r in (
            {**row, "run": "x"}, {**row, "text": " "}, {**row, "text": "a\x00b"}, {**row, "text": "x" * 4001}, {**row, "commands": ["rm -rf"]},
            {**row, "commands": ["mods.check"] * 21}, {**row, "text": "".join("{%d}" % i for i in range(7))}, {"label": "x"}))):
        with pytest.raises(AddonError):
            parse_addon(bad)


def test_unknown_command_blocks_the_addon_and_topics_are_real(tmp_path):
    path = tmp_path / "a.json"
    path.write_text(json.dumps({**ASK, "requests": [{**ASK["requests"][0], "commands": ["mod.builder.save"]}]}), encoding="utf-8")
    assert ExtensionService().check("internal", str(path)) == "addon_command"
    path.write_text(json.dumps(ASK), encoding="utf-8")
    assert ExtensionService().check("internal", str(path)) is None
    assert all(c in METHODS for commands in TOPICS.values() for c in commands)


def test_make_use_and_copy_a_request(tmp_path, monkeypatch):
    window = make_window(tmp_path / "app")
    folder = tmp_path / "mine"
    folder.mkdir()
    try:
        panel, ext = form(window, "internal")
        assert ext.make_request.isVisibleTo(ext)

        def make(dialog):
            dialog.label.setText("")
            dialog.save(folder)
            assert dialog.saved_path is None and dialog.status.text() == window.ui("alpha.extensions.reason.bad_text")
            dialog.label.setText("충돌 보기")
            dialog.save(folder)
            return dialog.saved_path is not None

        monkeypatch.setattr(RequestMaker, "exec", make)
        ext.make_request.click()
        assert ext.status.text().startswith(window.ui("alpha.extensions.request.saved")) and not ext.dirty()
        saved = json.loads(next(folder.iterdir()).read_text(encoding="utf-8"))
        assert saved["permissions"] == ["ask"] and "mods.check" in saved["requests"][0]["commands"]

        shown = []
        monkeypatch.setattr(RequestDialog, "exec", lambda dialog: shown.append(dialog))
        window.open_route("home")
        section = next(s for s in window.findChildren(ep.ExtensionHomeSection))
        section.render()
        button, = section.buttons.values() if len(section.buttons) == 1 else [b for k, b in section.buttons.items() if isinstance(k, tuple)]
        button.click()
        dialog, = shown
        assert not dialog.copy_button.isEnabled() and window.ui("alpha.extensions.request.api_off") in dialog.note.text()
        next(iter(dialog.answers.values())).setText("숲 모드")
        dialog.copy_button.click()
        text = QApplication.clipboard().text()
        assert "숲 모드" in text and "{" not in text and "dd1_mods_check" in text and text.endswith(window.ui("alpha.extensions.request.rule"))
    finally:
        window.close()


def test_dialog_says_when_extended_access_is_needed():
    assert ExtensionService.needs_extended(AddonRequest("a", "b", ("ui.open",)))
    assert not ExtensionService.needs_extended(AddonRequest("a", "b", ("mods.check",)))


def test_outside_program_example_knows_the_address_of_the_app(monkeypatch):
    from dd_viewer.api.server import default_server_name
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "examples"))
    import read_api
    assert read_api.default_address().endswith(default_server_name())


def test_outside_program_example_reads_the_running_api(tmp_path):
    from dd_viewer.api.dispatcher import ApiDispatcher, SessionExecutor
    from dd_viewer.api.server import ApiServer
    from dd_viewer.bootstrap import create_read_session
    from dd_viewer.shared.models.identity import SourceType
    from test_local_api import fixture, register
    fixture(tmp_path / "a", "crusader_test")
    session = create_read_session()
    register(session, tmp_path / "a", SourceType.USER_CUSTOM)
    name = "dd1-example-" + uuid4().hex[:8]
    server = ApiServer(ApiDispatcher(SessionExecutor(session), app_version="9.9"), name=name)
    assert server.start()
    example = Path(__file__).resolve().parents[2] / "examples"
    code = f"import sys; sys.path.insert(0, {str(example)!r}); import read_api; sys.exit(read_api.main('crusader_test', {server.full_name()!r}))"
    run = subprocess.Popen([sys.executable, "-I", "-c", code], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    try:
        deadline = time.monotonic() + 30
        while run.poll() is None and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(.005)
        assert run.poll() == 0, run.communicate(timeout=5)[0]
        out = run.stdout.read()
        assert "DD Viewer 9.9" in out and "- effect crusader_test" in out, out
    finally:
        run.kill()
        run.stdout.close()
        server.close()
        app.processEvents()         # the closed connection still reports to the server object
        server.deleteLater()
        app.sendPostedEvents(server, QEvent.Type.DeferredDelete)
        session.close()
