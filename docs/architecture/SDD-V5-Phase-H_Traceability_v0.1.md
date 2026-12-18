# SDD V5 Phase H — AC-TV Traceability v0.1 Review

Notion trace authority: https://app.notion.com/p/42ec68f5db4c8188b1a3de6c16041b01

## Phase H — V5 AC·TV·Traceability 정합화 (v0.1 Review)

2026-12-06 KST. PHASE\_H\_TRACE\_REVIEW\_COMPLETE / 최종 기준선 미승인. 35 REQ·35 AC·17 고유 TV·6 CL, P0 11/P1 24 잠정 유지. 7개 영역의 AC/TV 정방향·역방향 정합화, 직접/조건/회귀 역할 및 조건 구분. 정규 AC-TV 관계 115개(DIRECT 35, CONDITIONAL 56, REGRESSION 24); 동일 AC-TV 쌍 중복 0. 외부 V4 R002 시험 시나리오 17개 참조는 별도이며 이 수량에 포함하지 않는다. 새 REQ/AC/TV/CL ID·삭제·병합 0. 현행 Phase H 관계 표는 기존 도메인 원문과 Phase G 보완 계약의 연결을 정규화한 Review 후보이며 기술 시험 결과 또는 구현 승인 아님. 모든 실제 시험 NOT\_RUN.

## 권위 자료 및 기준

<mention url="https://app.notion.com/p/42ec68f5db4c81bbaa7fc6d1236a740d">SDD-V5-COM-001 — 공통 보호 및 실행 승인 계약 — v0.1</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c818c83e6ef20a859470a">SDD-V5-ENG-001 — DLL·엔진 확장 — v0.1</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8197a9f8e3b1e272cebd">SDD-V5-AI-001 — 실시간 AI 대화 및 상호작용 — v0.1</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8117ba43d0ce55ea985f">SDD-V5-SYS-001 — 신규 게임 시스템 — v0.1</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c810ba733dc4d9322090f">SDD-V5-ECO-001 — 경제 시스템 확장 — v0.1</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c813fa946efb7c4dedca5">SDD-V5-DUN-001 — 던전·캠페인 및 신규 난이도 확장 — v0.1</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c81d5a32ee3ae599c10d6">SDD-V5-GFX-001 — Graphics & Runtime UI Expansion — v0.2</mention>

- <mention url="https://app.notion.com/p/42ec68f5db4c81418ccee7463a94d5ce">SDD-V5-SCOPE-001 — V5 게임·엔진 확장 범위 및 초기 요구사항 — v0.3</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8186b7dafbcc87946e3d">SDD-V5-AUDIT-001 — V5 통합 중복·누락·충돌·의존성 검토 — v0.1</mention> G01\~16, 13 문서 보완 및 G11/G13/G14 대기, 37개 논리 선행 후보.
- <mention url="https://app.notion.com/p/42ec68f5db4c81c88020c5b400a1276b">SDD-V5-R002-001 — V4 추가 요구사항 영향 및 V5 반영 — v0.1</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8130a0ead38b5901524c">SDD-V4-BASELINE-001 — V4 최종 요구사항 기준선 — v1.0</mention> R001 + THM R002 + CM R002, 8개 개정, 96/96/40 불변.
- <mention url="https://app.notion.com/p/42ec68f5db4c819c86cdd03a9328f04c">CR-V4-THM-001 — 대형 오버홀·콘텐츠 확장 요구사항 변경 — v1.0</mention> C01\~06 및 T01\~10 / <mention url="https://app.notion.com/p/42ec68f5db4c81519ebbd2093daad672">CR-V4-CM-001 — 시네마틱 및 선조의 회고록 제작 변경 — v1.0</mention> C01\~02 및 CT01\~07. THM C06·CM C02 연구/지원 분류만 승인. GFX v0.1 과거 후보 표 제외, v0.2 상세 계약 사용. SYS TV-10 공유 역참조 유지.
- V1\~V4 기준선/원본 ID·우선순위, BL-R04/05 및 역사 82/16 예외 보존. V1 우선, 별도 Plan/Verify. 실제 제품/선행 전체 원문 동등성 감사 아님.

