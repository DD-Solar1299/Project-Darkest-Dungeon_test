# MP-10 — V1~V6 개발 로드맵 설계 v0.1
2026-12-07 KST | LOGICAL_DESIGN_COMPLETE / DETAIL_START_AND_VERIFY_OPEN
User directed MP09 closure and MP10 design. [Structured roadmap](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/4e4a808c647d8acf8ae17b0cfaa4579a6cec0105/docs/architecture/MP-10-VERSION-ROADMAP-DEPENDENCY-MAP_v0.1.json) blob fc0023bf04596cddd6d2a13114d7f7d448a290aa. [MP09 closure](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/cf33a53f266fc4e414f960d0a9e8a34de432d620/docs/architecture/MP-09-LOGICAL-DESIGN-CLOSURE_v0.3.md).
## 1. Authority and execution policy
Master Plan and Roadmap Notion pages, PLAN-001 and TASKS-001, per-version baseline and approved overlay pins in structured map. Existing 2026-12-07 user policy governs: V1 and actual implementation-started scope frozen; change requires impact, approval and code/test sync. Not-yet-started versions may revise approved requirements directly with stable IDs, history and GitHub sync; freeze at actual implementation start. No new REQ/AC/TV, formal task, module, dependency edge, priority, menu or feature scope; no product code or main/Tasks/Figma/LICENSE changes. Detailed Plan→Tasks→Implement→Verify is sequential by version; V1 implementation and V2–6 requirement/logical design and separately authorized research parallel. This map is a scheduling decomposition, not actual authorization or time estimate.
## 2. Version milestones and current status
| version | goal | state | baseline counts (REQ/AC/TV or registered refs) | menu major/sub | entry condition |
|---|---|---|---|---|---|
| V1 | Core Foundation | ACTIVE_IMPLEMENTATION_FROZEN | 724 registered references | 9/51 | existing PLAN 10/10 and Tasks; do not modify |
| V2 | Complete Modding Toolkit | PRE_PLAN_REQUIREMENTS_APPROVED_DETAIL_NOT_STARTED | 93 registered references | 9/49 | V1 verified needed capabilities + separate V2 Detail Plan start approval; MP09 obligations |
| V3 | Analysis & Research | PRE_PLAN_COMPLETE_LOGICAL_PLAN_ONLY | 265/365/141 | 10/55 | V2 verified capabilities and separate detailed Plan approval; FIX30+EXT R002+approved overlays |
| V4 | Content & System Creation | PRE_PLAN_COMPLETE | 96/96/40 | OPEN | V3 verified research and V2 creation capability, R001+THM/CM eight R002 revisions and ERR/AIC overlay |
| V5 | Game & Engine Expansion | PRE_PLAN_COMPLETE_RESEARCH_GATED | 35/35/17 | OPEN | V4 verified creation boundary + G14 evidence and separate Plan/execution approval |
| V6 | External I/O Integration | PRE_PLAN_COMPLETE_RESEARCH_GATED | 24/24/14 | OPEN | V5 verified needed observation/engine contracts + D06/D18 evidence and separate Plan/execution approval |
V1 snapshot: TASKS-001 latest inspected heading T05-05 HS-11, IMPLEMENTED_PARTIAL, PR52 draft head 8cd503fe75c0038cfa6aad771bf4c2437580f782, previous exact head 9575e8b85f5d332176bbed443bb44c9b787c1071 recorded 294 passed CI70; CI71 latest not confirmed in that record. This is a Notion progress snapshot, not fresh GitHub CI inspection, product acceptance or merge approval. Existing T05-04 FOUNDATION_COMPLETE_WITH_GATES not product full acceptance. T05-05 onward continues independently. No status write to TASKS-001.
V2/V1 references not total functional REQ counts. V3 FIX30+EXT R002 265/365/141 (140 active, PH-TV15 deferred), 10/55 (older 10/57 historical). V4 R001 plus 8 R002 THM/CM existing REQ/AC and AIC overlay; V5 G14, V6 D06/D18 remain open. V4–6 menu counts open.
## 3. Work sequencing
### V1
| scheduling group (not new Task ID) | scope | needed consumption | effect-specific gates | exit evidence |
|---|---|---|---|---|
| T01 기반 준비 | existing scope / cross-cutting | version entry | IDENTITY | 기존 Tasks의 코드·공통 계약·harness 증거 |
| T02 데이터 기반 | existing scope / cross-cutting | T01 | IDENTITY, LOC2 | 정확 출처/원문/Index, 지원 범위 분리 |
| T03 공통 UI/서비스 | existing scope / cross-cutting | T01, T02 | A02, IDENTITY | AppShell/검색/Navigation/설정·권한·오류 |
| T04 Workspace/Validation | existing scope / cross-cutting | T01, T02, T03 | WRITE, IDENTITY | 격리 계약·실제 안전 저장 및 복구 별도 |
| T05 영웅 6개 | existing scope / cross-cutting | T02, T03, T04 | IDENTITY, RUNTIME, LOC2, SAVE, WRITE, LOADORDER | 기존 소분류별 구현·AC/TV, 지원 상태 |
| T06 도구 4개 | existing scope / cross-cutting | T02, T03, T04 | LOC2, LOADORDER, WRITE, PACKAGE | 기존 번역/관리/생성/문서 도구 |
| T07 Export/MCP | existing scope / cross-cutting | T04, T05, T06 | WRITE, PACKAGE, LOC2, RIGHTS | 명시 Export/권한, MCP 기본 OFF |
| T08 통합 수락 | existing scope / cross-cutting | T01, T02, T03, T04, T05, T06, T07 | IDENTITY, WRITE, RUNTIME, LOC2, SAVE, LOADORDER, PACKAGE, RIGHTS, A02 | 기존 AC/TV·Windows/게임·사용자 수락/배포 별도 |

