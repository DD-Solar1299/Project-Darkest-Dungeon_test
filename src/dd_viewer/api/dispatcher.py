"""Transport-independent JSON-RPC 2.0 dispatcher for the local API.

Authority comes only from the connection state the app creates; nothing a
caller sends can raise its tier. Business outcomes, including failures, are
returned as a ``Result`` inside JSON-RPC ``result``; JSON-RPC ``error`` is only
used for malformed requests.
"""
from __future__ import annotations

import json
from collections import OrderedDict
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol
from uuid import uuid4

from dd_viewer.api import API_VERSION
from dd_viewer.api.codec import to_json
from dd_viewer.api.methods import METHODS, InvalidParams
from dd_viewer.shared.contracts.query import PageCursor
from dd_viewer.shared.contracts.read_session import ReadCommand
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity

PARSE_ERROR, INVALID_REQUEST, METHOD_NOT_FOUND, INVALID_PARAMS, INTERNAL = -32700, -32600, -32601, -32602, -32603
MAX_CURSORS = 256

Reply = Callable[[dict], None]


class Executor(Protocol):
    busy: bool

    def submit(self, command: ReadCommand, done: Callable[[Result], None]) -> None: ...


@dataclass
class Connection:
    """Per-connection authority, created by the trusted server only."""
    tiers: frozenset[int] = frozenset({1})
    client: str | None = None
    hello: bool = False
    cursors: OrderedDict[str, PageCursor] = field(default_factory=OrderedDict)


def problem(code: ErrorCode, category: ErrorCategory, key: str, *, retryable: bool = False) -> Result:
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, category, Severity.ERROR, key, retryable=retryable),))


