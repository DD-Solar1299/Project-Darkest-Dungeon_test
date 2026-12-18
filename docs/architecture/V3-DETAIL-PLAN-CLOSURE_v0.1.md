# V3 Detail Plan — 최종 논리 계약 승인 및 통합 종료 검수 v0.1
2026-12-07 KST | LOGICAL_DETAIL_COMPLETE_APPROVED / PHYSICAL_CONTRACT_AND_VERIFY_OPEN / TASKS_NOT_AUTHORIZED.

## 1. 종료 판정
사용자 지시: “AMM/BAA/AL 논리 계약 승인 후 EXT/ERR 통합 검수 및 V3 Detail Plan 마무리 진행.” 마지막 76/116/52 논리 계약 승인. 이전 COM/NAV, MA/DRE/GSE/MTL, CS/BA/PH/PERF 승인 계승. 전체 13영역 265 REQ/365 AC/141 TV 논리 상세 설계 완료. 물리 설계와 실제 구현·검증은 미완료; 승인되지 않은 물리 계약을 완료 처리하지 않는다. Tasks 시작, main 병합, 코드 변경, 제품 시험, 배포 승인 없음. 실제 구현 시작 범위만 동결하는 기존 운영 정책 유지.
[전수 종료 등록부](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7d1048b459e5082c248a1cb7f6bdfc2dd9095fba/docs/architecture/V3-DETAIL-CLOSURE-REGISTER_v0.1.json) blob 44b2d2bf4b7bf29bdfec7306ac60fa78d49aefa0. 265개 REQ별 문서·행/AC 행·원문 포인터, 365개 AC 및 141개 TV별 문서 행과 역할 관계, 32 미해결 선행 참조 발생건, 영역별 잔여 물리 게이트, EXT/ERR 상세 연결과 MP12 인계 포함. COM/NAV 35 REQ는 별도 REQ 표가 아니라 개별 AC 행의 REQ 연결 및 원문 trace로 확인. 세 후속 패키지는 별도 REQ 행도 대조.

## 2. 승인된 패키지 및 전수 검수
| 패키지 | REQ/AC/TV | 승인 |
| --- | --- | --- |
| COM/NAV | 35/42/15 | LOGICAL_APPROVED — 6871960eec26697349bb0c3df15a1a331627d7c6 |
| MA/DRE/GSE/MTL | 60/75/10 | LOGICAL_APPROVED — 42ed6cb15ad3ba5dde5a98fd142477b65abbbc81 |
| CS/BA/PH/PERF | 94/132/64 | LOGICAL_APPROVED — b670e96eb335a7df794a6c078c473a08aaac7057 |
| AMM/BAA/AL | 76/116/52 | LOGICAL_APPROVED — 580dae1ae4ad640df76cc8083949051b15e48e79 |
| 영역 | REQ | AC | TV | 논리 상태 |
| --- | --- | --- | --- | --- |
| COM 공통 분석 | 13 | 10 | 0 | 승인 완료 |
| NAV 메뉴 및 기능 연계 | 22 | 32 | 15 | 승인 완료 |
| MA 모드 분석 | 13 | 13 | 0 | 승인 완료 |
| DRE 데이터 관계 탐색 | 15 | 16 | 0 | 승인 완료 |
| GSE 게임 시스템 탐색 | 16 | 18 | 0 | 승인 완료 |
| MTL 모딩 기법 도감 | 16 | 28 | 10 | 승인 완료 |
| CS 전투 시뮬레이션 | 22 | 28 | 14 | 승인 완료 |
| BA 밸런스 분석 | 22 | 30 | 14 | 승인 완료 |
| PH 플레이 이력 | 26 | 38 | 18 | 승인 완료 |
| PERF 성능 분석 | 24 | 36 | 18 | 승인 완료 |
| AMM 고급 모드 관리 | 24 | 34 | 16 | 승인 완료 |
| BAA 일괄 조정 및 자동화 | 26 | 40 | 18 | 승인 완료 |
| AL 고급 Localization | 26 | 42 | 18 | 승인 완료 |

