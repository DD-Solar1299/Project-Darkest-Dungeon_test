"""Example of an outside program that reads DD Viewer over its local API. Python only, nothing to install.

    python read_api.py crusader

DD Viewer must be running with the local API on (Settings > CFG-09). See docs/api/EXTERNAL-PROGRAMS.md.
"""
import getpass
import hashlib
import json
from pathlib import Path
import socket
import sys
import tempfile


class DDViewer:
    """One connection: a JSON-RPC 2.0 message per line, answered in order."""

    def __init__(self, name=None):
        name = name or "dd1-api-" + hashlib.sha256(getpass.getuser().encode("utf-8")).hexdigest()[:12]
        if sys.platform == "win32":
            self.stream = open("\\\\.\\pipe\\" + name, "r+b", buffering=0)
        else:
            connection = socket.socket(socket.AF_UNIX)
            connection.connect(str(Path(tempfile.gettempdir()) / name))
            self.stream = connection.makefile("rwb", buffering=0)
            connection.close()          # the stream keeps the connection open
        self.number, self.rest = 0, b""
        self.call("session.hello", client="example", api_version="1.0")

    def call(self, method, **params):
        """The ``data`` of the answer. Raises RuntimeError with the reason when the app refuses."""
        self.number += 1
        message = {"jsonrpc": "2.0", "id": self.number, "method": method, "params": params}
        self.stream.write(json.dumps(message).encode("utf-8") + b"\n")
        while b"\n" not in self.rest:
            piece = self.stream.read(65536)
            if not piece:
                raise RuntimeError("DD Viewer closed the connection")
            self.rest += piece
        line, self.rest = self.rest.split(b"\n", 1)
        answer = json.loads(line)
        if "error" in answer:
            raise RuntimeError(answer["error"]["message"])
        if answer["result"]["status"] == "ERROR":
            raise RuntimeError(answer["result"]["errors"][0]["code"])
        return answer["result"]["data"]

    def close(self):
        self.stream.close()


def main(words, name=None):
    try:
        app = DDViewer(name)
    except OSError:
        print("DD Viewer is not running with the local API on (Settings > CFG-09).")
        return 1
    print("DD Viewer", app.call("system.status")["app_version"])
    found = app.call("data.search", language="koreana", text=words)
    print(found["total"], "found")
    for item in found["items"][:10]:
        ref = item["record_ref"]
        print("-", ref["entity_type"], ref["data_id"])
    app.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(" ".join(sys.argv[1:]) or "crusader"))