## 관계 의미 및 수락 판정

DIRECT: 해당 AC의 본래 수락 조건을 직접 다루는 TV. 35 AC 각각 직접 관계 1개, 공유 TV는 AC별 예상값/증거를 독립 기록한다. 모든 세부 수락 조건이 충족되어야 해당 시험 범위의 PASS를 주장할 수 있다. 연구/문서 판정의 적절한 미지원 보고와 기능 지원/실게임 PASS를 구분한다.

CONDITIONAL: 명시 조건이 실제 적용되거나 해당 능력 지원을 주장할 때 필수인 추가 검증. 조건 미확정은 UNKNOWN/미결정, 적용 불가가 근거로 확인된 경우 N/A 사유를 기록; 조건 자체를 임의로 생략하거나 조건부 PASS로 직접 AC PASS 부여 금지. 직접 TV 내 필수 조건(예: DUN-AC004 재진입)은 조건 관계가 있다고 생략할 수 없다. REGRESSION: 기존 기능·정상 동작/원본·복구/호환성의 유지 또는 실패 후 영향 검증, 관련 환경·변경/실패 조건에서 수행. TV-16은 모든 GFX AC의 공통 회귀 역할 하나로 정규화(해당 조합의 호환성 확인 조건 포함); 실제 지원 주장하는 조합에는 검증 필수, 정적 참조나 한 조합 PASS를 다른 조합에 승계 금지. 동일 AC-TV를 조건+회귀로 이중 집계하지 않고 역할·적용 조건을 한 행으로 표현.

REFERENCE: V4 시험군·다른 요구사항·위험/권리 계약 등 근거/조건 참조는 별도. 모든 외부 참조를 필수 구현 선행으로 승격하지 않으며 직접/조건/회귀 관계 수량에 미포함. 공통 보호(원본 4종/Save RO, WorkspaceService, 명시 Export, 독립 권한·권리·격리·복구·지원 환경)는 모든 실제 실행의 필수 경계이며 이를 각 AC-TV 쌍으로 무차별 복제하지 않는다. A0\~A5 독립, MCP OFF, A16→A13 committed registry 및 SAVE\_BLOCK/EXPORT\_BLOCK 기존 의미, 기존 보상 소유/공용 Loot 보류, 새 런타임 권한/패키지/저장 미승인.

## 정방향 매트릭스 — REQ → AC → TV (35행)

조건/회귀 칸의 각 항목은 TV 전체 ID와 해당 적용 조건 또는 회귀 목적. 모든 관계 실행 상태 NOT\_RUN. 원문 수락 기준 및 시험 절차는 해당 도메인 문서에서 소비하며 중복 작성하지 않는다.

