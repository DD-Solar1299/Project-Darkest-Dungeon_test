# PLAN-RES-001 — 자원 관리자·모드 생성 재사용 난이도 재평가 및 Plan 인계

2026-12-07 KST · Requirements decision COMPLETE / Plan handoff READY / detailed Plan OPEN / product NOT_RUN

## 1. Authority and status

- [CR-V2-RES-001 R005](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/898059f0e1c1796b676f249f4db68ff648b39e23/docs/architecture/INV-V2-CR-RES-001_R005_Change_Set.json), [Notion](https://app.notion.com/p/42ec68f5db4c81fd8f4ad90fe4165673), [DEC-DIST-001](https://app.notion.com/p/42ec68f5db4c81e5be4dfdae46b8289f).
- User decisions Specify/Clarify and R001–R005 change recording complete for Resource Manager, Scene Composer and Modding Guide; Plan may proceed. This does not certify exhaustive per-operation REQ/AC/TV traceability, final detailed Plan, implementation or product testing.
- No new formal REQ/AC/TV, no new requirement scope or menu change. V1 9/51 frozen; V2 9/49; V3 10/57; later inheritance unchanged. Existing MEDIA exclusions, LOC and skin approvals, protected originals and single Workspace writer preserved.
- R005 historical estimates retained; latest estimates below are Plan input, not a new functional change set.

## 2. Evidence and reuse boundary

Read-only main tree inspected (tree SHA eee200a39b14dbb66a302f25c854160f9e6203c0). Existing files and tests establish implementation foundations, not validated product capability or automatic applicability to V2+.

| Foundation | Evidence | Reuse target |
|---|---|---|
| Data Sources / Scanner / Parser / Index | src/dd_viewer/backend/discovery, parser, index | common resource discovery/search |
| Resource | src/dd_viewer/backend/resources/metadata.py (a545e959d9e55ba4a9ee48fa3b8bf10c625e1ef1) | PNG dimensions, Atlas pages, Spine header, set inspection |
| Localization | src/dd_viewer/backend/services/common/localization.py (8564e6097d45229b028e485d1ed458ed56f94f3b) | XML reading/resolution/search, not proven LOC2 writer |
| Workspace | src/dd_viewer/backend/services/common/workspace.py (4ca09f247f3cd9744a8c3c082e6ea3009ba6c499) | isolated preview/approve/apply, undo/redo, validate/commit/autosave/restore |
| UI | src/dd_viewer/frontend/components/primitives.py (3c329d1696a49bcfa93340443e4397bfb816e5e9) | shared buttons, input, selection, tabs, cards |
| Hero / Validation / Navigation | existing src/dd_viewer/backend/services/common, frontend/app, tests | reuse verified applicable contracts and foundations |
| Current repository license | LICENSE (fdddb29aa445bf3d6a5d843d6dd77e10a9f99657), Unlicense | existing file observation, not final distribution license decision |
| Dependency declaration | pyproject.toml (80e87e31809168744f4f4aa4783e03630d0371d1) | PySide6 6.11.3 optional GUI, Python >=3.14,<3.15; other libraries not selected |

DDTools_분석_다른AI용.md lines 75–79: read-only 2.1.25/2.1.27 structure inspection. SkinPacker_분석_다른AI용.md lines 9–15: skin pack/slot/custom FX workflow. Reference only: no direct copying under existing rights decision; no automatic engine slot limit inferred. DD1 Mod Manager executable not inspected for this estimate; separate analysis required. No tests executed, no new libraries installed.

## 3. Latest planning complexity estimate

Scale 1 low, 2 moderate, 3 medium, 4 high, 5 very high. Conditional on compatible licensed public sources, reusable project code and restricted professional functionality. Not measured effort; scores are relative and not summed.

| Area | Direct development comparison | Earlier estimate | Latest | Residual risk |
|---|---:|---:|---:|---|
| Resource explorer | 3 | 2 | 2 | references/batch updates |
| Image editing | 4 | 3 | 2 | Atlas-linked edits 3 |
| Skin management | 4 | 3 | 3 | structural compatibility 4 |
| Animation & FX | 5 | 4 | 4 | legacy Spine playback/FX synchronization, rights |
| Media | 5 | 3 | 2 | ordinary file playback; Bank/game linking 3–4 |
| Localization (full existing scope) | 4 | 3 | 4 | LOC2/context/sync |
| Font management | 4 | 3 | 2 | game/global font compatibility 3–4 |
| UI Composer | 5 | 4 | 3 | actual game layout validation 4 |
| Scene Composer | 5 | 4 | 3 | static composition 3; integrated Spine playback 4 subject to verification |
| Common editing | 4 | 3 | 3 | compound transaction recovery 4 |
| Modding Guide UI | 3 | 2 | 2 | authoring 3, technical verification 4 |

General editing 2–3; game-specific integration 3–4; project target remains medium–high. Total scope remains substantial. Unresolved or very-high NEW professional operations are external guide/research; never silently remove existing approved requirements. Prior combined rows are split for clarity, not new menu entries.

## 4. Candidate libraries / restrictions

Existing PySide6 and Qt Graphics View (QGraphicsScene/View), Pillow for basic images, Qt Multimedia / appropriately licensed FFmpeg build for supported playback, fontTools for glyph checks, SQLite and existing Localization for storage/search are candidates, not approved dependency selections. Exact version, Python/Windows compatibility, transitive dependencies, license combination and redistribution evidence required. Spine Runtime distinct license and DD1 2.1.x compatibility unresolved; FMOD proprietary SDK/Bank authoring external guide. MEDIA R002: no waveform editing, mixing, encoding, video production, Bank building or font creation. Source publication does not clear third-party/game/mod rights. Keep RIGHTS OPEN and final project license undecided; no change to current LICENSE or repository visibility.

## 5. Plan handoff checklist

- [ ] MP06 / G13: navigation and per-feature support matrix; G01–04 guide coverage/MTL references and return context; no duplicate source or new sidebar.
- [ ] MP07: shared components and existing A12/A07/A13/A14/A16/P03 interfaces, revision and Workspace integration; select concrete code reuse vs adapter/new implementation.
- [ ] MP09: validation and explicit Export, unsupported/rights-restricted states and error help, original protection.
- [ ] Map detailed operations to existing REQ/AC/TV or identify genuinely new requirement for explicit change approval; preserve R001–R005.
- [ ] Technical PoCs: dependency compatibility and license audit, Spine legacy replay and fallback, LOC2 roundtrip, Bank/media and game UI/scene integration, game packaging and Windows safety.
- [ ] Re-estimate actual effort after PoCs; SBOM, notices, corresponding source/build materials and rights audit per DEC-DIST-001.

No claim of Plan completion, product test pass, final dependency/license approval, or full traceability closure. No application code changes.
