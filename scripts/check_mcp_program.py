"""Start a built dd1-mcp the way an AI program does and check its answers over the running app.

    python scripts/check_mcp_program.py "<folder>/dd1-mcp.exe"      (DD Viewer must be running with --api)
"""
import json
import re
import subprocess
import sys


def main(program):
    asks = [("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "check", "version": "1"}}),
            ("tools/list", {}), ("tools/call", {"name": "dd1_system_status", "arguments": {}}),
            ("tools/call", {"name": "dd1_source_list", "arguments": {}})]
    lines = "".join(json.dumps({"jsonrpc": "2.0", "id": i, "method": m, "params": p}) + "\n" for i, (m, p) in enumerate(asks))
    done = subprocess.run([program], input=lines, capture_output=True, text=True, encoding="utf-8", timeout=120)
    print(done.stderr, file=sys.stderr)
    hello, tools, status, sources = (json.loads(line)["result"] for line in done.stdout.splitlines())
    names = [tool["name"] for tool in tools["tools"]]
    print(hello["serverInfo"], len(names), "tools", status["content"][0]["text"], sep="\n")
    assert done.returncode == 0 and len(names) > 40 and all(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", n) for n in names)
    assert not status["isError"] and not sources["isError"]


if __name__ == "__main__":
    main(sys.argv[1])