| REQ | AC | DIRECT | CONDITIONAL (적용 조건) | REGRESSION (회귀 목적) |
| --- | --- | --- | --- | --- |
| V5-COM-001 | V5-COM-AC001 | V5-TV-01 | — | — |
| V5-COM-002 | V5-COM-AC002 | V5-TV-02 | — | V5-TV-03 (실패·비활성화 뒤 원본/Save 불변) |
| V5-COM-003 | V5-COM-AC003 | V5-TV-01 | — | — |
| V5-COM-004 | V5-COM-AC004 | V5-TV-02 | — | — |
| V5-COM-005 | V5-COM-AC005 | V5-TV-03 | — | — |
| V5-ENG-001 | V5-ENG-AC001 | V5-TV-04 | V5-TV-01 (접근 후보의 기존 형식/엔진 의존 범위 분류); V5-TV-02 (권리·격리/실행 승인 확인 시) | — |
| V5-ENG-002 | V5-ENG-AC002 | V5-TV-04 | — | — |
| V5-ENG-003 | V5-ENG-AC003 | V5-TV-05 | V5-TV-02 (읽기 관측·전송/원본 보호) | — |
| V5-ENG-004 | V5-ENG-AC004 | V5-TV-03 | V5-TV-02 (실행 전 권한·보호 조건) | — |
| V5-ENG-005 | V5-ENG-AC005 | V5-TV-06 | — | V5-TV-03 (조합 변경/실패 시 중단·기존 동작 회귀) |
| V5-AI-001 | V5-AI-AC001 | V5-TV-07 | V5-TV-05 (실제 게임 이벤트/대상 관측); V5-TV-08 (실제 AI 호출·응답 승인/검증 경로(단순 fixture 제외)) | V5-TV-03 (시간초과/늦은 응답·실패 후 기본 동작) |
| V5-AI-002 | V5-AI-AC002 | V5-TV-07 | V5-TV-02 (문맥 권리·최소 전송·보호); V5-TV-09 (실제 개체/관계 상태 사용 시 식별·상태 근거); V5-TV-08 (실제 외부 AI 요청의 권한/전송·비용 조건) | — |
| V5-AI-003 | V5-AI-AC003 | V5-TV-08 | — | V5-TV-03 (실패 후 기본 대사/게임 흐름·원본 보호) |
| V5-AI-004 | V5-AI-AC004 | V5-TV-08 | V5-TV-02 (연결·외부 전송 및 실행 권한) | — |
| V5-SYS-001 | V5-SYS-AC001 | V5-TV-09 | V5-TV-05 (실제 상태 관측/식별); V5-TV-02 (보호·승인 범위) | — |
| V5-SYS-002 | V5-SYS-AC002 | V5-TV-10 | V5-TV-02 (격리 시험 Save·저장 승인 및 원본 보호) | V5-TV-03 (저장/복구 실패·기존 정상 동작) |
| V5-SYS-003 | V5-SYS-AC003 | V5-TV-09 | V5-TV-10 (기법이 지속 상태를 요구할 때) | V5-TV-03 (효과 충돌/해제·기존 규칙 회귀) |
| V5-SYS-004 | V5-SYS-AC004 | V5-TV-10 | V5-TV-09 (상태·전이/조건 식별) | V5-TV-03 (분기 실패·중복·기존 진행 복구) |
| V5-ECO-001 | V5-ECO-AC001 | V5-TV-11 | V5-TV-12 (실제 거래 차감/지급에 계산값을 사용할 때); V5-TV-09 (실제 통화/보유 상태 식별 필요 시); V5-TV-10 (실제 지속성 필요 시); V5-TV-02 (권한 및 원본 보호) | — |
| V5-ECO-002 | V5-ECO-AC002 | V5-TV-11 | V5-TV-12 (생산/투자/세금의 실제 차감/지급·시설 결과); V5-TV-10 (주기 이력/상태 지속·재로드 필요 시) | V5-TV-03 (처리 실패·기존 정상 상태 회귀) |
| V5-ECO-003 | V5-ECO-AC003 | V5-TV-12 | V5-TV-11 (동적 가격/주기 규칙을 거래에 사용 시); V5-TV-09 (상태·대상 식별 필요 시); V5-TV-10 (거래/시설 상태 지속성 필요 시); V5-TV-02 (실행·권리·원본 보호) | V5-TV-03 (부분 실패/안전 중단·복구) |
| V5-DUN-001 | V5-DUN-AC001 | V5-TV-13 | V5-TV-05 (구조·경로 실제 관측); V5-TV-06 (해당 빌드/DLC/모드 환경); V5-TV-09 (위치·진행 상태 식별 필요 시) | V5-TV-03 (구조 변경 실패·기존 진행 회귀) |
| V5-DUN-002 | V5-DUN-AC002 | V5-TV-10 | V5-TV-09 (캠페인/상태·조건 식별); V5-TV-13 (실제 던전 구조 변경과 결합 시); V5-TV-06 (신규/기존 시험 Save 환경·모드 프로필); V5-TV-12 (경제 거래/자원 차감·지급 포함 시) | V5-TV-03 (진행 실패·재진입/기존 진행 복구) |
| V5-DUN-003 | V5-DUN-AC003 | V5-TV-13 | V5-TV-02 (실제 변경 승인·원본 보호); V5-TV-04 (해당 엔진 접근/대안 증거); V5-TV-05 (실제 변경 전후 관측); V5-TV-06 (실행 환경 및 호환성); V5-TV-10 (변경 구조의 지속/소멸·재로드 필요 시) | V5-TV-03 (부분 실패·중단/복구 및 기존 진행 회귀) |
| V5-DUN-004 | V5-DUN-AC004 | V5-TV-17 | V5-TV-06 (해당 빌드·DLC·모드·로드 환경); V5-TV-09 (난이도·해금 상태 식별); V5-TV-10 (난이도·해금·진행의 시험 Save 지속성); V5-TV-13 (동적 구조와 결합 시); V5-TV-02 (실행·권리·원본 보호); V5-TV-14 (신규 난이도 UI가 실제 GFX 변경을 요구할 때만) | V5-TV-03 (기존 난이도 및 정상 진행·복구 회귀) |
| V5-GFX-001 | V5-GFX-AC001 | V5-TV-14 | — | V5-TV-16 (상태창·스킨/Spine·UI·해상도 조합의 기존 표시/입력/복원) |
| V5-GFX-002 | V5-GFX-AC002 | V5-TV-14 | V5-TV-13 (실제 던전 구조 변경과 결합 시) | V5-TV-16 (던전 탐험·배경/FX·장면 전환 조합 회귀) |
| V5-GFX-003 | V5-GFX-AC003 | V5-TV-14 | V5-TV-09 (SYS 변신/실제 상태와 결합 시) | V5-TV-16 (전투 애니메이션·Spine/FX·논리 대형/선택 회귀) |
| V5-GFX-004 | V5-GFX-AC004 | V5-TV-14 | V5-TV-15 (대상/장면별 설정과 위치 보정 결합 시) | V5-TV-16 (좌표/기준점·FX·카메라·입력 정합 회귀) |
| V5-GFX-005 | V5-GFX-AC005 | V5-TV-15 | V5-TV-09 (실제 개체 식별/상태 필요 시); V5-TV-10 (개체별 게임 상태 지속성 필요 시); V5-TV-14 (실제 스케일 표시·입력 제어 지원 주장 시) | V5-TV-16 (클래스/개체·모드/스킨별 적용과 기존 표시 회귀) |
| V5-GFX-006 | V5-GFX-AC006 | V5-TV-15 | V5-TV-14 (스킨 설정이 실제 표시/입력 변경과 결합 시) | V5-TV-16 (스킨·팔레트/Spine/FX·로드 전환 회귀) |
| V5-GFX-007 | V5-GFX-AC007 | V5-TV-14 | — | V5-TV-16 (카메라·배경/FX·해상도/장면·입력 회귀) |
| V5-GFX-008 | V5-GFX-AC008 | V5-TV-14 | V5-TV-17 (신규 난이도 선택 UI와 실제 단계 등록을 결합 시) | V5-TV-16 (UI·언어/폰트·보급/논리 용량·로드 회귀) |
| V5-GFX-009 | V5-GFX-AC009 | V5-TV-15 | V5-TV-05 (실제 장면/상황 전환 사건 관측); V5-TV-14 (실제 표시·입력 적용과 결합 시) | V5-TV-16 (장면별 설정·리소스·이전 값 잔류/복원 회귀) |
| V5-GFX-010 | V5-GFX-AC010 | V5-TV-15 | V5-TV-02 (저장/불러오기·실행 권한 및 보호); V5-TV-10 (게임 상태 지속성이 실제 필요한 경우만(도구 설정 제외)); V5-TV-14 (프리셋의 실제 게임 표시/입력 지원 주장 시) | V5-TV-03 (설정 손상/실패·안전 복원); V5-TV-16 (프리셋 revision/지원 환경 및 기존 표시/기능 회귀) |

