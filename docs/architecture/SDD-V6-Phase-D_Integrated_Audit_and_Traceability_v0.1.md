# SDD-V6 — Phase D 통합 감사 및 추적성 검수

## Phase D — 통합 감사 및 추적성 검수 v0.1 (Draft)

2026-12-06 KST. Phase A/B/C 상세화 후 24개 V6 후보의 이전 버전 경계/중복/누락/충돌/의존성 및 정방향·역방향 관계를 검수했다. 문서 감사 범위 완료 후보, 사용자 승인·기술 실증 완료 아님. V1/V2 승인 기준선, CORE/API/MCP/CL04/06 개별 원문 및 FIX-29 관리 감사/범위·예외를 대조했다. 854 관리 Revision 전체 개별 원문 의미의 재감사는 수행하지 못했다. V3 현행 259개 포인터 10 고정 원본 스냅샷 해석 확인(별도 조회 결과 259/259, 10/10 blob); 관련 개별 원문 집중 대조. V4 96개 원문과 THM/CM 개정 8개, V5 35개 원문 기준선 조회 및 관련 개별 조항 대조. 모든 과거 조항과 V6 24개 간 의미 전수 비교 또는 역사 원문 복구 완료라는 뜻은 아니다. 그룹/제목 및 문서 정책 참조는 개별 ID/필수 의존성으로 승격하지 않음. 발견된 보완은 D 제안 및 CL/Plan 이관이며 본문 원문/ID/우선순위/직접 TV 변경 0. 실증/제품 시험 NOT_RUN.

## 1. 근거 및 범위

