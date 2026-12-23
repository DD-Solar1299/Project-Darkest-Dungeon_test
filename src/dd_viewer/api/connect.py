"""What a person needs to connect an AI program: the MCP settings text and a Claude Desktop bundle.

Both only name the ``dd1-mcp`` program of this installation; they hold no game data or passwords.
"""
from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

SERVER = "dd1-viewer"
_NOTE = "This bundle starts the dd1-mcp program that is installed with DD Viewer. Make a new one after moving DD Viewer.\n"


def command(basic: bool = False) -> dict:
    """{"command", "args"} that start the MCP program of this installation."""
    here = Path(sys.executable)
    if getattr(sys, "frozen", False):
        found, args = here.with_name("dd1-mcp" + here.suffix), []
    else:
        # The windowed Python has no input and output streams, which MCP needs.
        found, args = here.with_name(here.name.replace("pythonw", "python")), ["-m", "dd_viewer.api.mcp_adapter"]
    return {"command": str(found), "args": args + (["--basic"] if basic else [])}


def settings_text(basic: bool = False) -> str:
    """The ``mcpServers`` text that Claude Desktop, LM Studio and similar programs read."""
    return json.dumps({"mcpServers": {SERVER: command(basic)}}, ensure_ascii=False, indent=2)


def bundle(version: str) -> bytes:
    """A Claude Desktop extension (.mcpb) for this PC: it points at the installed program, nothing is copied."""
    numbers = (version.split("+")[0].split(".") + ["0", "0"])[:3]
    manifest = {
        "manifest_version": "0.3", "name": SERVER, "display_name": "DD Viewer (Darkest Dungeon 1)",
        "version": ".".join(n if n.isdigit() else "0" for n in numbers),
        "description": "Read game and mod data and preview mods through the DD Viewer app that is open on this PC. Read-only.",
        "author": {"name": "DD Viewer"},
        "server": {"type": "binary", "entry_point": "server/README.txt", "mcp_config": command()},
        "compatibility": {"platforms": [sys.platform if sys.platform in ("win32", "darwin") else "linux"]},
    }
    raw = BytesIO()
    with ZipFile(raw, "w", ZIP_DEFLATED) as out:
        out.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        out.writestr("server/README.txt", _NOTE)
    return raw.getvalue()