## 역방향 매트릭스 — canonical TV → AC (17행)

| TV | 소유 영역 | 검증 책임 | DIRECT AC | CONDITIONAL AC | REGRESSION AC | 실행 |
| --- | --- | --- | --- | --- | --- | --- |
| V5-TV-01 | COM | 범위 판정·기존 계약 | V5-COM-AC001, V5-COM-AC003 | V5-ENG-AC001 | — | NOT\_RUN |
| V5-TV-02 | COM | 원본·권리·승인 | V5-COM-AC002, V5-COM-AC004 | V5-ENG-AC001, V5-ENG-AC003, V5-ENG-AC004, V5-AI-AC002, V5-AI-AC004, V5-SYS-AC001, V5-SYS-AC002, V5-ECO-AC001, V5-ECO-AC003, V5-DUN-AC003, V5-DUN-AC004, V5-GFX-AC010 | — | NOT\_RUN |
| V5-TV-03 | COM | 실패·격리·비활성화·복구 | V5-COM-AC005, V5-ENG-AC004 | — | V5-COM-AC002, V5-ENG-AC005, V5-AI-AC001, V5-AI-AC003, V5-SYS-AC002, V5-SYS-AC003, V5-SYS-AC004, V5-ECO-AC002, V5-ECO-AC003, V5-DUN-AC001, V5-DUN-AC002, V5-DUN-AC003, V5-DUN-AC004, V5-GFX-AC010 | NOT\_RUN |
| V5-TV-04 | ENG | 엔진 접근·확장 대안 | V5-ENG-AC001, V5-ENG-AC002 | V5-DUN-AC003 | — | NOT\_RUN |
| V5-TV-05 | ENG | 런타임 읽기 관측 | V5-ENG-AC003 | V5-AI-AC001, V5-SYS-AC001, V5-DUN-AC001, V5-DUN-AC003, V5-GFX-AC009 | — | NOT\_RUN |
| V5-TV-06 | ENG | 환경·호환성 | V5-ENG-AC005 | V5-DUN-AC001, V5-DUN-AC002, V5-DUN-AC003, V5-DUN-AC004 | — | NOT\_RUN |
| V5-TV-07 | AI | 실시간 대사·문맥 | V5-AI-AC001, V5-AI-AC002 | — | — | NOT\_RUN |
| V5-TV-08 | AI | AI 응답·연결·비용 | V5-AI-AC003, V5-AI-AC004 | V5-AI-AC001, V5-AI-AC002 | — | NOT\_RUN |
| V5-TV-09 | SYS | 상태·개체·기법 | V5-SYS-AC001, V5-SYS-AC003 | V5-AI-AC002, V5-SYS-AC004, V5-ECO-AC001, V5-ECO-AC003, V5-DUN-AC001, V5-DUN-AC002, V5-DUN-AC004, V5-GFX-AC003, V5-GFX-AC005 | — | NOT\_RUN |
| V5-TV-10 | SYS | 지속성·스토리·캠페인 | V5-SYS-AC002, V5-SYS-AC004, V5-DUN-AC002 | V5-SYS-AC003, V5-ECO-AC001, V5-ECO-AC002, V5-ECO-AC003, V5-DUN-AC003, V5-DUN-AC004, V5-GFX-AC005, V5-GFX-AC010 | — | NOT\_RUN |
| V5-TV-11 | ECO | 통화·가격·주기 | V5-ECO-AC001, V5-ECO-AC002 | V5-ECO-AC003 | — | NOT\_RUN |
| V5-TV-12 | ECO | 거래·시설 일관성 | V5-ECO-AC003 | V5-ECO-AC001, V5-ECO-AC002, V5-DUN-AC002 | — | NOT\_RUN |
| V5-TV-13 | DUN | 던전 구조·생성 | V5-DUN-AC001, V5-DUN-AC003 | V5-DUN-AC002, V5-DUN-AC004, V5-GFX-AC002 | — | NOT\_RUN |
| V5-TV-14 | GFX | 표시·입력·논리 규칙 | V5-GFX-AC001, V5-GFX-AC002, V5-GFX-AC003, V5-GFX-AC004, V5-GFX-AC007, V5-GFX-AC008 | V5-DUN-AC004, V5-GFX-AC005, V5-GFX-AC006, V5-GFX-AC009, V5-GFX-AC010 | — | NOT\_RUN |
| V5-TV-15 | GFX | 대상별 설정·프리셋 | V5-GFX-AC005, V5-GFX-AC006, V5-GFX-AC009, V5-GFX-AC010 | V5-GFX-AC004 | — | NOT\_RUN |
| V5-TV-16 | GFX | GFX 호환성·회귀 | — | — | V5-GFX-AC001, V5-GFX-AC002, V5-GFX-AC003, V5-GFX-AC004, V5-GFX-AC005, V5-GFX-AC006, V5-GFX-AC007, V5-GFX-AC008, V5-GFX-AC009, V5-GFX-AC010 | NOT\_RUN |
| V5-TV-17 | DUN | 신규 난이도 등록 | V5-DUN-AC004 | V5-GFX-AC008 | — | NOT\_RUN |

