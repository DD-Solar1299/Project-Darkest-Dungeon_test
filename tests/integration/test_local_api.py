"""API stage 4: local read-only JSON-RPC API over Qt IPC (synthetic roots only)."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import json
import time
from uuid import uuid4

from PySide6.QtNetwork import QLocalSocket
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from dd_viewer.api.dispatcher import ApiDispatcher, Connection, SessionExecutor
from dd_viewer.api.methods import METHODS
from dd_viewer.api.server import ApiServer
from dd_viewer.bootstrap import create_read_session
from dd_viewer.frontend.app.task_bridge import TaskBridge
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation, SourceUpdate
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.models.identity import SourceType


def fixture(root, data_id="same"):
    (root / "effects").mkdir(parents=True)
    (root / "effects/a.effects.darkest").write_bytes(f'effect: .name "{data_id}" .buff_ids "sharp"'.encode())


def register(session, root, kind):
    preview = session.execute(ReadCommand(ReadOperation.PREVIEW, path=str(root), source_type=kind), lambda: False).data
    ref = session.execute(ReadCommand(ReadOperation.REGISTER, token=preview.token, confirmed=True), lambda: False).data.refresh_ref
    session.execute(ReadCommand(ReadOperation.REFRESH, source_id=ref.source_id, source_revision=ref.source_revision, confirmed=True), lambda: False)


def call(dispatcher, conn, method, params=None, rid=1):
    out = []
    line = json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}).encode()
    dispatcher.handle_line(line, conn, out.append)
    assert len(out) == 1
    json.dumps(out[0])  # always JSON-serializable
    return out[0]


def wait_for(predicate, timeout=8):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        QApplication.processEvents()
        if predicate():
            return
        QTest.qWait(10)
        time.sleep(.001)
    assert predicate(), "timed out"


def test_method_table_tiers_and_hides_internal_names():
    tier1 = {"session.hello", "system.capabilities", "system.status", "source.list", "data.search",
             "data.list", "data.get", "hero.get", "hero.build", "hero.codex", "hero.skins",
             "catalog.list", "catalog.get", "translation.table",
             "mod.hero_template.catalog", "mod.hero_template.check_id", "loc.resolve"}
    tier2 = {"ui.open", "file.read", "loc.files", "loc.diagnose", "mod.hero_template.plan", "mod.hero_template.check",
             "mod.builder.saved_copies", "mod.builder.inspect_all", "mod.builder.plan", "mod.dlc.inspect", "mod.dlc.plan",
             "mod.overwrite.plan", "mod.overwrite.status", "mod.br.plan", "mod.br.check", "mod.br.missing", "mod.br.supplement_plan",
             *("mod.dll." + n for n in ("find_dlls", "inspect", "texts", "find_value", "edit", "compare", "read_list", "plan")),
             "mod.creation.check", "mod.creation.build", "mod.creation.combine",
             "mod.creation.tool_list", "mod.creation.run_tool"}
    assert not any((name.rsplit(".", 1)[-1] + "_").startswith(("write_", "save_", "apply_")) for name in METHODS)
    core = {n: m for n, m in METHODS.items() if m.summary is None}  # screen-module reads are tested separately
    assert {n for n, m in core.items() if m.tier == 1} == tier1
    assert {n for n, m in core.items() if m.tier == 2} == tier2 and set(core) == tier1 | tier2
    assert not any(op.value in METHODS or op.value.lower() in METHODS for op in ReadOperation)


def test_dispatcher_read_flow_hides_paths_and_pages_with_opaque_cursors(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    fixture(a)
    fixture(b)
    session = create_read_session()
    try:
        register(session, a, SourceType.USER_CUSTOM)
        register(session, b, SourceType.LOCAL_MOD)
        api = ApiDispatcher(SessionExecutor(session), app_version="test")
        conn = Connection()
        denied = call(api, conn, "source.list")["result"]
        assert denied["status"] == "ERROR" and denied["errors"][0]["code"] == "ACCESS_DENIED"
        assert call(api, conn, "session.hello", {"client": ""})["result"]["errors"][0]["code"] == "INVALID_INPUT"
        assert call(api, conn, "session.hello", {"client": "t", "api_version": "2.0"})["result"]["errors"][0]["code"] == "UNSUPPORTED"
        hello = call(api, conn, "session.hello", {"client": "pytest", "api_version": "1.0"})["result"]
        assert hello["status"] == "OK" and "data.search" in hello["data"]["methods"] and hello["api_version"] == "1.0"
        assert call(api, conn, "system.status")["result"]["data"]["busy"] is False

        sources = call(api, conn, "source.list")
        assert sources["result"]["status"] == "OK" and len(sources["result"]["data"]["rows"]) == 2
        dumped = json.dumps(sources)
        assert str(tmp_path) not in dumped and '"path"' not in dumped

        first = call(api, conn, "data.search", {"language": "koreana", "text": "same", "page": {"limit": 1}})["result"]
        assert first["status"] == "OK" and first["data"]["total"] == 2
        cursor = first["data"]["next_cursor"]
        assert isinstance(cursor, str) and len(cursor) == 32
        second = call(api, conn, "data.search", {"language": "koreana", "text": "same", "page": {"limit": 1, "cursor": cursor}})["result"]
        assert first["data"]["items"][0]["record_ref"]["source_id"] != second["data"]["items"][0]["record_ref"]["source_id"]
        only = call(api, conn, "data.search", {"language": "koreana", "text": "same", "source_types": ["local_mod"]})["result"]
        assert only["data"]["total"] == 1

        ref = first["data"]["items"][0]["record_ref"]
        detail = call(api, conn, "data.get", {"record_ref": ref, "index_revision": first["data"]["index_revision"]})
        assert detail["result"]["status"] in ("OK", "PARTIAL"), detail
        assert str(tmp_path) not in json.dumps(detail) and "raw_data" not in json.dumps(detail)

        assert call(api, conn, "data.search", {"language": "koreana", "page": {"cursor": "forged"}})["error"]["code"] == -32602
        assert call(api, conn, "data.search", {"language": "koreana", "page": {"limit": 10_000}})["error"]["code"] == -32602
        assert call(api, conn, "data.search", {"language": "koreana", "source_types": ["save"]})["error"]["code"] == -32602
        assert call(api, conn, "hero.get", {"record_ref": ref, "language": "koreana"})["error"]["code"] == -32602
        assert call(api, conn, "workspace.apply")["error"]["code"] == -32601
        assert call(api, conn, "LIST")["error"]["code"] == -32601
    finally:
        session.close()


def test_dispatcher_rejects_malformed_requests_and_denied_tiers():
    api = ApiDispatcher(SessionExecutor(None))
    out = []
    api.handle_line(b"{not json", Connection(), out.append)
    api.handle_line(b'{"id":1,"method":"system.status"}', Connection(), out.append)
    api.handle_line(b'{"jsonrpc":"2.0","method":"system.status"}', Connection(), out.append)  # notification: no reply
    api.handle_line(b'{"jsonrpc":"2.0","id":2,"method":"system.status","params":[]}', Connection(), out.append)
    assert [o["error"]["code"] for o in out] == [-32700, -32600, -32602]
    none = Connection(tiers=frozenset())
    assert call(api, none, "session.hello", {"client": "x"})["result"]["errors"][0]["code"] == "ACCESS_DENIED"


def test_bridge_external_reads_do_not_reach_ui_completion_or_run_while_busy():
    from dd_viewer.api.bridge import BridgeExecutor
    app = QApplication.instance() or QApplication([])

    class Session:
        def execute(self, command, cancelled):
            return Result(ResultStatus.OK, SourceUpdate((), message_key="source.list"))

        def close(self):
            pass

    bridge = TaskBridge(Session)
    ui, api_results = [], []
    bridge.completed.connect(lambda e, r: ui.append(r))
    executor = BridgeExecutor(bridge)
    try:
        wait_for(lambda: bridge.accepting)
        executor.submit(ReadCommand(ReadOperation.LIST), api_results.append)
        busy = []
        executor.submit(ReadCommand(ReadOperation.LIST), busy.append)
        assert busy[0].errors[0].code.value == "CONFLICT" and busy[0].errors[0].retryable
        wait_for(lambda: bool(api_results))
        assert api_results[0].status is ResultStatus.OK and ui == []
        bridge.submit(ReadCommand(ReadOperation.LIST))
        wait_for(lambda: bool(ui))
        assert len(api_results) == 1
    finally:
        wait_for(lambda: not bridge.busy)
        assert bridge.shutdown()


def test_server_round_trip_over_local_socket(tmp_path):
    app = QApplication.instance() or QApplication([])
    fixture(tmp_path / "a")
    session = create_read_session()
    register(session, tmp_path / "a", SourceType.USER_CUSTOM)
    server = ApiServer(ApiDispatcher(SessionExecutor(session), app_version="test"), name=f"dd1-api-test-{uuid4().hex[:8]}")
    sock = QLocalSocket()
    try:
        assert server.start() and server.listening
        sock.connectToServer(server.name)
        wait_for(lambda: sock.state() == QLocalSocket.LocalSocketState.ConnectedState)
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "session.hello", "params": {"client": "pytest"}},
            {"jsonrpc": "2.0", "id": 2, "method": "data.search", "params": {"language": "koreana", "text": "same"}},
            {"jsonrpc": "2.0", "id": 3, "method": "nope"},
        ]
        sock.write(b"".join(json.dumps(r).encode() + b"\n" for r in requests))
        buf = bytearray()
        replies = {}

        def pump():
            buf.extend(bytes(sock.readAll()))
            while b"\n" in buf:
                line, _, rest = bytes(buf).partition(b"\n")
                buf[:] = rest
                msg = json.loads(line)
                replies[msg["id"]] = msg
            return len(replies) == 3

        wait_for(pump)
        assert replies[1]["result"]["status"] == "OK"
        assert replies[2]["result"]["data"]["total"] == 1
        assert replies[3]["error"]["code"] == -32601
        assert str(tmp_path) not in json.dumps(replies)
    finally:
        sock.abort()
        server.close()
        QTest.qWait(20)
        server.deleteLater()
        QTest.qWait(20)
        session.close()


def test_tier_two_needs_extended_permission_and_ui_open_uses_app_hook(tmp_path):
    from types import SimpleNamespace
    fixture(tmp_path / "a")
    session = create_read_session()
    try:
        register(session, tmp_path / "a", SourceType.USER_CUSTOM)
        opened = []

        def ui_open(address):
            opened.append(address)
            return SimpleNamespace(route_id="hero.list", supported=address == "dd1://hero.list", reason="address_params_not_supported")

        api = ApiDispatcher(SessionExecutor(session), ui_open=ui_open)
        basic = Connection()
        call(api, basic, "session.hello", {"client": "t"})
        assert "ui.open" not in call(api, basic, "system.capabilities")["result"]["data"]["methods"]
        assert call(api, basic, "ui.open", {"address": "dd1://hero.list"})["result"]["errors"][0]["code"] == "ACCESS_DENIED"
        assert opened == []

        extended = Connection(tiers=frozenset({1, 2}))
        caps = call(api, extended, "session.hello", {"client": "t"})["result"]["data"]
        assert {"ui.open", "file.read", "loc.files", "loc.diagnose"} <= set(caps["methods"]) and caps["tiers"] == [1, 2]
        assert call(api, extended, "ui.open", {"address": "dd1://hero.list"})["result"]["data"] == {"route_id": "hero.list"}
        assert call(api, extended, "ui.open", {"address": "dd1://hero.list?x=1"})["result"]["errors"][0]["code"] == "UNSUPPORTED"
        assert call(api, extended, "ui.open", {"address": "https://example.com"})["result"]["errors"][0]["code"] == "INVALID_INPUT"
        assert opened == ["dd1://hero.list", "dd1://hero.list?x=1"]

        source_id = call(api, extended, "source.list")["result"]["data"]["rows"][0]["ref"]["source_id"]
        files = call(api, extended, "loc.files", {"source_id": source_id, "source_type": "user_custom"})["result"]
        assert files["status"] in ("OK", "PARTIAL") and str(tmp_path) not in json.dumps(files)
        assert call(api, extended, "loc.files", {"source_id": source_id, "source_type": "save"})["error"]["code"] == -32602
        assert call(api, extended, "file.read", {"index_revision": 1, "record_ref": {}})["error"]["code"] == -32602
        assert call(api, extended, "file.read", {"index_revision": 1, "record_ref": {}, "file_ref": {"path": "a", "absolute_path": "/x", "source": "base_game"}})["error"]["code"] == -32602
    finally:
        session.close()


def test_api_switch_storage_and_settings_panel(tmp_path, monkeypatch):
    from dd_viewer.backend.settings.api_settings_storage import ApiSettings, FileApiSettingsStorage
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.bootstrap import READ_ROUTES, create_preferences
    from dd_viewer.frontend.app.shell import AppShell
    app = QApplication.instance() or QApplication([])
    storage = FileApiSettingsStorage(tmp_path)
    assert storage.load() == ApiSettings() and storage.load().tiers == frozenset({1})
    (tmp_path / "api_settings.json").write_text("{broken", encoding="utf-8")
    assert FileApiSettingsStorage(tmp_path).load() == ApiSettings()

    navigation = RouteRegistry(enabled_routes=(*READ_ROUTES, "favorites"))
    favorites, settings = create_preferences(navigation)
    window = AppShell(navigation, "test", favorites=favorites, settings_service=settings, api_settings=storage)
    try:
        window.open_route("settings")
        panel = window.preference_panel
        panel.sections.setCurrentIndex([panel.sections.itemData(i) for i in range(panel.sections.count())].index("CFG-09"))
        assert panel.api_enable.isVisibleTo(panel) and not panel.api_extended.isEnabled()
        assert panel.pending.text() == window.ui("alpha.api.stopped")
        panel.api_enable.setChecked(True)
        panel.api_extended.setChecked(True)
        assert FileApiSettingsStorage(tmp_path).load() == ApiSettings(enabled=True, extended=True)
        assert FileApiSettingsStorage(tmp_path).load().tiers == frozenset({1, 2})
        assert "Claude" in panel.api_guide.text() and all(b.text() and not b.text().startswith("alpha.") for b, _, _ in panel.api_buttons)
        panel.api_buttons[2][0].click()
        assert json.loads(QApplication.clipboard().text())["mcpServers"]["dd1-viewer"]["args"][-1] == "--basic"
        assert panel.status.text() == window.ui("alpha.api.copied")
        target = tmp_path / "made.mcpb"
        monkeypatch.setattr("dd_viewer.frontend.app.preferences_panel.QFileDialog.getSaveFileName", lambda *a: (str(target), ""))
        panel.api_buttons[0][0].click()
        assert target.read_bytes()[:2] == b"PK" and panel.status.text() == window.ui("alpha.api.bundle_saved")
        panel.api_enable.setChecked(False)
        assert FileApiSettingsStorage(tmp_path).load() == ApiSettings()
    finally:
        window.close()


def test_catalog_and_translation_reads(tmp_path):
    root = tmp_path / "a"
    (root / "trinkets").mkdir(parents=True)
    (root / "trinkets/base.entries.trinkets.json").write_text(
        '{"entries":[{"id":"sun_ring","rarity":"common","buffs":[],"hero_class_requirements":[]}]}', encoding="utf-8")
    (root / "localization").mkdir()
    (root / "localization/a.string_table.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><root><language id="english"><entry id="str_inventory_title_trinketsun_ring">Sun Ring</entry></language>'
        '<language id="koreana"></language></root>', encoding="utf-8")
    session = create_read_session()
    try:
        register(session, root, SourceType.USER_CUSTOM)
        api = ApiDispatcher(SessionExecutor(session))
        conn = Connection()
        call(api, conn, "session.hello", {"client": "t"})
        listed = call(api, conn, "catalog.list", {"category": "trinket", "language": "english"})["result"]
        assert listed["status"] in ("OK", "PARTIAL"), listed
        assert call(api, conn, "catalog.list", {"category": "weapons", "language": "english"})["error"]["code"] == -32602
        items = listed["data"]["items"]
        assert len(items) == 1
        detail = call(api, conn, "catalog.get", {"record_ref": items[0]["ref"], "language": "english",
                                                 "index_revision": listed["data"]["index_revision"]})
        assert detail["result"]["status"] in ("OK", "PARTIAL"), detail
        table = call(api, conn, "translation.table", {"language": "koreana", "limit": 50})["result"]
        assert table["status"] in ("OK", "PARTIAL"), table
        assert call(api, conn, "translation.table", {"language": "english"})["result"]["status"] == "ERROR"
        assert call(api, conn, "translation.table", {"language": "koreana", "limit": 0})["error"]["code"] == -32602
        assert str(tmp_path) not in json.dumps(listed) + json.dumps(table)
    finally:
        session.close()


def test_hero_template_reads_and_write_is_never_exposed(tmp_path):
    api = ApiDispatcher(SessionExecutor(None))
    basic, extended = Connection(), Connection(tiers=frozenset({1, 2}))
    for conn in (basic, extended):
        call(api, conn, "session.hello", {"client": "t"})
    catalog = call(api, basic, "mod.hero_template.catalog")["result"]
    assert catalog["status"] == "OK" and catalog["data"]["components"]
    assert call(api, basic, "mod.hero_template.check_id", {"hero_id": "my_hero"})["result"]["data"] == []
    assert call(api, basic, "mod.hero_template.check_id", {"hero_id": "x", "game": "/"})["error"]["code"] == -32602
    assert call(api, basic, "mod.hero_template.check_id")["error"]["code"] == -32602
    denied = call(api, basic, "mod.hero_template.plan", {"hero_id": "my_hero"})["result"]
    assert denied["errors"][0]["code"] == "ACCESS_DENIED"
    plan = call(api, extended, "mod.hero_template.plan", {"hero_id": "my_hero", "mod_title": "Test"})["result"]
    assert plan["status"] == "OK" and plan["data"]["hero_id"] == "my_hero" and plan["data"]["files"]
    folder = tmp_path / "mod"
    folder.mkdir()
    before = sorted(p.name for p in folder.iterdir())
    checked = call(api, extended, "mod.hero_template.check", {"hero_id": "my_hero", "folder": str(folder)})["result"]
    assert checked["status"] == "OK" and sorted(p.name for p in folder.iterdir()) == before
    assert call(api, extended, "mod.hero_template.write", {"hero_id": "my_hero", "output": str(tmp_path)})["error"]["code"] == -32601
    assert not (tmp_path / "my_hero").exists()


def test_screen_module_reads_are_exposed_except_raw_bytes(tmp_path):
    from dd_viewer.api.methods import MODULE_EXCLUDED
    expected = {"monster.list", "monster.viewer", "monster.build", "monster.codex", "monster.skin",
                "dungeon.viewer", "dungeon.build", "dungeon.codex", "dungeon.skin",
                "curio.list", "curio.viewer", "curio.codex", "curio.skin", "hamlet.list", "hamlet.get",
                "mods.list", "mods.check", "resource.list", "resource.get"}
    assert expected <= set(METHODS) and not (MODULE_EXCLUDED & set(METHODS))
    assert all(METHODS[n].tier == 1 and METHODS[n].summary for n in expected)
    fixture(tmp_path / "a")
    session = create_read_session()
    try:
        register(session, tmp_path / "a", SourceType.USER_CUSTOM)
        api = ApiDispatcher(SessionExecutor(session))
        conn = Connection()
        call(api, conn, "session.hello", {"client": "t"})
        for name in ("monster.list", "hamlet.list", "curio.list", "resource.list", "mods.list"):
            reply = call(api, conn, name, {"language": "english"})["result"]
            assert reply["status"] in ("OK", "PARTIAL", "ERROR"), (name, reply)
            assert not any(e["code"] == "INTERNAL_ERROR" for e in reply["errors"]), (name, reply)
            assert str(tmp_path) not in json.dumps(reply), name
        assert call(api, conn, "monster.list", {"language": "english"})["result"]["status"] in ("OK", "PARTIAL")
        assert call(api, conn, "monster.image", {"language": "english"})["error"]["code"] == -32601
        assert call(api, conn, "mods.check", {"source_ids": "x"})["error"]["code"] == -32602
    finally:
        session.close()


def test_loc_resolve_finds_exact_keys_and_marks_fallback(tmp_path):
    for name, text in (("a", "Sun"), ("b", "Moon")):
        folder = tmp_path / name / "localization"
        folder.mkdir(parents=True)
        (folder / "a.string_table.xml").write_text(
            f'<?xml version="1.0" encoding="UTF-8"?><root><language id="english"><entry id="k1">{text}</entry>'
            '<entry id="k2">Only English</entry></language><language id="koreana"><entry id="k3">달</entry></language></root>', encoding="utf-8")
    session = create_read_session()
    try:
        register(session, tmp_path / "a", SourceType.USER_CUSTOM)
        register(session, tmp_path / "b", SourceType.LOCAL_MOD)
        api, conn = ApiDispatcher(SessionExecutor(session)), Connection()
        call(api, conn, "session.hello", {"client": "t"})
        reply = call(api, conn, "loc.resolve", {"keys": ["k1", "k3"], "language": "english", "fallback_language": "koreana"})["result"]
        assert reply["status"] == "OK", reply
        assert [(k["key"], k["status"]) for k in reply["data"]["keys"]] == [("k1", "SEVERAL"), ("k3", "FALLBACK")]
        assert {t for r in reply["data"]["keys"][0]["found"] for t in r["texts"]} == {"Sun", "Moon"}
        reply = call(api, conn, "loc.resolve", {"keys": ["k1", "k2", "nope"], "language": "english", "source_types": ["local_mod"]})["result"]
        assert [k["status"] for k in reply["data"]["keys"]] == ["FOUND", "FOUND", "MISSING"]
        assert str(tmp_path) not in json.dumps(reply)
        for bad in ({"keys": []}, {"keys": "k1"}, {"keys": [1]}):
            assert call(api, conn, "loc.resolve", {**bad, "language": "english"})["error"]["code"] == -32602
        assert call(api, conn, "loc.resolve", {"keys": [str(i) for i in range(201)], "language": "english"})["result"]["status"] == "ERROR"
    finally:
        session.close()


def test_report_performance_and_codex_reads(tmp_path):
    fixture(tmp_path / "a")
    session = create_read_session()
    try:
        register(session, tmp_path / "a", SourceType.USER_CUSTOM)
        api = ApiDispatcher(SessionExecutor(session))
        basic, extended = Connection(), Connection(tiers=frozenset({1, 2}))
        for conn in (basic, extended):
            call(api, conn, "session.hello", {"client": "t"})
        sources = call(api, basic, "analysis_reports.sources")["result"]
        assert sources["status"] == "OK" and len(sources["data"]["sources"]) == 1
        report = call(api, basic, "analysis_reports.build", {"filters": {"kind": "status"}})["result"]
        assert report["status"] in ("OK", "PARTIAL") and report["data"]["sections"], report
        timing = call(api, basic, "analysis_performance.sources")["result"]
        assert timing["status"] == "OK"
        run = {"filters": {"sources": [str(r["ref"]["source_id"]) for r in call(api, basic, "source.list")["result"]["data"]["rows"]], "parts": ["search"]}}
        assert call(api, basic, "analysis_performance.run", run)["result"]["errors"][0]["code"] == "ACCESS_DENIED"
        measured = call(api, extended, "analysis_performance.run", run)["result"]
        assert measured["status"] in ("OK", "PARTIAL"), measured
        choices = call(api, basic, "codex.choices", {"filters": {"type": "narration"}})["result"]
        assert not any(e["code"] == "INTERNAL_ERROR" for e in choices["errors"]), choices
        assert str(tmp_path) not in json.dumps([sources, report, timing, measured, choices])
        assert call(api, extended, "codex.record")["error"]["code"] == -32601
        skills = call(api, basic, "catalog.list", {"category": "effect", "language": "english"})["result"]
        assert skills["status"] in ("OK", "PARTIAL") and len(skills["data"]["items"]) == 1
    finally:
        session.close()


def test_mod_tool_previews_read_folders_and_write_nothing(tmp_path):
    mod, other, game = tmp_path / "mod", tmp_path / "other", tmp_path / "game"
    fixture(mod)
    fixture(other)
    (mod / "effects/b.effects.darkest").write_bytes(b'effect: .name "more"')
    (mod / "project.xml").write_text("<project><Title>My Mod</Title></project>", encoding="utf-8")
    for folder in ("heroes", "effects", "shared"):
        (game / folder).mkdir(parents=True)
    (game / "effects/a.effects.darkest").write_bytes(b"old")
    for exe in ("_windows/win64", "_windows"):
        (game / exe).mkdir(parents=True, exist_ok=True)
        (game / exe / "Darkest.exe").write_bytes(b"MZ")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    api = ApiDispatcher(SessionExecutor(None))
    basic, extended = Connection(), Connection(tiers=frozenset({1, 2}))
    for conn in (basic, extended):
        call(api, conn, "session.hello", {"client": "t"})
    source = {"kind": "folder", "path": str(mod)}

    def data(name, params):
        reply = call(api, extended, name, params)["result"]
        assert reply["status"] == "OK", reply
        return reply["data"]

    assert call(api, basic, "mod.dlc.plan", {"source": source, "name": "x"})["result"]["errors"][0]["code"] == "ACCESS_DENIED"
    assert data("mod.builder.saved_copies", {}) == []
    rows = data("mod.builder.inspect_all", {"sources": [source, {"kind": "folder", "path": str(tmp_path / "none")}]})
    assert rows[0]["info"]["files"] == 2 and rows[1]["refused"]
    merged = data("mod.builder.plan", {"mods": [source, {"kind": "folder", "path": str(other)}], "mode": "whole", "max_rows": 1})
    assert merged["refused"] is None and len(merged["plan"]["files"]) == 1
    assert data("mod.builder.plan", {"mods": [{"kind": "saved", "id": "no"}]})["refused"] == "saved_missing"
    assert data("mod.dlc.inspect", {"source": source})["refused"] is None
    dlc = data("mod.dlc.plan", {"source": source, "name": "my_mod", "max_rows": 1})
    assert dlc["plan"]["folder"].startswith("dlc/") and dlc["plan"]["cut"]["files"] > 1
    over = data("mod.overwrite.plan", {"source": source, "game": str(game)})
    assert over["refused"] is None and over["plan"]["changed"] == 1, over
    assert data("mod.br.plan", {"source": str(mod), "br": str(game)})["refused"] == "not_reliquary"
    assert data("mod.br.check", {"content": {"folder": str(mod)}, "br": str(game)})["refused"] == "not_reliquary"
    assert data("mod.br.check", {"content": {"files": 1}, "br": str(game)})["refused"] == "unreadable"
    assert data("mod.br.missing", {"br": str(game), "dd1": str(game)})["refused"] == "not_reliquary"
    assert data("mod.overwrite.status", {"folder": str(mod), "game": str(game)})["refused"] == "not_a_result"
    for params in ({"source": "x", "name": "a"}, {"source": source}, {"source": source, "name": "a", "destination": "/"},
                   {"source": source, "name": "a", "max_rows": 0}):
        assert call(api, extended, "mod.dlc.plan", params)["error"]["code"] == -32602, params
    for name in ("mod.builder.save", "mod.dlc.write", "mod.overwrite.write", "mod.br.write", "mod.br.supplement_write", "mod.dll.write"):
        assert call(api, extended, name)["error"]["code"] == -32601
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def test_slow_calls_leave_the_ui_thread_and_are_bounded(monkeypatch):
    import threading
    from dd_viewer.api import dispatcher as module
    from dd_viewer.api.bridge import BackgroundCalls
    from dd_viewer.api.methods import Method
    app = QApplication.instance() or QApplication([])
    release, threads = threading.Event(), []

    def work(params):
        threads.append(threading.current_thread())
        release.wait(5)
        return params["n"]

    monkeypatch.setitem(module.METHODS, "test.slow", Method("test.slow", 1, local=work, slow=True))
    background = BackgroundCalls()
    api, conn, out = ApiDispatcher(SessionExecutor(None), background=background), Connection(), []
    call(api, conn, "session.hello", {"client": "t"})
    for n in range(background.MAX_WAITING + 1):
        api.handle({"jsonrpc": "2.0", "id": n, "method": "test.slow", "params": {"n": n}}, conn, out.append)
    assert len(out) == 1 and out[0]["result"]["errors"][0]["code"] == "CONFLICT"
    release.set()
    wait_for(lambda: len(out) == background.MAX_WAITING + 1)
    assert [o["result"]["data"] for o in out[1:]] == list(range(background.MAX_WAITING))
    assert threading.current_thread() not in threads


def test_creation_reads_use_saved_plans_and_never_save(tmp_path):
    from dd_viewer.api.mcp_adapter import TOOLS
    from dd_viewer.backend.services.creation import plans, recipes
    from dd_viewer.backend.settings.creation_plan_storage import CreationPlanStorage
    from dd_viewer.modules import AppContext, app_context, set_app_context
    from dd_viewer.shared.models.creation import RECIPES
    context, home = app_context(), tmp_path / "app"
    home.mkdir()
    set_app_context(AppContext(app_root=home))
    session = create_read_session(app_root=home)
    try:
        fixture(tmp_path / "a")
        register(session, tmp_path / "a", SourceType.USER_CUSTOM)
        saved = CreationPlanStorage(home).save({**plans.new_plan("overhaul"), "title": "Big"})
        before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
        api, basic, extended = ApiDispatcher(SessionExecutor(session)), Connection(), Connection(tiers=frozenset({1, 2}))
        for conn in (basic, extended):
            call(api, conn, "session.hello", {"client": "t"})
        listed = call(api, basic, "creation.plans")["result"]
        assert listed["data"]["plans"][0]["title"] == "Big" and str(tmp_path) not in json.dumps(listed)
        known = call(api, basic, "creation.ids")["result"]["data"]
        assert known["effect"] == ["same"]
        plan_id = listed["data"]["plans"][0]["id"]
        assert call(api, basic, "mod.creation.check", {"plan_id": plan_id})["result"]["errors"][0]["code"] == "ACCESS_DENIED"
        checked = call(api, extended, "mod.creation.check", {"plan_id": plan_id, "known": known})["result"]
        assert checked["status"] == "OK" and "findings" in checked["data"], checked
        assert call(api, extended, "mod.creation.check", {"plan": saved})["result"]["data"]["ok"] == checked["data"]["ok"]
        assert call(api, extended, "mod.creation.combine", {"plan_id": plan_id})["result"]["data"]["refused"]
        for params in ({"plan_id": "../x"}, {"plan_id": str(uuid4())}, {"plan_id": plan_id, "plan": saved}, {}):
            reply = call(api, extended, "mod.creation.check", params)
            assert "error" in reply or reply["result"]["status"] == "ERROR", params
        text = TOOLS["dd1_mod_creation_build"][1]["description"]
        for recipe in RECIPES:
            form = recipes.start(recipe.recipe_id)
            built = call(api, extended, "mod.creation.build", {"recipe": recipe.recipe_id, "mod_id": "my_mod", "title": "T", **form})["result"]
            assert built["status"] == "OK" and "files" in built["data"] and recipe.recipe_id in text, built
        for name in ("save_plan", "save_mod", "save_combined", "save_request", "save_tool", "save_tool_mod", "write_tool"):
            assert call(api, extended, "mod.creation." + name)["error"]["code"] == -32601
        assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before
    finally:
        session.close()
        set_app_context(context)


def test_creation_samples_and_own_tools(tmp_path):
    from dd_viewer.backend.services.creation import tools
    from dd_viewer.backend.services.creation.service import CreationService
    from dd_viewer.modules import AppContext, app_context, set_app_context
    context, home, mod = app_context(), tmp_path / "app", tmp_path / "a"
    home.mkdir()
    fixture(mod)
    (mod / "effects/c.effects.darkest").write_bytes(b'effect: .name "Riposte 1" .target "performer" .chance 100% .riposte 1 .duration 2\n'
                                                    b'effect: .name "Guard" .target "target" .chance 100% .guard 1 .duration 2')
    set_app_context(AppContext(app_root=home))
    session = create_read_session(app_root=home)
    try:
        register(session, mod, SourceType.USER_CUSTOM)
        api, basic, extended = ApiDispatcher(SessionExecutor(session)), Connection(), Connection(tiers=frozenset({1, 2}))
        for conn in (basic, extended):
            call(api, conn, "session.hello", {"client": "t"})

        def data(name, params):
            reply = call(api, extended, name, params)["result"]
            assert reply["status"] == "OK", reply
            return reply["data"]

        assert call(api, basic, "creation.samples")["result"]["errors"][0]["code"] == "ACCESS_DENIED"
        assert "Riposte 1" in data("creation.samples", {"filters": {"names_only": True}})["effect"]
        samples = data("creation.samples", {"filters": {"ids": ["Riposte 1"]}})
        assert list(samples["effect"]) == ["Riposte 1"]
        form = {"mod_id": "my_mod", "title": "T"}
        combat = {**form, "recipe": "combat", "values": {}, "rows": [{"sample": "Riposte 1", "percent": "80"}]}
        assert not data("mod.creation.build", combat)["ok"]
        built = data("mod.creation.build", {**combat, "samples": samples})
        assert built["ok"] and any(".chance 80%" in f["content"] for f in built["files"]), built
        for bad in ("x", {"effect": {"a": 1}}, {"quest": {"q": {"text": "["}}}, {"quest": {"q": {"text": "{}", "texts": [1]}}}):
            assert call(api, extended, "mod.creation.build", {**combat, "samples": bad})["error"]["code"] == -32602, bad

        tool = {**tools.new_tool("Mine"), "steps": [tools.step("combat", {}, combat["rows"])],
                "inputs": [{"step": 0, "row": 0, "key": "percent", "label": "chance"}]}
        tool = CreationService(app_root=home).save_tool(tool)["plan"]
        before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
        assert [t["id"] for t in data("mod.creation.tool_list", {})["tools"]] == [tool["id"]]
        run = {**form, "tool_id": tool["id"], "samples": samples}
        for answers, chance in (({}, "80%"), ({"answers": ["35"]}, "35%")):
            made = data("mod.creation.run_tool", {**run, **answers})
            assert made["ok"] and any(".chance " + chance in f["content"] for f in made["files"]), made
        for change in ({"answers": ["1", "2"]}, {"answers": "35"}, {"tool_id": str(uuid4())}, {"tool": tool}):
            assert call(api, extended, "mod.creation.run_tool", {**run, **change})["error"]["code"] == -32602, change
        assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before
    finally:
        session.close()
        set_app_context(context)
