# MP-CR-03 — 동결 철회 및 신규·변경 요구사항 통합 감사 — v0.2
2026-12-07 KST | SCOPED_CHANGE_AUDIT_COMPLETE / V2_CANONICAL_TRACE_AND_DETAIL_OPEN
Continuation of MP-CR-03 v0.1, not a new approval, implementation or full semantic audit.

## 1. 권위 및 정책
[MASTER-PLAN-001](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709) and [SDD-V3-PLAN-001](https://app.notion.com/p/42ec68f5db4c815f98c8d7e0d23a7691) contain the 2026-12-07 user-approved phase-specific policy. Supersedes blanket V1–V3 freeze only for unstarted scope. V1 and actual implementation-started scope frozen; changes there require impact, approval, code/test sync. V2–V6 unstarted approved changes may directly revise current REQ/AC/TV, prefer existing IDs, record history and sync; freeze at implementation start. Detailed Plan/Tasks/Implement/Verify sequential. Historic snapshots remain immutable. Original four sources and Save RO; WorkspaceService sole writer; explicit Export. No new rights, dependency, module or permission approvals.
- [Historical freeze](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/849775b0768fdc33fa5107abfd9e6eefbbdf52ff/docs/architecture/SDD-V1-V3-BASELINE-FREEZE_AND_V3-PLAN-2026-12-06.md)
- [Handoff](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/ba1016ac8a9855f2fabd95acd33e02fb0b86709b/docs/architecture/PLAN-HANDOFF-001_NAV_EXT_ERR_v1.0.md)
- [Prior MP-CR-03](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/c7948ce0a209e64c04d45409be31508ee3d74378/docs/architecture/MP-CR-03-NAV-EXT-ERR-PLAN-SUPPLEMENT_v0.1.md) and [trace JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/082888c650f9a20ae1a937e4bfd51a60e53176bb/docs/architecture/MP-CR-03-NAV-EXT-ERR-INTEGRATION_v0.1.json); current design branch Inventory blob fcdac4a687e54575e61f156cea21ea052da9957d before this audit.
- [V1 PR43](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/pull/43) readback merged, merge ae75cec773b39bc4e72259d5cbf5dc686e7d684e; no code changes or test re-run in this audit.

## 2. Current counts and explicit supersession
| version | current count | treatment |
|---|---|---|
| V1 | 724 register entries, menu 9/51 | freeze, no reclassification |
| V2 | 93 register entries, menu 9/49 | existing CSET-012 R002, NAV/ERR group supplements; not exhaustive canonical REQ/AC/TV |
| V3 | 265 REQ /365 AC /141 TV (140 active/1 deferred); menu 10/55 | FIX30 + EXT R002 + approved overlays |
| V4 | 96/96/40 | R001 + THM 6 + CM 2 R002 + ERR/NAV inherited overlays |
| V5 | 35/35/17 | research boundaries; error details held |
| V6 | 24/24/14 | research boundaries; error details held |
V3 actual arrays re-counted: 771 total unique IDs, duplicate 0. NAV 22/32/15, P0/P1/P2 121/135/9. EXT 6 REQ + 6 AC + 5 TV =17 previously issued IDs; REQ–AC6, AC–TV9, checked reciprocal errors0. No new IDs today. Source [FIX30](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/878498e61c8598ddeaf5533e02a68b434d3272f9/docs/architecture/INV-FIX-30_V3_Final_Requirements_Baseline_v1.0.json) + [EXT](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/aa47646840a7a76cf5aca6cbe1a9c87bbec1339b/docs/architecture/INV-V3-CR-EXT-001_R002_Formal_Baseline_Delta.json). Prior trace 181/265/118 is scoped connection union, not full audit.
Current V2–V6 mixed registration/reference denominator 93+265+96+35+24=513, previous 507 historical. MP02 NAV area count 16→22: 6 existing approved EXT REQ map to A11/I11 settings candidate, A09/P02 internal route only, A19/I12 diagnostic projection where applicable; external/internal invocation boundaries open. This is six-row logical delta, not re-audit of all 513 individual semantic mappings or new physical edges. Previous 43 logical areas/40 modules/97 edges/20 services unchanged as baseline, not physical test.
Old Master authority V3 259/359/136 and old MP02 NAV16, 507/507 reflect their historical snapshots. Old V3 baseline ERR paragraph 259/359/136 applies to pre-EXT IDs; current total 265/365/141. Label these historical rather than destroy original evidence. Old V1–V3 frozen wording is superseded only for unstarted scope.

## 3. Approved change family audit
| input | disposition |
|---|---|
| V2 MEDIA R002 | 1 existing REQ revision CSET-012 (P1); CV-11 group only; 5 scenarios MT-A–E, 10 cinematic choices; no new formal ID |
| V2 RES R002–005 | MP-CR-01 already covered resource manager/scene/creator guide; MEDIA exclusions and separate document/custom-mod export maintained |
| V3 NAV R001 / matrix A–D | MP-CR-01/03 already covered placement and 19+1 routes; MA-001–013 preserved despite independent menu removal, MA-002 changed-data analysis existing |
| V3 EXT R002 | 17 existing formal IDs (above); no duplicate creation |
| V2 ERR R001 | V2 Home projection, V3 AMM/BAA 16 existing REQ, V4 AIC 3 existing REQ; V5/6 detailed held; V1 unchanged |
| V4 THM/CM R002 | Already present in Master IA-02/MP02; retain eight revisions, not additional scope |
V4 revision IDs and corresponding ACs (read exact R002 JSON against V4 baseline):
- V4-THM-003 / V4-THM-AC03 — R002, P0/D
- V4-THM-004 / V4-THM-AC04 — R002, P0/L
- V4-THM-008 / V4-THM-AC08 — R002, P1/D
- V4-THM-011 / V4-THM-AC11 — R002, P0/D
- V4-THM-009 / V4-THM-AC09 — R002, P0/D
- V4-DUN-008 / V4-DUN-AC08 — R002, P1/D
- V4-STY-002 / V4-STY-AC02 — R002, P0/D
- V4-STY-005 / V4-STY-AC05 — R002, P0/G
Missing REQ/AC ID checks: 0; duplicate revised REQ: 0. THM T01–10/9 E2E; CM CT01–07/6 E2E; all NOT_RUN. New difficulty engine/registration support remains research; cinematic finished media and embedded audio only, no internal encoder/Bank/font authoring or separate audio sync. [MEDIA](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/de779878dedd3bc019d12a3db78829d468c4dafd/docs/architecture/INV-V2-CR-MEDIA-001_R002_Change_Set.json) · [THM](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/5a0b2a7bd1738f742d06624e5b0e5aacbba83f0b/docs/architecture/INV-V4-CR-THM-001_R002_Change_Set.json) · [CM](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f552be02ec220241600b85695e4d52f125885fd3/docs/architecture/INV-V4-CR-CM-001_R002_Change_Set.json). BM01 static only, BM02 input pending; no approval/PASS promotion.

## 4. V2 trace audit — exact direction/group and acceptance evidence, not canonical equivalence
[NAV approved JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7636e6f17b83a75ea671eaf2348e8ab83b08eb45/docs/architecture/NAV-MATRIX-001_NM-A06_R002_NM-A07_R001.json). Reopened V2 COM, four origin pages and legacy MON/CUR/WORLD, CL-02 and API-COM. All four origin pages carry approved A overlay. Their legacy clauses describe list/view/classification/relations, not every direct shortcut; don't promote candidate IDs into formal requirements.
| origin | exact NM directions | source/group refs | audit disposition |
|---|---|---|---|
| [몬스터 목록](https://app.notion.com/p/42dc68f5db4c810295cbc3830ec7969f) | NM-036 viewer, 085 구성, 086 도감, 087 스킨, 088 설정 | MON-002/003/004 retained; MON-006/007/020 candidates; legacy MON-005 relation only | 5 approved directions; individual canonical trace OPEN |
| [골동품 목록](https://app.notion.com/p/42dc68f5db4c8105aa3ec49c8da72cc4) | NM-042 viewer, 089 도감, 090 스킨, 091 설정 | CUR-001–004 list, CUR-005/007 interaction/relations | 4 approved directions; individual trace OPEN |
| [던전 목록](https://app.notion.com/p/42dc68f5db4c81e5ba01d79e154e7347) | NM-047 viewer, 092 구성, 093 도감, 094 스킨, 095 설정 | DUN-001–004 group, legacy WORLD group | 5 approved directions; individual trace OPEN |
| [마을 모습](https://app.notion.com/p/42dc68f5db4c8127af34d745422412a1) | NM-053 viewer, 096 구성, 097 도감, 098 스킨, 099 설정 | HAM-VIEW, HAM-001–006 group; facility vs whole context | 5 approved directions; individual trace OPEN |
Shared [CL-02-03](https://app.notion.com/p/42dc68f5db4c8100b0dbd22691ae831b) = same Workspace, exact selection/source, query/filter/sort/scroll, unsaved context; no auto-save/discard. [API-COM](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def) COM-AC01 exact multi-source identity, AC04 missing route/back restore, AC05 source protection, AC07 stale revision, AC12 missing/unsupported distinguish. Use as inherited acceptance evidence, not new direct AC/TV edges. X03 verifies 19 routes + five existing hero routes, X01/X04 context; physical Route, support matrix, fixture/TV and 8 held routes OPEN. No repeated list buttons; deletion, stale, unsupported, dirty must not silently select other records.
 
## 5. ERR V2 exact shared clause crosswalk
[UI-MASTER](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1), [V2 COM](https://app.notion.com/p/42cc68f5db4c815781c5e905870ca153), [ERR R001](https://app.notion.com/p/42ec68f5db4c810191e2e6e29434aa86), [PLAN-02-06](https://app.notion.com/p/42cc68f5db4c818cb5b9d8f476fc5a58), [PLAN-05-05](https://app.notion.com/p/42dc68f5db4c81be8f3df625dd5a16ed). COM-V2-19 is explicitly temporary group (V2 COM numbered list). Eight approved Home error categories: path/data/mod/mod management/skin/localization/Workspace/Export. Existing LG categories are not necessarily one-to-one; do not assert category taxonomy equivalence.
| approved behavior | exact legacy source | use |
|---|---|---|
| Error list, category/evidence | LG-05/06/07 | severity, code, category, target, task; warning separate |
| Count unresolved same cause+target once | LG-10 | dedup + occurrence data |
| Detail and related screen | LG-09, COM-AC04/01, NM-109 | target existence and context; Export origin NM-028 separate |
| Recheck and resolve | LG-11/B-06 | cause removed only; status refresh on observed change |
| Log deletion and expiry | LG-12/13/15/B-07 | no false resolution |
| Statusbar and Home synchronization | LG-22, V2 COM current acceptance | same authority, no duplicate store |
| Failure handling and original safety | LG-21, COM-AC05/12, ERR-AC01–08 | existing failure/identity/recovery/operation trace; not exact new Home TV |
X01/X02 are candidate fixtures; no formal new AC/TV. PLAN-05-05 base draft lacks dedicated Home error panel; prior MP06/CR03 logical overlay adds it for V2 only. P01→A19→I12; P02 reads frontend projection, no P02→A19 or A14→A19. Error identity/storage/lifecycle/recheck physical ownership open MP07/09; approval/cancel/log deletion not resolution. Extension invalid/disabled/empty/unsupported not automatically error.
 
## 6. MP disposition
MP01/02 current registry delta 507 historical→513 mixed references, V3 NAV22; MP03/04 exact source/revision/error evidence and route/relations split; MP05/06 reuse existing service/UI contracts with V2 Home projection, V3 Settings extension. No scope or progress promotion. MP07 approved Workspace lifecycle, error repair and validation, no direct addon writes; MP08 route/favorites/Pin/extension/error-state compatibility and rollback; MP09 exact V2 AC/TV and technical fixtures with retained roles; MP10 version-specific freeze and task sequencing; MP11 addon permissions/compatibility/isolation/rights; MP12 final integrated trace and regression.
Master 6/12 Review; next MP07. V2 canonical trace, G13–15, BL-R04/05, IA-15, PH-TV15, G14, D06/D18, P04-I02–08, seven risks/RIGHTS, actual Route/DI/API/UI, V5/V6 error details remain OPEN. No historical recovery, no entire V1–V6 semantic audit, no fresh product test, no new formal ID/role/module/edge, no product code/main/Tasks/Figma/LICENSE change. Notion historical blocks preserved; current precedence note added rather than rewrite historical snapshots.