- 원문/계약 파일 15개 직접 재조회, 그중 사전 기록된 12개 blob 일치, 나머지 V2 상세 3개 실제 blob 기록.
- 전수 고유 ID 265/365/141; 총 771개. 문서별 ID 집합, REQ↔AC 링크 및 TV 참조 집합 대조 모두 일치. REQ↔AC 468건 양방향, 기존 역할 AC↔TV 508건 양방향, EXT AC↔TV 9건 양방향. 역사적 539 관계 지표는 다른 계산 기준으로 보존. 상세 문서의 TV 참조 집합 확인은 원문의 역할·조건을 새로 정의하지 않는다.
- 실제 기술 시험 0, PH-TV15 보류 유지. 140 활성 범위는 시험 통과 건수가 아니다. 역사 원문 82개/개별 관계 16개 예외와 32 미해결 선행 참조 발생건 유지.

## 3. EXT 통합 검수
기존 NAV017~022 / AC27~32 / TV11~15. 중복 발급 없이 기존 NAV에 포함. R002 6/6/5 및 9 연결 양방향 일치. 기존 R001 정책 및 MP11 참조.
| REQ | 계약 | AC | TV |
| --- | --- | --- | --- |
| V3-NAV-017 | 설정 내부에서 외부 링크·외부 애드온·내부 애드온·사용자 가이드 관리 | V3-NAV-AC27 | V3-NAV-TV11, V3-NAV-TV14 |
| V3-NAV-018 | 외부 링크 기본 ON, 나머지 세 종류 각각 기본 OFF | V3-NAV-AC28 | V3-NAV-TV11, V3-NAV-TV15 |
| V3-NAV-019 | 외부 애드온은 별도 실행 도구 등록 | V3-NAV-AC29 | V3-NAV-TV12 |
| V3-NAV-020 | 내부 애드온은 프로그램 확장 모듈 등록 | V3-NAV-AC30 | V3-NAV-TV13 |
| V3-NAV-021 | 사용자 가이드는 웹/로컬 문서 등록 및 조회 | V3-NAV-AC31 | V3-NAV-TV11, V3-NAV-TV15 |
| V3-NAV-022 | 비활성화 시 데이터 유지 | V3-NAV-AC32 | V3-NAV-TV14 |
설정 등록/수정/삭제/분류/정렬/개별 표시/활성화는 기존 A11/I11 책임 후보. Home은 유효+활성+개별 미숨김 투영만; 숨김 공간 미점유. 외부 링크 ON, 외부 애드온/내부 애드온/사용자 등록 가이드 각각 OFF. 비활성화/재시작에서 설정 및 순서 보존, 삭제 등록과 실제 파일 삭제 구분. 기본 도움말/제작자 가이드 및 MTL 기존 책임 유지. URL은 HTTP/HTTPS와 명시 클릭, 실행 도구는 경로·정확 identity/권한/권리·사용자 명시 실행, 미확인 시 차단. 내부 애드온은 호환성/권한 검증 전 로딩 금지; 등록·활성·실행·권한 분리. 실제 격리/launcher/broker/IPC/manifest/SDK/API/권한 저장/OS 보호 방식 미채택, 실행 권한 없음. V5 엔진과 V6 외부 I/O 범위 선구현 금지. MP11 EX01~09 기존 후보와 TV11~15 관계 유지, 실제 실행 NOT_RUN.
EXT의 선택적 비활성/미등록 자체는 오류가 아님. 기존 오류가 숨김 또는 비활성화만으로 해결되지는 않는다. 실제 실행 실패의 분류 및 집계 방식은 ERR 물리 계약에서 정한다.

