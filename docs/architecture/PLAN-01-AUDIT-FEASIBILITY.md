# PLAN-01-09-09 technical feasibility — document review, partial
2026-12-04. A conventional implementation; B detailed design; C game evidence; D technical proof/compatibility/rights; X excluded. Multiple labels allowed. No new tests, no dependency selection approval.

| ID | Function group | Class | Destination |
|---|---|---|---|
| TF-01 | Main frame | A | PLAN-05 |
| TF-02 | Grid/Card/Tab | A | PLAN-05 |
| TF-03 | Settings/shortcuts/theme | A | PLAN-05 |
| TF-04 | UI JSON localization | A | PLAN-05 |
| TF-05 | Favorites/Pin | B | PLAN-04/05 |
| TF-06 | Search/filter/sort | B | PLAN-03/04 |
| TF-07 | Path registration | B | PLAN-03 |
| TF-08 | Steam/DLC discovery | C | PLAN-03 |
| TF-09 | Game parser | C | PLAN-03 |
| TF-10 | DataRecord/RecordRef | B | PLAN-03 |
| TF-11 | Relations | B/C | PLAN-04 |
| TF-12 | Incremental index/cache | B | PLAN-03 |
| TF-13 | Game override/order | C/D | PLAN-03 |
| TF-14 | Hero list/card | B | PLAN-07 |
| TF-15 | Portrait | B/C | PLAN-07 |
| TF-16 | Stats/growth | C | PLAN-07 |
| TF-17 | Skill range | C | PLAN-07 |
| TF-18 | Combat calculation | C/D | PLAN-07 |
| TF-19 | Spine runtime | D | PLAN-07 |
| TF-20 | FX playback | C/D | PLAN-07 |
| TF-21 | Virtual build | B | PLAN-07 |
| TF-22 | Role analysis | B/C | PLAN-07 |
| TF-23 | Hero codex | B/C | PLAN-07 |
| TF-24 | Skin discovery | B/C | PLAN-07 |
| TF-25 | Skin slots | C | PLAN-07 |
| TF-26 | Spine compatibility | D | PLAN-07 |
| TF-27 | Skin/FX merge | C/D | PLAN-07 |
| TF-28 | Hero settings | B/C | PLAN-07 |
| TF-29 | Save roster | C | PLAN-07 |
| TF-30 | XML localization | B/C | PLAN-08 |
| TF-31 | LOC/LOC2 conversion | C/D | PLAN-08 |
| TF-32 | Glossary/style/memory | B | PLAN-08 |
| TF-33 | External AI exchange | B | PLAN-08 |
| TF-34 | Mod management | B | PLAN-08 |
| TF-35 | Mod diff | B/C | PLAN-08 |
| TF-36 | Order planning | B | PLAN-08 |
| TF-37 | Actual game order | C/D | PLAN-08 |
| TF-38 | Mod builder | B/C | PLAN-08 |
| TF-39 | Workspace history | B | PLAN-06 |
| TF-40 | Recovery | B/D | PLAN-06 |
| TF-41 | Import/path safety | B/D | PLAN-06 |
| TF-42 | Validation | B/C | PLAN-06 |
| TF-43 | Custom Mod export | C/D | PLAN-09 |
| TF-44 | Document export | B/D | PLAN-08/09 |
| TF-45 | MCP read | B/D | PLAN-09 |
| TF-46 | MCP approval | B/D | PLAN-09 |
| TF-47 | MCP write/export | B/D | PLAN-09 |
| TF-48 | MCP lifecycle | D | PLAN-09 |
| TF-49 | Performance | D | PLAN-10 |
| TF-50 | EXE | D | PLAN-10 |
| TF-51 | Runtime/license | D | PLAN-07/10 |

## Evidence and gates
Baseline 42bc68f5db4c81f6a45ce87311708a68: Environment CLOSED; historical CI 47121488018 SUCCESS, Python 3.14.10/PySide6 6.11.3/pytest 9.2.0, SQLite 3.50.4 recorded in earlier CI. Not product acceptance. DATA-002 418c68f5db4c813d9fb7ddcec37d12e0: TV-H01–06 partial source evidence, H07–08 unexecuted, H09 after implementation. Skin 42ac68f5db4c816b8767deef19534586: independent implementation mandatory, prior reference tests not product tests, actual runtime/merge unverified, equal FX priority blocks, unknown mandatory rules block export. MCP 42ac68f5db4c819f9672dd39f814921d: default OFF, T01–10 unexecuted. Also reopened AUDIT-DATA-API, AUDIT-AC-TV, TRACEABILITY-TOOLS, TRACEABILITY-WORKSPACE, CODEX-LOCAL-SCOPE-CORRECTION and retrospective 42bc68f5db4c81058a32fcfe8466cc5e.

## Local evidence handoff supplement (not delivered)
TV-P02/04/05/06/07/08/09/10/11/14: representative base/DLC/mod files, parser and game semantics, runtime/merge and game recognition. TV-P01/12/13/15/16/17/18: implementation-dependent safety, output, protocol, contracts, performance; do not run before prerequisites. TF-50/51: packaging and license inventory. Return exact inputs, hashes, versions, commands, expected/actual, status, blockers in existing PLAN-01-CODEX-AUDIT-RESULT.md. No original writes, no direct reference code copying. Existing handoff scope correction applies. Unknown calculation => unsupported/unverified; unknown mandatory export rule => block. No claim of actual game compatibility.

## Scope and decisions
X: standalone codex and other detailed v2 viewers, internal AI API/chat, vector overlay Phase 1, consecutive-turn simulation, PDF/MD document export. Preserve existing priorities and later candidates. Qt Widgets, FTS5, dataclasses and other implementation choices are candidates, not new approvals. W-01 vs ENV-06 historical path question remains open despite current CFG-02/W-01 agreement. 51 function groups are not exhaustive individual requirements. PLAN-01-09-09 document review first pass; actual verification deferred, 09-10 next. No approved source/main/Figma changes.
