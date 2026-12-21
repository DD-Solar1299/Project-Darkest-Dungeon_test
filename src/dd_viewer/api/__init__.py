"""Local API (SDD-API-001): JSON-RPC 2.0 over Qt local IPC.

Off by default. ``dispatcher``, ``codec`` and ``methods`` are Qt-free so the
same contract can be reused by the separate MCP adapter; ``server`` and
``bridge`` attach it to the running desktop app.
"""
API_VERSION = "1.0"