### V2
| scheduling group (not new Task ID) | scope | needed consumption | effect-specific gates | exit evidence |
|---|---|---|---|---|
| V2-a 상세 Plan 진입 및 V1 계승 | existing scope / cross-cutting | version entry | IDENTITY, WRITE | MP09 G13~15·NAV/ERR·정식 ID·기존 데이터 변환·복귀/rollback, V1 기준 실측 |
| V2-b 공통 데이터·관계 및 전체 콘텐츠 조회 | CUR, QUIRK, MON, CV | V2-a | IDENTITY, LOC2 | 몬스터/골동품/던전/마을/도감; 기존 형식 및 출처·역참조, 19 NAV |
| V2-c 전문 구성·스킨·공용 편집 | CSET | V2-b | IDENTITY, WRITE, RUNTIME, RIGHTS | 소유 정의·참조 분리, 공용 도감 설정, Loot 예외, 검증된 배치 |
| V2-d 도구 통합 및 자원 관리자 | existing scope / cross-cutting | V2-a, V2-c | LOC2, LOADORDER, WRITE, RUNTIME, PACKAGE, RIGHTS | RES R003~005, MEDIA R002, 공식 매니저 조건부, Scene Composer/제작자 가이드 |
| V2-e Report/문서 출력 | RPT, EXP-CUR | V2-b | SAVE, IDENTITY, RIGHTS | 수동 Save 및 챌린지 검증, 기존 6종 대상 템플릿, PPTX/XLSX/DOCX/TXT |
| V2-f Home ERR·호환성·통합 Verify | existing scope / cross-cutting | V2-b, V2-c, V2-d, V2-e | IDENTITY, WRITE, RUNTIME, LOC2, SAVE, LOADORDER, PACKAGE, RIGHTS, A02 | Home 오류 8유형, 기존 사용자 데이터 계승, 9/49 및 회귀 |

### V3
| scheduling group (not new Task ID) | scope | needed consumption | effect-specific gates | exit evidence |
|---|---|---|---|---|
| V3-a 공통 분석 계약·NAV 기반 | COM, NAV | version entry | IDENTITY, RIGHTS | snapshot/가상값/근거, 10/55, EXT6의 설정·권한·상태 계약; 실제 addon 효과는 별도 |
| V3-b 모드·관계·규칙·기법 연구 | MA, DRE, GSE, MTL | V3-a | IDENTITY, LOADORDER, RIGHTS | MA-002 변경 분석 기존 유지, 정적 근거와 실제 동작 분리 |
| V3-c 전투/밸런스 분석 | CS, BA | V3-b | IDENTITY, RUNTIME | 가상 계산·검증 규칙·NM009 조건부 진입, 실제 결과 단정 금지 |
| V3-d 플레이 이력·성능 | PH, PERF | V3-a | SAVE, A02 | 수동 근거·개체/기록 범위, PH-TV15 보류, 실제 환경 측정 |
| V3-e 고급 모드 관리·조정·번역 | AMM, BAA, AL | V3-b | LOADORDER, LOC2, WRITE, PACKAGE, RIGHTS | 충돌/누락/원인 분석·추천·재검사·미리보기·승인 및 Workspace 단일 변경 |
| V3-f 확장 관리 및 회귀 | existing scope / cross-cutting | V3-a, V3-b, V3-c, V3-d, V3-e | IDENTITY, WRITE, RUNTIME, LOC2, SAVE, LOADORDER, PACKAGE, RIGHTS, A02 | NAV/EXT/ERR 통합·공통 호환; addon manifest/권한/격리 MP11 및 별도 Verify |

