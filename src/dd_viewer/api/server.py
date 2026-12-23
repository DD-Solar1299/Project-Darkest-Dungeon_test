"""QLocalServer transport: one UTF-8 JSON-RPC message per line, same user only."""
from __future__ import annotations

import getpass
import hashlib
import json
import logging

from PySide6.QtCore import QObject
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from dd_viewer.api.dispatcher import INVALID_REQUEST, ApiDispatcher, Connection

MAX_MESSAGE = 16 * 1024 * 1024
log = logging.getLogger("dd_viewer")


def default_server_name() -> str:
    try:
        user = getpass.getuser()
    except Exception:
        user = "user"
    return "dd1-api-" + hashlib.sha256(user.encode("utf-8")).hexdigest()[:12]


class ApiServer(QObject):
    def __init__(self, dispatcher: ApiDispatcher, name: str | None = None, parent=None,
                 tiers: frozenset[int] = frozenset({1})):
        super().__init__(parent)
        self.tiers = frozenset(tiers)
        self.dispatcher = dispatcher
        self.name = name or default_server_name()
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._accept)
        self.sockets: set[QLocalSocket] = set()

    def start(self) -> bool:
        if self.server.listen(self.name):
            log.info("Local API listening")
            return True
        # A stale socket file from a crashed run blocks listen on Unix; never steal a live server.
        probe = QLocalSocket()
        probe.connectToServer(self.name)
        alive = probe.waitForConnected(200)
        probe.abort()
        if not alive and QLocalServer.removeServer(self.name) and self.server.listen(self.name):
            log.info("Local API listening after stale socket cleanup")
            return True
        log.warning("Local API unavailable: %s", self.server.errorString())
        return False

    def close(self) -> None:
        self.server.close()
        for sock in tuple(self.sockets):
            sock.readyRead.disconnect()
            sock.abort()
        self.sockets.clear()

    @property
    def listening(self) -> bool:
        return self.server.isListening()

    def full_name(self) -> str:
        return self.server.fullServerName()

    def _accept(self) -> None:
        while self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            conn = Connection(tiers=self.tiers)
            buf = bytearray()

            def reply(message: dict, sock=sock) -> None:
                # A slow answer may arrive after the client left and Qt deleted the socket.
                if sock in self.sockets and sock.state() == QLocalSocket.LocalSocketState.ConnectedState:
                    sock.write(json.dumps(message, ensure_ascii=False).encode("utf-8") + b"\n")

            def ready(sock=sock, conn=conn, buf=buf, reply=reply) -> None:
                buf.extend(bytes(sock.readAll()))
                while True:
                    end = buf.find(b"\n")
                    if end < 0:
                        break
                    line = bytes(buf[:end])
                    del buf[:end + 1]
                    if line.strip():
                        self.dispatcher.handle_line(line, conn, reply)
                if len(buf) > MAX_MESSAGE:
                    reply({"jsonrpc": "2.0", "id": None, "error": {"code": INVALID_REQUEST, "message": "Message too large"}})
                    sock.disconnectFromServer()

            self.sockets.add(sock)
            sock.readyRead.connect(ready)
            sock.disconnected.connect(lambda sock=sock: self._drop(sock))

    def _drop(self, sock: QLocalSocket) -> None:
        if sock in self.sockets:
            self.sockets.discard(sock)
            sock.deleteLater()