TV-03은 COM-AC005 및 ENG-AC004 직접 공유, TV-10은 SYS-AC002/004 및 DUN-AC002 직접 공유, DUN-AC003/004는 지속성 조건. TV-16은 GFX-AC001\~010 공통 회귀(직접 AC 0개가 의도된 정규화); TV-14/15의 직접 검증을 대체하지 않는다. TV-03/06의 공통 원문 및 TV-16의 도메인 특화 호환성 원문 중복 생성 없음. TV-16에 관련 오디오/영상·자막/폰트/전역 슬롯·로드 검증 조건을 포함하되 실제 슬롯 증설·코덱 엔진 구현 승인 아님.

## Phase G 보완에 따른 관계 정규화 명세

- ENG-AC001: 원문 COM-001/002/004 조건 참조를 해당 TV-01/02로 명시. ENG-AC002의 단순 COM/기존 형식 참고는 별도 참조 유지.
- AI-AC001/002: G03/G05에 따라 실제 AI 호출 시 TV-08 조건을 추가 명시. AI-AC002: G06 실제 개체/관계 상태 소비 시 TV-09 조건. fixture 대사 표시는 실제 연결/비용 승인 증거가 아니다.
- DUN-AC004: G09에서 UI 제어와 실제 등록을 분리하기 위해 GFX 변경을 실제 요구할 때 TV-14 조건 명시; GFX-AC008의 TV-17 조건과 역방향 필수 선행 관계로 간주하지 않음.
- GFX-AC005/010: TV-15 설정/프리셋 선택과 실제 렌더/입력 지원을 분리하기 위해 실제 표시 지원 주장 시 TV-14 조건 명시(G10/G11). 원래 AC의 실제 적용 조건을 삭제하지 않는다. GFX TV-16 전체 10개는 공통 호환성/회귀로 동일 역할 정규화. TV-10은 게임 상태 지속성 필요 시만; 도구 설정 저장과 구분.
- 원문의 TV-02/03 조건·회귀, TV-05/06 관측·환경 조건, TV-09/10 상태·지속 조건 등은 위 표처럼 독립 역할로 명시. 단순 참조를 직접 관계로 추가하지 않는다. 새 관계 보완은 Phase H의 AI 설계 제안이며 사용자 최종 채택은 Phase I/J.