## 4. ERR 통합 검수
기존 AMM 8개 및 BAA 8개, 신규 REQ/AC/TV 없음. 통합 인계 원문 AC/활성/조건부 TV 집합 16/16 일치.
| REQ | 기존 AC | 활성 TV | 조건부 TV |
| --- | --- | --- | --- |
| V3-AMM-003 | V3-AMM-AC03, V3-AMM-AC26 | V3-AMM-TV03, V3-AMM-TV09 | — |
| V3-AMM-004 | V3-AMM-AC04, V3-AMM-AC27 | V3-AMM-TV04, V3-AMM-TV05, V3-AMM-TV06, V3-AMM-TV07 | — |
| V3-AMM-007 | V3-AMM-AC07, V3-AMM-AC28 | V3-AMM-TV08, V3-AMM-TV09 | — |
| V3-AMM-008 | V3-AMM-AC08, V3-AMM-AC26 | V3-AMM-TV03, V3-AMM-TV08, V3-AMM-TV09 | V3-AMM-TV08 |
| V3-AMM-011 | V3-AMM-AC11, V3-AMM-AC29 | V3-AMM-TV10, V3-AMM-TV16 | V3-AMM-TV10 |
| V3-AMM-021 | V3-AMM-AC21 | V3-AMM-TV03, V3-AMM-TV07 | — |
| V3-AMM-022 | V3-AMM-AC22, V3-AMM-AC33 | V3-AMM-TV15 | — |
| V3-AMM-024 | V3-AMM-AC24, V3-AMM-AC34 | V3-AMM-TV15, V3-AMM-TV16 | V3-AMM-TV16 |
| V3-BAA-001 | V3-BAA-AC01, V3-BAA-AC27 | V3-BAA-TV01 | — |
| V3-BAA-002 | V3-BAA-AC02, V3-BAA-AC27 | V3-BAA-TV01 | — |
| V3-BAA-013 | V3-BAA-AC13, V3-BAA-AC33 | V3-BAA-TV11, V3-BAA-TV13 | — |
| V3-BAA-018 | V3-BAA-AC18, V3-BAA-AC33, V3-BAA-AC36 | V3-BAA-TV11, V3-BAA-TV13 | — |
| V3-BAA-019 | V3-BAA-AC19, V3-BAA-AC36 | V3-BAA-TV07, V3-BAA-TV13 | — |
| V3-BAA-020 | V3-BAA-AC20, V3-BAA-AC37 | V3-BAA-TV14, V3-BAA-TV18 | V3-BAA-TV18 |
| V3-BAA-022 | V3-BAA-AC22, V3-BAA-AC38 | V3-BAA-TV15, V3-BAA-TV16 | V3-BAA-TV15 |
| V3-BAA-023 | V3-BAA-AC23, V3-BAA-AC39 | V3-BAA-TV17 | — |
A19/I12 기존 진단/오류 상태 사용, Home·상태바·로그는 동일 미해결 projection; 신규 오류 저장소 금지. 8개 유형: 경로/데이터/모드/모드 관리/스킨/번역/Workspace/Export. Warning 분리. 같은 원인+정확 대상 미해결 중복 방지; 실제 key·생명주기/저장/재검사 계약은 미정. NM109 정확한 오류 행과 대상 전달; NM028 Export 출발지 구분. AMM 원인·근거·해결 후보, BAA 대상 고정 및 Dry Run → A14 검증 → 명시 승인 → A13 Workspace 적용 → 실제 결과 대조/재검사. 후보 생성·로그 삭제·숨김·취소·부분 실패만으로 해결 판정 금지. 실제 적용과 rollback/복구 결과, SAVE_BLOCK/EXPORT_BLOCK 독립. 기존 16개 연결에 상세 fixture 후보가 포함됐지만 제품 시험은 NOT_RUN. EXT/ERR 겹치는 실패는 기존 오류 상태에서 권한/지원 및 원인 확인 후 표현, 신규 대분류 또는 오류 유형 자동 생성 없음.

