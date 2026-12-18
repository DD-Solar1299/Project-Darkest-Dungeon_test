# Project-Darkest-Dungeon_Viewer

Darkest Dungeon 1 **Data Viewer + Mod Tool** (read-only on original game/mod files).

## Status

- **Frontend**: Hero Viewer Phase 1 contracts confirmed (REQ / UI / FLOW / COMMON-HERO).
- **Backend**: Phase 1 scaffold only. See `docs/BACKEND_PHASE1.md` and `STATUS.md`.
- Official docs: Notion project **Darkest Dungeon Mod Tool** (sections 00–14).
- Code repo: this repository (private).

## Tech direction (confirmed)

- Python 3.12+
- PySide6 (GUI)
- SQLite (Index / Relation store)
- dataclasses or pydantic for models
- QThread for background work
- PyInstaller for packaging
- **No web stack for core tool**

## Architecture order (do not invert)

```
Source Manager → Parser → Normalization → Data Index + Relation Index
→ Localization → Viewer Hub → Workspace → Export
```

Do **not** build individual Viewers first.

## Hero Backend Phase 1

Implementation order and completion criteria are defined in:

- `docs/BACKEND_PHASE1.md` (from Notion 05.07 Handoff)
- `STATUS.md` (what is TODO / NEEDED / out of scope)

Module layout under `backend/`.

## Rules

- Never modify original Base Game / Local Mod / Steam Mod files.
- Edit only Workspace / User Custom copies.
- Phase 1 relations: **Direct ID / actual file references only**, confidence 1.0.
- No guessing, no heuristic name matching, no fake relations.
- If evidence is insufficient → mark **보류 (deferred)**, do not invent.