### V4
| scheduling group (not new Task ID) | scope | needed consumption | effect-specific gates | exit evidence |
|---|---|---|---|---|
| V4-a 공통 창작 계약 | COM, NAV | version entry | IDENTITY, WRITE, RIGHTS | 기존 모드 생성 내부, 검증 기법·Workspace/Navigation 재사용 |
| V4-b 테마·스토리·던전 | THM, STY, DUN | V4-a | RUNTIME, LOC2, PACKAGE, RIGHTS | THM/CM R002, 승인 시네마틱 및 기존 게임 형식 범위 |
| V4-c 시스템·경제·사용자 제작 도구 | SYS, ECO, UCT | V4-a | IDENTITY, WRITE, PACKAGE, RIGHTS | 검증된 기존 규칙 조합·새 시스템 기획, 미지원은 기획 한정 |
| V4-d AI 콘텐츠 및 검증 | AIC | V4-a | IDENTITY, WRITE, RIGHTS | AI 제안/충돌/유효성/승인 후 수정, 기존 AIC 오류 추적 |
| V4-e 통합 창작 Verify | existing scope / cross-cutting | V4-b, V4-c, V4-d | IDENTITY, WRITE, RUNTIME, LOC2, SAVE, LOADORDER, PACKAGE, RIGHTS, A02 | 실제 게임 지원·출력·회귀 및 권리 별도, 엔진 확장 V5 |

### V5
| scheduling group (not new Task ID) | scope | needed consumption | effect-specific gates | exit evidence |
|---|---|---|---|---|
| V5-a G14 연구·엔진 검증 | COM, ENG | version entry | RIGHTS, RUNTIME, IDENTITY, WRITE | RESEARCH G14/D06 R01~07, 사용자 DLL/BM 입력, 격리 관측·권리·빌드 검증; 실제 실행 별도 |
| V5-b 실시간 AI 및 시스템 확장 | AI, SYS, ECO, DUN | V5-a | RIGHTS, IDENTITY, WRITE, SAVE, PACKAGE | 기존 형식 밖 지원 여부, 실제 엔진 경계/복구·권한 |
| V5-c 그래픽 확장 | GFX | V5-a | RUNTIME, RIGHTS, IDENTITY | G11 정책·G13 범위, 검증된 기본값/충돌/복원 |
| V5-d 기술/제품 Verify | existing scope / cross-cutting | V5-b, V5-c | IDENTITY, WRITE, RUNTIME, LOC2, SAVE, LOADORDER, PACKAGE, RIGHTS, A02 | G14 기술·권리·실행 및 배포 승인 독립 |