## V4 R002 시험 시나리오 추적 — 별도 참조 (17행)

| 외부 시나리오 | V5 TV 참조 | 적용 범위 및 제한 |
| --- | --- | --- |
| THM T01 | V5-TV-01, V5-TV-17 | 범위/등록; 신규 단계 후보에만 TV-17; 기존 등록 V4/V2 |
| THM T02 | V5-TV-01, V5-TV-03, V5-TV-06 | 기준 Source/build/revision, 변경 의도와 실제 관측; MA 재사용 |
| THM T03 | V5-TV-07, V5-TV-08 | 실시간 대사에 해당할 때만; 기존 번역/LOC2 유지, AI OFF·권한 |
| THM T04 | V5-TV-09, V5-TV-10, V5-TV-13 | 상태·분기·구조 결합 조건; 개별/조합 및 실패/중복 |
| THM T05 | V5-TV-06, V5-TV-14, V5-TV-16 | 리소스·두 로드 순서·실제 렌더/입력/재생; 전역 슬롯 증설 미승인 |
| THM T06 | V5-TV-17 | DUN-AC004 직접 시험의 외부 시나리오 근거; 기존 난이도 조정 V4 |
| THM T07 | V5-TV-06, V5-TV-10, V5-TV-17 | 필수 DLC/모드·신규/기존 격리 시험 Save 및 해금 |
| THM T08 | V5-TV-02, V5-TV-03, V5-TV-06 | 승인/결과/회귀·revision stale 및 분모 독립 |
| THM T09 | V5-TV-02, V5-TV-03 | 권리/승인·기존 Export/복구; 패키지 인식은 기존 시험, 독립 배포 미승인 |
| THM T10 | V5-TV-03, V5-TV-06 | 규모별 실패·복구/호환성 관련 회귀, 기존 V3 PERF 측정 계약 유지 |
| CM CT01 | V5-TV-04, V5-TV-16 | 형식/등록/코덱/실제 재생과 미리보기 구분; 신규 엔진 기능 미승인 |
| CM CT02 | V5-TV-05, V5-TV-10 | 보스 처치와 퀘스트 완료·최초 재생/해금 순서 독립; 실패·철수·재도전 |
| CM CT03 | V5-TV-14, V5-TV-16 | 자막/폰트·글리프/음원·UI 표시 및 전역 자원 회귀 |
| CM CT04 | V5-TV-04, V5-TV-05, V5-TV-10 | 회고록 등록/교체·첫 재생/건너뛰기/해금/재감상; cheat 강제 공개≠정상 |
| CM CT05 | V5-TV-10 | 기존/신규 격리 시험 Save·재진입/정상 저장/재로드; 도구 쓰기 금지 |
| CM CT06 | V5-TV-06, V5-TV-16 | 두 로드 순서·실제 로드·normal/lore/cheat 구분, 기존 회고록/폰트 UI 회귀 |
| CM CT07 | V5-TV-02, V5-TV-03 | 권리·안전 출력/복구, 기존 패키지 계약, 원본 fonts 직접 교체 금지 |