## 5. 영역 간 책임 및 아키텍처 검수
기존 논리 모듈 40개/호출 관계 97개, 허용 목록 일치, 위상 방문 40개로 순환 0. MP05/07/11의 기존 25개 flow 예제에서 허용 관계 밖 호출 0. 13개 V3 영역 기존 앵커에 잘못된 모듈 참조 0. 기존 259 REQ와 EXT6 합계 265. 이 검사는 논리 원문과 등록 예제에 대한 검사이며 실제 AST/DI/dispatch/physical graph 검사는 아님.
| 영역 | 기존 모듈 앵커(후보) | 책임 경계 |
| --- | --- | --- |
| COM | A04, A14, A19, D01, D02, I12, X01 | 분석 입력 고정/출처/revision, 가상값과 실제값 분리 |
| MA | A04, A08, A15, D01, D02 | 파일·데이터 비교와 근거; 자동 병합/설치 금지 |
| DRE | A04, A08, D02 | 추론과 입증된 관계 분리; 참조 존재≠필수 선행 |
| GSE | A04, A08, D02, D03 | 실증 없는 규칙 확정 금지 |
| MTL | A06, A08, A11, A19, D02 | 기법·근거·revision·권리; 저장 위치 및 스키마 미확정 |
| CS | A06, A08, D01, D03 | 실제 게임/Save 변경 금지; 공식 계산식 실증 |
| BA | A04, A06, D01, D03, A18 | 분모·조건·계산 근거; 가상 비교 결과 |
| AMM | A15, A04, A08, A14, A19 | 프로필/순서/동기화 계획과 실제 적용 분리; A05 기술 게이트와 혼동 금지 |
| BAA | A13, A14, A15, A16, I12, D03 | A0~A5 승인 경계, Dry-run→재검증→명시 승인; 예약/상주/무인 금지 |
| AL | A07, A11, A13, A14, I06, I13 | 후보 자동 적용 금지, 보호 토큰/권한/외부 전송 분리 |
| PH | A06, A18, D01, D03, S01 | V2 Report/Save 계약 소비; PH-TV15 보류, 지속 수집 금지 |
| PERF | A19, I12, D03 | 측정/제품 기능 수락 분리, 게임 프로세스 계측 미승인 |
| NAV | P01, P02, A09, A10, A11 | 기존 승인 메뉴 10/57, route/구체 상태 상세 별도 |
현행 overlay는 NAV10/55(과거 10/57 표현 대체), PERF018 실제 게임 계측 P2·사용자 승인 및 검증된 외부 안전 계측만. MA 공통 분석을 Mod Manager/Creator에서 소비; DRE 관계 증거→GSE 규칙 근거→CS 가상 결과→BA 분석 제안; MTL 검수된 기법 관리; PH ReportDataset 공유; PERF 정확성 독립 검증. 이는 데이터 전달의 논리적 흐름이지 신규 직접 호출이나 모든 기능의 순차 실행 의무가 아니다. 외부 설정 변경·Workspace 적용·게임 Export·문서 Export는 서로 다른 승인/책임. 원본4종·Save RO. A13 단일 게임 데이터 쓰기, A14 검증, A17 Custom Mod Export, A18 문서 출력, A19/I12 진단. P02 직접 DB/Parser/저장 접근 금지. 순환 호출, 새 모듈·간선, 중복 엔진/저장소 신설 승인 0.

