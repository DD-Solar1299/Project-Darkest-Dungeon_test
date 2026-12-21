"""API stage 2 probe: Qt local IPC (QLocalServer/QLocalSocket) with JSON-RPC 2.0.

Throwaway technical check for SDD-API-001, not product code. It verifies on the
current OS that a per-user local server can be created, that newline-delimited
JSON-RPC requests round-trip, that errors and large responses work, and that two
clients can talk to one server at the same time. Exit code 0 means PASS.
"""
from __future__ import annotations

import json
import os
import platform
import sys
import time

from PySide6.QtCore import QCoreApplication, QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket

NAME = f"dd1-ipc-probe-{os.getpid()}"
BIG = 2_000_000


def handle(req: dict) -> dict:
    method = req.get("method")
    if method == "system.capabilities":
        result = {"methods": ["system.capabilities", "data.big"], "protocol": "jsonrpc-2.0"}
        return {"jsonrpc": "2.0", "id": req["id"], "result": result}
    if method == "data.big":
        return {"jsonrpc": "2.0", "id": req["id"], "result": "x" * BIG}
    return {"jsonrpc": "2.0", "id": req["id"], "error": {"code": -32601, "message": "Method not found"}}


def lines(buffer: bytearray, chunk: bytes):
    buffer.extend(chunk)
    while b"\n" in buffer:
        line, _, rest = bytes(buffer).partition(b"\n")
        buffer[:] = rest
        yield json.loads(line)


def main() -> int:
    app = QCoreApplication(sys.argv)
    QLocalServer.removeServer(NAME)
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if not server.listen(NAME):
        print("FAIL listen:", server.errorString())
        return 1
    print("server:", server.fullServerName())

    sockets = []

    def on_connection() -> None:
        while server.hasPendingConnections():
            sock = server.nextPendingConnection()
            buf = bytearray()
            sockets.append(sock)

            def ready(sock=sock, buf=buf) -> None:
                for req in lines(buf, bytes(sock.readAll())):
                    sock.write(json.dumps(handle(req)).encode() + b"\n")

            sock.readyRead.connect(ready)

    server.newConnection.connect(on_connection)

    expected = {1: "caps", 2: "error", 3: "big"}
    done: dict[str, dict] = {}
    start = time.perf_counter()
    clients = []

    def finish_if_done() -> None:
        if len(done) == 2:
            elapsed = (time.perf_counter() - start) * 1000
            ok = True
            for label, results in done.items():
                ok &= results[1]["result"]["protocol"] == "jsonrpc-2.0"
                ok &= results[2]["error"]["code"] == -32601
                ok &= len(results[3]["result"]) == BIG
                print(f"{label}: caps/error/big OK")
            print(f"elapsed_ms={elapsed:.1f}")
            print("PASS" if ok else "FAIL")
            app.exit(0 if ok else 1)

    for label in ("client-a", "client-b"):
        sock = QLocalSocket()
        buf = bytearray()
        results: dict[int, dict] = {}

        def ready(sock=sock, buf=buf, results=results, label=label) -> None:
            for res in lines(buf, bytes(sock.readAll())):
                results[res["id"]] = res
            if len(results) == len(expected) and label not in done:
                done[label] = results
                finish_if_done()

        def connected(sock=sock) -> None:
            for i, method in [(1, "system.capabilities"), (2, "nope"), (3, "data.big")]:
                sock.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": method}).encode() + b"\n")

        sock.readyRead.connect(ready)
        sock.connected.connect(connected)
        sock.connectToServer(NAME)
        clients.append(sock)

    QTimer.singleShot(15000, lambda: (print("FAIL timeout"), app.exit(1)))
    print(platform.platform(), platform.machine(), sys.version.split()[0])
    code = app.exec()
    server.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
