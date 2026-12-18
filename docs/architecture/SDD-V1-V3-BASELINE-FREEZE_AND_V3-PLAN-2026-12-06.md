# SDD V1~V3 baseline freeze / V3 PLAN — 2026-12-06

Status: BASELINES_FROZEN_BY_USER_DIRECTION; V3_PLAN_LOGICAL_PACKAGE_PREPARED. User requested freeze and V3 PLAN completion. This record fixes existing approved requirements, not a new master inventory. Actual detailed design, Tasks, implementation and verification are not declared complete.

## Immutable authority
- V1 [Notion v1.0](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68), V2 [v1.5](https://app.notion.com/p/42dc68f5db4c81b7b706c6093105d2db), V3 [v1.0](https://app.notion.com/p/42ec68f5db4c81608d32f62b200981b0).
- [Master Inventory](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7cb7dcd40230ab77abe205461efd4e7cb5e46646/docs/architecture/PLAN-01-INTEGRATED-REQUIREMENT-INVENTORY.md) pinned at 7cb7dcd40230ab77abe205461efd4e7cb5e46646. Existing file unchanged.
- [FIX-15 V1/V2 revision pins](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7f11f59cef893d455a18550b49aee6785ea726dd/docs/architecture/INV-FIX-15_V1_V2_E03_Clause_Revision_Pins.json) blob 717d7a42436f2c1538f9a72a86dadb0a41f54efe; [FIX-29 cross audit](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f2a0655aef9449d60541ac93c49898c1c3745bf7/docs/architecture/INV-FIX-29_V1_V2_V3_E03_E05_Cross_Audit.json) blob 7e96cefba205fbc6d6053cda7f51fcbf2292ec7d: 724 V1, 93 V2, 4 follow-up, 33 historical = 854 register entries, not all active functions. 808/146 classification, 54 reference and 5 template sets preserved; 50 nonleaf/insufficient references not promoted.
- [FIX-30 V3 final](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/878498e61c8598ddeaf5533e02a68b434d3272f9/docs/architecture/INV-FIX-30_V3_Final_Requirements_Baseline_v1.0.json) blob 535fcba5b3465257e40e6d1f83ebd8531e075d26; [FIX-31 sync](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/50b7787564684eecae1fa0d378ebd903a69461e7/docs/architecture/INV-FIX-31_V3_Final_Baseline_Sync_Check.json). 259 REQ/359 AC/136 TV (135 in-scope, PH-TV15 deferred); 462 REQ-AC, 433 predecessor, 539 AC-TV, 14 supplementary conditions. 82 historical originals unverified, 16 relations insufficient; no equivalence or recovery claimed.
- [V1 PLAN-001](https://app.notion.com/p/42bc68f5db4c812490dfef16ad798921) 10/10 approval with existing capability gates; 40/97 module/edge and 805 design links/69 overlays unchanged. V2 detailed Plan not started; V1 development priority. This V3 logical planning package does not preempt V1 or claim V2 compatibility.
- Freeze = immutable commit pointers and change control, not physical Notion permission lock. New evidence or scope change -> impact analysis, Change Set, revision and explicit scope approval. No silent overwrite/re-ID/merge/priority shift. No new canonical REQ/AC/TV IDs.

## Logical plan architecture
Frontend -> existing services -> parser/index/source snapshot. Analysis engines and virtual overlays are read-only relative to sources and Save. App-owned analysis history, jobs and cache separate from game data/Workspace. Input SourceRef/RecordRef/Revision/evidence; result provenance, status, UNKNOWN and unsupported separate. Exact revision approval, Validation then WorkspaceService sole game-data writer; external settings only separate validated interface and approval/backup/recovery; explicit Export separate. Existing 40/97 unchanged; names below are logical responsibilities not new modules/API signatures.

| Area | REQ | AC | TV | P0/P1/P2 | Logical design | Capability precondition (not mandatory ID assertion) | Test input classes |
|---|---:|---:|---:|---|---|---|---|
| COM 공통 분석 | 13 | 10 | 0 | 8/5/0 | Source/Record/Revision snapshot, evidence·UNKNOWN·가상 overlay·job 상태. 기존 Source/Index/Relation/Workspace/Validation 재사용. | 공통 식별·작업·권한 계약 | 출처 격리, stale, 취소, 가상값 분리 |
| MA 모드 분석 | 13 | 13 | 0 | 4/8/1 | 모드 구성·diff·충돌/의존성 후보 및 근거, 미인식 원문. 기존 모드 조회 확장; 실제 적용 없음. | COM, Source/Index, V2 Mod Manager | 동일 ID·복수 모드·미인식·누락 |
| DRE 관계 탐색 | 15 | 16 | 0 | 8/6/1 | 증거 있는 정/역·다단계·조건부·순환 경로, 영향 후보, 그래프. 가짜 간선 금지. | COM, Relation/Navigation, V2 관계 | 순환 종료, 깊이 제한, 조건/출처 분리 |
| GSE 게임 시스템 | 16 | 18 | 0 | 6/10/0 | 정의→발동 조건→순서→상태→결과. 검증된 규칙과 가설 구분. | COM/DRE/MA, V2 게임 규칙 | 미확인 순서/조건/공식 UNKNOWN |
| MTL 모딩 기법 도감 | 16 | 28 | 10 | 7/9/0 | 수동 등록 P0→확인 패턴 P1→유사 후보 조건부 P1→미확인 자동 발견 P2. 권리 검증. | COM/MA/DRE/GSE | 오탐·유사 후보·권리 차단 |
| CS 전투 시뮬레이션 | 22 | 28 | 14 | 13/8/1 | 순수 가상 상태 계산, 단일→턴→조건부 전체/Batch. 게임 및 Save 변경 금지. | COM/GSE, V2 콘텐츠 모델 | 피해/회복 별도, seed, 공식·재현성 |
| BA 밸런스 분석 | 22 | 30 | 14 | 10/11/1 | 대상/분모/시나리오/지표/출처 고정. 통계·비교·추천 후보; 자동 변경 없음. | COM/CS/GSE, V2 비교 | 비교 불가·표본 부족·분모 차이 |
| AMM 고급 모드 관리 | 24 | 34 | 16 | 9/14/1 | 분류/충돌/순서 후보; 실제 순서·내부 계획·가상 결과·게임 관찰 분리. 외부 설정 별도 승인/백업/복구. | COM/MA/DRE, V2 MM/MINT, load/package | 순서 제약 모순, stale, 보호경로, 백업 실패 |
| BAA 일괄 자동화 | 26 | 40 | 18 | 13/12/1 | 대상/규칙/복합 workflow→Dry Run→Validation→명시 승인→WorkspaceService→재검증. 예약/상주/무인 적용 보류. | COM/DRE, V2 Batch, Workspace/Validation | 빈 선택·권한·stale·복구·저장/Export 차단 |
| AL 고급 번역 | 26 | 42 | 18 | 11/14/1 | 문맥/용어/어투/TM·후보·검수·승인 분리. 보호 토큰·기존 승인·고정 용어 유지. 외부 AI 권한/권리. | COM/DRE, V1/V2 Localization, CL-06-03 | 복수 대사·충돌·LOC2·권리 |
| PH 플레이 이력 | 26 | 38 | 18 | 8/17/1 | 수동 Save 읽기/Import, fingerprint·캠페인·분모·시점. 앱 분석 기록 분리, 자동 수집 금지. | COM, V2 Save/Report, DSON | 손상/변경 중·다른 캠페인, PH-TV15 보류 |
| PERF 성능 분석 | 24 | 36 | 18 | 11/12/1 | 환경/workload/revision 기준 내부 계측/Benchmark·회귀. 게임 측정 조건부, 최적화 제안. | COM 및 계측 지점 | 비교 조건 불일치·overhead·반복·권한 |
| NAV 메뉴 연계 | 16 | 26 | 10 | 13/3/0 | 기존 Route ID 보존, 10/57 메뉴, 공통 UI 재사용, 근거 있는 이동 및 문맥/상태 복원. | COM, V1 Navigation/AppShell, V2 메뉴 | 미구현·삭제·stale·이전 즐겨찾기 |

## Execution grouping
1. COM + NAV shared contracts and V2 compatibility review.
2. MA/DRE read-only research, then GSE/MTL; independent work where shared contracts verified.
3. CS/BA virtual analysis; PH and PERF where verified Save/measurement contracts allow. Internal measurement can be prepared early.
4. AMM/BAA/AL tools: preview/candidate first, actual write/sync only after relevant gate and explicit approval.
5. NAV integration, V1/V2 regression and Tasks handoff. P0/P1/P2 original per-row priority unchanged. These groups are design recommendations, not new hard predecessor relations.

## Verification plan
- RISK-IDENTITY OPEN — AFFECTED_FEATURE_ACCEPTANCE_AND_APPLY_EXPORT
- RISK-LOC2 OPEN — AFFECTED_FEATURE_ACCEPTANCE_AND_APPLY_EXPORT
- RISK-LOADORDER OPEN — AFFECTED_FEATURE_ACCEPTANCE_AND_APPLY_EXPORT
- RISK-RUNTIME OPEN — AFFECTED_FEATURE_ACCEPTANCE_AND_APPLY_EXPORT
- RISK-SAVE OPEN — AFFECTED_FEATURE_ACCEPTANCE_AND_APPLY_EXPORT
- RISK-WRITE OPEN — AFFECTED_FEATURE_ACCEPTANCE_AND_APPLY_EXPORT
- RISK-PACKAGE OPEN — AFFECTED_FEATURE_ACCEPTANCE_AND_APPLY_EXPORT
- Rights OPEN; do not reuse/distribute without verified rights. Original four sources and Save RO. No unattended mutation, scheduled/resident monitoring or deferred capability promotion.
- For each AC, use the pinned condition, supplemental condition and verification contract by exact pointer below. Evidence record: REQ/AC/TV IDs, fixture hash, environment, expected/actual, evidence, status. Normal/missing/unsupported/malformed/duplicate/stale/permission/cancel/partial failure/recovery/protected-root fixtures as applicable. Context/deferred TV not pass evidence. COM/MA/DRE/GSE have no standalone domain TVs, use inherited parent gates. All product tests NOT_RUN.
- Remaining detailed PLAN: physical DTO/API/schema, concrete UI route IDs and state, fixture and test implementation, verified game rules/permissions, numerical performance targets and V2 compatibility. Do not declare detailed Plan COMPLETE before these design deliverables settle. V1 implementation/approval not changed. No code/main/Figma/product tests modified.

## REQ trace (259 rows)
Exact title from adopted source definition, formal priority/AC/TV and predecessor references from FIX-30. Pointer resolves full adopted input/process/output/exception. Predecessors are evidence/candidate references, not mandatory dependencies or equivalent IDs.

| REQ | Title | Priority | AC | TV | Predecessor references | Source pointer |
|---|---|---|---|---|---|---|
| V3-COM-01 | 공통 데이터 구조 | P0 | V3-COM-AC01 | P1-TV-SOURCE | COM-X01, COM-X02, COM-X03, COM-X12 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/0 |
| V3-COM-02 | 분석 대상 및 범위 | P0 | V3-COM-AC02 | P1-TV-SEARCH, P1-TV-SOURCE | COM-X06, VIEW-COM-001, VIEW-COM-003 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/1 |
| V3-COM-03 | 관계 및 영향 분석 | P0 | V3-COM-AC03 | P1-TV-LINK, P1-TV-SOURCE | COM-X04, MB-06 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/2 |
| V3-COM-04 | 분석 수준 및 신뢰성 | P0 | V3-COM-AC04 | P1-TV-GAME, P1-TV-SOURCE | COM-X08, COM-X12 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/3 |
| V3-COM-05 | 가상 분석 환경 | P0 | V3-COM-AC05 | P1-TV-GAME, P1-TV-SOURCE | HB-001, HB-006 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/4 |
| V3-COM-06 | 비교 분석 | P0 | V3-COM-AC05 | P1-TV-GAME, P1-TV-SOURCE | CSET-015, MOD-005 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/5 |
| V3-COM-07 | 분석 근거 및 검증 상태 | P0 | V3-COM-AC04 | P1-TV-GAME, P1-TV-SOURCE | COM-X12, AC-G15 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/6 |
| V3-COM-08 | 연구 이력 | P1 | V3-COM-AC06 | P1-TV-CONFIG, P1-TV-SOURCE | COM-X12, MB-13 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/7 |
| V3-COM-09 | 분석 시각화 | P1 | V3-COM-AC07 | P1-TV-UI | MB-14 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/8 |
| V3-COM-10 | 분석 프로필 및 프리셋 | P1 | V3-COM-AC06 | P1-TV-CONFIG, P1-TV-SOURCE | CFG-01 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/9 |
| V3-COM-11 | 분석 결과 활용 및 기능 연계 | P1 | V3-COM-AC08 | P1-TV-LINK, P1-TV-WRITE | COM-X07, COM-X09 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/10 |
| V3-COM-12 | 자동화 및 실행 제어 | P1 | V3-COM-AC09 | P1-TV-AUTH, P1-TV-WRITE | CSET-005, LOC-023, W-08 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/11 |
| V3-COM-13 | 분석 작업 상태 및 성능 | P0 | V3-COM-AC10 | P1-TV-CONFIG, P1-TV-LOG, P1-TV-SOURCE | COM-X11, AC-G06 | INV-FIX-04-05_V3_COM_Review_Revision.json/requirements/12 |
| V3-MA-001 | 모드 구성 분석 | P0 | V3-MA-AC01 | P1-TV-SOURCE | MOD-001, MOD-002, MB-17 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/0 |
| V3-MA-002 | 변경 사항 분석 | P0 | V3-MA-AC02 | P1-TV-GAME, P1-TV-SOURCE | CSET-015, MB-10 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/1 |
| V3-MA-003 | 사용 시스템 분석 | P0 | V3-MA-AC03 | P1-TV-GAME | COM-X04 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/2 |
| V3-MA-004 | 특수 기능 탐색 | P1 | V3-MA-AC04 | P1-TV-GAME | COM-X04, COM-X12 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/3 |
| V3-MA-005 | 구현 방식 분석 | P1 | V3-MA-AC05 | P1-TV-GAME, P1-TV-SOURCE | COM-X02, COM-X04 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/4 |
| V3-MA-006 | 모딩 기법 분류 | P1 | V3-MA-AC06 | P1-TV-GAME | CSET-001, CSET-008 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/5 |
| V3-MA-007 | 유사 구현 비교 | P1 | V3-MA-AC07 | P1-TV-GAME, P1-TV-SOURCE | CSET-015 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/6 |
| V3-MA-008 | 모드 의존성 분석 | P0 | V3-MA-AC08 | P1-TV-LINK, P1-TV-SOURCE | MB-07 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/7 |
| V3-MA-009 | 고급 충돌 분석 | P1 | V3-MA-AC09 | P1-TV-GAME, P1-TV-SOURCE | MOD-005, MB-10 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/8 |
| V3-MA-010 | 미인식 데이터 연구 | P1 | V3-MA-AC10 | P1-TV-SOURCE | COM-X02, CSET-023 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/9 |
| V3-MA-011 | 모드 분석 결과 요약 | P1 | V3-MA-AC11 | P1-TV-UI | COM-X08, AC-G15 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/10 |
| V3-MA-012 | 모딩 기법 자동 탐색 | P2 | V3-MA-AC12 | P1-TV-GAME | COM-X04, COM-X12 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/11 |
| V3-MA-013 | 연구 결과 등록 및 연계 | P1 | V3-MA-AC13 | P1-TV-CONFIG, P1-TV-LINK | COM-X07, COM-X12 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/12 |
| V3-DRE-001 | 관계 유형 분류 | P0 | V3-DRE-AC01 | P1-TV-LINK, P1-TV-SOURCE | COM-X04 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/13 |
| V3-DRE-002 | 정방향 참조 분석 | P0 | V3-DRE-AC02 | P1-TV-LINK, P1-TV-SOURCE | COM-X04, MB-06 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/14 |
| V3-DRE-003 | 역방향 참조 분석 | P0 | V3-DRE-AC03 | P1-TV-LINK, P1-TV-SOURCE | COM-X04, MB-06 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/15 |
| V3-DRE-004 | 다단계 관계 추적 | P0 | V3-DRE-AC04, V3-DRE-AC16 | P1-TV-LINK, P1-TV-SOURCE | COM-X04, MB-07 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/16 |
| V3-DRE-005 | 연쇄 효과 분석 | P1 | V3-DRE-AC05 | P1-TV-GAME, P1-TV-LINK | COM-X04, HB-005 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/17 |
| V3-DRE-006 | 교차 모드 관계 분석 | P0 | V3-DRE-AC06 | P1-TV-SOURCE | COM-X03, COM-X04 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/18 |
| V3-DRE-007 | 조건부 관계 분석 | P1 | V3-DRE-AC07 | P1-TV-GAME | COM-X04, HB-005 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/19 |
| V3-DRE-008 | 변경 영향 범위 분석 | P0 | V3-DRE-AC08, V3-DRE-AC16 | P1-TV-GAME, P1-TV-LINK, P1-TV-SOURCE | MB-20, CSET-010 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/20 |
| V3-DRE-009 | 관계 오류 및 순환 참조 분석 | P0 | V3-DRE-AC09, V3-DRE-AC16 | P1-TV-LINK, P1-TV-SOURCE | MB-07, CSET-010 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/21 |
| V3-DRE-010 | 관계 그래프 시각화 | P1 | V3-DRE-AC10 | P1-TV-LINK, P1-TV-UI | MB-14 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/22 |
| V3-DRE-011 | 관계 검색 및 필터 | P0 | V3-DRE-AC11 | P1-TV-SEARCH | COM-X06, VIEW-COM-003 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/23 |
| V3-DRE-012 | 관계 비교 분석 | P1 | V3-DRE-AC12 | P1-TV-LINK, P1-TV-SOURCE | CSET-015 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/24 |
| V3-DRE-013 | 가상 변경 영향 분석 | P1 | V3-DRE-AC13 | P1-TV-GAME, P1-TV-WRITE | HB-006, CSET-015 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/25 |
| V3-DRE-014 | 관계 패턴 탐색 | P2 | V3-DRE-AC14 | P1-TV-GAME | COM-X04 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/26 |
| V3-DRE-015 | 분석 결과 저장 및 연계 | P1 | V3-DRE-AC15 | P1-TV-CONFIG, P1-TV-LINK | COM-X07, COM-X12 | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/requirements/27 |
| V3-GSE-001 | 게임 시스템 분류 | P0 | V3-GSE-AC01 | P1-TV-GAME | CSET-001, CV-01 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/0 |
| V3-GSE-002 | 시스템 구성 분석 | P0 | V3-GSE-AC02 | P1-TV-GAME, P1-TV-SOURCE | COM-X04, CSET-010 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/1 |
| V3-GSE-003 | 발동 조건 분석 | P0 | V3-GSE-AC03 | P1-TV-GAME | HB-002, HB-005 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/2 |
| V3-GSE-004 | 실행 순서 분석 | P1 | V3-GSE-AC04, V3-GSE-AC17 | P1-TV-GAME | COM-X12 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/3 |
| V3-GSE-005 | 상태 전환 분석 | P1 | V3-GSE-AC05 | P1-TV-GAME | HB-005 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/4 |
| V3-GSE-006 | 시스템 상호작용 분석 | P0 | V3-GSE-AC06 | P1-TV-GAME, P1-TV-LINK | COM-X04, HB-005 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/5 |
| V3-GSE-007 | 게임 규칙 및 계산 방식 분석 | P1 | V3-GSE-AC07, V3-GSE-AC17 | P1-TV-GAME | HB-006, HV-RESULT-001 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/6 |
| V3-GSE-008 | 확률 및 무작위 처리 분석 | P1 | V3-GSE-AC08, V3-GSE-AC17 | P1-TV-GAME | AC-G07 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/7 |
| V3-GSE-009 | 시스템 적용 범위 및 제한 분석 | P0 | V3-GSE-AC09 | P1-TV-GAME | HB-002, HV-RANGE-003 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/8 |
| V3-GSE-010 | 시스템 조합 분석 | P1 | V3-GSE-AC10, V3-GSE-AC18 | P1-TV-GAME, P1-TV-RIGHTS | HB-004, HB-005 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/9 |
| V3-GSE-011 | 가상 동작 시나리오 분석 | P1 | V3-GSE-AC11, V3-GSE-AC17 | P1-TV-GAME, P1-TV-WRITE | HB-006 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/10 |
| V3-GSE-012 | 시스템 동작 비교 | P1 | V3-GSE-AC12 | P1-TV-GAME, P1-TV-SOURCE | CSET-015 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/11 |
| V3-GSE-013 | 시스템 응용 가능성 연구 | P1 | V3-GSE-AC13 | P1-TV-GAME | COM-X12 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/12 |
| V3-GSE-014 | 엔진 지원 범위 및 한계 연구 | P1 | V3-GSE-AC14, V3-GSE-AC18 | P1-TV-GAME, P1-TV-RESOURCE, P1-TV-RIGHTS | CSET-023, COM-X12 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/13 |
| V3-GSE-015 | 시스템 동작 검증 | P0 | V3-GSE-AC15, V3-GSE-AC18 | P1-TV-GAME, P1-TV-RIGHTS | AC-G15, COM-X12 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/14 |
| V3-GSE-016 | 연구 결과 저장 및 연계 | P1 | V3-GSE-AC16 | P1-TV-CONFIG, P1-TV-LINK | COM-X07, COM-X12 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/15 |
| V3-MTL-001 | 모딩 기법 등록 및 관리 | P0 | V3-MTL-AC01, V3-MTL-AC21 | V3-MTL-TV05, V3-MTL-TV09 | COM-X03 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/16 |
| V3-MTL-002 | 모딩 기법 분류 및 태그 | P0 | V3-MTL-AC02, V3-MTL-AC18 | V3-MTL-TV01, V3-MTL-TV04, V3-MTL-TV07 | CSET-008 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/17 |
| V3-MTL-003 | 구현 방식 및 동작 원리 관리 | P0 | V3-MTL-AC03 | V3-MTL-TV02, V3-MTL-TV03, V3-MTL-TV06 | COM-X04, COM-X12 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/18 |
| V3-MTL-004 | 원본 출처 및 분석 근거 관리 | P0 | V3-MTL-AC04, V3-MTL-AC17, V3-MTL-AC24, V3-MTL-AC25 | V3-MTL-TV02, V3-MTL-TV03, V3-MTL-TV09 | COM-X01, COM-X12 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/19 |
| V3-MTL-005 | 구현 사례 관리 | P1 | V3-MTL-AC05, V3-MTL-AC21 | V3-MTL-TV05, V3-MTL-TV09 | COM-X12 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/20 |
| V3-MTL-006 | 기법 후보 수집 및 검수 | P1 | V3-MTL-AC06, V3-MTL-AC19, V3-MTL-AC22 | V3-MTL-TV01 | COM-X12 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/21 |
| V3-MTL-007 | 검증 상태 및 테스트 관리 | P0 | V3-MTL-AC07, V3-MTL-AC17, V3-MTL-AC18, V3-MTL-AC19, V3-MTL-AC22, V3-MTL-AC23, V3-MTL-AC25 | V3-MTL-TV01, V3-MTL-TV02, V3-MTL-TV03, V3-MTL-TV04, V3-MTL-TV07, V3-MTL-TV09 | AC-G15 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/22 |
| V3-MTL-008 | 기법 의존성 및 관계 관리 | P1 | V3-MTL-AC08 | V3-MTL-TV04, V3-MTL-TV09 | MB-07, COM-X04 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/23 |
| V3-MTL-009 | 재사용 조건 및 제한 관리 | P0 | V3-MTL-AC09, V3-MTL-AC18, V3-MTL-AC20, V3-MTL-AC26, V3-MTL-AC28 | V3-MTL-TV04, V3-MTL-TV05, V3-MTL-TV06, V3-MTL-TV07 | CSET-023 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/24 |
| V3-MTL-010 | 기법 비교 분석 | P1 | V3-MTL-AC10 | V3-MTL-TV05 | CSET-015 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/25 |
| V3-MTL-011 | 기법 조합 가능성 연구 | P1 | V3-MTL-AC11, V3-MTL-AC23 | V3-MTL-TV04 | HB-004, MB-10 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/26 |
| V3-MTL-012 | 응용 아이디어 관리 | P1 | V3-MTL-AC12 | V3-MTL-TV05, V3-MTL-TV06 | COM-X12 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/27 |
| V3-MTL-013 | 검색·필터·즐겨찾기 | P0 | V3-MTL-AC13 | V3-MTL-TV09 | COM-X06, VIEW-COM-002 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/28 |
| V3-MTL-014 | 연구 노트 및 버전 관리 | P1 | V3-MTL-AC14, V3-MTL-AC24, V3-MTL-AC25, V3-MTL-AC27 | V3-MTL-TV08, V3-MTL-TV09, V3-MTL-TV10 | MB-13 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/29 |
| V3-MTL-015 | 기법 자료 가져오기 및 내보내기 | P1 | V3-MTL-AC15, V3-MTL-AC20, V3-MTL-AC26, V3-MTL-AC27 | V3-MTL-TV07, V3-MTL-TV08, V3-MTL-TV10 | AC-G13, IMP-001 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/30 |
| V3-MTL-016 | 분석 도구 및 제작 기능 연계 | P1 | V3-MTL-AC16, V3-MTL-AC28 | V3-MTL-TV05, V3-MTL-TV06, V3-MTL-TV07 | COM-X07, MB-19 | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/requirements/31 |
| V3-CS-001 | 가상 전투 환경 구성 | P0 | V3-CS-AC01 | V3-CS-TV01, V3-CS-TV12 | HB-001, HB-006 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/0 |
| V3-CS-002 | 영웅 파티 구성 | P0 | V3-CS-AC02 | V3-CS-TV01, V3-CS-TV03 | HV-PARTY-001, HB-009 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/1 |
| V3-CS-003 | 몬스터 파티 구성 | P0 | V3-CS-AC03 | V3-CS-TV03, V3-CS-TV09 | MON-001, MON-004 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/2 |
| V3-CS-004 | 전투 위치 및 스킬 범위 | P0 | V3-CS-AC04, V3-CS-AC23 | V3-CS-TV03 | HV-RANGE-001, HV-RANGE-002, HV-RANGE-003 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/3 |
| V3-CS-005 | 전투 능력치 계산 | P0 | V3-CS-AC05, V3-CS-AC24 | V3-CS-TV01, V3-CS-TV02 | HB-001, HB-006 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/4 |
| V3-CS-006 | 스킬 사용 및 대상 선정 | P0 | V3-CS-AC06, V3-CS-AC23 | V3-CS-TV03, V3-CS-TV04 | HB-002, HV-RANGE-003 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/5 |
| V3-CS-007 | 피해·회복 계산 | P0 | V3-CS-AC07, V3-CS-AC24 | V3-CS-TV01, V3-CS-TV02 | HV-RESULT-001, HB-006 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/6 |
| V3-CS-008 | Effect 발동 및 처리 | P0 | V3-CS-AC08, V3-CS-AC25 | V3-CS-TV04, V3-CS-TV05 | HB-005 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/7 |
| V3-CS-009 | Buff·Debuff 상태 처리 | P0 | V3-CS-AC09, V3-CS-AC25 | V3-CS-TV04, V3-CS-TV05 | HB-005, HB-006 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/8 |
| V3-CS-010 | 지속 피해 및 지속 회복 | P1 | V3-CS-AC10, V3-CS-AC25 | V3-CS-TV04, V3-CS-TV05, V3-CS-TV06 | HB-005 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/9 |
| V3-CS-011 | 턴·라운드·행동 순서 | P1 | V3-CS-AC11, V3-CS-AC26 | V3-CS-TV06, V3-CS-TV08 | AC-G07 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/10 |
| V3-CS-012 | 스트레스 및 특수 상태 | P1 | V3-CS-AC12 | V3-CS-TV07 | HB-005 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/11 |
| V3-CS-013 | 이동·소환·변신 등 특수 행동 | P1 | V3-CS-AC13, V3-CS-AC26 | V3-CS-TV06, V3-CS-TV08 | HB-005 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/12 |
| V3-CS-014 | 몬스터 AI 행동 분석 | P2 | V3-CS-AC14 | V3-CS-TV09 | MON-001 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/13 |
| V3-CS-015 | 전투 환경 및 조건 적용 | P1 | V3-CS-AC15 | V3-CS-TV01, V3-CS-TV11 | HB-001, HB-006 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/14 |
| V3-CS-016 | 확률 및 난수 처리 | P0 | V3-CS-AC16, V3-CS-AC27 | V3-CS-TV10, V3-CS-TV13, V3-CS-TV14 | AC-G07 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/15 |
| V3-CS-017 | 시뮬레이션 실행 모드 | P0 | V3-CS-AC17 | V3-CS-TV06, V3-CS-TV12, V3-CS-TV13 | HB-006, HV-RESULT-001 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/16 |
| V3-CS-018 | 반복 전투 및 통계 분석 | P1 | V3-CS-AC18, V3-CS-AC27 | V3-CS-TV10, V3-CS-TV13, V3-CS-TV14 | AC-G15 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/17 |
| V3-CS-019 | 전투 기록 및 실행 추적 | P0 | V3-CS-AC19, V3-CS-AC28 | V3-CS-TV04, V3-CS-TV06, V3-CS-TV11, V3-CS-TV12, V3-CS-TV14 | COM-X12 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/18 |
| V3-CS-020 | 전투 시나리오 및 결과 비교 | P1 | V3-CS-AC20 | V3-CS-TV12, V3-CS-TV14 | CSET-015 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/19 |
| V3-CS-021 | 실제 게임 동작 일치 검증 | P0 | V3-CS-AC21, V3-CS-AC28 | V3-CS-TV11, V3-CS-TV12 | AC-G15 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/20 |
| V3-CS-022 | 시나리오 저장 및 분석 연계 | P1 | V3-CS-AC22 | V3-CS-TV14 | HV-RESULT-002, COM-X07 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/21 |
| V3-BA-001 | 분석 대상 및 범위 설정 | P0 | V3-BA-AC01 | V3-BA-TV01 | COM-X06 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/22 |
| V3-BA-002 | 분석 기준 및 지표 설정 | P0 | V3-BA-AC02, V3-BA-AC23 | V3-BA-TV01, V3-BA-TV02 | AC-G15 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/23 |
| V3-BA-003 | 능력치 종합 분석 | P0 | V3-BA-AC03 | V3-BA-TV03 | HB-001, HB-006 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/24 |
| V3-BA-004 | 영웅 밸런스 분석 | P0 | V3-BA-AC04, V3-BA-AC23 | V3-BA-TV01, V3-BA-TV02, V3-BA-TV03 | HB-006 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/25 |
| V3-BA-005 | 스킬 효율 분석 | P0 | V3-BA-AC05, V3-BA-AC24 | V3-BA-TV03 | HB-002, HV-RESULT-001 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/26 |
| V3-BA-006 | Effect·Buff 효율 분석 | P1 | V3-BA-AC06, V3-BA-AC24 | V3-BA-TV03, V3-BA-TV04 | HB-005 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/27 |
| V3-BA-007 | 장신구 밸런스 분석 | P0 | V3-BA-AC07, V3-BA-AC25 | V3-BA-TV04, V3-BA-TV06 | HB-003, HB-004 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/28 |
| V3-BA-008 | 기벽·질병 밸런스 분석 | P1 | V3-BA-AC08, V3-BA-AC25 | V3-BA-TV04, V3-BA-TV06 | HB-005 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/29 |
| V3-BA-009 | 몬스터 위협도 분석 | P1 | V3-BA-AC09, V3-BA-AC26 | V3-BA-TV05, V3-BA-TV07 | MON-001 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/30 |
| V3-BA-010 | 파티 조합 및 시너지 분석 | P1 | V3-BA-AC10, V3-BA-AC25 | V3-BA-TV04, V3-BA-TV06 | HV-PARTY-001, HB-004 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/31 |
| V3-BA-011 | 던전 및 인카운터 난이도 분석 | P1 | V3-BA-AC11, V3-BA-AC26 | V3-BA-TV05, V3-BA-TV07 | MON-004, DUN-001 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/32 |
| V3-BA-012 | 아이템·골동품·보상 분석 | P1 | V3-BA-AC12, V3-BA-AC27 | V3-BA-TV08, V3-BA-TV09 | CUR-001, CV-01 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/33 |
| V3-BA-013 | 성장 및 난이도 곡선 분석 | P1 | V3-BA-AC13, V3-BA-AC27 | V3-BA-TV08, V3-BA-TV09 | HB-001 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/34 |
| V3-BA-014 | 조건별 성능 분석 | P0 | V3-BA-AC14 | V3-BA-TV01, V3-BA-TV02 | HB-006 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/35 |
| V3-BA-015 | 원본·모드·변경 전후 비교 | P0 | V3-BA-AC15 | V3-BA-TV12 | CSET-015 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/36 |
| V3-BA-016 | 이상치 및 불균형 탐색 | P1 | V3-BA-AC16, V3-BA-AC28 | V3-BA-TV10, V3-BA-TV11 | AC-G15 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/37 |
| V3-BA-017 | 민감도 분석 | P1 | V3-BA-AC17, V3-BA-AC28 | V3-BA-TV10, V3-BA-TV11 | HB-006 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/38 |
| V3-BA-018 | 가상 밸런스 조정 | P1 | V3-BA-AC18, V3-BA-AC29 | V3-BA-TV12, V3-BA-TV13 | HB-006 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/39 |
| V3-BA-019 | 밸런스 조정 제안 | P2 | V3-BA-AC19, V3-BA-AC29 | V3-BA-TV12, V3-BA-TV13 | CSET-005 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/40 |
| V3-BA-020 | 분석 프로필 및 기준선 관리 | P0 | V3-BA-AC20, V3-BA-AC30 | V3-BA-TV01, V3-BA-TV12, V3-BA-TV14 | AC-G15 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/41 |
| V3-BA-021 | 분석 결과 신뢰성 관리 | P0 | V3-BA-AC21, V3-BA-AC30 | V3-BA-TV12, V3-BA-TV14 | AC-G15, COM-X12 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/42 |
| V3-BA-022 | 분석 결과 저장 및 기능 연계 | P1 | V3-BA-AC22 | V3-BA-TV12 | COM-X07, RPT-18 | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/requirements/43 |
| V3-AMM-001 | 모드 자동 분류 | P1 | V3-AMM-AC01, V3-AMM-AC25 | V3-AMM-TV01, V3-AMM-TV02 | MOD-001 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/0 |
| V3-AMM-002 | 고급 중복 모드 탐색 | P1 | V3-AMM-AC02, V3-AMM-AC25 | V3-AMM-TV01, V3-AMM-TV02 | MOD-005 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/1 |
| V3-AMM-003 | 모드 의존성 자동 분석 | P0 | V3-AMM-AC03, V3-AMM-AC26 | V3-AMM-TV03, V3-AMM-TV09 | MB-07 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/2 |
| V3-AMM-004 | 고급 충돌 분석 | P0 | V3-AMM-AC04, V3-AMM-AC27 | V3-AMM-TV04, V3-AMM-TV05, V3-AMM-TV06, V3-AMM-TV07 | MOD-005, MB-10 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/3 |
| V3-AMM-005 | 게임 동작 호환성 분석 | P1 | V3-AMM-AC05, V3-AMM-AC27 | V3-AMM-TV04, V3-AMM-TV05, V3-AMM-TV06, V3-AMM-TV07 | MOD-005 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/4 |
| V3-AMM-006 | 복합 모드 충돌 분석 | P1 | V3-AMM-AC06, V3-AMM-AC27 | V3-AMM-TV04, V3-AMM-TV05, V3-AMM-TV06, V3-AMM-TV07 | MB-10 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/5 |
| V3-AMM-007 | 실제 로드 순서 및 적용 결과 분석 | P0 | V3-AMM-AC07, V3-AMM-AC28 | V3-AMM-TV08, V3-AMM-TV09 | MOD-004, MINT-005 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/6 |
| V3-AMM-008 | 로드 순서 제약조건 관리 | P0 | V3-AMM-AC08, V3-AMM-AC26 | V3-AMM-TV03, V3-AMM-TV08, V3-AMM-TV09 | MB-11, MINT-009 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/7 |
| V3-AMM-009 | 로드 순서 자동 최적화 | P1 | V3-AMM-AC09, V3-AMM-AC28 | V3-AMM-TV08, V3-AMM-TV09 | MOD-004, MB-11 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/8 |
| V3-AMM-010 | 사용자 지정 순서 규칙 관리 | P0 | V3-AMM-AC10, V3-AMM-AC26 | V3-AMM-TV03, V3-AMM-TV09 | MOD-004, MB-11 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/9 |
| V3-AMM-011 | 호환 패치 필요성 분석 | P1 | V3-AMM-AC11, V3-AMM-AC29 | V3-AMM-TV10, V3-AMM-TV16 | MB-09, MB-10 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/10 |
| V3-AMM-012 | 기존 호환 패치 탐색 및 검증 | P1 | V3-AMM-AC12, V3-AMM-AC29 | V3-AMM-TV10, V3-AMM-TV16 | MB-09 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/11 |
| V3-AMM-013 | 호환 패치 제작 후보 생성 | P2 | V3-AMM-AC13, V3-AMM-AC29 | V3-AMM-TV10, V3-AMM-TV16 | MB-09 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/12 |
| V3-AMM-014 | 모드 프로필 호환성 검사 | P0 | V3-AMM-AC14, V3-AMM-AC30 | V3-AMM-TV03, V3-AMM-TV08, V3-AMM-TV09, V3-AMM-TV14 | MINT-007, MINT-009 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/13 |
| V3-AMM-015 | 모드 프로필 최적화 | P1 | V3-AMM-AC15, V3-AMM-AC30 | V3-AMM-TV09, V3-AMM-TV14 | MINT-007, MB-11 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/14 |
| V3-AMM-016 | 모드 업데이트 영향 분석 | P0 | V3-AMM-AC16, V3-AMM-AC33 | V3-AMM-TV15 | W-17, MB-20 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/15 |
| V3-AMM-017 | 공식 모드 매니저 양방향 동기화 | P1 | V3-AMM-AC17, V3-AMM-AC31, V3-AMM-AC32 | V3-AMM-TV11, V3-AMM-TV12, V3-AMM-TV13 | MINT-004, MINT-005, MINT-006 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/16 |
| V3-AMM-018 | 동기화 충돌 및 복구 관리 | P0 | V3-AMM-AC18, V3-AMM-AC31, V3-AMM-AC32 | V3-AMM-TV11, V3-AMM-TV12, V3-AMM-TV13 | MINT-008, MINT-009, W-10 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/17 |
| V3-AMM-019 | 모드 환경 가상 구성 및 검증 | P1 | V3-AMM-AC19, V3-AMM-AC30 | V3-AMM-TV04, V3-AMM-TV08, V3-AMM-TV09, V3-AMM-TV10, V3-AMM-TV14 | MB-02, MB-18 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/18 |
| V3-AMM-020 | 모드 호환성 지식 관리 | P1 | V3-AMM-AC20 | V3-AMM-TV06, V3-AMM-TV10 | MB-09, COM-X12 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/19 |
| V3-AMM-021 | 모드 환경 상태 및 위험 분석 | P1 | V3-AMM-AC21 | V3-AMM-TV03, V3-AMM-TV07 | MB-15 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/20 |
| V3-AMM-022 | 자동 재검사 및 변경 감지 | P1 | V3-AMM-AC22, V3-AMM-AC33 | V3-AMM-TV15 | W-17, COM-X11 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/21 |
| V3-AMM-023 | 분석 이력 및 근거 관리 | P0 | V3-AMM-AC23, V3-AMM-AC34 | V3-AMM-TV15, V3-AMM-TV16 | MB-13, COM-X12 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/22 |
| V3-AMM-024 | 분석 결과 저장 및 기능 연계 | P1 | V3-AMM-AC24, V3-AMM-AC34 | V3-AMM-TV10, V3-AMM-TV12, V3-AMM-TV15, V3-AMM-TV16 | MB-19, COM-X07 | INV-FIX-06-12_V3_AMM_Review_Revision.json/requirements/23 |
| V3-BAA-001 | 대규모 작업 대상 설정 | P0 | V3-BAA-AC01, V3-BAA-AC27 | V3-BAA-TV01 | CSET-005, COM-X06 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/0 |
| V3-BAA-002 | 조건 기반 대상 선택 | P0 | V3-BAA-AC02, V3-BAA-AC27 | V3-BAA-TV01 | COM-X06, CSET-001 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/1 |
| V3-BAA-003 | 조정 규칙 생성 및 관리 | P0 | V3-BAA-AC03, V3-BAA-AC28 | V3-BAA-TV02, V3-BAA-TV03 | CSET-005 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/2 |
| V3-BAA-004 | 수치 및 계산식 기반 조정 | P0 | V3-BAA-AC04, V3-BAA-AC28 | V3-BAA-TV02, V3-BAA-TV03 | CSET-005 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/3 |
| V3-BAA-005 | 확률 및 가중치 조정 | P1 | V3-BAA-AC05, V3-BAA-AC29 | V3-BAA-TV04, V3-BAA-TV05 | CSET-005 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/4 |
| V3-BAA-006 | 성장 및 난이도 조정 | P1 | V3-BAA-AC06 | V3-BAA-TV05 | HB-001, CSET-005 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/5 |
| V3-BAA-007 | 경제 및 보상 조정 | P1 | V3-BAA-AC07, V3-BAA-AC29 | V3-BAA-TV04, V3-BAA-TV05 | CSET-005, CSET-013 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/6 |
| V3-BAA-008 | Effect·Buff 일괄 조정 | P1 | V3-BAA-AC08, V3-BAA-AC30 | V3-BAA-TV06, V3-BAA-TV07 | CSET-005, HB-005 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/7 |
| V3-BAA-009 | 참조 및 ID 변경 | P0 | V3-BAA-AC09, V3-BAA-AC30 | V3-BAA-TV06, V3-BAA-TV07 | CSET-009, CSET-010 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/8 |
| V3-BAA-010 | 문자열 및 대사 일괄 조정 | P1 | V3-BAA-AC10, V3-BAA-AC31 | V3-BAA-TV08, V3-BAA-TV09 | LOC-023 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/9 |
| V3-BAA-011 | 리소스 일괄 관리 | P1 | V3-BAA-AC11, V3-BAA-AC31 | V3-BAA-TV08, V3-BAA-TV09 | CSET-012 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/10 |
| V3-BAA-012 | 콘텐츠 일괄 생성 및 변형 | P1 | V3-BAA-AC12, V3-BAA-AC32 | V3-BAA-TV10 | CSET-002, CSET-003, CSET-004 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/11 |
| V3-BAA-013 | 분석 기반 자동 조정 제안 | P2 | V3-BAA-AC13, V3-BAA-AC33 | V3-BAA-TV11, V3-BAA-TV13 | CSET-015 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/12 |
| V3-BAA-014 | 오버홀 제작 지원 | P1 | V3-BAA-AC14, V3-BAA-AC32 | V3-BAA-TV10, V3-BAA-TV12 | MB-02, MB-17 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/13 |
| V3-BAA-015 | 복합 작업 Workflow | P1 | V3-BAA-AC15, V3-BAA-AC34 | V3-BAA-TV12 | MB-07, W-08 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/14 |
| V3-BAA-016 | 조건부 작업 실행 | P1 | V3-BAA-AC16, V3-BAA-AC34 | V3-BAA-TV12 | CSET-017 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/15 |
| V3-BAA-017 | 작업 프리셋 및 템플릿 | P0 | V3-BAA-AC17, V3-BAA-AC35 | V3-BAA-TV12, V3-BAA-TV18 | CSET-004 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/16 |
| V3-BAA-018 | 가상 실행 및 변경 미리보기 | P0 | V3-BAA-AC18, V3-BAA-AC33, V3-BAA-AC36 | V3-BAA-TV11, V3-BAA-TV13 | CSET-015 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/17 |
| V3-BAA-019 | 변경 영향 및 충돌 검사 | P0 | V3-BAA-AC19, V3-BAA-AC36 | V3-BAA-TV07, V3-BAA-TV13 | MB-10, MB-20 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/18 |
| V3-BAA-020 | 작업 승인 및 적용 | P0 | V3-BAA-AC20, V3-BAA-AC37 | V3-BAA-TV14, V3-BAA-TV18 | W-08, W-11, COM-X09 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/19 |
| V3-BAA-021 | 작업 대기열 및 진행 관리 | P0 | V3-BAA-AC21, V3-BAA-AC38 | V3-BAA-TV15, V3-BAA-TV16 | AC-G06 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/20 |
| V3-BAA-022 | 실패 처리 및 작업 복구 | P0 | V3-BAA-AC22, V3-BAA-AC38 | V3-BAA-TV15, V3-BAA-TV16 | W-09, W-10, W-12, W-14, W-16 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/21 |
| V3-BAA-023 | 변경 이력 및 Revision 관리 | P0 | V3-BAA-AC23, V3-BAA-AC39 | V3-BAA-TV17 | MB-13, W-14, W-16 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/22 |
| V3-BAA-024 | 반복 작업 자동화 | P1 | V3-BAA-AC24, V3-BAA-AC35 | V3-BAA-TV12, V3-BAA-TV18 | W-08 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/23 |
| V3-BAA-025 | 자동화 권한 및 안전 관리 | P0 | V3-BAA-AC25, V3-BAA-AC37, V3-BAA-AC40 | V3-BAA-TV14, V3-BAA-TV18 | COM-X09, COM-X10 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/24 |
| V3-BAA-026 | 작업 결과 저장 및 기능 연계 | P1 | V3-BAA-AC26, V3-BAA-AC40 | V3-BAA-TV16, V3-BAA-TV17, V3-BAA-TV18 | MB-01, MB-19 | INV-FIX-06-12_V3_BAA_Review_Revision.json/requirements/25 |
| V3-AL-001 | 번역 문맥 분석 | P0 | V3-AL-AC01, V3-AL-AC27 | V3-AL-TV01, V3-AL-TV02, V3-AL-TV03 | LOC-025 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/0 |
| V3-AL-002 | 콘텐츠 관계 기반 번역 | P0 | V3-AL-AC02, V3-AL-AC27 | V3-AL-TV01, V3-AL-TV02, V3-AL-TV03 | LOC-025, LOC-026 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/1 |
| V3-AL-003 | 세계관 및 설정 자료 관리 | P1 | V3-AL-AC03, V3-AL-AC28 | V3-AL-TV04, V3-AL-TV18 | LOC-015 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/2 |
| V3-AL-004 | 캐릭터 번역 프로필 | P1 | V3-AL-AC04, V3-AL-AC28 | V3-AL-TV04, V3-AL-TV18 | LOC-007 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/3 |
| V3-AL-005 | 대사 발동 상황 분석 | P1 | V3-AL-AC05, V3-AL-AC27 | V3-AL-TV01, V3-AL-TV02, V3-AL-TV03 | LOC-025 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/4 |
| V3-AL-006 | 고급 단어장 관리 | P0 | V3-AL-AC06, V3-AL-AC29 | V3-AL-TV06, V3-AL-TV07 | LOC-007 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/5 |
| V3-AL-007 | 고급 어투집 관리 | P1 | V3-AL-AC07, V3-AL-AC29 | V3-AL-TV04, V3-AL-TV07 | LOC-007 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/6 |
| V3-AL-008 | 고급 번역 메모리 | P0 | V3-AL-AC08, V3-AL-AC30 | V3-AL-TV06, V3-AL-TV07 | LOC-012 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/7 |
| V3-AL-009 | 번역 규칙 및 우선순위 관리 | P0 | V3-AL-AC09, V3-AL-AC29 | V3-AL-TV07 | LOC-007, LOC-012 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/8 |
| V3-AL-010 | 번역 자료 자동 추출 | P1 | V3-AL-AC10, V3-AL-AC31 | V3-AL-TV05 | LOC-007, LOC-021 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/9 |
| V3-AL-011 | 용어 관계 및 의미 분석 | P1 | V3-AL-AC11, V3-AL-AC31 | V3-AL-TV03, V3-AL-TV05 | LOC-024, LOC-025 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/10 |
| V3-AL-012 | 모드 간 번역 통합 | P1 | V3-AL-AC12, V3-AL-AC32 | V3-AL-TV08, V3-AL-TV09, V3-AL-TV16 | LOC-011 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/11 |
| V3-AL-013 | 버전 변경 및 번역 계승 분석 | P0 | V3-AL-AC13, V3-AL-AC32, V3-AL-AC33 | V3-AL-TV08, V3-AL-TV09, V3-AL-TV11, V3-AL-TV16 | LOC-011, LOC-016 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/12 |
| V3-AL-014 | 번역 후보 자동 추천 | P1 | V3-AL-AC14, V3-AL-AC30 | V3-AL-TV06, V3-AL-TV07 | LOC-004, LOC-012 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/13 |
| V3-AL-015 | AI 번역 문맥 자료 구성 | P1 | V3-AL-AC15, V3-AL-AC34, V3-AL-AC41 | V3-AL-TV13, V3-AL-TV18 | LOC-008, LOC-027 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/14 |
| V3-AL-016 | 대규모 AI 번역 작업 관리 | P1 | V3-AL-AC16, V3-AL-AC34, V3-AL-AC35 | V3-AL-TV13, V3-AL-TV14, V3-AL-TV18 | LOC-008 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/15 |
| V3-AL-017 | 복합 번역 Workflow | P1 | V3-AL-AC17, V3-AL-AC35 | V3-AL-TV13, V3-AL-TV14 | LOC-008, LOC-013 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/16 |
| V3-AL-018 | 번역 품질 분석 | P1 | V3-AL-AC18, V3-AL-AC36 | V3-AL-TV11, V3-AL-TV17 | LOC-009, LOC-022 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/17 |
| V3-AL-019 | 번역 일관성 및 충돌 검사 | P0 | V3-AL-AC19, V3-AL-AC36 | V3-AL-TV07, V3-AL-TV11, V3-AL-TV16, V3-AL-TV17 | LOC-022, LOC-023 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/18 |
| V3-AL-020 | 블루 코드 원인 추적 | P0 | V3-AL-AC20, V3-AL-AC37 | V3-AL-TV08, V3-AL-TV10, V3-AL-TV12 | LOC-009, LOC-019, LOC-020 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/19 |
| V3-AL-021 | 번역 검수 및 승인 관리 | P0 | V3-AL-AC21, V3-AL-AC33, V3-AL-AC38 | V3-AL-TV07, V3-AL-TV09, V3-AL-TV11, V3-AL-TV13 | LOC-009, LOC-013 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/20 |
| V3-AL-022 | 다국어 교차 참조 분석 | P1 | V3-AL-AC22, V3-AL-AC39 | V3-AL-TV16 | LOC-001, LOC-011 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/21 |
| V3-AL-023 | 번역 자료 버전 및 이력 관리 | P0 | V3-AL-AC23, V3-AL-AC40 | V3-AL-TV15 | LOC-015, LOC-016, LOC-017 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/22 |
| V3-AL-024 | 번역 프로젝트 및 프로필 관리 | P1 | V3-AL-AC24, V3-AL-AC40 | V3-AL-TV15 | LOC-007, LOC-013 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/23 |
| V3-AL-025 | 번역 지식 관계 시각화 | P2 | V3-AL-AC25, V3-AL-AC41 | V3-AL-TV03, V3-AL-TV16, V3-AL-TV18 | MB-14, LOC-025 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/24 |
| V3-AL-026 | 번역 결과 저장 및 기능 연계 | P0 | V3-AL-AC26, V3-AL-AC38, V3-AL-AC42 | V3-AL-TV10, V3-AL-TV11, V3-AL-TV13, V3-AL-TV15 | LOC-013, LOC-026 | INV-FIX-06-12_V3_AL_Review_Revision.json/requirements/25 |
| V3-PH-001 | 플레이 데이터 소스 관리 | P0 | V3-PH-AC01, V3-PH-AC27 | V3-PH-TV01, V3-PH-TV02, V3-PH-TV13 | RPT-01 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/0 |
| V3-PH-002 | 캠페인 및 프로필 식별 | P0 | V3-PH-AC02, V3-PH-AC27 | V3-PH-TV01, V3-PH-TV02, V3-PH-TV13 | RPT-01, HB-009 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/1 |
| V3-PH-003 | 플레이 이력 관리 | P0 | V3-PH-AC03, V3-PH-AC28 | V3-PH-TV03, V3-PH-TV04, V3-PH-TV14 | RPT-09, RPT-12 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/2 |
| V3-PH-004 | 플레이 시점별 데이터 비교 | P0 | V3-PH-AC04, V3-PH-AC28 | V3-PH-TV03, V3-PH-TV04 | RPT-17 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/3 |
| V3-PH-005 | 캠페인 진행 분석 | P0 | V3-PH-AC05 | V3-PH-TV03, V3-PH-TV04 | RPT-02, RPT-12 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/4 |
| V3-PH-006 | 영웅 성장 및 육성 분석 | P1 | V3-PH-AC06, V3-PH-AC29 | V3-PH-TV05 | RPT-05, RPT-07 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/5 |
| V3-PH-007 | 영웅 생존 및 이탈 분석 | P1 | V3-PH-AC07, V3-PH-AC29 | V3-PH-TV05 | RPT-05, RPT-13 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/6 |
| V3-PH-008 | 영웅 활용도 분석 | P1 | V3-PH-AC08, V3-PH-AC29 | V3-PH-TV05 | RPT-06 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/7 |
| V3-PH-009 | 파티 구성 및 성과 분석 | P1 | V3-PH-AC09, V3-PH-AC30 | V3-PH-TV06, V3-PH-TV07 | RPT-10 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/8 |
| V3-PH-010 | 던전 및 원정 분석 | P1 | V3-PH-AC10, V3-PH-AC30 | V3-PH-TV06, V3-PH-TV07 | RPT-09, RPT-11 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/9 |
| V3-PH-011 | 몬스터 및 보스 조우 분석 | P1 | V3-PH-AC11, V3-PH-AC30 | V3-PH-TV06, V3-PH-TV07 | RPT-11 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/10 |
| V3-PH-012 | 전투 결과 분석 | P1 | V3-PH-AC12, V3-PH-AC30 | V3-PH-TV06, V3-PH-TV07 | RPT-09 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/11 |
| V3-PH-013 | 마을 발전 분석 | P1 | V3-PH-AC13, V3-PH-AC31 | V3-PH-TV08 | RPT-03, RPT-04 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/12 |
| V3-PH-014 | 경제 및 자원 분석 | P1 | V3-PH-AC14, V3-PH-AC31 | V3-PH-TV08 | RPT-14 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/13 |
| V3-PH-015 | 아이템 및 장신구 분석 | P1 | V3-PH-AC15, V3-PH-AC31 | V3-PH-TV08 | RPT-15 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/14 |
| V3-PH-016 | 기벽·질병·스트레스 분석 | P1 | V3-PH-AC16 | V3-PH-TV05 | RPT-08 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/15 |
| V3-PH-017 | 모드 환경별 플레이 분석 | P1 | V3-PH-AC17, V3-PH-AC32 | V3-PH-TV09 | RPT-16 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/16 |
| V3-PH-018 | 챌린지 진행 및 규칙 분석 | P1 | V3-PH-AC18, V3-PH-AC33 | V3-PH-TV10 | RPT-19, RPT-20, RPT-21, RPT-22, RPT-23, RPT-24, RPT-25, RPT-26 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/17 |
| V3-PH-019 | 실제 플레이와 시뮬레이션 비교 | P1 | V3-PH-AC19, V3-PH-AC34 | V3-PH-TV11, V3-PH-TV12 | HV-RESULT-001, RPT-09 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/18 |
| V3-PH-020 | 플레이 추세 및 통계 분석 | P1 | V3-PH-AC20, V3-PH-AC34, V3-PH-AC35 | V3-PH-TV11, V3-PH-TV12, V3-PH-TV16 | RPT-12, RPT-17 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/19 |
| V3-PH-021 | 위험 요소 및 이상치 탐색 | P2 | V3-PH-AC21, V3-PH-AC35 | V3-PH-TV12, V3-PH-TV16 | RPT-02 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/20 |
| V3-PH-022 | 사용자 정의 분석 지표 | P1 | V3-PH-AC22, V3-PH-AC35 | V3-PH-TV12, V3-PH-TV16 | AC-G15 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/21 |
| V3-PH-023 | 분석 대시보드 구성 | P1 | V3-PH-AC23, V3-PH-AC38 | V3-PH-TV12, V3-PH-TV18 | RPT-02 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/22 |
| V3-PH-024 | 통합 리포트 분석 | P0 | V3-PH-AC24, V3-PH-AC38 | V3-PH-TV18 | RPT-18 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/23 |
| V3-PH-025 | 플레이 기록 및 수집 정책 | P0 | V3-PH-AC25, V3-PH-AC36, V3-PH-AC37 | V3-PH-TV13, V3-PH-TV14, V3-PH-TV17 | RPT-01, RPT-17 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/24 |
| V3-PH-026 | 분석 이력·프로필·출력 연계 | P0 | V3-PH-AC26, V3-PH-AC37, V3-PH-AC38 | V3-PH-TV17, V3-PH-TV18 | RPT-18, RPT-26 | INV-FIX-06-12_V3_PH_Review_Revision.json/requirements/25 |
| V3-PERF-001 | 성능 측정 환경 관리 | P0 | V3-PERF-AC01, V3-PERF-AC02 | V3-PERF-TV01 | AC-G15 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/0 |
| V3-PERF-002 | 시스템 리소스 사용량 분석 | P0 | V3-PERF-AC03, V3-PERF-AC04 | V3-PERF-TV01, V3-PERF-TV02 | AC-G15 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/1 |
| V3-PERF-003 | 프로그램 실행 및 초기화 분석 | P1 | V3-PERF-AC05 | V3-PERF-TV03 | AC-G06 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/2 |
| V3-PERF-004 | 데이터 소스 탐색 성능 분석 | P0 | V3-PERF-AC06 | V3-PERF-TV04 | COM-X01 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/3 |
| V3-PERF-005 | Parser 성능 분석 | P0 | V3-PERF-AC07, V3-PERF-AC08 | V3-PERF-TV05 | COM-X02 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/4 |
| V3-PERF-006 | Index 성능 분석 | P0 | V3-PERF-AC09, V3-PERF-AC10 | V3-PERF-TV06 | COM-X11 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/5 |
| V3-PERF-007 | 검색 및 필터 성능 분석 | P0 | V3-PERF-AC11, V3-PERF-AC12 | V3-PERF-TV07 | COM-X06, VIEW-COM-003 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/6 |
| V3-PERF-008 | Cache 관리 및 효율 분석 | P0 | V3-PERF-AC13, V3-PERF-AC14, V3-PERF-AC15 | V3-PERF-TV08 | COM-X11 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/7 |
| V3-PERF-009 | 메모리 사용량 최적화 | P0 | V3-PERF-AC16 | V3-PERF-TV09 | AC-G15 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/8 |
| V3-PERF-010 | UI 렌더링 및 응답성 분석 | P1 | V3-PERF-AC17 | V3-PERF-TV10 | AC-G06 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/9 |
| V3-PERF-011 | 이미지·애니메이션·FX 성능 분석 | P1 | V3-PERF-AC18, V3-PERF-AC19 | V3-PERF-TV11 | SM-001, AC-G07 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/10 |
| V3-PERF-012 | 대규모 데이터 처리 최적화 | P0 | V3-PERF-AC20, V3-PERF-AC21 | V3-PERF-TV12 | COM-X02, COM-X11 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/11 |
| V3-PERF-013 | 작업 스케줄링 및 리소스 관리 | P1 | V3-PERF-AC21, V3-PERF-AC22 | V3-PERF-TV12 | AC-G06 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/12 |
| V3-PERF-014 | 분석 도구별 성능 측정 | P1 | V3-PERF-AC23 | V3-PERF-TV12 | AC-G15 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/13 |
| V3-PERF-015 | 모드 용량 및 리소스 분석 | P1 | V3-PERF-AC24 | V3-PERF-TV13 | MOD-001, CSET-012 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/14 |
| V3-PERF-016 | 중복·미사용 후보 리소스 탐색 | P1 | V3-PERF-AC25, V3-PERF-AC26 | V3-PERF-TV13 | MOD-005, CSET-012 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/15 |
| V3-PERF-017 | 모드 구조 및 복잡도 분석 | P1 | V3-PERF-AC27 | V3-PERF-TV15 | COM-X04 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/16 |
| V3-PERF-018 | 실제 게임 성능 분석 | P2 | V3-PERF-AC28 | V3-PERF-TV14, V3-PERF-TV15 | AC-G15 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/17 |
| V3-PERF-019 | 성능 병목 및 이상 탐지 | P1 | V3-PERF-AC29 | V3-PERF-TV15, V3-PERF-TV16 | AC-G15 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/18 |
| V3-PERF-020 | 최적화 제안 및 영향 분석 | P1 | V3-PERF-AC30, V3-PERF-AC35 | V3-PERF-TV15, V3-PERF-TV16, V3-PERF-TV17, V3-PERF-TV18 | CSET-015, MB-20 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/19 |
| V3-PERF-021 | 성능 벤치마크 및 비교 | P0 | V3-PERF-AC31, V3-PERF-AC32 | V3-PERF-TV16, V3-PERF-TV17 | CSET-015, AC-G15 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/20 |
| V3-PERF-022 | 성능 회귀 검증 | P0 | V3-PERF-AC32, V3-PERF-AC33, V3-PERF-AC35 | V3-PERF-TV16, V3-PERF-TV17, V3-PERF-TV18 | AC-G15, MB-20 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/21 |
| V3-PERF-023 | 성능 프로필 및 설정 관리 | P1 | V3-PERF-AC34, V3-PERF-AC35 | V3-PERF-TV17, V3-PERF-TV18 | CFG-01 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/22 |
| V3-PERF-024 | 성능 분석 리포트 및 이력 | P1 | V3-PERF-AC36 | V3-PERF-TV18 | RPT-18, AC-G13 | INV-FIX-06-12_V3_PERF_Review_Revision.json/requirements/23 |
| V3-NAV-001 | 기존 메뉴 및 식별자 계승 | P0 | V3-NAV-AC01, V3-NAV-AC02 | V3-NAV-TV01 | COM-X07, FAV-001 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/0 |
| V3-NAV-002 | V3 신규 대분류 및 소분류 구성 | P0 | V3-NAV-AC03, V3-NAV-AC04 | V3-NAV-TV02 | S-01 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/1 |
| V3-NAV-003 | 기존 도구 메뉴 확장 | P0 | V3-NAV-AC03, V3-NAV-AC05 | V3-NAV-TV02 | S-01 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/2 |
| V3-NAV-004 | 메뉴·탭·패널 구분 | P0 | V3-NAV-AC06, V3-NAV-AC07 | V3-NAV-TV02, V3-NAV-TV03 | COM-X07 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/3 |
| V3-NAV-005 | 공통 UI 컴포넌트 재사용 | P0 | V3-NAV-AC08, V3-NAV-AC09 | V3-NAV-TV07 | NAV-005, COM-X06 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/4 |
| V3-NAV-006 | 기능별 책임 및 소유권 관리 | P0 | V3-NAV-AC10 | V3-NAV-TV07 | CSET-024, MB-19 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/5 |
| V3-NAV-007 | 공통 기능 중복 방지 | P0 | V3-NAV-AC11 | V3-NAV-TV07 | NAV-005, CSET-024 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/6 |
| V3-NAV-008 | 기능 간 직접 이동 | P1 | V3-NAV-AC12, V3-NAV-AC13 | V3-NAV-TV01, V3-NAV-TV04 | NAV-001, NAV-002, NAV-006 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/7 |
| V3-NAV-009 | 화면 및 작업 문맥 유지 | P0 | V3-NAV-AC14, V3-NAV-AC15, V3-NAV-AC16 | V3-NAV-TV04, V3-NAV-TV06 | NAV-004, W-19, COM-X07 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/8 |
| V3-NAV-010 | 분석 결과 및 대상 전달 | P0 | V3-NAV-AC17, V3-NAV-AC18 | V3-NAV-TV04, V3-NAV-TV05 | NAV-002, COM-X03, COM-X12 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/9 |
| V3-NAV-011 | 읽기·분석·편집 모드 구분 | P0 | V3-NAV-AC19, V3-NAV-AC20 | V3-NAV-TV06 | W-02, COM-X09 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/10 |
| V3-NAV-012 | 공통 작업 상태 및 알림 연계 | P1 | V3-NAV-AC21 | V3-NAV-TV09 | AC-G06 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/11 |
| V3-NAV-013 | 메뉴 설정 및 사용자 데이터 호환 | P0 | V3-NAV-AC02, V3-NAV-AC22, V3-NAV-AC23 | V3-NAV-TV01, V3-NAV-TV08 | FAV-001, COM-X07, W-26 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/12 |
| V3-NAV-014 | 미지원 및 미확정 기능 표시 | P0 | V3-NAV-AC24 | V3-NAV-TV09 | NAV-003, COM-X08 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/13 |
| V3-NAV-015 | 버전별 메뉴 및 확장 관리 | P1 | V3-NAV-AC25 | V3-NAV-TV10 | NAV-003, COM-X07 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/14 |
| V3-NAV-016 | 메뉴·기능·요구사항 추적 관리 | P0 | V3-NAV-AC26 | V3-NAV-TV10 | AC-G15 | INV-FIX-06-12_V3_NAV_Review_Revision.json/requirements/15 |

## AC trace (359 rows)
| AC | REQ | Active TV | Conditional TV | Context TV | Deferred TV | Parent gate | Source pointer | Execution |
|---|---|---|---|---|---|---|---|---|
| V3-COM-AC01 | V3-COM-01 |  |  |  |  | P1-TV-SOURCE | INV-FIX-04-05_V3_COM_Review_Revision.json/acceptance_criteria/0 | NOT_RUN |
| V3-COM-AC02 | V3-COM-02 |  |  |  |  | P1-TV-SEARCH, P1-TV-SOURCE | INV-FIX-04-05_V3_COM_Review_Revision.json/acceptance_criteria/1 | NOT_RUN |
| V3-COM-AC03 | V3-COM-03 |  |  |  |  | P1-TV-SOURCE, P1-TV-LINK | INV-FIX-04-05_V3_COM_Review_Revision.json/acceptance_criteria/2 | NOT_RUN |
| V3-COM-AC04 | V3-COM-04, V3-COM-07 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE, P1-TV-LOG | INV-FIX-04-05_V3_COM_Review_Revision.json/acceptance_criteria/3 | NOT_RUN |
| V3-COM-AC05 | V3-COM-05, V3-COM-06 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE, P1-TV-CONFIG | INV-FIX-04-05_V3_COM_Review_Revision.json/acceptance_criteria/4 | NOT_RUN |
| V3-COM-AC06 | V3-COM-08, V3-COM-10 |  |  |  |  | P1-TV-CONFIG, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-04-05_V3_COM_Review_Revision.json/acceptance_criteria/5 | NOT_RUN |
| V3-COM-AC07 | V3-COM-09 |  |  |  |  | P1-TV-UI, P1-TV-SOURCE | INV-FIX-04-05_V3_COM_Review_Revision.json/acceptance_criteria/6 | NOT_RUN |
| V3-COM-AC08 | V3-COM-11 |  |  |  |  | P1-TV-LINK, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-04-05_V3_COM_Review_Revision.json/acceptance_criteria/7 | NOT_RUN |
| V3-COM-AC09 | V3-COM-12 |  |  |  |  | P1-TV-AUTH, P1-TV-WRITE, P1-TV-LOG | INV-FIX-04-05_V3_COM_Review_Revision.json/acceptance_criteria/8 | NOT_RUN |
| V3-COM-AC10 | V3-COM-13 |  |  |  |  | P1-TV-LOG, P1-TV-SOURCE, P1-TV-CONFIG, P1-TV-UI | INV-FIX-04-05_V3_COM_Review_Revision.json/acceptance_criteria/9 | NOT_RUN |
| V3-MA-AC01 | V3-MA-001 |  |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/0 | NOT_RUN |
| V3-MA-AC02 | V3-MA-002 |  |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/1 | NOT_RUN |
| V3-MA-AC03 | V3-MA-003 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/2 | NOT_RUN |
| V3-MA-AC04 | V3-MA-004 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/3 | NOT_RUN |
| V3-MA-AC05 | V3-MA-005 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE, P1-TV-LINK | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/4 | NOT_RUN |
| V3-MA-AC06 | V3-MA-006 |  |  |  |  | P1-TV-GAME, P1-TV-CONFIG, P1-TV-SEARCH, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/5 | NOT_RUN |
| V3-MA-AC07 | V3-MA-007 |  |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/6 | NOT_RUN |
| V3-MA-AC08 | V3-MA-008 |  |  |  |  | P1-TV-SOURCE, P1-TV-LINK | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/7 | NOT_RUN |
| V3-MA-AC09 | V3-MA-009 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/8 | NOT_RUN |
| V3-MA-AC10 | V3-MA-010 |  |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/9 | NOT_RUN |
| V3-MA-AC11 | V3-MA-011 |  |  |  |  | P1-TV-UI, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/10 | NOT_RUN |
| V3-MA-AC12 | V3-MA-012 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE, P1-TV-SEARCH | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/11 | NOT_RUN |
| V3-MA-AC13 | V3-MA-013 |  |  |  |  | P1-TV-CONFIG, P1-TV-LINK, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/12 | NOT_RUN |
| V3-DRE-AC01 | V3-DRE-001 |  |  |  |  | P1-TV-SOURCE, P1-TV-LINK | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/13 | NOT_RUN |
| V3-DRE-AC02 | V3-DRE-002 |  |  |  |  | P1-TV-SOURCE, P1-TV-LINK | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/14 | NOT_RUN |
| V3-DRE-AC03 | V3-DRE-003 |  |  |  |  | P1-TV-SOURCE, P1-TV-LINK | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/15 | NOT_RUN |
| V3-DRE-AC04 | V3-DRE-004 |  |  |  |  | P1-TV-SOURCE, P1-TV-LINK | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/16 | NOT_RUN |
| V3-DRE-AC05 | V3-DRE-005 |  |  |  |  | P1-TV-GAME, P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/17 | NOT_RUN |
| V3-DRE-AC06 | V3-DRE-006 |  |  |  |  | P1-TV-SOURCE, P1-TV-GAME, P1-TV-LINK | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/18 | NOT_RUN |
| V3-DRE-AC07 | V3-DRE-007 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/19 | NOT_RUN |
| V3-DRE-AC08 | V3-DRE-008 |  |  |  |  | P1-TV-SOURCE, P1-TV-GAME, P1-TV-LINK | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/20 | NOT_RUN |
| V3-DRE-AC09 | V3-DRE-009 |  |  |  |  | P1-TV-SOURCE, P1-TV-LINK, P1-TV-GAME | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/21 | NOT_RUN |
| V3-DRE-AC10 | V3-DRE-010 |  |  |  |  | P1-TV-UI, P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/22 | NOT_RUN |
| V3-DRE-AC11 | V3-DRE-011 |  |  |  |  | P1-TV-SEARCH, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/23 | NOT_RUN |
| V3-DRE-AC12 | V3-DRE-012 |  |  |  |  | P1-TV-SOURCE, P1-TV-LINK | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/24 | NOT_RUN |
| V3-DRE-AC13 | V3-DRE-013 |  |  |  |  | P1-TV-GAME, P1-TV-WRITE, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/25 | NOT_RUN |
| V3-DRE-AC14 | V3-DRE-014 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/26 | NOT_RUN |
| V3-DRE-AC15 | V3-DRE-015 |  |  |  |  | P1-TV-CONFIG, P1-TV-LINK, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/27 | NOT_RUN |
| V3-DRE-AC16 | V3-DRE-004, V3-DRE-008, V3-DRE-009 |  |  |  |  | P1-TV-SOURCE, P1-TV-LINK, P1-TV-LOG | INV-FIX-06-12_V3_MA_DRE_Review_Revision.json/acceptance_criteria/28 | NOT_RUN |
| V3-GSE-AC01 | V3-GSE-001 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/0 | NOT_RUN |
| V3-GSE-AC02 | V3-GSE-002 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE, P1-TV-LINK | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/1 | NOT_RUN |
| V3-GSE-AC03 | V3-GSE-003 |  |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/2 | NOT_RUN |
| V3-GSE-AC04 | V3-GSE-004 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/3 | NOT_RUN |
| V3-GSE-AC05 | V3-GSE-005 |  |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/4 | NOT_RUN |
| V3-GSE-AC06 | V3-GSE-006 |  |  |  |  | P1-TV-GAME, P1-TV-LINK | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/5 | NOT_RUN |
| V3-GSE-AC07 | V3-GSE-007 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/6 | NOT_RUN |
| V3-GSE-AC08 | V3-GSE-008 |  |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/7 | NOT_RUN |
| V3-GSE-AC09 | V3-GSE-009 |  |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/8 | NOT_RUN |
| V3-GSE-AC10 | V3-GSE-010 |  |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/9 | NOT_RUN |
| V3-GSE-AC11 | V3-GSE-011 |  |  |  |  | P1-TV-GAME, P1-TV-WRITE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/10 | NOT_RUN |
| V3-GSE-AC12 | V3-GSE-012 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/11 | NOT_RUN |
| V3-GSE-AC13 | V3-GSE-013 |  |  |  |  | P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/12 | NOT_RUN |
| V3-GSE-AC14 | V3-GSE-014 |  |  |  |  | P1-TV-GAME, P1-TV-RESOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/13 | NOT_RUN |
| V3-GSE-AC15 | V3-GSE-015 |  |  |  |  | P1-TV-GAME, P1-TV-LOG | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/14 | NOT_RUN |
| V3-GSE-AC16 | V3-GSE-016 |  |  |  |  | P1-TV-CONFIG, P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/15 | NOT_RUN |
| V3-GSE-AC17 | V3-GSE-004, V3-GSE-007, V3-GSE-008, V3-GSE-011 |  |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/16 | NOT_RUN |
| V3-GSE-AC18 | V3-GSE-010, V3-GSE-014, V3-GSE-015 |  |  |  |  | P1-TV-GAME, P1-TV-RIGHTS, P1-TV-RESOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/17 | NOT_RUN |
| V3-MTL-AC01 | V3-MTL-001 | V3-MTL-TV09 |  |  |  | P1-TV-CONFIG, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/18 | NOT_RUN |
| V3-MTL-AC02 | V3-MTL-002 |  |  | V3-MTL-TV01 |  | P1-TV-CONFIG, P1-TV-SEARCH | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/19 | NOT_RUN |
| V3-MTL-AC03 | V3-MTL-003 | V3-MTL-TV02, V3-MTL-TV03, V3-MTL-TV06 |  |  |  | P1-TV-SOURCE, P1-TV-GAME, P1-TV-RESOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/20 | NOT_RUN |
| V3-MTL-AC04 | V3-MTL-004 | V3-MTL-TV09 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/21 | NOT_RUN |
| V3-MTL-AC05 | V3-MTL-005 | V3-MTL-TV05 |  |  |  | P1-TV-CONFIG, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/22 | NOT_RUN |
| V3-MTL-AC06 | V3-MTL-006 | V3-MTL-TV01 |  |  |  | P1-TV-GAME, P1-TV-SOURCE, P1-TV-CONFIG | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/23 | NOT_RUN |
| V3-MTL-AC07 | V3-MTL-007 | V3-MTL-TV02, V3-MTL-TV03, V3-MTL-TV04 |  |  |  | P1-TV-GAME, P1-TV-LOG | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/24 | NOT_RUN |
| V3-MTL-AC08 | V3-MTL-008 | V3-MTL-TV04, V3-MTL-TV09 |  |  |  | P1-TV-LINK, P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/25 | NOT_RUN |
| V3-MTL-AC09 | V3-MTL-009 | V3-MTL-TV05, V3-MTL-TV06, V3-MTL-TV07 |  |  |  | P1-TV-GAME, P1-TV-RIGHTS, P1-TV-RESOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/26 | NOT_RUN |
| V3-MTL-AC10 | V3-MTL-010 | V3-MTL-TV05 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/27 | NOT_RUN |
| V3-MTL-AC11 | V3-MTL-011 | V3-MTL-TV04 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/28 | NOT_RUN |
| V3-MTL-AC12 | V3-MTL-012 | V3-MTL-TV05, V3-MTL-TV06 |  |  |  | P1-TV-CONFIG, P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/29 | NOT_RUN |
| V3-MTL-AC13 | V3-MTL-013 |  |  | V3-MTL-TV09 |  | P1-TV-SEARCH, P1-TV-CONFIG, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/30 | NOT_RUN |
| V3-MTL-AC14 | V3-MTL-014 | V3-MTL-TV08, V3-MTL-TV09 |  |  |  | P1-TV-CONFIG, P1-TV-WRITE, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/31 | NOT_RUN |
| V3-MTL-AC15 | V3-MTL-015 | V3-MTL-TV07, V3-MTL-TV10 |  |  |  | P1-TV-CONFIG, P1-TV-WRITE, P1-TV-RIGHTS | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/32 | NOT_RUN |
| V3-MTL-AC16 | V3-MTL-016 | V3-MTL-TV05, V3-MTL-TV06 |  |  |  | P1-TV-LINK, P1-TV-GAME, P1-TV-RIGHTS | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/33 | NOT_RUN |
| V3-MTL-AC17 | V3-MTL-004, V3-MTL-007 | V3-MTL-TV02, V3-MTL-TV03, V3-MTL-TV09 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/34 | NOT_RUN |
| V3-MTL-AC18 | V3-MTL-002, V3-MTL-007, V3-MTL-009 | V3-MTL-TV04, V3-MTL-TV07 |  |  |  | P1-TV-CONFIG, P1-TV-GAME, P1-TV-RIGHTS | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/35 | NOT_RUN |
| V3-MTL-AC19 | V3-MTL-006, V3-MTL-007 | V3-MTL-TV01 |  |  |  | P1-TV-SEARCH, P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/36 | NOT_RUN |
| V3-MTL-AC20 | V3-MTL-009, V3-MTL-015 | V3-MTL-TV07 |  |  |  | P1-TV-RIGHTS | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/37 | NOT_RUN |
| V3-MTL-AC21 | V3-MTL-001, V3-MTL-005 | V3-MTL-TV05, V3-MTL-TV09 |  |  |  | P1-TV-CONFIG, P1-TV-SOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/38 | NOT_RUN |
| V3-MTL-AC22 | V3-MTL-006, V3-MTL-007 | V3-MTL-TV01 |  |  |  | P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/39 | NOT_RUN |
| V3-MTL-AC23 | V3-MTL-007, V3-MTL-011 | V3-MTL-TV04 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/40 | NOT_RUN |
| V3-MTL-AC24 | V3-MTL-004, V3-MTL-014 | V3-MTL-TV09 |  |  |  | P1-TV-SOURCE, P1-TV-CONFIG | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/41 | NOT_RUN |
| V3-MTL-AC25 | V3-MTL-004, V3-MTL-007, V3-MTL-014 | V3-MTL-TV09 |  |  |  | P1-TV-SOURCE, P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/42 | NOT_RUN |
| V3-MTL-AC26 | V3-MTL-009, V3-MTL-015 | V3-MTL-TV07 |  |  |  | P1-TV-RIGHTS, P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/43 | NOT_RUN |
| V3-MTL-AC27 | V3-MTL-014, V3-MTL-015 | V3-MTL-TV08, V3-MTL-TV10 |  |  |  | P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/44 | NOT_RUN |
| V3-MTL-AC28 | V3-MTL-009, V3-MTL-016 | V3-MTL-TV05, V3-MTL-TV06, V3-MTL-TV07 |  |  |  | P1-TV-GAME, P1-TV-RIGHTS, P1-TV-LINK | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/acceptance_criteria/45 | NOT_RUN |
| V3-CS-AC01 | V3-CS-001 | V3-CS-TV01 |  | V3-CS-TV12 |  | P1-TV-SOURCE, P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/0 | NOT_RUN |
| V3-CS-AC02 | V3-CS-002 | V3-CS-TV01, V3-CS-TV03 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/1 | NOT_RUN |
| V3-CS-AC03 | V3-CS-003 | V3-CS-TV03 |  | V3-CS-TV09 |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/2 | NOT_RUN |
| V3-CS-AC04 | V3-CS-004 | V3-CS-TV03 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/3 | NOT_RUN |
| V3-CS-AC05 | V3-CS-005 | V3-CS-TV01 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/4 | NOT_RUN |
| V3-CS-AC06 | V3-CS-006 | V3-CS-TV03, V3-CS-TV04 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/5 | NOT_RUN |
| V3-CS-AC07 | V3-CS-007 | V3-CS-TV02 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/6 | NOT_RUN |
| V3-CS-AC08 | V3-CS-008 | V3-CS-TV04 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/7 | NOT_RUN |
| V3-CS-AC09 | V3-CS-009 | V3-CS-TV05 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/8 | NOT_RUN |
| V3-CS-AC10 | V3-CS-010 | V3-CS-TV05, V3-CS-TV06 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/9 | NOT_RUN |
| V3-CS-AC11 | V3-CS-011 | V3-CS-TV06 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/10 | NOT_RUN |
| V3-CS-AC12 | V3-CS-012 | V3-CS-TV07 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/11 | NOT_RUN |
| V3-CS-AC13 | V3-CS-013 | V3-CS-TV08 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/12 | NOT_RUN |
| V3-CS-AC14 | V3-CS-014 | V3-CS-TV09 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/13 | NOT_RUN |
| V3-CS-AC15 | V3-CS-015 | V3-CS-TV01, V3-CS-TV11 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/14 | NOT_RUN |
| V3-CS-AC16 | V3-CS-016 | V3-CS-TV10, V3-CS-TV14 |  |  |  | P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/15 | NOT_RUN |
| V3-CS-AC17 | V3-CS-017 | V3-CS-TV06, V3-CS-TV12, V3-CS-TV13 | V3-CS-TV06, V3-CS-TV12, V3-CS-TV13 |  |  | P1-TV-GAME, P1-TV-LOG | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/16 | NOT_RUN |
| V3-CS-AC18 | V3-CS-018 | V3-CS-TV13, V3-CS-TV14 |  |  |  | P1-TV-GAME, P1-TV-LOG, P1-TV-CONFIG | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/17 | NOT_RUN |
| V3-CS-AC19 | V3-CS-019 | V3-CS-TV04, V3-CS-TV06, V3-CS-TV14 |  |  |  | P1-TV-LOG, P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/18 | NOT_RUN |
| V3-CS-AC20 | V3-CS-020 | V3-CS-TV12, V3-CS-TV14 | V3-CS-TV12 |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/19 | NOT_RUN |
| V3-CS-AC21 | V3-CS-021 | V3-CS-TV12 |  |  |  | P1-TV-GAME, P1-TV-LOG | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/20 | NOT_RUN |
| V3-CS-AC22 | V3-CS-022 | V3-CS-TV14 |  |  |  | P1-TV-CONFIG, P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/21 | NOT_RUN |
| V3-CS-AC23 | V3-CS-004, V3-CS-006 | V3-CS-TV03 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/22 | NOT_RUN |
| V3-CS-AC24 | V3-CS-005, V3-CS-007 | V3-CS-TV01, V3-CS-TV02 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/23 | NOT_RUN |
| V3-CS-AC25 | V3-CS-008, V3-CS-009, V3-CS-010 | V3-CS-TV04, V3-CS-TV05 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/24 | NOT_RUN |
| V3-CS-AC26 | V3-CS-011, V3-CS-013 | V3-CS-TV06, V3-CS-TV08 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/25 | NOT_RUN |
| V3-CS-AC27 | V3-CS-016, V3-CS-018 | V3-CS-TV10, V3-CS-TV13, V3-CS-TV14 |  |  |  | P1-TV-GAME, P1-TV-CONFIG, P1-TV-LOG | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/26 | NOT_RUN |
| V3-CS-AC28 | V3-CS-019, V3-CS-021 | V3-CS-TV11, V3-CS-TV12 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/27 | NOT_RUN |
| V3-BA-AC01 | V3-BA-001 | V3-BA-TV01 |  |  |  | P1-TV-SOURCE, P1-TV-SEARCH | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/28 | NOT_RUN |
| V3-BA-AC02 | V3-BA-002 | V3-BA-TV01, V3-BA-TV02 |  |  |  | P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/29 | NOT_RUN |
| V3-BA-AC03 | V3-BA-003 | V3-BA-TV03 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/30 | NOT_RUN |
| V3-BA-AC04 | V3-BA-004 | V3-BA-TV02, V3-BA-TV03 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/31 | NOT_RUN |
| V3-BA-AC05 | V3-BA-005 | V3-BA-TV03 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/32 | NOT_RUN |
| V3-BA-AC06 | V3-BA-006 | V3-BA-TV03, V3-BA-TV04 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/33 | NOT_RUN |
| V3-BA-AC07 | V3-BA-007 | V3-BA-TV04 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/34 | NOT_RUN |
| V3-BA-AC08 | V3-BA-008 | V3-BA-TV04 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/35 | NOT_RUN |
| V3-BA-AC09 | V3-BA-009 | V3-BA-TV05 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/36 | NOT_RUN |
| V3-BA-AC10 | V3-BA-010 | V3-BA-TV06 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/37 | NOT_RUN |
| V3-BA-AC11 | V3-BA-011 | V3-BA-TV07 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/38 | NOT_RUN |
| V3-BA-AC12 | V3-BA-012 | V3-BA-TV08 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/39 | NOT_RUN |
| V3-BA-AC13 | V3-BA-013 | V3-BA-TV09 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/40 | NOT_RUN |
| V3-BA-AC14 | V3-BA-014 | V3-BA-TV01, V3-BA-TV02 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/41 | NOT_RUN |
| V3-BA-AC15 | V3-BA-015 | V3-BA-TV12 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/42 | NOT_RUN |
| V3-BA-AC16 | V3-BA-016 | V3-BA-TV10 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/43 | NOT_RUN |
| V3-BA-AC17 | V3-BA-017 | V3-BA-TV11 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/44 | NOT_RUN |
| V3-BA-AC18 | V3-BA-018 | V3-BA-TV12 |  |  |  | P1-TV-GAME, P1-TV-WRITE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/45 | NOT_RUN |
| V3-BA-AC19 | V3-BA-019 | V3-BA-TV13 |  |  |  | P1-TV-GAME, P1-TV-WRITE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/46 | NOT_RUN |
| V3-BA-AC20 | V3-BA-020 | V3-BA-TV01, V3-BA-TV12 |  |  |  | P1-TV-CONFIG, P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/47 | NOT_RUN |
| V3-BA-AC21 | V3-BA-021 | V3-BA-TV14 |  |  |  | P1-TV-GAME, P1-TV-LOG | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/48 | NOT_RUN |
| V3-BA-AC22 | V3-BA-022 |  |  | V3-BA-TV12 |  | P1-TV-CONFIG, P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/49 | NOT_RUN |
| V3-BA-AC23 | V3-BA-002, V3-BA-004 | V3-BA-TV01, V3-BA-TV02 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/50 | NOT_RUN |
| V3-BA-AC24 | V3-BA-005, V3-BA-006 | V3-BA-TV03 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/51 | NOT_RUN |
| V3-BA-AC25 | V3-BA-007, V3-BA-008, V3-BA-010 | V3-BA-TV04, V3-BA-TV06 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/52 | NOT_RUN |
| V3-BA-AC26 | V3-BA-009, V3-BA-011 | V3-BA-TV05, V3-BA-TV07 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/53 | NOT_RUN |
| V3-BA-AC27 | V3-BA-012, V3-BA-013 | V3-BA-TV08, V3-BA-TV09 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/54 | NOT_RUN |
| V3-BA-AC28 | V3-BA-016, V3-BA-017 | V3-BA-TV10, V3-BA-TV11 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/55 | NOT_RUN |
| V3-BA-AC29 | V3-BA-018, V3-BA-019 | V3-BA-TV12, V3-BA-TV13 |  |  |  | P1-TV-WRITE, P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/56 | NOT_RUN |
| V3-BA-AC30 | V3-BA-020, V3-BA-021 | V3-BA-TV12, V3-BA-TV14 |  |  |  | P1-TV-CONFIG, P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/acceptance_criteria/57 | NOT_RUN |
| V3-AMM-AC01 | V3-AMM-001 | V3-AMM-TV01 |  |  |  | P1-TV-SOURCE, P1-TV-CONFIG | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/0 | NOT_RUN |
| V3-AMM-AC02 | V3-AMM-002 | V3-AMM-TV02 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/1 | NOT_RUN |
| V3-AMM-AC03 | V3-AMM-003 | V3-AMM-TV03 |  |  |  | P1-TV-SOURCE, P1-TV-GAME, P1-TV-LINK | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/2 | NOT_RUN |
| V3-AMM-AC04 | V3-AMM-004 | V3-AMM-TV04, V3-AMM-TV05 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/3 | NOT_RUN |
| V3-AMM-AC05 | V3-AMM-005 | V3-AMM-TV06 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/4 | NOT_RUN |
| V3-AMM-AC06 | V3-AMM-006 | V3-AMM-TV07 |  |  |  | P1-TV-SOURCE, P1-TV-GAME, P1-TV-LINK | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/5 | NOT_RUN |
| V3-AMM-AC07 | V3-AMM-007 | V3-AMM-TV08 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/6 | NOT_RUN |
| V3-AMM-AC08 | V3-AMM-008 | V3-AMM-TV03, V3-AMM-TV08 | V3-AMM-TV08 |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/7 | NOT_RUN |
| V3-AMM-AC09 | V3-AMM-009 | V3-AMM-TV09 |  |  |  | P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/8 | NOT_RUN |
| V3-AMM-AC10 | V3-AMM-010 | V3-AMM-TV03 |  | V3-AMM-TV09 |  | P1-TV-CONFIG, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/9 | NOT_RUN |
| V3-AMM-AC11 | V3-AMM-011 | V3-AMM-TV10 | V3-AMM-TV10 |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/10 | NOT_RUN |
| V3-AMM-AC12 | V3-AMM-012 | V3-AMM-TV10, V3-AMM-TV16 | V3-AMM-TV10, V3-AMM-TV16 |  |  | P1-TV-SOURCE, P1-TV-GAME, P1-TV-RIGHTS | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/11 | NOT_RUN |
| V3-AMM-AC13 | V3-AMM-013 | V3-AMM-TV10, V3-AMM-TV16 | V3-AMM-TV10, V3-AMM-TV16 |  |  | P1-TV-GAME, P1-TV-WRITE, P1-TV-RIGHTS | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/12 | NOT_RUN |
| V3-AMM-AC14 | V3-AMM-014 | V3-AMM-TV03, V3-AMM-TV08 | V3-AMM-TV08 |  |  | P1-TV-CONFIG, P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/13 | NOT_RUN |
| V3-AMM-AC15 | V3-AMM-015 | V3-AMM-TV09 |  |  |  | P1-TV-CONFIG, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/14 | NOT_RUN |
| V3-AMM-AC16 | V3-AMM-016 | V3-AMM-TV15 |  |  |  | P1-TV-SOURCE, P1-TV-CONFIG | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/15 | NOT_RUN |
| V3-AMM-AC17 | V3-AMM-017 | V3-AMM-TV11, V3-AMM-TV12 | V3-AMM-TV11, V3-AMM-TV12 |  |  | P1-TV-INSTALL, P1-TV-AUTH, P1-TV-WRITE, P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/16 | NOT_RUN |
| V3-AMM-AC18 | V3-AMM-018 | V3-AMM-TV12, V3-AMM-TV13 |  |  |  | P1-TV-AUTH, P1-TV-WRITE, P1-TV-CONFIG, P1-TV-LOG | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/17 | NOT_RUN |
| V3-AMM-AC19 | V3-AMM-019 | V3-AMM-TV04, V3-AMM-TV08, V3-AMM-TV10 | V3-AMM-TV08, V3-AMM-TV10 |  |  | P1-TV-SOURCE, P1-TV-GAME, P1-TV-WRITE | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/18 | NOT_RUN |
| V3-AMM-AC20 | V3-AMM-020 | V3-AMM-TV06, V3-AMM-TV10 | V3-AMM-TV10 |  |  | P1-TV-CONFIG, P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/19 | NOT_RUN |
| V3-AMM-AC21 | V3-AMM-021 | V3-AMM-TV03, V3-AMM-TV07 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/20 | NOT_RUN |
| V3-AMM-AC22 | V3-AMM-022 | V3-AMM-TV15 |  |  |  | P1-TV-SOURCE, P1-TV-LOG | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/21 | NOT_RUN |
| V3-AMM-AC23 | V3-AMM-023 |  |  | V3-AMM-TV15 |  | P1-TV-CONFIG, P1-TV-LOG, P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/22 | NOT_RUN |
| V3-AMM-AC24 | V3-AMM-024 |  |  | V3-AMM-TV10, V3-AMM-TV12 |  | P1-TV-LINK, P1-TV-CONFIG, P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/23 | NOT_RUN |
| V3-AMM-AC25 | V3-AMM-001, V3-AMM-002 | V3-AMM-TV01, V3-AMM-TV02 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/24 | NOT_RUN |
| V3-AMM-AC26 | V3-AMM-003, V3-AMM-008, V3-AMM-010 | V3-AMM-TV03, V3-AMM-TV09 |  |  |  | P1-TV-SOURCE, P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/25 | NOT_RUN |
| V3-AMM-AC27 | V3-AMM-004, V3-AMM-005, V3-AMM-006 | V3-AMM-TV04, V3-AMM-TV05, V3-AMM-TV06, V3-AMM-TV07 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/26 | NOT_RUN |
| V3-AMM-AC28 | V3-AMM-007, V3-AMM-009 | V3-AMM-TV08, V3-AMM-TV09 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/27 | NOT_RUN |
| V3-AMM-AC29 | V3-AMM-011, V3-AMM-012, V3-AMM-013 | V3-AMM-TV10, V3-AMM-TV16 | V3-AMM-TV10 |  |  | P1-TV-RIGHTS, P1-TV-GAME, P1-TV-WRITE | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/28 | NOT_RUN |
| V3-AMM-AC30 | V3-AMM-014, V3-AMM-015, V3-AMM-019 | V3-AMM-TV09, V3-AMM-TV14 | V3-AMM-TV09 |  |  | P1-TV-SOURCE, P1-TV-LOG, P1-TV-CONFIG | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/29 | NOT_RUN |
| V3-AMM-AC31 | V3-AMM-017, V3-AMM-018 | V3-AMM-TV11, V3-AMM-TV12, V3-AMM-TV13 |  |  |  | P1-TV-AUTH, P1-TV-INSTALL, P1-TV-WRITE | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/30 | NOT_RUN |
| V3-AMM-AC32 | V3-AMM-017, V3-AMM-018 | V3-AMM-TV12, V3-AMM-TV13 |  |  |  | P1-TV-AUTH, P1-TV-WRITE, P1-TV-CONFIG | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/31 | NOT_RUN |
| V3-AMM-AC33 | V3-AMM-016, V3-AMM-022 | V3-AMM-TV15 |  |  |  | P1-TV-SOURCE, P1-TV-CONFIG, P1-TV-LOG | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/32 | NOT_RUN |
| V3-AMM-AC34 | V3-AMM-023, V3-AMM-024 | V3-AMM-TV15, V3-AMM-TV16 | V3-AMM-TV16 |  |  | P1-TV-SOURCE, P1-TV-LOG, P1-TV-LINK, P1-TV-RIGHTS | INV-FIX-06-12_V3_AMM_Review_Revision.json/acceptance_criteria/33 | NOT_RUN |
| V3-BAA-AC01 | V3-BAA-001 | V3-BAA-TV01 |  |  |  | P1-TV-SOURCE, P1-TV-SEARCH | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/0 | NOT_RUN |
| V3-BAA-AC02 | V3-BAA-002 | V3-BAA-TV01 |  |  |  | P1-TV-SEARCH, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/1 | NOT_RUN |
| V3-BAA-AC03 | V3-BAA-003 | V3-BAA-TV02, V3-BAA-TV03 |  |  |  | P1-TV-CONFIG, P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/2 | NOT_RUN |
| V3-BAA-AC04 | V3-BAA-004 | V3-BAA-TV02 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/3 | NOT_RUN |
| V3-BAA-AC05 | V3-BAA-005 | V3-BAA-TV04 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/4 | NOT_RUN |
| V3-BAA-AC06 | V3-BAA-006 | V3-BAA-TV05 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/5 | NOT_RUN |
| V3-BAA-AC07 | V3-BAA-007 | V3-BAA-TV05 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/6 | NOT_RUN |
| V3-BAA-AC08 | V3-BAA-008 | V3-BAA-TV06 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/7 | NOT_RUN |
| V3-BAA-AC09 | V3-BAA-009 | V3-BAA-TV07 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/8 | NOT_RUN |
| V3-BAA-AC10 | V3-BAA-010 | V3-BAA-TV08 |  |  |  | P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/9 | NOT_RUN |
| V3-BAA-AC11 | V3-BAA-011 | V3-BAA-TV09 |  |  |  | P1-TV-RESOURCE, P1-TV-RIGHTS, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/10 | NOT_RUN |
| V3-BAA-AC12 | V3-BAA-012 | V3-BAA-TV10 | V3-BAA-TV10 |  |  | P1-TV-GAME, P1-TV-SOURCE, P1-TV-PACKAGE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/11 | NOT_RUN |
| V3-BAA-AC13 | V3-BAA-013 | V3-BAA-TV11 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/12 | NOT_RUN |
| V3-BAA-AC14 | V3-BAA-014 | V3-BAA-TV10, V3-BAA-TV12 | V3-BAA-TV10, V3-BAA-TV12 |  |  | P1-TV-GAME, P1-TV-SOURCE, P1-TV-PACKAGE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/13 | NOT_RUN |
| V3-BAA-AC15 | V3-BAA-015 | V3-BAA-TV12 |  |  |  | P1-TV-CONFIG, P1-TV-LOG, P1-TV-WRITE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/14 | NOT_RUN |
| V3-BAA-AC16 | V3-BAA-016 | V3-BAA-TV12 |  |  |  | P1-TV-GAME, P1-TV-CONFIG, P1-TV-LOG | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/15 | NOT_RUN |
| V3-BAA-AC17 | V3-BAA-017 |  |  | V3-BAA-TV12 |  | P1-TV-CONFIG, P1-TV-AUTH | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/16 | NOT_RUN |
| V3-BAA-AC18 | V3-BAA-018 | V3-BAA-TV13 |  |  |  | P1-TV-GAME, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/17 | NOT_RUN |
| V3-BAA-AC19 | V3-BAA-019 | V3-BAA-TV07, V3-BAA-TV13 |  |  |  | P1-TV-SOURCE, P1-TV-GAME, P1-TV-RIGHTS, P1-TV-WRITE, P1-TV-PACKAGE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/18 | NOT_RUN |
| V3-BAA-AC20 | V3-BAA-020 | V3-BAA-TV14, V3-BAA-TV18 | V3-BAA-TV18 |  |  | P1-TV-AUTH, P1-TV-WRITE, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/19 | NOT_RUN |
| V3-BAA-AC21 | V3-BAA-021 | V3-BAA-TV15 |  |  |  | P1-TV-LOG, P1-TV-UI, P1-TV-WRITE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/20 | NOT_RUN |
| V3-BAA-AC22 | V3-BAA-022 | V3-BAA-TV16 |  |  |  | P1-TV-WRITE, P1-TV-CONFIG, P1-TV-LOG | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/21 | NOT_RUN |
| V3-BAA-AC23 | V3-BAA-023 | V3-BAA-TV17 |  |  |  | P1-TV-WRITE, P1-TV-CONFIG, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/22 | NOT_RUN |
| V3-BAA-AC24 | V3-BAA-024 | V3-BAA-TV12, V3-BAA-TV18 | V3-BAA-TV18 |  |  | P1-TV-AUTH, P1-TV-LOG, P1-TV-CONFIG | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/23 | NOT_RUN |
| V3-BAA-AC25 | V3-BAA-025 | V3-BAA-TV18 |  |  |  | P1-TV-AUTH, P1-TV-WRITE, P1-TV-PATH | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/24 | NOT_RUN |
| V3-BAA-AC26 | V3-BAA-026 |  |  | V3-BAA-TV16, V3-BAA-TV17 |  | P1-TV-CONFIG, P1-TV-LOG, P1-TV-LINK | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/25 | NOT_RUN |
| V3-BAA-AC27 | V3-BAA-001, V3-BAA-002 | V3-BAA-TV01 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/26 | NOT_RUN |
| V3-BAA-AC28 | V3-BAA-003, V3-BAA-004 | V3-BAA-TV02, V3-BAA-TV03 |  |  |  | P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/27 | NOT_RUN |
| V3-BAA-AC29 | V3-BAA-005, V3-BAA-007 | V3-BAA-TV04, V3-BAA-TV05 |  |  |  | P1-TV-GAME, P1-TV-PACKAGE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/28 | NOT_RUN |
| V3-BAA-AC30 | V3-BAA-008, V3-BAA-009 | V3-BAA-TV06, V3-BAA-TV07 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/29 | NOT_RUN |
| V3-BAA-AC31 | V3-BAA-010, V3-BAA-011 | V3-BAA-TV08, V3-BAA-TV09 |  |  |  | P1-TV-LOC2, P1-TV-RESOURCE, P1-TV-RIGHTS | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/30 | NOT_RUN |
| V3-BAA-AC32 | V3-BAA-012, V3-BAA-014 | V3-BAA-TV10 | V3-BAA-TV10 |  |  | P1-TV-GAME, P1-TV-PACKAGE, P1-TV-WRITE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/31 | NOT_RUN |
| V3-BAA-AC33 | V3-BAA-013, V3-BAA-018 | V3-BAA-TV11, V3-BAA-TV13 |  |  |  | P1-TV-GAME, P1-TV-WRITE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/32 | NOT_RUN |
| V3-BAA-AC34 | V3-BAA-015, V3-BAA-016 | V3-BAA-TV12 |  |  |  | P1-TV-LOG, P1-TV-AUTH, P1-TV-WRITE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/33 | NOT_RUN |
| V3-BAA-AC35 | V3-BAA-017, V3-BAA-024 | V3-BAA-TV12, V3-BAA-TV18 | V3-BAA-TV12 |  |  | P1-TV-CONFIG, P1-TV-AUTH | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/34 | NOT_RUN |
| V3-BAA-AC36 | V3-BAA-018, V3-BAA-019 | V3-BAA-TV13 |  |  |  | P1-TV-LOG, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/35 | NOT_RUN |
| V3-BAA-AC37 | V3-BAA-020, V3-BAA-025 | V3-BAA-TV14, V3-BAA-TV18 |  |  |  | P1-TV-AUTH, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/36 | NOT_RUN |
| V3-BAA-AC38 | V3-BAA-021, V3-BAA-022 | V3-BAA-TV15, V3-BAA-TV16 | V3-BAA-TV15 |  |  | P1-TV-LOG, P1-TV-WRITE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/37 | NOT_RUN |
| V3-BAA-AC39 | V3-BAA-023 | V3-BAA-TV17 |  |  |  | P1-TV-WRITE, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/38 | NOT_RUN |
| V3-BAA-AC40 | V3-BAA-025, V3-BAA-026 | V3-BAA-TV18 | V3-BAA-TV18 |  |  | P1-TV-AUTH, P1-TV-WRITE, P1-TV-PATH | INV-FIX-06-12_V3_BAA_Review_Revision.json/acceptance_criteria/39 | NOT_RUN |
| V3-AL-AC01 | V3-AL-001 | V3-AL-TV03 |  |  |  | P1-TV-GAME, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/0 | NOT_RUN |
| V3-AL-AC02 | V3-AL-002 | V3-AL-TV01, V3-AL-TV03 |  |  |  | P1-TV-GAME, P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/1 | NOT_RUN |
| V3-AL-AC03 | V3-AL-003 | V3-AL-TV04 |  |  |  | P1-TV-CONFIG, P1-TV-RIGHTS | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/2 | NOT_RUN |
| V3-AL-AC04 | V3-AL-004 | V3-AL-TV04 |  |  |  | P1-TV-CONFIG, P1-TV-RIGHTS | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/3 | NOT_RUN |
| V3-AL-AC05 | V3-AL-005 | V3-AL-TV02 |  |  |  | P1-TV-GAME, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/4 | NOT_RUN |
| V3-AL-AC06 | V3-AL-006 | V3-AL-TV06, V3-AL-TV07 |  |  |  | P1-TV-CONFIG, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/5 | NOT_RUN |
| V3-AL-AC07 | V3-AL-007 | V3-AL-TV04, V3-AL-TV07 |  |  |  | P1-TV-CONFIG, P1-TV-LOC2, P1-TV-RIGHTS | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/6 | NOT_RUN |
| V3-AL-AC08 | V3-AL-008 | V3-AL-TV06 |  |  |  | P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/7 | NOT_RUN |
| V3-AL-AC09 | V3-AL-009 | V3-AL-TV07 |  |  |  | P1-TV-CONFIG, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/8 | NOT_RUN |
| V3-AL-AC10 | V3-AL-010 | V3-AL-TV05 |  |  |  | P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/9 | NOT_RUN |
| V3-AL-AC11 | V3-AL-011 | V3-AL-TV03, V3-AL-TV05 |  |  |  | P1-TV-GAME, P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/10 | NOT_RUN |
| V3-AL-AC12 | V3-AL-012 | V3-AL-TV16 |  |  |  | P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/11 | NOT_RUN |
| V3-AL-AC13 | V3-AL-013 | V3-AL-TV08, V3-AL-TV09 |  |  |  | P1-TV-CONFIG, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/12 | NOT_RUN |
| V3-AL-AC14 | V3-AL-014 | V3-AL-TV06, V3-AL-TV07 |  |  |  | P1-TV-CONFIG, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/13 | NOT_RUN |
| V3-AL-AC15 | V3-AL-015 | V3-AL-TV13, V3-AL-TV18 | V3-AL-TV13 |  |  | P1-TV-AUTH, P1-TV-LOC2, P1-TV-RIGHTS | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/14 | NOT_RUN |
| V3-AL-AC16 | V3-AL-016 | V3-AL-TV13, V3-AL-TV14 | V3-AL-TV13 |  |  | P1-TV-AUTH, P1-TV-LOC2, P1-TV-LOG | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/15 | NOT_RUN |
| V3-AL-AC17 | V3-AL-017 | V3-AL-TV13, V3-AL-TV14 | V3-AL-TV13, V3-AL-TV14 |  |  | P1-TV-AUTH, P1-TV-LOC2, P1-TV-LOG | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/16 | NOT_RUN |
| V3-AL-AC18 | V3-AL-018 | V3-AL-TV17 |  |  |  | P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/17 | NOT_RUN |
| V3-AL-AC19 | V3-AL-019 | V3-AL-TV07, V3-AL-TV11, V3-AL-TV16 | V3-AL-TV11 |  |  | P1-TV-CONFIG, P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/18 | NOT_RUN |
| V3-AL-AC20 | V3-AL-020 | V3-AL-TV08, V3-AL-TV10, V3-AL-TV12 | V3-AL-TV10 |  |  | P1-TV-GAME, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/19 | NOT_RUN |
| V3-AL-AC21 | V3-AL-021 | V3-AL-TV07, V3-AL-TV11, V3-AL-TV13 | V3-AL-TV11, V3-AL-TV13 |  |  | P1-TV-AUTH, P1-TV-CONFIG, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/20 | NOT_RUN |
| V3-AL-AC22 | V3-AL-022 | V3-AL-TV16 |  |  |  | P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/21 | NOT_RUN |
| V3-AL-AC23 | V3-AL-023 | V3-AL-TV15 |  |  |  | P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/22 | NOT_RUN |
| V3-AL-AC24 | V3-AL-024 |  |  | V3-AL-TV15 |  | P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/23 | NOT_RUN |
| V3-AL-AC25 | V3-AL-025 | V3-AL-TV03, V3-AL-TV16 | V3-AL-TV16 |  |  | P1-TV-GAME, P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/24 | NOT_RUN |
| V3-AL-AC26 | V3-AL-026 | V3-AL-TV10, V3-AL-TV11 | V3-AL-TV10, V3-AL-TV11 | V3-AL-TV15 |  | P1-TV-CONFIG, P1-TV-LOC2, P1-TV-WRITE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/25 | NOT_RUN |
| V3-AL-AC27 | V3-AL-001, V3-AL-002, V3-AL-005 | V3-AL-TV01, V3-AL-TV02, V3-AL-TV03 |  |  |  | P1-TV-GAME, P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/26 | NOT_RUN |
| V3-AL-AC28 | V3-AL-003, V3-AL-004 | V3-AL-TV04, V3-AL-TV18 | V3-AL-TV18 |  |  | P1-TV-CONFIG, P1-TV-RIGHTS | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/27 | NOT_RUN |
| V3-AL-AC29 | V3-AL-006, V3-AL-007, V3-AL-009 | V3-AL-TV07 |  |  |  | P1-TV-CONFIG, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/28 | NOT_RUN |
| V3-AL-AC30 | V3-AL-008, V3-AL-014 | V3-AL-TV06, V3-AL-TV07 |  |  |  | P1-TV-CONFIG, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/29 | NOT_RUN |
| V3-AL-AC31 | V3-AL-010, V3-AL-011 | V3-AL-TV05 |  |  |  | P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/30 | NOT_RUN |
| V3-AL-AC32 | V3-AL-012, V3-AL-013 | V3-AL-TV08, V3-AL-TV09, V3-AL-TV16 | V3-AL-TV16 |  |  | P1-TV-CONFIG, P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/31 | NOT_RUN |
| V3-AL-AC33 | V3-AL-013, V3-AL-021 | V3-AL-TV09 |  | V3-AL-TV11 |  | P1-TV-CONFIG, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/32 | NOT_RUN |
| V3-AL-AC34 | V3-AL-015, V3-AL-016 | V3-AL-TV13, V3-AL-TV18 | V3-AL-TV13 |  |  | P1-TV-AUTH, P1-TV-LOC2, P1-TV-RIGHTS | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/33 | NOT_RUN |
| V3-AL-AC35 | V3-AL-016, V3-AL-017 | V3-AL-TV13, V3-AL-TV14 |  |  |  | P1-TV-AUTH, P1-TV-LOC2, P1-TV-LOG | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/34 | NOT_RUN |
| V3-AL-AC36 | V3-AL-018, V3-AL-019 | V3-AL-TV11, V3-AL-TV17 | V3-AL-TV11 |  |  | P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/35 | NOT_RUN |
| V3-AL-AC37 | V3-AL-020 | V3-AL-TV08, V3-AL-TV10, V3-AL-TV12 | V3-AL-TV10 |  |  | P1-TV-GAME, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/36 | NOT_RUN |
| V3-AL-AC38 | V3-AL-021, V3-AL-026 | V3-AL-TV11, V3-AL-TV13 | V3-AL-TV13 |  |  | P1-TV-AUTH, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/37 | NOT_RUN |
| V3-AL-AC39 | V3-AL-022 | V3-AL-TV16 |  |  |  | P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/38 | NOT_RUN |
| V3-AL-AC40 | V3-AL-023, V3-AL-024 | V3-AL-TV15 |  |  |  | P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/39 | NOT_RUN |
| V3-AL-AC41 | V3-AL-015, V3-AL-025 | V3-AL-TV18 |  |  |  | P1-TV-RIGHTS | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/40 | NOT_RUN |
| V3-AL-AC42 | V3-AL-026 | V3-AL-TV10, V3-AL-TV11, V3-AL-TV15 | V3-AL-TV15 |  |  | P1-TV-CONFIG, P1-TV-LOC2, P1-TV-WRITE | INV-FIX-06-12_V3_AL_Review_Revision.json/acceptance_criteria/41 | NOT_RUN |
| V3-PH-AC01 | V3-PH-001 | V3-PH-TV01, V3-PH-TV13 |  |  |  | P1-TV-SAVE, P1-TV-WRITE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/0 | NOT_RUN |
| V3-PH-AC02 | V3-PH-002 | V3-PH-TV02 |  |  |  | P1-TV-SAVE, P1-TV-SOURCE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/1 | NOT_RUN |
| V3-PH-AC03 | V3-PH-003 | V3-PH-TV03 |  | V3-PH-TV14 |  | P1-TV-CONFIG, P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/2 | NOT_RUN |
| V3-PH-AC04 | V3-PH-004 | V3-PH-TV04 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/3 | NOT_RUN |
| V3-PH-AC05 | V3-PH-005 | V3-PH-TV03 |  | V3-PH-TV04 |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/4 | NOT_RUN |
| V3-PH-AC06 | V3-PH-006 | V3-PH-TV05 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/5 | NOT_RUN |
| V3-PH-AC07 | V3-PH-007 | V3-PH-TV05 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/6 | NOT_RUN |
| V3-PH-AC08 | V3-PH-008 | V3-PH-TV05 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/7 | NOT_RUN |
| V3-PH-AC09 | V3-PH-009 | V3-PH-TV06 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/8 | NOT_RUN |
| V3-PH-AC10 | V3-PH-010 | V3-PH-TV06 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/9 | NOT_RUN |
| V3-PH-AC11 | V3-PH-011 | V3-PH-TV07 |  |  |  | P1-TV-GAME, P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/10 | NOT_RUN |
| V3-PH-AC12 | V3-PH-012 | V3-PH-TV07 |  |  |  | P1-TV-GAME, P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/11 | NOT_RUN |
| V3-PH-AC13 | V3-PH-013 | V3-PH-TV08 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/12 | NOT_RUN |
| V3-PH-AC14 | V3-PH-014 | V3-PH-TV08 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/13 | NOT_RUN |
| V3-PH-AC15 | V3-PH-015 | V3-PH-TV08 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/14 | NOT_RUN |
| V3-PH-AC16 | V3-PH-016 | V3-PH-TV05 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/15 | NOT_RUN |
| V3-PH-AC17 | V3-PH-017 | V3-PH-TV09 |  |  |  | P1-TV-GAME, P1-TV-SAVE, P1-TV-SOURCE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/16 | NOT_RUN |
| V3-PH-AC18 | V3-PH-018 | V3-PH-TV10 |  |  |  | P1-TV-GAME, P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/17 | NOT_RUN |
| V3-PH-AC19 | V3-PH-019 | V3-PH-TV11 |  |  |  | P1-TV-GAME, P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/18 | NOT_RUN |
| V3-PH-AC20 | V3-PH-020 | V3-PH-TV12 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/19 | NOT_RUN |
| V3-PH-AC21 | V3-PH-021 | V3-PH-TV12 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/20 | NOT_RUN |
| V3-PH-AC22 | V3-PH-022 | V3-PH-TV12 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/21 | NOT_RUN |
| V3-PH-AC23 | V3-PH-023 | V3-PH-TV12 |  | V3-PH-TV18 |  | P1-TV-CONFIG, P1-TV-SAVE, P1-TV-UI | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/22 | NOT_RUN |
| V3-PH-AC24 | V3-PH-024 | V3-PH-TV18 |  |  |  | P1-TV-CONFIG, P1-TV-UI | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/23 | NOT_RUN |
| V3-PH-AC25 | V3-PH-025 | V3-PH-TV13, V3-PH-TV14 | V3-PH-TV14 |  | V3-PH-TV15 | P1-TV-CONFIG, P1-TV-SAVE, P1-TV-WRITE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/24 | NOT_RUN |
| V3-PH-AC26 | V3-PH-026 | V3-PH-TV18 |  | V3-PH-TV17 |  | P1-TV-CONFIG, P1-TV-UI, P1-TV-WRITE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/25 | NOT_RUN |
| V3-PH-AC27 | V3-PH-001, V3-PH-002 | V3-PH-TV01, V3-PH-TV02, V3-PH-TV13 | V3-PH-TV02 |  |  | P1-TV-SAVE, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/26 | NOT_RUN |
| V3-PH-AC28 | V3-PH-003, V3-PH-004 | V3-PH-TV03 |  | V3-PH-TV04 |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/27 | NOT_RUN |
| V3-PH-AC29 | V3-PH-006, V3-PH-007, V3-PH-008 | V3-PH-TV05 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/28 | NOT_RUN |
| V3-PH-AC30 | V3-PH-009, V3-PH-010, V3-PH-011, V3-PH-012 | V3-PH-TV06, V3-PH-TV07 | V3-PH-TV06, V3-PH-TV07 |  |  | P1-TV-GAME, P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/29 | NOT_RUN |
| V3-PH-AC31 | V3-PH-013, V3-PH-014, V3-PH-015 | V3-PH-TV08 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/30 | NOT_RUN |
| V3-PH-AC32 | V3-PH-017 | V3-PH-TV09 |  |  |  | P1-TV-GAME, P1-TV-SAVE, P1-TV-SOURCE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/31 | NOT_RUN |
| V3-PH-AC33 | V3-PH-018 | V3-PH-TV10 |  |  |  | P1-TV-GAME, P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/32 | NOT_RUN |
| V3-PH-AC34 | V3-PH-019, V3-PH-020 | V3-PH-TV11, V3-PH-TV12 | V3-PH-TV12 |  |  | P1-TV-GAME, P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/33 | NOT_RUN |
| V3-PH-AC35 | V3-PH-020, V3-PH-021, V3-PH-022 | V3-PH-TV12, V3-PH-TV16 | V3-PH-TV16 |  |  | P1-TV-LOG, P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/34 | NOT_RUN |
| V3-PH-AC36 | V3-PH-025 | V3-PH-TV13, V3-PH-TV14 | V3-PH-TV14 |  | V3-PH-TV15 | P1-TV-CONFIG, P1-TV-SAVE, P1-TV-WRITE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/35 | NOT_RUN |
| V3-PH-AC37 | V3-PH-025, V3-PH-026 | V3-PH-TV17 |  |  |  | P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/36 | NOT_RUN |
| V3-PH-AC38 | V3-PH-023, V3-PH-024, V3-PH-026 | V3-PH-TV18 |  |  |  | P1-TV-CONFIG, P1-TV-UI | INV-FIX-06-12_V3_PH_Review_Revision.json/acceptance_criteria/37 | NOT_RUN |
| V3-PERF-AC01 | V3-PERF-001 | V3-PERF-TV01 |  |  |  | P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/0 | NOT_RUN |
| V3-PERF-AC02 | V3-PERF-001 | V3-PERF-TV01 |  |  |  | P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/1 | NOT_RUN |
| V3-PERF-AC03 | V3-PERF-002 | V3-PERF-TV01, V3-PERF-TV02 | V3-PERF-TV01 |  |  | P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/2 | NOT_RUN |
| V3-PERF-AC04 | V3-PERF-002 | V3-PERF-TV01, V3-PERF-TV02 | V3-PERF-TV01 |  |  | P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/3 | NOT_RUN |
| V3-PERF-AC05 | V3-PERF-003 | V3-PERF-TV03 |  |  |  | P1-TV-LOG, P1-TV-UI | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/4 | NOT_RUN |
| V3-PERF-AC06 | V3-PERF-004 | V3-PERF-TV04 |  |  |  | P1-TV-PATH, P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/5 | NOT_RUN |
| V3-PERF-AC07 | V3-PERF-005 | V3-PERF-TV05 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/6 | NOT_RUN |
| V3-PERF-AC08 | V3-PERF-005 | V3-PERF-TV05 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/7 | NOT_RUN |
| V3-PERF-AC09 | V3-PERF-006 | V3-PERF-TV06 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/8 | NOT_RUN |
| V3-PERF-AC10 | V3-PERF-006 | V3-PERF-TV06 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/9 | NOT_RUN |
| V3-PERF-AC11 | V3-PERF-007 | V3-PERF-TV07 |  |  |  | P1-TV-SEARCH | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/10 | NOT_RUN |
| V3-PERF-AC12 | V3-PERF-007 | V3-PERF-TV07 |  |  |  | P1-TV-SEARCH | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/11 | NOT_RUN |
| V3-PERF-AC13 | V3-PERF-008 | V3-PERF-TV08 |  |  |  | P1-TV-CONFIG, P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/12 | NOT_RUN |
| V3-PERF-AC14 | V3-PERF-008 | V3-PERF-TV08 |  |  |  | P1-TV-CONFIG, P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/13 | NOT_RUN |
| V3-PERF-AC15 | V3-PERF-008 | V3-PERF-TV08 |  |  |  | P1-TV-CONFIG, P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/14 | NOT_RUN |
| V3-PERF-AC16 | V3-PERF-009 | V3-PERF-TV09 |  |  |  | P1-TV-LOG, P1-TV-RESOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/15 | NOT_RUN |
| V3-PERF-AC17 | V3-PERF-010 | V3-PERF-TV10 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/16 | NOT_RUN |
| V3-PERF-AC18 | V3-PERF-011 | V3-PERF-TV11 |  |  |  | P1-TV-RESOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/17 | NOT_RUN |
| V3-PERF-AC19 | V3-PERF-011 | V3-PERF-TV11 |  |  |  | P1-TV-RESOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/18 | NOT_RUN |
| V3-PERF-AC20 | V3-PERF-012 | V3-PERF-TV12 |  |  |  | P1-TV-LOG, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/19 | NOT_RUN |
| V3-PERF-AC21 | V3-PERF-012, V3-PERF-013 | V3-PERF-TV12 |  |  |  | P1-TV-LOG, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/20 | NOT_RUN |
| V3-PERF-AC22 | V3-PERF-013 | V3-PERF-TV12 |  |  |  | P1-TV-LOG, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/21 | NOT_RUN |
| V3-PERF-AC23 | V3-PERF-014 | V3-PERF-TV12 |  |  |  | P1-TV-LOG, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/22 | NOT_RUN |
| V3-PERF-AC24 | V3-PERF-015 | V3-PERF-TV13 |  |  |  | P1-TV-RESOURCE, P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/23 | NOT_RUN |
| V3-PERF-AC25 | V3-PERF-016 | V3-PERF-TV13 |  |  |  | P1-TV-RESOURCE, P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/24 | NOT_RUN |
| V3-PERF-AC26 | V3-PERF-016 | V3-PERF-TV13 |  |  |  | P1-TV-RESOURCE, P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/25 | NOT_RUN |
| V3-PERF-AC27 | V3-PERF-017 | V3-PERF-TV15 |  |  |  | P1-TV-GAME, P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/26 | NOT_RUN |
| V3-PERF-AC28 | V3-PERF-018 | V3-PERF-TV14 |  | V3-PERF-TV15 |  | P1-TV-GAME, P1-TV-INSTALL, P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/27 | NOT_RUN |
| V3-PERF-AC29 | V3-PERF-019 | V3-PERF-TV15, V3-PERF-TV16 | V3-PERF-TV15 |  |  | P1-TV-GAME, P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/28 | NOT_RUN |
| V3-PERF-AC30 | V3-PERF-020 | V3-PERF-TV15, V3-PERF-TV16 | V3-PERF-TV15, V3-PERF-TV16 |  |  | P1-TV-GAME, P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/29 | NOT_RUN |
| V3-PERF-AC31 | V3-PERF-021 | V3-PERF-TV16 |  |  |  | P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/30 | NOT_RUN |
| V3-PERF-AC32 | V3-PERF-021, V3-PERF-022 | V3-PERF-TV16, V3-PERF-TV17 | V3-PERF-TV17 |  |  | P1-TV-GAME, P1-TV-LOG, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/31 | NOT_RUN |
| V3-PERF-AC33 | V3-PERF-022 | V3-PERF-TV16, V3-PERF-TV17 | V3-PERF-TV17 |  |  | P1-TV-GAME, P1-TV-LOG, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/32 | NOT_RUN |
| V3-PERF-AC34 | V3-PERF-023 | V3-PERF-TV18 |  | V3-PERF-TV17 |  | P1-TV-CONFIG, P1-TV-GAME, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/33 | NOT_RUN |
| V3-PERF-AC35 | V3-PERF-020, V3-PERF-022, V3-PERF-023 | V3-PERF-TV17 |  | V3-PERF-TV18 |  | P1-TV-CONFIG, P1-TV-GAME, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/34 | NOT_RUN |
| V3-PERF-AC36 | V3-PERF-024 | V3-PERF-TV18 |  |  |  | P1-TV-CONFIG, P1-TV-WRITE, P1-TV-UI | INV-FIX-06-12_V3_PERF_Review_Revision.json/acceptance_criteria/35 | NOT_RUN |
| V3-NAV-AC01 | V3-NAV-001 | V3-NAV-TV01 |  |  |  | P1-TV-CONFIG, P1-TV-LINK | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/0 | NOT_RUN |
| V3-NAV-AC02 | V3-NAV-001, V3-NAV-013 | V3-NAV-TV01 |  |  |  | P1-TV-CONFIG, P1-TV-LINK | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/1 | NOT_RUN |
| V3-NAV-AC03 | V3-NAV-002, V3-NAV-003 | V3-NAV-TV02 |  |  |  | P1-TV-LINK, P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/2 | NOT_RUN |
| V3-NAV-AC04 | V3-NAV-002 | V3-NAV-TV02 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/3 | NOT_RUN |
| V3-NAV-AC05 | V3-NAV-003 | V3-NAV-TV02 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/4 | NOT_RUN |
| V3-NAV-AC06 | V3-NAV-004 | V3-NAV-TV02 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/5 | NOT_RUN |
| V3-NAV-AC07 | V3-NAV-004 | V3-NAV-TV03 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/6 | NOT_RUN |
| V3-NAV-AC08 | V3-NAV-005 | V3-NAV-TV07 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/7 | NOT_RUN |
| V3-NAV-AC09 | V3-NAV-005 | V3-NAV-TV07 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/8 | NOT_RUN |
| V3-NAV-AC10 | V3-NAV-006 | V3-NAV-TV07 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/9 | NOT_RUN |
| V3-NAV-AC11 | V3-NAV-007 | V3-NAV-TV07 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/10 | NOT_RUN |
| V3-NAV-AC12 | V3-NAV-008 | V3-NAV-TV04 |  |  |  | P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/11 | NOT_RUN |
| V3-NAV-AC13 | V3-NAV-008 | V3-NAV-TV04 |  | V3-NAV-TV01 |  | P1-TV-CONFIG, P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/12 | NOT_RUN |
| V3-NAV-AC14 | V3-NAV-009 | V3-NAV-TV04 |  |  |  | P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/13 | NOT_RUN |
| V3-NAV-AC15 | V3-NAV-009 | V3-NAV-TV04 |  |  |  | P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/14 | NOT_RUN |
| V3-NAV-AC16 | V3-NAV-009 | V3-NAV-TV06 |  |  |  | P1-TV-UI, P1-TV-WRITE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/15 | NOT_RUN |
| V3-NAV-AC17 | V3-NAV-010 | V3-NAV-TV04 |  |  |  | P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/16 | NOT_RUN |
| V3-NAV-AC18 | V3-NAV-010 | V3-NAV-TV05 |  |  |  | P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/17 | NOT_RUN |
| V3-NAV-AC19 | V3-NAV-011 | V3-NAV-TV06 |  |  |  | P1-TV-UI, P1-TV-WRITE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/18 | NOT_RUN |
| V3-NAV-AC20 | V3-NAV-011 | V3-NAV-TV06 |  |  |  | P1-TV-UI, P1-TV-WRITE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/19 | NOT_RUN |
| V3-NAV-AC21 | V3-NAV-012 | V3-NAV-TV09 |  |  |  | P1-TV-LOG, P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/20 | NOT_RUN |
| V3-NAV-AC22 | V3-NAV-013 | V3-NAV-TV08 |  |  |  | P1-TV-CONFIG, P1-TV-LINK | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/21 | NOT_RUN |
| V3-NAV-AC23 | V3-NAV-013 | V3-NAV-TV08 |  |  |  | P1-TV-CONFIG, P1-TV-LINK | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/22 | NOT_RUN |
| V3-NAV-AC24 | V3-NAV-014 | V3-NAV-TV09 |  |  |  | P1-TV-LOG, P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/23 | NOT_RUN |
| V3-NAV-AC25 | V3-NAV-015 | V3-NAV-TV10 |  |  |  | P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/24 | NOT_RUN |
| V3-NAV-AC26 | V3-NAV-016 | V3-NAV-TV10 |  |  |  | P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_NAV_Review_Revision.json/acceptance_criteria/25 | NOT_RUN |

## TV trace (136 rows)
| TV | Scope | Active AC | Conditional AC | Context AC | Deferred AC | Parent gate | Source pointer | Execution |
|---|---|---|---|---|---|---|---|---|
| V3-MTL-TV01 | CANDIDATE | V3-MTL-AC06, V3-MTL-AC19, V3-MTL-AC22 |  | V3-MTL-AC02 |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/technical_verification/0 | NOT_RUN |
| V3-MTL-TV02 | CANDIDATE | V3-MTL-AC03, V3-MTL-AC07, V3-MTL-AC17 |  |  |  | P1-TV-GAME, P1-TV-RESOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/technical_verification/1 | NOT_RUN |
| V3-MTL-TV03 | CANDIDATE | V3-MTL-AC03, V3-MTL-AC07, V3-MTL-AC17 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/technical_verification/2 | NOT_RUN |
| V3-MTL-TV04 | CANDIDATE | V3-MTL-AC07, V3-MTL-AC08, V3-MTL-AC11, V3-MTL-AC18, V3-MTL-AC23 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/technical_verification/3 | NOT_RUN |
| V3-MTL-TV05 | CANDIDATE | V3-MTL-AC05, V3-MTL-AC09, V3-MTL-AC10, V3-MTL-AC12, V3-MTL-AC16, V3-MTL-AC21, V3-MTL-AC28 |  |  |  | P1-TV-GAME, P1-TV-RIGHTS | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/technical_verification/4 | NOT_RUN |
| V3-MTL-TV06 | CANDIDATE | V3-MTL-AC03, V3-MTL-AC09, V3-MTL-AC12, V3-MTL-AC16, V3-MTL-AC28 |  |  |  | P1-TV-GAME, P1-TV-RESOURCE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/technical_verification/5 | NOT_RUN |
| V3-MTL-TV07 | CANDIDATE | V3-MTL-AC09, V3-MTL-AC15, V3-MTL-AC18, V3-MTL-AC20, V3-MTL-AC26, V3-MTL-AC28 |  |  |  | P1-TV-RIGHTS | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/technical_verification/6 | NOT_RUN |
| V3-MTL-TV08 | CANDIDATE | V3-MTL-AC14, V3-MTL-AC27 |  |  |  | P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/technical_verification/7 | NOT_RUN |
| V3-MTL-TV09 | CANDIDATE | V3-MTL-AC01, V3-MTL-AC04, V3-MTL-AC08, V3-MTL-AC14, V3-MTL-AC17, V3-MTL-AC21, V3-MTL-AC24, V3-MTL-AC25 |  | V3-MTL-AC13 |  | P1-TV-SOURCE, P1-TV-CONFIG | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/technical_verification/8 | NOT_RUN |
| V3-MTL-TV10 | CANDIDATE | V3-MTL-AC15, V3-MTL-AC27 |  |  |  | P1-TV-CONFIG, P1-TV-RIGHTS, P1-TV-WRITE | INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json/technical_verification/9 | NOT_RUN |
| V3-CS-TV01 | CANDIDATE | V3-CS-AC01, V3-CS-AC02, V3-CS-AC05, V3-CS-AC15, V3-CS-AC24 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/0 | NOT_RUN |
| V3-CS-TV02 | CANDIDATE | V3-CS-AC07, V3-CS-AC24 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/1 | NOT_RUN |
| V3-CS-TV03 | CANDIDATE | V3-CS-AC02, V3-CS-AC03, V3-CS-AC04, V3-CS-AC06, V3-CS-AC23 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/2 | NOT_RUN |
| V3-CS-TV04 | CANDIDATE | V3-CS-AC06, V3-CS-AC08, V3-CS-AC19, V3-CS-AC25 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/3 | NOT_RUN |
| V3-CS-TV05 | CANDIDATE | V3-CS-AC09, V3-CS-AC10, V3-CS-AC25 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/4 | NOT_RUN |
| V3-CS-TV06 | CANDIDATE | V3-CS-AC10, V3-CS-AC11, V3-CS-AC17, V3-CS-AC19, V3-CS-AC26 | V3-CS-AC17 |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/5 | NOT_RUN |
| V3-CS-TV07 | CANDIDATE | V3-CS-AC12 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/6 | NOT_RUN |
| V3-CS-TV08 | CANDIDATE | V3-CS-AC13, V3-CS-AC26 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/7 | NOT_RUN |
| V3-CS-TV09 | CANDIDATE | V3-CS-AC14 |  | V3-CS-AC03 |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/8 | NOT_RUN |
| V3-CS-TV10 | CANDIDATE | V3-CS-AC16, V3-CS-AC27 |  |  |  | P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/9 | NOT_RUN |
| V3-CS-TV11 | CANDIDATE | V3-CS-AC15, V3-CS-AC28 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/10 | NOT_RUN |
| V3-CS-TV12 | CANDIDATE | V3-CS-AC17, V3-CS-AC20, V3-CS-AC21, V3-CS-AC28 | V3-CS-AC17, V3-CS-AC20 | V3-CS-AC01 |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/11 | NOT_RUN |
| V3-CS-TV13 | CANDIDATE | V3-CS-AC17, V3-CS-AC18, V3-CS-AC27 | V3-CS-AC17 |  |  | P1-TV-LOG, P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/12 | NOT_RUN |
| V3-CS-TV14 | CANDIDATE | V3-CS-AC16, V3-CS-AC18, V3-CS-AC19, V3-CS-AC20, V3-CS-AC22, V3-CS-AC27 |  |  |  | P1-TV-GAME, P1-TV-CONFIG, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/13 | NOT_RUN |
| V3-BA-TV01 | CANDIDATE | V3-BA-AC01, V3-BA-AC02, V3-BA-AC14, V3-BA-AC20, V3-BA-AC23 |  |  |  | P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/14 | NOT_RUN |
| V3-BA-TV02 | CANDIDATE | V3-BA-AC02, V3-BA-AC04, V3-BA-AC14, V3-BA-AC23 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/15 | NOT_RUN |
| V3-BA-TV03 | CANDIDATE | V3-BA-AC03, V3-BA-AC04, V3-BA-AC05, V3-BA-AC06, V3-BA-AC24 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/16 | NOT_RUN |
| V3-BA-TV04 | CANDIDATE | V3-BA-AC06, V3-BA-AC07, V3-BA-AC08, V3-BA-AC25 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/17 | NOT_RUN |
| V3-BA-TV05 | CANDIDATE | V3-BA-AC09, V3-BA-AC26 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/18 | NOT_RUN |
| V3-BA-TV06 | CANDIDATE | V3-BA-AC10, V3-BA-AC25 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/19 | NOT_RUN |
| V3-BA-TV07 | CANDIDATE | V3-BA-AC11, V3-BA-AC26 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/20 | NOT_RUN |
| V3-BA-TV08 | CANDIDATE | V3-BA-AC12, V3-BA-AC27 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/21 | NOT_RUN |
| V3-BA-TV09 | CANDIDATE | V3-BA-AC13, V3-BA-AC27 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/22 | NOT_RUN |
| V3-BA-TV10 | CANDIDATE | V3-BA-AC16, V3-BA-AC28 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/23 | NOT_RUN |
| V3-BA-TV11 | CANDIDATE | V3-BA-AC17, V3-BA-AC28 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/24 | NOT_RUN |
| V3-BA-TV12 | CANDIDATE | V3-BA-AC15, V3-BA-AC18, V3-BA-AC20, V3-BA-AC29, V3-BA-AC30 |  | V3-BA-AC22 |  | P1-TV-GAME, P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/25 | NOT_RUN |
| V3-BA-TV13 | CANDIDATE | V3-BA-AC19, V3-BA-AC29 |  |  |  | P1-TV-GAME, P1-TV-WRITE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/26 | NOT_RUN |
| V3-BA-TV14 | CANDIDATE | V3-BA-AC21, V3-BA-AC30 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_CS_BA_Review_Revision.json/technical_verification/27 | NOT_RUN |
| V3-AMM-TV01 | CANDIDATE | V3-AMM-AC01, V3-AMM-AC25 |  |  |  | P1-TV-SOURCE, P1-TV-CONFIG | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/0 | NOT_RUN |
| V3-AMM-TV02 | CANDIDATE | V3-AMM-AC02, V3-AMM-AC25 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/1 | NOT_RUN |
| V3-AMM-TV03 | CANDIDATE | V3-AMM-AC03, V3-AMM-AC08, V3-AMM-AC10, V3-AMM-AC14, V3-AMM-AC21, V3-AMM-AC26 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/2 | NOT_RUN |
| V3-AMM-TV04 | CANDIDATE | V3-AMM-AC04, V3-AMM-AC19, V3-AMM-AC27 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/3 | NOT_RUN |
| V3-AMM-TV05 | CANDIDATE | V3-AMM-AC04, V3-AMM-AC27 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/4 | NOT_RUN |
| V3-AMM-TV06 | CANDIDATE | V3-AMM-AC05, V3-AMM-AC20, V3-AMM-AC27 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/5 | NOT_RUN |
| V3-AMM-TV07 | CANDIDATE | V3-AMM-AC06, V3-AMM-AC21, V3-AMM-AC27 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/6 | NOT_RUN |
| V3-AMM-TV08 | CANDIDATE | V3-AMM-AC07, V3-AMM-AC08, V3-AMM-AC14, V3-AMM-AC19, V3-AMM-AC28 | V3-AMM-AC08, V3-AMM-AC14, V3-AMM-AC19 |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/7 | NOT_RUN |
| V3-AMM-TV09 | CANDIDATE | V3-AMM-AC09, V3-AMM-AC15, V3-AMM-AC26, V3-AMM-AC28, V3-AMM-AC30 | V3-AMM-AC30 | V3-AMM-AC10 |  | P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/8 | NOT_RUN |
| V3-AMM-TV10 | CANDIDATE | V3-AMM-AC11, V3-AMM-AC12, V3-AMM-AC13, V3-AMM-AC19, V3-AMM-AC20, V3-AMM-AC29 | V3-AMM-AC11, V3-AMM-AC12, V3-AMM-AC13, V3-AMM-AC19, V3-AMM-AC20, V3-AMM-AC29 | V3-AMM-AC24 |  | P1-TV-GAME, P1-TV-WRITE, P1-TV-PACKAGE | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/9 | NOT_RUN |
| V3-AMM-TV11 | CANDIDATE | V3-AMM-AC17, V3-AMM-AC31 | V3-AMM-AC17 |  |  | P1-TV-INSTALL, P1-TV-AUTH, P1-TV-PATH, P1-TV-WRITE | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/10 | NOT_RUN |
| V3-AMM-TV12 | CANDIDATE | V3-AMM-AC17, V3-AMM-AC18, V3-AMM-AC31, V3-AMM-AC32 | V3-AMM-AC17 | V3-AMM-AC24 |  | P1-TV-AUTH, P1-TV-WRITE, P1-TV-SOURCE | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/11 | NOT_RUN |
| V3-AMM-TV13 | CANDIDATE | V3-AMM-AC18, V3-AMM-AC31, V3-AMM-AC32 |  |  |  | P1-TV-WRITE, P1-TV-CONFIG, P1-TV-LOG | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/12 | NOT_RUN |
| V3-AMM-TV14 | CANDIDATE | V3-AMM-AC30 |  |  |  | P1-TV-SOURCE, P1-TV-LOG | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/13 | NOT_RUN |
| V3-AMM-TV15 | CANDIDATE | V3-AMM-AC16, V3-AMM-AC22, V3-AMM-AC33, V3-AMM-AC34 |  | V3-AMM-AC23 |  | P1-TV-SOURCE, P1-TV-CONFIG, P1-TV-LOG | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/14 | NOT_RUN |
| V3-AMM-TV16 | CANDIDATE | V3-AMM-AC12, V3-AMM-AC13, V3-AMM-AC29, V3-AMM-AC34 | V3-AMM-AC12, V3-AMM-AC13, V3-AMM-AC34 |  |  | P1-TV-RIGHTS | INV-FIX-06-12_V3_AMM_Review_Revision.json/technical_verification/15 | NOT_RUN |
| V3-BAA-TV01 | CANDIDATE | V3-BAA-AC01, V3-BAA-AC02, V3-BAA-AC27 |  |  |  | P1-TV-SOURCE, P1-TV-SEARCH | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/0 | NOT_RUN |
| V3-BAA-TV02 | CANDIDATE | V3-BAA-AC03, V3-BAA-AC04, V3-BAA-AC28 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/1 | NOT_RUN |
| V3-BAA-TV03 | CANDIDATE | V3-BAA-AC03, V3-BAA-AC28 |  |  |  | P1-TV-WRITE, P1-TV-GAME, P1-TV-CONFIG | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/2 | NOT_RUN |
| V3-BAA-TV04 | CANDIDATE | V3-BAA-AC05, V3-BAA-AC29 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/3 | NOT_RUN |
| V3-BAA-TV05 | CANDIDATE | V3-BAA-AC06, V3-BAA-AC07, V3-BAA-AC29 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/4 | NOT_RUN |
| V3-BAA-TV06 | CANDIDATE | V3-BAA-AC08, V3-BAA-AC30 |  |  |  | P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/5 | NOT_RUN |
| V3-BAA-TV07 | CANDIDATE | V3-BAA-AC09, V3-BAA-AC19, V3-BAA-AC30 |  |  |  | P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/6 | NOT_RUN |
| V3-BAA-TV08 | CANDIDATE | V3-BAA-AC10, V3-BAA-AC31 |  |  |  | P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/7 | NOT_RUN |
| V3-BAA-TV09 | CANDIDATE | V3-BAA-AC11, V3-BAA-AC31 |  |  |  | P1-TV-RESOURCE, P1-TV-RIGHTS, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/8 | NOT_RUN |
| V3-BAA-TV10 | CANDIDATE | V3-BAA-AC12, V3-BAA-AC14, V3-BAA-AC32 | V3-BAA-AC12, V3-BAA-AC14, V3-BAA-AC32 |  |  | P1-TV-GAME, P1-TV-WRITE, P1-TV-PACKAGE | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/9 | NOT_RUN |
| V3-BAA-TV11 | CANDIDATE | V3-BAA-AC13, V3-BAA-AC33 |  |  |  | P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/10 | NOT_RUN |
| V3-BAA-TV12 | CANDIDATE | V3-BAA-AC14, V3-BAA-AC15, V3-BAA-AC16, V3-BAA-AC24, V3-BAA-AC34, V3-BAA-AC35 | V3-BAA-AC14, V3-BAA-AC35 | V3-BAA-AC17 |  | P1-TV-WRITE, P1-TV-AUTH, P1-TV-CONFIG, P1-TV-LOG | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/11 | NOT_RUN |
| V3-BAA-TV13 | CANDIDATE | V3-BAA-AC18, V3-BAA-AC19, V3-BAA-AC33, V3-BAA-AC36 |  |  |  | P1-TV-WRITE, P1-TV-SOURCE, P1-TV-GAME | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/12 | NOT_RUN |
| V3-BAA-TV14 | CANDIDATE | V3-BAA-AC20, V3-BAA-AC37 |  |  |  | P1-TV-WRITE, P1-TV-AUTH, P1-TV-SOURCE | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/13 | NOT_RUN |
| V3-BAA-TV15 | CANDIDATE | V3-BAA-AC21, V3-BAA-AC38 | V3-BAA-AC38 |  |  | P1-TV-LOG, P1-TV-UI | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/14 | NOT_RUN |
| V3-BAA-TV16 | CANDIDATE | V3-BAA-AC22, V3-BAA-AC38 |  | V3-BAA-AC26 |  | P1-TV-WRITE, P1-TV-CONFIG, P1-TV-LOG | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/15 | NOT_RUN |
| V3-BAA-TV17 | CANDIDATE | V3-BAA-AC23, V3-BAA-AC39 |  | V3-BAA-AC26 |  | P1-TV-WRITE, P1-TV-SOURCE, P1-TV-CONFIG | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/16 | NOT_RUN |
| V3-BAA-TV18 | CANDIDATE | V3-BAA-AC20, V3-BAA-AC24, V3-BAA-AC25, V3-BAA-AC35, V3-BAA-AC37, V3-BAA-AC40 | V3-BAA-AC20, V3-BAA-AC24, V3-BAA-AC40 |  |  | P1-TV-AUTH, P1-TV-WRITE, P1-TV-PATH | INV-FIX-06-12_V3_BAA_Review_Revision.json/technical_verification/17 | NOT_RUN |
| V3-AL-TV01 | CANDIDATE | V3-AL-AC02, V3-AL-AC27 |  |  |  | P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/0 | NOT_RUN |
| V3-AL-TV02 | CANDIDATE | V3-AL-AC05, V3-AL-AC27 |  |  |  | P1-TV-GAME, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/1 | NOT_RUN |
| V3-AL-TV03 | CANDIDATE | V3-AL-AC01, V3-AL-AC02, V3-AL-AC11, V3-AL-AC25, V3-AL-AC27 |  |  |  | P1-TV-LOC2, P1-TV-GAME | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/2 | NOT_RUN |
| V3-AL-TV04 | CANDIDATE | V3-AL-AC03, V3-AL-AC04, V3-AL-AC07, V3-AL-AC28 |  |  |  | P1-TV-CONFIG, P1-TV-RIGHTS | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/3 | NOT_RUN |
| V3-AL-TV05 | CANDIDATE | V3-AL-AC10, V3-AL-AC11, V3-AL-AC31 |  |  |  | P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/4 | NOT_RUN |
| V3-AL-TV06 | CANDIDATE | V3-AL-AC06, V3-AL-AC08, V3-AL-AC14, V3-AL-AC30 |  |  |  | P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/5 | NOT_RUN |
| V3-AL-TV07 | CANDIDATE | V3-AL-AC06, V3-AL-AC07, V3-AL-AC09, V3-AL-AC14, V3-AL-AC19, V3-AL-AC21, V3-AL-AC29, V3-AL-AC30 |  |  |  | P1-TV-LOC2, P1-TV-CONFIG | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/6 | NOT_RUN |
| V3-AL-TV08 | CANDIDATE | V3-AL-AC13, V3-AL-AC20, V3-AL-AC32, V3-AL-AC37 |  |  |  | P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/7 | NOT_RUN |
| V3-AL-TV09 | CANDIDATE | V3-AL-AC13, V3-AL-AC32, V3-AL-AC33 |  |  |  | P1-TV-LOC2, P1-TV-CONFIG | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/8 | NOT_RUN |
| V3-AL-TV10 | CANDIDATE | V3-AL-AC20, V3-AL-AC26, V3-AL-AC37, V3-AL-AC42 | V3-AL-AC20, V3-AL-AC26, V3-AL-AC37 |  |  | P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/9 | NOT_RUN |
| V3-AL-TV11 | CANDIDATE | V3-AL-AC19, V3-AL-AC21, V3-AL-AC26, V3-AL-AC36, V3-AL-AC38, V3-AL-AC42 | V3-AL-AC19, V3-AL-AC21, V3-AL-AC26, V3-AL-AC36 | V3-AL-AC33 |  | P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/10 | NOT_RUN |
| V3-AL-TV12 | CANDIDATE | V3-AL-AC20, V3-AL-AC37 |  |  |  | P1-TV-LOC2, P1-TV-GAME | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/11 | NOT_RUN |
| V3-AL-TV13 | CANDIDATE | V3-AL-AC15, V3-AL-AC16, V3-AL-AC17, V3-AL-AC21, V3-AL-AC34, V3-AL-AC35, V3-AL-AC38 | V3-AL-AC15, V3-AL-AC16, V3-AL-AC17, V3-AL-AC21, V3-AL-AC34, V3-AL-AC38 |  |  | P1-TV-AUTH, P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/12 | NOT_RUN |
| V3-AL-TV14 | CANDIDATE | V3-AL-AC16, V3-AL-AC17, V3-AL-AC35 | V3-AL-AC17 |  |  | P1-TV-AUTH, P1-TV-LOC2, P1-TV-LOG | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/13 | NOT_RUN |
| V3-AL-TV15 | CANDIDATE | V3-AL-AC23, V3-AL-AC40, V3-AL-AC42 | V3-AL-AC42 | V3-AL-AC24, V3-AL-AC26 |  | P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/14 | NOT_RUN |
| V3-AL-TV16 | CANDIDATE | V3-AL-AC12, V3-AL-AC19, V3-AL-AC22, V3-AL-AC25, V3-AL-AC32, V3-AL-AC39 | V3-AL-AC25, V3-AL-AC32 |  |  | P1-TV-LOC2, P1-TV-SOURCE | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/15 | NOT_RUN |
| V3-AL-TV17 | CANDIDATE | V3-AL-AC18, V3-AL-AC36 |  |  |  | P1-TV-LOC2 | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/16 | NOT_RUN |
| V3-AL-TV18 | CANDIDATE | V3-AL-AC15, V3-AL-AC28, V3-AL-AC34, V3-AL-AC41 | V3-AL-AC28 |  |  | P1-TV-RIGHTS | INV-FIX-06-12_V3_AL_Review_Revision.json/technical_verification/17 | NOT_RUN |
| V3-PH-TV01 | CANDIDATE | V3-PH-AC01, V3-PH-AC27 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/0 | NOT_RUN |
| V3-PH-TV02 | CANDIDATE | V3-PH-AC02, V3-PH-AC27 | V3-PH-AC27 |  |  | P1-TV-SAVE, P1-TV-SOURCE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/1 | NOT_RUN |
| V3-PH-TV03 | CANDIDATE | V3-PH-AC03, V3-PH-AC05, V3-PH-AC28 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/2 | NOT_RUN |
| V3-PH-TV04 | CANDIDATE | V3-PH-AC04 |  | V3-PH-AC05, V3-PH-AC28 |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/3 | NOT_RUN |
| V3-PH-TV05 | CANDIDATE | V3-PH-AC06, V3-PH-AC07, V3-PH-AC08, V3-PH-AC16, V3-PH-AC29 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/4 | NOT_RUN |
| V3-PH-TV06 | CANDIDATE | V3-PH-AC09, V3-PH-AC10, V3-PH-AC30 | V3-PH-AC30 |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/5 | NOT_RUN |
| V3-PH-TV07 | CANDIDATE | V3-PH-AC11, V3-PH-AC12, V3-PH-AC30 | V3-PH-AC30 |  |  | P1-TV-SAVE, P1-TV-GAME | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/6 | NOT_RUN |
| V3-PH-TV08 | CANDIDATE | V3-PH-AC13, V3-PH-AC14, V3-PH-AC15, V3-PH-AC31 |  |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/7 | NOT_RUN |
| V3-PH-TV09 | CANDIDATE | V3-PH-AC17, V3-PH-AC32 |  |  |  | P1-TV-SAVE, P1-TV-GAME, P1-TV-SOURCE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/8 | NOT_RUN |
| V3-PH-TV10 | CANDIDATE | V3-PH-AC18, V3-PH-AC33 |  |  |  | P1-TV-SAVE, P1-TV-GAME | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/9 | NOT_RUN |
| V3-PH-TV11 | CANDIDATE | V3-PH-AC19, V3-PH-AC34 |  |  |  | P1-TV-SAVE, P1-TV-GAME | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/10 | NOT_RUN |
| V3-PH-TV12 | CANDIDATE | V3-PH-AC20, V3-PH-AC21, V3-PH-AC22, V3-PH-AC23, V3-PH-AC34, V3-PH-AC35 | V3-PH-AC34 |  |  | P1-TV-SAVE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/11 | NOT_RUN |
| V3-PH-TV13 | CANDIDATE | V3-PH-AC01, V3-PH-AC25, V3-PH-AC27, V3-PH-AC36 |  |  |  | P1-TV-SAVE, P1-TV-WRITE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/12 | NOT_RUN |
| V3-PH-TV14 | CANDIDATE | V3-PH-AC25, V3-PH-AC36 | V3-PH-AC25, V3-PH-AC36 | V3-PH-AC03 |  | P1-TV-SAVE, P1-TV-CONFIG | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/13 | NOT_RUN |
| V3-PH-TV15 | DEFERRED |  |  |  | V3-PH-AC25, V3-PH-AC36 | P1-TV-SAVE, P1-TV-LOG | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/14 | NOT_RUN |
| V3-PH-TV16 | CANDIDATE | V3-PH-AC35 | V3-PH-AC35 |  |  | P1-TV-SAVE, P1-TV-LOG | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/15 | NOT_RUN |
| V3-PH-TV17 | CANDIDATE | V3-PH-AC37 |  | V3-PH-AC26 |  | P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/16 | NOT_RUN |
| V3-PH-TV18 | CANDIDATE | V3-PH-AC24, V3-PH-AC26, V3-PH-AC38 |  | V3-PH-AC23 |  | P1-TV-UI, P1-TV-CONFIG | INV-FIX-06-12_V3_PH_Review_Revision.json/technical_verification/17 | NOT_RUN |
| V3-PERF-TV01 | CANDIDATE | V3-PERF-AC01, V3-PERF-AC02, V3-PERF-AC03, V3-PERF-AC04 | V3-PERF-AC03, V3-PERF-AC04 |  |  | P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/0 | NOT_RUN |
| V3-PERF-TV02 | CANDIDATE | V3-PERF-AC03, V3-PERF-AC04 |  |  |  | P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/1 | NOT_RUN |
| V3-PERF-TV03 | CANDIDATE | V3-PERF-AC05 |  |  |  | P1-TV-LOG, P1-TV-UI | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/2 | NOT_RUN |
| V3-PERF-TV04 | CANDIDATE | V3-PERF-AC06 |  |  |  | P1-TV-PATH, P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/3 | NOT_RUN |
| V3-PERF-TV05 | CANDIDATE | V3-PERF-AC07, V3-PERF-AC08 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/4 | NOT_RUN |
| V3-PERF-TV06 | CANDIDATE | V3-PERF-AC09, V3-PERF-AC10 |  |  |  | P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/5 | NOT_RUN |
| V3-PERF-TV07 | CANDIDATE | V3-PERF-AC11, V3-PERF-AC12 |  |  |  | P1-TV-SEARCH | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/6 | NOT_RUN |
| V3-PERF-TV08 | CANDIDATE | V3-PERF-AC13, V3-PERF-AC14, V3-PERF-AC15 |  |  |  | P1-TV-SOURCE, P1-TV-CONFIG | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/7 | NOT_RUN |
| V3-PERF-TV09 | CANDIDATE | V3-PERF-AC16 |  |  |  | P1-TV-RESOURCE, P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/8 | NOT_RUN |
| V3-PERF-TV10 | CANDIDATE | V3-PERF-AC17 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/9 | NOT_RUN |
| V3-PERF-TV11 | CANDIDATE | V3-PERF-AC18, V3-PERF-AC19 |  |  |  | P1-TV-RESOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/10 | NOT_RUN |
| V3-PERF-TV12 | CANDIDATE | V3-PERF-AC20, V3-PERF-AC21, V3-PERF-AC22, V3-PERF-AC23 |  |  |  | P1-TV-LOG, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/11 | NOT_RUN |
| V3-PERF-TV13 | CANDIDATE | V3-PERF-AC24, V3-PERF-AC25, V3-PERF-AC26 |  |  |  | P1-TV-RESOURCE, P1-TV-SOURCE | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/12 | NOT_RUN |
| V3-PERF-TV14 | CANDIDATE | V3-PERF-AC28 |  |  |  | P1-TV-INSTALL, P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/13 | NOT_RUN |
| V3-PERF-TV15 | CANDIDATE | V3-PERF-AC27, V3-PERF-AC29, V3-PERF-AC30 | V3-PERF-AC29, V3-PERF-AC30 | V3-PERF-AC28 |  | P1-TV-GAME, P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/14 | NOT_RUN |
| V3-PERF-TV16 | CANDIDATE | V3-PERF-AC29, V3-PERF-AC30, V3-PERF-AC31, V3-PERF-AC32, V3-PERF-AC33 | V3-PERF-AC30 |  |  | P1-TV-LOG | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/15 | NOT_RUN |
| V3-PERF-TV17 | CANDIDATE | V3-PERF-AC32, V3-PERF-AC33, V3-PERF-AC35 | V3-PERF-AC32, V3-PERF-AC33 | V3-PERF-AC34 |  | P1-TV-GAME, P1-TV-SOURCE, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/16 | NOT_RUN |
| V3-PERF-TV18 | CANDIDATE | V3-PERF-AC34, V3-PERF-AC36 |  | V3-PERF-AC35 |  | P1-TV-CONFIG, P1-TV-WRITE | INV-FIX-06-12_V3_PERF_Review_Revision.json/technical_verification/17 | NOT_RUN |
| V3-NAV-TV01 | CANDIDATE | V3-NAV-AC01, V3-NAV-AC02 |  | V3-NAV-AC13 |  | P1-TV-LINK, P1-TV-CONFIG | INV-FIX-06-12_V3_NAV_Review_Revision.json/technical_verification/0 | NOT_RUN |
| V3-NAV-TV02 | CANDIDATE | V3-NAV-AC03, V3-NAV-AC04, V3-NAV-AC05, V3-NAV-AC06 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/technical_verification/1 | NOT_RUN |
| V3-NAV-TV03 | CANDIDATE | V3-NAV-AC07 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/technical_verification/2 | NOT_RUN |
| V3-NAV-TV04 | CANDIDATE | V3-NAV-AC12, V3-NAV-AC13, V3-NAV-AC14, V3-NAV-AC15, V3-NAV-AC17 |  |  |  | P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_NAV_Review_Revision.json/technical_verification/3 | NOT_RUN |
| V3-NAV-TV05 | CANDIDATE | V3-NAV-AC18 |  |  |  | P1-TV-SOURCE, P1-TV-LINK | INV-FIX-06-12_V3_NAV_Review_Revision.json/technical_verification/4 | NOT_RUN |
| V3-NAV-TV06 | CANDIDATE | V3-NAV-AC16, V3-NAV-AC19, V3-NAV-AC20 |  |  |  | P1-TV-WRITE, P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/technical_verification/5 | NOT_RUN |
| V3-NAV-TV07 | CANDIDATE | V3-NAV-AC08, V3-NAV-AC09, V3-NAV-AC10, V3-NAV-AC11 |  |  |  | P1-TV-UI | INV-FIX-06-12_V3_NAV_Review_Revision.json/technical_verification/6 | NOT_RUN |
| V3-NAV-TV08 | CANDIDATE | V3-NAV-AC22, V3-NAV-AC23 |  |  |  | P1-TV-CONFIG, P1-TV-LINK | INV-FIX-06-12_V3_NAV_Review_Revision.json/technical_verification/7 | NOT_RUN |
| V3-NAV-TV09 | CANDIDATE | V3-NAV-AC21, V3-NAV-AC24 |  |  |  | P1-TV-UI, P1-TV-LOG | INV-FIX-06-12_V3_NAV_Review_Revision.json/technical_verification/8 | NOT_RUN |
| V3-NAV-TV10 | CANDIDATE | V3-NAV-AC25, V3-NAV-AC26 |  |  |  | P1-TV-LINK, P1-TV-SOURCE | INV-FIX-06-12_V3_NAV_Review_Revision.json/technical_verification/9 | NOT_RUN |

## Source snapshot pins
- [INV-FIX-04-05_V3_COM_Review_Revision.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-04-05_V3_COM_Review_Revision.json) blob 713fb66ca769c06855520737449ed34760ed3380
- [INV-FIX-06-12_V3_MA_DRE_Review_Revision.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_MA_DRE_Review_Revision.json) blob e6a00a6ceaa8c6e880fc4406b8e261cc09ac305f
- [INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_GSE_MTL_Review_Revision.json) blob 13be67f042ffd168746e9f0bc6267b2483cf5dae
- [INV-FIX-06-12_V3_CS_BA_Review_Revision.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_CS_BA_Review_Revision.json) blob 457f647abe202e386c7b70b322a05db403177748
- [INV-FIX-06-12_V3_AMM_Review_Revision.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_AMM_Review_Revision.json) blob d2d5dedcf5f4a73df7cb453d7c60ae01a27c4630
- [INV-FIX-06-12_V3_BAA_Review_Revision.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_BAA_Review_Revision.json) blob 18c61b08b11e925624ea98a08b5eb91aaa7c6f45
- [INV-FIX-06-12_V3_AL_Review_Revision.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_AL_Review_Revision.json) blob 79c7c6fb231f9555334f0dcbb0d57076c7026d01
- [INV-FIX-06-12_V3_PH_Review_Revision.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_PH_Review_Revision.json) blob 0440913800d1f312da7f8c8120f4e3cbe2504ec3
- [INV-FIX-06-12_V3_PERF_Review_Revision.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_PERF_Review_Revision.json) blob 5e2909feca25f127c7bacc6ac03699a5cf3fa928
- [INV-FIX-06-12_V3_NAV_Review_Revision.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_NAV_Review_Revision.json) blob 6c4dc8f97c174ee102b3121290877dd054b95137

All 10 snapshot blob SHAs, unique counts, and all 754 exact source pointers verified. Prior FIX-31 sync evidence retained; not a fresh 14-page audit. No historical reconstruction/equivalence or technical PASS claimed.
