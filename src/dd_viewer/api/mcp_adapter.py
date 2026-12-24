"""MCP stdio adapter: a separate small program that forwards MCP tool calls to the
running DD1 app over the local API (Qt IPC). It holds no game data and no authority
of its own; the app decides what each call may do.

Run: ``dd1-mcp`` or ``python -m dd_viewer.api.mcp_adapter [--server-name NAME]``.
Serves both MCP eras on the same stdio stream (newline-delimited JSON):
- 2026-07-28: no handshake, every request names its version in ``_meta``; ``server/discover``.
- 2025-11-25 and older (2025-06-18, 2025-03-26, 2024-11-05): ``initialize`` handshake.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Mapping
from typing import Any, TextIO

from dd_viewer.api import API_VERSION
from dd_viewer.api.brief import brief
from dd_viewer.api.methods import METHODS
from dd_viewer.shared.models.catalog import CATEGORY_BY_ID
from dd_viewer.shared.models.creation import RECIPES
from dd_viewer.shared.models.mod_builder import MODES, NUMERIC
from dd_viewer.shared.models.dll_edit import EDIT_KINDS, SEARCHABLE
from dd_viewer.shared.models.overwrite_package import KINDS

LATEST = "2025-11-25"
SUPPORTED = (LATEST, "2025-06-18", "2025-03-26", "2024-11-05")
MODERN = ("2026-07-28",)
META = "io.modelcontextprotocol/"
UNSUPPORTED_VERSION = -32022
SLOW_TIMEOUT_MS = 600_000  # folder plans and performance runs
SERVER_INFO = {"name": "dd1-viewer", "title": "Darkest Dungeon 1 Viewer (read-only)", "version": API_VERSION}
INSTRUCTIONS = ("Read-only access to the Darkest Dungeon 1 data loaded in the user's running DD Viewer app. "
                "Start with dd1_data_search, then pass an item's record_ref and the page's index_revision to "
                "dd1_data_get or the dd1_hero_ tools. The local API must be on in the app (Settings > CFG-09, or --api).")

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


_FULL = {"type": "boolean", "description": "Everything, with file references and evidence. Very long (hundreds of thousands of characters)."}


def _hero(desc: str, **more: dict) -> dict:
    return {"description": desc, "inputSchema": _schema({"record_ref": _REF, "index_revision": _REV, "language": _LANG,
            "reference_language": _LANG, "source_types": _TYPES, **more}, ("record_ref", "index_revision", "language"))}


_CATEGORIES = [c.category_id for c in CATEGORY_BY_ID.values()]
_FOLDER = {"type": "string", "description": "Folder path on this computer."}
_GAME = {"type": "string", "description": "Original game folder (read only)."}
_SOURCE = {"type": "object", "description": "A mod folder {\"kind\": \"folder\", \"path\": ...} or a saved Workspace copy "
           "{\"kind\": \"saved\", \"id\": ...} from dd1_mod_builder_saved_copies.",
           "properties": {"kind": {"enum": ["folder", "saved"]}, "path": {"type": "string"}, "id": {"type": "string"},
                          "name": {"type": "string"}}, "required": ["kind"]}
_ROWS = {"type": "integer", "minimum": 1, "maximum": 5000,
         "description": "Longest list to return (default 200); \"cut\" gives the real length of shortened lists."}
_STR = {"type": "string"}
_PLAN = {"plan": {"type": "object", "description": "A whole creation plan, instead of plan_id."},
         "plan_id": {"type": "string", "description": "A saved plan's id from dd1_creation_plans."},
         "known": {"type": "object", "description": "{kind: [ids]} from dd1_creation_ids, to check references."}}


_DLL_FILE = {"type": "string", "description": "Full path of a DLL file on this PC."}
_DLL_CHANGE = {"type": "object", "description": "One replacement of the same length. Give value (new text or number) or new (bytes as hex).",
               "properties": {"at": {"type": ["string", "integer"], "description": "Position in the file, e.g. \"0x1a2b0\"."},
                              "kind": {"enum": list(EDIT_KINDS)}, "value": {"type": ["string", "number"]}, "new": {"type": "string"},
                              "old": {"type": "string", "description": "Expected bytes as hex; read from the DLL when left out."},
                              "note": {"type": "string"}}, "required": ["at", "kind"]}
_SAMPLES = {"type": "object", "description": "Records the combat and quests forms start from, as dd1_creation_samples returns them for filters {\"ids\": [...]}."}


def _form(fields) -> str:
    return ", ".join(f.key + (f" ({'|'.join(map(str, f.choices))})" if f.choices else f" ({f.kind})") for f in fields)


_RECIPE_FORMS = "; ".join(f"{r.recipe_id}: values {{{_form(r.fields)}}}, rows [{{{_form(r.columns)}}}]" for r in RECIPES)


def tool_name(name: str) -> str:
    """Claude Desktop refuses a whole server when a tool name has a dot, so names use underscores."""
    return "dd1_" + name.replace(".", "_")


# MCP tool name -> (API method, definition). Order is deterministic for client caching.
TOOLS: dict[str, tuple[str, dict]] = {
    "dd1_system_status": ("system.status", {"description": "App and API version and whether the app is busy.",
                                            "inputSchema": _schema({})}),
    "dd1_source_list": ("source.list", {"description": "Registered data sources (game, mods) and scan state. Paths are hidden.",
                                        "inputSchema": _schema({})}),
    "dd1_data_search": ("data.search", {"description": "Search all loaded records by id or by the name shown in the game, in the chosen language or English.",
                                        "inputSchema": _schema(
        {"language": _LANG, "text": {"type": "string"},
         "filters": {"type": "object", "description": "E.g. {\"entity_type\": \"hero_class\"}, {\"field\": \"data_id\"} for ids only."}, "source_types": _TYPES, "page": _PAGE},
        ("language",))}),
    "dd1_data_list": ("data.list", {"description": "List records of one view scope, e.g. hero_list.", "inputSchema": _schema(
        {"scope": {"type": "string"}, "language": _LANG, "text": {"type": "string"}, "filters": {"type": "object"},
         "sort": {"type": "array", "items": {"type": "string"}}, "source_types": _TYPES, "page": _PAGE}, ("scope", "language"))}),
    "dd1_data_get": ("data.get", {"description": "Parsed detail of one record (no raw file contents).", "inputSchema": _schema(
        {"record_ref": _REF, "index_revision": _REV, "source_types": _TYPES}, ("record_ref",))}),
    "dd1_hero_get": ("hero.get", _hero("Hero class detail: stats, skills, localized text.", full=_FULL)),
    "dd1_hero_build": ("hero.build", _hero("Computed hero build values; unverified numbers are flagged.", full=_FULL)),
    "dd1_hero_codex": ("hero.codex", _hero("Hero codex/lore entries.")),
    "dd1_hero_skins": ("hero.skins", {"description": "Skins available for a hero class (metadata only, no images).",
                                      "inputSchema": _schema({"record_ref": _REF, "index_revision": _REV, "source_types": _TYPES},
                                                             ("record_ref", "index_revision"))}),
    "dd1_catalog_list": ("catalog.list", {"description": "List one codex category: " + ", ".join(_CATEGORIES) + ".",
                                          "inputSchema": _schema({"category": {"enum": _CATEGORIES},
                                                                  "language": _LANG, "text": {"type": "string"}, "source_types": _TYPES, "page": _PAGE},
                                                                 ("category", "language"))}),
    "dd1_catalog_get": ("catalog.get", {"description": "Detail of one codex record (sections, original vs mod comparison). Pass a catalog.list item's ref as record_ref.",
                                        "inputSchema": _schema({"record_ref": _REF, "index_revision": _REV, "language": _LANG,
                                                                "source_types": _TYPES}, ("record_ref", "language"))}),
    "dd1_translation_table": ("translation.table", {"description": "Localization keys paired by file with translation status (missing, same as source, placeholder mismatch...).",
                                                    "inputSchema": _schema({"language": _LANG, "source_language": _LANG, "status": {"type": "string"},
                                                                            "text": {"type": "string"}, "offset": {"type": "integer", "minimum": 0},
                                                                            "limit": {"type": "integer", "minimum": 1, "maximum": 200},
                                                                            "source_ids": {"type": "array", "items": {"type": "string"}},
                                                                            "source_types": _TYPES}, ("language",))}),
    "dd1_loc_resolve": ("loc.resolve", {"description": "Texts of exact localization keys, per source. SEVERAL means different texts exist; which one the game shows is not decided.",
                                        "inputSchema": _schema({"keys": {"type": "array", "items": _STR, "minItems": 1, "maxItems": 200},
                                                                "language": _LANG, "fallback_language": _LANG,
                                                                "source_ids": {"type": "array", "items": _STR}, "source_types": _TYPES},
                                                               ("keys", "language"))}),
    "dd1_hero_template_catalog": ("mod.hero_template.catalog", {"description": "Hero mod template: components, required files and rules for making a new hero.",
                                                                "inputSchema": _schema({})}),
    "dd1_hero_template_check_id": ("mod.hero_template.check_id", {"description": "Check whether a new hero id is valid and unused.",
                                                                  "inputSchema": _schema({"hero_id": {"type": "string"}}, ("hero_id",))}),
    # Tier 2: listed only while the user allows extended access in the app settings.
    "dd1_ui_open": ("ui.open", {"description": "Show a screen in the user's app, e.g. dd1://hero.list.",
                                "inputSchema": _schema({"address": {"type": "string", "pattern": "^dd1://"}}, ("address",))}),
    "dd1_file_read": ("file.read", {"description": "Committed text preview (max 128 KB) of a file related to a hero record.",
                                    "inputSchema": _schema({"record_ref": _REF, "file_ref": {"type": "object"}, "index_revision": _REV},
                                                           ("record_ref", "file_ref", "index_revision"))}),
    "dd1_loc_files": ("loc.files", {"description": "Localization files of one source for translation checks.",
                                    "inputSchema": _schema({"source_id": {"type": "string"}, "source_type": {"type": "string"}},
                                                           ("source_id", "source_type"))}),
    "dd1_loc_diagnose": ("loc.diagnose", {"description": "Missing or mismatched translations in one localization file.",
                                          "inputSchema": _schema({"source_id": {"type": "string"}, "source_type": {"type": "string"},
                                                                  "file_ref": {"type": "object"}, "index_revision": _REV,
                                                                  "source_language": _LANG, "target_language": _LANG},
                                                                 ("source_id", "source_type", "file_ref", "index_revision",
                                                                  "source_language", "target_language"))}),
    "dd1_hero_template_plan": ("mod.hero_template.plan", {"description": "Plan (not write) the files of a new hero mod; optional game folder and base hero to copy texts from.",
                                                          "inputSchema": _schema({"hero_id": {"type": "string"}, "game": {"type": "string"}, "base": {"type": "string"},
                                                                                  "components": {"type": "array", "items": {"type": "string"}},
                                                                                  "mod_title": {"type": "string"}, "display_name": {"type": "string"}}, ("hero_id",))}),
    "dd1_hero_template_check": ("mod.hero_template.check", {"description": "Check an existing hero mod folder for missing or broken files (read-only).",
                                                            "inputSchema": _schema({"hero_id": {"type": "string"}, "folder": {"type": "string"}, "game": {"type": "string"}},
                                                                                   ("hero_id", "folder"))}),
    "dd1_mod_builder_saved_copies": ("mod.builder.saved_copies", {"description": "Saved Workspace copies in the app, usable as mod sources.",
                                                                  "inputSchema": _schema({"max_rows": _ROWS})}),
    "dd1_mod_builder_inspect_all": ("mod.builder.inspect_all", {"description": "Title, size and features of each given mod.",
                                                                "inputSchema": _schema({"sources": {"type": "array", "items": _SOURCE}, "max_rows": _ROWS}, ("sources",))}),
    "dd1_mod_builder_plan": ("mod.builder.plan", {"description": "Preview merging mods (highest priority first): files, conflicts, restored entries. Nothing is written; saving is done in the app.",
                                                  "inputSchema": _schema({"mods": {"type": "array", "items": _SOURCE, "minItems": 1}, "game": _GAME,
                                                                          "mode": {"enum": list(MODES), "description": "patch = only files that needed merging, whole = one complete mod."},
                                                                          "title": _STR, "keep_base": {"type": "boolean"}, "numeric": {"enum": list(NUMERIC)},
                                                                          "choices": {"type": "object", "description": "{conflict id: {\"mod\": name} or {\"value\": text}}"},
                                                                          "excluded": {"type": "object", "description": "{mod name: [feature keys]}"},
                                                                          "max_rows": _ROWS}, ("mods",))}),
    "dd1_mod_dlc_inspect": ("mod.dlc.inspect", {"description": "Title and suggested DLC folder name of one mod.",
                                                "inputSchema": _schema({"source": _SOURCE, "max_rows": _ROWS}, ("source",))}),
    "dd1_mod_dlc_plan": ("mod.dlc.plan", {"description": "Preview turning a mod into a DLC folder, with findings. Nothing is written.",
                                          "inputSchema": _schema({"source": {**_SOURCE, "type": ["object", "null"]},
                                                                  "features": {"type": "array", "items": {"type": "object"},
                                                                               "description": "Separately switchable parts: {\"source\", \"name\", \"title\", \"title_en\", \"details\", \"details_en\"}."},
                                                                  "name": _STR, "number": _STR, "title": _STR, "title_en": _STR, "details": _STR,
                                                                  "details_en": _STR, "game": _GAME, "max_rows": _ROWS}, ("source", "name"))}),
    "dd1_mod_overwrite_plan": ("mod.overwrite.plan", {"description": "Compare a pack that overwrites game files with the game: changed and new files, findings. Nothing is written.",
                                                      "inputSchema": _schema({"source": _SOURCE, "game": _GAME, "kind": {"enum": list(KINDS)}, "title": _STR,
                                                                              "mods": {"type": "array", "items": _FOLDER}, "max_rows": _ROWS}, ("source", "game"))}),
    "dd1_mod_overwrite_status": ("mod.overwrite.status", {"description": "Whether an earlier overwrite package is applied to the game folder now.",
                                                          "inputSchema": _schema({"folder": _FOLDER, "game": _GAME, "max_rows": _ROWS}, ("folder", "game"))}),
    "dd1_mod_br_plan": ("mod.br.plan", {"description": "Preview a copy of a Darkest Dungeon 1 mod for Black Reliquary: merged files, replaced or removed references, findings. Nothing is written; the copy is made in the app.",
                                        "inputSchema": _schema({"source": _FOLDER, "br": {**_FOLDER, "description": "Black Reliquary game folder."},
                                                                "dd1": {**_FOLDER, "description": "Darkest Dungeon 1 game folder; without it files both games share are left out."},
                                                                "title": _STR, "borrow_art": {"type": "boolean"},
                                                                "choices": {"type": "object", "description": "{\"<kind> <missing id>\": \"<Black Reliquary id>\" or \"\" to take it out}"},
                                                                "max_rows": _ROWS}, ("source", "br"))}),
    "dd1_mod_br_check": ("mod.br.check", {"description": "What a mod uses that Black Reliquary does not have, what to use instead, and which files would replace its own. Use while making a mod meant for both games.",
                                          "inputSchema": _schema({"content": {"type": "object", "description": "One of {\"folder\": mod folder}, {\"saved\": saved copy id}, {\"files\": {path in the mod: text}}."},
                                                                  "br": {**_FOLDER, "description": "Black Reliquary game folder."},
                                                                  "dd1": {**_FOLDER, "description": "Darkest Dungeon 1 game folder; without it effects, buffs and loot tables are not compared."},
                                                                  "max_rows": _ROWS}, ("content", "br"))}),
    "dd1_mod_br_missing": ("mod.br.missing", {"description": "Darkest Dungeon 1 monsters, curios, quirks, diseases and trinkets that Black Reliquary does not have.",
                                              "inputSchema": _schema({"br": _FOLDER, "dd1": _FOLDER, "max_rows": _ROWS}, ("br", "dd1"))}),
    "dd1_mod_br_supplement_plan": ("mod.br.supplement_plan", {"description": "EXPERIMENTAL, never confirmed in the game: preview a mod that adds missing Darkest Dungeon 1 entries to Black Reliquary with what they need. Nothing is written; it is made in the app.",
                                                              "inputSchema": _schema({"picks": {"type": "array", "items": _STR, "description": "\"<kind> <id>\" from dd1_mod_br_missing, e.g. \"quirk kleptomaniac\"."},
                                                                                      "br": _FOLDER, "dd1": _FOLDER, "test": {"type": "boolean", "description": "Also a second mod that calls the entries."},
                                                                                      "max_rows": _ROWS}, ("picks", "br", "dd1"))}),
    "dd1_mod_dll_find_dlls": ("mod.dll.find_dlls", {"description": "DLL mods in the given mod folders and next to the game program.",
                                                    "inputSchema": _schema({"folders": {"type": "array", "items": _FOLDER}, "game": _GAME, "max_rows": _ROWS})}),
    "dd1_mod_dll_inspect": ("mod.dll.inspect", {"description": "What a DLL mod is, the settings files it names and whether the game functions it needs exist in this game. Read as bytes, never run.",
                                                "inputSchema": _schema({"source": _DLL_FILE, "game": _GAME, "max_rows": _ROWS}, ("source",))}),
    "dd1_mod_dll_texts": ("mod.dll.texts", {"description": "Texts stored in a DLL with file position and room in bytes.",
                                            "inputSchema": _schema({"source": _DLL_FILE, "text": _STR, "sentences": {"type": "boolean", "description": "Only texts that read like sentences (default true)."},
                                                                    "max_rows": _ROWS}, ("source",))}),
    "dd1_mod_dll_find_value": ("mod.dll.find_value", {"description": "File positions in a DLL that hold a number.",
                                                      "inputSchema": _schema({"source": _DLL_FILE, "kind": {"enum": list(SEARCHABLE)}, "value": {"type": ["string", "number"]},
                                                                              "max_rows": _ROWS}, ("source", "kind", "value"))}),
    "dd1_mod_dll_edit": ("mod.dll.edit", {"description": "Check one change to a DLL and complete it with the old bytes. Nothing is written.",
                                          "inputSchema": _schema({"source": _DLL_FILE, "change": _DLL_CHANGE, "max_rows": _ROWS}, ("source", "change"))}),
    "dd1_mod_dll_compare": ("mod.dll.compare", {"description": "The changes between a DLL and a changed copy of it of the same size.",
                                                "inputSchema": _schema({"source": _DLL_FILE, "changed": _DLL_FILE, "max_rows": _ROWS}, ("source", "changed"))}),
    "dd1_mod_dll_read_list": ("mod.dll.read_list", {"description": "A saved list of DLL changes; with source, refused unless it was made for that exact DLL.",
                                                    "inputSchema": _schema({"path": {**_STR, "description": "Full path of a dll_edits.json."}, "source": _DLL_FILE, "max_rows": _ROWS}, ("path",))}),
    "dd1_mod_dll_plan": ("mod.dll.plan", {"description": "Check a set of DLL changes together, with the fit to this game before and after. Nothing is written; the changed copy is made in the app.",
                                          "inputSchema": _schema({"source": _DLL_FILE, "edits": {"type": "array", "items": _DLL_CHANGE}, "game": _GAME, "max_rows": _ROWS}, ("source", "edits"))}),
    "dd1_mod_creation_check": ("mod.creation.check", {"description": "Check a system/overhaul creation plan: missing pieces, broken links, lost outputs. Give plan_id or plan.",
                                                      "inputSchema": _schema({**_PLAN, "max_rows": _ROWS})}),
    "dd1_mod_creation_combine": ("mod.creation.combine", {"description": "Preview the one mod made from a creation plan's finished pieces. Nothing is written. Give plan_id or plan.",
                                                          "inputSchema": _schema({**_PLAN, "title": _STR, "game": _GAME, "max_rows": _ROWS})}),
    "dd1_mod_creation_build": ("mod.creation.build", {"description": "Preview the mod files of one connected system from a filled-in form. Nothing is written. Forms: " + _RECIPE_FORMS,
                                                      "inputSchema": _schema({"recipe": {"enum": [r.recipe_id for r in RECIPES]}, "mod_id": _STR, "title": _STR,
                                                                              "values": {"type": "object"}, "rows": {"type": "array", "items": {"type": "object"}},
                                                                              "known": _PLAN["known"], "samples": _SAMPLES, "max_rows": _ROWS},
                                                                             ("recipe", "mod_id", "title", "values", "rows"))}),
    "dd1_mod_creation_tool_list": ("mod.creation.tool_list", {"description": "The user's own creation tools: saved forms with a few open inputs.",
                                                              "inputSchema": _schema({"max_rows": _ROWS})}),
    "dd1_mod_creation_run_tool": ("mod.creation.run_tool", {"description": "Preview the mod files one of the user's own creation tools makes. Nothing is written.",
                                                            "inputSchema": _schema({"tool_id": {**_STR, "description": "A tool's id from dd1_mod_creation_tool_list."},
                                                                                    "mod_id": _STR, "title": _STR,
                                                                                    "answers": {"type": "array", "items": {"type": ["string", "number", "boolean"]},
                                                                                                "description": "One value for each of the tool's inputs, in order. Leave out to use the saved values."},
                                                                                    "known": _PLAN["known"], "samples": _SAMPLES, "max_rows": _ROWS},
                                                                                   ("tool_id", "mod_id", "title"))}),
}
_MODULE_SCHEMA = _schema({"language": _LANG, "text": {"type": "string"},
                          "filters": {"type": "object", "description": "Screen filters, e.g. {\"id\": \"<data id>\"} for one record."},
                          "sort": {"type": "array", "items": {"type": "string"}}, "source_types": _TYPES, "page": _PAGE,
                          "source_ids": {"type": "array", "items": {"type": "string"}, "description": "Ordered source ids (e.g. mod order for mods.check)."}})
for _name, _method in METHODS.items():
    if _method.summary is not None and tool_name(_name) not in TOOLS:
        TOOLS[tool_name(_name)] = (_name, {"description": _method.summary + " (read-only)", "inputSchema": _MODULE_SCHEMA})

# Tools always listed; the rest appear only while the app allows them (extended access).
TIER1 = tuple(n for n, (api, _) in TOOLS.items() if METHODS[api].tier == 1)


# ``--basic``: the few tools a small local model can hold in its context.
BASIC = tuple(map(tool_name, ("system.status", "source.list", "data.search", "catalog.list", "catalog.get", "hero.get", "loc.resolve",
                              "creation.ids", "creation.samples", "mod.creation.build", "ui.open")))
BRIEF = frozenset({"hero.get", "hero.build"})  # answers too long for an AI program
SLOW = frozenset({n for n, m in METHODS.items() if m.slow} | {"analysis_performance.run"})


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
            raise ApiUnavailable("DD Viewer is not running with the local API on. Ask the user to open DD Viewer, turn on the "
                                 "local API in Settings > CFG-09 and start DD Viewer again (or start it with --api).")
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
        timeout = max(self.timeout, SLOW_TIMEOUT_MS) if method in SLOW else self.timeout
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
            if not self.sock.waitForReadyRead(timeout):
                self.close()
                raise ApiUnavailable("No answer from DD Viewer (closed or timed out).")
            self.buf.extend(bytes(self.sock.readAll()))

    def close(self) -> None:
        if self.sock is not None:
            self.sock.abort()
        self.sock = None


class McpServer:
    def __init__(self, call: Callable[[str, Mapping[str, Any]], dict], basic: bool = False):
        self.call, self.basic = call, basic

    def handle(self, message: Any) -> dict | None:
        if not isinstance(message, Mapping) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
            return _error(message.get("id") if isinstance(message, Mapping) else None, -32600, "Invalid Request")
        if "id" not in message:
            return None  # notifications/initialized, cancellations: nothing to answer
        rid, method, params = message["id"], message["method"], message.get("params") or {}
        meta = params.get("_meta") if isinstance(params, Mapping) else None
        if method == "server/discover" or isinstance(meta, Mapping) and META + "protocolVersion" in meta:
            return self._modern(rid, method, params, meta if isinstance(meta, Mapping) else {})
        if method == "initialize":
            requested = params.get("protocolVersion") if isinstance(params, Mapping) else None
            return _ok(rid, {"protocolVersion": requested if requested in SUPPORTED else LATEST,
                             "capabilities": {"tools": {"listChanged": False}},
                             "serverInfo": SERVER_INFO, "instructions": INSTRUCTIONS})
        if method == "ping":
            return _ok(rid, {})
        if method == "tools/list":
            return _ok(rid, {"tools": self._tools()})
        if method == "tools/call":
            return self._tool(rid, params)
        return _error(rid, -32601, "Method not found")

    def _modern(self, rid: Any, method: str, params: Mapping[str, Any], meta: Mapping[str, Any]) -> dict:
        """Stateless revision: each request is checked on its own, results name the server."""
        version = meta.get(META + "protocolVersion")
        if not isinstance(version, str) or not isinstance(meta.get(META + "clientCapabilities"), Mapping):
            return _error(rid, -32602, f"Invalid params: _meta needs {META}protocolVersion and {META}clientCapabilities")
        if version not in MODERN:
            reply = _error(rid, UNSUPPORTED_VERSION, "Unsupported protocol version")
            reply["error"]["data"] = {"supported": list(MODERN), "requested": version}
            return reply
        if method == "server/discover":
            reply = _ok(rid, {"supportedVersions": list(MODERN), "capabilities": {"tools": {}},
                              "instructions": INSTRUCTIONS, "ttlMs": 3_600_000, "cacheScope": "public"})
        elif method == "tools/list":
            # Short and private: the extended tools appear only while this user's app allows them.
            reply = _ok(rid, {"tools": self._tools(), "ttlMs": 60_000, "cacheScope": "private"})
        elif method == "tools/call":
            reply = self._tool(rid, params)
        else:
            return _error(rid, -32601, "Method not found")
        if "result" in reply:
            reply["result"] = {"resultType": "complete", **reply["result"], "_meta": {META + "serverInfo": SERVER_INFO}}
        return reply

    def _tools(self) -> list[dict]:
        allowed = self._allowed()
        return [{"name": n, "title": n, **d, "annotations": _RO}
                for n, (api, d) in TOOLS.items() if (n in TIER1 or api in allowed) and (n in BASIC or not self.basic)]

    def _allowed(self) -> set[str]:
        """Methods the app currently allows; tier-1 tools are listed even while the app is closed."""
        try:
            reply = self.call("system.capabilities", {})
            return set(reply.get("result", {}).get("data", {}).get("methods", ()))
        except ApiUnavailable:
            return set()

    def _tool(self, rid: Any, params: Any) -> dict:
        name = params.get("name") if isinstance(params, Mapping) else None
        name = name.replace(".", "_") if isinstance(name, str) else None  # the dotted names of earlier versions still work
        if name not in TOOLS:
            return _error(rid, -32602, "Unknown tool")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, Mapping):
            return _error(rid, -32602, "arguments must be an object")
        method = TOOLS[name][0]
        shorten = method in BRIEF and arguments.get("full") is not True
        if method in BRIEF:
            arguments = {k: v for k, v in arguments.items() if k != "full"}
        try:
            reply = self.call(method, arguments)
        except ApiUnavailable as exc:
            return _ok(rid, {"content": [{"type": "text", "text": str(exc)}], "isError": True})
        if "error" in reply:
            return _ok(rid, {"content": [{"type": "text", "text": reply["error"].get("message", "error")}], "isError": True})
        result = reply.get("result", {})
        if shorten:
            result = brief(result)
        return _ok(rid, {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
                         "structuredContent": result, "isError": result.get("status") == "ERROR"})


def _ok(rid: Any, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _error(rid: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def serve(stdin: TextIO, stdout: TextIO, call: Callable[[str, Mapping[str, Any]], dict], basic: bool = False) -> None:
    server = McpServer(call, basic)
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
    parser.add_argument("--basic", action="store_true", help="list only a few tools, for small local models")
    args = parser.parse_args(argv)
    client = ApiClient(args.server_name)
    stdin = open(sys.stdin.fileno(), encoding="utf-8", closefd=False)
    stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)
    try:
        serve(stdin, stdout, client.call, args.basic)
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