### V6
| scheduling group (not new Task ID) | scope | needed consumption | effect-specific gates | exit evidence |
|---|---|---|---|---|
| V6-a D06 연구·연동 경계 | COM, BRG | version entry | RIGHTS, IDENTITY, WRITE, SAVE | 관측/Bridge mock 및 실제 관측 근거, D06 OPEN |
| V6-b 이벤트 처리·운영 보호 | EVT, OPS | V6-a | RIGHTS, IDENTITY, WRITE | 인증/중복/역순/실패/중단/복구, D18 OPEN |
| V6-c 외부 연동 대상 | G2G, STR, DEV | V6-a, V6-b | RIGHTS, IDENTITY, WRITE | 게임 간·후원·기기/IoT, 전송/비용/기기 효과·보존 승인 각각 |
| V6-d 외부 효과 Verify | existing scope / cross-cutting | V6-c | IDENTITY, WRITE, RUNTIME, LOC2, SAVE, LOADORDER, PACKAGE, RIGHTS, A02 | 실제 송수신/권한/정지/복구/비용/배포 독립 승인; D06/D18 별도 |
The above needs are logical consumption prerequisites, not new hard gate on all parallel work or architecture edges. Preserve existing T01–08 order/IDs; bounded independent tasks allowed only within existing approved Tasks. Later labels a–f are schedule grouping only. Existing P0/P1/P2 unchanged, no duration/resource estimates. Within version select P0 foundations then dependent P1/P2 respecting actual prerequisites and approvals; do not postpone an existing required AC simply because of priority. V3 PH/PERF may proceed independently when own inputs ready; V2 report/doc output not dependent on actual external mod apply.
## 4. Entry/exit rules and independent gates
| boundary | condition and evidence |
|---|---|
| requirement → Detail Plan | current approved baseline/revision, prior-version actually needed capability evidence, explicit start approval, known open trace and scope. V2 MP09 handoff mandatory; V3–6 current baseline+overlay, research gates as applicable. |
| Detail Plan → Tasks | source REQ/AC/TV roles, actual module/API/DTO/data/UI/permissions/contracts, dependencies, fixture methods and exact acceptance owner, migration, risk/rights, accepted plan and explicit task start. No unsupported implementation assumption. |
| Tasks → Implement | exact scope/acceptance, source commit, file/module allowlist, protected original/Save, test harness, rollback and effect-specific authorization. Freeze implemented scope; no later-version capability preimplementation. |
| Implement → Verify | reviewed commit/CI with exact environment, expected/observed, fixture hashes, supported feature boundary, manual UAT/visual/game tests and negative/rollback/rights as required. CI/synthetic != actual product AC or game support. |
| Verify → next version | verify required consumed capabilities, regression and migration (where applicable), unresolved issue classification, user approval for release/next detailed Plan. If blocking capability fails, isolate dependent feature; bounded handoff only by explicit approval with missing scope and consumer impact, not an automatic full-version pass. |
| Release/distribution | independent explicit approval, actual product evidence, license/provenance and packaging/install/rollback. No automatic publishing, external actions, effects or costs. |
Existing 7 risks IDENTITY/WRITE/RUNTIME/LOC2/SAVE/LOADORDER/PACKAGE plus RIGHTS and A02 UI technical scope preserved. Technical probes A01~06 independent; existing status not reverified. Before enabling actual Windows writes A01, actual runtime A03, LOC2 A04, real load/package A05, actual Save A06; only corresponding supported bounded slices may continue without those gates. Rights independently applies, no blanket pass from research. If blocked: mark affected feature BLOCKED/NOT_RUN with reason, input, owner/version, dependency, retest/rollback; allow unrelated read-only/fixture design; no forced workaround or new capability. Actual Verify record ID/revision/commit/environment/hash/expected/observed/result/gate/evidence link.
## 5. Handoff register and parallelism
- V1 existing T05-05 and later T05/T06/T07/T08, product acceptance and UAT separate; Figma paused, approved UI contracts/actual component and wireframe work tracked separately; no Figma UI signoff inferred.
- V2 Detail Plan owns G13 per-screen physical details and exact G14/G15 formal numbering, 32 AC conditions, CV11 existing SDD evidence (historical original gap distinct), RPT25 grouped test details, 50 E04 nonleaf/insufficient, BL-R04/05/FAV004/IA15, 19 NAV/8 Home ERR and migration; Resource Manager/Scene/Guide/MEDIA. V2 report Save gate independent, no continuous Save collection in V2. 
- V3 Detail Plan owns EXT addon compatibility/permissions/isolation from MP11, CS/NM009, MA002, AMM/BAA ERR, PH/PERF/AL; actual fixture and inherited V2 support. V4 AIC/THM/CM, V5 G14, V6 D06/D18 detailed error scope held. G14/D06 research R01–07 as existing source, BM01 static only/BM02 blocked input, issue #47 separate. No automatic inheritance of test PASS.
- MP11 extension boundaries and manifests/permissions/isolation/rights; MP12 final master trace/consistency/remaining gate disposition. No new framework/SDK approved. V1 development continues separately.
## 6. Structural audit and closure
43 existing logical groups (7/13/9/7/7), 513 mixed registered/ref entries (93/265/96/35/24), V1 T01~08 preserved, 33 scheduling rows total; all mapped groups exactly once, missing/extra group0, ordered prerequisite traversal cycle0. Architecture 40 modules/97 edges unchanged. V1–V3 menu occurrences 155; no V4–V6 menu count invented. Counts are logical register coverage, not new formal requirement counts, full semantic audit or test pass. No actual product tests. MP10 master roadmap scope complete, Master 10/12; MP11 next; version detail Plan entry or execution approval is separate. 
