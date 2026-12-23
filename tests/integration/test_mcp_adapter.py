"""API stage 5: MCP stdio adapter forwarding to the app's local API (synthetic roots only)."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import json
import queue
import subprocess
import sys
import threading
import time
from uuid import uuid4

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from dd_viewer.api.dispatcher import ApiDispatcher, SessionExecutor
from dd_viewer.api.mcp_adapter import LATEST, TIER1, TOOLS, ApiUnavailable, McpServer
from dd_viewer.api.methods import METHODS
from dd_viewer.api.server import ApiServer
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation
from dd_viewer.shared.models.identity import SourceType


def rpc(server, method, params=None, rid=1):
    return server.handle({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}})


def test_handshake_tool_list_and_error_mapping_without_app():
    calls = []
    allowed = []

    def fake(method, params):
        calls.append((method, dict(params)))
        if method == "data.get":
            raise ApiUnavailable("not running")
        if method == "system.capabilities":
            return {"jsonrpc": "2.0", "id": 1, "result": {"status": "OK", "data": {"methods": allowed}}}
        if method == "hero.get":
            return {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Invalid params: index_revision required"}}
        return {"jsonrpc": "2.0", "id": 1, "result": {"status": "OK", "data": {"x": 1}}}

    mcp = McpServer(fake)
    init = rpc(mcp, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}})
    assert init["result"]["protocolVersion"] == "2025-06-18" and init["result"]["capabilities"] == {"tools": {"listChanged": False}}
    assert rpc(mcp, "initialize", {"protocolVersion": "1999-01-01"})["result"]["protocolVersion"] == LATEST
    assert mcp.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    tools = rpc(mcp, "tools/list")["result"]["tools"]
    assert [t["name"] for t in tools] == list(TIER1) and "dd1.ui.open" not in TIER1
    allowed[:] = ["ui.open", "loc.files"]
    names = [t["name"] for t in rpc(mcp, "tools/list")["result"]["tools"]]
    assert names == [n for n, (api, _) in TOOLS.items() if n in TIER1 or api in ("ui.open", "loc.files")]
    assert "dd1.ui.open" in names and "dd1.loc.files" in names and "dd1.monster.list" in TIER1
    tools = rpc(mcp, "tools/list")["result"]["tools"]
    assert all(t["annotations"]["readOnlyHint"] and t["inputSchema"]["type"] == "object" for t in tools)
    assert {api for api, _ in TOOLS.values()} == set(METHODS) - {"session.hello", "system.capabilities"}

    ok = rpc(mcp, "tools/call", {"name": "dd1.data.search", "arguments": {"language": "koreana"}})["result"]
    assert ok["isError"] is False and ok["structuredContent"]["data"] == {"x": 1}
    assert calls[-1] == ("data.search", {"language": "koreana"})
    assert rpc(mcp, "tools/call", {"name": "dd1.data.get", "arguments": {}})["result"]["isError"] is True
    assert "index_revision" in rpc(mcp, "tools/call", {"name": "dd1.hero.get", "arguments": {}})["result"]["content"][0]["text"]
    assert rpc(mcp, "tools/call", {"name": "workspace.apply"})["error"]["code"] == -32602
    assert rpc(mcp, "resources/list")["error"]["code"] == -32601


def test_adapter_process_reaches_running_api_over_ipc(tmp_path):
    app = QApplication.instance() or QApplication([])
    root = tmp_path / "a"
    (root / "effects").mkdir(parents=True)
    (root / "effects/a.effects.darkest").write_bytes(b'effect: .name "same" .buff_ids "sharp"')
    session = create_read_session()
    preview = session.execute(ReadCommand(ReadOperation.PREVIEW, path=str(root), source_type=SourceType.USER_CUSTOM), lambda: False).data
    ref = session.execute(ReadCommand(ReadOperation.REGISTER, token=preview.token, confirmed=True), lambda: False).data.refresh_ref
    session.execute(ReadCommand(ReadOperation.REFRESH, source_id=ref.source_id, source_revision=ref.source_revision, confirmed=True), lambda: False)
    name = f"dd1-mcp-test-{uuid4().hex[:8]}"
    server = ApiServer(ApiDispatcher(SessionExecutor(session), app_version="test"), name=name)
    assert server.start()
    proc = subprocess.Popen([sys.executable, "-I", "-m", "dd_viewer.api.mcp_adapter", "--server-name", name],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=tmp_path, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
                            text=True, encoding="utf-8")
    lines = queue.Queue()
    threading.Thread(target=lambda: [lines.put(l) for l in proc.stdout], daemon=True).start()

    def ask(message):
        proc.stdin.write(json.dumps(message) + "\n")
        proc.stdin.flush()
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            QApplication.processEvents()
            try:
                return json.loads(lines.get_nowait())
            except queue.Empty:
                QTest.qWait(10)
        raise AssertionError("adapter did not answer")

    try:
        assert ask({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": LATEST}})["result"]["serverInfo"]["name"] == "dd1-viewer"
        found = ask({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                     "params": {"name": "dd1.data.search", "arguments": {"language": "koreana", "text": "same"}}})["result"]
        assert found["isError"] is False and found["structuredContent"]["data"]["total"] == 1
        assert str(tmp_path) not in json.dumps(found)
        bad = ask({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "dd1.hero.get", "arguments": {}}})["result"]
        assert bad["isError"] is True
    finally:
        proc.stdin.close()
        proc.wait(10)
        server.close()
        QTest.qWait(20)
        server.deleteLater()
        QTest.qWait(20)
        session.close()
    assert proc.returncode == 0


def test_adapter_reports_missing_app_as_tool_error(tmp_path):
    proc = subprocess.run([sys.executable, "-I", "-m", "dd_viewer.api.mcp_adapter", "--server-name", f"dd1-none-{uuid4().hex[:8]}"],
                          input=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                            "params": {"name": "dd1.system.status", "arguments": {}}}) + "\n",
                          capture_output=True, text=True, encoding="utf-8", cwd=tmp_path, timeout=30,
                          env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
    reply = json.loads(proc.stdout)
    assert proc.returncode == 0 and reply["result"]["isError"] is True and "--api" in reply["result"]["content"][0]["text"]


def test_stateless_revision_checks_every_request():
    def fake(method, params):
        if method == "system.capabilities":
            return {"jsonrpc": "2.0", "id": 1, "result": {"status": "OK", "data": {"methods": ["ui.open"]}}}
        return {"jsonrpc": "2.0", "id": 1, "result": {"status": "OK", "data": 1}}

    mcp = McpServer(fake)
    prefix = "io.modelcontextprotocol/"
    meta = {prefix + "protocolVersion": "2026-07-28", prefix + "clientCapabilities": {}}
    found = rpc(mcp, "server/discover", {"_meta": meta})["result"]
    assert found["supportedVersions"] == ["2026-07-28"] and found["resultType"] == "complete" and found["capabilities"] == {"tools": {}}
    assert found["_meta"][prefix + "serverInfo"]["name"] == "dd1-viewer" and found["ttlMs"] > 0 and found["cacheScope"] == "public"
    listed = rpc(mcp, "tools/list", {"_meta": meta})["result"]
    assert listed["cacheScope"] == "private" and "ttlMs" in listed and "dd1.ui.open" in [t["name"] for t in listed["tools"]]
    done = rpc(mcp, "tools/call", {"_meta": meta, "name": "dd1.system.status", "arguments": {}})["result"]
    assert done["resultType"] == "complete" and done["isError"] is False
    assert rpc(mcp, "tools/call", {"_meta": meta, "name": "nope"})["error"]["code"] == -32602
    wrong = rpc(mcp, "tools/list", {"_meta": {**meta, prefix + "protocolVersion": "1900-01-01"}})["error"]
    assert wrong["code"] == -32022 and wrong["data"] == {"supported": ["2026-07-28"], "requested": "1900-01-01"}
    assert rpc(mcp, "server/discover")["error"]["code"] == -32602
    assert rpc(mcp, "tools/list", {"_meta": {prefix + "protocolVersion": "2026-07-28"}})["error"]["code"] == -32602
    assert rpc(mcp, "ping", {"_meta": meta})["error"]["code"] == -32601
    # Older clients on the same process are answered as before.
    old = rpc(mcp, "tools/list", {"_meta": {"progressToken": 1}})["result"]
    assert set(old) == {"tools"} and rpc(mcp, "ping")["result"] == {}


def test_catalog_tool_offers_every_category():
    from dd_viewer.shared.models.catalog import CATEGORY_BY_ID
    schema = TOOLS["dd1.catalog.list"][1]["inputSchema"]
    assert set(schema["properties"]["category"]["enum"]) == set(CATEGORY_BY_ID)