THM T01\~10, CM CT01\~07은 기존 V4 시험군이며 V5 정규 TV 수/AC-TV 역할에 포함하지 않는다. THM T03의 TV-08은 실제 AI 전송/응답/비용 조건을 Phase G G03/G05에 따라 명시한 추가 참조(기존 V5 R002 대응의 TV-07 보존). CM G13은 기존 ENG/SYS/DUN/GFX 연구·조건 참조만 보완; 신규 시네마틱/회고록 재생 규칙·등록 제한·코덱/슬롯 확장 독립 REQ 여부는 CL-V5-04 대기. THM 9 E2E·CM 6 E2E 기존 유지; V4 8개 개정 및 96/96/40 불변.

## Phase G 이슈의 검증 인계

| Audit | 관련 TV | 검수/인계 |
| --- | --- | --- |
| G01 | V5-TV-01, V5-TV-04 | 기존 형식·엔진 필요성/책임 분류 |
| G02 | V5-TV-03, V5-TV-06, V5-TV-16 | 공통 보호/호환성, GFX 특화 회귀 |
| G03 | V5-TV-02, V5-TV-08 | 승인 독립·외부 전송/비용 보호 |
| G04 | V5-TV-01\~17 | 증거 수준·실행 상태 및 revision 분리 |
| G05 | V5-TV-07, V5-TV-08 | MCP/AI 기본 OFF·최소 문맥·응답 경계 |
| G06 | V5-TV-05, V5-TV-09, V5-TV-15 | 실제 개체/정의 ID 및 상태 관측 |
| G07 | V5-TV-09, V5-TV-10 | SYS/DUN 상태/진행 공유 |
| G08 | V5-TV-11, V5-TV-12 | 가격/주기/거래 일관성 |
| G09 | V5-TV-13, V5-TV-14, V5-TV-17 | 던전 구조/실행/난이도와 표시 분리 |
| G10 | V5-TV-14, V5-TV-15, V5-TV-16 | 실게임 표시·입력/논리 규칙·기존 스킨 재사용 |
| G11 | V5-TV-14, V5-TV-15, V5-TV-16 | Clarify 대기: 설정 우선순위/합성/범위/저장·UI |
| G12 | V5-TV-01, V5-TV-02, V5-TV-03, V5-TV-06, V5-TV-07, V5-TV-08, V5-TV-09, V5-TV-10, V5-TV-13, V5-TV-14, V5-TV-16, V5-TV-17 | THM T01\~10 및 보호/회귀 참조 |
| G13 | V5-TV-02, V5-TV-03, V5-TV-04, V5-TV-05, V5-TV-06, V5-TV-10, V5-TV-14, V5-TV-16 | CM CT01\~07 조건, 범위 결정 대기 |
| G14 | V5-TV-01\~17 | 실제 DLL·BM01\~12·권리/엔진 증거 대기; 전부 NOT\_RUN |
| G15 | V5-TV-01\~17 | 관계 유형 분리 및 별도 37개 DAG 검증 |
| G16 | V5-TV-01, V5-TV-02, V5-TV-03, V5-TV-08, V5-TV-12, V5-TV-15 | 기존 Workspace/Save/Export·권한·소유 유지 |

