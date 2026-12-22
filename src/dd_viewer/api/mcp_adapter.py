"""MCP stdio adapter: a separate small program that forwards MCP tool calls to the
running DD1 app over the local API (Qt IPC). It holds no game data and no authority
of its own; the app decides what each call may do.

Run: ``dd1-mcp`` or ``python -m dd_viewer.api.mcp_adapter [--server-name NAME]``.
Speaks MCP 2025-11-25 (initialize handshake, newline-delimited JSON on stdio);
also answers clients that request 2025-06-18, 2025-03-26 or 2024-11-05.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Mapping
from typing import Any, TextIO

from dd_viewer.api import API_VERSION
from dd_viewer.api.methods import METHODS

LATEST = "2025-11-25"
SUPPORTED = (LATEST, "2025-06-18", "2025-03-26", "2024-11-05")
SERVER_INFO = {"name": "dd1-viewer", "title": "Darkest Dungeon 1 Viewer (read-only)", "version": API_VERSION}
INSTRUCTIONS = ("Read-only access to the Darkest Dungeon 1 data loaded in the user's running DD Viewer app. "
                "Start with dd1.data.search, then pass an item's record_ref and the page's index_revision to "
                "dd1.data.get or dd1.hero.*. The app must be started with --api.")

_TYPES = {"type": "array", "items": {"enum": ["base_game", "local_mod", "steam_mod", "user_custom"]},
          "description": "Source kinds to include (default: all)."}
_LANG = {"type": "string", "description": "Game language key, e.g. koreana or english."}
_PAGE = {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 200},
                                          "cursor": {"type": ["string", "null"]}}}
_REF = {"type": "object", "description": "record_ref exactly as returned by a search or list item.",
        "required": ["entity_type", "record_id", "data_id", "source", "source_id"]}
_REV = {"type": "integer", "minimum": 0, "description": "index_revision from the page that returned record_ref."}
_RO = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}


def _schema(props: dict, required: tuple[str, ...] = ()) -> dict:
    return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}


def _hero(desc: str) -> dict:
    return {"description": desc, "inputSchema": _schema({"record_ref": _REF, "index_revision": _REV, "language": _LANG,
            "reference_language": _LANG, "source_types": _TYPES}, ("record_ref", "index_revision", "language"))}


# MCP tool name -> (API method, definition). Order is deterministic for client caching.
TOOLS: dict[str, tuple[str, dict]] = {
    "dd1.system.status": ("system.status", {"description": "App and API version and whether the app is busy.",
                                            "inputSchema": _schema({})}),
    "dd1.source.list": ("source.list", {"description": "Registered data sources (game, mods) and scan state. Paths are hidden.",
                                        "inputSchema": _schema({})}),
    "dd1.data.search": ("data.search", {"description": "Search all loaded records by text.", "inputSchema": _schema(
        {"language": _LANG, "text": {"type": "string"}, "filters": {"type": "object"}, "source_types": _TYPES, "page": _PAGE},
        ("language",))}),
    "dd1.data.list": ("data.list", {"description": "List records of one view scope, e.g. hero_list.", "inputSchema": _schema(
        {"scope": {"type": "string"}, "language": _LANG, "text": {"type": "string"}, "filters": {"type": "object"},
         "sort": {"type": "array", "items": {"type": "string"}}, "source_types": _TYPES, "page": _PAGE}, ("scope", "language"))}),
    "dd1.data.get": ("data.get", {"description": "Parsed detail of one record (no raw file contents).", "inputSchema": _schema(
        {"record_ref": _REF, "index_revision": _REV, "source_types": _TYPES}, ("record_ref",))}),
    "dd1.hero.get": ("hero.get", _hero("Hero class detail: stats, skills, localized text.")),
    "dd1.hero.build": ("hero.build", _hero("Computed hero build values; unverified numbers are flagged.")),
    "dd1.hero.codex": ("hero.codex", _hero("Hero codex/lore entries.")),
    "dd1.hero.skins": ("hero.skins", {"description": "Skins available for a hero class (metadata only, no images).",
                                      "inputSchema": _schema({"record_ref": _REF, "index_revision": _REV, "source_types": _TYPES},
                                                             ("record_ref", "index_revision"))}),
    "dd1.catalog.list": ("catalog.list", {"description": "List one codex category: trinket, monster, dungeon, building, quirk, curio or disease.",
                                          "inputSchema": _schema({"category": {"enum": ["trinket", "monster", "dungeon", "building", "quirk", "curio", "disease"]},
                                                                  "language": _LANG, "text": {"type": "string"}, "source_types": _TYPES, "page": _PAGE},
                                                                 ("category", "language"))}),
    "dd1.catalog.get": ("catalog.get", {"description": "Detail of one codex record (sections, original vs mod comparison). Pass a catalog.list item's ref as record_ref.",
                                        "inputSchema": _schema({"record_ref": _REF, "index_revision": _REV, "language": _LANG,
                                                                "source_types": _TYPES}, ("record_ref", "language"))}),
    "dd1.translation.table": ("translation.table", {"description": "Localization keys paired by file with translation status (missing, same as source, placeholder mismatch...).",
                                                    "inputSchema": _schema({"language": _LANG, "source_language": _LANG, "status": {"type": "string"},
                                                                            "text": {"type": "string"}, "offset": {"type": "integer", "minimum": 0},
                                                                            "limit": {"type": "integer", "minimum": 1, "maximum": 200},
                                                                            "source_ids": {"type": "array", "items": {"type": "string"}},
                                                                            "source_types": _TYPES}, ("language",))}),
    "dd1.hero_template.catalog": ("mod.hero_template.catalog", {"description": "Hero mod template: components, required files and rules for making a new hero.",
                                                                "inputSchema": _schema({})}),
    "dd1.hero_template.check_id": ("mod.hero_template.check_id", {"description": "Check whether a new hero id is valid and unused.",
                                                                  "inputSchema": _schema({"hero_id": {"type": "string"}}, ("hero_id",))}),
    # Tier 2: listed only while the user allows extended access in the app settings.
    "dd1.ui.open": ("ui.open", {"description": "Show a screen in the user's app, e.g. dd1://hero.list.",
                                "inputSchema": _schema({"address": {"type": "string", "pattern": "^dd1://"}}, ("address",))}),
    "dd1.file.read": ("file.read", {"description": "Committed text preview (max 128 KB) of a file related to a hero record.",
                                    "inputSchema": _schema({"record_ref": _REF, "file_ref": {"type": "object"}, "index_revision": _REV},
                                                           ("record_ref", "file_ref", "index_revision"))}),
    "dd1.loc.files": ("loc.files", {"description": "Localization files of one source for translation checks.",
                                    "inputSchema": _schema({"source_id": {"type": "string"}, "source_type": {"type": "string"}},
                                                           ("source_id", "source_type"))}),
    "dd1.loc.diagnose": ("loc.diagnose", {"description": "Missing or mismatched translations in one localization file.",
                                          "inputSchema": _schema({"source_id": {"type": "string"}, "source_type": {"type": "string"},
                                                                  "file_ref": {"type": "object"}, "index_revision": _REV,
                                                                  "source_language": _LANG, "target_language": _LANG},
                                                                 ("source_id", "source_type", "file_ref", "index_revision",
                                                                  "source_language", "target_language"))}),
    "dd1.hero_template.plan": ("mod.hero_template.plan", {"description": "Plan (not write) the files of a new hero mod; optional game folder and base hero to copy texts from.",
                                                          "inputSchema": _schema({"hero_id": {"type": "string"}, "game": {"type": "string"}, "base": {"type": "string"},
                                                                                  "components": {"type": "array", "items": {"type": "string"}},
                                                                                  "mod_title": {"type": "string"}, "display_name": {"type": "string"}}, ("hero_id",))}),
    "dd1.hero_template.check": ("mod.hero_template.check", {"description": "Check an existing hero mod folder for missing or broken files (read-only).",
                                                            "inputSchema": _schema({"hero_id": {"type": "string"}, "folder": {"type": "string"}, "game": {"type": "string"}},
                                                                                   ("hero_id", "folder"))}),
}
_MODULE_SCHEMA = _schema({"language": _LANG, "text": {"type": "string"},
                          "filters": {"type": "object", "description": "Screen filters, e.g. {\"id\": \"<data id>\"} for one record."},
                          "sort": {"type": "array", "items": {"type": "string"}}, "source_types": _TYPES, "page": _PAGE,
                          "source_ids": {"type": "array", "items": {"type": "string"}, "description": "Ordered source ids (e.g. mod order for mods.check)."}})
for _name, _method in METHODS.items():
    if _method.summary is not None and "dd1." + _name not in TOOLS:
        TOOLS["dd1." + _name] = (_name, {"description": _method.summary + " (read-only)", "inputSchema": _MODULE_SCHEMA})

# Tools always listed; the rest appear only while the app allows them (extended access).
TIER1 = tuple(n for n, (api, _) in TOOLS.items() if METHODS[api].tier == 1)


class ApiUnavailable(RuntimeError):
    pass


class ApiClient:
    """Blocking local API client (one request at a time)."""

    def __init__(self, server_name: str | None = None, timeout_ms: int = 30000):
        from PySide6.QtCore import QCoreApplication
        from dd_viewer.api.server import default_server_name
        self.app = QCoreApplication.instance() or QCoreApplication([])
        self.name = server_name or default_server_name()
        self.timeout = timeout_ms
        self.sock = None
        self.buf = bytearray()
        self.next_id = 0

    def _connect(self) -> None:
        from PySide6.QtNetwork import QLocalSocket
        sock = QLocalSocket()
        sock.connectToServer(self.name)
        if not sock.waitForConnected(2000):
            raise ApiUnavailable("DD Viewer is not running with the local API enabled (start it with --api).")
        self.sock, self.buf = sock, bytearray()
        hello = self._send("session.hello", {"client": "dd1-mcp", "api_version": API_VERSION})
        if hello.get("result", {}).get("status") != "OK":
            self.close()
            raise ApiUnavailable("The app refused the MCP adapter session.")

    def call(self, method: str, params: Mapping[str, Any]) -> dict:
        from PySide6.QtNetwork import QLocalSocket
        if self.sock is None or self.sock.state() != QLocalSocket.LocalSocketState.ConnectedState:
            self._connect()
        return self._send(method, params)

    def _send(self, method: str, params: Mapping[str, Any]) -> dict:
        self.next_id += 1
        rid = self.next_id
        self.sock.write(json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}).encode() + b"\n")
        self.sock.flush()
        while True:
            end = self.buf.find(b"\n")
            while end >= 0:
                line = bytes(self.buf[:end])
                del self.buf[:end + 1]
                if line.strip():
                    message = json.loads(line)
                    if message.get("id") == rid:
                        return message
                end = self.buf.find(b"\n")
            if not self.sock.waitForReadyRead(self.timeout):
                self.close()
                raise ApiUnavailable("No answer from DD Viewer (closed or timed out).")
            self.buf.extend(bytes(self.sock.readAll()))

    def close(self) -> None:
        if self.sock is not None:
            self.sock.abort()
        self.sock = None


class McpServer:
    def __init__(self, call: Callable[[str, Mapping[str, Any]], dict]):
        self.call = call

    def handle(self, message: Any) -> dict | None:
        if not isinstance(message, Mapping) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
            return _error(message.get("id") if isinstance(message, Mapping) else None, -32600, "Invalid Request")
        if "id" not in message:
            return None  # notifications/initialized, cancellations: nothing to answer
        rid, method, params = message["id"], message["method"], message.get("params") or {}
        if method == "initialize":
            requested = params.get("protocolVersion") if isinstance(params, Mapping) else None
            return _ok(rid, {"protocolVersion": requested if requested in SUPPORTED else LATEST,
                             "capabilities": {"tools": {"listChanged": False}},
                             "serverInfo": SERVER_INFO, "instructions": INSTRUCTIONS})
        if method == "ping":
            return _ok(rid, {})
        if method == "tools/list":
            allowed = self._allowed()
            return _ok(rid, {"tools": [{"name": n, "title": n, **d, "annotations": _RO}
                                       for n, (api, d) in TOOLS.items() if n in TIER1 or api in allowed]})
        if method == "tools/call":
            return self._tool(rid, params)
        return _error(rid, -32601, "Method not found")

    def _allowed(self) -> set[str]:
        """Methods the app currently allows; tier-1 tools are listed even while the app is closed."""
        try:
            reply = self.call("system.capabilities", {})
            return set(reply.get("result", {}).get("data", {}).get("methods", ()))
        except ApiUnavailable:
            return set()

    def _tool(self, rid: Any, params: Any) -> dict:
        if not isinstance(params, Mapping) or params.get("name") not in TOOLS:
            return _error(rid, -32602, "Unknown tool")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, Mapping):
            return _error(rid, -32602, "arguments must be an object")
        method = TOOLS[params["name"]][0]
        try:
            reply = self.call(method, arguments)
        except ApiUnavailable as exc:
            return _ok(rid, {"content": [{"type": "text", "text": str(exc)}], "isError": True})
        if "error" in reply:
            return _ok(rid, {"content": [{"type": "text", "text": reply["error"].get("message", "error")}], "isError": True})
        result = reply.get("result", {})
        return _ok(rid, {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
                         "structuredContent": result, "isError": result.get("status") == "ERROR"})


def _ok(rid: Any, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _error(rid: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def serve(stdin: TextIO, stdout: TextIO, call: Callable[[str, Mapping[str, Any]], dict]) -> None:
    server = McpServer(call)
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except ValueError:
            reply = _error(None, -32700, "Parse error")
        else:
            reply = server.handle(message)
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dd1-mcp", description=__doc__.splitlines()[0])
    parser.add_argument("--server-name", help="local API server name (default: per-user name used by the app)")
    args = parser.parse_args(argv)
    client = ApiClient(args.server_name)
    stdin = open(sys.stdin.fileno(), encoding="utf-8", closefd=False)
    stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)
    try:
        serve(stdin, stdout, client.call)
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
