# Project-Darkest-Dungeon_Viewer

Darkest Dungeon 1 Data Viewer & Mod Tool. Requirements: [SDD-BASELINE-001](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68).

## Development environment
Windows x64 Python 3.14.10, PySide6 6.11.3, pytest 9.2.0, SQLite 3.50.4 (verified). From repository root:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.lock
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m dd_viewer
```

Use --smoke for automatic exit. This is a blank Qt startup check, not a working viewer. See docs/architecture/ENV-08-SETUP.md and ENV-12-VERIFICATION.md. Packaging and legacy backend migration pending.

## Scope and rules
v1: common foundation, AppShell, Home, data sources, search, favorites, settings, MCP, hero and tools. Monster, curio, dungeon, hamlet and standalone codex sidebar only. Read AGENTS.md and docs/HANDOFF.md before work. All original sources including User Custom Mods and Save are read-only; edit Workspace Copy only, explicit approved Export. No guessed relationships or game rules.

Target layout: docs/architecture/ENV-06-LAYOUT.md. Existing root backend scaffold and STATUS.md / docs/BACKEND_PHASE1.md are historical implementation evidence, not current requirements. Build shared foundations before individual viewers. Plan/Tasks require approved requirement IDs and acceptance criteria.

## License
This is an unofficial, fan-made tool, not a Red Hook Studios product. Own code: [LICENSE](LICENSE) (MIT). This license covers the program, not the mods you make with it: we claim no rights in those. Third-party components keep their own licenses: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