## 결과 기록 계약 및 분모

각 실행 결과는 AC ID·TV ID·관계 역할·적용 조건/대상·실제 환경/build/DLC/모드/실제 로드·revision·권리/실행 승인·fixture/증거 종류·기대/실제 결과·복구/원본 비교·증거 링크·실행 상태/판정·지원 분류·stale 여부를 독립 기록하는 논리 계약 후보. 자료 상태 BLOCKED\_INPUT과 시험 NOT\_RUN 별도. NOT\_RUN/실행 불가 사유 BLOCKED/실제 FAIL/PASS를 구분하고 지원 분류 UNKNOWN/미지원/기존 형식 가능/엔진 의존 등은 별도 차원. N/A와 제외/미확인 분모, 정적/가상/mock/fixture/실제 게임 증거 분리. 같은 TV 공유로 여러 AC에 연결할 수 있지만 각 AC 조건에 해당하는 증거가 있어야 하며 실행 횟수/고유 TV/관계/AC 수를 합산하지 않는다. revision/환경 변경 시 관련 증거 stale 검토. 실제 사용자 Save 쓰기, 미승인 실행/비용/전송/복제/배포 금지.

## 기계 검수 및 다음 단계

- 35/35 REQ–AC 일대일 ID 일치, 35 AC 직접 연결 100%, 17/17 canonical TV 관계 존재(16개 직접 TV, 1개 공통 회귀 TV-16), 총 115 관계(D 35/C 56/R 24), 동일 AC-TV 쌍 및 잘못된 대상/고아 AC/TV 0.
- 정방향/역방향은 동일 구조화 레코드에서 생성. 본문 저장 후 재조회하여 실제 테이블 양방향 쌍·역할 일치 추가 검수. Phase G 35 노드/37개 선정 논리 선행 후보를 재조회하여 위상 정렬 35/35, 순환 0(이 그래프 한정). 조건/회귀/외부 참조는 필수 간선으로 승격하지 않음.
- 실제 시험 NOT\_RUN, 7 위험 및 RIGHTS OPEN, BM01\~12·사용자 보고 DLL 실제 원본 미확보. G11/G13 결정 대기, G14 기술 근거 대기. 기존 V1\~V4 기준선, Master Inventory 및 코드 불변.
- 다음 Phase I: 기존 CL-V5-01\~06의 사용자 결정안 정리 및 G11/G13 범위·정책 결정, G14 기술 검증 이관 명시. Phase J 최종 기준선 및 관리 동기화는 사용자 채택 이후.