class ApiDispatcher:
    def __init__(self, executor: Executor, *, app_version: str = "unknown",
                 ui_open: Callable[[str], Any] | None = None,
                 background: Callable[[Callable[[], Any], Callable[[Any], None]], bool] | None = None):
        """``background(work, done)`` runs ``work`` off the UI thread and later calls ``done`` with its
        value on the UI thread; False = too many waiting. Without it slow calls run in place."""
        self.executor = executor
        self.app_version = app_version
        self.ui_open = ui_open
        self.background = background

    def methods(self, conn: Connection) -> list[str]:
        return sorted(name for name, m in METHODS.items() if m.tier in conn.tiers)

    def handle_line(self, line: bytes, conn: Connection, reply: Reply) -> None:
        try:
            request = json.loads(line)
        except (ValueError, UnicodeDecodeError):
            reply(self._error(None, PARSE_ERROR, "Parse error"))
            return
        self.handle(request, conn, reply)

    def handle(self, request: Any, conn: Connection, reply: Reply) -> None:
        if not isinstance(request, Mapping) or request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
            reply(self._error(request.get("id") if isinstance(request, Mapping) else None, INVALID_REQUEST, "Invalid Request"))
            return
        if "id" not in request:
            return  # notifications are not used by this API
        rid = request["id"]
        if not (rid is None or isinstance(rid, (str, int))) or isinstance(rid, bool):
            reply(self._error(None, INVALID_REQUEST, "Invalid Request"))
            return
        params = request.get("params", {})
        if not isinstance(params, Mapping):
            reply(self._error(rid, INVALID_PARAMS, "params must be an object"))
            return
        method = METHODS.get(request["method"])
        if method is None:
            reply(self._error(rid, METHOD_NOT_FOUND, "Method not found"))
            return
        if method.name != "session.hello" and not conn.hello:
            reply(self._result(rid, problem(ErrorCode.ACCESS_DENIED, ErrorCategory.AUTH, "api.hello_required"), conn))
            return
        if method.tier not in conn.tiers:
            reply(self._result(rid, problem(ErrorCode.ACCESS_DENIED, ErrorCategory.AUTH, "api.tier_denied"), conn))
            return
        if method.local is not None:
            if not method.slow or self.background is None:
                reply(self._service(rid, method.local, params, conn))
            elif not self.background(lambda: self._service(rid, method.local, params, conn), reply):
                reply(self._result(rid, problem(ErrorCode.CONFLICT, ErrorCategory.TASK, "api.app_busy", retryable=True), conn))
            return
        if method.build is None:
            reply(self._result(rid, self._local(method.name, params, conn), conn))
            return
        try:
            command = method.build(params, lambda token: self._cursor(token, conn))
        except (InvalidParams, ValueError, TypeError, KeyError) as exc:
            reply(self._error(rid, INVALID_PARAMS, f"Invalid params: {exc}"))
            return
        try:
            self.executor.submit(command, lambda result: reply(self._result(rid, result, conn)))
        except Exception:
            reply(self._result(rid, problem(ErrorCode.INTERNAL_ERROR, ErrorCategory.INTERNAL, "api.submit_failed"), conn))

    def _local(self, name: str, params: Mapping[str, Any], conn: Connection) -> Result:
        if name == "session.hello":
            client = params.get("client")
            if not isinstance(client, str) or not client.strip() or len(client) > 64:
                return problem(ErrorCode.INVALID_INPUT, ErrorCategory.VALIDATION, "api.client_required")
            requested = params.get("api_version", API_VERSION)
            if not isinstance(requested, str) or requested.split(".")[0] != API_VERSION.split(".")[0]:
                return problem(ErrorCode.UNSUPPORTED, ErrorCategory.VALIDATION, "api.version_unsupported")
            conn.client, conn.hello = client, True
        if name == "ui.open":
            return self._open(params)
        data = {"api_version": API_VERSION, "app_version": self.app_version}
        if name in ("session.hello", "system.capabilities"):
            data["methods"] = self.methods(conn)
            data["tiers"] = sorted(conn.tiers)
        if name == "system.status":
            data["busy"] = bool(self.executor.busy)
        return Result(ResultStatus.OK, data)

    def _service(self, rid: Any, call: Callable[[Mapping[str, Any]], Any], params: Mapping[str, Any], conn: Connection) -> dict:
        try:
            data = call(params)
        except (InvalidParams, TypeError, KeyError, AttributeError) as exc:
            return self._error(rid, INVALID_PARAMS, f"Invalid params: {exc}")
        except ValueError:
            return self._result(rid, problem(ErrorCode.INVALID_INPUT, ErrorCategory.VALIDATION, "api.invalid_input"), conn)
        except OSError:
            return self._result(rid, problem(ErrorCode.IO_ERROR, ErrorCategory.IO, "api.io_error"), conn)
        except Exception:
            return self._result(rid, problem(ErrorCode.INTERNAL_ERROR, ErrorCategory.INTERNAL, "api.call_failed"), conn)
        return self._result(rid, Result(ResultStatus.OK, data), conn)

    def _open(self, params: Mapping[str, Any]) -> Result:
        address = params.get("address")
        if not isinstance(address, str) or not address.startswith("dd1://") or len(address) > 2048:
            return problem(ErrorCode.INVALID_INPUT, ErrorCategory.VALIDATION, "api.address_required")
        if self.ui_open is None:
            return problem(ErrorCode.UNSUPPORTED, ErrorCategory.VALIDATION, "api.ui_unavailable")
        resolution = self.ui_open(address)
        if not getattr(resolution, "supported", False):
            return problem(ErrorCode.UNSUPPORTED, ErrorCategory.VALIDATION, getattr(resolution, "reason", None) or "api.address_unsupported")
        return Result(ResultStatus.OK, {"route_id": resolution.route_id})

    def _cursor(self, token: Any, conn: Connection) -> PageCursor | None:
        if token is None:
            return None
        if not isinstance(token, str) or token not in conn.cursors:
            raise InvalidParams("unknown or expired cursor")
        return conn.cursors[token]

    def _remember(self, cursor: PageCursor, conn: Connection) -> str:
        token = uuid4().hex
        conn.cursors[token] = cursor
        while len(conn.cursors) > MAX_CURSORS:
            conn.cursors.popitem(last=False)
        return token

    def _result(self, rid: Any, result: Result, conn: Connection) -> dict:
        body = to_json(result, lambda c: self._remember(c, conn))
        body["api_version"] = API_VERSION
        return {"jsonrpc": "2.0", "id": rid, "result": body}

    @staticmethod
    def _error(rid: Any, code: int, message: str) -> dict:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


class SessionExecutor:
    """Runs commands synchronously on a ReadSession (tests and headless use)."""
    busy = False

    def __init__(self, session):
        self.session = session

    def submit(self, command: ReadCommand, done: Callable[[Result], None]) -> None:
        done(self.session.execute(command, lambda: False))
