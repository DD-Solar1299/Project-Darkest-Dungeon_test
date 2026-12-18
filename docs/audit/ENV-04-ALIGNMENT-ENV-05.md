# ENV-04 alignment and ENV-05 selection — 2026-12-03

## Current precedence
SDD-BASELINE-001 Review remains; latest explicit user scope excludes top-level codex and monster/curio/dungeon/hamlet detailed viewers, retains hero codex and required references. UI-MASTER-001 v1.1 Draft: latest scope correction supersedes earlier codex(12). SDD-HERO-001 v1.1 Confirmed FIN-04 supersedes historical Review; SDD-WORK-001 Confirmed FIN supersedes historical Draft. REQ-HERO-SKIN-001 Confirmed Specify/Clarify: independent implementation, no direct copying; HS-AC 77 unrun, HS-TV 61 verification pending. Creator permission does not override independent implementation. Earlier audit recommendations ADAPT must be interpreted as adapting behavior, not copying skin code. Source pages: https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68 ; https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1 ; https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926 ; https://app.notion.com/p/41cc68f5db4c815dad90f2931cf3eb83 ; https://app.notion.com/p/42ac68f5db4c816b8767deef19534586

## Reuse decision (local audit IDs, not official requirement IDs)
| ID | Feature | Decision |
|---|---|---|
| REF-01 | installation discovery | ADAPT common behavior |
| REF-02 | Steam VDF | ADAPT common behavior |
| REF-03 | Workshop scan | REWRITE independent skin implementation |
| REF-04 | path safety | ADAPT common behavior; independent skin integration |
| REF-05 | Darkest parser | REWRITE |
| REF-06 | Effect/Buff | ADAPT common behavior |
| REF-07 | search/index | ADAPT common behavior, SQLite |
| REF-08 | hash/change | ADAPT common behavior; independent skin integration |
| REF-09 | staging/recovery | REFERENCE |
| REF-10 | hero resources | REWRITE independent skin path; common resolver |
| REF-11 | Spine binary | REWRITE for skin; runtime verification gate |
| REF-12 | Atlas | REWRITE for skin |
| REF-13 | WebGL runtime | PENDING |
| REF-14 | slots | REWRITE; preserve invalid locks, block output |
| REF-15 | skin/FX conflict | REWRITE; equal priority blocks, include mod heroes |
| REF-16 | packaging | REFERENCE; workspace and explicit export |
| REF-17 | DSON | PENDING |
| REF-18 | external file opening | REFERENCE; no direct original editing |

ADAPT outside skin remains subject to third-party license and actual code review. No direct reference code copying authorized by this record. Existing Viewer code may be refactored. Supersedes previous local reuse proposal only.

## Follow-up verification gates
V-01 actual DD1 source/override/load order and localization; V-02 Spine 2.1.25/2.1.27, atlas, animation and FX; V-03 hero ranks/combat formulas; V-04 slots/FX/mod heroes; V-05 workspace atomic save/recovery/original hashes; V-06 package recognition in game; V-07 DSON read-only; V-08 MCP permissions/connection; V-09 Windows GUI/build and licenses. No tests run in this change. These are proposed Plan/Tasks gates, not passed tests.

## ENV-05 selected target
Windows x64, Python 3.14.10, PySide6 6.11.3, pytest 9.2.0, stdlib sqlite3/dataclasses/pathlib, venv/pip, Git. Python 3.12.10 retained only for reproducing legacy audit; 3.12 is security-only and newer releases source-only. Python 3.14.10 Windows installer listed by python.org; PySide6 6.11.3 supports Python >=3.10,<3.15 and Windows x64 wheel. Select mature patch series rather than newly released 6.12.1. Exact pair not yet tested. PyInstaller/Ruff pins deferred to dependency validation; QWebEngineView optional runtime candidate. Python/PySide6 selection is a technical decision, not environment verification. ENV-08/12 must install and smoke-test, verify packaging and dependency compatibility; fallback only via documented decision. No pyproject changes yet. Sources https://www.python.org/downloads/windows/ ; https://www.python.org/downloads/release/python-31216/ ; https://pypi.org/project/PySide6/6.11.3/

## Remaining closure
19 source inventories are not individual verdicts. Full Registry/FIN reconciliation, unique requirement mapping and acceptance traceability still incomplete. Do not mark ENV-04 closed or baseline Confirmed. No main merge, no source changes, no Actions runs. ENV-05 version selection may proceed in parallel per user request.