| 기준 | 근거 | 검수 범위 |
| --- | --- | --- |
| V1~V2 | [FIX-29](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f2a0655aef9449d60541ac93c49898c1c3745bf7/docs/architecture/INV-FIX-29_V1_V2_V3_E03_E05_Cross_Audit.json) · [V1](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68) · [V2](https://app.notion.com/p/42dc68f5db4c81b7b706c6093105d2db) | 현행 V1 724/V2 93/후속4 + 역사33=854 관리 Revision, 기존 예외. 핵심 CORE/API/MCP/CL04/06 직접 원문 검토 |
| V3 | [FIX-30](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/878498e61c8598ddeaf5533e02a68b434d3272f9/docs/architecture/INV-FIX-30_V3_Final_Requirements_Baseline_v1.0.json) · [PERF R002](https://app.notion.com/p/42ec68f5db4c81b5a049d1cdc8275198) | 259 REQ 포인터/10 스냅샷 해석, 현행 재작성 원문; 역사 82/16 유지 |
| V4 | [R001](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e30d3aa3274569713a2521044056cb7f5d86404f/docs/architecture/INV-V4-FINAL_Requirements_Baseline_v1.0.json) · [THM R002](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/5a0b2a7bd1738f742d06624e5b0e5aacbba83f0b/docs/architecture/INV-V4-CR-THM-001_R002_Change_Set.json) · [CM R002](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f552be02ec220241600b85695e4d52f125885fd3/docs/architecture/INV-V4-CR-CM-001_R002_Change_Set.json) | 96 REQ/8 개정, 관련 계약 및 CM/THM 경계 대조 |
| V5 | [최종 기준선](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a7f92fff58cab4aa1d06dd2661123f4dc49c6f9b/docs/architecture/INV-V5-FINAL_Requirements_Baseline_v1.0.json) | 35 REQ/17 TV, CL 6개 승인 정책과 G14 기술 OPEN |
| V6 | [A](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/311386b6be8a503e2c3c794893479d32fd40034c/docs/architecture/SDD-V6-Phase-A_Scope_and_Initial_Requirements_v0.1.md) · [B](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/dd3e2d56f04eff56ef4f513efbe636c79a8fec9f/docs/architecture/SDD-V6-Phase-B_COM_BRG_EVT_Detailed_Requirements_v0.1.md) · [C](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1baa865314574a6d4c4bde21954fbac5cad021b4/docs/architecture/SDD-V6-Phase-C_G2G_STR_DEV_OPS_Detailed_Requirements_v0.1.md) | 24 REQ/24 AC/14 TV/7 CL 전체 원문·직접 관계 |

V1/V2 직접 원문 근거: [CORE](https://app.notion.com/p/41cc68f5db4c811dbe02f4052abffb36), [API-COM](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def), [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d), [CL-04](https://app.notion.com/p/42dc68f5db4c81b08c24f4052520975b), [CL-06](https://app.notion.com/p/42dc68f5db4c81968fb5f738ad1b320a). [로드맵](https://app.notion.com/p/42bc68f5db4c81fa949fc2e8a96e7897). V3 포인터와 V4/V5 개별 ID는 고정 JSON 참조; V1/V2 그룹/정책은 원문 문서 범위 참조이며 개별 ID 승격 아님.

## 2. REQ별 이전 버전 경계 감사 (24/24)

| REQ | 판정 후보 | 확인된 V3~V5 개별 ID | V1/V2 원문·정책 참조 | V6 차별 책임 | 유지 조건 |
| --- | --- | --- | --- | --- | --- |
| V6-COM-001 | 재사용+경계 | V3-GSE-014, V4-COM-008, V4-SYS-011, V5-COM-001, V5-COM-003, V5-AI-001 | MCP:C10; V2:버전 경계 | 기존 형식/분석/MCP/엔진 지원 분류는 기존 소유. V6는 외부 런타임 I/O 분류만 확장. | 혼합 후보의 차별 범위 분리, 미확인 지원 표기 금지. |
| V6-COM-002 | 재사용+확장 | V3-BAA-025, V4-COM-007, V5-COM-002, V5-COM-004 | CORE:원본4종/Save RO; API:COM-AC05/08, A16→A13; MCP:C05/C11; CL06:보호 | 기존 Workspace 단일 변경·Export 계약 그대로, 외부 목적/대상/필드/전송 권리 게이트 추가. | User Custom 최초 acquisition 예외는 V2 기존 보호된 별도 흐름에만 해당; V6 쓰기 예외 아님. |
| V6-COM-003 | 재사용+확장 | V3-BAA-025, V4-UCT-006, V5-COM-004, V5-AI-004 | MCP:001/009/011/012,C03~05/C11; CL06:신규 외부 권한 자동 승인 금지 | A0~A5, MCP 승인 및 V5 실행/전송/비용 분리 유지. V6 대상/읽기/송신/게임/장치별 독립 승인 추가. | 권한 명칭은 A0~A5에 자동 추가하거나 상속하지 않음; CL01/03/07. |
| V6-COM-004 | 재사용+확장 | V3-COM-13, V3-AMM-018, V3-BAA-025, V4-UCT-012, V5-COM-005, V5-ENG-004 | API:COM-AC06/07; MCP:014; CL06:복구 | 기존 Workspace 정상본·외부 설정 복구와 외부 실행 결과 불명확/중단을 구분. | 취소·응답 없음≠미실행, 자동 보상/재실행 금지. |
| V6-BRG-001 | 재사용+확장 | V3-GSE-014, V4-COM-008, V5-ENG-001, V5-ENG-002, V5-ENG-005 | MCP:002/003/015,C12; V2:모드 매니저 경계 | 기존 도구/엔진 capability 증거 재사용, 외부 대상·방향·권한 식별 추가. | 버전/환경 변경 시 재검증, 연결 성공과 지원 판정 독립. |
| V6-BRG-002 | 경계+조건부 | V3-PH-001, V3-PH-002, V3-PH-003, V3-PH-025, V3-PERF-018, V5-ENG-003, V5-ENG-005 | CL04:RPT-17 | 사용자 보유 Save 수동 조회와 V5 직접 관측 소비; V6는 관측 이벤트를 외부 I/O 후보로 연결. | 직접 관측≠Save 차이 추정; 지속 감시/자동 수집 보류 유지, CL02 B는 별도 연구/CR. |
| V6-BRG-003 | 재사용+확장 | V3-COM-01, V4-AIC-003, V4-AIC-007, V5-COM-002, V5-AI-003 | MCP:002/012,C05/C11; CL06:권한 | 기존 AI/도구 반환 검수와 외부 API/Webhook 이벤트 수신 인증 구분. | AI 응답/외부 payload는 명령이 아님; 유효 수신도 실행 승인 아님. |
| V6-BRG-004 | 재사용+확장 | V4-AIC-003, V5-COM-002, V5-COM-004, V5-AI-004 | MCP:012/013,C11; CL06:권한 | AI 전송 정책/최소 데이터 계약 재사용, 일반 외부 이벤트 전달 추가. | 데이터 권리와 대상/목적/필드 승인, 송신 확인≠외부 동작. |
| V6-EVT-001 | 재사용+확장 | V3-COM-01, V3-COM-04, V3-COM-07, V3-PH-002, V3-PH-003, V5-ENG-003, V5-SYS-001 | API:COM-AC01/12; MCP:C07/C08 | RecordRef/Source/근거 및 관측/추정 분리 유지, 외부 이벤트 의미/단위/시점 매핑 추가. | 동일 ID 다른 출처 및 캠페인 개체 병합 금지; 필드 구조 확정 아님. |
| V6-EVT-002 | 경계+확장 | V3-COM-12, V3-BAA-025, V4-SYS-002, V4-UCT-005, V4-UCT-007, V5-SYS-001 | MCP:C04/C05/C10; V2:CL-03 수동 batch | 기존 제작 조건/Workflow/Dry Run은 재사용 후보. 외부 런타임 이벤트 규칙은 V6. | Preview는 실제 외부 송신/게임/장치 동작 0; CL03 B는 별도 승인 연구, 무인 적용 제외. |
| V6-EVT-003 | 재사용+확장 | V3-COM-12, V3-COM-13, V3-AMM-018, V5-COM-005, V5-SYS-004, V5-ECO-002 | API:COM-AC07; MCP:014/C09 | 기존 revision/중복·복구 계약 유지, 출처별 이벤트/동작 처리 상태 추가. | 정확히 한 번 실행 보장 없음; 중복, 순서, 지연, 결과 불명 시 보류. |
| V6-EVT-004 | 경계+조건부 | V3-BAA-025, V4-COM-007, V5-COM-002, V5-COM-004, V5-ENG-004, V5-ENG-005, V5-AI-003 | CORE:원본/Save RO; API:WorkspaceService; MCP:C05 | V5 검증된 게임 내 동작 후보만 소비; 외부 이벤트가 엔진 접근/Save 쓰기 권한 부여하지 않음. | 실제 게임 정상 저장과 도구 직접 쓰기 분리; 사용자 Save 시험 제외, 동작별 지원/권리/실행 승인. |
| V6-G2G-001 | 신규 외부 범위 | V3-COM-01, V3-AMM-017, V5-ENG-003, V5-ENG-005 | MCP:C10; CL04:RPT-17; V2:MM | 공식 모드 매니저 설정 연동과 게임 간 상태/이벤트 교환 구분. | 양측 대상/버전/권리/방향별 capability 독립 검증. |
| V6-G2G-002 | 신규 외부 범위 | V3-AMM-018, V3-PH-004, V3-COM-06, V4-SYS-003, V5-SYS-001, V5-SYS-002 | CL06:revision/변환·복구; CL04:비교 | 비교/단일 게임 상태 지속성과 외부 공유 상태의 권위/충돌 동기화 구분. | 권위 불명 자동 덮어쓰기·반향 재적용 금지; CL04 A/B. |
| V6-G2G-003 | 신규 외부 범위 | V4-ECO-002, V4-ECO-005, V4-ECO-011, V5-ECO-001, V5-ECO-002, V5-ECO-003, V5-SYS-002 | V2:CL-02 소유·공용 Loot; CORE:RO | V4 기존 경제/ V5 단일 게임 계산·거래 일관성 재사용, 외부 가상 자원 교환만 V6. | 실화폐/결제·임의 환율·부분 성공 확정·자동 보상 제외; 양측 상태·권리·단위 확인. |
| V6-STR-001 | 신규 외부 범위 | V4-AIC-003, V5-COM-002, V5-AI-004 | MCP:C11/013; CL06:권한 | 후원 수신 인증·테스트/실제 구분 추가. 기존 AI 연결 비용·비밀 보호 정책만 재사용. | 실제 결제/후원 생성·자동 환불 제외; 개인정보 공개 별도. |
| V6-STR-002 | 신규 외부 범위 | V4-SYS-009, V5-COM-004, V5-ENG-004, V5-ECO-003, V5-SYS-004 | V2:CL-02 소유/공용 Loot; MCP:C04/C05 | 후원→검수된 보상 action 후보; 보상 정의와 실제 게임 동작은 기존 담당. | 수신/규칙 일치≠지급; 취소·중복·불명·상태 변화 차단. |
| V6-STR-003 | 신규 외부 범위 | V3-COM-09, V5-ENG-003, V5-GFX-008, V5-COM-002 | MCP:C11; V1:내부 UI/문서 출력 | 게임 내부 표시/Report/시네마틱과 방송 외부 공개 구분. STR-001/002 필수 선행 아님. | 허용 필드·채널·독립 송신 승인, 추정/모의 표지, 중단 확인. |
| V6-DEV-001 | 신규 외부 범위 | V3-GSE-014, V5-ENG-004, V5-ENG-005 | MCP:C10/C12; CORE:보호 | 기존 기술 지원·격리 판정 원칙 재사용. 외부 기기 capability/안전성 신규. | 안전 근거·종료 방식 없는 장치 차단, 부상 유발 장치 제외, CL05. |
| V6-DEV-002 | 신규 외부 범위 | V3-COM-12, V5-COM-004, V5-COM-005, V5-ENG-004 | MCP:C04/C05; V2:승인·보호 | 기존 작업 중단/실행 승인 재사용, 장치 출력·한도·안전 중단은 V6. | 실제 출력 기본 OFF, 한도·안전 종료 근거 불명 차단; 중단 요청≠정지 완료. |
| V6-DEV-003 | 신규 외부 범위 | V3-COM-01, V3-BAA-025, V5-COM-004, V5-AI-003 | MCP:012/C05; CL06:권한 | 기기 이벤트 입력은 BRG 수신/EVT 매핑 재사용, 실행 엔진 별도 만들지 않음. | 입력 권한≠게임 실행/기기 출력; 공유 TV06. |
| V6-OPS-001 | 재사용+확장 | V3-COM-10, V3-COM-13, V4-UCT-008, V5-COM-005, V5-ENG-005 | V1:설정/공통 상태 UI; MCP:001/002; CL06:설정 계승 | 기존 상태 UI/설정 진입점 재사용, 외부 연동의 연결·지원·승인·시험·실행 상태 분리. | 메뉴/Route 미채택(CL06); 원래 메뉴/권한 변경 아님. |
| V6-OPS-002 | 재사용+확장 | V3-COM-07, V3-COM-08, V5-COM-002, V5-COM-004, V5-AI-004 | MCP:013/C11; API:COM-AC09; CL06:권한 | 기존 증거/이력 보호에 외부 이벤트-승인-동작 추적 및 비밀 제거 추가. | 감사 로그≠원문·비밀 저장 권리; 보존/비용 CL07; 누출 차단. |
| V6-OPS-003 | 재사용+확장 | V3-COM-05, V3-GSE-015, V4-SYS-010, V5-ENG-004, V5-ENG-005, V5-COM-005 | CORE:RO; API:COM-AC05/08; MCP:C05 | 기존 가상 검증·엔진 격리와 V6 외부 I/O 부작용 없는 mock 시험 결합. | 실제 경로 혼입 금지, mock 성공≠실제 지원, TV03 공유. |

V3~V5 개별 참조 123회 / 고유 58개 ID 존재 확인. 참조는 의미 재사용/경계/조건 근거이며 일괄 필수 의존성 아님.

## 3. 이슈 및 처분 후보 (18건)

| ID | 유형 | 쟁점 | 영향 범위 | 처분 제안 | 상태 | CL |
| --- | --- | --- | --- | --- | --- | --- |
| D01 | 중복 | MCP·V4 AI 사전 생성·V5 실시간 대화 vs V6 | COM-001/003, BRG-003/004, STR-001 | 기존 AI/도구/MCP 경로 변경 없음; 외부 이벤트 일반 I/O만 신규. V5-AI-003/004의 대사만·비용/전송 별도 유지. | REUSE_BOUNDARY | CL01/07 |
| D02 | 충돌 | 원본/Save 보호 및 User Custom 최초 acquisition | COM-002, EVT-004, OPS-003 | V1/2 원본 4종·실제 Save RO, WorkspaceService/Export·A16→A13 유지. V2 최초 acquisition 예외를 V6 runtime으로 확장하지 않음. 실제 사용자 Save 시험 금지. 정상 게임 자체 저장과 도구 직접 쓰기 구분. | GUARD_REQUIRED | CL01/03 |
| D03 | 충돌 | 권한 승계 및 A0~A5 | COM-003, BRG-003/004, EVT-004, DEV-003 | 기존 A0~A5 및 MCP OFF 유지; 연결/수신/읽기·송신·실행·기기·비용·배포 독립. 새 번호/권한 자동 상속 금지. | GUARD_REQUIRED | CL03/07 |
| D04 | 충돌 | V2 RPT-17/V3 PH-025 수동 Save vs BRG-002/CL02 | BRG-002, G2G-002, OPS-003 | Save Adapter는 승인된 수동/세션의 읽기 후보, 실시간 직접 관측은 V5-ENG-003. CL02 B는 지속 관측 별도 연구 및 변경 승인 후보; 기존 V2/V3 감시 보류 해제 아님. | CLARIFY_OPEN | CL02 |
| D05 | 중복 | 공식 모드 매니저 양방향 동기화 vs 게임 간 공유 상태 | COM-001, G2G-001/002 | V3-AMM-017/018은 모드 설정/프로필·외부 매니저 적용. V6는 두 게임 이벤트/상태, 권위/충돌; MINT 개별 근거 미확보는 그룹 참조만. | REUSE_BOUNDARY | CL04 |
| D06 | 충돌 | V3 안전 계측·V5 엔진 접근 vs 외부 Bridge | BRG-001/002, EVT-004 | PERF-018 R002 외부 안전 계측 조건부; 엔진 접근·동작은 V5 기술 증거와 승인. V6는 수신/송신/매핑 소비, 실제 API 없음 단정 금지. | TECH_OPEN | CL01 |
| D07 | 중복 | V3 BAA/V4 UCT 조건·Workflow vs EVT 규칙 | EVT-002/003/004, STR-002, DEV-002/003 | 기존 제작/Workspace 작업 미리보기 재사용; V6 외부 사건 규칙 연구만. 임의 스크립트·예약·상주·무인 적용 금지, CL03 B는 별도 한정 연구/CR. | CLARIFY_OPEN | CL03 |
| D08 | 누락/보완 | 연결·권한·지원·시험·실행 상태 혼동 | COM-003, BRG-001, OPS-001 | Phase B/C 상태 분리 이미 존재. AC/TV14와 TV04/02/03 조건부/회귀 관계로 강제; 상태 enum/Route는 Plan. | TRACE_SUPPLEMENT | CL06 |
| D09 | 누락/보완 | 동일 ID·시간·단위·개체 및 사건 근거 | BRG-002, EVT-001/003, G2G-001/002 | V3-COM-01/04/07, PH-002/003 및 V5-SYS-001 재사용. 사건/수신 시간 구분, source/instance/revision, 직접 관측/추정/모의 보존. TV05/07/08/09 관계 보완. | TRACE_SUPPLEMENT | CL02/04 |
| D10 | 충돌 | 단일 게임 경제 vs 외부 가상 자원 거래 | G2G-003, STR-002 | V4-ECO-005 및 V5-ECO-001/003의 단일 게임 계약 유지. 외부 가상 자원만 V6, 실제 결제·환불·실화폐 환전 제외. 공용 Loot 우회 금지; 양측 결과 확인 및 자동 보상 금지. | GUARD_REQUIRED | CL03/04/07 |
| D11 | 누락/보완 | 후원 이벤트·보상·오버레이 책임 분리 | STR-001/002/003 | 후원 입력 인증·테스트/실제·개인정보 최소화 및 보상 미리보기. 오버레이는 독립 게임 관측 출력, 후원 선행 불필요. TV11/12 직접, TV06/08/14 조건부. | TRACE_SUPPLEMENT | CL03/07 |
| D12 | 누락/보완 | 장치 안전 범위·정지 확인 | DEV-001/002/003, COM-004, OPS-001/003 | 부상 유발 장치 제외. 조명/소리/진동 선택 미승인. 안전 근거 없는 기기/한도/종료 차단, 중단 요청과 확인 분리. TV13/03/14; 실제 출력 승인 별도. | CLARIFY_OPEN | CL05 |
| D13 | 누락/보완 | 감사 기록·비밀·공개·보존·비용 | OPS-002, COM-002/003, BRG-004, STR-003 | MCP-C11/V5-AI-004 및 V6 필드 최소화·별도 송신·비용 승인. 유료 한도/비용 불명 차단, 실제 비용/추정·취소 분리. 로그 보존/삭제·권리/민감필드 정책 CL07/Plan; 비밀 원문 기록 금지. | CLARIFY_OPEN | CL07 |
| D14 | 충돌 | V4 THM/CM R002·V5 GFX와 방송/이벤트 | COM-001, STR-003, BRG-002, EVT-004 | THM-009/011 환경/실시험 상태 재사용, STY-002/005 사건·영상/회고록은 내부 기획/표시, GFX 내부 렌더 책임. 보스 처치≠퀘스트 완료, 재생/해금≠외부 이벤트; 독립 검증. R002 8개 기존 그대로. | REUSE_BOUNDARY | CL01/06 |
| D15 | 누락/보완 | 공유 TV03/06 세부 사례·상호 검증 | OPS-003, DEV-003 | TV03/06 단일 소유 보존; Phase C fixture를 그 계약의 하위 사례로 결합. TV03 실제 네트워크/게임/장치 모의 부작용 검출, TV06 기기 인증/권한/재전송. 새 TV ID 불필요. | TRACE_SUPPLEMENT | CL01/05 |
| D16 | 의존성 | 실행 전 게이트와 공통 감사의 순환 위험 | COM/BRG/EVT/G2G/STR/DEV/OPS | 선행 후보 DAG와 실행 시 조건 gate/감사 소비 분리; G2G-003이 G2G-002를 반드시 요구한다고 단정하지 않음. OPS는 독립 서비스 호출 순서 아님. | TRACE_SUPPLEMENT | CL04/06 |
| D17 | 누락/보완 | 로드맵 구성 개념 및 보류 | BRG-001~004, EVT-001~004, G2G-001/002, OPS-003 | Save Adapter→BRG002, API/Webhook→BRG003/004, Event Listener→BRG002/003, Event Bus→EVT003(개념), Event Mapping→EVT001, Shared State→G2G002, T/C/A→EVT002. 기존 로드맵 요소는 논리 범위에 대응; 실제 bus/adapter/서비스 구현 채택 아님. | COVERED_AS_CONCEPT | CL01/02/04/06 |
| D18 | 근거/기술 | 역사 원문/관계 예외 및 실제 지원 증거 | 전체 | BL-R04 PARTIAL, BL-R05 82/16, V5 G14, 7 위험/RIGHTS OPEN 보존. V1/V2 854 관리 Revision은 독립 기능 수 아님; 전수 원문 의미 복구 불가. 기술 시험 전부 NOT_RUN; A02~A06 자동 승계 없음. | OPEN_EVIDENCE | 모든 관련 CL |

원문 보존, 신규/삭제/병합/우선순위/직접 관계 변경 0. CL01~07 미승인 유지. 특히 D04/07의 B안은 연구만 후보이며 V2/V3 보류 해제 또는 실제 무인 실행 승인 아님. D13 비용 한도 미승인/불명 차단은 기존 승인 계약을 소비하는 보완 제안; 새 ID 생성 아님.

## 4. REQ–AC–TV 정방향

DIRECT: Phase A 원래 직접 검증; CONDITIONAL: 명시 사례에 해당할 때 추가 검사; REGRESSION: 기존 보호·권한·격리의 회귀 검사. 전부 시험 NOT_RUN, 직접 관계 외 추가는 제안. AC 문장은 A 원문 그대로. TV03/06 공유 하위 fixture 유지.

| REQ | AC | 직접 TV | 조건부 TV(조건) | 회귀 TV(조건) |
| --- | --- | --- | --- | --- |
| V6-COM-001 | V6-COM-AC001 | V6-TV-01 | TV-04 (연동 대상 capability 분류가 필요한 경우); TV-05 (V5 관측 경로를 소비하는 경우) | TV-02 (분류가 보호/승인 경계를 변경하지 않음) |
| V6-COM-002 | V6-COM-AC002 | V6-TV-02 | TV-06 (외부 전송 필드/권리 검사); TV-14 (보호 관련 로그·Export에 비밀 포함 가능) | TV-03 (보호 fixture 불변/실패) |
| V6-COM-003 | V6-COM-AC003 | V6-TV-02 | TV-06 (외부 수신·송신 권한); TV-13 (장치 출력 승인 대상); TV-14 (승인 상태·철회 표시) | TV-03 (승인 철회와 안전 중단) |
| V6-COM-004 | V6-COM-AC004 | V6-TV-03 | TV-08 (재전송·재연결·불명 결과); TV-09 (공유 상태 재연결/충돌); TV-10 (양측 거래 부분 성공); TV-13 (장치 중단 확인) | TV-02 (중단 이후 승인 없는 재실행 없음) |
| V6-BRG-001 | V6-BRG-AC001 | V6-TV-04 | TV-05 (게임 관측 capability를 주장); TV-06 (API/Webhook 수신·송신을 주장); TV-13 (기기 capability를 주장) | TV-02 (대상별 승인/권리) |
| V6-BRG-002 | V6-BRG-AC002 | V6-TV-05 | TV-04 (관측 대상 빌드/capability 변화); TV-07 (관측 이벤트를 매핑에 전달) | TV-02 (원본/Save RO 및 읽기 승인); TV-03 (격리·실패 보호) |
| V6-BRG-003 | V6-BRG-AC003 | V6-TV-06 | TV-07 (검증된 입력 매핑); TV-08 (동일 요청 재전송/처리 중복); TV-14 (수신 실패 및 비밀 제거 감사) | TV-02 (권리/승인); TV-03 (모의 실제 부작용 없음) |
| V6-BRG-004 | V6-BRG-AC004 | V6-TV-06 | TV-08 (송신 결과 불명확/재시도); TV-14 (전송 상태·필드 감사) | TV-02 (송신 권한과 권리); TV-03 (격리 및 실패) |
| V6-EVT-001 | V6-EVT-AC001 | V6-TV-07 | TV-05 (게임 관측/Save 추정 입력); TV-06 (외부 이벤트 입력); TV-09 (게임 간 단위/ID 대응) | TV-02 (출처·권리/데이터 범위) |
| V6-EVT-002 | V6-EVT-AC002 | V6-TV-07 | TV-08 (규칙 revision·중복 및 대기); TV-13 (장치 출력 action 미리보기) | TV-02 (미리보기≠실행 승인); TV-03 (실제 부작용 0) |
| V6-EVT-003 | V6-EVT-AC003 | V6-TV-08 | TV-06 (수신 계층 재전송); TV-10 (거래 중복·부분 실패); TV-11 (후원 중복 및 보상); TV-14 (처리 상태·근거 감사) | TV-03 (불명 결과 재실행 금지) |
| V6-EVT-004 | V6-EVT-AC004 | V6-TV-03 | TV-04 (지원 빌드·동작 경로 판정); TV-05 (현재 게임 상태/대상 관측); TV-08 (중복/상태 변경/불명 결과); TV-11 (후원 기반 게임 동작) | TV-02 (승인 및 원본 보호) |
| V6-G2G-001 | V6-G2G-AC001 | V6-TV-09 | TV-04 (양측 capability 판정); TV-06 (양측 API/Webhook 송수신); TV-07 (단위·의미 매핑) | TV-02 (양측 독립 권한/권리); TV-03 (모의 격리) |
| V6-G2G-002 | V6-G2G-AC002 | V6-TV-09 | TV-07 (상태 의미 및 단위 매핑); TV-08 (재연결·순서·반향 중복) | TV-02 (변경 방향 승인); TV-03 (충돌/복구) |
| V6-G2G-003 | V6-G2G-AC003 | V6-TV-10 | TV-07 (통화/자원 단위 매핑); TV-08 (거래 중복/결과 확인); TV-09 (양측 상태/권위 확인) | TV-02 (권리·승인·소유); TV-03 (부분 실패 및 복구) |
| V6-STR-001 | V6-STR-AC001 | V6-TV-11 | TV-06 (후원 API/Webhook 수신); TV-08 (재전송/처리 중복); TV-14 (금액/개인정보 공개 제한) | TV-02 (독립 권리/수신 승인); TV-03 (모의 격리) |
| V6-STR-002 | V6-STR-AC002 | V6-TV-11 | TV-05 (현재 게임 대상/상태 관측); TV-07 (후원 조건/action 후보 미리보기); TV-08 (중복 지급 및 응답 불명) | TV-02 (별도 보상 실행 승인); TV-03 (지원·상태 변경·직접 쓰기 차단) |
| V6-STR-003 | V6-STR-AC003 | V6-TV-12 | TV-05 (게임 이벤트 직접 관측/추정 구분); TV-06 (실제 외부 전달 경로를 검증하는 경우); TV-14 (공개 범위·상태 감사) | TV-02 (송신/공개 권한); TV-03 (모의 외부 송신 0) |
| V6-DEV-001 | V6-DEV-AC001 | V6-TV-13 | TV-04 (기기/버전 capability 판정); TV-06 (허가된 기기 입력/전송 경로) | TV-02 (권한 및 권리); TV-03 (격리·위험 차단) |
| V6-DEV-002 | V6-DEV-AC002 | V6-TV-13 | TV-07 (이벤트 기반 출력 규칙 미리보기); TV-08 (출력 중복·지연·불명); TV-14 (중단 상태·감사) | TV-02 (독립 출력 승인); TV-03 (격리/중단/실패) |
| V6-DEV-003 | V6-DEV-AC003 | V6-TV-06 | TV-07 (기기 이벤트 매핑·규칙); TV-08 (기기 입력 중복); TV-13 (입력이 출력 action으로 연결되는 경우) | TV-02 (입력≠출력/게임 승인); TV-03 (모의 부작용 없음) |
| V6-OPS-001 | V6-OPS-AC001 | V6-TV-14 | TV-04 (연결과 capability 상태 표시); TV-08 (처리·재확인 상태 표시); TV-13 (장치 중단 상태 표시) | TV-02 (승인/철회 표시); TV-03 (모의/실제·정지 상태) |
| V6-OPS-002 | V6-OPS-AC002 | V6-TV-14 | TV-06 (API 오류·송수신 감사); TV-08 (이벤트-승인-결과 상관관계); TV-11 (후원 관련 민감정보); TV-12 (방송 공개 필드) | TV-02 (권리/비밀 보호); TV-03 (모의 및 실제 실패 기록) |
| V6-OPS-003 | V6-OPS-AC003 | V6-TV-03 | TV-04 (실제 격리 대상 capability 확인); TV-06 (외부 I/O 모의 경계 검사); TV-13 (모의 장치 출력/중단); TV-14 (모의/실제 상태 증거) | TV-02 (실제 시험 승인 및 원본 보호) |

## 5. TV–AC 역방향

| TV | 소유 | 직접 AC | 조건부 AC | 회귀 AC |
| --- | --- | --- | --- | --- |
| V6-TV-01 | COM | COM-AC001 | — | — |
| V6-TV-02 | COM | COM-AC002, COM-AC003 | — | COM-AC001, COM-AC004, BRG-AC001, BRG-AC002, BRG-AC003, BRG-AC004, EVT-AC001, EVT-AC002, EVT-AC004, G2G-AC001, G2G-AC002, G2G-AC003, STR-AC001, STR-AC002, STR-AC003, DEV-AC001, DEV-AC002, DEV-AC003, OPS-AC001, OPS-AC002, OPS-AC003 |
| V6-TV-03 | COM | COM-AC004, EVT-AC004, OPS-AC003 | — | COM-AC002, COM-AC003, BRG-AC002, BRG-AC003, BRG-AC004, EVT-AC002, EVT-AC003, G2G-AC001, G2G-AC002, G2G-AC003, STR-AC001, STR-AC002, STR-AC003, DEV-AC001, DEV-AC002, DEV-AC003, OPS-AC001, OPS-AC002 |
| V6-TV-04 | BRG | BRG-AC001 | COM-AC001, BRG-AC002, EVT-AC004, G2G-AC001, DEV-AC001, OPS-AC001, OPS-AC003 | — |
| V6-TV-05 | BRG | BRG-AC002 | COM-AC001, BRG-AC001, EVT-AC001, EVT-AC004, STR-AC002, STR-AC003 | — |
| V6-TV-06 | BRG | BRG-AC003, BRG-AC004, DEV-AC003 | COM-AC002, COM-AC003, BRG-AC001, EVT-AC001, EVT-AC003, G2G-AC001, STR-AC001, STR-AC003, DEV-AC001, OPS-AC002, OPS-AC003 | — |
| V6-TV-07 | EVT | EVT-AC001, EVT-AC002 | BRG-AC002, BRG-AC003, G2G-AC001, G2G-AC002, G2G-AC003, STR-AC002, DEV-AC002, DEV-AC003 | — |
| V6-TV-08 | EVT | EVT-AC003 | COM-AC004, BRG-AC003, BRG-AC004, EVT-AC002, EVT-AC004, G2G-AC002, G2G-AC003, STR-AC001, STR-AC002, DEV-AC002, DEV-AC003, OPS-AC001, OPS-AC002 | — |
| V6-TV-09 | G2G | G2G-AC001, G2G-AC002 | COM-AC004, EVT-AC001, G2G-AC003 | — |
| V6-TV-10 | G2G | G2G-AC003 | COM-AC004, EVT-AC003 | — |
| V6-TV-11 | STR | STR-AC001, STR-AC002 | EVT-AC003, EVT-AC004, OPS-AC002 | — |
| V6-TV-12 | STR | STR-AC003 | OPS-AC002 | — |
| V6-TV-13 | DEV | DEV-AC001, DEV-AC002 | COM-AC003, COM-AC004, BRG-AC001, EVT-AC002, DEV-AC003, OPS-AC001, OPS-AC003 | — |
| V6-TV-14 | OPS | OPS-AC001, OPS-AC002 | COM-AC002, COM-AC003, BRG-AC003, BRG-AC004, EVT-AC003, STR-AC001, STR-AC003, DEV-AC002, OPS-AC003 | — |

정/역향 전체 역할·조건은 [기계 검수 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8d51df0c1c581fa91a4963089e3459d095816c05/docs/architecture/INV-V6-Phase-D_Integrated_Audit_and_Traceability_v0.1.json)의 requirements / acceptance_criteria / technical_verification / edges에 같은 값으로 보존. 133 관계 = 직접 24 + 조건부 70 + 회귀 39. 양방향 비교 및 중복 AC-TV 0, 고아 REQ/AC/TV 0, 모든 TV 직접 AC 최소 1개. 실제 제품 검증은 미실행.

## 6. 논리 선행 후보 및 조건부 경계

| 선행 후보 | 후행 후보 | 관계 |
| --- | --- | --- |
| V6-COM-001 | V6-BRG-001 | 논리 선행 후보 (실행 순서 아님) |
| V6-COM-001 | V6-COM-002 | 논리 선행 후보 (실행 순서 아님) |
| V6-COM-001 | V6-COM-003 | 논리 선행 후보 (실행 순서 아님) |
| V6-COM-001 | V6-COM-004 | 논리 선행 후보 (실행 순서 아님) |
| V6-BRG-001 | V6-BRG-002 | 논리 선행 후보 (실행 순서 아님) |
| V6-BRG-001 | V6-BRG-003 | 논리 선행 후보 (실행 순서 아님) |
| V6-BRG-001 | V6-BRG-004 | 논리 선행 후보 (실행 순서 아님) |
| V6-BRG-002 | V6-EVT-001 | 논리 선행 후보 (실행 순서 아님) |
| V6-BRG-003 | V6-EVT-001 | 논리 선행 후보 (실행 순서 아님) |
| V6-EVT-001 | V6-EVT-002 | 논리 선행 후보 (실행 순서 아님) |
| V6-EVT-002 | V6-EVT-003 | 논리 선행 후보 (실행 순서 아님) |
| V6-EVT-003 | V6-EVT-004 | 논리 선행 후보 (실행 순서 아님) |
| V6-BRG-001 | V6-G2G-001 | 논리 선행 후보 (실행 순서 아님) |
| V6-G2G-001 | V6-G2G-002 | 논리 선행 후보 (실행 순서 아님) |
| V6-G2G-001 | V6-G2G-003 | 논리 선행 후보 (실행 순서 아님) |
| V6-BRG-003 | V6-STR-001 | 논리 선행 후보 (실행 순서 아님) |
| V6-STR-001 | V6-STR-002 | 논리 선행 후보 (실행 순서 아님) |
| V6-EVT-002 | V6-STR-002 | 논리 선행 후보 (실행 순서 아님) |
| V6-BRG-002 | V6-STR-003 | 논리 선행 후보 (실행 순서 아님) |
| V6-BRG-001 | V6-DEV-001 | 논리 선행 후보 (실행 순서 아님) |
| V6-DEV-001 | V6-DEV-002 | 논리 선행 후보 (실행 순서 아님) |
| V6-DEV-001 | V6-DEV-003 | 논리 선행 후보 (실행 순서 아님) |
| V6-EVT-002 | V6-DEV-002 | 논리 선행 후보 (실행 순서 아님) |
| V6-BRG-003 | V6-DEV-003 | 논리 선행 후보 (실행 순서 아님) |
| V6-COM-003 | V6-OPS-001 | 논리 선행 후보 (실행 순서 아님) |
| V6-COM-004 | V6-OPS-001 | 논리 선행 후보 (실행 순서 아님) |
| V6-COM-002 | V6-OPS-002 | 논리 선행 후보 (실행 순서 아님) |
| V6-COM-004 | V6-OPS-003 | 논리 선행 후보 (실행 순서 아님) |

DAG 24노드/28관계, 위상 검사 24/24, 순환 0. BRG-004 외부 송신은 필요 경로에서만 조건, G2G-003에 공유 상태 동기화 필요 시 G2G-002 조건부, STR-003은 후원과 독립, DEV-003→DEV-002는 출력이 필요한 경우만. COM 보호/승인/실패·OPS 감사/격리는 전역 게이트 및 증거 참조로 구분하고, 실행 호출 그래프로 강제하지 않음. V5 엔진/실제 Save/API 검증은 기능별 선행 조건으로 연결하되 통과로 추정 금지.

## 7. 인계 및 미해결

- Phase E: CL-V6-01~07 사용자 결정 및 D01~D18 처분/영향 검토, 특히 D04/07/10/12/13.
- Phase F: 사용자 승인 후만 기준선 확정 및 Master Inventory 추가, 실제 Plan/구현/실행 별도.
- BL-R04 PARTIAL(비정식 후보91/보완45/E04 비개별50은 중복 가능), BL-R05 역사82/개별 근거16, V5 G14 OPEN_PLAN_VERIFY, RISK-IDENTITY/LOC2/LOADORDER/RUNTIME/SAVE/WRITE/PACKAGE 및 RIGHTS OPEN. V1 우선, A02~A06 독립. 원본/Save RO, WorkspaceService, A16→A13, SAVE_BLOCK/EXPORT_BLOCK, A0~A5, MCP OFF, 공용 Loot 소유 경계 유지.
- 모의 시험, 격리 실제 시험, 운영 연결, 외부 전송/비용/게임 실행/장치 출력/배포 독립 승인. 모든 기술 시험 NOT_RUN. 기존 Master/원본/코드/main 변경 없음.

[GitHub 고정 검수 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8d51df0c1c581fa91a4963089e3459d095816c05/docs/architecture/INV-V6-Phase-D_Integrated_Audit_and_Traceability_v0.1.json)
