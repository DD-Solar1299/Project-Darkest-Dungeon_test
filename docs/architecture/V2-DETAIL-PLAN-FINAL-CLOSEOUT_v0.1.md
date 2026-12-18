# V2 Detail Plan — Tasks 진입 게이트 및 종료 판정 v0.1
2026-12-08 KST

**PLAN_CLOSED_WITH_RETAINED_GATES / FULL_TASKS_NO_GO / LIMITED_TASKS_CANDIDATES_NOT_AUTHORIZED**

[기계 판독 등록부](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/95dfad72ec7751d1f52a3bc6579ed1063082b126/docs/architecture/V2-DETAIL-PLAN-TASKS-ENTRY-GATE_v0.1.json) · [Notion 상세 PLAN](https://app.notion.com/p/42fc68f5db4c814aa60ad247386e85f1) · [논리 승인 기준](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/9df30f2a7183ed8bf53b64d3c40a6018be24983a/docs/architecture/V2-DETAIL-PLAN-LOGICAL-APPROVAL-AND-EXIT_v0.1.json)

## 판정
논리 상세 Plan 10/10 작업 묶음 종료, 기존 승인 고정본 9/9 blob 재대조 일치. 등록 93개(57 조건 채택+36 유지), 공통 49×16=784, NAV19/ERR8. E04 50 제한적 처분/4 FORMAL R001 유지. 잔여 16그룹 진입 조건 분류 완료, 개별 정식 추적 종료0. 기존 17 합성 시험은 보완 근거, 이번 실제 제품 시험0. 요구사항 전수 완료나 제품 PASS가 아니다. 전체 V2 Tasks 착수 NO-GO; 제한된 읽기/합성/추적 작업 후보만 분리, 별도 승인 전 실행하지 않음.

## 진입 게이트
| 게이트 | 판정 | 종료 증거 |
|---|---|---|
| Logical Plan | PASS_SCOPE_ONLY | plan closure only |
| Canonical full trace | PARTIAL | per-task exact leaf or explicit group-authority disposition and acceptance before implementation; no invented equivalence |
| V1 dependency | PARTIAL | actual consuming capability and regression at exact commit; no blanket V1 complete assumption |
| Physical API/UI/data/dispatch | OPEN | explicit architecture review before affected task, no unapproved edges |
| Technical evidence | OPEN | actual permitted test proof per dependent task |
| Rights | OPEN | rights evidence before external execution, affected reuse or distribution |
| Entry authorization | NOT_AUTHORIZED | separate decision of exact limited scope or full entry |
| Release/UAT | SEPARATE | independent user acceptance and distribution approval |

## V1 선행 능력
Main 관측 9a57fcb09c2f3ed4686e4385de9d118d2732d7da. PR59는 OPEN DRAFT, 미병합. 요청한 head의 CI90 run48087313779 SUCCESS를 직접 조회. PR 현재 head와 최신 job 로그는 별도 확인하지 못함; 331 PASS는 이전 CI89 기록. 새 코드/병합/실행 없음.
| V1 | 상태 | 근거 / 소비 범위 |
|---|---|---|
| T01 | FOUNDATION_AUDIT_RECORDED_NOT_FULL_PRODUCT | existing TASKS-001 audit/trace and first implementation handoff; all V2 tasks exact current main contract review |
| T02 | FOUNDATION_COMPLETE_WITH_GATES | PR9 merged 46da5fb; 102 CI per TASKS-001; T02-CLOSEOUT exact pin; read-only source/parse/index/search/LOC XML/relations/resources; full domain schemas and persistence open |
| T03 | FOUNDATION_COMPLETE_WITH_GATES | PR16 merged 2f351575; 142 CI per TASKS-001; AppShell/common UI/navigation; actual V2 routes and UI acceptance open |
| T04 | FOUNDATION_COMPLETE_WITH_GATES | PR27 merged 0556db4; 264 CI per TASKS-001; exact T04 closeout pin; isolated Workspace/revision/validation; actual writes, deletion, recovery, export, MCP disabled |
| T05 | IN_PROGRESS_IMPLEMENTED_PARTIAL | T05-04 PR51 merged ca17c799, 292 CI per TASKS-001; T05-05 PR59 OPEN DRAFT, CI90 success, exact head reported bc5ba0ec92342e188e50bf116bc0f5a6e5d32339; hero/skin shared contracts; T05 full acceptance not evidenced |
| T06 | COMPLETION_NOT_EVIDENCED | TASKS-001 planned scope, no completion evidence found in reviewed records; translation/mod management/document tool actual consumers |
| T07 | COMPLETION_NOT_EVIDENCED | TASKS-001 planned scope, no completion evidence found in reviewed records; actual Export and MCP capabilities |
| T08 | COMPLETION_NOT_EVIDENCED | TASKS-001 foundation closeout retains 805 product AC/TV NOT_RUN historical denominator; current full acceptance not evidenced; V1 actual product acceptance and prerequisite regression |

## 16개 그룹별 제한적 후보와 차단 조건
| 기존 그룹 | V1 선행 | 독립 후보 (미승인) | 차단 |
|---|---|---|---|
| P-01~32/SRC-001~004 | T02/T03 | read-only discovery, exact source identity, synthetic parser/index and registration candidates | actual relocation/registry/physical identity, persistent index, format corpus; IDENTITY; WRITE; A05 where manifest used |
| Q-01~52/CFG/FAV | T03/T02 | search, filters, settings metadata and favorite UI regression, supported references only | persisted app-state and stable identity/reload, historical FAV004 not invented; IDENTITY; WRITE if persistent |
| VIEW-COM/NAV/COM-X | T03 | shared UI contract, 19 NAV and 8 ERR fixtures with explicit unsupported targets | actual route IDs, V2 physical screen integration, dirty/back, errors and migration; IDENTITY; A02; WRITE for migration |
| HERO/HL/HC/HV/HB/HD/SM/HSET/HERO-VIS | T05/T02/T03/T04 | static existing hero read-only projection and tests on proven scope | unfinished T05-05/T05 remainder; V1 regression and actual runtime, Save, editing gates; A03; A04; A06; A01; A05 as applicable |
| MON-001~005 | T02/T03/T05 | MON001~005 read-only raw/typed candidate with verified samples and evidence | MON006~020 not formal; actual AI/rules/slots/appearance; editing gated; IDENTITY; RUNTIME; WRITE/PACKAGE |
| CUR-001~009/QUIRK-001~006 | T02/T03/T05 | CUR001~007/QUIRK exact supported read-only projection; fixture results | CUR008/009 group, actual interaction probabilities/forced rules/ownership; edits gated; IDENTITY; WRITE/PACKAGE |
| DUN-001~004/INT-001~003 | T02/T03 | read-only observed structure/encounter refs, static layout fixture | individual DUN/INT historical meanings, actual spawn/weight/slot rules and owner editing; IDENTITY; WRITE/PACKAGE |
| HAM-001~006/BUILD-001~003 | T02/T03 | read-only observed building/facility/upgrade definitions; static scene fixture | individual HAM/BUILD meanings, actual costs/conditions/coordinates and Save linkage; IDENTITY; RUNTIME; SAVE; WRITE/PACKAGE |
| CV-01~15/CSET-001~024 | T02/T03/T04 | CV read-only known types, CSET preview/validation fixtures; batch dry-run | actual schemas, common/specialist owner; no write, unknown rules/Bank/font/rights gated; IDENTITY; WRITE; RUNTIME; LOC2; RIGHTS |
| MODMETA/MOD/ADV/MINT | T02/T03/T06 | static metadata/diff/duplicate candidates, internal plan mock | T06 completion not evidenced; MINT leafs/actual external adapter/order/rollback; LOADORDER; PACKAGE; WRITE |
| MB-01~20/CREATE-01~07 | T04/T06/T07 | committed registry contract tests on isolated synthetic fixtures; merge/patch preview | A16 actual integration, staging/registration/real package/Scene capability and CREATE leafs; WRITE; PACKAGE; RUNTIME |
| LOC-001~027/CFG-03 L-01~27/LOCALIZE-01~07 | T02/T06 | existing XML read-only mapping, candidate token/occurrence checks; no compiler | T06 actual consumer and LOC2 matched sample, font rights; LOC014 held; LOC2; WRITE; RIGHTS |
| W-01~26/IMP-001~007 | T04/T07 | bounded isolated Workspace dry-run/revision/negative capability tests | actual Windows durable storage, migration, recovery and real mutation/output; W/IMP full trace; WRITE; IDENTITY; PACKAGE |
| DOC-001~007/EXPORT-001/EXP-CUR/EXP-HERO/EXP-MON/EXP-DUN/HAM/CDX | T06/T07 | static report document projection, synthetic 4-format reopen/preview | trusted dataset producer path, actual template/layout/font/Windows output and DOC leafs; WRITE; RIGHTS; IDENTITY |
| RPT-01~26 | T02/T06/T08 | static non-Save analysis projection and guarded synthetic metrics | actual SAVE/REPORT owner and DSON, real identity/coverage/rule proof and Save-derived output; SAVE; IDENTITY; RIGHTS |
| MCP-001~015/C01~12/T01~10 | T07/T08 | MCP OFF contract and deny-only tests; no enabled tool or effect | actual trusted adapter/auth/capability/replay and authorized consumer proof; WRITE; IDENTITY; RIGHTS |

정식 개별 추적은 기존 group authority/원문 위치만으로 승격하지 않는다. 구현 Task 배정 전 exact REQ/Revision 및 AC/TV 역할, source evidence, 필요한 V1 능력, 물리 책임, 실패/미지원 동작, 승인과 실제 증거를 확인. 기존 16그룹/50 E04 예외/BL-R04/05 82/16/E03 91/45/FAV004/IA15 보존. 
## 남은 기술 및 물리 게이트
- A01: DEFERRED — isolated authorized Windows copy, handle/ACL/reparse/TOCTOU/locks, failure before/after commit, restore and original hashes
- A02: COMPLETE_WITH_LIMITATIONS; resource PARTIAL — existing 23 lifecycle observations; long workload and bounded memory/handles/VRAM, clean process exit, DPI/IME/keyboard/exception observations
- A03: PARTIAL_STATIC; visual UNVERIFIED — authorized exact 2.1.x body/FX/atlas/page/mesh/slot and render/release; static bounds separate from visual
- A04: BLOCKED_MATCHED_SAMPLE_INTAKE — same source/build/pipeline XML + en/ko LOC2, exact IDs/Hash/occurrence/flags, read compare before compiler separate approval; roundtrip and game display
- A05: PARTIAL_OBSERVED_ONLY — same build isolated profile/copy, five comparison groups and four package stages, exact modfiles/metadata/reference, approved external apply+readback/rollback, actual game recognition
- A06: SYNTHETIC_ONLY_ACTUAL_NOT_RUN — authorized chosen isolated Save slot, manifest/independent SHA, no concurrent writes, actual identity/decode/roster/record coverage, original before/after hashes
- RIGHTS: OPEN — version/license/transitive obligations/asset use+distribution, actual rights and compatibility, DEC-DIST approval
기존 독립 검증 페이지 및 12-06 pinned 결과 기준. 더 최신 자동화 실행 결과 직접 확인하지 못했으므로 게이트 해제 주장 없음. 실제 Save/Report 소유권·trusted projection·외부 매니저 adapter·Route/DB/API/DI/dispatch는 소비 전에 해결. 원본 네 출처 및 Save 읽기 전용, A13 단일 쓰기, A14 검증, A17/A18 독립. 40/97 그대로, 신규 공식 ID/간선0.
## 종료 및 다음 진입
이 문서는 **Plan 작업 관리 종료**이며 전체 V2 개발 허가가 아니다. 현재 V1 Tasks 계속, 독립 기술 검증 그대로. 향후 V2 Tasks 진입은 해당 선행 능력과 정식 추적/물리 계약 및 최신 기술 증거를 재확인한 다음 별도 승인으로 제한적 또는 전체 범위 결정. V2 Tasks 작성·코드·PR·main·자동화·V3 착수 없음.