## 6. 잔여 물리 계약 및 게이트
13영역의 exact API/DTO, 저장 구조, DI/Route, 실행/성능 한계, 증거 및 종료 기준은 아래 등록. 이 등록은 구현 계약 확정이 아니라 누락 방지 및 업무 인계; 각 관련 V2 실제 capability와 권한 증거, 별도 구현 승인 필요.
| 영역 | 책임 참조 | 물리 계약 범위 | 종료 증거 |
| --- | --- | --- | --- |
| COM | MP05/A04/A14/A19; MP03; H06/H08/H18 | Exact scope/identity, revision and evidence, result/status/capability and rule/coverage contracts | Reconcile approved shared types with actual V2 code; exact interface signatures, schema and generation/approval boundaries; typed fixture tests |
| NAV | MP06/A09/A11; H13/H15/H16/H18/H20 | Exact Route/Back/dirty/context; V2 19 directions, NM009, EXT registry; real migration | DP2-03 actual route IDs and Qt layout/keyboard/IME, back state, stale target and copy/verify/activate migrations |
| MA | MP02/A04/A08/A15; H18/H29 | Shared composition/diff, compare identity/coverage and 7 labels; no duplicate engine | V2 MM + real snapshot/index/MA shared API; A05 verified override before effective claims |
| DRE | MP02/A04/A08/D02; H06/H18 | Typed relation/query/index edges, path identity, bounds and coverage | Verified direct/reverse index and V2 relation contracts; cycle/partial/cancel, deterministic depth and resource budget |
| GSE | MP02/A04/A08/D02/D03; H18/H33 | Condition/rule/evidence, verified units/formulas/order/RNG/virtual state | Rule corpus and actual DD1 evidence; no unsupported formula; scoped real game verification separately |
| MTL | MP02/A06/A08/A11/A19; H18/H32 | Technique/case IDs, review/tests/provenance/rights and durable data | V2 creator/guide and storage schema/backup migration; actual TV01–10 evidence and rights before reuse |
| CS | MP02/A06/A08/D01/D03; H18/H33 | Virtual formation/identity/skill action and step result; exact formula/AI/RNG | V2 HERO/MON build support; verify slots/occupancy, damage/heal separately; dummy only PROT0 fixed, other traits review; TV01–14 per supported modes |
| BA | MP02/A04/A06/D01/D03/A18; H18 | Metric definition/denominator/normalization/comparison and virtual proposal | Verified CS/GSE/MA/RPT inputs, comparison eligibility, no mandatory score; BAA proposal transfer only; TV01–14 |
| PH | MP02/A06/A18/D01/D03/S01; H17/H18/H21/H30 | Manual Save read, exact campaign/instance and observed history, shared ReportDataset | A06 actual matched authorized Save/DSON evidence; DP2-08 report/Save comparison; TV01–14/16–18; TV15 deferred no activation |
| PERF | MP02/A19/I12/D03; H18/H26/H27 | Measurement profile/sample/benchmark/correctness; external game P2 | Actual supported OS metrics and timing targets/repeats/correctness; A02/A03 as relevant; PERF018 explicit external safe measurement approval, no hooks |
| AMM | MP02/A15/A04/A08/A14/A19; H18/H19/H29 | Source order/constraints/order proposal and external sync preview/backup/recovery | A05 verified actual manager API/format and nonprotected target, reread, rollback; candidate-only optimization until proven; no automatic change |
| BAA | MP02/A13/A14/A15/A16/I12/D03; H09/H14/H19 | Scope/rule/DryRun/approval/revision/commit/recheck/undo | V2 supported edit/ownership; A01 Windows safe write and transaction recovery proof; A0–A5 independent, no unattended change |
| AL | MP02/A07/A11/A13/A14/I06/I13; H18/H28/H32 | Exact identity/hash/token rules, review/approval, external AI mapping, translation knowledge schema | V2 LOC and resource manager, A04 matched XML/LOC2/game display proof; rights before transfer; no own AI API; safe A13 write |
| 추가 게이트 | 책임 | 종료 증거 | 상태 |
| --- | --- | --- | --- |
| EXT physical boundary | H20 / NAV + A11/I11 existing settings; execution boundary not assigned | actual manifest/version/SDK/API/ABI, trusted identity/fingerprint, host broker/IPC or alternative isolation, OS permission and failure/timeout evidence, explicit launch/revocation, no direct original/Save access; TV11–15 | PHYSICAL_OPEN |
| ERR physical state and repair | H16/H19 / A19/I12 existing diagnostics; AMM/BAA + A13/A14 | real stable dedup key, error/state transitions and projection version, atomic/reliable recheck, eight types + warning separation, before/after + cancellation/partial/recovery and NM109, actual fixture results; EXT failures classified without automatically treating disabled as error | PHYSICAL_OPEN |
| Cross-version actual prerequisites | H02/H05/H06/H16/H17/H18 / DP2-02,03–10 and Verify | needed leaf semantics and actual supported V2 contracts/CI/acceptance evidence, 32 occurrence disposition, direct hard dependency only on proven required function | OPEN |
| Identity/WRITE/RUNTIME/LOC2/SAVE/LOADORDER/PACKAGE + RIGHTS | H09/H26–32 / A01–06 independent technical Verify + release | per-risk proof and accepted limitations; rights/license and distribution proof; no inference from design or static test | OPEN |
| UI physical / UAT | H13/H34 / V3 Detail Plan and Verify | actual Qt/Figma-independent UI, visual/keyboard/accessibility/DPI/IME/real state and user acceptance, verified release | OPEN |
| PH-TV15 | H21 / PH | defer until approved and verified | DEFERRED |
V2 현재 [상세 Plan](https://app.notion.com/p/42fc68f5db4c814aa60ad247386e85f1): DP2-02 등록 범위 93(전수 정식 분모 아님), DP2-03 784셀, DP2-04 11화면/38개 시험 후보, 제품 실행 0. DP2-02 전수 의미 trace와 DP2-03/04 검토, DP2-05~10 후속 설계/검수 잔여. 실제 선행 기능 미검증. V3 32 미해결 선행 참조 발생건은 정확 leaf/그룹 범위 및 실제 필수 의존성 확인 후 처분, 신규 ID·동등성 추정 금지.
| V3 REQ | 미해결 선행 참조 | 상태 |
| --- | --- | --- |
| V3-COM-07 | AC-G15 | OPEN |
| V3-COM-13 | AC-G06 | OPEN |
| V3-MA-011 | AC-G15 | OPEN |
| V3-GSE-008 | AC-G07 | OPEN |
| V3-GSE-015 | AC-G15 | OPEN |
| V3-MTL-007 | AC-G15 | OPEN |
| V3-MTL-015 | AC-G13 | OPEN |
| V3-CS-011 | AC-G07 | OPEN |
| V3-CS-016 | AC-G07 | OPEN |
| V3-CS-018 | AC-G15 | OPEN |
| V3-CS-021 | AC-G15 | OPEN |
| V3-BA-002 | AC-G15 | OPEN |
| V3-BA-016 | AC-G15 | OPEN |
| V3-BA-020 | AC-G15 | OPEN |
| V3-BA-021 | AC-G15 | OPEN |
| V3-BAA-021 | AC-G06 | OPEN |
| V3-PH-022 | AC-G15 | OPEN |
| V3-PERF-001 | AC-G15 | OPEN |
| V3-PERF-002 | AC-G15 | OPEN |
| V3-PERF-003 | AC-G06 | OPEN |
| V3-PERF-009 | AC-G15 | OPEN |
| V3-PERF-010 | AC-G06 | OPEN |
| V3-PERF-011 | AC-G07 | OPEN |
| V3-PERF-013 | AC-G06 | OPEN |
| V3-PERF-014 | AC-G15 | OPEN |
| V3-PERF-018 | AC-G15 | OPEN |
| V3-PERF-019 | AC-G15 | OPEN |
| V3-PERF-021 | AC-G15 | OPEN |
| V3-PERF-022 | AC-G15 | OPEN |
| V3-PERF-024 | AC-G13 | OPEN |
| V3-NAV-012 | AC-G06 | OPEN |
| V3-NAV-016 | AC-G15 | OPEN |
기술 타당성 [PLAN-06-09](https://app.notion.com/p/42dc68f5db4c81e4b008f6ab8e5740d7)와 MP12 상태 유지. 독립 A01~06 및 기술 위험7/RIGHTS는 이번 설계 검수로 해제하지 않는다. PH-TV15 정의 보존 및 비활성. 실제 위험은 관련 기능/효과에 한정하여 차단하고 독립적으로 허용된 조회/가상 후보까지 일괄 차단하지 않는다.

## 7. 종료 및 인계
| 종료 기준 | 판정 |
| --- | --- |
| AMM/BAA/AL 논리 승인 | COMPLETE |
| 13영역 265/365/141 추적 | COMPLETE — document coverage |
| EXT/ERR 통합 논리 검수 | COMPLETE — existing IDs |
| 기존 책임 및 호출 등록 검수 | COMPLETE — logical only |
| 물리 계약 및 잔여 게이트 등록 | COMPLETE — gates themselves OPEN |
| V3 논리 Detail Plan | COMPLETE_APPROVED |
| V3 물리 구현 계약 확정 / Tasks 착수 | OPEN / NOT_AUTHORIZED |
| 실제 제품 Verify/UAT/Release | NOT_RUN / NOT_AUTHORIZED |
현재 논리 설계 작업은 마무리하고 보존한다. V1 구현·V2 상세 설계/실제 선행 기능 검증은 별도 진행. 이후 V3 해당 물리 계약 및 검증 범위를 근거로 확정하고 별도 Tasks 착수 승인. 새 기능/ID/우선순위/간선0, 실제 제품 시험0, 코드/main/Figma/자동화 변경0. V4~6 확정 기준선에 대한 변경이나 실행 승인 없음.
## 고정 증거
- [V3-DETAIL-TRACE-001_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1b6439409712471a11fcfb8cf6e388023111a4ca/docs/architecture/V3-DETAIL-TRACE-001_v0.1.json) — blob 454a262b9f62cf25f54127c93b6bae53a342295a
- [V3-DETAIL-COM-NAV-CONTRACT-REVIEW_v0.2.md](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/6871960eec26697349bb0c3df15a1a331627d7c6/docs/architecture/V3-DETAIL-COM-NAV-CONTRACT-REVIEW_v0.2.md) — blob 6573d9bfbe972db7a0fd308ade04f3b0fc917615
- [V3-DETAIL-MA-DRE-GSE-MTL_v0.1.md](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/42ed6cb15ad3ba5dde5a98fd142477b65abbbc81/docs/architecture/V3-DETAIL-MA-DRE-GSE-MTL_v0.1.md) — blob 2d7587d60d3ab819bcebb6cafd54dad552b6a3d5
- [V3-DETAIL-CS-BA-PH-PERF_v0.1.md](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/b670e96eb335a7df794a6c078c473a08aaac7057/docs/architecture/V3-DETAIL-CS-BA-PH-PERF_v0.1.md) — blob b72a885c0eac9dd3c307b29a2666e0aee2be58ca
- [V3-DETAIL-AMM-BAA-AL_v0.1.md](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/580dae1ae4ad640df76cc8083949051b15e48e79/docs/architecture/V3-DETAIL-AMM-BAA-AL_v0.1.md) — blob 075ea02824ca4dac5e7498cd398d22a336b8e15f
- [INV-V3-CR-EXT-001_R002_Formal_Baseline_Delta.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/aa47646840a7a76cf5aca6cbe1a9c87bbec1339b/docs/architecture/INV-V3-CR-EXT-001_R002_Formal_Baseline_Delta.json) — blob e3a6a0f9db8ec70f51db1e735fc2c09aecae9c6b
- [PLAN-HANDOFF-001_NAV_EXT_ERR_v1.0.md](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/ba1016ac8a9855f2fabd95acd33e02fb0b86709b/docs/architecture/PLAN-HANDOFF-001_NAV_EXT_ERR_v1.0.md) — blob 22bfa8247e75af4b0396e91c8711e88d576a3f4f
- [MP-02-ARCHITECTURE-RESPONSIBILITY-MAP_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/6b0c228cbe9bb8a9173f66dcd294f20974d39e93/docs/architecture/MP-02-ARCHITECTURE-RESPONSIBILITY-MAP_v0.1.json) — blob f00f113db3bedf0dfd752c028c677d8bce698ec0
- [MP-05-SERVICE-CONTRACT-MAP_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eb78b92d491a95f6dfc147995c6a4b8412172e2c/docs/architecture/MP-05-SERVICE-CONTRACT-MAP_v0.1.json) — blob daad63c3a2dc3d2ee9df60e2911cd2ed49d3c915
- [MP-07-WORKSPACE-CONTRACT-MAP_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e10caa6765821b7c8e41b0ca5b9acad5a1c8dbf1/docs/architecture/MP-07-WORKSPACE-CONTRACT-MAP_v0.1.json) — blob 0ae88112ddc1d4377c7e67016c4860768e97dd0e
- [MP-11-EXTENSION-BOUNDARY-CONTRACT-MAP_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0043328eff9dd436a68dd513be3932436cc78881/docs/architecture/MP-11-EXTENSION-BOUNDARY-CONTRACT-MAP_v0.1.json) — blob a1a0deaeddea2f3a1465e04a3470fc75fff5cabe
- [MP-12-OPEN-ITEM-OWNER-AND-HANDOFF-REGISTER_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f4d73b89601a5a60b4ed8a5b576c9f3cb665131/docs/architecture/MP-12-OPEN-ITEM-OWNER-AND-HANDOFF-REGISTER_v0.1.json) — blob 65d737964491395c1462714ccb8147cfd1b7f489
- [DP2-03-SCREEN-NAV-ERR-MIGRATION-CONTRACT_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/15d0c20756e7d53b9d5a586ef1a88d852539ab9a/docs/architecture/DP2-03-SCREEN-NAV-ERR-MIGRATION-CONTRACT_v0.1.json) — blob ee869a44f6d92b54751873a569f84e978891ec7a
- [DP2-04-MON-CUR-SCREEN-DATA-TRACE_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/dc09d09302396e8c222131148a0b82cfc631ac92/docs/architecture/DP2-04-MON-CUR-SCREEN-DATA-TRACE_v0.1.json) — blob aca321dc5bef4d90a61a58f46b98fe5e917d87dd
- [DP2-02-REQ-AC-TV-TRACE_v0.1.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/390a46c153a23baa9e8be3453042ddc0fed48e93/docs/architecture/DP2-02-REQ-AC-TV-TRACE_v0.1.json) — blob aa636c86959ea5e4449f9411f51d6b987cacb2a3
