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
             "mod.hero_template.catalog", "mod.hero_template.check_id"}
    tier2 = {"ui.open", "file.read", "loc.files", "loc.diagnose", "mod.hero_template.plan", "mod.hero_template.check"}
    assert not any("write" in name for name in METHODS)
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


def test_api_switch_storage_and_settings_panel(tmp_path):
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
